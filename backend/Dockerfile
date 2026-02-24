# LabelOS Backend - Dockerfile for Railway
# Build version: 2026-02-24-v2
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libffi-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Filter out emergentintegrations and install remaining dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    sed '/emergentintegrations/d' requirements.txt > requirements_clean.txt && \
    pip install --no-cache-dir -r requirements_clean.txt || pip install --no-cache-dir -r requirements.txt

# Install emergentintegrations from custom index (will fail gracefully if unavailable)
RUN pip install --no-cache-dir emergentintegrations --extra-index-url https://d33sy5i8bnduwe.cloudfront.net/simple/ || echo "emergentintegrations skipped"

# Copy application code
COPY . .

# Set default environment variables
ENV PORT=8001
ENV DB_NAME=labelos
ENV PYTHONUNBUFFERED=1

# Expose port
EXPOSE 8001

# Run with shell to expand PORT variable
CMD sh -c "uvicorn server:app --host 0.0.0.0 --port $PORT"
