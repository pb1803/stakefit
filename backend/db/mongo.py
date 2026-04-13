"""MongoDB connection and helper functions for FitStake"""

import os
from typing import Optional, List
from datetime import datetime
from pymongo import MongoClient, ASCENDING
from pymongo.errors import ServerSelectionTimeoutError
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

# Global database instance
_db: Optional[AsyncIOMotorDatabase] = None
_client: Optional[AsyncIOMotorClient] = None

# Collection names
CHALLENGES_COLLECTION = "challenges"
USERS_COLLECTION = "users"


async def init_db() -> AsyncIOMotorDatabase:
    """
    Initialize MongoDB connection
    Returns the database instance
    """
    global _db, _client
    
    mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/fitstake")
    
    try:
        _client = AsyncIOMotorClient(mongodb_uri)
        _db = _client.get_database()
        
        # Verify connection
        await _db.command("ping")
        
        # Create indexes
        await create_indexes()
        
        print(f"✓ Connected to MongoDB at {mongodb_uri}")
        return _db
        
    except ServerSelectionTimeoutError as e:
        print(f"✗ Failed to connect to MongoDB: {str(e)}")
        raise


async def get_db() -> AsyncIOMotorDatabase:
    """Get database instance"""
    global _db
    
    if _db is None:
        await init_db()
    
    return _db


async def create_indexes():
    """Create database indexes for optimal performance"""
    db = await get_db()
    
    # Challenges collection indexes
    challenges = db[CHALLENGES_COLLECTION]
    await challenges.create_index([("user_wallet", ASCENDING)])
    await challenges.create_index([("app_id", ASCENDING)])
    await challenges.create_index([("status", ASCENDING)])
    await challenges.create_index([("deadline", ASCENDING)])
    await challenges.create_index([("group_id", ASCENDING)])
    
    # Users collection indexes
    users = db[USERS_COLLECTION]
    await users.create_index([("wallet_address", ASCENDING)], unique=True)
    await users.create_index([("strava_athlete_id", ASCENDING)])


async def create_challenge(challenge_data: dict) -> str:
    """
    Create a new challenge in MongoDB
    
    Args:
        challenge_data: Dictionary containing challenge information
        
    Returns:
        Challenge ID (MongoDB _id)
    """
    db = await get_db()
    challenges = db[CHALLENGES_COLLECTION]
    
    # Add timestamps
    challenge_data["created_at"] = datetime.utcnow()
    challenge_data["updated_at"] = datetime.utcnow()
    
    result = await challenges.insert_one(challenge_data)
    return str(result.inserted_id)


async def get_challenge(challenge_id: str) -> Optional[dict]:
    """
    Retrieve a challenge by ID
    
    Args:
        challenge_id: MongoDB document ID
        
    Returns:
        Challenge document or None
    """
    db = await get_db()
    challenges = db[CHALLENGES_COLLECTION]
    
    from bson import ObjectId
    try:
        challenge = await challenges.find_one({"_id": ObjectId(challenge_id)})
        if challenge:
            challenge["id"] = str(challenge.pop("_id"))
        return challenge
    except Exception as e:
        print(f"Error fetching challenge: {str(e)}")
        return None


async def update_challenge_status(challenge_id: str, new_status: str) -> bool:
    """
    Update challenge status
    
    Args:
        challenge_id: MongoDB document ID
        new_status: New status value
        
    Returns:
        True if successful, False otherwise
    """
    db = await get_db()
    challenges = db[CHALLENGES_COLLECTION]
    
    from bson import ObjectId
    try:
        result = await challenges.update_one(
            {"_id": ObjectId(challenge_id)},
            {
                "$set": {
                    "status": new_status,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        return result.modified_count > 0
    except Exception as e:
        print(f"Error updating challenge status: {str(e)}")
        return False


async def get_active_challenges(user_wallet: Optional[str] = None) -> List[dict]:
    """
    Get active challenges (pending or in progress)
    
    Args:
        user_wallet: Optional wallet address to filter by user
        
    Returns:
        List of active challenge documents
    """
    db = await get_db()
    challenges = db[CHALLENGES_COLLECTION]
    
    query = {"status": {"$in": ["pending", "in_progress"]}}
    
    if user_wallet:
        query["user_wallet"] = user_wallet
    
    cursor = challenges.find(query).sort("deadline", 1)
    results = []
    
    async for challenge in cursor:
        challenge["id"] = str(challenge.pop("_id"))
        results.append(challenge)
    
    return results


async def get_user(wallet_address: str) -> Optional[dict]:
    """
    Retrieve a user by wallet address
    
    Args:
        wallet_address: Algorand wallet address
        
    Returns:
        User document or None
    """
    db = await get_db()
    users = db[USERS_COLLECTION]
    
    user = await users.find_one({"wallet_address": wallet_address})
    if user:
        user["id"] = str(user.pop("_id"))
    
    return user


async def create_user(user_data: dict) -> str:
    """
    Create a new user in MongoDB
    
    Args:
        user_data: Dictionary containing user information
        
    Returns:
        User ID (MongoDB _id)
    """
    db = await get_db()
    users = db[USERS_COLLECTION]
    
    user_data["created_at"] = datetime.utcnow()
    
    result = await users.insert_one(user_data)
    return str(result.inserted_id)


async def update_user(wallet_address: str, update_data: dict) -> bool:
    """
    Update user information
    
    Args:
        wallet_address: Algorand wallet address
        update_data: Dictionary with fields to update
        
    Returns:
        True if successful, False otherwise
    """
    db = await get_db()
    users = db[USERS_COLLECTION]
    
    try:
        result = await users.update_one(
            {"wallet_address": wallet_address},
            {"$set": update_data}
        )
        return result.modified_count > 0
    except Exception as e:
        print(f"Error updating user: {str(e)}")
        return False


def get_sync_db():
    """
    Get synchronous MongoDB client (for use outside async context)
    Use this only if async is not available
    """
    mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/fitstake")
    client = MongoClient(mongodb_uri)
    return client.get_database()
