# FitStake Setup Guide

Complete setup instructions for running the FitStake Web3 fitness staking application locally.

## Prerequisites

You'll need the following installed on your machine:

- **Docker & Docker Compose**: [Install Docker](https://docs.docker.com/get-docker/)
- **Python 3.11+**: For contract deployment
- **Node.js 20+**: For local frontend development (optional if using Docker)
- **Algorand Sandbox or Testnet access**: For smart contract deployment
- **Pera Wallet**: Browser extension for transaction signing

## Step 1: Clone & Setup Environment Files

### Backend Configuration

1. Copy the root `.env.example` to create `.env`:

```bash
cp .env.example .env
```

2. Edit `.env` and fill in the required values:

```env
# Strava API Credentials (get from https://developers.strava.com)
STRAVA_CLIENT_ID=your_strava_client_id
STRAVA_CLIENT_SECRET=your_strava_client_secret

# Algorand Network (using Testnet)
ALGORAND_NODE_URL=https://testnet-api.algonode.cloud
ALGORAND_NODE_TOKEN=

# Oracle account mnemonic (generated after creating oracle account)
ORACLE_MNEMONIC=your_oracle_account_mnemonic_here

# Smart Contract IDs (set after deployment - see Step 2)
STAKE_CONTRACT_APP_ID=1234567

# Scheduler internal token
CRON_INTERNAL_TOKEN=your_choice_of_secure_token
```

### Frontend Configuration

1. Copy frontend example config:

```bash
cp frontend/.env.local.example frontend/.env.local
```

2. Edit `frontend/.env.local` and fill in the contract app IDs:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_ALGORAND_NODE_URL=https://testnet-api.algonode.cloud
NEXT_PUBLIC_ALGORAND_INDEXER_URL=https://testnet-idx.algonode.cloud
NEXT_PUBLIC_STAKE_APP_ID=1234567
NEXT_PUBLIC_REWARD_POOL_APP_ID=1234568
```

## Step 2: Deploy Smart Contracts

### Option A: Use AlgoKit (Recommended)

1. Install AlgoKit:

```bash
brew install algorand/repository/algokit  # macOS
# or download from https://github.com/algorand/algokit-cli/releases
```

2. Deploy the contracts using AlgoKit:

```bash
cd contracts
algokit project deploy
```

3. AlgoKit will deploy to Testnet and output the app IDs.

### Option B: Manual Deployment with Python

1. Install contract dependencies:

```bash
cd contracts
pip install -r requirements.txt
```

2. Create your oracle account or use an existing one with Testnet ALGOs:

```python
from algosdk import mnemonic, account

# Generate a new account
private_key, address, passphrase = account.generate_account()
print(f"Address: {address}")
print(f"Mnemonic: {passphrase}")
```

3. Fund your oracle account via:
   - [Algorand Testnet Dispenser](https://dispenser.testnet.algoexplorerapi.io/)

4. Deploy contracts:

```bash
python deploy.py
```

5. This will output:
   - `STAKE_CONTRACT_APP_ID`: Store this in your `.env` file
   - `REWARD_POOL_APP_ID`: For production reference

## Step 3: Configure Strava OAuth

1. Go to [Strava Settings → My App](https://www.strava.com/settings/apps)

2. Create a new app with:
   - **Application name**: FitStake
   - **Category**: Training
   - **Website**: http://localhost:3000
   - **Authorization Callback Domain**: localhost:8000

3. Copy the `Client ID` and `Client Secret` to your `.env` file

## Step 4: Run with Docker Compose

### Start All Services

```bash
docker-compose up --build
```

This will start:
- **MongoDB**: `localhost:27017`
- **FastAPI Backend**: `http://localhost:8000`
- **Next.js Frontend**: `http://localhost:3000`

### Verify Services are Running

```bash
# Check backend health
curl http://localhost:8000/health

# Frontend should be accessible
open http://localhost:3000
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f mongodb
```

## Step 5: Connect Pera Wallet

### Setup Pera Wallet

1. Install [Pera Wallet](https://perawallet.app/) browser extension
2. Create a new wallet or import existing one
3. **Important**: Switch network to **Algorand Testnet**
   - Click Pera icon → Settings → Network → Select "Testnet"

### Get Testnet ALGOs

1. Generate a new account in Pera Wallet
2. Copy the account address
3. Visit [Algorand Testnet Dispenser](https://dispenser.testnet.algoexplorerapi.io/)
4. Paste your address and request testnet ALGOs (Free)
5. Wait 1-2 minutes for funds to appear

## Step 6: Test the Full Flow

### 1. Create a Challenge

1. Navigate to `http://localhost:3000`
2. Click **"Create New Challenge"**
3. Fill in the challenge details:
   - Task: Select a fitness task (e.g., "Running")
   - Goal: Enter target (e.g., "5 km")
   - Duration: Set days (e.g., "14 days")
   - Stake: Enter ALGO amount (e.g., "2 ALGO")
   - Type: Select "solo" or "group"

4. Click **"Create Challenge"**
5. Pera Wallet will pop up to sign the opt-in transaction
6. Review and **Approve** (requires signing 2 grouped transactions)
7. Success! You'll be redirected to connect Strava.

### 2. Connect Strava

1. Click **"Connect Strava"**
2. You'll be redirected to Strava login
3. Authorize FitStake to access your activities
4. You'll be redirected back to the dashboard

### 3. View Dashboard

1. Your created challenge should appear in the **"Active Challenges"** section
2. It will track:
   - Time remaining
   - Current goal progress (if synced with Strava)
   - Stake amount
   - Status

### 4. Strava Activity Sync

1. Log a fitness activity in Strava (running, cycling, etc.)
2. The backend scheduler runs daily at midnight UTC to verify activities
3. Activities are checked against your challenge criteria

### 5. Claim Rewards

1. Once the deadline passes or goal is met:
   - If successful: Challenge moves to **"Completed"** section with "Claim Reward" button
   - If failed: Challenge moves to **"Failed"** section

2. Click **"Claim Reward"** to claim your stake + bonus
3. Pera Wallet will prompt to sign the transaction
4. Once approved, funds are returned to your wallet

## Troubleshooting

### MongoDB Connection Error

```
Error: connect ECONNREFUSED 127.0.0.1:27017
```

**Solution**: Ensure MongoDB container is running:

```bash
docker-compose logs mongodb
docker-compose up -d mongodb
```

### Backend won't start - Config Error

```
ConfigError: Missing required environment variable: STAKE_CONTRACT_APP_ID
```

**Solution**: Verify all required environment variables are set in `.env`:

```bash
grep -E "STRAVA_CLIENT_ID|ORACLE_MNEMONIC|STAKE_CONTRACT_APP_ID|CRON_INTERNAL_TOKEN" .env
```

### Pera Wallet not connecting

1. Ensure Pera Wallet is set to "Testnet" network
2. Check browser console for errors (press F12 → Console)
3. Verify `NEXT_PUBLIC_ALGORAND_NODE_URL` is correct in `frontend/.env.local`

### Contract deployment fails

```bash
# Check Testnet ALGOs on oracle account
# Use https://testnet.algoexplorer.io/ to check account balance
```

### Strava OAuth redirect loop

1. Verify callback domain set in Strava App settings:
   - Authorization Callback Domain: `localhost:8000` (or your backend domain)
   - Website: `http://localhost:3000` (or your frontend URL)

2. Check `.env` values:
   - `STRAVA_REDIRECT_URI=http://localhost:8000/strava/callback`
   - `FRONTEND_URL=http://localhost:3000`

## Development Commands

### Backend

```bash
# Run with hot reload
cd backend
python -m uvicorn main:app --reload

# Or with Docker
docker-compose up backend

# Run tests (when available)
pytest
```

### Frontend

```bash
# Dev server with hot reload
cd frontend
npm run dev

# Or with Docker
docker-compose up frontend

# Build for production
npm run build
npm start

# Lint
npm run lint
```

### Database

```bash
# Access MongoDB shell
docker-compose exec mongodb mongosh -u root -p example

# List databases
show dbs

# Use FitStake database
use fitstake

# View collections
show collections

# View users
db.users.find()

# View challenges
db.challenges.find()
```

## Stop Everything

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (clean slate)
docker-compose down -v
```

## Next Steps

- [x] Deploy smart contracts
- [x] Setup environment variables
- [x] Run Docker services
- [x] Connect Pera Wallet
- [x] Create first challenge
- [ ] Connect to Strava
- [ ] Complete challenge and claim rewards
- [ ] Deploy to production (Vercel, AWS, etc.)

## Production Deployment

### Backend Deployment

1. Use a production database (MongoDB Atlas, etc.)
2. Deploy on cloud platform (AWS, GCP, Heroku, etc.)
3. Set all environment variables securely
4. Use production Algorand Node (mainnet or dedicated)

### Frontend Deployment

1. Build production image:

```bash
cd frontend
npm run build
```

2. Deploy to:
   - **Vercel**: `vercel deploy` (recommended for Next.js)
   - **AWS**: S3 + CloudFront + Lambda
   - **Docker**: Any container orchestration platform

## Support & Resources

- **Algorand Docs**: https://developer.algorand.org/
- **Strava API**: https://developers.strava.com/docs/reference/
- **Next.js Docs**: https://nextjs.org/docs
- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **Pera Wallet**: https://perawallet.app/

## License

FitStake is released under the MIT License.
