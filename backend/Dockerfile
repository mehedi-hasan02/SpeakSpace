# ---------- Stage 1: install production dependencies ----------
FROM python:3.13-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.0 /uv /usr/local/bin/uv

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

# Copy only the dependency files first, so this layer is cached
# until pyproject.toml or uv.lock changes.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project --no-dev


# ---------- Stage 2: development ----------
# Adds the dev tools (pytest, ruff, mypy). docker-compose.override.yml
# mounts the source folders over the copied code, so edits reload without
# a rebuild. Build it with: docker build --target dev
FROM builder AS dev

RUN uv sync --locked --no-install-project

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Fetch the files the LiveKit voice plugins need at build time, so the agent
# never downloads models while a learner waits.
RUN python -m livekit.agents download-files

COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini ./

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]


# ---------- Stage 3: production runtime ----------
# The default target. Runs as a non-root user with no dev tools.
# Migrations are not run here: the migrate service in docker compose
# (or a pre-deploy command) runs "alembic upgrade head" once.
FROM python:3.13-slim AS runtime

RUN groupadd --system app && useradd --system --gid app --create-home app

# The agent saves the learner's speech here until the evaluator has made the
# report. A new named volume copies this folder's owner, so the app user can write.
RUN mkdir /recordings && chown app:app /recordings

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER app

# Fetch the voice plugin files as the app user, so they land in its own cache.
# Silero VAD and the turn detector ship inside their wheels today, so this
# mostly proves the plugins load inside the image.
RUN python -m livekit.agents download-files

# Code last: it changes most often, so the layers above stay cached.
COPY --chown=app:app app/ ./app/
COPY --chown=app:app alembic/ ./alembic/
COPY --chown=app:app alembic.ini ./

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
