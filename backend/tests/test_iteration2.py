"""Iteration 2 backend tests: Google Sign-In guards, AI Tailored Resume, SSE live stream.
Plus a light regression on email/password auth and automation with auto_tailored_resume.
"""
import json
import os
import re
import sys
import time
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

sys.path.insert(0, os.path.dirname(__file__))
from make_resume import ensure_fixtures  # noqa: E402

frontend_env = dotenv_values("/app/frontend/.env")
base_url = os.environ.get("REACT_APP_BACKEND_URL") or frontend_env.get("REACT_APP_BACKEND_URL")
if not base_url:
    raise RuntimeError("REACT_APP_BACKEND_URL missing")
BASE_URL = base_url.rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="session")
def demo_credentials():
    p = Path("/app/memory/test_credentials.md")
    if not p.exists():
        pytest.skip("missing test_credentials.md")
    content = p.read_text()
    email = re.search(r"(?im)^\s*(?:[-*]\s*)?(?:\*\*)?email(?:\*\*)?\s*:\s*`?([^`\s]+)", content)
    pwd = re.search(r"(?im)^\s*(?:[-*]\s*)?(?:\*\*)?password(?:\*\*)?\s*:\s*`?([^`\s]+)", content)
    if not email or not pwd:
        pytest.skip("credentials not parseable")
    return {"email": email.group(1), "password": pwd.group(1)}


@pytest.fixture(scope="module")
def demo_session(demo_credentials):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json=demo_credentials, timeout=60)
    if r.status_code != 200:
        pytest.fail(f"demo login failed {r.status_code} {r.text[:300]}")
    tok = r.json()["access_token"]
    s.headers.update({"Authorization": f"Bearer {tok}"})
    s.token = tok
    return s


@pytest.fixture(scope="module")
def ready_demo(demo_session):
    """Ensure the demo account has a profile + discovered matches."""
    prof = demo_session.get(f"{API}/v1/profile", timeout=60).json()
    if not prof.get("exists") or not prof.get("profile"):
        pdf, _docx = ensure_fixtures()
        with open(pdf, "rb") as fh:
            r = demo_session.post(f"{API}/v1/resumes",
                                  files={"file": ("demo_resume.pdf", fh, "application/pdf")}, timeout=180)
        assert r.status_code == 200, r.text[:300]
    jobs = demo_session.get(f"{API}/v1/jobs", timeout=60).json()
    if not jobs.get("jobs"):
        r = demo_session.post(f"{API}/v1/jobs/search", timeout=60)
        assert r.status_code == 200, r.text[:300]
        for _ in range(60):
            time.sleep(2)
            st = demo_session.get(f"{API}/v1/automation/status", timeout=60).json()
            d = st.get("discovery") or {}
            if d.get("status") in ("completed", "failed"):
                break
        jobs = demo_session.get(f"{API}/v1/jobs", timeout=60).json()
    assert jobs.get("jobs"), "no job matches available for demo user"
    return demo_session, jobs["jobs"]


# ---------------- Google Sign-In backend guards ----------------
class TestGoogleSession:
    def test_no_session_id_returns_400(self):
        r = requests.post(f"{API}/auth/google/session", json={}, timeout=60)
        assert r.status_code == 400, f"{r.status_code} {r.text[:300]}"
        assert "session_id" in r.json().get("detail", "").lower()

    def test_no_body_at_all_returns_400(self):
        r = requests.post(f"{API}/auth/google/session", timeout=60)
        assert r.status_code == 400, f"{r.status_code} {r.text[:300]}"

    def test_invalid_session_header_returns_401(self):
        r = requests.post(f"{API}/auth/google/session", headers={"X-Session-ID": "invalid-" + uuid.uuid4().hex},
                          timeout=60)
        assert r.status_code == 401, f"{r.status_code} {r.text[:300]}"

    def test_invalid_session_in_body_returns_401(self):
        r = requests.post(f"{API}/auth/google/session", json={"session_id": "bogus-" + uuid.uuid4().hex}, timeout=60)
        assert r.status_code == 401, f"{r.status_code} {r.text[:300]}"


# ---------------- Regression: email/password auth still works ----------------
class TestAuthRegression:
    def test_login_returns_access_token_and_user(self, demo_credentials):
        s = requests.Session()
        r = s.post(f"{API}/auth/login", json=demo_credentials, timeout=60)
        assert r.status_code == 200, r.text[:300]
        d = r.json()
        assert d["token_type"] == "bearer"
        assert isinstance(d["access_token"], str) and len(d["access_token"]) > 20
        assert d["user"]["email"] == demo_credentials["email"].lower()
        assert "password_hash" not in d["user"]
        me = s.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {d['access_token']}"}, timeout=60)
        assert me.status_code == 200
        assert me.json()["email"] == demo_credentials["email"].lower()

    def test_register_still_works(self):
        s = requests.Session()
        email = f"TEST_it2_{uuid.uuid4().hex[:8]}@example.com"
        r = s.post(f"{API}/auth/register", json={"name": "TEST It2", "email": email, "password": "Test1234!"},
                   timeout=60)
        assert r.status_code == 200, r.text[:300]
        d = r.json()
        assert "access_token" in d and d["user"]["email"] == email.lower()

    def test_bad_password_401(self, demo_credentials):
        r = requests.post(f"{API}/auth/login",
                          json={"email": demo_credentials["email"], "password": "definitely-wrong"}, timeout=60)
        assert r.status_code in (401, 429), r.text[:300]


