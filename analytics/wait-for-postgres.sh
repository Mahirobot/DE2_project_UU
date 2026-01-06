#!/bin/sh
set -e

echo "Waiting for Postgres at $DB_HOST:$DB_PORT..."

until pg_isready -h "$DB_HOST" -p "$DB_PORT"; do
  sleep 1
done

echo "Postgres is ready — starting application..."
exec python github_consumer.py
