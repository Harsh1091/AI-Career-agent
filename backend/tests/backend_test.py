import io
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


@pytest.fixture(scope="session")
def resume_files():
    return ensure_fixtures()


def new_session():
    s = requests.Session()
    return s


def register_user(session, tag="wf"):
    email = f"TEST_{tag}_{uuid.uuid4().hex[:8]}@example.com"
    r = session.post(f"{API}/auth/register", json={"name": "TEST User", "email": email, "password": "Test1234!"})
    assert r.status_code == 200, f"register failed {r.status_code} {r.text[:300]}"
    data = r.json()
    assert "access_token" in data and data["user"]["email"] == email.lower()
    session.headers.update({"Authorization": f"Bearer {data['access_token']}"})
    return email, data


# ---------------- health + auth ----------------
class TestHealthAndAuth:
    def test_health(self):
        r = requests.get(f"{API}/health", timeout=30)
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"

    def test_root(self):
        r = requests.get(f"{API}/", timeout=30)
        assert r.status_code == 200
        assert r.json()["demo_mode"] is True

    def test_login_demo_account(self, demo_credentials):
        s = new_session()
        r = s.post(f"{API}/auth/login", json=demo_credentials)
        assert r.status_code == 200, r.text[:300]
        d = r.json()
        assert d["token_type"] == "bearer"
        assert isinstance(d["access_token"], str) and len(d["access_token"]) > 20
        assert d["user"]["email"] == demo_credentials["email"].lower()
        assert "password_hash" not in d["user"]
        # httpOnly cookies
        cookie_hdrs = r.headers.get("set-cookie", "")
        assert "access_token" in cookie_hdrs and "HttpOnly" in cookie_hdrs, cookie_hdrs

    def test_me_with_bearer(self, demo_credentials):
        s = new_session()
        tok = s.post(f"{API}/auth/login", json=demo_credentials).json()["access_token"]
        r = requests.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {tok}"})
        assert r.status_code == 200
        assert r.json()["email"] == demo_credentials["email"].lower()
        assert "id" in r.json()

    def test_me_without_token_401(self):
        r = requests.get(f"{API}/auth/me")
        assert r.status_code in (401, 403), r.status_code

    def test_protected_endpoints_require_auth(self):
        for path in ["/v1/profile", "/v1/jobs", "/v1/applications", "/v1/dashboard", "/v1/analytics"]:
            r = requests.get(f"{API}{path}")
            assert r.status_code in (401, 403), f"{path} -> {r.status_code}"

    def test_register_duplicate_email(self):
        s = new_session()
        email, _ = register_user(s, "dup")
        r = s.post(f"{API}/auth/register", json={"name": "x", "email": email, "password": "Test1234!"})
        assert r.status_code == 400
        assert "already" in r.json()["detail"].lower()

    def test_register_weak_or_invalid_input(self):
        s = new_session()
        r = s.post(f"{API}/auth/register", json={"name": "x", "email": "not-an-email", "password": "Test1234!"})
        assert r.status_code == 422, r.status_code
        r2 = s.post(f"{API}/auth/register",
                    json={"name": "x", "email": f"TEST_w_{uuid.uuid4().hex[:6]}@example.com", "password": "123"})
        assert r2.status_code in (400, 422), r2.status_code

    def test_invalid_password_401(self, demo_credentials):
        r = requests.post(f"{API}/auth/login", json={"email": demo_credentials["email"], "password": "WrongPass!1"})
        assert r.status_code == 401
        # do not leave the demo account locked out
        ok = requests.post(f"{API}/auth/login", json=demo_credentials)
        assert ok.status_code == 200

    def test_brute_force_lockout(self):
        email = f"TEST_lock_{uuid.uuid4().hex[:8]}@example.com"
        s = new_session()
        assert s.post(f"{API}/auth/register", json={"name": "lock", "email": email, "password": "Test1234!"}).status_code == 200
        codes = []
        for _ in range(6):
            codes.append(requests.post(f"{API}/auth/login", json={"email": email, "password": "Bad!12345"}).status_code)
        assert 429 in codes, f"no lockout after 6 bad attempts: {codes}"
        locked = requests.post(f"{API}/auth/login", json={"email": email, "password": "Test1234!"})
        assert locked.status_code == 429, f"correct password accepted while locked: {locked.status_code}"

    def test_refresh_and_logout(self, demo_credentials):
        s = new_session()
        r = s.post(f"{API}/auth/login", json=demo_credentials)
        tok = r.json()["access_token"]
        rr = s.post(f"{API}/auth/refresh")
        assert rr.status_code == 200, rr.text[:200]
        assert "access_token" in rr.json()
        lo = s.post(f"{API}/auth/logout", headers={"Authorization": f"Bearer {tok}"})
        assert lo.status_code == 200 and lo.json()["ok"] is True

    def test_bcrypt_hash_format(self):
        import asyncio
        from motor.motor_asyncio import AsyncIOMotorClient
        backend_env = dotenv_values("/app/backend/.env")

        async def _check():
            client = AsyncIOMotorClient(backend_env["MONGO_URL"])
            db = client[backend_env["DB_NAME"]]
            u = await db.users.find_one({"email": backend_env["ADMIN_EMAIL"].strip('"').lower()})
            client.close()
            return u

        u = asyncio.get_event_loop().run_until_complete(_check()) if False else asyncio.run(_check())
        assert u is not None, "seeded admin user not found"
        assert u["password_hash"].startswith("$2b$"), u["password_hash"][:10]


