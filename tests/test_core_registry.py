from __future__ import annotations

from uuid import uuid4

import pytest

from gravel.core.base import Module
from gravel.core.decorator import module
from gravel.core.registry import Registry


def _name(prefix: str) -> str:
    return f"test.{prefix}.{uuid4().hex}"


def test_registry_lookup_methods() -> None:
    name = _name("registry")

    @module(name=name, description="Registry test", tags=["test"])
    class Example(Module):
        def execute(self, ctx) -> dict:
            return {}

    registry = Registry()

    assert registry.contains(name)
    assert registry.get(name) is Example
    assert registry.get_meta(name).description == "Registry test"
    assert name in registry.list_modules()


def test_registry_missing_module() -> None:
    registry = Registry()

    assert not registry.contains("test.missing.module")
    with pytest.raises(KeyError):
        registry.get("test.missing.module")
    with pytest.raises(KeyError):
        registry.get_meta("test.missing.module")


def test_registry_discovers_builtin_modules() -> None:
    registry = Registry()
    registry.discover("gravel.modules")

    modules = registry.list_modules()

    assert len(modules) > 0
    assert "ec2.describe_instances" in modules
    assert "s3.list_buckets" in modules
    assert "dynamodb.list_tables" in modules


def test_registry_discover_ignores_missing_package() -> None:
    registry = Registry()
    before = set(registry.list_modules())

    registry.discover("gravel.package_that_does_not_exist")

    assert set(registry.list_modules()) == before
