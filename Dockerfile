# syntax=docker/dockerfile:1

# ---------------------------------------------------------------
# Stage 1: build the Next.js frontend as a static export (frontend/out)
# ---------------------------------------------------------------
FROM node:24-bookworm-slim AS frontend-build
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---------------------------------------------------------------
# Stage 2: FastAPI backend serving the API and the static frontend
# ---------------------------------------------------------------
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS runtime

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/app/backend/.venv/bin:$PATH" \
    STATIC_DIR=/app/frontend/out \
    DATABASE_PATH=/app/data/prelegal.db

WORKDIR /app/backend

# Install dependencies first so this layer is cached when only application code changes.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY backend/app ./app
RUN uv sync --locked --no-dev

COPY --from=frontend-build /src/frontend/out /app/frontend/out

RUN useradd --system --home /app prelegal \
    && mkdir -p /app/data \
    && chown -R prelegal /app/data
USER prelegal

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
