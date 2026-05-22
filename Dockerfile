FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY app ./app
COPY tests ./tests
COPY alembic ./alembic
COPY alembic.ini ./

RUN pip install --upgrade pip setuptools wheel \
    && pip install --no-cache-dir -e ".[dev]"

EXPOSE 8000
