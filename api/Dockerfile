FROM python:3.12-slim AS deps

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app
ENV UV_LINK_MODE=copy UV_HTTP_TIMEOUT=300
ENV PATH="/app/.venv/bin:$PATH"
ENV HF_HOME=/app/.cache/models

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project --extra agent

FROM deps AS base
COPY src ./src
COPY alembic.ini ./
COPY alembic ./alembic
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --extra agent

FROM base AS api
EXPOSE 8000
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS agent
EXPOSE 8484
CMD ["uvicorn", "src.agent.app:app", "--host", "0.0.0.0", "--port", "8484"]

FROM base AS agent-runner
RUN useradd --create-home --uid 10001 runner && mkdir -p /app/runner-data && chown runner /app/runner-data
USER runner
EXPOSE 8585
CMD ["uvicorn", "src.agent_runner.app:app", "--host", "0.0.0.0", "--port", "8585"]

FROM base AS migrator
CMD ["sh", "-c", "alembic upgrade head && python -m src.core.db_roles"]

FROM base AS embed-worker
CMD ["python", "-m", "src.embed_worker"]

FROM base AS google-sync
CMD ["python", "-m", "src.google_sync"]

FROM deps AS crawler-deps
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project --extra agent --extra crawler \
    && playwright install --with-deps chromium \
    && useradd --create-home --uid 10001 crawler

FROM crawler-deps AS crawler
COPY src ./src
COPY alembic.ini ./
COPY alembic ./alembic
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --extra agent --extra crawler
USER crawler
CMD ["python", "-m", "src.crawler_worker"]
