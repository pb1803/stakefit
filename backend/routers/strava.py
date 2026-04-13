"""Strava OAuth router and API utilities for FitStake."""

import base64
import json
import os
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse

from db.mongo import USERS_COLLECTION, get_db

router = APIRouter(prefix="/strava", tags=["strava"])

STRAVA_AUTHORIZE_URL = "https://www.strava.com/oauth/authorize"
STRAVA_TOKEN_URL = "https://www.strava.com/oauth/token"
STRAVA_ACTIVITIES_URL = "https://www.strava.com/api/v3/athlete/activities"


def _encode_state(wallet_address: str) -> str:
    payload = {"wallet_address": wallet_address}
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("utf-8")


def _decode_state(state: str) -> str:
    try:
        data = base64.urlsafe_b64decode(state.encode("utf-8") + b"===")
        payload = json.loads(data.decode("utf-8"))
        wallet_address = payload.get("wallet_address")
        if not wallet_address:
            raise ValueError("Missing wallet_address in state")
        return wallet_address
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="Invalid OAuth state") from exc


def _get_redirect_uri() -> str:
    return os.getenv("STRAVA_REDIRECT_URI", "http://localhost:8000/strava/callback")


def _get_frontend_dashboard_url() -> str:
    frontend_base = os.getenv("FRONTEND_URL", "http://localhost:3000")
    return f"{frontend_base.rstrip('/')}/dashboard"


@router.get("/auth")
async def strava_auth(wallet: str = Query(..., min_length=10)) -> RedirectResponse:
    """Redirect user to Strava OAuth consent screen."""
    client_id = os.getenv("STRAVA_CLIENT_ID")
    if not client_id:
        raise HTTPException(status_code=500, detail="STRAVA_CLIENT_ID is not configured")

    params = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": _get_redirect_uri(),
        "approval_prompt": "force",
        "scope": "activity:read_all",
        "state": _encode_state(wallet),
    }
    return RedirectResponse(f"{STRAVA_AUTHORIZE_URL}?{urlencode(params)}")


@router.get("/callback")
async def strava_callback(code: str = Query(...), state: str = Query(...)) -> RedirectResponse:
    """Handle Strava callback, exchange code, and persist user tokens."""
    wallet_address = _decode_state(state)

    client_id = os.getenv("STRAVA_CLIENT_ID")
    client_secret = os.getenv("STRAVA_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise HTTPException(status_code=500, detail="Strava OAuth credentials are missing")

    payload = {
        "client_id": client_id,
        "client_secret": client_secret,
        "code": code,
        "grant_type": "authorization_code",
    }

    async with httpx.AsyncClient(timeout=20.0) as client:
        token_response = await client.post(STRAVA_TOKEN_URL, data=payload)

    if token_response.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to exchange Strava OAuth code")

    token_data = token_response.json()
    athlete = token_data.get("athlete", {})
    expires_at = token_data.get("expires_at")

    db = await get_db()
    users = db[USERS_COLLECTION]
    await users.update_one(
        {"wallet_address": wallet_address},
        {
            "$set": {
                "wallet_address": wallet_address,
                "strava_athlete_id": athlete.get("id"),
                "strava_access_token": token_data.get("access_token"),
                "strava_refresh_token": token_data.get("refresh_token"),
                "strava_token_expiry": datetime.fromtimestamp(expires_at, tz=UTC)
                if expires_at
                else None,
            },
            "$setOnInsert": {"created_at": datetime.now(tz=UTC)},
        },
        upsert=True,
    )

    return RedirectResponse(_get_frontend_dashboard_url())


async def refresh_strava_token(wallet_address: str) -> str:
    """Return a valid Strava access token, refreshing when expired."""
    db = await get_db()
    users = db[USERS_COLLECTION]

    user = await users.find_one({"wallet_address": wallet_address})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    access_token = user.get("strava_access_token")
    refresh_token = user.get("strava_refresh_token")
    token_expiry = user.get("strava_token_expiry")

    if not access_token or not refresh_token:
        raise HTTPException(status_code=400, detail="User does not have Strava tokens")

    is_expired = not token_expiry or token_expiry <= datetime.now(tz=UTC)
    if not is_expired:
        return access_token

    client_id = os.getenv("STRAVA_CLIENT_ID")
    client_secret = os.getenv("STRAVA_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise HTTPException(status_code=500, detail="Strava OAuth credentials are missing")

    payload = {
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
    }

    async with httpx.AsyncClient(timeout=20.0) as client:
        token_response = await client.post(STRAVA_TOKEN_URL, data=payload)

    if token_response.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to refresh Strava token")

    token_data = token_response.json()
    expires_at = token_data.get("expires_at")

    await users.update_one(
        {"wallet_address": wallet_address},
        {
            "$set": {
                "strava_access_token": token_data.get("access_token"),
                "strava_refresh_token": token_data.get("refresh_token", refresh_token),
                "strava_token_expiry": datetime.fromtimestamp(expires_at, tz=UTC)
                if expires_at
                else datetime.now(tz=UTC),
            }
        },
    )

    return token_data.get("access_token")


async def get_athlete_activities(wallet_address: str, after_timestamp: int) -> list[dict[str, Any]]:
    """Fetch Strava athlete activities after a given UNIX timestamp."""
    access_token = await refresh_strava_token(wallet_address)

    headers = {"Authorization": f"Bearer {access_token}"}
    params = {"after": after_timestamp, "page": 1, "per_page": 200}

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(STRAVA_ACTIVITIES_URL, headers=headers, params=params)

    if response.status_code == 401:
        access_token = await refresh_strava_token(wallet_address)
        headers = {"Authorization": f"Bearer {access_token}"}
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(STRAVA_ACTIVITIES_URL, headers=headers, params=params)

    if response.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to fetch Strava activities")

    data = response.json()
    if not isinstance(data, list):
        raise HTTPException(status_code=502, detail="Unexpected Strava response format")
    return data
