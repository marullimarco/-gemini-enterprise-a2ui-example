import logging
import os
import sys
import json

# Ensure project root is in sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from dotenv import load_dotenv
from fastapi import FastAPI
import uvicorn

from a2a.server.apps.jsonrpc.starlette_app import A2AStarletteApplication
from a2a.server.request_handlers.default_request_handler import DefaultRequestHandler
from a2a.server.tasks.inmemory_task_store import InMemoryTaskStore
from a2a.types import AgentCard
from starlette.middleware.cors import CORSMiddleware

from .src.common.usage_logger import _setup_logger, usage_logger
from .executor import PricingExecutor

# Load environment variables from agent dir, then fallback to root .env
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
load_dotenv(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../.env')))

# os.environ["GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY"] = "true"
# os.environ["OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT"] = "true"

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_setup_logger()

# Constants
try:
    usage_logger.info("Initializing PROJECT_ID and PORT.")
    PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT")
    PORT = int(os.getenv("PORT", 8000))
except Exception as e:
    usage_logger.error(f"Failed loading env: {e}")


def create_app():
    usage_logger.info("Entering create_app()...")
    
    usage_logger.info("Instantiating PricingExecutor...")
    executor = PricingExecutor()
    usage_logger.info("PricingExecutor instantiated.")
    
    # Load Agent Card (assuming it exists or load a default)
    usage_logger.info("Loading AgentCard...")
    card_path = os.path.join(os.path.dirname(__file__), "agent_card.json")
    if not os.path.exists(card_path):
        dummy_card = {
            "name": "Generic Agent",
            "description": "Default generated agent card",
            "supported_models": ["gemini-2.5-flash"],
        }
        with open(card_path, "w") as f:
            f.write(json.dumps(dummy_card))
            
    with open(card_path, "r") as f:
        agent_card = AgentCard.model_validate_json(f.read())
    usage_logger.info("AgentCard initialized.")

    usage_logger.info("Creating InMemoryTaskStore and DefaultRequestHandler...")
    task_store = InMemoryTaskStore()
    handler = DefaultRequestHandler(agent_executor=executor, task_store=task_store)
    usage_logger.info("Handler ok.")

    usage_logger.info("Building A2AStarletteApplication...")
    rpc_url = os.getenv("A2A_RPC_URL", "/a2a/v1/json-rpc")
    app = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=handler,
    ).build(rpc_url=rpc_url)
    usage_logger.info("A2AStarletteApplication built.")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "OPTIONS", "HEAD"],
        allow_headers=["*"],
        expose_headers=["Location", "x-goog-resumable"],
    )

    from starlette.responses import JSONResponse, HTMLResponse, Response

    # Custom Routes
    from .src.common.gcs_utils import generate_upload_signed_url

    async def get_upload_signed_url_route(request):
        if request.method == "OPTIONS":
            return Response(
                status_code=200,
                headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "POST, OPTIONS",
                    "Access-Control-Allow-Headers": "*",
                }
            )
        try:
            body = await request.json()
            filename = body.get("filename")
            content_type = body.get("contentType", "application/octet-stream")
            if not filename:
                return JSONResponse({"error": "filename is required"}, status_code=400)
            signed_url = generate_upload_signed_url(filename, content_type)
            return JSONResponse({"signed_url": signed_url})
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)

    app.add_route("/get_upload_signed_url", get_upload_signed_url_route, methods=["POST", "OPTIONS"])

    async def notify_upload_complete_route(request):
        if request.method == "OPTIONS":
            return Response(
                status_code=200,
                headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "POST, OPTIONS",
                    "Access-Control-Allow-Headers": "*",
                }
            )
        try:
            body = await request.json()
            filename = body.get("filename")
            if not filename:
                return JSONResponse({"error": "filename is required"}, status_code=400)

            # Point to local tools for BQ ingestion
            from .tools.bq_tools import load_gcs_file_to_bigquery
            load_result = load_gcs_file_to_bigquery(filename)
            return JSONResponse({"status": "ok", "result": str(load_result)})
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)

    app.add_route("/notify_upload_complete", notify_upload_complete_route, methods=["POST", "OPTIONS"])

    async def upload_page_route(request):
        try:
            filepath = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend/upload.html"))
            with open(filepath, "r") as f:
                return HTMLResponse(f.read())
        except Exception as e:
            return HTMLResponse(f"Failed to load upload page: {e}", status_code=500)

    async def upload_form_route(request):
        if request.method == "OPTIONS":
            return Response(
                status_code=200,
                headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "POST, OPTIONS",
                    "Access-Control-Allow-Headers": "*",
                }
            )
        try:
            form = await request.form()
            file_item = form.get("file")
            if not file_item:
                return HTMLResponse("<html><body>❌ Error: No file uploaded.</body></html>", status_code=400)
                
            contents = await file_item.read()
            filename = file_item.filename
            content_type = file_item.headers.get("Content-Type", "application/octet-stream")
            
            session_url = generate_upload_signed_url(filename, content_type)
            
            import requests as http_requests
            put_response = http_requests.put(session_url, data=contents, headers={"Content-Type": content_type})
            if put_response.status_code not in (200, 201):
                return HTMLResponse(f"<html><body>❌ GCS Upload Error: {put_response.status_code}</body></html>", status_code=500)
                
            from .tools.bq_tools import load_gcs_file_to_bigquery
            load_result = load_gcs_file_to_bigquery(filename)
            return HTMLResponse(f"<html><body>✅ Ingestion Complete!<br>{load_result}</body></html>")
        except Exception as e:
            return HTMLResponse(f"<html><body>❌ Error: {str(e)}</body></html>", status_code=500)

    app.add_route("/upload", upload_page_route, methods=["GET"])
    app.add_route("/upload_form", upload_form_route, methods=["POST", "OPTIONS"])

    async def test_post_policy_route(request):
        """Debug endpoint: generates POST policy and tests it with a tiny upload."""
        try:
            from .src.common.gcs_utils import generate_post_policy
            policy = generate_post_policy("_test_post_policy.csv")

            # Try uploading a test file using the policy
            import requests as http_requests
            files = {"file": ("_test_post_policy.csv", b"test,data\n1,2\n", "text/csv")}
            data = dict(policy["fields"])
            resp = http_requests.post(policy["url"], data=data, files=files)

            result = {
                "policy_url": policy["url"],
                "policy_fields": list(policy["fields"].keys()),
                "upload_status": resp.status_code,
                "upload_response": resp.text[:500],
            }
            return JSONResponse(result)
        except Exception as e:
            import traceback
            return JSONResponse({"error": str(e), "traceback": traceback.format_exc()}, status_code=500)

    app.add_route("/test_post_policy", test_post_policy_route, methods=["GET"])

    async def get_post_policy_route(request):
        """Returns a valid V4 POST policy for the frontend to submit."""
        if request.method == "OPTIONS":
            return Response(
                status_code=200,
                headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "POST, OPTIONS",
                    "Access-Control-Allow-Headers": "*",
                }
            )
        try:
            from .src.common.gcs_utils import generate_post_policy
            # Filename prefix could be pulled from the request, but we can generate a generic one
            # because the policy condition in gcs_utils is just ["starts-with", "$key", ""]
            policy = generate_post_policy("retail_pricing_update.csv")
            return JSONResponse({"status": "ok", "policy": policy})
        except Exception as e:
            import traceback
            return JSONResponse({"error": str(e), "traceback": traceback.format_exc()}, status_code=500)

    app.add_route("/get_post_policy", get_post_policy_route, methods=["GET", "POST", "OPTIONS"])

    async def get_upload_html_route(request):
        """Dynamically renders the upload form with a fresh signed POST policy."""
        try:
            from .src.common.gcs_utils import generate_post_policy
            policy = generate_post_policy("retail_pricing_update.csv")
            
            filepath = os.path.abspath(os.path.join(os.path.dirname(__file__), "templates", "upload_template.html"))
            with open(filepath, "r") as f:
                html_content = f.read()
                
            # Perform string replacement server-side
            html_content = html_content.replace("POST_POLICY_URL_PLACEHOLDER", policy["url"])
            if "x-goog-algorithm" in policy["fields"]:
                html_content = html_content.replace("POST_POLICY_ALGORITHM_PLACEHOLDER", policy["fields"]["x-goog-algorithm"])
                html_content = html_content.replace("POST_POLICY_CREDENTIAL_PLACEHOLDER", policy["fields"]["x-goog-credential"])
                html_content = html_content.replace("POST_POLICY_DATE_PLACEHOLDER", policy["fields"]["x-goog-date"])
                html_content = html_content.replace("POST_POLICY_B64_PLACEHOLDER", policy["fields"]["policy"])
                html_content = html_content.replace("POST_POLICY_SIGNATURE_PLACEHOLDER", policy["fields"]["x-goog-signature"])
            
            return HTMLResponse(content=html_content, status_code=200)
        except Exception as e:
            import traceback
            return HTMLResponse(f"<html><body>Failed to generate POST policy: {e}<br>{traceback.format_exc()}</body></html>", status_code=500)

    app.add_route("/get_upload_html", get_upload_html_route, methods=["GET"])

    usage_logger.info("Returning standard app.")
    return app

usage_logger.info("Calling create_app()...")
app = create_app()
usage_logger.info("App creation complete!")

if __name__ == "__main__":
    usage_logger.info(f"Starting uvicorn on 0.0.0.0:{PORT}...")
    uvicorn.run(app, host="0.0.0.0", port=PORT)
