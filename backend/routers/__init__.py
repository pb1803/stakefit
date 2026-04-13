"""API routers package."""

from .strava import router as strava_router
from .challenges import router as challenges_router

__all__ = ["strava_router", "challenges_router"]
