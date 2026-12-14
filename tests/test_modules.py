from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from gravel.core.base import Module
from gravel.core.registry import Registry
from gravel.modules.dynamodb.tables.list_tables import ListTables
from gravel.modules.ec2.instances.describe_instances import DescribeInstances
from gravel.modules.ec2.instances.terminate_instances import TerminateInstances
from gravel.modules.s3.buckets.list_buckets import ListBuckets


class FakeAWS:
    def __init__(self, clients: dict[str, Any]) -> None:
        self._clients = clients

    def client(self, service: str, **_kwargs: Any) -> Any:
        return self._clients[service]


class ExplodingAWS:
    def client(self, *_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("AWS client should not be used in a dry run")


class FakeContext:
    def __init__(
        self,
        clients: dict[str, Any] | None = None,
        *,
        dry_run: bool = False,
        aws: Any | None = None,
    ) -> None:
        self.aws = aws or FakeAWS(clients or {})
        self.dry_run = dry_run
        self.logger = logging.getLogger("tests.modules")


class FakeEC2:
    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response
        self.calls: list[dict[str, Any]] = []

    def describe_instances(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return self.response


class FakeS3:
    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response
        self.calls = 0

    def list_buckets(self) -> dict[str, Any]:
        self.calls += 1
        return self.response


class FakeDynamoDB:
    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response
        self.calls = 0

    def list_tables(self) -> dict[str, Any]:
        self.calls += 1
        return self.response


def test_all_registered_modules_have_valid_metadata() -> None:
    registry = Registry()
    registry.discover("gravel.modules")
    modules = registry.list_modules()

    assert modules
    assert "ec2.describe_instances" in modules

    for name, meta in modules.items():
        cls = registry.get(name)

        assert meta.name == name
        assert isinstance(meta.description, str)
        assert isinstance(meta.tags, tuple)
        assert isinstance(meta.params, tuple)
        assert issubclass(cls, Module)
        assert callable(cls.execute)

        for param in meta.params:
            assert set(param) == {"name", "type", "required", "default"}


def test_describe_instances_maps_response() -> None:
    response = {
        "Reservations": [
            {
                "Instances": [
                    {
                        "InstanceId": "i-123",
                        "State": {"Name": "running"},
                        "InstanceType": "t3.micro",
                        "LaunchTime": datetime(2024, 1, 1, 12, 0, 0),
                        "Placement": {"AvailabilityZone": "us-east-1a"},
                        "VpcId": "vpc-123",
                        "SubnetId": "subnet-123",
                        "PublicIpAddress": "203.0.113.1",
                        "PrivateIpAddress": "10.0.0.1",
                        "Tags": [{"Key": "Name", "Value": "web"}],
                    }
                ]
            }
        ]
    }
    ec2 = FakeEC2(response)
    ctx = FakeContext({"ec2": ec2})

    result = DescribeInstances(state="running", max_results=50).execute(ctx)

    assert ec2.calls == [
        {
            "MaxResults": 50,
            "Filters": [{"Name": "instance-state-name", "Values": ["running"]}],
        }
    ]
    assert result["total_count"] == 1
    assert result["instances"][0] == {
        "instance_id": "i-123",
        "state": "running",
        "instance_type": "t3.micro",
        "launch_time": "2024-01-01T12:00:00",
        "availability_zone": "us-east-1a",
        "vpc_id": "vpc-123",
        "subnet_id": "subnet-123",
        "public_ip": "203.0.113.1",
        "private_ip": "10.0.0.1",
        "tags": {"Name": "web"},
    }


def test_describe_instances_with_instance_ids() -> None:
    ec2 = FakeEC2({"Reservations": []})
    ctx = FakeContext({"ec2": ec2})

    DescribeInstances(instance_ids=["i-1", "i-2"], max_results=5).execute(ctx)

    assert ec2.calls == [{"InstanceIds": ["i-1", "i-2"]}]


def test_list_buckets_maps_response() -> None:
    response = {
        "Buckets": [
            {"Name": "first", "CreationDate": datetime(2024, 1, 1)},
            {"Name": "second", "CreationDate": datetime(2024, 1, 2)},
        ],
        "Owner": {"ID": "owner-id", "DisplayName": "owner"},
    }
    s3 = FakeS3(response)
    ctx = FakeContext({"s3": s3})

    result = ListBuckets(max_results=1).execute(ctx)

    assert s3.calls == 1
    assert result == {
        "buckets": [{"name": "first", "create_time": "2024-01-01T00:00:00"}],
        "total_count": 1,
        "owner": {"id": "owner-id", "display_name": "owner"},
    }


def test_list_tables_maps_response() -> None:
    dynamodb = FakeDynamoDB({"TableNames": ["users", "orders", "events"]})
    ctx = FakeContext({"dynamodb": dynamodb})

    result = ListTables(max_results=2).execute(ctx)

    assert dynamodb.calls == 1
    assert result == {"tables": ["users", "orders"], "total_count": 2}


def test_terminate_instances_dry_run_skips_aws() -> None:
    ctx = FakeContext(aws=ExplodingAWS(), dry_run=True)

    result = TerminateInstances(instance_ids=["i-1", "i-2"]).execute(ctx)

    assert result == {"would_terminate": ["i-1", "i-2"], "dry_run": True}
