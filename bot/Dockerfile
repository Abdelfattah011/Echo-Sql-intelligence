# ECHO Slack Bot - Dockerfile
# Build: docker build -t echo-bot -f bot/Dockerfile .

FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy bot application
COPY bot/ ./bot/
COPY api/ ./api/
COPY Engine/ ./Engine/
COPY benchmark/ ./benchmark/
COPY loader.py .
COPY run_and_load.py .

# Copy database migrations
COPY db/ ./db/

# Set Python path
ENV PYTHONPATH=/app

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')"

# Run the bot
CMD ["python", "-m", "uvicorn", "bot.app:app", "--host", "0.0.0.0", "--port", "8080"]