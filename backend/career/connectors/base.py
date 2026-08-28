"""JobPlatformConnector abstraction (sections 2, 3, 15, 17, 56).

The rest of the application MUST NOT care where a job came from. Every connector
returns normalized Job objects and reports its own capabilities. Platform
automation safety: connectors never bypass CAPTCHA/MFA/anti-bot. When a platform
requires a human step, the application is marked ACTION_REQUIRED.
"""
from abc import ABC, abstractmethod
from enum import Enum
from dataclasses import dataclass, field


class Capability(str, Enum):
    JOB_SEARCH = "JOB_SEARCH"
    JOB_DETAILS = "JOB_DETAILS"
    APPLICATION_FORM = "APPLICATION_FORM"
    APPLICATION_SUBMISSION = "APPLICATION_SUBMISSION"
    APPLICATION_STATUS = "APPLICATION_STATUS"


@dataclass
class RateLimit:
    requests_per_minute: int = 60
    requests_per_hour: int = 1000
    applications_per_day: int = 50


@dataclass
class SubmitResult:
    status: str  # SUBMITTED | FAILED | ACTION_REQUIRED
    message: str = ""
    error_code: str = ""
    retriable: bool = False
    external_status: str = ""
    submission_ref: str = field(default="")


class JobPlatformConnector(ABC):
    platform: str = "base"
    is_demo: bool = True
    capabilities: set = set()
    rate_limit: RateLimit = RateLimit()

    def supports(self, cap: Capability) -> bool:
        return cap in self.capabilities

    @abstractmethod
    def search_jobs(self, query: dict) -> list[dict]:
        ...

    @abstractmethod
    def get_job_details(self, external_id: str) -> dict | None:
        ...

    def prepare_application(self, job: dict, candidate: dict) -> dict:
        """Deterministic field mapping for the application form."""
        return {
            "full_name": candidate.get("full_name", ""),
            "email": candidate.get("email", ""),
            "phone": candidate.get("phone", ""),
            "resume_ref": candidate.get("resume_ref", ""),
            "cover_letter": candidate.get("cover_letter", ""),
        }

    @abstractmethod
    def submit_application(self, job: dict, application_data: dict) -> SubmitResult:
        ...

    def get_application_status(self, submission_ref: str) -> str:
        return "SUBMITTED"
