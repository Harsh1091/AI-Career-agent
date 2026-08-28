import uuid
import hashlib
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Body

from ..database import db
from ..security import get_current_user
from ..config import settings
from ..models import CandidateProfile, AutomationSettings, Preferences, new_id, now_iso
from ..resume_engine import extract_text, validate_file
from ..ai.agents import extract_profile, tailor_resume
from ..matching import compute_match
from .. import storage

router = APIRouter(prefix="/api/v1", tags=["profile"])


async def _get_profile_doc(user_id: str):
    return await db.candidate_profiles.find_one({"user_id": user_id}, {"_id": 0})


@router.post("/resumes")
async def upload_resume(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    data = await file.read()
    err = validate_file(file.filename, file.content_type, len(data), settings.MAX_UPLOAD_BYTES)
    if err:
        raise HTTPException(status_code=400, detail=err)

    ext = file.filename.rsplit(".", 1)[-1].lower()
    file_hash = hashlib.sha256(data).hexdigest()
    object_key = f"{settings.APP_NAME}/resumes/{user['id']}/{uuid.uuid4()}.{ext}"
    stored = False
    try:
        result = storage.put_object(object_key, data, file.content_type or "application/octet-stream")
        object_key = result.get("path", object_key)
        stored = True
    except Exception:
        stored = False  # storage optional in prototype; DB is source of truth

    resume_id = new_id()
    await db.resumes.insert_one({
        "id": resume_id, "user_id": user["id"], "original_filename": file.filename,
        "object_key": object_key, "content_type": file.content_type, "size": len(data),
        "hash": file_hash, "stored": stored, "is_deleted": False, "created_at": now_iso(),
    })

    text = extract_text(data, file.filename, file.content_type)
    if not text or len(text.strip()) < 20:
        raise HTTPException(status_code=422, detail="Could not read text from this file. Please upload a text-based PDF or DOCX.")

    profile, used_llm = await extract_profile(text, f"resume-{resume_id}")
    if not profile.personal.email:
        profile.personal.email = user.get("email", "")
    if not profile.personal.full_name:
        profile.personal.full_name = user.get("name", "")

    await db.ai_runs.insert_one({
        "id": new_id(), "user_id": user["id"], "agent": "ResumeAgent",
        "used_llm": used_llm, "resume_id": resume_id, "created_at": now_iso(),
    })

    await db.candidate_profiles.update_one(
        {"user_id": user["id"]},
        {"$set": {"user_id": user["id"], "profile": profile.model_dump(),
                  "resume_id": resume_id, "updated_at": now_iso()},
         "$setOnInsert": {"id": new_id(), "created_at": now_iso()}},
        upsert=True,
    )
    # ensure default automation settings exist
    if not await db.automation_settings.find_one({"user_id": user["id"]}):
        await db.automation_settings.insert_one({
            "id": new_id(), "user_id": user["id"],
            "settings": AutomationSettings().model_dump(), "created_at": now_iso()})

    return {"resume_id": resume_id, "used_llm": used_llm, "profile": profile.model_dump()}


@router.get("/profile")
async def get_profile(user: dict = Depends(get_current_user)):
    doc = await _get_profile_doc(user["id"])
    if not doc:
        return {"exists": False, "profile": None}
    return {"exists": True, "profile": doc.get("profile"), "resume_id": doc.get("resume_id")}


@router.patch("/profile")
async def update_profile(profile: dict = Body(...), user: dict = Depends(get_current_user)):
    try:
        validated = CandidateProfile(**profile)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid profile: {e}")
    await db.candidate_profiles.update_one(
        {"user_id": user["id"]},
        {"$set": {"user_id": user["id"], "profile": validated.model_dump(), "updated_at": now_iso()},
         "$setOnInsert": {"id": new_id(), "created_at": now_iso()}},
        upsert=True,
    )
    return {"profile": validated.model_dump()}


@router.post("/resumes/tailor")
async def tailor_resume_for_job(payload: dict = Body(...), user: dict = Depends(get_current_user)):
    """ResumeOptimizationAgent: rewrite the resume for a specific job and re-score
    to show the lift in match from better alignment."""
    job_id = payload.get("job_id")
    job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    pdoc = await db.candidate_profiles.find_one({"user_id": user["id"]})
    if not pdoc:
        raise HTTPException(status_code=400, detail="Upload a resume first")
    profile = CandidateProfile(**pdoc["profile"])
    cfg = await db.scoring_config.find_one({"_id": "default"})
    weights = cfg.get("weights") if cfg else None

    tailored = await tailor_resume(profile, job, f"tailor-{job_id}-{user['id']}")
    before = compute_match(profile, job, weights)
    after = compute_match(profile, job, weights, tailored_text=tailored)
    optimized = max(before["match_score"], after["match_score"])
    return {
        "job_id": job_id,
        "tailored_resume": tailored,
        "original_score": before["match_score"],
        "optimized_score": optimized,
        "breakdown": after["breakdown"],
    }



@router.get("/preferences")
async def get_preferences(user: dict = Depends(get_current_user)):
    doc = await _get_profile_doc(user["id"])
    prefs = (doc or {}).get("profile", {}).get("preferences") if doc else None
    return {"preferences": prefs or Preferences().model_dump()}


@router.patch("/preferences")
async def update_preferences(preferences: dict = Body(...), user: dict = Depends(get_current_user)):
    try:
        validated = Preferences(**preferences)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid preferences: {e}")
    existing = await db.candidate_profiles.find_one({"user_id": user["id"]})
    if existing and existing.get("profile"):
        await db.candidate_profiles.update_one(
            {"user_id": user["id"]},
            {"$set": {"profile.preferences": validated.model_dump(), "updated_at": now_iso()}},
        )
    else:
        # no resume yet: create a full default profile with these preferences
        base = CandidateProfile()
        base.preferences = validated
        await db.candidate_profiles.update_one(
            {"user_id": user["id"]},
            {"$set": {"user_id": user["id"], "profile": base.model_dump(), "updated_at": now_iso()},
             "$setOnInsert": {"id": new_id(), "created_at": now_iso()}},
            upsert=True,
        )
    return {"preferences": validated.model_dump()}


@router.get("/settings")
async def get_settings(user: dict = Depends(get_current_user)):
    doc = await db.automation_settings.find_one({"user_id": user["id"]}, {"_id": 0})
    return {"settings": (doc or {}).get("settings") or AutomationSettings().model_dump()}


@router.patch("/settings")
async def update_settings(payload: dict = Body(...), user: dict = Depends(get_current_user)):
    try:
        validated = AutomationSettings(**payload)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid settings: {e}")
    await db.automation_settings.update_one(
        {"user_id": user["id"]},
        {"$set": {"user_id": user["id"], "settings": validated.model_dump(), "updated_at": now_iso()},
         "$setOnInsert": {"id": new_id(), "created_at": now_iso()}},
        upsert=True,
    )
    return {"settings": validated.model_dump()}
