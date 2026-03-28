FROM python:3.11-slim

WORKDIR /app

# Install netcat for wait-for-db.sh (nc command)
RUN apt-get update && apt-get install -y netcat-openbsd && rm -rf /var/lib/apt/lists/*

# Copy and install dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app source
COPY . .

# Make wait script executable
RUN chmod +x wait-for-db.sh

EXPOSE 8000

# Wait for DB, then start FastAPI
CMD ["./wait-for-db.sh", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
