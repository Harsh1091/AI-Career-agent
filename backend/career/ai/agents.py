"""Logical AI agents (section 26).

ResumeAgent          -> structured resume extraction (LLM + deterministic fallback)
CoverLetterAgent     -> tailored cover letter generation (LLM)
CareerAgent          -> career intelligence (deterministic over profile + market)

Matching / job analysis live in career.matching and are deterministic to
control cost (section 27).
"""
import logging
from ..models import CandidateProfile
from .llm import llm
from .skills_vocab import SKILL_LOOKUP

logger = logging.getLogger("career.agents")

RESUME_SYSTEM = (
    "You are ResumeAgent, an expert technical recruiter and resume parser. "
    "Extract a structured candidate profile from raw resume text. "
    "Be accurate, never invent data. Classify skills into the correct buckets."
)

RESUME_PROMPT_TMPL = """Extract the candidate profile from the resume text below.

Return JSON with EXACTLY this shape (use empty strings/arrays when unknown):
{{
  "personal": {{"full_name":"","email":"","phone":"","location":"","work_authorization":"","links":[]}},
  "education": [{{"degree":"","field":"","university":"","graduation_year":"","gpa":""}}],
  "experience": [{{"title":"","company":"","start":"","end":"","duration_months":0,"description":""}}],
  "total_experience_years": 0,
  "skills": {{"technical":[],"programming_languages":[],"frameworks":[],"libraries":[],"databases":[],"cloud":[],"devops":[],"ai_ml":[],"soft":[]}},
  "certifications": [{{"name":"","issuer":"","year":""}}],
  "projects": [{{"name":"","description":"","technologies":[]}}],
  "achievements": [],
  "preferences": {{"preferred_roles":[],"preferred_locations":[],"remote_preference":"any","salary_min":null,"salary_max":null,"notice_period":"","job_type":"full-time","experience_level":"entry"}}
}}

RESUME TEXT:
\"\"\"
{text}
\"\"\""""


async def extract_profile(text: str, session_id: str) -> tuple[CandidateProfile, bool]:
    """Returns (profile, used_llm)."""
    data = None
    try:
        data = await llm.complete_json(session_id, RESUME_SYSTEM, RESUME_PROMPT_TMPL.format(text=text[:12000]))
    except Exception as e:
        logger.warning(f"LLM extraction failed, using fallback: {e}")

    if data:
        try:
            profile = CandidateProfile(**data)
            _infer_experience(profile)
            return profile, True
        except Exception as e:
            logger.warning(f"LLM output validation failed: {e}")

    return _fallback_extract(text), False


def _infer_experience(profile: CandidateProfile):
    if profile.total_experience_years <= 0 and profile.experience:
        months = sum(e.duration_months for e in profile.experience)
        if months:
            profile.total_experience_years = round(months / 12, 1)


def _fallback_extract(text: str) -> CandidateProfile:
    import re
    prof = CandidateProfile()
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    phone = re.search(r"(\+?\d[\d\s().-]{8,}\d)", text)
    prof.personal.email = email.group(0) if email else ""
    prof.personal.phone = phone.group(1).strip() if phone else ""
    # name = first non-empty line without special chars
    for line in text.splitlines():
        s = line.strip()
        if s and "@" not in s and not re.search(r"\d", s) and 3 <= len(s) <= 40:
            prof.personal.full_name = s
            break
    # skills by vocab
    low = text.lower()
    found = [canon for k, canon in SKILL_LOOKUP.items() if k in low]
    langs = {"python", "java", "javascript", "typescript", "c++", "c#", "go", "rust", "ruby", "php", "kotlin", "swift", "scala", "sql"}
    dbs = {"postgresql", "mysql", "mongodb", "redis", "elasticsearch", "cassandra", "dynamodb", "snowflake"}
    cloud = {"aws", "azure", "gcp"}
    devops = {"docker", "kubernetes", "terraform", "jenkins", "ci/cd", "nginx", "ansible"}
    aiml = {"tensorflow", "pytorch", "scikit-learn", "pandas", "numpy", "keras", "nlp", "machine learning", "deep learning", "llm"}
    for s in found:
        sl = s.lower()
        if sl in langs:
            prof.skills.programming_languages.append(s)
        elif sl in dbs:
            prof.skills.databases.append(s)
        elif sl in cloud:
            prof.skills.cloud.append(s)
        elif sl in devops:
            prof.skills.devops.append(s)
        elif sl in aiml:
            prof.skills.ai_ml.append(s)
        else:
            prof.skills.frameworks.append(s)
    prof.preferences.preferred_roles = ["Software Engineer"]
    return prof


