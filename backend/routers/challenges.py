"""Challenge management routes for FitStake."""

import os
from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Header, HTTPException

from db.mongo import CHALLENGES_COLLECTION, USERS_COLLECTION, get_db
from models.challenge import ChallengeCreate, ChallengeStatus
from routers.strava import get_athlete_activities
from services.algorand import call_slash_stake, call_verify_completion

router = APIRouter(tags=["challenges"])


def _utc_now() -> datetime:
    return datetime.now(tz=UTC)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _get_stake_app_id() -> int | None:
    app_id_raw = os.getenv("STAKE_CONTRACT_APP_ID", "").strip()
    if not app_id_raw:
        return None
    try:
        return int(app_id_raw)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="Invalid STAKE_CONTRACT_APP_ID") from exc


def _activity_matches_task(activity: dict[str, Any], task_type: str) -> bool:
    task = task_type.lower()
    act_type = str(activity.get("type", "")).lower()
    if task == "run":
        return act_type == "run"
    if task in {"cycle", "ride"}:
        return act_type == "ride"
    if task in {"walk", "hike"}:
        return act_type in {"walk", "hike"}
    if task == "workout":
        return True
    return task in act_type


def _meters_for_goal(goal_value: float, goal_unit: str) -> float:
    unit = goal_unit.lower()
    if unit in {"m", "meter", "meters"}:
        return goal_value
    if unit in {"km", "kilometer", "kilometers"}:
        return goal_value * 1000.0
    if unit in {"mi", "mile", "miles"}:
        return goal_value * 1609.34
    raise HTTPException(status_code=400, detail=f"Unsupported distance unit: {goal_unit}")


def _seconds_for_goal(goal_value: float, goal_unit: str) -> float:
    unit = goal_unit.lower()
    if unit in {"s", "sec", "second", "seconds"}:
        return goal_value
    if unit in {"min", "minute", "minutes"}:
        return goal_value * 60.0
    if unit in {"h", "hr", "hour", "hours"}:
        return goal_value * 3600.0
    raise HTTPException(status_code=400, detail=f"Unsupported time unit: {goal_unit}")


def _goal_met(challenge: dict[str, Any], activities: list[dict[str, Any]]) -> tuple[bool, float, float, str]:
    task_type = str(challenge.get("task_type", ""))
    unit = str(challenge.get("goal_unit", ""))
    goal_value = float(challenge.get("goal_value", 0.0))

    filtered = [a for a in activities if _activity_matches_task(a, task_type)]

    if unit.lower() in {"km", "kilometer", "kilometers", "m", "meter", "meters", "mi", "mile", "miles"}:
        target = _meters_for_goal(goal_value, unit)
        current = float(sum(float(a.get("distance", 0.0)) for a in filtered))
        return current >= target, current, target, "distance_meters"

    if unit.lower() in {"s", "sec", "second", "seconds", "min", "minute", "minutes", "h", "hr", "hour", "hours"}:
        target = _seconds_for_goal(goal_value, unit)
        current = float(sum(float(a.get("moving_time", 0.0)) for a in filtered))
        return current >= target, current, target, "moving_time_seconds"

    if unit.lower() in {"kcal", "cal", "calorie", "calories"}:
        target = goal_value
        # Strava commonly exposes kilojoules for many activities.
        current = float(sum(float(a.get("kilojoules", 0.0)) for a in filtered))
        return current >= target, current, target, "kilojoules"

    raise HTTPException(status_code=400, detail=f"Unsupported goal_unit: {unit}")


@router.post("/challenge/create")
async def create_challenge(payload: ChallengeCreate) -> dict[str, Any]:
    db = await get_db()
    challenges = db[CHALLENGES_COLLECTION]
    users = db[USERS_COLLECTION]

    if payload.challenge_type == "group" and not payload.group_id:
        raise HTTPException(status_code=400, detail="group_id is required for group challenges")

    user = await users.find_one({"wallet_address": payload.user_wallet})
    stake_app_id = _get_stake_app_id()

    now = _utc_now()
    doc: dict[str, Any] = {
        **payload.model_dump(),
        "status": ChallengeStatus.PENDING.value,
        "strava_athlete_id": user.get("strava_athlete_id") if user else None,
        "app_id": stake_app_id,
        "created_at": now,
        "updated_at": now,
    }

    result = await challenges.insert_one(doc)
    return {
        "challenge_id": str(result.inserted_id),
        "app_id": stake_app_id,
        "status": ChallengeStatus.PENDING.value,
    }


