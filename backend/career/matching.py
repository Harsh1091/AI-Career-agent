"""Matching engine (section 7). Combines semantic similarity, skill matching,
experience, education, location, role similarity, seniority and required-skill
coverage into a 0-100 score with an explanation. Weights are configurable and
stored in the database (scoring_config collection)."""

from .ai.embeddings import embeddings
from .models import CandidateProfile

DEFAULT_WEIGHTS = {
    "skill": 0.28,
    "semantic": 0.18,
    "experience": 0.15,
    "role": 0.13,
    "coverage": 0.11,
    "education": 0.07,
    "location": 0.05,
    "seniority": 0.03,
}

SENIORITY_RANK = {"intern": 0, "entry": 1, "junior": 1, "mid": 2, "senior": 3, "lead": 4, "staff": 5}
EDU_RANK = {"": 0, "diploma": 1, "bachelor": 2, "b.tech": 2, "b.e": 2, "master": 3, "m.tech": 3, "phd": 4}


def _norm(items):
    return {str(s).strip().lower() for s in items if str(s).strip()}


def _profile_skills(profile: CandidateProfile):
    return _norm(profile.skills.all())


def profile_to_text(profile: CandidateProfile) -> str:
    parts = [
        " ".join(profile.skills.all()),
        " ".join(e.title + " " + e.company + " " + e.description for e in profile.experience),
        " ".join(p.name + " " + p.description + " " + " ".join(p.technologies) for p in profile.projects),
        " ".join(profile.preferences.preferred_roles),
        " ".join(ed.degree + " " + ed.field for ed in profile.education),
    ]
    return " ".join(parts)


def job_to_text(job: dict) -> str:
    return " ".join([
        job.get("title", ""), job.get("company", ""),
        " ".join(job.get("skills", [])), " ".join(job.get("requirements", [])),
        job.get("description", ""),
    ])


def _edu_rank(profile: CandidateProfile) -> int:
    best = 0
    for e in profile.education:
        d = (e.degree or "").lower()
        for k, v in EDU_RANK.items():
            if k and k in d:
                best = max(best, v)
    return best


def compute_match(profile: CandidateProfile, job: dict, weights: dict | None = None, tailored_text: str = "") -> dict:
    w = weights or DEFAULT_WEIGHTS
    cand_skills = _profile_skills(profile)
    job_skills = _norm(job.get("skills", []))
    req_skills = _norm(job.get("required_skills", []) or job.get("skills", []))

    matched = sorted([s for s in job.get("skills", []) if s.strip().lower() in cand_skills])
    missing = sorted([s for s in job.get("skills", []) if s.strip().lower() not in cand_skills])

    # 1. skill match
    skill_score = (len(job_skills & cand_skills) / len(job_skills)) if job_skills else 0.5
    # 2. semantic similarity (tailored resume text, if provided, improves alignment)
    prof_text = profile_to_text(profile)
    if tailored_text:
        prof_text = prof_text + " " + tailored_text
    semantic = embeddings.cosine(embeddings.embed(prof_text), embeddings.embed(job_to_text(job)))
    semantic = min(1.0, semantic * 1.6)  # scale, bag-of-words tends low
    # 3. experience
    cand_years = profile.total_experience_years
    jmin = job.get("experience_min", 0) or 0
    jmax = job.get("experience_max", jmin + 3)
    if cand_years >= jmin:
        experience = 1.0 if cand_years <= jmax + 1 else max(0.6, 1 - (cand_years - jmax) * 0.1)
    else:
        experience = max(0.3, 1 - (jmin - cand_years) * 0.25)
    # 4. education
    cand_edu = _edu_rank(profile)
    job_edu = EDU_RANK.get((job.get("education", "") or "").lower(), 0)
    education = 1.0 if cand_edu >= job_edu else max(0.5, 1 - (job_edu - cand_edu) * 0.2)
    # 5. location
    prefs_loc = _norm(profile.preferences.preferred_locations)
    jloc = (job.get("location", "") or "").lower()
    remote_ok = job.get("remote") in ("remote", "hybrid")
    if not prefs_loc:
        location = 0.85
    elif any(p in jloc or jloc in p for p in prefs_loc) or (remote_ok and profile.preferences.remote_preference in ("remote", "hybrid", "any")):
        location = 1.0
    else:
        location = 0.4
    # 6. role similarity
    roles = _norm(profile.preferences.preferred_roles) | _norm([e.title for e in profile.experience])
    jtitle = (job.get("title", "") or "").lower()
    role = 0.5
    if roles:
        role = max(
            [embeddings.cosine(embeddings.embed(r), embeddings.embed(jtitle)) for r in roles] + [0.0]
        )
        if any(tok in jtitle for r in roles for tok in r.split() if len(tok) > 3):
            role = max(role, 0.85)
        role = min(1.0, role * 1.3)
    # 7. seniority
    cand_sen = SENIORITY_RANK.get(profile.preferences.experience_level, 1)
    job_sen = SENIORITY_RANK.get((job.get("seniority", "entry") or "entry").lower(), 1)
    seniority = max(0.4, 1 - abs(cand_sen - job_sen) * 0.2)
    # 8. required coverage
    coverage = (len(req_skills & cand_skills) / len(req_skills)) if req_skills else skill_score

    breakdown = {
        "skill": round(skill_score * 100),
        "semantic": round(semantic * 100),
        "experience": round(experience * 100),
        "role": round(role * 100),
        "coverage": round(coverage * 100),
        "education": round(education * 100),
        "location": round(location * 100),
        "seniority": round(seniority * 100),
    }
    total = (
        skill_score * w["skill"] + semantic * w["semantic"] + experience * w["experience"]
        + role * w["role"] + coverage * w["coverage"] + education * w["education"]
        + location * w["location"] + seniority * w["seniority"]
    )
    score = max(0, min(100, round(total * 100)))
    return {
        "match_score": score,
        "breakdown": breakdown,
        "matched_skills": matched,
        "missing_skills": missing,
        "explanation": _explain(score, breakdown, missing),
    }


def _explain(score, b, missing) -> str:
    top = sorted(b.items(), key=lambda x: -x[1])[:3]
    strong = ", ".join(f"{k} {v}%" for k, v in top)
    gap = f" Gaps: {', '.join(missing[:4])}." if missing else ""
    return f"{score}% match. Strongest: {strong}.{gap}"
