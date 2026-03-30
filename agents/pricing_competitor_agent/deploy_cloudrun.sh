#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "SCRIPT_DIR=$SCRIPT_DIR"
echo "PROJECT_ROOT=$PROJECT_ROOT"

# Load .env file from script directory or workspace root
if [ -f "$SCRIPT_DIR/.env" ]; then
    echo "Loading from SCRIPT_DIR/.env"
    set -a; source "$SCRIPT_DIR/.env"; set +a
elif [ -f "$PROJECT_ROOT/.env" ]; then
    echo "Loading from PROJECT_ROOT/.env"
    set -a; source "$PROJECT_ROOT/.env"; set +a
else
    echo "No .env file found!"
fi

# Fail if required variables are not set in .env
if [ -z "$PROJECT_ID" ] || [ -z "$REGION" ] || [ -z "$UPLOAD_BUCKET" ] || [ -z "$SERVICE_ACCOUNT" ] || [ -z "$AGENT_URL" ] || [ -z "$MCP_TOOLBOX_URL" ] || [ -z "$DOCKER_REPOSITORY" ]; then
    echo "ERROR: Required variables (PROJECT_ID, REGION, UPLOAD_BUCKET, SERVICE_ACCOUNT, AGENT_URL, MCP_TOOLBOX_URL, DOCKER_REPOSITORY) are not set in .env"
    exit 1
fi

IMAGE_TAG="$DOCKER_REPOSITORY/generic-pricing-competitor-agent:latest"

echo "Building container for Pricing Competitor Agent..."
gcloud builds submit "$PROJECT_ROOT" \
  --config="$SCRIPT_DIR/cloudbuild.yaml" \
  --project "$PROJECT_ID"

if [ $? -ne 0 ]; then
    echo "Cloud Build failed"
    exit 1
fi

echo "Deploying to Cloud Run..."
gcloud run deploy generic-pricing-competitor-agent \
  --image "$IMAGE_TAG" \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --allow-unauthenticated \
  --port 8080 \
  --service-account "$SERVICE_ACCOUNT" \
  --set-env-vars "GOOGLE_CLOUD_PROJECT=$PROJECT_ID,GOOGLE_CLOUD_LOCATION=$REGION,GOOGLE_GENAI_USE_VERTEXAI=true,UPLOAD_BUCKET=$UPLOAD_BUCKET,BIGQUERY_DATASET_ID=${BIGQUERY_DATASET_ID:-gemini_enterprise},LOCAL_TESTING=false,AGENT_URL=${AGENT_URL:-https://generic-pricing-competitor-agent-599200894113.us-central1.run.app},MCP_TOOLBOX_URL=${MCP_TOOLBOX_URL:-https://generic-mcp-toolbox-599200894113.us-central1.run.app}"

if [ $? -eq 0 ]; then
    echo "Pricing Agent deployed to Cloud Run successfully!"
else
    echo "Cloud Run deployment failed."
    exit 1
fi
