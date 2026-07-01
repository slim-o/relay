from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import logging

from sqlmodel import Session, select

from backend.db import engine
from backend.discord_client import DiscordApiError, DiscordClient
from backend.models import DiscordRoleJob
from backend.settings import settings


logger = logging.getLogger("relay.discord_worker")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _next_backoff_seconds(attempts: int) -> int:
    # Simple capped exponential backoff.
    return min(60, 2 ** min(6, max(0, attempts)))


async def _process_one(job: DiscordRoleJob, client: DiscordClient) -> None:
    if job.action == "grant":
        await client.add_member_role(guild_id=job.guild_id, user_id=job.user_id, role_id=job.role_id)
    elif job.action == "revoke":
        await client.remove_member_role(guild_id=job.guild_id, user_id=job.user_id, role_id=job.role_id)
    else:
        raise RuntimeError(f"Unknown action: {job.action}")


async def discord_role_worker_loop() -> None:
    if not settings.discord_worker_enabled:
        return
    if not settings.discord_bot_token:
        return

    client = DiscordClient(bot_token=settings.discord_bot_token, base_url=settings.discord_api_base_url)
    logger.info("Discord role worker started")

    while True:
        try:
            with Session(engine, expire_on_commit=False) as session:
                now = _utc_now()

                stale_before = now - timedelta(seconds=settings.discord_worker_processing_timeout_seconds)
                stale_processing = list(
                    session.exec(
                        select(DiscordRoleJob).where(
                            DiscordRoleJob.status == "processing",
                            DiscordRoleJob.updated_at <= stale_before,
                        )
                    )
                )
                for job in stale_processing:
                    job.status = "pending"
                    job.run_after = now
                    job.last_error = "Re-queued stale processing job"
                    job.updated_at = now
                    session.add(job)
                if stale_processing:
                    session.commit()
                    logger.warning("Re-queued %s stale processing job(s)", len(stale_processing))

                jobs = list(
                    session.exec(
                        select(DiscordRoleJob)
                        .where(
                            DiscordRoleJob.status == "pending",
                            DiscordRoleJob.run_after <= now,
                        )
                        .order_by(DiscordRoleJob.created_at.asc())
                        .with_for_update(skip_locked=True)
                        .limit(10)
                    )
                )

                if not jobs:
                    await asyncio.sleep(settings.discord_worker_poll_seconds)
                    continue

                logger.info("Claiming %s job(s)", len(jobs))
                for job in jobs:
                    job.status = "processing"
                    job.updated_at = now
                    session.add(job)
                session.commit()

            # Process outside the txn so we don't hold locks while calling Discord.
            job_ids = [job.id for job in jobs]
            for job_id in job_ids:
                with Session(engine, expire_on_commit=False) as session:
                    fresh = session.get(DiscordRoleJob, job_id)
                    if fresh is None:
                        continue
                    try:
                        logger.info(
                            "Processing job=%s action=%s guild=%s user=%s role=%s",
                            fresh.id,
                            fresh.action,
                            fresh.guild_id,
                            fresh.user_id,
                            fresh.role_id,
                        )
                        await asyncio.wait_for(
                            _process_one(fresh, client),
                            timeout=settings.discord_worker_job_timeout_seconds,
                        )
                        fresh.status = "succeeded"
                        fresh.last_error = None
                        fresh.updated_at = _utc_now()
                        session.add(fresh)
                        session.commit()
                        logger.info("Succeeded job=%s", fresh.id)
                    except asyncio.TimeoutError:
                        fresh.attempts += 1
                        fresh.last_error = "Job timed out"
                        fresh.updated_at = _utc_now()

                        if fresh.attempts >= settings.discord_worker_max_attempts:
                            fresh.status = "failed"
                        else:
                            fresh.status = "pending"
                            delay = _next_backoff_seconds(fresh.attempts)
                            fresh.run_after = _utc_now() + timedelta(seconds=delay)

                        session.add(fresh)
                        session.commit()
                        logger.warning("Timed out job=%s attempts=%s", fresh.id, fresh.attempts)
                    except (DiscordApiError, Exception) as e:
                        fresh.attempts += 1
                        fresh.last_error = str(e)[:4000]
                        fresh.updated_at = _utc_now()

                        if fresh.attempts >= settings.discord_worker_max_attempts:
                            fresh.status = "failed"
                        else:
                            fresh.status = "pending"
                            delay = _next_backoff_seconds(fresh.attempts)
                            fresh.run_after = _utc_now() + timedelta(seconds=delay)

                        session.add(fresh)
                        session.commit()
                        logger.warning("Failed job=%s attempts=%s err=%s", fresh.id, fresh.attempts, fresh.last_error)
        except Exception:
            # Last resort: prevent tight crash loops.
            logger.exception("Discord role worker loop error")
            await asyncio.sleep(2.0)
