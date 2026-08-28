"""Background workflow engine (sections 8, 13, 14, 30, 31, 48, 50).

Runs job discovery and the application queue asynchronously so the HTTP request
returns immediately (section 47). Progress is persisted to the `workflows`
collection (polled by the frontend) and control flags (pause/stop) are honored
between steps. Failures are isolated per-application and never crash the run.
"""
import asyncio
import logging
from datetime import datetime, timezone

from .database import db
from .models import CandidateProfile, AutomationSettings, new_id, now_iso
from .matching import compute_match
from .connectors.registry import all_connectors, get_connector
from .connectors.base import Capability, SubmitResult
from .ai.agents import generate_cover_letter, tailor_resume

logger = logging.getLogger("career.workflow")

# in-memory control flags {user_id: {"paused": bool, "stopped": bool}}
_controls: dict[str, dict] = {}
_tasks: dict[str, asyncio.Task] = {}


def _ctrl(user_id: str) -> dict:
    return _controls.setdefault(user_id, {"paused": False, "stopped": False})


def set_control(user_id: str, paused=None, stopped=None):
    c = _ctrl(user_id)
    if paused is not None:
        c["paused"] = paused
    if stopped is not None:
        c["stopped"] = stopped


async def _load_profile(user_id: str) -> CandidateProfile | None:
    doc = await db.candidate_profiles.find_one({"user_id": user_id})
    if not doc:
        return None
    return CandidateProfile(**doc.get("profile", {}))


async def _load_settings(user_id: str) -> AutomationSettings:
    doc = await db.automation_settings.find_one({"user_id": user_id})
    return AutomationSettings(**doc["settings"]) if doc and doc.get("settings") else AutomationSettings()


async def _load_weights() -> dict | None:
    doc = await db.scoring_config.find_one({"_id": "default"})
    return doc.get("weights") if doc else None


async def _update_workflow(user_id: str, wf_type: str, patch: dict):
    patch["updated_at"] = now_iso()
    await db.workflows.update_one(
        {"user_id": user_id, "type": wf_type},
        {"$set": patch}, upsert=True,
    )


async def _audit(user_id, action, result, **extra):
    doc = {"id": new_id(), "user_id": user_id, "action": action, "result": result,
           "created_at": now_iso(), **extra}
    await db.audit_log.insert_one(doc)


def _within(posted_days_ago: int, window: str) -> bool:
    limit = {"24h": 1, "3d": 3, "7d": 7, "30d": 30}.get(window, 7)
    return posted_days_ago <= limit


