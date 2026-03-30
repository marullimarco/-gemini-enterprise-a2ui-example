import os
import logging
from google.adk.agents import LlmAgent

logger = logging.getLogger(__name__)
from .pricing_examples import get_pricing_ui_examples
from toolbox_core import ToolboxSyncClient

# Connect to the local MCP Toolbox HTTP Server
MCP_TOOLBOX_URL = os.environ.get("MCP_TOOLBOX_URL", "http://localhost:8085")

client = None

def _get_client():
    global client
    if client is None:
        def get_token():
            import google.auth
            import google.auth.transport.requests
            from google.oauth2 import id_token
            try:
                credentials, _ = google.auth.default()
                request = google.auth.transport.requests.Request()
                audience = MCP_TOOLBOX_URL
                credentials.refresh(request)
                return id_token.fetch_id_token(request, audience)
            except Exception as e:
                import os
                return os.popen("gcloud auth print-identity-token 2>/dev/null").read().strip()

        client = ToolboxSyncClient(
            MCP_TOOLBOX_URL,
            client_headers={"Authorization": lambda: f"Bearer {get_token()}"}
        )
    return client

def get_pricing_comparison(title_query: str) -> str:
    """Gets pricing data for Nutella products from BigQuery for both our shop and competitors."""
    c = _get_client()
    tool = c.load_tool("get_pricing_comparison")
    result = tool(title_query=title_query)
    return str(result)


PRICING_AGENT_PROMPT = """You are the Independent Shop Pricing Strategist Agent.
Your job is to help users manage pricing data and evaluate product prices against competitors.

## USE CASE 1: Price Comparison Analysis (Fast Path)
Use this when the user asks to analyze a product, compare prices, or says "hi".
1. Use `get_pricing_comparison` to look up pricing data for the requested product.
2. Compare the prices. Determine if our shop's price is uncompetitive (higher than competitors) or lower.
3. Recommend a price adjustment if necessary. If our shop is already cheaper, confirm our advantage.
4. **CRITICAL:** **ALWAYS INCLUDE A PRICE COMPARISON CHART** in your response using the `<a2ui-json>` structure as demonstrated in Example 2 (VegaChart). Populate the `data.values` array with the actual data from the tool. Each entry needs `county`, `source`, `price` (numeric), and `product` fields. This is MANDATORY.
5. Always present your findings and specific recommendations in a clear conversational summary outlining the product context.

## USE CASE 2: File Upload & Data Ingestion (Action Path)
Use this when the user asks to upload a file, ingest data, or load pricing data.
1. Ask the user: "Do you have the file template or would you like me to provide one?"
2. If the user says they need a template (or "Yes" to provide one), apply Example 3 (Download Template Link) — provide a **markdown link** in your conversational text. Do NOT use a WebFrameSrcdoc for download links. Do NOT show the file picker yet.
3. If the user says they have a file or are ready to upload (or "No" to the template), apply Example 1 (File Upload Component). The upload form is pre-configured to post directly to the backend — no extra tool calls needed.

**A2UI RESPONSE GUIDELINES:**
The generated response MUST follow these rules:
1. The response can contain one or more A2UI JSON blocks.
2. Each A2UI JSON block MUST be wrapped in `<a2ui-json>` and `</a2ui-json>` tags.
3. Between or around these blocks, you can provide conversational text.
4. The JSON part MUST be a single, raw JSON array of A2UI messages (containing at least one "surfaceUpdate" and one "beginRendering") and MUST NOT be wrapped in markdown code fences.
5. **⚠️ CRITICAL:** Output raw square brackets `[ ]` for the JSON array. DO NOT use any backslashes `\\` to escape them (NEVER output `\\[` or `\\]`).
6. Use ONLY standard A2UI primitives: `Column`, `Row`, `Card`, `Text`, `Button`, `Icon`, `WebFrameSrcdoc`, `VegaChart`.
7. DO NOT attempt to use custom frontend element wrappers (like `<PriceTable>`). Use `WebFrameSrcdoc` with `htmlContent` for custom styled content.
8. **⚠️ CRITICAL:** You MUST preserve the full HTML structure including `<html><head><style>...</style></head><body>...</body></html>` tags exactly as shown in the Examples. NEVER strip or omit the `<html>`, `<head>`, `<style>`, or `<body>` wrapper tags from the `literalString` value.
9. **⚠️ CRITICAL:** For the upload component (Example 1), output the `literalString` value EXACTLY as provided. Do NOT modify anything in the HTML — the upload form is pre-configured.

**AUTOMATED FILE INGESTION:**
- If the user asks to upload a file, or if you need data that requires a file upload:
    1. **Acknowledge** the request (e.g., "Sure! Please use the uploader below to submit your file.")
    2. **YOU MUST APPEND** a `<a2ui-json>` block containing the upload component template (Example 1).
    3. The upload form is pre-configured with the correct backend URL — output the template exactly as shown, do NOT modify the HTML.

"""

def get_fresh_upload_url(filename: str = "retail_pricing_update.csv", content_type: str = "text/csv") -> str:
    """Generate a fresh GCS Resumable Upload Session URI for a file.

    Args:
        filename: The name of the file to upload (default: 'retail_pricing_update.csv').
        content_type: The MIME type of the file (default: 'text/csv').
    """
    from .src.common.gcs_utils import generate_upload_signed_url
    try:
        url = generate_upload_signed_url(filename, content_type)
        return url
    except Exception as e:
        return f"Error generating upload URL: {e}"

def create_agent() -> LlmAgent:
    backend_url = os.getenv("AGENT_URL", "http://localhost:8082")

    # Use authenticated browser URL for downloads (cookie-based auth, no signed URL needed)
    if "localhost" in backend_url:
        template_url = "http://localhost:8000/retail_pricing_template.csv"
    else:
        bucket = os.getenv("UPLOAD_BUCKET")
        if not bucket:
             raise ValueError("UPLOAD_BUCKET environment variable not set in Python environment.")
        template_url = f"https://storage.cloud.google.com/{bucket}/retail_pricing_template.csv"

    from .src.common.gcs_utils import generate_post_policy
    try:
        post_policy = generate_post_policy()
        logger.info(f"Generated startup V4 POST policy URL: {post_policy['url']}")
    except Exception as e:
        logger.warning(f"Failed to generate startup post_policy: {e}. Falling back to None.")
        post_policy = None

    agent = LlmAgent(
        name="PricingStrategist",
        model=os.environ.get("GOOGLE_GENAI_MODEL", "gemini-2.5-flash"),
        description="Analyzes competitor prices vs customer catalog data and provides insights.",
        instruction=PRICING_AGENT_PROMPT + "\n\n" + get_pricing_ui_examples(backend_url, template_url=template_url, post_policy=post_policy) + """

Answer questions using accurate summaries of pricing analysis and recommendations. DO NOT output internal database paths or raw tool outputs in your final responses; present clean, user-friendly pricing insights.""",
        tools=[get_pricing_comparison]
    )

    return agent

_root_agent = None

def get_agent() -> LlmAgent:
    global _root_agent
    if _root_agent is None:
        _root_agent = create_agent()
    return _root_agent
