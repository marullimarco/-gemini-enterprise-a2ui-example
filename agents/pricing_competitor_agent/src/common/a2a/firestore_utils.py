import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)


def to_firestore_value(value: Any) -> Dict[str, Any]:
    """Converts a Python value to a Firestore Value dict."""
    if isinstance(value, bool):
        return {"booleanValue": value}
    elif isinstance(value, int):
        return {"integerValue": value}
    elif isinstance(value, float):
        return {"doubleValue": value}
    elif isinstance(value, str):
        return {"stringValue": value}
    elif isinstance(value, list):
        return {"arrayValue": {"values": [to_firestore_value(v) for v in value]}}
    elif isinstance(value, dict):
        return {
            "mapValue": {"fields": {k: to_firestore_value(v) for k, v in value.items()}}
        }
    return {"nullValue": None}


def from_firestore_value(value: Any) -> Any:
    """Converts a Firestore Value dict back to a Python value."""
    if not isinstance(value, dict):
        return value

    if "stringValue" in value:
        return value["stringValue"]
    if "integerValue" in value:
        return int(value["integerValue"])
    if "doubleValue" in value:
        return float(value["doubleValue"])
    if "booleanValue" in value:
        return value["booleanValue"]
    if "arrayValue" in value:
        return [from_firestore_value(v) for v in value["arrayValue"].get("values", [])]
    if "mapValue" in value:
        fields = value["mapValue"].get("fields", {})
        return {k: from_firestore_value(v) for k, v in fields.items()}
    if "nullValue" in value:
        return None

    # If it's a dict but not a Firestore Value, it might be a document with fields
    if "fields" in value:
        return {k: from_firestore_value(v) for k, v in value["fields"].items()}

    return value