# ---------------- Discovery ----------------
async def run_discovery(user_id: str):
    _ctrl(user_id).update({"stopped": False, "paused": False})
    profile = await _load_profile(user_id)
    if not profile:
        await _update_workflow(user_id, "discovery", {"status": "error", "error": "No profile"})
        return
    settings = await _load_settings(user_id)
    weights = await _load_weights()

    wf_id = new_id()
    await _update_workflow(user_id, "discovery", {
        "workflow_id": wf_id, "status": "running", "started_at": now_iso(),
        "jobs_discovered": 0, "jobs_analyzed": 0, "jobs_matching": 0, "error": None,
    })
    await _audit(user_id, "START_DISCOVERY", "STARTED", workflow_id=wf_id)

    discovered = 0
    analyzed = 0
    matching = 0
    query = {"keywords": " ".join(profile.preferences.preferred_roles[:2])}

    for connector in all_connectors():
        if _ctrl(user_id)["stopped"]:
            break
        if not connector.supports(Capability.JOB_SEARCH):
            continue
        try:
            jobs = connector.search_jobs(query)
        except Exception as e:
            logger.warning(f"{connector.platform} search failed: {e}")
            await _audit(user_id, "JOB_SEARCH", "FAILED", platform=connector.platform, error=str(e))
            continue

        for job in jobs:
            if _ctrl(user_id)["stopped"]:
                break
            discovered += 1
            job["dedup_key"] = _dedup_key(job)
            await db.jobs.update_one(
                {"platform": job["platform"], "external_id": job["external_id"]},
                {"$set": {**job, "updated_at": now_iso()},
                 "$setOnInsert": {"id": new_id(), "created_at": now_iso()}},
                upsert=True,
            )
            stored = await db.jobs.find_one({"platform": job["platform"], "external_id": job["external_id"]})
            job_id = stored["id"]

            # matching (deterministic, cached per candidate+job)
            result = compute_match(profile, job, weights)
            analyzed += 1
            if result["match_score"] >= settings.min_match_score:
                matching += 1
            await db.job_matches.update_one(
                {"candidate_id": user_id, "job_id": job_id},
                {"$set": {
                    "candidate_id": user_id, "job_id": job_id, "platform": job["platform"],
                    "external_job_id": job["external_id"], "match_score": result["match_score"],
                    "breakdown": result["breakdown"], "matched_skills": result["matched_skills"],
                    "missing_skills": result["missing_skills"], "explanation": result["explanation"],
                    "eligible": result["match_score"] >= settings.min_match_score,
                    "within_window": _within(job.get("posted_days_ago", 0), settings.posted_within),
                    "updated_at": now_iso(),
                }, "$setOnInsert": {"id": new_id(), "created_at": now_iso()}},
                upsert=True,
            )
            await _update_workflow(user_id, "discovery", {
                "jobs_discovered": discovered, "jobs_analyzed": analyzed, "jobs_matching": matching,
            })
            await asyncio.sleep(0.12)  # simulate live progress

    status = "stopped" if _ctrl(user_id)["stopped"] else "completed"
    await _update_workflow(user_id, "discovery", {"status": status, "finished_at": now_iso()})
    await _audit(user_id, "DISCOVERY_COMPLETE", status.upper(),
                 jobs_discovered=discovered, jobs_matching=matching)


def _dedup_key(job: dict) -> str:
    return f"{job.get('title','').lower().strip()}|{job.get('company','').lower().strip()}|{job.get('location','').lower().strip()}"


