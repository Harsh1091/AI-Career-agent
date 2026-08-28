import logging
from motor.motor_asyncio import AsyncIOMotorClient
from .config import settings

logger = logging.getLogger("career.db")

client = AsyncIOMotorClient(settings.MONGO_URL)
db = client[settings.DB_NAME]


async def ensure_indexes():
    """Create indexes required by the spec (section 21)."""
    await db.users.create_index("email", unique=True)
    await db.password_reset_tokens.create_index("expires_at", expireAfterSeconds=0)
    await db.login_attempts.create_index("identifier")

    await db.jobs.create_index([("platform", 1), ("external_id", 1)], unique=True)
    await db.jobs.create_index("dedup_key")

    await db.job_matches.create_index([("candidate_id", 1), ("match_score", -1)])
    await db.job_matches.create_index([("candidate_id", 1), ("job_id", 1)], unique=True)

    await db.applications.create_index([("candidate_id", 1), ("job_id", 1)])
    await db.applications.create_index([("candidate_id", 1), ("status", 1)])
    await db.applications.create_index(
        [("candidate_id", 1), ("platform", 1), ("external_job_id", 1)], unique=True
    )
    await db.application_events.create_index([("application_id", 1), ("created_at", 1)])
    await db.candidate_profiles.create_index("user_id", unique=True)
    await db.automation_settings.create_index("user_id", unique=True)
    await db.ai_runs.create_index([("user_id", 1), ("created_at", -1)])
    logger.info("Mongo indexes ensured")
