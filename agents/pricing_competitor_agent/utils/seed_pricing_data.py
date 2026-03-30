import os
import json
import csv
import glob
import re
import random
import logging
from google.cloud import bigquery
from google.api_core.exceptions import GoogleAPIError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def clean_price(price_str):
    if not price_str:
        return None
    cleaned = re.sub(r'[^\d.]', '', price_str)
    try:
        return float(cleaned)
    except ValueError:
        return None

def main():
    # 1. Paths inside project
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) # your-repo-name/agents/pricing_competitor_agent
    data_dir = os.path.join(project_dir, "data")
    os.makedirs(data_dir, exist_ok=True)
    
    csv_file_path = os.path.join(data_dir, "pricing_data.csv")
    search_dir = os.environ.get("SCRAPED_DATA_DIR", "/path/to/extracted/scraped_data")
    
    # 2. Extract and Generate Data
    products = []
    json_files = glob.glob(os.path.join(search_dir, "*.json"))
    logger.info(f"Found {len(json_files)} JSON files in web-scraping output.")
    
    for filepath in json_files:
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
                for item in data:
                    if item.get("query") == "Nutella" or "nutella" in item.get("title", "").lower():
                        price_num = clean_price(item.get("price"))
                        if price_num is None:
                            continue
                            
                        products.append({
                            "store": item.get("store"),
                            "title": item.get("title"),
                            "price": price_num,
                            "zip_code": item.get("zip_code"),
                            "county_name": item.get("county_name")
                        })
                        
                        variation = random.uniform(0.9, 1.1)
                        customer_price = round(price_num * variation, 2)
                        
                        products.append({
                            "store": "Luca's Independent Grocery",
                            "title": item.get("title"),
                            "price": customer_price,
                            "zip_code": item.get("zip_code"),
                            "county_name": item.get("county_name")
                        })
        except Exception as e:
            logger.error(f"Error reading {filepath}: {e}")

    if not products:
        logger.error("No Nutella products found to seed.")
        return

    # 3. Save CSV locally inside project
    with open(csv_file_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["store", "title", "price", "zip_code", "county_name"])
        writer.writeheader()
        writer.writerows(products)
    logger.info(f"Saved {len(products)} rows to {csv_file_path}")

    # 4. Load to BigQuery
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
    if not project_id:
         raise ValueError("GOOGLE_CLOUD_PROJECT environment variable not set in Python environment.")
    dataset_id = os.environ.get("BIGQUERY_DATASET_ID", "gemini_enterprise")
    table_name = "pricing_data"
    
    client = bigquery.Client(project=project_id) if project_id else bigquery.Client()
    table_id = f"{client.project}.{dataset_id}.{table_name}"
    
    logger.info(f"Loading {csv_file_path} into BigQuery {table_id}")
    
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        autodetect=True,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    
    try:
        with open(csv_file_path, "rb") as source_file:
            load_job = client.load_table_from_file(
                source_file, table_id, job_config=job_config
            )
            load_job.result()
            
        table = client.get_table(table_id)
        logger.info(f"Successfully loaded {table.num_rows} rows into BigQuery table `{table_name}`.")
        
    except GoogleAPIError as e:
        logger.error(f"BigQuery load failed: {e}")
    except Exception as e:
        logger.error(f"Unexpected error during BQ load: {e}")

if __name__ == "__main__":
    main()