# ---------------- Application queue ----------------
async def run_automation(user_id: str):
    _ctrl(user_id).update({"stopped": False, "paused": False})
    profile = await _load_profile(user_id)
    settings = await _load_settings(user_id)
    weights = await _load_weights()
    if not profile:
        await _update_workflow(user_id, "automation", {"status": "error", "error": "No profile"})
        return

    wf_id = new_id()
    await _update_workflow(user_id, "automation", {
        "workflow_id": wf_id, "status": "running", "started_at": now_iso(),
        "queued": 0, "submitted": 0, "failed": 0, "action_required": 0, "prepared": 0, "error": None,
    })
    await _audit(user_id, "START_AUTOMATION", "STARTED", workflow_id=wf_id)

    matches = await db.job_matches.find(
        {"candidate_id": user_id, "eligible": True}
    ).sort("match_score", -1).to_list(500)
    matches = [m for m in matches if m.get("within_window", True)]

    excluded = {c.lower() for c in settings.excluded_companies}
    counters = {"queued": 0, "submitted": 0, "failed": 0, "action_required": 0, "prepared": 0}
    applied_today = 0

    for m in matches:
        if _ctrl(user_id)["stopped"]:
            break
        while _ctrl(user_id)["paused"] and not _ctrl(user_id)["stopped"]:
            await _update_workflow(user_id, "automation", {"status": "paused"})
            await asyncio.sleep(0.5)
        if _ctrl(user_id)["stopped"]:
            break
        if applied_today >= settings.max_applications_per_day:
            break

        job = await db.jobs.find_one({"id": m["job_id"]})
        if not job:
            continue
        if job.get("company", "").lower() in excluded:
            continue

        # duplicate protection (section 11)
        existing = await db.applications.find_one({
            "candidate_id": user_id, "platform": job["platform"], "external_job_id": job["external_id"]
        })
        if existing:
            continue

        app_id = new_id()
        connector = get_connector(job["platform"])
        base_app = {
            "id": app_id, "candidate_id": user_id, "job_id": job["id"],
            "platform": job["platform"], "external_job_id": job["external_id"],
            "company": job["company"], "title": job["title"], "location": job["location"],
            "job_url": job.get("url", ""), "match_score": m["match_score"],
            "matched_skills": m.get("matched_skills", []), "missing_skills": m.get("missing_skills", []),
            "resume_used": "base_resume", "cover_letter_used": False, "cover_letter": "",
            "status": "QUEUED", "submission_status": "pending", "notes": "",
            "attempts": 0, "created_at": now_iso(), "updated_at": now_iso(), "applied_at": None,
            "is_demo": True,
        }
        await db.applications.insert_one(base_app)
        await _event(app_id, user_id, "QUEUED", "Added to application queue")
        counters["queued"] += 1
        await _update_workflow(user_id, "automation", counters)
        await asyncio.sleep(0.2)

        try:
            # PREPARING
            await _set_status(app_id, user_id, "PREPARING", "Preparing application")
            counters["prepared"] += 1
            # Optional: tailor resume for this job and re-score (lift match)
            if settings.auto_tailored_resume:
                tailored = await tailor_resume(profile, job, f"tailor-{app_id}")
                after = compute_match(profile, job, weights, tailored_text=tailored)
                optimized = max(m["match_score"], after["match_score"])
                await db.applications.update_one({"id": app_id}, {"$set": {
                    "resume_used": "Tailored (AI)", "tailored_resume": tailored,
                    "original_match_score": m["match_score"], "match_score": optimized}})
                await _event(app_id, user_id, "PREPARING",
                             f"Tailored resume generated — match {m['match_score']}% → {optimized}%")
            cover = ""
            if settings.auto_cover_letter:
                cover = await generate_cover_letter(profile, job, f"cover-{app_id}")
                await db.applications.update_one({"id": app_id},
                    {"$set": {"cover_letter": cover, "cover_letter_used": True}})
            candidate_data = {
                "full_name": profile.personal.full_name, "email": profile.personal.email,
                "phone": profile.personal.phone, "resume_ref": "base_resume", "cover_letter": cover,
            }
            application_data = connector.prepare_application(job, candidate_data)
            await _set_status(app_id, user_id, "READY", "Application prepared")
            await _update_workflow(user_id, "automation", counters)
            await asyncio.sleep(0.2)

            # SUBMITTING
            await _set_status(app_id, user_id, "SUBMITTING", "Submitting via connector")
            result: SubmitResult = connector.submit_application(job, application_data)
            await db.applications.update_one({"id": app_id}, {"$inc": {"attempts": 1}})

            if result.status == "SUBMITTED":
                await db.applications.update_one({"id": app_id}, {"$set": {
                    "status": "SUBMITTED", "submission_status": "submitted",
                    "applied_at": now_iso(), "notes": result.message,
                    "submission_ref": result.submission_ref, "updated_at": now_iso()}})
                await _event(app_id, user_id, "SUBMITTED", result.message)
                await _audit(user_id, "SUBMIT_APPLICATION", "SUCCESS",
                             application_id=app_id, job=f"{job['company']} {job['title']}", platform=job["platform"])
                counters["submitted"] += 1
                applied_today += 1
            elif result.status == "ACTION_REQUIRED":
                await db.applications.update_one({"id": app_id}, {"$set": {
                    "status": "ACTION_REQUIRED", "submission_status": "action_required",
                    "notes": result.message, "updated_at": now_iso()}})
                await _event(app_id, user_id, "ACTION_REQUIRED", result.message)
                await _audit(user_id, "SUBMIT_APPLICATION", "ACTION_REQUIRED",
                             application_id=app_id, platform=job["platform"], error=result.error_code)
                counters["action_required"] += 1
            else:  # FAILED
                # retry once for retriable temporary errors (section 30)
                if result.retriable:
                    await asyncio.sleep(0.3)
                    result2 = connector.submit_application(job, application_data)
                    await db.applications.update_one({"id": app_id}, {"$inc": {"attempts": 1}})
                    if result2.status == "SUBMITTED":
                        await db.applications.update_one({"id": app_id}, {"$set": {
                            "status": "SUBMITTED", "submission_status": "submitted",
                            "applied_at": now_iso(), "notes": "Submitted after retry",
                            "submission_ref": result2.submission_ref, "updated_at": now_iso()}})
                        await _event(app_id, user_id, "SUBMITTED", "Submitted after retry")
                        counters["submitted"] += 1
                        applied_today += 1
                        await _update_workflow(user_id, "automation", counters)
                        continue
                await db.applications.update_one({"id": app_id}, {"$set": {
                    "status": "FAILED", "submission_status": "failed",
                    "notes": result.message, "updated_at": now_iso()}})
                await _event(app_id, user_id, "FAILED", result.message)
                await _audit(user_id, "SUBMIT_APPLICATION", "FAILED",
                             application_id=app_id, platform=job["platform"], error=result.error_code)
                counters["failed"] += 1
        except Exception as e:
            logger.exception("application failed")
            await db.applications.update_one({"id": app_id}, {"$set": {
                "status": "FAILED", "submission_status": "failed",
                "notes": f"Unexpected error: {e}", "updated_at": now_iso()}})
            await _event(app_id, user_id, "FAILED", str(e))
            counters["failed"] += 1

        await _update_workflow(user_id, "automation", counters)
        await asyncio.sleep(0.25)

    status = "stopped" if _ctrl(user_id)["stopped"] else "completed"
    await _update_workflow(user_id, "automation", {"status": status, "finished_at": now_iso()})
    await _audit(user_id, "AUTOMATION_COMPLETE", status.upper(), **counters)


