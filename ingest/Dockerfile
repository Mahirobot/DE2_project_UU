FROM python:3.10-slim
WORKDIR /app

# Install runtime dependencies (cached if requirements.txt doesn't change)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy code
COPY github_ingest.py .

ENV GITHUB_TOKEN=${GITHUB_TOKEN}
ENV PULSAR_SERVICE_URL=${PULSAR_SERVICE_URL}

CMD ["python", "github_ingest.py"]
