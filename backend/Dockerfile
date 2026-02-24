FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y gcc curl && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --upgrade pip && sed -i '/emergentintegrations/d' requirements.txt && pip install -r requirements.txt
RUN pip install resend emergentintegrations --extra-index-url https://d33sy5i8bnduwe.cloudfront.net/simple/ || true
COPY . .
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-8001}"]
