# Pricing Competitor Agent Dashboard

This repository contains the Pricing Competitor Agent, an agentic application built using the Google Agent Development Kit (ADK) and integrating Gemini Enterprise with BigQuery. It empowers Retail Pricing Directors to dynamically evaluate pricing strategies and competitiveness.

---

## 🧭 Use Cases & Scenarios

The agent demonstrates three primary capabilities, each designed to streamline typical pricing workflows:

### 1. County-Level Brand Competitiveness Analysis (e.g., Nutella)
-   **Scenario:** A Pricing Director wants to compare store prices against regional competitor averages to identify margin leakage.
-   **Workflow:** 
    -   The agent queries a BigQuery dataset (`gemini_enterprise.pricing_data`) to calculate pricing discrepancies across counties.
    -   It returns formatted tables and visually compares internal prices vs. competitor prices.
-   **Technical Details:** 
    -   Relies on `seed_pricing_data.py` (utility script) to extract sample product data from web-scraping outputs and seed them into BigQuery.
    -   Uses Vertex AI (`gemini-2.5-flash`) via `GOOGLE_GENAI_USE_VERTEXAI=true`.

### 2. Native Direct-To-GCS File Upload
-   **Scenario:** Traditional multipart browser form-uploads often fail behind corporate proxy restrictions or iframe isolation restrictions.
-   **Workflow:**
    -   The agent renders a sleek visual file-drop UI in a `WebFrameSrcdoc` iframe.
    -   When a user drops a file and clicks "Upload", the browser uploads the binary directly to GCS bypasses the server entirely.
-   **Technical Details (The GCS V4 Protocol):**
    -   **V4 Signed Policy:** The server generates a pre-authenticated Base64 policy document server-side via `gcs_utils.py` and IAM `signBlob` API.
    -   **Strict Field Case Constraints:** GCS V4 POST forms are notoriously strict about the field names. Case must exactly match policy conditions: `X-Goog-Credential` must be capitalized, whereas the internal policy condition might be lowercase.
    -   **Path-Style URLs vs Host-Style:** The POST form action must use standard path-style `https://storage.googleapis.com/bucket-name` to ensure correct CORS response headers are returned for rotating sandbox domains in Gemini Enterprise.

---

## 🎨 Layer 3.5: Dynamic Presentation (A2UI Delivery)

### 1. The A2UI Communication Protocol
The agent delivers interactive UI elements (like charts or forms) by appending standard A2UI primitives to its plain-text responses.

*   **Format Constraints:**
    *   Interactive payloads are JSON arrays wrapped in `<a2ui-json>` and `</a2ui-json>` tags.
    *   Uses MIME Type `application/json+a2ui`.
*   **Parsing Pipeline (`executor.py`):**
    *   The backend splits the LLM output into standard `TextPart` and `DataPart` (A2UI) using regex. This matches the official Google ADK A2A standards.
*   **A2UI Primitives Used:**
    *   `VegaChart`: For rich analytics (e.g. Nutella county-level pricing comparisons).
    *   `WebFrameSrcdoc`: For custom iframe-based widgets, such as file upload forms directly to GCS.

---

## 🛠️ Deployment and Architecture

### Workspace Layout
```text
generic-pricing-competitor-agent/
├── agents/pricing_competitor_agent/
│   ├── main.py                     # Entry point (port 8080)
│   ├── agent.py                    # Prompt Engineering and Instructions
│   ├── templates/upload_template.html # Iframe form for UI uploads
│   ├── src/common/gcs_utils.py      # Signing logic
│   └── deploy_cloudrun.sh           # Cloud Run automation
├── cors-config.json                # Bucket CORS enablement
└── pyproject.toml                  # Python package definition
```

### Running Locally
1. Start the FastAPI server using `python -m agents.pricing_competitor_agent.main` from the checkout root.
2. Ensure your `.env` contains:
    - `GOOGLE_CLOUD_PROJECT`
    - `UPLOAD_BUCKET`
    - `BIGQUERY_DATASET_ID`

Deploy to Production using `./deploy_cloudrun.sh` to Cloud Run. The Image name is automatically synced via `cloudbuild.yaml`.
