#!/bin/bash
# Startup both frontend and A2A backend for A2UI Demo

# Colors for logging from run_agents.sh example
GREEN='\033[0;32m'
CYAN='\033[0;36m'
RED='\033[0;31m'
NC='\033[0m'

function log_color {
    local color=$1
    local prefix=$2
    while read line; do
        echo -e "${color}[${prefix}] ${line}${NC}"
    done
}

echo -e "${RED}=== Cleaning up ports 8000, 8082, and 8085 ===${NC}"
lsof -ti:8000 | xargs kill -9 2>/dev/null || true
lsof -ti:8082 | xargs kill -9 2>/dev/null || true
lsof -ti:8085 | xargs kill -9 2>/dev/null || true

echo -e "${YELLOW}=== Starting MCP Toolbox Server (Port 8085) ===${NC}"
cd agents/pricing_competitor_agent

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

./toolbox-binary --tools-file mcp_toolbox/tools.yaml --prebuilt bigquery -p 8085 > mcp_toolbox/toolbox_live.log 2>&1 &
TOOLBOX_PID=$!
cd ../..
echo "Toolbox started with PID $TOOLBOX_PID. Waiting for warm up..."
sleep 4

echo -e "${CYAN}=== Starting HTTP Frontend (Port 8000) ===${NC}"
cd frontend
# Pipe into log_color in background
python3 -m http.server 8000 2>&1 | log_color "${CYAN}" "Frontend" &
FRONTEND_PID=$!
cd ..

echo -e "${GREEN}=== Starting A2A Backend Agent (Port 8082) ===${NC}"
export PYTHONPATH=$PWD:$PYTHONPATH
# Pipe into log_color in background
uv run uvicorn agents.pricing_competitor_agent.main:app --port 8082 --host 127.0.0.1 --log-level debug 2>&1 | log_color "${GREEN}" "Backend" &

BACKEND_PID=$!

echo ""
echo -e "${GREEN}==== BOTH SERVERS LAUNCHED ====${NC}"
echo "📊 Frontend dashboard: http://localhost:8000"
echo "🤖 A2A Live Endpoint: http://localhost:8082"
echo "Streaming logs below..."
echo ""
echo "Keep this terminal open. Press Ctrl+C to stop both servers."

# Trap exit to clean up background processes
trap "echo -e '${RED}Stopping servers...${NC}'; kill $FRONTEND_PID $BACKEND_PID $TOOLBOX_PID 2>/dev/null; exit" INT TERM

wait
