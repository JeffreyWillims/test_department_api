#!/bin/sh

# Stop script execution on errors
set -e

echo "Waiting for Postgres..."

# Loop until netcat checks port 5432 is open on host 'db'
while ! nc -z db 5432; do
  sleep 0.1
done

echo "Postgres started!"

# Run migrations automatically on container start
echo "Running migrations..."
alembic upgrade head

# Exec allows the process (uvicorn) to take over PID 1 (important for signals)
echo "Starting server..."
exec "$@"