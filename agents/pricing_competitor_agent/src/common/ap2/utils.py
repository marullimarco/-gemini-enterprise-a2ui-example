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

"""Utility functions for AP2."""

from common.ap2.types.mandate import CartMandate
from common.ap2.types.mandate import PaymentMandateContents


def generate_cart_mandate_hash(cart_mandate: CartMandate) -> str:
    """Generates a cryptographic hash of the CartMandate.

    This hash serves as a tamper-proof reference to the specific merchant-signed
    cart offer that the user has approved.

    Note: This is a placeholder implementation for development. A real
    implementation must use a secure hashing algorithm (e.g., SHA-256) on the
    canonical representation of the CartMandate object.

    Args:
        cart_mandate: The complete CartMandate object, including the merchant's
          authorization.

    Returns:
        A string representing the hash of the cart mandate.
    """
    return "fake_cart_mandate_hash_" + cart_mandate.contents.id


def generate_payment_mandate_hash(
    payment_mandate_contents: PaymentMandateContents,
) -> str:
    """Generates a cryptographic hash of the PaymentMandateContents.

    This hash creates a tamper-proof reference to the specific payment details
    the user is about to authorize.

    Note: This is a placeholder implementation for development. A real
    implementation must use a secure hashing algorithm (e.g., SHA-256) on the
    canonical representation of the PaymentMandateContents object.

    Args:
        payment_mandate_contents: The payment mandate contents to hash.

    Returns:
        A string representing the hash of the payment mandate contents.
    """
    return "fake_payment_mandate_hash_" + payment_mandate_contents.payment_mandate_id


def create_mock_jwt(payload_data: dict) -> str:
    """Creates a mock JWT (JSON Web Token).

    Args:
        payload_data: The dictionary to be encoded in the payload.

    Returns:
        A string representing the mock JWT in 'header.payload.signature' format.
    """
    import base64
    import json

    header = {"alg": "RS256", "kid": "mock_key_id"}

    def b64url(data):
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")

    encoded_header = b64url(header)
    encoded_payload = b64url(payload_data)
    signature = "mock_signature"

    return f"{encoded_header}.{encoded_payload}.{signature}"
