"""Background scheduler for periodic challenge verification."""

import asyncio
import logging
import os

import httpx
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from db.mongo import CHALLENGES_COLLECTION, get_db

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


async def verify_pending_challenges_job() -> None:
    """Verify all pending challenges by calling internal verification endpoint."""
    db = await get_db()
    challenges = db[CHALLENGES_COLLECTION]

    pending = []
    async for challenge in challenges.find({"status": "pending"}):
        pending.append(str(challenge.get("_id")))

    if not pending:
        logger.info("Scheduler: no pending challenges found")
        return

    api_base_url = os.getenv("SCHEDULER_API_BASE_URL", "http://localhost:8000").rstrip("/")
    cron_token = os.getenv("CRON_INTERNAL_TOKEN", "").strip()

    headers: dict[str, str] = {}
    if cron_token:
        headers["x-internal-token"] = cron_token

    logger.info("Scheduler: verifying %s pending challenges", len(pending))

    async with httpx.AsyncClient(timeout=30.0) as client:
        for challenge_id in pending:
            url = f"{api_base_url}/challenge/{challenge_id}/verify"
            try:
                resp = await client.post(url, headers=headers)
                if resp.status_code >= 400:
                    logger.error(
                        "Scheduler: verify failed for %s status=%s body=%s",
                        challenge_id,
                        resp.status_code,
                        resp.text,
                    )
                else:
                    logger.info("Scheduler: verify success for %s result=%s", challenge_id, resp.json())
            except Exception as exc:  # noqa: BLE001
                logger.exception("Scheduler: verify exception for %s error=%s", challenge_id, exc)


def start_scheduler() -> AsyncIOScheduler:
    """Start APScheduler with a daily midnight UTC verification job."""
    global _scheduler

    if _scheduler and _scheduler.running:
        return _scheduler

    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(
        verify_pending_challenges_job,
        CronTrigger(hour=0, minute=0, timezone="UTC"),
        id="verify_pending_challenges",
        replace_existing=True,
        misfire_grace_time=3600,
    )
    scheduler.start()
    _scheduler = scheduler

    # Optional immediate run when explicitly enabled.
    run_now = os.getenv("RUN_SCHEDULER_ON_STARTUP", "false").lower() == "true"
    if run_now:
        asyncio.create_task(verify_pending_challenges_job())

    logger.info("Scheduler started (daily at 00:00 UTC)")
    return scheduler


def stop_scheduler() -> None:
    """Stop scheduler if running."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
    _scheduler = None
