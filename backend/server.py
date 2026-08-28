import logging
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from career.config import settings
from career.database import db, ensure_indexes
from career.security import hash_password, verify_password
from career.models import now_iso, new_id
from career.matching import DEFAULT_WEIGHTS
from career import storage
from career.routers import auth as auth_router
from career.routers import profile as profile_router
from career.routers import jobs as jobs_router
from career.routers import applications as applications_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("career.server")

app = FastAPI(title="AI Career Agent API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origin_regex=".*",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(profile_router.router)
app.include_router(jobs_router.router)
app.include_router(applications_router.router)


@app.get("/api/")
async def root():
    return {"service": "AI Career Agent", "status": "ok", "demo_mode": True}


@app.get("/api/health")
async def health():
    return {"status": "healthy"}


async def seed_admin():
    email = settings.ADMIN_EMAIL.lower()
    existing = await db.users.find_one({"email": email})
    if existing is None:
        await db.users.insert_one({
            "email": email, "name": "Demo User", "password_hash": hash_password(settings.ADMIN_PASSWORD),
            "role": "admin", "created_at": now_iso()})
        logger.info("Seeded demo admin user")
    elif not verify_password(settings.ADMIN_PASSWORD, existing["password_hash"]):
        await db.users.update_one({"email": email}, {"$set": {"password_hash": hash_password(settings.ADMIN_PASSWORD)}})


async def seed_scoring_config():
    if not await db.scoring_config.find_one({"_id": "default"}):
        await db.scoring_config.insert_one({"_id": "default", "weights": DEFAULT_WEIGHTS, "created_at": now_iso()})


@app.on_event("startup")
async def startup():
    await ensure_indexes()
    await seed_admin()
    await seed_scoring_config()
    try:
        storage.init_storage()
        logger.info("Object storage initialized")
    except Exception as e:
        logger.warning(f"Object storage unavailable (prototype continues): {e}")
    logger.info("AI Career Agent API ready")


@app.on_event("shutdown")
async def shutdown():
    pass
