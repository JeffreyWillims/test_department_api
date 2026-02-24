# Base Image: Slim version is lighter and safer (less attack surface)
FROM python:3.12-slim

# Environment Variables
ENV PYTHONUNBUFFERED=1 \
    POETRY_VERSION=1.8.2 \
    POETRY_VIRTUALENVS_CREATE=false \
    PYTHONPATH=/app

# System Dependencies
# netcat-openbsd - for waiting DB (legacy approach, but reliable)
# curl - for healthchecks if needed
RUN apt-get update && apt-get install -y --no-install-recommends \
    netcat-openbsd \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install "poetry==$POETRY_VERSION"

WORKDIR /app

# Layer Caching Strategy:
# 1. Copy only dependency definitions first
COPY pyproject.toml poetry.lock* ./

# 2. Install dependencies (cached if pyproject.toml didn't change)
RUN poetry install --no-root --no-interaction --no-ansi

# 3. Copy the rest of the application code
COPY . .

# 4. Copy and setup entrypoint
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
# Default command (can be overridden in docker-compose)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]