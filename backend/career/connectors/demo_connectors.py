"""Concrete demo connectors + MockConnector (sections 3, 15, 56).

Capabilities vary per platform to demonstrate the abstraction:
- LinkedIn / Indeed: no APPLICATION_SUBMISSION -> always ACTION_REQUIRED (user must
  finish on the platform; we never bypass login/anti-bot).
- Naukri: supports submission but frequently returns ACTION_REQUIRED (MFA/login challenge).
- Greenhouse / Lever (ATS): full submission support -> mostly SUCCESS.
All data is DEMO DATA and never performs a real external submission.
"""
import random
from datetime import datetime, timezone, timedelta

from .base import JobPlatformConnector, Capability, RateLimit, SubmitResult
from .demo_data import DEMO_JOBS


def _posted_at(days_ago: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()


def _normalize(raw: dict) -> dict:
    return {
        "external_id": raw["external_id"],
        "platform": raw["platform"],
        "title": raw["title"],
        "company": raw["company"],
        "location": raw["location"],
        "remote": raw.get("remote", "onsite"),
        "description": raw.get("description", ""),
        "requirements": raw.get("requirements", []),
        "skills": raw.get("skills", []),
        "required_skills": raw.get("required_skills", raw.get("skills", [])),
        "salary_min": raw.get("salary_min"),
        "salary_max": raw.get("salary_max"),
        "employment_type": raw.get("employment_type", "full-time"),
        "url": f"https://{raw['platform']}.demo/jobs/{raw['external_id']}",
        "posted_at": _posted_at(raw.get("posted_days_ago", 0)),
        "posted_days_ago": raw.get("posted_days_ago", 0),
        "experience_min": raw.get("experience_min", 0),
        "experience_max": raw.get("experience_max", 3),
        "education": raw.get("education", "bachelor"),
        "seniority": raw.get("seniority", "entry"),
        "is_demo": True,
    }


class DemoConnector(JobPlatformConnector):
    is_demo = True
    submit_success_rate = 0.8
    action_required_rate = 0.1

    def _pool(self) -> list[dict]:
        return [_normalize(j) for j in DEMO_JOBS if j["platform"] == self.platform]

    def search_jobs(self, query: dict) -> list[dict]:
        if not self.supports(Capability.JOB_SEARCH):
            return []
        jobs = self._pool()
        q = (query or {}).get("keywords", "").lower().strip()
        if q:
            toks = [t for t in q.split() if len(t) > 2]
            jobs = [j for j in jobs if any(
                t in (j["title"] + " " + " ".join(j["skills"])).lower() for t in toks
            )] or jobs
        return jobs

    def get_job_details(self, external_id: str) -> dict | None:
        for j in self._pool():
            if j["external_id"] == external_id:
                return j
        return None

    def submit_application(self, job: dict, application_data: dict) -> SubmitResult:
        ref = f"{self.platform}-sub-{random.randint(100000, 999999)}"
        if not self.supports(Capability.APPLICATION_SUBMISSION):
            return SubmitResult(
                status="ACTION_REQUIRED",
                message=f"{self.platform.title()} requires you to complete this application on the platform "
                        f"(login / apply page). Automation paused for safety.",
                error_code="MANUAL_APPLY_REQUIRED",
            )
        roll = random.random()
        if roll < self.submit_success_rate:
            return SubmitResult(status="SUBMITTED", message="Application submitted via ATS.",
                                external_status="applied", submission_ref=ref)
        elif roll < self.submit_success_rate + self.action_required_rate:
            return SubmitResult(
                status="ACTION_REQUIRED",
                message="Platform presented an additional verification step (MFA/login challenge). "
                        "Complete it to continue — we never bypass security checks.",
                error_code="VERIFICATION_REQUIRED", submission_ref=ref)
        else:
            return SubmitResult(status="FAILED", message="Temporary error submitting application.",
                                error_code="TEMPORARY_ERROR", retriable=True, submission_ref=ref)


class LinkedInConnector(DemoConnector):
    platform = "linkedin"
    capabilities = {Capability.JOB_SEARCH, Capability.JOB_DETAILS,
                    Capability.APPLICATION_FORM, Capability.APPLICATION_STATUS}
    rate_limit = RateLimit(30, 500, 20)


class NaukriConnector(DemoConnector):
    platform = "naukri"
    capabilities = {Capability.JOB_SEARCH, Capability.JOB_DETAILS, Capability.APPLICATION_FORM,
                    Capability.APPLICATION_SUBMISSION, Capability.APPLICATION_STATUS}
    submit_success_rate = 0.55
    action_required_rate = 0.3
    rate_limit = RateLimit(40, 600, 30)


class IndeedConnector(DemoConnector):
    platform = "indeed"
    capabilities = {Capability.JOB_SEARCH, Capability.JOB_DETAILS, Capability.APPLICATION_STATUS}
    rate_limit = RateLimit(40, 600, 25)


class GreenhouseConnector(DemoConnector):
    platform = "greenhouse"
    capabilities = {Capability.JOB_SEARCH, Capability.JOB_DETAILS, Capability.APPLICATION_FORM,
                    Capability.APPLICATION_SUBMISSION, Capability.APPLICATION_STATUS}
    submit_success_rate = 0.9
    action_required_rate = 0.05
    rate_limit = RateLimit(60, 1000, 50)


class LeverConnector(DemoConnector):
    platform = "lever"
    capabilities = {Capability.JOB_SEARCH, Capability.JOB_DETAILS, Capability.APPLICATION_FORM,
                    Capability.APPLICATION_SUBMISSION, Capability.APPLICATION_STATUS}
    submit_success_rate = 0.88
    action_required_rate = 0.07
    rate_limit = RateLimit(60, 1000, 50)


class MockConnector(DemoConnector):
    """Deterministic-ish connector for testing the full application engine."""
    platform = "mock"
    capabilities = {Capability.JOB_SEARCH, Capability.JOB_DETAILS, Capability.APPLICATION_FORM,
                    Capability.APPLICATION_SUBMISSION, Capability.APPLICATION_STATUS}

    def _pool(self) -> list[dict]:
        return [_normalize({**j, "platform": "mock"}) for j in DEMO_JOBS[:3]]
