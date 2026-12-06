import base64
import json

from src.contracts import partition_key
from src.processor import handler

EVENT = {
    "tenant_id": "bank-demo-01",
    "account_id": "acct-1",
    "event_type": "payment",
    "amount": "12.50",
    "event_time": "2026-10-01T12:00:00Z",
}


def kinesis_record(payload, event_id="1"):
    encoded = base64.b64encode(json.dumps(payload).encode()).decode()
    return {"eventID": event_id, "kinesis": {"data": encoded}}


def raw_kinesis_record(data, event_id="1"):
    return {"eventID": event_id, "kinesis": {"data": data}}


def test_partition_key_preserves_account_ordering():
    assert partition_key(EVENT) == "bank-demo-01:acct-1"


def test_valid_batch_is_processed():
    result = handler({"Records": [kinesis_record(EVENT)]})
    assert result["batchItemFailures"] == []
    assert result["processed"][0]["amount"] == "12.50"


def test_invalid_business_record_is_reported_for_retry():
    bad = dict(EVENT, amount="-2")
    result = handler({"Records": [kinesis_record(bad, "bad-1")]})
    assert result["batchItemFailures"] == [{"itemIdentifier": "bad-1"}]


def test_invalid_base64_is_reported_without_aborting_batch():
    result = handler({"Records": [raw_kinesis_record("%%%not-base64%%%", "bad-base64")]})
    assert result["batchItemFailures"] == [{"itemIdentifier": "bad-base64"}]
    assert result["processed"] == []


def test_non_object_json_payload_is_reported_for_retry():
    result = handler({"Records": [kinesis_record(["not", "an", "event"], "bad-shape")]})
    assert result["batchItemFailures"] == [{"itemIdentifier": "bad-shape"}]
    assert result["processed"] == []


def test_malformed_json_payload_is_reported_for_retry():
    encoded = base64.b64encode(b"{invalid-json").decode()
    result = handler({"Records": [raw_kinesis_record(encoded, "bad-json")]})
    assert result["batchItemFailures"] == [{"itemIdentifier": "bad-json"}]