async def _event(app_id, user_id, status, message):
    await db.application_events.insert_one({
        "id": new_id(), "application_id": app_id, "candidate_id": user_id,
        "status": status, "message": message, "created_at": now_iso(),
    })


async def _set_status(app_id, user_id, status, message):
    await db.applications.update_one({"id": app_id}, {"$set": {"status": status, "updated_at": now_iso()}})
    await _event(app_id, user_id, status, message)


# ---------------- task launchers ----------------
def launch(user_id: str, kind: str):
    key = f"{user_id}:{kind}"
    old = _tasks.get(key)
    if old and not old.done():
        return False
    coro = run_discovery(user_id) if kind == "discovery" else run_automation(user_id)
    _tasks[key] = asyncio.create_task(coro)
    return True


async def retry_application(user_id: str, app_id: str) -> bool:
    app = await db.applications.find_one({"id": app_id, "candidate_id": user_id})
    if not app:
        return False
    job = await db.jobs.find_one({"id": app["job_id"]})
    connector = get_connector(app["platform"])
    if not job or not connector:
        return False
    await _set_status(app_id, user_id, "SUBMITTING", "Retrying submission")
    result = connector.submit_application(job, {})
    await db.applications.update_one({"id": app_id}, {"$inc": {"attempts": 1}})
    if result.status == "SUBMITTED":
        await db.applications.update_one({"id": app_id}, {"$set": {
            "status": "SUBMITTED", "submission_status": "submitted", "applied_at": now_iso(),
            "notes": "Submitted on manual retry", "updated_at": now_iso()}})
        await _event(app_id, user_id, "SUBMITTED", "Submitted on manual retry")
    elif result.status == "ACTION_REQUIRED":
        await db.applications.update_one({"id": app_id}, {"$set": {
            "status": "ACTION_REQUIRED", "submission_status": "action_required",
            "notes": result.message, "updated_at": now_iso()}})
        await _event(app_id, user_id, "ACTION_REQUIRED", result.message)
    else:
        await db.applications.update_one({"id": app_id}, {"$set": {
            "status": "FAILED", "submission_status": "failed",
            "notes": result.message, "updated_at": now_iso()}})
        await _event(app_id, user_id, "FAILED", result.message)
    await _audit(user_id, "RETRY_APPLICATION", result.status, application_id=app_id)
    return True
