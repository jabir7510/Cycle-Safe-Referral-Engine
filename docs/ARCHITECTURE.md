# Architecture and Workflow

## Overview

The system is designed as a Dockerized full-stack application with a clear split between request handling, background processing, persistence, and frontend visualization.

## High-Level Components

- `frontend`
  React application for login, dashboard metrics, graph exploration, fraud review, simulator actions, and live activity consumption
- `api`
  FastAPI service for auth, referral processing, graph queries, user management, fraud APIs, and metrics APIs
- `postgres`
  primary datastore for users, referrals, rewards, and fraud records
- `redis`
  token blacklist store, lightweight caching layer, and Celery broker/backend dependency
- `worker`
  Celery worker for asynchronous and operational tasks
- `beat`
  Celery scheduler for periodic jobs

## Backend Structure

- `backend/app/main.py`
  application bootstrap, router registration, lifespan hooks, and WebSocket endpoint
- `backend/app/routers`
  thin HTTP layer for auth, users, referrals, fraud, and dashboard
- `backend/app/services/referral_service.py`
  orchestrates referral claim handling
- `backend/app/services/fraud_detector.py`
  centralizes fraud and duplicate detection logic
- `backend/app/services/reward_engine.py`
  applies multi-level reward propagation
- `backend/app/db`
  connection setup for PostgreSQL and Redis
- `backend/app/security.py`
  JWT creation, validation, password hashing, and blacklist key management
- `backend/app/workers`
  Celery app wiring and scheduled jobs

## Request Flow

### Login Flow

1. The client sends credentials to `POST /auth/login`.
2. The backend validates the password hash.
3. A JWT is generated with `sub`, `email`, `jti`, and expiry claims.
4. The frontend stores the token and uses it for protected requests.

### Logout Flow

1. The client sends `POST /auth/logout` with the bearer token.
2. The backend extracts the token identifier.
3. Redis stores the token `jti` until expiry.
4. Future requests with that token are rejected.

### Referral Claim Flow

1. The client submits a `new_user_id` and `referrer_code`.
2. The backend resolves the target referrer.
3. Fraud checks run before the mutation is committed.
4. Cycle detection prevents invalid graph creation.
5. The referral row is stored with the final outcome.
6. Valid referrals trigger reward propagation.
7. A WebSocket event is published for the dashboard.

## Data Model Summary

- `users`
  stores identity, referral ownership, root state, reward balance, and password hash
- `referrals`
  stores referral edges and their validation result
- `reward_transactions`
  stores reward ledger entries for propagation history
- `fraud_flags`
  stores suspicious or invalid claim records

## Optimization Techniques Used

- single-query dashboard aggregation to reduce repeated database round-trips
- Redis caching for metrics with short TTL
- Redis-backed token blacklist for stateless auth plus reliable logout behavior
- recursive SQL for graph traversal instead of slow application-side graph assembly
- batched reward balance updates to reduce write amplification
- Celery separation for background and scheduled work
- Docker-based runtime standardization to remove local environment drift

## Security Notes

- all business endpoints are JWT-protected
- logout invalidates tokens through Redis blacklist checks
- passwords are stored as hashes, not plain text
- duplicate email handling returns controlled `409` responses
- referral graph safety is enforced before persistence

## Frontend Workflow

1. User signs in from the login page.
2. JWT is stored in the app state and attached to API requests.
3. Dashboard loads metrics, leaderboard, fraud visibility, and live feed.
4. Simulator can create users and submit referral claims.
5. Graph Explorer visualizes the referral tree from a chosen user.

## Deployment Model

The repository is intended to run through Docker Compose only.

Services:

- `frontend` on `http://localhost:5173`
- `api` on `http://localhost:8000`
- `postgres` internal service
- `redis` internal service
- `worker` internal service
- `beat` internal service

## Operational Commands

Start:

```bash
docker-compose up --build -d
```

Seed:

```bash
docker-compose exec api python scripts/seed.py
```

Tests:

```bash
docker-compose exec api pytest -q
```

Stop:

```bash
docker-compose down
```
