# Cycle-Safe Referral Engine

A Docker-first referral platform with JWT authentication, cycle-safe referral claiming, fraud detection, multi-level reward propagation, real-time dashboard events, and seeded demo scenarios for testing.

## Project Summary

This project is a full-stack referral engine built to handle real referral workflows instead of a simple parent-child mapping. It validates referral claims, blocks invalid graph mutations, flags suspicious activity, distributes rewards across the referral chain, and exposes both operational dashboards and graph exploration tools.

The backend is optimized around PostgreSQL, Redis, FastAPI, and Celery. The frontend is a React dashboard for login, graph inspection, simulator flows, fraud monitoring, and activity visibility. Everything runs through Docker Compose.

## Core Features

- JWT login and logout with Redis-backed token blacklist
- Referral claiming by referral code
- Cycle detection before graph mutation
- Fraud handling for self-referral, duplicate attempts, and velocity breaches
- Multi-level reward propagation
- Real-time dashboard feed over WebSocket
- Referral graph explorer
- Seeded scenario data for demos and QA
- Backend tests and frontend production build validation

## Stack

- Backend: FastAPI, SQLAlchemy, PostgreSQL, Redis, Celery
- Frontend: React, Vite, Zustand, React Query
- Auth: JWT bearer tokens with logout invalidation
- Infra: Docker Compose, Nginx, Postgres, Redis

## Architecture

- `frontend`
  React dashboard served through Nginx
- `backend/app/routers`
  HTTP API surface for auth, users, referrals, fraud, and dashboard data
- `backend/app/services`
  Referral processing, fraud detection, and reward propagation logic
- `backend/app/workers`
  Celery worker and scheduled expiry processing
- `backend/app/db`
  Database and Redis connection setup
- `backend/scripts/seed.py`
  Deterministic seed scenarios for demos and testing

Detailed system notes:

- [API Reference](/home/linux-jk/Documents/referral-engine/docs/API.md)
- [Architecture](/home/linux-jk/Documents/referral-engine/docs/ARCHITECTURE.md)

## Docker Quick Start

Start everything:

```bash
docker-compose up --build -d
```

Seed the database:

```bash
docker-compose exec api python scripts/seed.py
```

Run backend tests:

```bash
docker-compose exec api pytest -q
```

View logs:

```bash
docker-compose logs -f
```

Stop everything:

```bash
docker-compose down
```

Reset all data and rebuild:

```bash
docker-compose down -v
docker-compose up --build -d
docker-compose exec api python scripts/seed.py
```

## Access URLs

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- Swagger Docs: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Dashboard WebSocket: `ws://localhost:8000/ws/dashboard?token=<JWT>`

## Demo Login

After seeding, use:

- `admin@referral.example.com` / `Referral123!`
- `alice.root@example.com` / `Referral123!`

## Demo Referral Codes

- `ALICE001`
- `BOB00001`
- `CAROL001`
- `DIANA001`
- `EVE00001`
- `VELO0001`

## Brief Workflow

1. A user logs in and receives a JWT access token.
2. The frontend sends the bearer token on protected API requests.
3. A user creation or seeded user provides a referral code.
4. A referral claim is submitted with `new_user_id` and `referrer_code`.
5. The backend runs fraud checks and cycle detection before saving the referral.
6. If valid, reward transactions are propagated through the allowed depth.
7. The dashboard receives a live event over WebSocket.
8. Admin users can inspect metrics, fraud flags, recent users, rewards, and referral graphs.

## Why This Design

- PostgreSQL is the source of truth for users, referrals, and rewards.
- Redis is used for token blacklist checks, cache, and Celery messaging.
- Celery isolates background and scheduled processing from API request latency.
- Recursive SQL is used for graph traversal to keep graph reads fast and predictable.
- JWT auth keeps the frontend simple while preserving API protection.
- Docker Compose gives a repeatable single-command runtime for development and demos.

## Validation Status

- Backend tests: `17 passed`
- Frontend production build: passed

## Docker Permission Fix

If `docker-compose` fails with `Permission denied` on `/var/run/docker.sock`, use one of these options.

Temporary:

```bash
sudo docker-compose down -v
sudo docker-compose up --build -d
sudo docker-compose exec api python scripts/seed.py
```

Permanent:

```bash
sudo usermod -aG docker $USER
newgrp docker
docker-compose down -v
docker-compose up --build -d
docker-compose exec api python scripts/seed.py
```
