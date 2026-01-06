FROM python:3.10-slim

WORKDIR /app

# Install pg_isready (from postgresql-client)
RUN apt-get update && apt-get install -y postgresql-client && apt-get clean

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY github_consumer.py .
COPY charts.py .

# Add wait-for script
COPY wait-for-postgres.sh .
RUN chmod +x wait-for-postgres.sh

# Environment variables for configuration (injected by docker-compose)
ENV GITHUB_TOKEN=${GITHUB_TOKEN}
ENV PULSAR_SERVICE_URL=${PULSAR_SERVICE_URL}
ENV DB_HOST=${DB_HOST}
ENV DB_NAME=${DB_NAME}
ENV DB_USER=${DB_USER}
ENV DB_PASS=${DB_PASS}
ENV DB_PORT=${DB_PORT}

# Use wait-for script to wait until Postgres is ready
CMD ["./wait-for-postgres.sh"]

