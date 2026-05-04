# ── Stage 1: builder ────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# Install Poetry
RUN pip install --no-cache-dir "poetry>=2.0.0,<3.0.0"

# Copy dependency files
COPY pyproject.toml poetry.lock* ./

# Install runtime deps + AI + RAG extras (no venv, no dev deps, no root project)
RUN poetry config virtualenvs.create false && \
    poetry install --only main --extras "ai rag" --no-root --no-interaction --no-ansi

# ── Stage 2: runtime ────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

# Non-root user
RUN useradd -m -u 1000 spm
WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application source
COPY src/ ./src/
COPY pyproject.toml ./

# Data directory for SQLite and Chroma
RUN mkdir -p /data && chown spm:spm /data

USER spm

ENV DB_PATH=/data/monitor.db \
    RAG_CHROMA_PATH=/data/chroma \
    APP_HOST=0.0.0.0 \
    APP_PORT=8000 \
    PYTHONPATH=/app/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"

CMD ["python", "-m", "jotelulu_javier.main"]
