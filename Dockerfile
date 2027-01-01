FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps (slim, no torch/transformers)
COPY requirements-deploy.txt ./
RUN pip install --no-cache-dir -r requirements-deploy.txt

# Copy project
COPY . .

# Build database from dataset CSVs
RUN python scripts/import_dataset.py

# Expose port (Fly sets PORT env var)
EXPOSE 8080

# Run with gunicorn
CMD gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 2 --timeout 60 "api.app:app"
