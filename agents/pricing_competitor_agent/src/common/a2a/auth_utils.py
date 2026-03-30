# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import logging
import os
from typing import Optional

import google.auth
import google.auth.transport.requests
from google.oauth2 import id_token

logger = logging.getLogger(__name__)

def get_auth_header(audience: str) -> Optional[str]:
    """Fetches a Google ID token for the given audience if on Cloud Run.

    Args:
        audience: The audience for the ID token (usually the target service URL).

    Returns:
        A Bearer token string if successful, or None if not on Cloud Run or if fetching fails.
    """
    # Check for Cloud Run env var or explicit opt-in
    k_service = os.getenv("K_SERVICE")
    enable_oidc = os.getenv("ENABLE_OIDC_AUTH", "").lower() == "true"
    
    if k_service or enable_oidc:
        try:
            context = f"K_SERVICE={k_service}" if k_service else "ENABLE_OIDC_AUTH=true"
            logger.info(f"🔍 [auth_utils] OIDC Auth enabled ({context}). Fetching token for: {audience}")
            auth_req = google.auth.transport.requests.Request()
            # Fetch the ID token
            token = id_token.fetch_id_token(auth_req, audience)
            logger.info("✅ [auth_utils] Successfully fetched ID token.")
            return f"Bearer {token}"
        except Exception as e:
            logger.error(f"❌ [auth_utils] Failed to fetch ID token for audience {audience}: {e}")
            return None
    
    logger.info("ℹ️ [auth_utils] OIDC Auth disabled (K_SERVICE not set, ENABLE_OIDC_AUTH!=true). Skipping token generation.")
    # Local development: no Authorization header sent
    return ""
