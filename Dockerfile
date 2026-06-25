# syntax=docker/dockerfile:1
# ---------------------------------------------------------
# Multi-stage Dockerfile for DocMind RAG Application
# ---------------------------------------------------------

# --- Stage 1: Builder (compile heavy deps) ---
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ libc-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# --- Stage 2: Runtime (slim, no compiler) ---
FROM python:3.11-slim AS runtime

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY . .

# Create non-root user for security
RUN useradd -m -r appuser && \
    mkdir -p /app/chroma_db /app/evaluation_results /app/logs && \
    chown -R appuser:appuser /app

USER appuser

# Expose Streamlit and API ports
EXPOSE 8501 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')" || exit 1

# Run with optimized settings
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_MAX_UPLOAD_SIZE=50

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
