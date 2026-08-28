import uuid
from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field, EmailStr, ConfigDict, field_validator


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id() -> str:
    return str(uuid.uuid4())


# ---------- Auth ----------
class RegisterInput(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=6)


class LoginInput(BaseModel):
    email: EmailStr
    password: str


# ---------- Candidate Profile (AI extraction schema, section 8) ----------
class Personal(BaseModel):
    model_config = ConfigDict(extra="ignore")
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    work_authorization: str = ""
    links: List[str] = Field(default_factory=list)


class Education(BaseModel):
    model_config = ConfigDict(extra="ignore")
    degree: str = ""
    field: str = ""
    university: str = ""
    graduation_year: str = ""
    gpa: str = ""


class Experience(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str = ""
    company: str = ""
    start: str = ""
    end: str = ""
    duration_months: int = 0
    description: str = ""


class Skills(BaseModel):
    model_config = ConfigDict(extra="ignore")
    technical: List[str] = Field(default_factory=list)
    programming_languages: List[str] = Field(default_factory=list)
    frameworks: List[str] = Field(default_factory=list)
    libraries: List[str] = Field(default_factory=list)
    databases: List[str] = Field(default_factory=list)
    cloud: List[str] = Field(default_factory=list)
    devops: List[str] = Field(default_factory=list)
    ai_ml: List[str] = Field(default_factory=list)
    soft: List[str] = Field(default_factory=list)

    def all(self) -> List[str]:
        out: List[str] = []
        for v in self.model_dump().values():
            out.extend(v)
        # dedup, preserve order, case-insensitive
        seen, res = set(), []
        for s in out:
            k = s.strip().lower()
            if k and k not in seen:
                seen.add(k)
                res.append(s.strip())
        return res


class Certification(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str = ""
    issuer: str = ""
    year: str = ""


class Project(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str = ""
    description: str = ""
    technologies: List[str] = Field(default_factory=list)


class Preferences(BaseModel):
    model_config = ConfigDict(extra="ignore")
    preferred_roles: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    remote_preference: str = "any"  # remote | hybrid | onsite | any
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    notice_period: str = ""
    job_type: str = "full-time"
    experience_level: str = "entry"  # entry | junior | mid


class CandidateProfile(BaseModel):
    model_config = ConfigDict(extra="ignore")
    personal: Personal = Field(default_factory=Personal)
    education: List[Education] = Field(default_factory=list)
    experience: List[Experience] = Field(default_factory=list)
    total_experience_years: float = 0.0
    skills: Skills = Field(default_factory=Skills)
    certifications: List[Certification] = Field(default_factory=list)
    projects: List[Project] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    preferences: Preferences = Field(default_factory=Preferences)


# ---------- Automation settings (section 12) ----------
class AutomationSettings(BaseModel):
    model_config = ConfigDict(extra="ignore")
    min_match_score: int = 50
    automation_on: bool = True
    auto_tailored_resume: bool = False
    auto_cover_letter: bool = True
    posted_within: str = "7d"  # 24h | 3d | 7d | 30d
    preferred_locations: List[str] = Field(default_factory=list)
    preferred_companies: List[str] = Field(default_factory=list)
    excluded_companies: List[str] = Field(default_factory=list)
    max_applications_per_day: int = 25

    @field_validator("min_match_score")
    @classmethod
    def _score_range(cls, v):
        if not 0 <= v <= 100:
            raise ValueError("min_match_score must be between 0 and 100")
        return v

    @field_validator("max_applications_per_day")
    @classmethod
    def _per_day_range(cls, v):
        if not 1 <= v <= 200:
            raise ValueError("max_applications_per_day must be between 1 and 200")
        return v

    @field_validator("posted_within")
    @classmethod
    def _window_enum(cls, v):
        if v not in {"24h", "3d", "7d", "30d"}:
            raise ValueError("posted_within must be one of 24h, 3d, 7d, 30d")
        return v


# ---------- Application states (section 10) ----------
APPLICATION_STATES = [
    "DISCOVERED", "MATCHED", "QUEUED", "PREPARING", "READY", "SUBMITTING",
    "SUBMITTED", "FAILED", "ACTION_REQUIRED", "REJECTED", "INTERVIEW", "OFFER",
]
