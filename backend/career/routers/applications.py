from fastapi import APIRouter, Depends, HTTPException, Response, Query
from fastapi.responses import StreamingResponse
from collections import Counter
import asyncio
import json

from ..database import db
from ..security import get_current_user, decode_token
from .. import workflow
from ..export import to_xlsx, to_csv

router = APIRouter(prefix="/api/v1", tags=["applications"])


# ---------------- Automation control ----------------
@router.post("/jobs/search")
async def start_search(user: dict = Depends(get_current_user)):
    pdoc = await db.candidate_profiles.find_one({"user_id": user["id"]})
    if not pdoc:
        raise HTTPException(status_code=400, detail="Upload a resume first")
    started = workflow.launch(user["id"], "discovery")
    wf = await db.workflows.find_one({"user_id": user["id"], "type": "discovery"}, {"_id": 0})
    return {"started": started, "workflow_id": (wf or {}).get("workflow_id"), "type": "discovery"}


@router.post("/automation/start")
async def start_automation(user: dict = Depends(get_current_user)):
    eligible = await db.job_matches.find({"candidate_id": user["id"], "eligible": True}, {"_id": 0, "job_id": 1}).to_list(1000)
    if not eligible:
        raise HTTPException(status_code=400, detail="No eligible matches. Run job search first.")
    applied_job_ids = set(
        a["job_id"] for a in await db.applications.find({"candidate_id": user["id"]}, {"_id": 0, "job_id": 1}).to_list(2000)
    )
    new_eligible = [m for m in eligible if m["job_id"] not in applied_job_ids]
    if not new_eligible:
        raise HTTPException(status_code=400, detail="All eligible jobs already have applications. Run a new search or lower your match threshold.")
    workflow.set_control(user["id"], paused=False, stopped=False)
    started = workflow.launch(user["id"], "automation")
    return {"started": started, "type": "automation", "new_eligible": len(new_eligible)}


@router.post("/automation/pause")
async def pause_automation(user: dict = Depends(get_current_user)):
    workflow.set_control(user["id"], paused=True)
    return {"paused": True}


@router.post("/automation/resume")
async def resume_automation(user: dict = Depends(get_current_user)):
    workflow.set_control(user["id"], paused=False)
    return {"paused": False}


@router.post("/automation/stop")
async def stop_automation(user: dict = Depends(get_current_user)):
    workflow.set_control(user["id"], stopped=True, paused=False)
    return {"stopped": True}


@router.get("/automation/status")
async def automation_status(user: dict = Depends(get_current_user)):
    disc = await db.workflows.find_one({"user_id": user["id"], "type": "discovery"}, {"_id": 0})
    auto = await db.workflows.find_one({"user_id": user["id"], "type": "automation"}, {"_id": 0})
    ctrl = workflow._ctrl(user["id"])
    return {"discovery": disc, "automation": auto, "control": ctrl}