COVER_SYSTEM = "You are CoverLetterAgent. Write concise, professional, tailored cover letters (max 180 words)."


async def generate_cover_letter(profile: CandidateProfile, job: dict, session_id: str) -> str:
    name = profile.personal.full_name or "the candidate"
    skills = ", ".join(profile.skills.all()[:10])
    prompt = (
        f"Write a tailored cover letter for {name} applying to '{job.get('title')}' at "
        f"{job.get('company')} ({job.get('location')}). Candidate key skills: {skills}. "
        f"Job needs: {', '.join(job.get('skills', [])[:8])}. Keep it under 180 words, no placeholders."
    )
    try:
        return (await llm.complete(session_id, COVER_SYSTEM, prompt)).strip()
    except Exception as e:
        logger.warning(f"Cover letter LLM failed: {e}")
        return (
            f"Dear Hiring Team at {job.get('company')},\n\n"
            f"I am excited to apply for the {job.get('title')} role. With hands-on experience in "
            f"{skills or 'modern software engineering'}, I am confident I can contribute quickly. "
            f"I would welcome the opportunity to discuss how my background aligns with your team's goals.\n\n"
            f"Best regards,\n{name}"
        )



RESUME_OPT_SYSTEM = (
    "You are ResumeOptimizationAgent. Rewrite a candidate's resume highlights to be tailored to a "
    "specific job, surfacing the most relevant skills and experience the candidate ACTUALLY has. "
    "Never invent skills the candidate does not possess. Output a short professional summary (2-3 lines) "
    "followed by 4-6 bullet highlights."
)


async def tailor_resume(profile: CandidateProfile, job: dict, session_id: str) -> str:
    cand_skills = profile.skills.all()
    relevant = [s for s in job.get("skills", []) if s.lower() in {c.lower() for c in cand_skills}]
    prompt = (
        f"Candidate: {profile.personal.full_name or 'Candidate'} · {profile.total_experience_years} yrs experience.\n"
        f"All skills: {', '.join(cand_skills[:25])}.\n"
        f"Experience: {'; '.join((e.title + ' at ' + e.company) for e in profile.experience[:4]) or 'projects & coursework'}.\n"
        f"Target role: {job.get('title')} at {job.get('company')}. Role emphasizes: {', '.join(job.get('skills', [])[:10])}.\n"
        f"Emphasize these overlapping strengths first: {', '.join(relevant) or ', '.join(cand_skills[:6])}.\n"
        f"Write a tailored resume summary + highlights for THIS role."
    )
    try:
        return (await llm.complete(session_id, RESUME_OPT_SYSTEM, prompt)).strip()
    except Exception as e:
        logger.warning(f"Resume tailoring LLM failed: {e}")
        rel = ", ".join(relevant) or ", ".join(cand_skills[:6])
        return (
            f"Professional Summary\n"
            f"Early-career engineer targeting {job.get('title')} at {job.get('company')}, with hands-on "
            f"strength in {rel}.\n\n"
            f"Highlights\n"
            + "\n".join(f"• Applied {s} to build and ship reliable software." for s in (relevant[:5] or cand_skills[:5]))
        )
