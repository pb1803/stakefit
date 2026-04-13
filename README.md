# FitStake - Web3 Fitness App

FitStake is a decentralized fitness application that combines Strava fitness tracking with Algorand smart contracts to create a blockchain-based fitness rewards system.

## Project Structure

This is a monorepo containing three main components:

### `/backend`
FastAPI-based REST API server that handles:
- Strava OAuth integration and activity syncing
- MongoDB data persistence
- Smart contract interactions with Algorand
- Scheduled tasks for data processing

**Tech Stack:** FastAPI, uvicorn, PyMongo, Algorand Python SDK

### `/contracts`
Algorand smart contracts written in PyTeal that handle:
- Fitness token distribution
- Reward staking mechanisms
- Validator management

**Tech Stack:** PyTeal, Algorand SDK

### `/frontend`
Modern web interface built with Next.js 14:
- Responsive UI with Tailwind CSS
- Component library with ShadCN
- Real-time dashboard and tracking

**Tech Stack:** Next.js 14, React, Tailwind CSS, ShadCN

## Prerequisites

- Python 3.10+
- Node.js 18+
- MongoDB instance (local or Atlas)
- Strava application credentials

## Setup

### 1. Environment Variables

```bash
cp .env.example .env
```

Update `.env` with your actual credentials:
- Strava API credentials from https://www.strava.com/settings/technology
- MongoDB connection string
- Algorand node URLs
- Oracle account mnemonic for smart contracts

### 2. Backend Setup

```bash
cd backend
pip install -r requirements.txt
python main.py
```

The API will be available at `http://localhost:8000`

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:3000`

### 4. Smart Contracts

```bash
cd contracts
# Add contract deployment instructions here
```

## API Documentation

Once the backend is running, visit `http://localhost:8000/docs` for the interactive Swagger UI.

## Contributing

Contributions are welcome! Please ensure:
- Code follows PEP 8 (Python) and ESLint (JavaScript)
- All tests pass before submitting PRs
- Environment setup is documented

## License

MIT
