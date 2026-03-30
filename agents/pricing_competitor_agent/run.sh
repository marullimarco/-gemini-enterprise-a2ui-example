#!/bin/bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

# Start the MCP toolbox in the background
cd mcp_toolbox
./toolbox-binary --config tools.yaml -p 8085 > toolbox.log 2>&1 &
TOOLBOX_PID=$!
cd ..

echo "Started MCP Toolbox on port 8085 (PID: $TOOLBOX_PID)"
echo "Waiting 5 seconds for it to bind..."
sleep 5

# Trap EXIT to kill toolbox when script exits
trap "kill $TOOLBOX_PID 2>/dev/null" EXIT INT TERM

# Start the ADK Agent
echo "Starting ADK Agent on port 8000"
uv run python -m src.main
