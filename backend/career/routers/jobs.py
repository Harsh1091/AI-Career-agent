from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional

from ..database import db
from ..security import get_current_user
from ..connectors.registry import connector_info

router = APIRouter(prefix="/api/v1", tags=["jobs"])


@router.get("/connectors")
async def list_connectors(user: dict = Depends(get_current_user)):
    return {"connectors": connector_info()}


@router.get("/jobs")
async def list_jobs(
    user: dict = Depends(get_current_user),
    platform: Optional[str] = None,
    remote: Optional[str] = None,
    min_score: int = 0,
    role: Optional[str] = None,
    location: Optional[str] = None,
    posted_within: Optional[str] = None,
    only_matches: bool = False,
    sort: str = "match",
    limit: int = 200,
):
    matches = await db.job_matches.find({"candidate_id": user["id"]}).to_list(1000)
    match_by_job = {m["job_id"]: m for m in matches}

    job_ids = list(match_by_job.keys())
    if not job_ids:
        return {"jobs": [], "total": 0}
    jobs = await db.jobs.find({"id": {"$in": job_ids}}, {"_id": 0}).to_list(1000)

    out = []
    window_limit = {"24h": 1, "3d": 3, "7d": 7, "30d": 30}.get(posted_within or "", 9999)
    for job in jobs:
        m = match_by_job.get(job["id"])
        if not m:
            continue
        score = m.get("match_score", 0)
        if platform and job.get("platform") != platform:
            continue
        if remote and job.get("remote") != remote:
            continue
        if score < min_score:
            continue
        if only_matches and not m.get("eligible"):
            continue
        if role and role.lower() not in job.get("title", "").lower():
            continue
        if location and location.lower() not in job.get("location", "").lower():
            continue
        if job.get("posted_days_ago", 0) > window_limit:
            continue
        out.append({**job, "match_score": score, "breakdown": m.get("breakdown", {}),
                    "matched_skills": m.get("matched_skills", []), "missing_skills": m.get("missing_skills", []),
                    "explanation": m.get("explanation", ""), "eligible": m.get("eligible", False)})

    if sort == "match":
        out.sort(key=lambda x: -x["match_score"])
    elif sort == "recent":
        out.sort(key=lambda x: x.get("posted_days_ago", 0))
    return {"jobs": out[:limit], "total": len(out)}


@router.get("/jobs/{job_id}")
async def get_job(job_id: str, user: dict = Depends(get_current_user)):
    job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    m = await db.job_matches.find_one({"candidate_id": user["id"], "job_id": job_id}, {"_id": 0})
    return {"job": job, "match": m}


@router.post("/matching/analyze")
async def analyze_match(payload: dict, user: dict = Depends(get_current_user)):
    """On-demand match analysis for a single job (deterministic engine)."""
    from ..matching import compute_match
    from ..models import CandidateProfile
    job_id = payload.get("job_id")
    job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    pdoc = await db.candidate_profiles.find_one({"user_id": user["id"]})
    if not pdoc:
        raise HTTPException(status_code=400, detail="No profile")
    cfg = await db.scoring_config.find_one({"_id": "default"})
    weights = cfg.get("weights") if cfg else None
    result = compute_match(CandidateProfile(**pdoc["profile"]), job, weights)
    return result


@router.get("/scoring-config")
async def get_scoring(user: dict = Depends(get_current_user)):
    from ..matching import DEFAULT_WEIGHTS
    cfg = await db.scoring_config.find_one({"_id": "default"})
    return {"weights": (cfg or {}).get("weights") or DEFAULT_WEIGHTS}
