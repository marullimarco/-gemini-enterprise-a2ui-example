FROM python:3.11-slim

WORKDIR /app

# Install curl
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Download toolbox binary
RUN curl -L -o toolbox https://storage.googleapis.com/genai-toolbox/v0.27.0/linux/amd64/toolbox
RUN chmod +x toolbox

# Copy configuration
COPY tools.yaml .

# Expose port
EXPOSE 8080

# Entrypoint
ENTRYPOINT ["./toolbox", "--tools-file=tools.yaml", "--prebuilt", "bigquery", "--address=0.0.0.0", "--port=8080"]