# ---------------- resume + profile ----------------
class TestResumeAndProfile:
    @pytest.fixture(scope="class")
    def client(self):
        s = new_session()
        register_user(s, "resume")
        return s

    def test_profile_empty_initially(self, client):
        r = client.get(f"{API}/v1/profile")
        assert r.status_code == 200
        assert r.json()["exists"] is False

    def test_reject_bad_extension(self, client):
        r = client.post(f"{API}/v1/resumes", files={"file": ("resume.txt", b"hello world resume text", "text/plain")})
        assert r.status_code == 400, r.status_code

    def test_upload_pdf_extracts_profile(self, client, resume_files):
        pdf, _ = resume_files
        with open(pdf, "rb") as f:
            r = client.post(f"{API}/v1/resumes", files={"file": ("demo_resume.pdf", f.read(), "application/pdf")},
                            timeout=120)
        assert r.status_code == 200, r.text[:500]
        d = r.json()
        assert "resume_id" in d and "profile" in d
        p = d["profile"]
        assert p["personal"]["full_name"], "no name extracted"
        assert "@" in p["personal"]["email"]
        skills = p["skills"]
        flat = [s.lower() for v in skills.values() if isinstance(v, list) for s in v]
        assert any(k in flat for k in ["java", "python", "react", "aws"]), flat
        assert isinstance(p.get("education"), list)
        print("used_llm:", d.get("used_llm"), "skills:", flat[:12])

    def test_upload_docx(self, resume_files):
        s = new_session()
        register_user(s, "docx")
        _, docx_path = resume_files
        with open(docx_path, "rb") as f:
            r = s.post(f"{API}/v1/resumes", files={"file": (
                "demo_resume.docx", f.read(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}, timeout=120)
        assert r.status_code == 200, r.text[:400]
        assert r.json()["profile"]["personal"]["full_name"]

    def test_profile_persisted_and_patch(self, client):
        r = client.get(f"{API}/v1/profile")
        assert r.status_code == 200 and r.json()["exists"] is True
        profile = r.json()["profile"]
        profile["personal"]["full_name"] = "TEST Edited Name"
        profile["preferences"]["preferred_roles"] = ["Backend Engineer", "Software Engineer"]
        pr = client.patch(f"{API}/v1/profile", json=profile)
        assert pr.status_code == 200, pr.text[:400]
        assert pr.json()["profile"]["personal"]["full_name"] == "TEST Edited Name"
        again = client.get(f"{API}/v1/profile").json()["profile"]
        assert again["personal"]["full_name"] == "TEST Edited Name"
        assert again["preferences"]["preferred_roles"][0] == "Backend Engineer"

    def test_patch_profile_invalid(self, client):
        r = client.patch(f"{API}/v1/profile", json={"personal": "not-an-object"})
        assert r.status_code == 422, r.status_code

    def test_preferences_endpoints(self, client):
        r = client.get(f"{API}/v1/preferences")
        assert r.status_code == 200 and "preferences" in r.json()
        prefs = r.json()["preferences"]
        prefs["preferred_locations"] = ["Bengaluru"]
        pr = client.patch(f"{API}/v1/preferences", json=prefs)
        assert pr.status_code == 200, pr.text[:300]
        assert client.get(f"{API}/v1/preferences").json()["preferences"]["preferred_locations"] == ["Bengaluru"]

    def test_settings_crud(self, client):
        r = client.get(f"{API}/v1/settings")
        assert r.status_code == 200
        s = r.json()["settings"]
        s["min_match_score"] = 50
        s["automation_on"] = True
        pr = client.patch(f"{API}/v1/settings", json=s)
        assert pr.status_code == 200, pr.text[:300]
        assert pr.json()["settings"]["min_match_score"] == 50
        assert client.get(f"{API}/v1/settings").json()["settings"]["min_match_score"] == 50

    def test_settings_invalid(self, client):
        r = client.patch(f"{API}/v1/settings", json={"min_match_score": 500})
        assert r.status_code in (400, 422), r.status_code


# ---------------- end to end workflow ----------------
class TestWorkflowE2E:
    @pytest.fixture(scope="class")
    def client(self, resume_files):
        s = new_session()
        register_user(s, "e2e")
        pdf, _ = resume_files
        with open(pdf, "rb") as f:
            r = s.post(f"{API}/v1/resumes", files={"file": ("demo_resume.pdf", f.read(), "application/pdf")},
                       timeout=120)
        assert r.status_code == 200, r.text[:300]
        settings = s.get(f"{API}/v1/settings").json()["settings"]
        settings["min_match_score"] = 50
        assert s.patch(f"{API}/v1/settings", json=settings).status_code == 200
        return s

    def test_connectors_list(self, client):
        r = client.get(f"{API}/v1/connectors")
        assert r.status_code == 200
        cons = r.json()["connectors"]
        names = {c["platform"] for c in cons}
        assert {"linkedin", "naukri", "indeed", "greenhouse", "lever"} <= names, names

    def test_search_requires_profile(self):
        s = new_session()
        register_user(s, "noprofile")
        r = s.post(f"{API}/v1/jobs/search")
        assert r.status_code == 400 and "resume" in r.json()["detail"].lower()

    def test_automation_before_search_400(self, client):
        r = client.post(f"{API}/v1/automation/start")
        assert r.status_code == 400, r.status_code

    def test_discovery_runs_and_scores(self, client):
        r = client.post(f"{API}/v1/jobs/search")
        assert r.status_code == 200, r.text[:300]
        assert r.json()["started"] is True
        status = None
        for _ in range(40):
            time.sleep(1)
            status = client.get(f"{API}/v1/automation/status").json()
            disc = status.get("discovery") or {}
            if disc.get("status") in ("completed", "error", "stopped"):
                break
        disc = status.get("discovery") or {}
        assert disc.get("status") == "completed", disc
        assert disc.get("jobs_discovered", 0) >= 10, disc
        assert disc.get("jobs_analyzed", 0) == disc.get("jobs_discovered"), disc
        print("discovery:", disc)

    def test_jobs_list_with_scores(self, client):
        r = client.get(f"{API}/v1/jobs")
        assert r.status_code == 200
        jobs = r.json()["jobs"]
        assert len(jobs) >= 10, len(jobs)
        j = jobs[0]
        for k in ["title", "company", "platform", "match_score", "breakdown", "matched_skills", "missing_skills",
                  "explanation", "eligible"]:
            assert k in j, f"missing {k}"
        assert 0 <= j["match_score"] <= 100
        assert set(j["breakdown"].keys()), j["breakdown"]
        assert all("_id" not in x for x in jobs)
        # sorted desc by score
        scores = [x["match_score"] for x in jobs]
        assert scores == sorted(scores, reverse=True), scores

    def test_jobs_filters(self, client):
        allj = client.get(f"{API}/v1/jobs").json()["jobs"]
        plat = allj[0]["platform"]
        r = client.get(f"{API}/v1/jobs", params={"platform": plat})
        assert r.status_code == 200
        assert all(j["platform"] == plat for j in r.json()["jobs"])
        r2 = client.get(f"{API}/v1/jobs", params={"min_score": 70})
        assert all(j["match_score"] >= 70 for j in r2.json()["jobs"])
        r3 = client.get(f"{API}/v1/jobs", params={"only_matches": True})
        assert all(j["eligible"] for j in r3.json()["jobs"])
        r4 = client.get(f"{API}/v1/jobs", params={"remote": "remote"})
        assert r4.status_code == 200
        assert all(j["remote"] == "remote" for j in r4.json()["jobs"])

    def test_job_detail_and_analyze(self, client):
        job = client.get(f"{API}/v1/jobs").json()["jobs"][0]
        r = client.get(f"{API}/v1/jobs/{job['id']}")
        assert r.status_code == 200
        assert r.json()["job"]["id"] == job["id"]
        assert r.json()["match"]["match_score"] == job["match_score"]
        a = client.post(f"{API}/v1/matching/analyze", json={"job_id": job["id"]})
        assert a.status_code == 200, a.text[:300]
        res = a.json()
        assert 0 <= res["match_score"] <= 100
        for k in ["skill", "semantic", "experience", "role", "coverage", "education", "location", "seniority"]:
            assert k in res["breakdown"], res["breakdown"].keys()
        assert res["match_score"] == job["match_score"], "analyze differs from stored score"

    def test_job_detail_404(self, client):
        r = client.get(f"{API}/v1/jobs/does-not-exist")
        assert r.status_code == 404

    def test_automation_runs(self, client):
        r = client.post(f"{API}/v1/automation/start")
        assert r.status_code == 200, r.text[:300]
        assert r.json()["started"] is True
        auto = {}
        for _ in range(120):
            time.sleep(2)
            st = client.get(f"{API}/v1/automation/status").json()
            auto = st.get("automation") or {}
            if auto.get("status") in ("completed", "stopped", "error"):
                break
        assert auto.get("status") == "completed", auto
        assert auto.get("queued", 0) > 0, auto
        print("automation:", auto)

    def test_applications_listed(self, client):
        r = client.get(f"{API}/v1/applications")
        assert r.status_code == 200
        apps = r.json()["applications"]
        assert r.json()["total"] == len(apps)
        assert len(apps) > 0
        a = apps[0]
        for k in ["id", "company", "title", "platform", "status", "match_score", "created_at"]:
            assert k in a
        assert all("_id" not in x for x in apps)
        statuses = {x["status"] for x in apps}
        assert statuses <= {"QUEUED", "PREPARING", "READY", "SUBMITTING", "SUBMITTED", "ACTION_REQUIRED",
                            "FAILED", "INTERVIEW", "OFFER", "REJECTED"}, statuses
        print("statuses:", statuses)

    def test_applications_status_filter(self, client):
        apps = client.get(f"{API}/v1/applications").json()["applications"]
        st = apps[0]["status"]
        r = client.get(f"{API}/v1/applications", params={"status": st})
        assert r.status_code == 200
        assert all(a["status"] == st for a in r.json()["applications"])

    def test_application_detail_events(self, client):
        app = client.get(f"{API}/v1/applications").json()["applications"][0]
        r = client.get(f"{API}/v1/applications/{app['id']}")
        assert r.status_code == 200
        d = r.json()
        assert d["application"]["id"] == app["id"]
        assert len(d["events"]) >= 1
        assert d["events"][0]["status"] == "QUEUED"

    def test_manual_status_update(self, client):
        app = client.get(f"{API}/v1/applications").json()["applications"][0]
        r = client.patch(f"{API}/v1/applications/{app['id']}/status", json={"status": "INTERVIEW"})
        assert r.status_code == 200, r.text[:300]
        got = client.get(f"{API}/v1/applications/{app['id']}").json()["application"]
        assert got["status"] == "INTERVIEW"
        bad = client.patch(f"{API}/v1/applications/{app['id']}/status", json={"status": "NOPE"})
        assert bad.status_code == 400
        client.patch(f"{API}/v1/applications/{app['id']}/status", json={"status": app["status"]})

    def test_retry_application(self, client):
        apps = client.get(f"{API}/v1/applications").json()["applications"]
        target = next((a for a in apps if a["status"] in ("FAILED", "ACTION_REQUIRED")), None)
        if not target:
            pytest.skip("no FAILED/ACTION_REQUIRED application to retry")
        before = target.get("attempts", 0)
        r = client.post(f"{API}/v1/applications/{target['id']}/retry")
        assert r.status_code == 200, r.text[:300]
        app = r.json()["application"]
        assert app["attempts"] > before, (app["attempts"], before)
        assert app["status"] in ("SUBMITTED", "ACTION_REQUIRED", "FAILED")

    def test_retry_unknown_app(self, client):
        r = client.post(f"{API}/v1/applications/unknown-id/retry")
        assert r.status_code == 400, r.status_code

    def test_duplicate_protection(self, client):
        before = client.get(f"{API}/v1/applications").json()["total"]
        r = client.post(f"{API}/v1/automation/start")
        assert r.status_code == 200
        for _ in range(60):
            time.sleep(2)
            st = client.get(f"{API}/v1/automation/status").json().get("automation") or {}
            if st.get("status") in ("completed", "stopped", "error"):
                break
        after_apps = client.get(f"{API}/v1/applications").json()["applications"]
        keys = [(a["platform"], a["external_job_id"]) for a in after_apps]
        assert len(keys) == len(set(keys)), "duplicate applications created"
        print("apps before/after 2nd run:", before, len(after_apps))

    def test_pause_resume_stop_control(self, client):
        p = client.post(f"{API}/v1/automation/pause")
        assert p.status_code == 200 and p.json()["paused"] is True
        assert client.get(f"{API}/v1/automation/status").json()["control"]["paused"] is True
        rr = client.post(f"{API}/v1/automation/resume")
        assert rr.status_code == 200 and rr.json()["paused"] is False
        assert client.get(f"{API}/v1/automation/status").json()["control"]["paused"] is False
        st = client.post(f"{API}/v1/automation/stop")
        assert st.status_code == 200 and st.json()["stopped"] is True
        assert client.get(f"{API}/v1/automation/status").json()["control"]["stopped"] is True

    def test_dashboard_metrics(self, client):
        r = client.get(f"{API}/v1/dashboard")
        assert r.status_code == 200
        d = r.json()
        for k in ["jobs_found", "matches", "applications", "pending", "action_required", "failed", "status_breakdown"]:
            assert k in d
        assert d["jobs_found"] >= 10
        assert sum(d["status_breakdown"].values()) == len(
            client.get(f"{API}/v1/applications").json()["applications"])

    def test_analytics(self, client):
        r = client.get(f"{API}/v1/analytics")
        assert r.status_code == 200
        d = r.json()
        for k in ["applications_total", "interviews", "offers", "match_distribution", "top_companies",
                  "top_skills", "applications_per_day", "avg_match_score"]:
            assert k in d, k
        assert sum(d["match_distribution"].values()) >= 10
        assert isinstance(d["top_companies"], list)

    def test_career_intelligence(self, client):
        r = client.get(f"{API}/v1/career-intelligence")
        assert r.status_code == 200, r.text[:300]
        d = r.json()
        for k in ["strengths", "skill_gaps", "recommended_skills", "most_demanded", "career_paths"]:
            assert k in d, k
        assert len(d["most_demanded"]) > 0

    def test_audit_log(self, client):
        r = client.get(f"{API}/v1/audit-log")
        assert r.status_code == 200
        logs = r.json()["logs"]
        actions = {x["action"] for x in logs}
        assert "START_DISCOVERY" in actions and "START_AUTOMATION" in actions, actions

    def test_export_xlsx(self, client):
        r = client.get(f"{API}/v1/export/applications", params={"format": "xlsx"})
        assert r.status_code == 200, r.text[:200]
        assert "spreadsheetml" in r.headers["content-type"]
        assert "applications.xlsx" in r.headers.get("content-disposition", "")
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(r.content))
        ws = wb.active
        assert ws.max_row >= 2, ws.max_row
        headers = [c.value for c in ws[1]]
        assert any(h and "company" in str(h).lower() for h in headers), headers

    def test_export_csv(self, client):
        r = client.get(f"{API}/v1/export/applications", params={"format": "csv"})
        assert r.status_code == 200
        assert "text/csv" in r.headers["content-type"]
        lines = r.text.strip().splitlines()
        assert len(lines) >= 2, lines[:2]

    def test_data_persistence_isolation(self, client, demo_credentials):
        """Another user must not see this user's applications."""
        other = new_session()
        r = other.post(f"{API}/auth/login", json=demo_credentials)
        assert r.status_code == 200
        other.headers.update({"Authorization": f"Bearer {r.json()['access_token']}"})
        mine = {a["id"] for a in client.get(f"{API}/v1/applications").json()["applications"]}
        theirs = {a["id"] for a in other.get(f"{API}/v1/applications").json()["applications"]}
        assert not (mine & theirs), "cross-user data leak"