# ---------------- AI Tailored Resume ----------------
class TestTailoredResume:
    def test_tailor_requires_auth(self):
        r = requests.post(f"{API}/v1/resumes/tailor", json={"job_id": "x"}, timeout=60)
        assert r.status_code in (401, 403)

    def test_tailor_unknown_job_404(self, demo_session):
        r = demo_session.post(f"{API}/v1/resumes/tailor", json={"job_id": "does-not-exist"}, timeout=60)
        assert r.status_code == 404, f"{r.status_code} {r.text[:300]}"

    def test_tailor_missing_job_id_404(self, demo_session):
        r = demo_session.post(f"{API}/v1/resumes/tailor", json={}, timeout=60)
        assert r.status_code in (400, 404, 422), f"{r.status_code} {r.text[:300]}"

    def test_tailor_success_and_score_lift(self, ready_demo):
        s, jobs = ready_demo
        job = jobs[0]
        job_id = job.get("job_id") or job.get("id")
        assert job_id, f"no job id in {list(job.keys())}"
        r = s.post(f"{API}/v1/resumes/tailor", json={"job_id": job_id}, timeout=180)
        assert r.status_code == 200, f"{r.status_code} {r.text[:400]}"
        d = r.json()
        assert d["job_id"] == job_id
        assert isinstance(d["tailored_resume"], str)
        assert len(d["tailored_resume"].strip()) > 100, f"tailored resume too short: {d['tailored_resume'][:200]}"
        assert isinstance(d["original_score"], (int, float))
        assert isinstance(d["optimized_score"], (int, float))
        assert d["optimized_score"] >= d["original_score"], d
        assert 0 <= d["optimized_score"] <= 100
        assert isinstance(d.get("breakdown"), dict) and d["breakdown"]
        print(f"TAILOR lift: {d['original_score']} -> {d['optimized_score']}")


# ---------------- SSE live stream ----------------
class TestStream:
    def test_stream_invalid_token_401(self):
        r = requests.get(f"{API}/v1/stream?token=not-a-jwt", timeout=60)
        assert r.status_code == 401, f"{r.status_code} {r.text[:200]}"

    def test_stream_missing_token_422(self):
        r = requests.get(f"{API}/v1/stream", timeout=60)
        assert r.status_code == 422, r.status_code

    def test_stream_emits_events(self, demo_session):
        r = requests.get(f"{API}/v1/stream?token={demo_session.token}", stream=True, timeout=60)
        assert r.status_code == 200, r.status_code
        assert "text/event-stream" in r.headers.get("content-type", "")
        events = []
        start = time.time()
        for raw in r.iter_lines(decode_unicode=True):
            if raw and raw.startswith("data: "):
                events.append(json.loads(raw[6:]))
            if len(events) >= 2 or time.time() - start > 20:
                break
        r.close()
        assert len(events) >= 2, f"expected >=2 SSE events, got {len(events)}"
        for ev in events:
            assert "metrics" in ev and "discovery" in ev and "automation" in ev, list(ev.keys())
            assert "jobs_found" in ev["metrics"] and "applications" in ev["metrics"]
            assert '"_id"' not in json.dumps(ev)


# ---------------- Settings toggle + automation tailoring ----------------
class TestAutoTailoredSetting:
    def test_toggle_persists(self, demo_session):
        cur = demo_session.get(f"{API}/v1/settings", timeout=60).json()["settings"]
        assert "auto_tailored_resume" in cur, list(cur.keys())
        payload = dict(cur)
        payload["auto_tailored_resume"] = True
        r = demo_session.patch(f"{API}/v1/settings", json=payload, timeout=60)
        assert r.status_code == 200, r.text[:300]
        assert r.json()["settings"]["auto_tailored_resume"] is True
        again = demo_session.get(f"{API}/v1/settings", timeout=60).json()["settings"]
        assert again["auto_tailored_resume"] is True

    def test_settings_range_validation(self, demo_session):
        r = demo_session.patch(f"{API}/v1/settings", json={"min_match_score": 500}, timeout=60)
        assert r.status_code == 422, f"expected 422 got {r.status_code} {r.text[:200]}"

    def test_automation_run_with_tailoring(self, ready_demo):
        s, _jobs = ready_demo
        cur = s.get(f"{API}/v1/settings", timeout=60).json()["settings"]
        cur["auto_tailored_resume"] = True
        assert s.patch(f"{API}/v1/settings", json=cur, timeout=60).status_code == 200

        before = s.get(f"{API}/v1/applications", timeout=60).json()["total"]
        r = s.post(f"{API}/v1/automation/start", timeout=60)
        if r.status_code == 400:
            pytest.skip(f"automation not startable: {r.text[:200]}")
        assert r.status_code == 200, r.text[:300]

        tailored_app = None
        for _ in range(90):
            time.sleep(3)
            apps = s.get(f"{API}/v1/applications", timeout=60).json()["applications"]
            for a in apps:
                if a.get("resume_used") == "Tailored (AI)":
                    tailored_app = a
                    break
            if tailored_app:
                break
        s.post(f"{API}/v1/automation/stop", timeout=60)
        after = s.get(f"{API}/v1/applications", timeout=60).json()["total"]
        assert after >= before
        assert tailored_app is not None, "no application with resume_used='Tailored (AI)' after run"
        assert "original_match_score" in tailored_app, list(tailored_app.keys())
        assert tailored_app["match_score"] >= tailored_app["original_match_score"]
        print(f"TAILORED APP {tailored_app['title']}: "
              f"{tailored_app['original_match_score']} -> {tailored_app['match_score']}")
