# Sandbox image for the orchestrator's model-driven steps (orchestrator/sandbox.py).
# Dependencies are baked in: at run time the container has no package registry access.
# Built by `python -m orchestrator sandbox-build`, which prepares the small build context.
FROM ghcr.io/astral-sh/uv:0.9.17 AS uv

FROM node:22-bookworm-slim
ARG CLAUDE_VERSION=2.1.308
COPY --from=uv /uv /bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && npm install -g --no-audit --no-fund "@anthropic-ai/claude-code@${CLAUDE_VERSION}"

ENV UV_PYTHON_INSTALL_DIR=/opt/python UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy
COPY backend/pyproject.toml backend/uv.lock backend/.python-version /deps/backend/
RUN cd /deps/backend && uv sync --locked --no-install-project
# Node resolves modules by walking up from /work/frontend, so /node_modules serves them.
COPY frontend/package.json frontend/package-lock.json /deps/frontend/
RUN cd /deps/frontend && npm ci --no-audit --no-fund && mv node_modules /node_modules

ENV UV_OFFLINE=1 UV_NO_SYNC=1 UV_CACHE_DIR=/tmp/uv-cache \
    PATH="/opt/venv/bin:/node_modules/.bin:${PATH}" HOME=/tmp PYTHONDONTWRITEBYTECODE=1
USER 1000:1000
WORKDIR /work
