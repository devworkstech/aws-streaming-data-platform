"""Lambda-style Kinesis batch processor with partial batch failure response."""
import base64
import json

from src.contracts import idempotency_key, validate


def decode_record(record: dict) -> dict:
    """Decode one Kinesis record and require a JSON object payload."""
    encoded = record["kinesis"]["data"]
    payload = base64.b64decode(encoded, validate=True)
    decoded = json.loads(payload)
    if not isinstance(decoded, dict):
        raise ValueError("Kinesis payload must be a JSON object")
    return decoded


def process(event: dict) -> dict:
    record = validate(event)
    return {
        "idempotency_key": idempotency_key(record),
        "tenant_id": record["tenant_id"],
        "account_id": record["account_id"],
        "event_type": record["event_type"],
        "amount": record["amount"],
        "event_time": record["event_time"],
    }


def handler(event, context=None):
    failures = []
    processed = []
    for item in event.get("Records", []):
        try:
            processed.append(process(decode_record(item)))
        except (ValueError, KeyError, TypeError, AttributeError):
            failures.append({"itemIdentifier": item.get("eventID", "unknown")})
    return {"batchItemFailures": failures, "processed": processed}
