from __future__ import annotations

import boto3
from botocore.config import Config as BotoConfig


class AWSSession:
    """Manages a single boto3 session with cached clients.

    Modules get this via ``ctx.aws`` and call ``ctx.aws.client("ec2")``
    — they never create their own boto3 clients.
    """

    def __init__(self, region: str | None=None, profile: str | None=None) -> None:
        """Create (or reuse) a boto3 session.

        Args:
            region:  AWS region name (e.g. "ap-south-1").
                     Falls back to AWS_DEFAULT_REGION env var, then ~/.aws/config.
            profile: AWS profile name (e.g. "production").
                     Falls back to AWS_PROFILE env var, then "default".
        """
        self._session = boto3.Session(profile_name=profile, region_name=region)
        self._clients: dict[str, boto3.client] = {}

    def client(self, service: str, region_name: str | None=None, **kwargs) -> boto3.client:
        """Get a cached boto3 client for *service*.

        Clients are cached by ``f"{service}:{region}"`` so that calling
        ``client("ec2")`` twice in the same execution returns the same object.
        """
        key = f"{service}:{region_name or self._session.region_name}"
        if key not in self._clients:
            self._clients[key] = self._session.client(
                service,
                region_name=region_name,
                config=BotoConfig(retries={"max_attempts": 3, "mode": "adaptive"}),
                **kwargs
            )
        return self._clients[key]