# ---------------- Applications / tracker ----------------
@router.get("/applications")
async def list_applications(user: dict = Depends(get_current_user), status: str = None):
    q = {"candidate_id": user["id"]}
    if status:
        q["status"] = status
    apps = await db.applications.find(q, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return {"applications": apps, "total": len(apps)}


@router.get("/applications/{app_id}")
async def get_application(app_id: str, user: dict = Depends(get_current_user)):
    app = await db.applications.find_one({"id": app_id, "candidate_id": user["id"]}, {"_id": 0})
    if not app:
        raise HTTPException(status_code=404, detail="Not found")
    events = await db.application_events.find({"application_id": app_id}, {"_id": 0}).sort("created_at", 1).to_list(200)
    return {"application": app, "events": events}


@router.post("/applications/{app_id}/retry")
async def retry_application(app_id: str, user: dict = Depends(get_current_user)):
    ok = await workflow.retry_application(user["id"], app_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Cannot retry this application")
    app = await db.applications.find_one({"id": app_id}, {"_id": 0})
    return {"application": app}


@router.patch("/applications/{app_id}/status")
async def set_application_status(app_id: str, payload: dict, user: dict = Depends(get_current_user)):
    from ..models import APPLICATION_STATES, now_iso
    new_status = payload.get("status")
    if new_status not in APPLICATION_STATES:
        raise HTTPException(status_code=400, detail="Invalid status")
    app = await db.applications.find_one({"id": app_id, "candidate_id": user["id"]})
    if not app:
        raise HTTPException(status_code=404, detail="Not found")
    await db.applications.update_one({"id": app_id}, {"$set": {"status": new_status, "updated_at": now_iso()}})
    await db.application_events.insert_one({
        "id": __import__("uuid").uuid4().hex, "application_id": app_id, "candidate_id": user["id"],
        "status": new_status, "message": payload.get("note", "Status updated manually"), "created_at": now_iso()})
    return {"ok": True}


# ---------------- Dashboard + analytics ----------------
async def _dashboard_metrics(uid: str) -> dict:
    total_jobs = await db.jobs.count_documents({})
    discovered = await db.job_matches.count_documents({"candidate_id": uid})
    matching = await db.job_matches.count_documents({"candidate_id": uid, "eligible": True})
    apps = await db.applications.find({"candidate_id": uid}, {"_id": 0, "status": 1}).to_list(2000)
    by_status = Counter(a["status"] for a in apps)
    submitted = by_status.get("SUBMITTED", 0) + by_status.get("INTERVIEW", 0) + by_status.get("OFFER", 0)
    pending = by_status.get("QUEUED", 0) + by_status.get("PREPARING", 0) + by_status.get("READY", 0) + by_status.get("SUBMITTING", 0)
    return {
        "jobs_found": discovered,
        "total_market_jobs": total_jobs,
        "matches": matching,
        "applications": submitted,
        "pending": pending,
        "action_required": by_status.get("ACTION_REQUIRED", 0),
        "failed": by_status.get("FAILED", 0),
        "interviews": by_status.get("INTERVIEW", 0),
        "rejected": by_status.get("REJECTED", 0),
        "offers": by_status.get("OFFER", 0),
        "status_breakdown": dict(by_status),
    }


@router.get("/dashboard")
async def dashboard(user: dict = Depends(get_current_user)):
    return await _dashboard_metrics(user["id"])


@router.get("/stream")
async def stream(token: str = Query(...)):
    """Server-Sent Events: pushes live workflow status + dashboard metrics.
    Auth via query token because EventSource cannot send headers."""
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise ValueError("bad type")
        uid = payload["sub"]
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

    async def gen():
        while True:
            try:
                disc = await db.workflows.find_one({"user_id": uid, "type": "discovery"}, {"_id": 0})
                auto = await db.workflows.find_one({"user_id": uid, "type": "automation"}, {"_id": 0})
                metrics = await _dashboard_metrics(uid)
                data = {"discovery": disc, "automation": auto, "metrics": metrics, "control": workflow._ctrl(uid)}
                yield f"data: {json.dumps(data, default=str)}\n\n"
            except Exception:
                yield 'data: {"error": true}\n\n'
            await asyncio.sleep(1)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"})


@router.get("/analytics")
async def analytics(user: dict = Depends(get_current_user)):
    uid = user["id"]
    apps = await db.applications.find({"candidate_id": uid}, {"_id": 0}).to_list(2000)
    matches = await db.job_matches.find({"candidate_id": uid}, {"_id": 0}).to_list(2000)
    by_status = Counter(a["status"] for a in apps)
    submitted = sum(by_status.get(s, 0) for s in ["SUBMITTED", "INTERVIEW", "OFFER", "REJECTED"])
    interviews = by_status.get("INTERVIEW", 0)
    offers = by_status.get("OFFER", 0)

    # match distribution buckets
    buckets = {"50-59": 0, "60-69": 0, "70-79": 0, "80-89": 0, "90-100": 0, "<50": 0}
    for m in matches:
        s = m.get("match_score", 0)
        if s < 50:
            buckets["<50"] += 1
        elif s < 60:
            buckets["50-59"] += 1
        elif s < 70:
            buckets["60-69"] += 1
        elif s < 80:
            buckets["70-79"] += 1
        elif s < 90:
            buckets["80-89"] += 1
        else:
            buckets["90-100"] += 1

    top_companies = Counter(a["company"] for a in apps).most_common(6)
    top_roles = Counter(a["title"] for a in apps).most_common(6)
    skill_counter = Counter()
    for a in apps:
        for s in a.get("matched_skills", []):
            skill_counter[s] += 1
    avg_score = round(sum(m.get("match_score", 0) for m in matches) / len(matches), 1) if matches else 0

    # applications per day
    from collections import defaultdict
    per_day = defaultdict(int)
    for a in apps:
        if a.get("applied_at"):
            per_day[a["applied_at"][:10]] += 1

    return {
        "applications_total": submitted,
        "interviews": interviews,
        "offers": offers,
        "rejected": by_status.get("REJECTED", 0),
        "interview_rate": round(interviews / submitted * 100, 1) if submitted else 0,
        "offer_rate": round(offers / submitted * 100, 1) if submitted else 0,
        "response_rate": round((interviews + offers + by_status.get("REJECTED", 0)) / submitted * 100, 1) if submitted else 0,
        "avg_match_score": avg_score,
        "match_distribution": buckets,
        "top_companies": [{"name": n, "count": c} for n, c in top_companies],
        "top_roles": [{"name": n, "count": c} for n, c in top_roles],
        "top_skills": [{"name": n, "count": c} for n, c in skill_counter.most_common(10)],
        "applications_per_day": [{"date": d, "count": c} for d, c in sorted(per_day.items())],
    }


@router.get("/career-intelligence")
async def career_intelligence(user: dict = Depends(get_current_user)):
    uid = user["id"]
    pdoc = await db.candidate_profiles.find_one({"user_id": uid})
    if not pdoc:
        raise HTTPException(status_code=400, detail="No profile")
    profile = pdoc["profile"]
    cand_skills = set()
    for v in profile.get("skills", {}).values():
        if isinstance(v, list):
            cand_skills.update(s.lower() for s in v)

    matches = await db.job_matches.find({"candidate_id": uid}, {"_id": 0}).to_list(2000)
    demand = Counter()
    gap = Counter()
    for m in matches:
        for s in m.get("matched_skills", []):
            demand[s] += 1
        for s in m.get("missing_skills", []):
            demand[s] += 1
            gap[s] += 1

    jobs = await db.jobs.find({}, {"_id": 0}).to_list(1000)
    role_counter = Counter(j["title"] for j in jobs)
    strong = [s for s in profile.get("skills", {}).get("programming_languages", []) +
              profile.get("skills", {}).get("frameworks", []) +
              profile.get("skills", {}).get("databases", [])][:8]

    return {
        "current_role": (profile.get("preferences", {}).get("preferred_roles") or ["Software Engineer"])[0],
        "strengths": strong,
        "skill_gaps": [{"name": n, "demand": c} for n, c in gap.most_common(8)],
        "recommended_skills": [n for n, _ in gap.most_common(6)],
        "most_demanded": [{"name": n, "count": c} for n, c in demand.most_common(10)],
        "top_roles_for_you": [{"name": n, "count": c} for n, c in role_counter.most_common(6)],
        "career_paths": ["Backend Engineer", "Full Stack Engineer", "Platform Engineer", "ML Engineer"],
    }


# ---------------- Export ----------------
@router.get("/export/applications")
async def export_applications(format: str = "xlsx", user: dict = Depends(get_current_user)):
    apps = await db.applications.find({"candidate_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(2000)
    if format == "csv":
        data = to_csv(apps)
        return Response(content=data, media_type="text/csv",
                        headers={"Content-Disposition": "attachment; filename=applications.csv"})
    data = to_xlsx(apps)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=applications.xlsx"})


@router.get("/audit-log")
async def audit_log(user: dict = Depends(get_current_user), limit: int = 100):
    logs = await db.audit_log.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(limit)
    return {"logs": logs}
