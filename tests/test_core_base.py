from __future__ import annotations

import pytest

from gravel.core.base import Module, _clean_type, _get_module_params


class ExampleModule(Module):
    required: str
    optional: int = 5
    nullable: str | None = None
    _private: str = "hidden"

    def execute(self, ctx) -> dict:
        return {}


def test_clean_type_plain_and_none() -> None:
    assert _clean_type(str) == "str"
    assert _clean_type(type(None)) == "None"


def test_clean_type_generics() -> None:
    assert _clean_type(list[str]) == "list[str]"
    assert _clean_type(dict[str, int]) == "dict[str, int]"
    assert _clean_type(list[dict[str, int]]) == "list[dict[str, int]]"


def test_clean_type_union() -> None:
    assert _clean_type(str | None) == "str | None"
    assert _clean_type(list[str] | None) == "list[str] | None"


def test_get_module_params_extracts_fields() -> None:
    params = _get_module_params(ExampleModule)

    assert list(params) == ["required", "optional", "nullable"]
    assert params["required"] == {
        "name": "required",
        "type": "str",
        "required": True,
        "default": None,
    }
    assert params["optional"] == {
        "name": "optional",
        "type": "int",
        "required": False,
        "default": 5,
    }
    assert params["nullable"] == {
        "name": "nullable",
        "type": "str | None",
        "required": False,
        "default": None,
    }


def test_module_get_params_uses_class_annotations() -> None:
    assert ExampleModule.get_params() == _get_module_params(ExampleModule)


def test_module_init_coerces_values() -> None:
    instance = ExampleModule(required="value", optional="7")

    assert instance.required == "value"
    assert instance.optional == 7


def test_module_init_uses_class_defaults() -> None:
    instance = ExampleModule(required="value")

    assert instance.optional == 5
    assert instance.nullable is None


def test_module_init_rejects_invalid_values() -> None:
    with pytest.raises(TypeError, match="Parameter validation failed"):
        ExampleModule(required=123)


def test_module_is_abstract() -> None:
    with pytest.raises(TypeError):
        Module()