@router.get("/challenge/{challenge_id}")
async def get_challenge(challenge_id: str) -> dict[str, Any]:
    db = await get_db()
    challenges = db[CHALLENGES_COLLECTION]

    try:
        challenge = await challenges.find_one({"_id": ObjectId(challenge_id)})
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="Invalid challenge_id") from exc

    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")

    challenge["id"] = str(challenge.pop("_id"))
    return challenge


@router.get("/challenges/user/{wallet_address}")
async def get_user_challenges(wallet_address: str) -> list[dict[str, Any]]:
    db = await get_db()
    challenges = db[CHALLENGES_COLLECTION]

    cursor = challenges.find({"user_wallet": wallet_address}).sort("created_at", -1)
    results: list[dict[str, Any]] = []
    async for challenge in cursor:
        challenge["id"] = str(challenge.pop("_id"))
        results.append(challenge)
    return results


@router.post("/challenge/{challenge_id}/verify")
async def verify_challenge(
    challenge_id: str,
    x_internal_token: str | None = Header(default=None),
) -> dict[str, Any]:
    cron_secret = os.getenv("CRON_INTERNAL_TOKEN", "").strip()
    if cron_secret and x_internal_token != cron_secret:
        raise HTTPException(status_code=403, detail="Forbidden")

    db = await get_db()
    challenges = db[CHALLENGES_COLLECTION]

    try:
        challenge = await challenges.find_one({"_id": ObjectId(challenge_id)})
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="Invalid challenge_id") from exc

    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")

    if challenge.get("status") in {ChallengeStatus.COMPLETED.value, ChallengeStatus.FAILED.value}:
        return {
            "challenge_id": challenge_id,
            "status": challenge.get("status"),
            "message": "Challenge already finalized",
        }

    created_at = challenge.get("created_at") or _utc_now()
    created_at = _as_utc(created_at)
    after_timestamp = int(created_at.timestamp())

    activities = await get_athlete_activities(str(challenge.get("user_wallet")), after_timestamp)
    met, progress, target, metric = _goal_met(challenge, activities)

    app_id = challenge.get("app_id")
    if app_id is None:
        raise HTTPException(status_code=500, detail="Challenge app_id is not set")

    now = _utc_now()
    deadline = _as_utc(challenge.get("deadline"))

    if met:
        try:
            txid = call_verify_completion(int(app_id), str(challenge.get("user_wallet")))
        except ValueError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        await challenges.update_one(
            {"_id": challenge["_id"]},
            {
                "$set": {
                    "status": ChallengeStatus.COMPLETED.value,
                    "updated_at": now,
                    "oracle_txid": txid,
                    "verification_metric": metric,
                    "verification_progress": progress,
                    "verification_target": target,
                }
            },
        )
        return {
            "challenge_id": challenge_id,
            "status": ChallengeStatus.COMPLETED.value,
            "txid": txid,
            "progress": progress,
            "target": target,
            "metric": metric,
        }

    if now > deadline:
        try:
            txid = call_slash_stake(int(app_id), str(challenge.get("user_wallet")))
        except ValueError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        await challenges.update_one(
            {"_id": challenge["_id"]},
            {
                "$set": {
                    "status": ChallengeStatus.FAILED.value,
                    "updated_at": now,
                    "oracle_txid": txid,
                    "verification_metric": metric,
                    "verification_progress": progress,
                    "verification_target": target,
                }
            },
        )
        return {
            "challenge_id": challenge_id,
            "status": ChallengeStatus.FAILED.value,
            "txid": txid,
            "progress": progress,
            "target": target,
            "metric": metric,
        }

    await challenges.update_one(
        {"_id": challenge["_id"]},
        {
            "$set": {
                "updated_at": now,
                "verification_metric": metric,
                "verification_progress": progress,
                "verification_target": target,
            }
        },
    )
    return {
        "challenge_id": challenge_id,
        "status": ChallengeStatus.PENDING.value,
        "message": "Goal not met yet and deadline not passed",
        "progress": progress,
        "target": target,
        "metric": metric,
    }


@router.get("/challenge/group/{group_id}")
async def get_group_challenge_status(group_id: str) -> dict[str, Any]:
    db = await get_db()
    challenges = db[CHALLENGES_COLLECTION]

    cursor = challenges.find({"group_id": group_id}).sort("created_at", 1)
    participants: list[dict[str, Any]] = []
    async for item in cursor:
        participants.append(
            {
                "challenge_id": str(item.get("_id")),
                "wallet_address": item.get("user_wallet"),
                "status": item.get("status"),
                "task_type": item.get("task_type"),
                "goal_value": item.get("goal_value"),
                "goal_unit": item.get("goal_unit"),
                "deadline": item.get("deadline"),
            }
        )

    return {
        "group_id": group_id,
        "participants": participants,
        "total_participants": len(participants),
    }
