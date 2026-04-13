"""
FitStake Backend - FastAPI Server
Main entry point for the FitStake Web3 fitness application
"""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

from db.mongo import init_db
from routers.challenges import router as challenges_router
from routers.strava import router as strava_router
from services.scheduler import start_scheduler, stop_scheduler
from config import Config

# Load environment variables
load_dotenv()
logging.basicConfig(level=logging.INFO)

# Validate all required environment variables
try:
    Config.validate_all()
except Exception as e:
    logging.error(f"Configuration Error: {e}")
    raise


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    start_scheduler()
    try:
        yield
    finally:
        stop_scheduler()

# Initialize FastAPI app
app = FastAPI(
    title="FitStake API",
    description="Web3 Fitness Rewards Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS middleware
allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(strava_router)
app.include_router(challenges_router)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "FitStake API is running",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    
    # Get port from environment or default to 8000
    port = int(os.getenv("PORT", 8000))
    
    # Run the server
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=True
    )
