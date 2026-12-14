from __future__ import annotations

from uuid import uuid4

from gravel.core.base import Module
from gravel.core.decorator import ModuleMeta, _registry, module


def _name(prefix: str) -> str:
    return f"test.{prefix}.{uuid4().hex}"


def test_module_decorator_registers_class_and_metadata() -> None:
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

    cls, meta = _registry[name]

    assert cls is Example
    assert meta.name == name
    assert meta.description == "A test module"
    assert meta.tags == ("test", "decorator")
    assert Example.__gravel_meta__ is meta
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

    _, meta = _registry[name]

    assert meta.description == ""
    assert meta.tags == ()
    assert meta.params == ()


def test_module_decorator_replaces_duplicate_name() -> None:
    name = _name("duplicate")

    @module(name=name, description="first")
    class First(Module):
        def execute(self, ctx) -> dict:
            return {}

    @module(name=name, description="second")
    class Second(Module):
        def execute(self, ctx) -> dict:
            return {}

    cls, meta = _registry[name]

    assert cls is Second
    assert meta.description == "second"
    assert First.__gravel_meta__.description == "first"


def test_module_meta_has_no_permissions_field() -> None:
    assert "permissions" not in ModuleMeta.__dataclass_fields__
