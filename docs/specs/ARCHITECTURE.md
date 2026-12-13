# Architecture

Version 0.1, 2026-12-11. Issue #11.

```mermaid
flowchart LR
  B[Browser: React + TS] -->|HTTPS, typed client from openapi.yaml| I[Ingress NGINX]
  I --> W[web: static build]
  I --> A[api: FastAPI]
  A --> P[(PostgreSQL)]
  A -->|outbox rows| P
  P -->|claim due rows, SKIP LOCKED| K[worker: python -m app.worker]
  K -->|send| T[Telegram Bot API]
  A -->|geocode, 1 req/s| N[OSM Nominatim]
  A -->|nearby places| O[OSM Overpass]
  TG[Telegram] -->|webhook + secret token| A
  A <-->|OAuth 2.0 code + PKCE| GO[Google identity]
  A -->|OTLP traces, metrics| C[OTel Collector] --> G[Grafana LGTM]
```

## Components

| Component | Tech | Notes |
|---|---|---|
| Frontend | React, TypeScript, Vite | Talks to the API only through the generated client |
| API | FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 | `backend/app`; OpenAPI 3.1 generated and committed as `docs/specs/openapi.yaml` |
| Domain rules | Pure modules `costs.py`, `lifecycle.py`, `escrow.py`, `insight.py`, `pricing.py` | No I/O; transition tables and arithmetic are unit tested on their own |
| Database | PostgreSQL 17 | Constraints enforce invariants (positive rent, one confirmed booking per slot) |
| Auth | Argon2id password hashes, HS256 JWT bearer tokens; optional Google sign-in (off until a client id and secret are set) | Object-level checks on every owner-scoped route |
| Notifications | Outbox table + separate worker process (same image as the API) | API requests only write rows. The worker polls, claims one row per transaction with `FOR UPDATE SKIP LOCKED`, retries after 30, 60, 120 and 240 s and gives up after 5 attempts; delivery is at least once |
| External APIs | OpenStreetMap (Nominatim and Overpass, counted as one provider), Telegram Bot API, Google OAuth | `app/integrations/resilience.py`: timeouts, retries with exponential backoff and full jitter, circuit breaker; recorded fixtures in tests |
| Telemetry | OpenTelemetry SDK, OTLP/HTTP | Traces for HTTP, SQL and outgoing HTTP; JSON logs with trace_id |

## Failure modes

| Failure | Behaviour |
|---|---|
| Google sign-in down or not configured | Login page returns an error code; email and password still work |
| Nominatim down | Listing is saved without coordinates; distance search skips it |
| Overpass down | Nearby returns `available: false` |
| Telegram down | Outbox rows stay unsent and are retried with backoff, up to 5 attempts |
| Worker down or stuck | Rows wait in the outbox; the heartbeat liveness check restarts it; the API is unaffected |
| Two renters book one slot | Partial unique index; one gets 201, the other 409 |
| Database down | `/readyz` returns 503, pod leaves the load balancer |
| Two transitions on one viewing or deposit | Row lock (`SELECT ... FOR UPDATE`); the second sees the new state and gets 409 |
| Repeated deposit request | Same `Idempotency-Key` returns the current record and writes nothing |
| Too few comparable listings | Price insight answers `not_enough_data` |
