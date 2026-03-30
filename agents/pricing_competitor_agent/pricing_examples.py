def get_pricing_ui_examples(backend_url: str = "http://localhost:8082", template_url: str = "http://localhost:8000/download", post_policy: dict = None):
    examples = """
Now follow the templates below to construct rich component layouts. Use exactly the JSON format shown and wrap each A2UI JSON block in `<a2ui-json>` and `</a2ui-json>` tags.

## Example 1: File Upload Component
When the user wants to upload a new pricing file or ingest data, provide your conversational reply, then a `<a2ui-json>` block containing a `WebFrameSrcdoc` with a file picker and upload button. The upload happens entirely within the WebFrameSrcdoc with a real progress bar.

<a2ui-json>
[
  { "beginRendering": { "surfaceId": "uploadApplication", "root": "root" } },
  { "surfaceUpdate": {
      "surfaceId": "uploadApplication",
      "components": [
        { "id": "root", "component": { "Column": { "children": { "explicitList": ["upload-card"] } } } },
        { "id": "upload-card", "component": { "Card": { "child": "upload-frame" } } },
        { "id": "upload-frame", "component": { "WebFrameSrcdoc": {
            "htmlContent": { "literalString": "UPLOAD_HTML_PLACEHOLDER" },
            "height": 400
        } } }
      ]
  } }
]
</a2ui-json>


## Example 2: Price Comparison Charts (VegaChart — one per product)
When reporting a product price comparison, provide your conversational analysis first, then a `<a2ui-json>` block containing **one VegaChart per product variant**, stacked vertically inside a Column. This gives each product its own full-width chart for easy reading. Populate each chart's `data.values` with ALL rows for that product — include "Our Shop" AND every competitor that appears in the data. Each data point must have `county`, `source` (either "Our Shop" or the competitor name like "Walmart", "Target", etc.), and `price` (numeric, no dollar sign).

**CRITICAL RULES:**
- Create a SEPARATE `VegaChart` for EACH product variant. Do NOT use faceting.
- Include ALL competitors in each chart — if the data shows Walmart, Target, and Kroger for a product, ALL THREE must appear as separate bars alongside "Our Shop".
- Add a `Text` title (usageHint "h3") above each chart card.
- The color scale must list "Our Shop" first (blue #1a73e8), then use distinct colors for each competitor (#ea4335 red, #fbbc04 yellow, #34a853 green, #a142f4 purple — add more if needed).
- List all title and chart card IDs in the root Column's `explicitList`.

Below is an example with 2 products and multiple competitors — when there are more products, add more title + chart card pairs following the same pattern.

<a2ui-json>
[
  { "beginRendering": { "surfaceId": "pricingApplication", "root": "root" } },
  { "surfaceUpdate": {
      "surfaceId": "pricingApplication",
      "components": [
        { "id": "root", "component": { "Column": { "children": { "explicitList": ["title-1", "chart-card-1", "title-2", "chart-card-2"] } } } },
        { "id": "title-1", "component": { "Text": { "text": { "literalString": "Nutella & Go! Snack Cups (1.8oz)" }, "usageHint": "h3" } } },
        { "id": "chart-card-1", "component": { "Card": { "child": "price-chart-1" } } },
        { "id": "price-chart-1", "component": {
            "VegaChart": {
                "spec": {
                    "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                    "width": "container",
                    "height": 200,
                    "data": {
                      "values": [
                        { "county": "Fresno", "source": "Our Shop", "price": 2.35 },
                        { "county": "Fresno", "source": "Walmart", "price": 2.48 },
                        { "county": "Fresno", "source": "Target", "price": 2.49 },
                        { "county": "Kern", "source": "Our Shop", "price": 2.70 },
                        { "county": "Kern", "source": "Walmart", "price": 2.48 },
                        { "county": "Kern", "source": "Target", "price": 2.49 },
                        { "county": "Los Angeles", "source": "Our Shop", "price": 1.19 },
                        { "county": "Los Angeles", "source": "Walmart", "price": 1.17 },
                        { "county": "Los Angeles", "source": "Target", "price": 2.49 }
                      ]
                    },
                    "mark": { "type": "bar", "cornerRadiusEnd": 4 },
                    "encoding": {
                      "x": { "field": "county", "type": "nominal", "title": "County", "axis": { "labelAngle": -45 } },
                      "y": { "field": "price", "type": "quantitative", "title": "Price ($)", "axis": { "grid": false } },
                      "color": { "field": "source", "type": "nominal", "title": "Source", "scale": { "domain": ["Our Shop", "Walmart", "Target"], "range": ["#1a73e8", "#ea4335", "#fbbc04"] } },
                      "xOffset": { "field": "source", "type": "nominal" },
                      "tooltip": false
                    }
                }
            }
        } },
        { "id": "title-2", "component": { "Text": { "text": { "literalString": "Nutella & Go! Breadsticks 4pk" }, "usageHint": "h3" } } },
        { "id": "chart-card-2", "component": { "Card": { "child": "price-chart-2" } } },
        { "id": "price-chart-2", "component": {
            "VegaChart": {
                "spec": {
                    "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                    "width": "container",
                    "height": 200,
                    "data": {
                      "values": [
                        { "county": "Fresno", "source": "Our Shop", "price": 7.35 },
                        { "county": "Fresno", "source": "Target", "price": 7.49 },
                        { "county": "Kern", "source": "Our Shop", "price": 7.35 },
                        { "county": "Kern", "source": "Target", "price": 7.49 }
                      ]
                    },
                    "mark": { "type": "bar", "cornerRadiusEnd": 4 },
                    "encoding": {
                      "x": { "field": "county", "type": "nominal", "title": "County", "axis": { "labelAngle": -45 } },
                      "y": { "field": "price", "type": "quantitative", "title": "Price ($)", "axis": { "grid": false } },
                      "color": { "field": "source", "type": "nominal", "title": "Source", "scale": { "domain": ["Our Shop", "Target"], "range": ["#1a73e8", "#ea4335"] } },
                      "xOffset": { "field": "source", "type": "nominal" },
                      "tooltip": false
                    }
                }
            }
        } }
      ]
  } }
]
</a2ui-json>

## Example 3: Download Template Link
When the user wants to download a file template, provide your conversational reply with a **markdown link** to the template file. Do NOT put the download link inside a `<a2ui-json>` WebFrameSrcdoc block — WebFrameSrcdoc iframes are sandboxed without `allow-downloads`, so download links inside them will fail silently.

Example response:
"Sure! Here is the pricing template you can use to format your data for ingestion:

**[Download Pricing Template CSV](TEMPLATE_DOWNLOAD_URL)**

Fill in the columns as shown in the template, then come back and upload your completed file."

**CRITICAL:** The download link MUST be a standard markdown link `[text](url)` in your conversational text. NEVER put download links inside a WebFrameSrcdoc.
"""
    import os
    import json

    template_path = os.path.join(os.path.dirname(__file__), 'templates', 'upload_template.html')
    with open(template_path, 'r') as f:
        upload_html = f.read()

    # Inject POST policy fields into the template
    if post_policy:
        upload_html = upload_html.replace("POST_POLICY_URL_PLACEHOLDER", post_policy["url"])
        upload_html = upload_html.replace("POST_POLICY_KEY_PLACEHOLDER", post_policy["fields"]["key"])
        upload_html = upload_html.replace("POST_POLICY_ALGORITHM_PLACEHOLDER", post_policy["fields"]["x-goog-algorithm"])
        upload_html = upload_html.replace("POST_POLICY_CREDENTIAL_PLACEHOLDER", post_policy["fields"]["x-goog-credential"])
        upload_html = upload_html.replace("POST_POLICY_DATE_PLACEHOLDER", post_policy["fields"]["x-goog-date"])
        upload_html = upload_html.replace("POST_POLICY_B64_PLACEHOLDER", post_policy["fields"]["policy"])
        upload_html = upload_html.replace("POST_POLICY_SIGNATURE_PLACEHOLDER", post_policy["fields"]["x-goog-signature"])

    # Flatten the HTML string for JSON literal compatibility
    upload_html_flat = json.dumps(upload_html)[1:-1]

    # Replace placeholders (no curly braces to avoid ADK variable substitution)
    examples = examples.replace("TEMPLATE_DOWNLOAD_URL", template_url)
    examples = examples.replace("UPLOAD_HTML_PLACEHOLDER", upload_html_flat)

    return examples

