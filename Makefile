.PHONY: help setup up down logs build clean lint test

help:
	@echo "FitStake - Make Commands"
	@echo "======================="
	@echo ""
	@echo "setup           - Setup project (copy env files, install deps)"
	@echo "up              - Start all services with docker-compose"
	@echo "up-build        - Rebuild and start all services"
	@echo "down            - Stop all services"
	@echo "logs            - View logs from all services"
	@echo "logs-backend    - View backend logs"
	@echo "logs-frontend   - View frontend logs"
	@echo "logs-db         - View database logs"
	@echo ""
	@echo "backend-dev     - Run backend locally in dev mode"
	@echo "frontend-dev    - Run frontend locally in dev mode"
	@echo "backend-lint    - Lint backend Python code"
	@echo "frontend-lint   - Lint frontend TypeScript/React code"
	@echo ""
	@echo "contracts-deploy - Deploy smart contracts"
	@echo "contracts-build  - Build smart contracts to TEAL"
	@echo ""
	@echo "clean           - Remove all containers and volumes"

setup:
	@echo "Setting up FitStake..."
	@if [ ! -f .env ]; then cp .env.example .env; echo "Created .env file"; fi
	@if [ ! -f frontend/.env.local ]; then cp frontend/.env.local.example frontend/.env.local; echo "Created frontend/.env.local"; fi
	@echo ""
	@echo "✓ Setup complete!"
	@echo ""
	@echo "Next steps:"
	@echo "1. Edit .env with your Strava credentials and contract app IDs"
	@echo "2. Edit frontend/.env.local with contract app IDs"
	@echo "3. See SETUP.md for detailed instructions"

up:
	docker-compose up

up-build:
	docker-compose up --build

down:
	docker-compose down

logs:
	docker-compose logs -f

logs-backend:
	docker-compose logs -f backend

logs-frontend:
	docker-compose logs -f frontend

logs-db:
	docker-compose logs -f mongodb

backend-dev:
	cd backend && python -m uvicorn main:app --reload

frontend-dev:
	cd frontend && npm run dev

backend-lint:
	cd backend && python -m pylint **/*.py --disable=all --enable=E

frontend-lint:
	cd frontend && npm run lint

contracts-deploy:
	cd contracts && python deploy.py

contracts-build:
	cd contracts && python -c "from stake_contract import stake_program; print(stake_program.Compile())"

clean:
	docker-compose down -v
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf backend/.pytest_cache
	rm -rf frontend/.next
	rm -rf frontend/node_modules
