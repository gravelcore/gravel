from __future__ import annotations

from gravel.core.redact import REDACTED, sanitize_for_history, sanitize_text

PRIVATE_KEY = """-----BEGIN RSA PRIVATE KEY-----
MIIEowIBAAKCAQEAexample
-----END RSA PRIVATE KEY-----"""


def test_sensitive_output_fields_are_removed() -> None:
    value = {
        "key_name": "example",
        "key_fingerprint": "aa:bb:cc",
        "key_material": PRIVATE_KEY,
    }

    assert sanitize_for_history(value) == {
        "key_name": "example",
        "key_fingerprint": "aa:bb:cc",
    }


def test_camel_case_and_nested_sensitive_fields_are_removed() -> None:
    value = {
        "KeyMaterial": PRIVATE_KEY,
        "nested": {
            "SecretAccessKey": "secret",
            "private_ip": "10.0.0.1",
        },
    }

    assert sanitize_for_history(value) == {
        "nested": {
            "private_ip": "10.0.0.1",
        }
    }


def test_sensitive_params_and_content_are_removed() -> None:
    value = {
        "bucket": "example",
        "data": "raw object content",
        "item_json": '{"password": "secret"}',
        "expression_values": '{"password": {"S": "secret"}}',
        "policy_json": '{"Statement": []}',
        "url": "https://example.com",
        "values": ["secret"],
    }

    assert sanitize_for_history(value) == {"bucket": "example"}


def test_sensitive_lists_are_sanitized_recursively() -> None:
    value = [
        {"url": "https://example.com", "name": "safe"},
        {"key_material": PRIVATE_KEY, "name": "also-safe"},
    ]

    assert sanitize_for_history(value) == [
        {"name": "safe"},
        {"name": "also-safe"},
    ]


def test_unrecognized_private_key_field_is_redacted() -> None:
    value = {"material": PRIVATE_KEY}

    sanitized = sanitize_for_history(value)

    assert sanitized == {"material": "[REDACTED PRIVATE KEY]"}
    assert "MIIEowIBAAKCAQEAexample" not in sanitized["material"]


def test_bytes_are_sanitized() -> None:
    sanitized = sanitize_for_history(PRIVATE_KEY.encode())

    assert sanitized == "[REDACTED PRIVATE KEY]"


def test_access_key_ids_are_redacted() -> None:
    value = "failed with AKIAIOSFODNN7EXAMPLE"

    assert sanitize_text(value) == "failed with [REDACTED AWS ACCESS KEY ID]"


def test_presigned_query_secrets_are_redacted() -> None:
    value = (
        "https://bucket.s3.amazonaws.com/key"
        "?X-Amz-Credential=AKIAIOSFODNN7EXAMPLE%2F20260101"
        "&X-Amz-Signature=deadbeef"
        "&X-Amz-Security-Token=session-token"
        "&X-Amz-Expires=3600"
    )

    sanitized = sanitize_text(value)

    assert "AKIAIOSFODNN7EXAMPLE" not in sanitized
    assert "deadbeef" not in sanitized
    assert "session-token" not in sanitized
    assert "X-Amz-Expires=3600" in sanitized
    assert sanitized.count(REDACTED) == 3


def test_safe_fields_are_preserved() -> None:
    value = {
        "key_name": "example",
        "private_ip": "10.0.0.1",
        "public_key_material": "ssh-rsa AAAA",  # public key, but still omitted
        "bucket": "example",
    }

    sanitized = sanitize_for_history(value)

    assert sanitized["key_name"] == "example"
    assert sanitized["private_ip"] == "10.0.0.1"
    assert sanitized["bucket"] == "example"
    assert "public_key_material" not in sanitized
