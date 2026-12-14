from __future__ import annotations

import re
from typing import Any

REDACTED = "[REDACTED]"

# Fields that must never be written to execution history. They are omitted
# entirely rather than masked so the value cannot be recovered from the DB.
_SENSITIVE_KEYS = frozenset(
    {
        "access_key",
        "access_key_id",
        "access_token",
        "api_key",
        "apikey",
        "authorization",
        "aws_access_key_id",
        "aws_secret_access_key",
        "body",
        "client_secret",
        "content",
        "contents",
        "credential",
        "credentials",
        "data",
        "data_base64",
        "expression_values",
        "expression_values_json",
        "file_content",
        "headers",
        "item",
        "item_json",
        "items",
        "key_json",
        "key_material",
        "metadata",
        "passwd",
        "password",
        "payload",
        "policy",
        "policy_json",
        "presigned_url",
        "presigned_urls",
        "private_key",
        "private_key_material",
        "refresh_token",
        "secret",
        "secret_access_key",
        "secret_key",
        "session_token",
        "signature",
        "signed_url",
        "signed_urls",
        "text",
        "token",
        "url",
        "user_data",
        "values",
    }
)

_SENSITIVE_SUFFIXES = (
    "_access_key",
    "_access_key_id",
    "_access_token",
    "_api_key",
    "_authorization",
    "_body",
    "_client_secret",
    "_content",
    "_credential",
    "_credentials",
    "_data",
    "_data_base64",
    "_file_content",
    "_item_json",
    "_key_material",
    "_metadata",
    "_passwd",
    "_password",
    "_payload",
    "_policy",
    "_presigned_url",
    "_private_key",
    "_private_key_material",
    "_refresh_token",
    "_secret",
    "_secret_access_key",
    "_secret_key",
    "_session_token",
    "_signature",
    "_signed_url",
    "_text",
    "_token",
    "_url",
    "_user_data",
)

_CAMEL_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_NON_ALNUM = re.compile(r"[^a-z0-9]+")

_PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN(?: [A-Z0-9]+)? PRIVATE KEY-----.*?-----END(?: [A-Z0-9]+)? PRIVATE KEY-----",
    re.DOTALL,
)
_AWS_ACCESS_KEY_ID_RE = re.compile(
    r"\b(?:AKIA|ASIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASCA)[A-Z0-9]{16}\b"
)
_PRESIGNED_QUERY_RE = re.compile(
    r"([?&](?:X-Amz-(?:Signature|Credential|Security-Token|SignedHeaders)|Signature|AWSAccessKeyId)=)[^&\s\"']+",
    re.IGNORECASE,
)


def sanitize_for_history(value: Any) -> Any:
    """Return a copy of *value* with sensitive fields removed and secrets redacted."""
    if isinstance(value, dict):
        return {
            key: sanitize_for_history(item)
            for key, item in value.items()
            if not _is_sensitive_key(key)
        }

    if isinstance(value, (list, tuple)):
        return [sanitize_for_history(item) for item in value]

    if isinstance(value, bytes):
        return sanitize_text(value.decode("utf-8", errors="replace"))

    if isinstance(value, str):
        return sanitize_text(value)

    return value


def sanitize_text(value: str) -> str:
    """Redact recognizable secret formats from a string."""
    value = _PRIVATE_KEY_RE.sub("[REDACTED PRIVATE KEY]", value)
    value = _AWS_ACCESS_KEY_ID_RE.sub("[REDACTED AWS ACCESS KEY ID]", value)
    value = _PRESIGNED_QUERY_RE.sub(lambda match: f"{match.group(1)}{REDACTED}", value)
    return value


def _is_sensitive_key(key: Any) -> bool:
    if not isinstance(key, str):
        return False

    normalized = _normalize_key(key)
    return normalized in _SENSITIVE_KEYS or normalized.endswith(_SENSITIVE_SUFFIXES)


def _normalize_key(key: str) -> str:
    spaced = _CAMEL_BOUNDARY.sub("_", key)
    return _NON_ALNUM.sub("_", spaced.lower()).strip("_")
