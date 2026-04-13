"""User model for FitStake"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class User(BaseModel):
    """User model with Web3 and Strava integration"""
    
    wallet_address: str = Field(..., description="Algorand wallet address")
    strava_athlete_id: Optional[int] = Field(None, description="Strava athlete ID")
    strava_access_token: Optional[str] = Field(None, description="Strava OAuth access token")
    strava_refresh_token: Optional[str] = Field(None, description="Strava OAuth refresh token")
    strava_token_expiry: Optional[datetime] = Field(None, description="Strava token expiration time")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Account creation timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "wallet_address": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAY5HVY",
                "strava_athlete_id": 123456,
                "strava_access_token": "access_token_here",
                "strava_refresh_token": "refresh_token_here",
                "strava_token_expiry": "2024-04-13T10:30:00",
                "created_at": "2024-04-13T09:30:00"
            }
        }


class UserResponse(BaseModel):
    """User response model (excludes sensitive tokens)"""
    
    wallet_address: str
    strava_athlete_id: Optional[int]
    created_at: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "wallet_address": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAY5HVY",
                "strava_athlete_id": 123456,
                "created_at": "2024-04-13T09:30:00"
            }
        }
