# API Reference

## Base URLs

- Frontend: `http://localhost:5173`
- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Authentication

Protected endpoints require:

```http
Authorization: Bearer <access_token>
```

Login:

`POST /auth/login`

Request body:

```json
{
  "email": "admin@referral.example.com",
  "password": "Referral123!"
}
```

Response:

```json
{
  "access_token": "jwt-token",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "user_id": "uuid",
    "email": "admin@referral.example.com",
    "name": "Admin User",
    "status": "active",
    "created_at": "2026-03-30T00:00:00Z"
  }
}
```

Logout:

`POST /auth/logout`

Behavior:

- Requires a valid bearer token
- Blacklists the token in Redis
- Prevents reuse after logout

## Health

`GET /health`

Purpose:

- liveness probe
- container health check

## User APIs

Create user:

`POST /user/`

Request body:

```json
{
  "email": "new.user@example.com",
  "name": "New User",
  "password": "Referral123!"
}
```

Behavior:

- creates a root user
- generates a unique referral code
- stores a password hash
- returns `409` on duplicate email

Recent users:

`GET /user/recent?limit=20`

Purpose:

- shows recent user creation
- includes referrer visibility for demos and simulator screens

User graph:

`GET /user/{user_id}/graph?depth=3`

Purpose:

- returns a referral subgraph from the requested root user
- uses recursive SQL
- includes graph nodes and graph edges

User rewards:

`GET /user/{user_id}/rewards`

Purpose:

- returns total balance
- returns up to 50 latest reward transactions

## Referral APIs

Claim referral:

`POST /referral/claim`

Request body:

```json
{
  "new_user_id": "user-uuid",
  "referrer_code": "ALICE001",
  "is_primary": true
}
```

Behavior:

- resolves the referrer from the code
- runs fraud checks
- blocks self-referral
- blocks duplicate referral attempts
- blocks cycle creation
- records the referral result
- propagates rewards on valid claims
- sends a WebSocket dashboard event

Possible outcomes:

- `valid`
- `rejected_cycle`
- `rejected_self`
- other rejected fraud states depending on validation outcome

## Dashboard APIs

Metrics:

`GET /dashboard/metrics`

Returns:

- total users
- total referrals
- valid referrals
- rejected referrals
- fraud attempts
- rewards distributed
- active users
- flagged users
- cycle attempts
- velocity breaches
- self-referral attempts

Top referrers:

`GET /dashboard/top-referrers?limit=10`

Returns:

- user id
- name
- valid referral count
- reward balance

## Fraud APIs

Fraud flags:

`GET /fraud/flags?skip=0&limit=50&flag_type=self_referral&resolved=false`

Supports:

- pagination
- fraud type filter
- resolved state filter

## WebSocket

Endpoint:

`GET ws://localhost:8000/ws/dashboard?token=<JWT>`

Purpose:

- streams dashboard events after referral processing

Event categories:

- `REFERRAL_VALID`
- `CYCLE_DETECTED`
- `FRAUD_FLAGGED`

## Seed Data

Seed command:

```bash
docker-compose exec api python scripts/seed.py
```

Included scenarios:

- valid multi-level referral chain
- reward propagation
- self-referral attempt
- cycle attempt
- duplicate referral attempt
- velocity breach scenario

Seeded login:

- `admin@referral.example.com` / `Referral123!`
- `alice.root@example.com` / `Referral123!`
