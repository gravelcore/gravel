from __future__ import annotations

from typing import Any, ClassVar

import gravel.aws.session as session_module
from gravel.aws.session import AWSSession


class FakeClient:
    def __init__(self, service: str, region: str | None) -> None:
        self.service = service
        self.region = region


class FakeBotoSession:
    instances: ClassVar[list[FakeBotoSession]] = []

    def __init__(self, profile_name: str | None = None, region_name: str | None = None) -> None:
        self.profile_name = profile_name
        self.region_name = region_name
        self.client_calls: list[dict[str, Any]] = []
        self.instances.append(self)

    def client(self, service: str, region_name: str | None = None, **kwargs: Any) -> FakeClient:
        self.client_calls.append(
            {"service": service, "region_name": region_name, "kwargs": kwargs}
        )
        return FakeClient(service, region_name or self.region_name)


def test_aws_session_uses_profile_and_region(monkeypatch) -> None:
    FakeBotoSession.instances.clear()
    monkeypatch.setattr(session_module.boto3, "Session", FakeBotoSession)

    aws = AWSSession(region="us-east-1", profile="development")

    assert isinstance(aws._session, FakeBotoSession)
    assert aws._session.region_name == "us-east-1"
    assert aws._session.profile_name == "development"


def test_aws_session_caches_clients(monkeypatch) -> None:
    FakeBotoSession.instances.clear()
    monkeypatch.setattr(session_module.boto3, "Session", FakeBotoSession)

    aws = AWSSession(region="us-east-1")

    first = aws.client("ec2")
    second = aws.client("ec2")

    assert first is second
    assert len(aws._session.client_calls) == 1
    assert aws._clients == {"ec2:us-east-1": first}


def test_aws_session_caches_by_region(monkeypatch) -> None:
    FakeBotoSession.instances.clear()
    monkeypatch.setattr(session_module.boto3, "Session", FakeBotoSession)

    aws = AWSSession(region="us-east-1")

    east = aws.client("ec2")
    west = aws.client("ec2", region_name="us-west-2")

    assert east is not west
    assert east.region == "us-east-1"
    assert west.region == "us-west-2"
    assert set(aws._clients) == {"ec2:us-east-1", "ec2:us-west-2"}


def test_aws_session_adds_retry_configuration(monkeypatch) -> None:
    FakeBotoSession.instances.clear()
    monkeypatch.setattr(session_module.boto3, "Session", FakeBotoSession)

    aws = AWSSession(region="us-east-1")
    aws.client("s3")

    kwargs = aws._session.client_calls[0]["kwargs"]
    assert kwargs["config"].retries == {"max_attempts": 3, "mode": "adaptive"}
