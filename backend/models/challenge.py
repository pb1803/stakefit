"""Challenge models for FitStake fitness challenges"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Literal
from enum import Enum


class ChallengeStatus(str, Enum):
    """Challenge status enum"""
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CLAIMED = "claimed"


class ChallengeCreate(BaseModel):
    """Model for creating a new challenge"""
    
    user_wallet: str = Field(..., description="Algorand wallet address of the user")
    task_type: str = Field(..., description="Type of fitness task (e.g., 'run', 'workout', 'cycle')")
    goal_value: float = Field(..., description="Target value for the goal")
    goal_unit: str = Field(..., description="Unit of measurement (e.g., 'km', 'minutes', 'kcal')")
    deadline: datetime = Field(..., description="Challenge deadline")
    stake_amount: float = Field(..., description="Amount of ALGO to stake")
    challenge_type: Literal["solo", "group"] = Field(..., description="Challenge type: solo or group")
    group_id: Optional[str] = Field(None, description="Group ID if challenge_type is 'group'")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_wallet": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAY5HVY",
                "task_type": "run",
                "goal_value": 10.0,
                "goal_unit": "km",
                "deadline": "2024-04-20T18:00:00",
                "stake_amount": 5.0,
                "challenge_type": "solo",
                "group_id": None
            }
        }


class ChallengeDB(ChallengeCreate):
    """Database model for challenges (includes internal fields)"""
    
    id: Optional[str] = Field(None, description="MongoDB document ID")
    status: ChallengeStatus = Field(default=ChallengeStatus.PENDING, description="Challenge status")
    strava_athlete_id: Optional[int] = Field(None, description="Associated Strava athlete ID")
    app_id: Optional[int] = Field(None, description="Algorand application ID")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Challenge creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "user_wallet": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAY5HVY",
                "task_type": "run",
                "goal_value": 10.0,
                "goal_unit": "km",
                "deadline": "2024-04-20T18:00:00",
                "stake_amount": 5.0,
                "challenge_type": "solo",
                "group_id": None,
                "status": "pending",
                "strava_athlete_id": 123456,
                "app_id": 1234567,
                "created_at": "2024-04-13T09:30:00",
                "updated_at": "2024-04-13T09:30:00"
            }
        }


class ChallengeResponse(BaseModel):
    """Model for API responses"""
    
    id: Optional[str]
    user_wallet: str
    task_type: str
    goal_value: float
    goal_unit: str
    deadline: datetime
    stake_amount: float
    challenge_type: Literal["solo", "group"]
    group_id: Optional[str]
    status: ChallengeStatus
    app_id: Optional[int]
    created_at: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "user_wallet": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAY5HVY",
                "task_type": "run",
                "goal_value": 10.0,
                "goal_unit": "km",
                "deadline": "2024-04-20T18:00:00",
                "stake_amount": 5.0,
                "challenge_type": "solo",
                "group_id": None,
                "status": "pending",
                "app_id": 1234567,
                "created_at": "2024-04-13T09:30:00"
            }
        }
