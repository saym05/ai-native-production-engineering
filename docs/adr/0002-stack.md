# ADR-0002: Stack: FastAPI + PostgreSQL + React

Status: accepted, 2026-12-11. Issue #12.

Decision: Python 3.12 with FastAPI, SQLAlchemy 2 and Alembic on PostgreSQL 17; React + TypeScript + Vite frontend.

Why: FastAPI emits OpenAPI 3.1 natively, which gives the contract-first gate for free (CI regenerates and diffs). PostgreSQL gives partial unique indexes for the booking lock and runs on every approved managed platform. The team already reads Python and TypeScript.

Rejected: Node/NestJS backend (no stronger contract story, two languages anyway for the agent tooling); SQLite (no row-level concurrency, not acceptable for the 10K to 100K tiers).
