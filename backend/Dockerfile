# LabelOS Backend - Dockerfile for Railway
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

# Create a filtered requirements file without emergentintegrations
RUN grep -v "emergentintegrations" requirements.txt > requirements_filtered.txt || cp requirements.txt requirements_filtered.txt

# Install Python dependencies (excluding emergentintegrations)
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements_filtered.txt

# Install emergentintegrations from custom index
RUN pip install --no-cache-dir emergentintegrations --extra-index-url https://d33sy5i8bnduwe.cloudfront.net/simple/

# Copy application code
COPY . .

# Expose port
EXPOSE 8001

# Run the application
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-8001}"]
