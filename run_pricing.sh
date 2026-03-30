#!/bin/bash
# Startup script for Pricing Competitor Agent Ecosystem

# Kill any existing processes on relevant ports to prevent bind errors
FASTAPI_PORT=8000
ADK_WEB_PORT=8100
TOOLBOX_PORT=8085

echo "Cleaning up existing processes on ports $FASTAPI_PORT, $ADK_WEB_PORT, $TOOLBOX_PORT..."
lsof -ti:$FASTAPI_PORT | xargs kill -9 2>/dev/null || true
lsof -ti:$ADK_WEB_PORT | xargs kill -9 2>/dev/null || true
lsof -ti:$TOOLBOX_PORT | xargs kill -9 2>/dev/null || true

echo "=== Starting Pricing Competitor Agent Ecosystem ==="

# 1. Start the MCP Toolbox server in the background
echo "Starting MCP Toolbox Server on port $TOOLBOX_PORT..."
cd agents/pricing_competitor_agent

# Ensure we have the binary
if [ ! -f ./toolbox-binary ]; then
  echo "Downloading MCP Toolbox Binary..."
  curl -L https://storage.googleapis.com/genai-toolbox/bin/toolbox-0.6.0-darwin-arm64 -o toolbox-binary
  chmod +x toolbox-binary
fi

# Load environmental variables for BigQuery MCP tools
# Load .env file from workspace root or script directory
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$SCRIPT_DIR/../../.env" ]; then
    export $(cat "$SCRIPT_DIR/../../.env" | xargs)
elif [ -f "$SCRIPT_DIR/.env" ]; then
    export $(cat "$SCRIPT_DIR/.env" | xargs)
fi

# Fail if required variables are not set in .env
if [ -z "$PROJECT_ID" ] || [ -z "$REGION" ] || [ -z "$UPLOAD_BUCKET" ]; then
    echo "ERROR: Required variables (PROJECT_ID, REGION, UPLOAD_BUCKET) are not set in .env"
    exit 1
fi

export BIGQUERY_PROJECT="$PROJECT_ID"
export BIGQUERY_LOCATION="$REGION"
export GOOGLE_CLOUD_PROJECT="$PROJECT_ID"
export GOOGLE_CLOUD_LOCATION="$REGION"
export UPLOAD_BUCKET="$UPLOAD_BUCKET"

# Run in background
./toolbox-binary --tools-file mcp_toolbox/tools.yaml --prebuilt bigquery -p $TOOLBOX_PORT > mcp_toolbox/toolbox_live.log 2>&1 &
TOOLBOX_PID=$!

echo "Toolbox started with PID $TOOLBOX_PID. Waiting for warm up..."
sleep 4

# 2. Start A2A FastAPI Server
echo "Starting A2A FastAPI Server on port $FASTAPI_PORT..."
cd ../..
export PORT=$FASTAPI_PORT
uv run python3 -m agents.pricing_competitor_agent.main &
FASTAPI_PID=$!
echo "FastAPI Server started with PID $FASTAPI_PID."

# Trap to kill background processes on script exit (Ctrl+C or completion)
trap "echo 'Stopping background services...'; kill $TOOLBOX_PID $FASTAPI_PID" EXIT

# 3. Launch ADK Web
echo "Launching ADK Web UI on port $ADK_WEB_PORT..."
uv run adk web agents/ --port $ADK_WEB_PORT

# Wait to keep background processes alive properly
wait
