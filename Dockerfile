FROM python:3.11-slim

# Set working directory to /app
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy generated lockfile
COPY requirements_cloudrun.txt requirements.txt

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy everything into /app (supporting full src/ references)
COPY . .

# Expose FastAPI listening port
EXPOSE 8080

# Command to boot the custom server entrypoint
ENV PORT=8080
CMD ["sh", "-c", "uvicorn agents.pricing_competitor_agent.main:app --host 0.0.0.0 --port ${PORT}"]
