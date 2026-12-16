from __future__ import annotations

from uuid import uuid4

import pytest

from gravel.core.base import Module
from gravel.core.decorator import ModuleMeta, module
from gravel.core.registry import DuplicateModuleError, Registry


def _name(prefix: str) -> str:
    return f"test.{prefix}.{uuid4().hex}"


def test_module_decorator_sets_class_metadata() -> None:
    name = _name("decorator")

    @module(
        name=name,
        description="A test module",
        tags=["test", "decorator"],
    )
    class Example(Module):
        value: str = "default"

        def execute(self, ctx) -> dict:
            return {"value": self.value}

    meta = Example.__gravel_meta__

    assert isinstance(meta, ModuleMeta)
    assert meta.name == name
    assert meta.description == "A test module"
    assert meta.tags == ("test", "decorator")
    assert meta.params == (
        {
            "name": "value",
            "type": "str",
            "required": False,
            "default": "default",
        },
    )


def test_module_decorator_defaults() -> None:
    name = _name("defaults")

    @module(name=name)
    class Example(Module):
        def execute(self, ctx) -> dict:
            return {}

    meta = Example.__gravel_meta__

    assert meta.description == ""
    assert meta.tags == ()
    assert meta.params == ()


def test_module_decorator_rejects_duplicate_registration() -> None:
    name = _name("duplicate")

    @module(name=name, description="first")
    class First(Module):
        def execute(self, ctx) -> dict:
            return {}

    @module(name=name, description="second")
    class Second(Module):
        def execute(self, ctx) -> dict:
            return {}

    registry = Registry()
    registry.register(First)
    registry.register(First)  # idempotent for the same class

    with pytest.raises(DuplicateModuleError):
        registry.register(Second)

    cls, meta = registry.get(name), registry.get_meta(name)
    assert cls is First
    assert meta.description == "first"
    assert First.__gravel_meta__.description == "first"
    assert Second.__gravel_meta__.description == "second"


def test_module_meta_has_no_permissions_field() -> None:
    assert "permissions" not in ModuleMeta.__dataclass_fields__
