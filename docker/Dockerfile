FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

# Runtime libs required by boosting wheels (libgomp1) and container healthchecks (curl).
# geopandas/pyogrio/shapely ship self-contained manylinux wheels for Python 3.10 slim.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgomp1 \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install pinned project dependencies first for optimal Docker layer caching.
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy project configuration and package source; data and notebooks are mounted via volumes.
COPY pyproject.toml .
COPY src/ ./src/

EXPOSE 8888

# Local development default (no token). Override via command or environment in shared hosts.
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root", "--ServerApp.token=", "--ServerApp.password="]
