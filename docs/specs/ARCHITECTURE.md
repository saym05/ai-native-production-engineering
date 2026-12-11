# Architecture

Version 0.1, 2026-12-11. Issue #11.

```mermaid
flowchart LR
  B[Browser: React + TS] -->|HTTPS, typed client from openapi.yaml| I[Ingress NGINX]
  I --> W[web: static build]
  I --> A[api: FastAPI]
  A --> P[(PostgreSQL)]
  A -->|outbox rows| P
  A -->|background delivery| T[Telegram Bot API]
  A -->|geocode, 1 req/s| N[OSM Nominatim]
  A -->|nearby places| O[OSM Overpass]
  TG[Telegram] -->|webhook + secret token| A
  A -->|OTLP traces, metrics| C[OTel Collector] --> G[Grafana LGTM]
```

## Components

| Component | Tech | Notes |
|---|---|---|
| Frontend | React, TypeScript, Vite | Talks to the API only through the generated client |
| API | FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 | `backend/app`; OpenAPI 3.1 generated and committed as `docs/specs/openapi.yaml` |
| Database | PostgreSQL 17 | Constraints enforce invariants (positive rent, one confirmed booking per slot) |
| Auth | Argon2id password hashes, HS256 JWT bearer tokens | Object-level checks on every owner-scoped route |
| Notifications | Outbox table + background delivery | API requests never wait on Telegram |
| External APIs | Nominatim, Overpass, Telegram | `app/integrations/resilience.py`: timeouts, retries with exponential backoff and full jitter, circuit breaker; recorded fixtures in tests |
| Telemetry | OpenTelemetry SDK, OTLP/HTTP | Traces for HTTP, SQL and outgoing HTTP; JSON logs with trace_id |

## Failure modes

| Failure | Behaviour |
|---|---|
| Nominatim down | Listing is saved without coordinates; distance search skips it |
| Overpass down | Nearby returns `available: false` |
| Telegram down | Outbox rows stay unsent and are retried up to 5 times |
| Two renters book one slot | Partial unique index; one gets 201, the other 409 |
| Database down | `/readyz` returns 503, pod leaves the load balancer |
