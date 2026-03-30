import os
import logging
import datetime

logger = logging.getLogger(__name__)


def generate_upload_signed_url(blob_name: str, content_type: str = "application/octet-stream", origin: str = None) -> str:  # type: ignore[assignment]
    """
    Generates a GCS V4 Signed URL for a direct browser PUT upload.

    V4 Signed URLs authenticate via URL parameters (no Authorization header),
    so GCS applies the bucket CORS policy fresh per-request — returning
    Access-Control-Allow-Origin matching the BROWSER's actual origin, not a
    locked creation-time origin. This is critical for GE WebFrame iframes whose
    *.scf.usercontent.goog origin rotates every session.

    Falls back to a resumable session URL if V4 signing is unavailable.
    """
    import google.auth
    from google.auth.transport.requests import Request
    from google.cloud import storage

    bucket_name = os.getenv("UPLOAD_BUCKET")
    if not bucket_name:
        raise ValueError("UPLOAD_BUCKET not set")

    try:
        credentials, project = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        auth_request = Request()
        credentials.refresh(auth_request)

        storage_client = storage.Client(credentials=credentials, project=project)
        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(blob_name)

        # V4 Signed URL — uses IAM signBlob API (no key file needed in Cloud Run).
        # Do NOT sign with a specific content_type — if we do, the browser PUT
        # must send that exact Content-Type header or GCS returns 403.
        # Leaving it unset makes the URL accept any Content-Type from the browser.
        url = blob.generate_signed_url(
            version="v4",
            expiration=datetime.timedelta(hours=1),
            method="PUT",
            service_account_email=credentials.service_account_email,
            access_token=credentials.token,
        )
        logger.info(f"Generated V4 signed URL for {blob_name}")
        return url

    except AttributeError:
        # credentials.service_account_email not available (e.g. local user credentials)
        logger.warning("V4 signing not available — falling back to resumable session")
        return _create_resumable_session(blob_name, content_type, origin)
    except Exception as e:
        logger.exception(f"V4 signed URL failed for {blob_name}, trying resumable session")
        return _create_resumable_session(blob_name, content_type, origin)


def _create_resumable_session(blob_name: str, content_type: str, origin: str = None) -> str:  # type: ignore[assignment]
    """
    Fallback: creates a GCS resumable upload session.
    Note: ACAO is locked to the origin header used here, not the browser's origin.
    Only use this when V4 signing is unavailable (e.g., local dev with user creds).
    """
    import requests as http_requests
    import google.auth
    from google.auth.transport.requests import Request

    bucket_name = os.getenv("UPLOAD_BUCKET")
    if not bucket_name:
        raise ValueError("UPLOAD_BUCKET not set for resumable session")
    
    credentials, _ = google.auth.default()
    auth_request = Request()
    credentials.refresh(auth_request)

    url = f"https://storage.googleapis.com/upload/storage/v1/b/{bucket_name}/o"
    params = {"uploadType": "resumable", "name": blob_name}
    cors_origin = origin or "https://gemini.google.com"
    headers = {
        "X-Upload-Content-Type": content_type,
        "Origin": cors_origin,
        "Authorization": f"Bearer {credentials.token}",
    }

    response = http_requests.post(url, params=params, headers=headers)
    if response.status_code != 200:
        raise Exception(f"Failed to create resumable session: {response.status_code} - {response.text}")

    session_url = response.headers.get("Location")
    logger.info(f"Created resumable session for {blob_name} (CORS origin: {cors_origin})")
    return session_url


def generate_post_policy(blob_name: str = "retail_pricing_update.csv") -> dict:
    """Generate a V4 signed POST policy for direct browser form upload to GCS.

    Returns a dict with 'url' (form action) and 'fields' (hidden inputs).
    Uses IAM signBlob API (no key file needed on Cloud Run).
    """
    import base64
    import json as json_mod
    import google.auth
    from google.auth.transport.requests import Request, AuthorizedSession

    bucket_name = os.getenv("UPLOAD_BUCKET")
    if not bucket_name:
        raise ValueError("UPLOAD_BUCKET not set")

    credentials, project = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    auth_request = Request()
    credentials.refresh(auth_request)

    sa_email = credentials.service_account_email
    now = datetime.datetime.utcnow()
    expiration = now + datetime.timedelta(days=7)
    date_stamp = now.strftime("%Y%m%d")
    date_time = now.strftime("%Y%m%dT%H%M%SZ")
    credential = f"{sa_email}/{date_stamp}/auto/storage/goog4_request"

    # Build the policy document per GCS V4 POST spec
    # Use explicit ["eq", "$field", "value"] format for conditions
    policy_doc = {
        "conditions": [
            ["eq", "$bucket", bucket_name],
            ["starts-with", "$key", ""],
            ["starts-with", "$Content-Type", ""],
            ["eq", "$success_action_status", "201"],
            ["eq", "$x-goog-algorithm", "GOOG4-RSA-SHA256"],
            ["eq", "$x-goog-credential", credential],
            ["eq", "$x-goog-date", date_time],
        ],
        "expiration": expiration.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    policy_b64 = base64.b64encode(
        json_mod.dumps(policy_doc).encode("utf-8")
    ).decode("utf-8")

    # Sign the base64-encoded policy using IAM signBlob API
    iam_url = (
        f"https://iamcredentials.googleapis.com/v1/"
        f"projects/-/serviceAccounts/{sa_email}:signBlob"
    )
    session = AuthorizedSession(credentials)
    sign_resp = session.post(iam_url, json={
        "payload": base64.b64encode(policy_b64.encode("utf-8")).decode("utf-8")
    })
    sign_resp.raise_for_status()
    signature_bytes = base64.b64decode(sign_resp.json()["signedBlob"])
    signature_hex = signature_bytes.hex()

    logger.info(
        f"Generated V4 POST policy for gs://{bucket_name}/{blob_name} "
        f"(url=https://storage.googleapis.com/{bucket_name}, "
        f"credential={credential}, date={date_time})"
    )
    return {
        "url": f"https://storage.googleapis.com/{bucket_name}",
        "fields": {
            "key": blob_name,
            "x-goog-algorithm": "GOOG4-RSA-SHA256",
            "x-goog-credential": credential,
            "x-goog-date": date_time,
            "policy": policy_b64,
            "x-goog-signature": signature_hex,
        },
    }


def generate_download_signed_url(blob_name: str) -> str:
    """Generate a V4 Signed URL for downloading a file."""
    import datetime
    from google.cloud import storage

    bucket_name = os.getenv("UPLOAD_BUCKET")
    if not bucket_name:
        raise ValueError("UPLOAD_BUCKET environment variable is not set")
    
    try:
        import google.auth
        from google.auth.transport.requests import Request

        credentials, project = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        auth_request = Request()
        credentials.refresh(auth_request)

        client = storage.Client(credentials=credentials, project=project)
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(blob_name)

        url = blob.generate_signed_url(
            version="v4",
            expiration=datetime.timedelta(hours=1),
            method="GET",
            service_account_email=credentials.service_account_email,
            access_token=credentials.token,
        )
        logger.info(f"Generated V4 download signed URL for {blob_name}")
        return url
    except Exception as e:
        logger.warning(f"V4 download signed URL failed for {blob_name}: {e}. Falling back to public link.")
        return f"https://storage.googleapis.com/{bucket_name}/{blob_name}"
