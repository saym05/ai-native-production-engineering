# syntax=docker/dockerfile:1.7
# Turaq API image. Multi-stage: uv resolves the locked deps into /app/.venv,
# the runtime stage copies only the venv and the source, and runs as a non-root uid.
#
# Targets:
#   runtime (default)  uvicorn on :8000
#   migrate            `alembic upgrade head`, used by the compose `migrate` service and the k8s Job
#
# Both stages use the same pinned python:3.12-slim digest so the venv interpreter symlink
# (/usr/local/bin/python3.12) exists in the runtime stage.

ARG PYTHON_IMAGE=python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.9.17@sha256:5cb6b54d2bc3fe2eb9a8483db958a0b9eebf9edff68adedb369df8e7b98711a2

FROM ${UV_IMAGE} AS uv

# ---------- build stage ----------
FROM ${PYTHON_IMAGE} AS build
COPY --from=uv /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON=/usr/local/bin/python3.12 \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app
# Dependencies first for layer caching; the project itself is not a package.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project

# ---------- runtime stage ----------
FROM ${PYTHON_IMAGE} AS runtime
LABEL org.opencontainers.image.source="https://github.com/saym05/ai-native-production-engineering" \
      org.opencontainers.image.title="turaq-api"
# Pick up Debian security fixes published after the base digest was cut.
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 10001 turaq \
 && useradd --system --uid 10001 --gid turaq --no-create-home --shell /usr/sbin/nologin turaq
ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=build --chown=root:root /app/.venv /app/.venv
COPY --chown=root:root alembic.ini ./
COPY --chown=root:root migrations ./migrations
COPY --chown=root:root app ./app
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2).status == 200 else 1)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--no-server-header", "--no-access-log"]

# ---------- migration target ----------
FROM runtime AS migrate
CMD ["alembic", "upgrade", "head"]

# Default target when no --target is given.
FROM runtime
