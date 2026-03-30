import os
import logging
from google.cloud import bigquery
from google.api_core.exceptions import GoogleAPIError

logger = logging.getLogger(__name__)

def load_gcs_file_to_bigquery(filename: str) -> str:
    """
    Loads a file from the configured GCS upload bucket into BigQuery table 'pricing_data'.
    
    Args:
        filename: The name of the file in GCS (e.g., 'customer_pricing.csv')
    """
    bucket_name = os.environ.get("UPLOAD_BUCKET")
    if not bucket_name:
        return "Error: UPLOAD_BUCKET environment variable not set."
        
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
    dataset_id = os.environ.get("BIGQUERY_DATASET_ID", "gemini_enterprise")
    
    if not filename:
         return "Error: No filename provided."

    table_name = "pricing_data" # Force upload to the single single table
    
    client = bigquery.Client(project=project_id) if project_id else bigquery.Client()
    table_id = f"{client.project}.{dataset_id}.{table_name}"
    
    uri = f"gs://{bucket_name}/{filename}"
    
    logger.info(f"Loading {uri} into BigQuery {table_id}")
    
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        autodetect=True, # Will autodetect schema from CSV, hopefully matching pricing_data
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND, # Append to existing data
    )
    
    try:
        load_job = client.load_table_from_uri(uri, table_id, job_config=job_config)
        load_job.result() # Wait for completion
        
        table = client.get_table(table_id)
        return f"Successfully loaded data from {filename} into BigQuery table `{table_name}`. Current row count: {table.num_rows}."
        
    except GoogleAPIError as e:
        logger.error(f"BigQuery load failed: {e}")
        return f"Failed to load into BigQuery: {str(e)}"
    except Exception as e:
        logger.error(f"Unexpected error during BQ load: {e}")
        return f"Load failed: {str(e)}"
