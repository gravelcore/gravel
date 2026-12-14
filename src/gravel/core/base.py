from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, get_type_hints

from pydantic import TypeAdapter, ValidationError


def _clean_type(type_hint: type) -> str:
    """Convert a type annotation to a clean readable string."""
    try:
        origin = getattr(type_hint, "__origin__", None)
        if origin is not None:
            args = type_hint.__args__
            args_str = ", ".join(_clean_type(a) for a in args)
            # Unions like list[str] | None
            origin_name = getattr(origin, "__name__", str(origin))
            if origin_name == "Union":
                return " | ".join(_clean_type(a) for a in args)
            # Generic types like list[str], dict[str, int]
            return f"{origin_name}[{args_str}]"
        # Handle NoneType
        if type_hint is type(None):
            return "None"
        # Regular types like str, int, list
        name = getattr(type_hint, "__name__", str(type_hint))
        return name
    except Exception:  # noqa: BLE001 - type inspection is best-effort
        return str(type_hint)


def _get_module_params(cls: type) -> dict[str, dict[str, Any]]:
    """Extract parameter metadata from a module class.

    Returns a dict keyed by parameter name with type, default, and required info.
    """
    params: dict[str, dict[str, Any]] = {}
    try:
        annotations = get_type_hints(cls)
    except Exception:  # noqa: BLE001 - annotations are optional
        annotations = {}

    for name, type_hint in annotations.items():
        if name.startswith("_") or name == "execute":
            continue

        default = cls.__dict__.get(name)
        has_default = name in cls.__dict__

        params[name] = {
            "name": name,
            "type": _clean_type(type_hint),
            "required": not has_default,
            "default": default if has_default else None,
        }

    return params


class Module(ABC):
    """Base class for all Gravel modules.

    Subclasses define parameters as class-annotated fields and implement
    ``execute()`` to perform the actual AWS operation.
    """

    def __init__(self, **kwargs: Any) -> None:
        """Initialize module with parameter values, validated via Pydantic.

        Args:
            **kwargs: Parameter names and values matching the subclass's
                annotated fields.

        Raises:
            TypeError: If a required parameter is missing or has wrong type.
        """
        annotations = {}
        try:
            annotations = get_type_hints(type(self))
        except Exception:  # noqa: BLE001, S110 - annotations are optional
            pass

        errors: list[str] = []
        for key, value in kwargs.items():
            if key in annotations:
                adapter = TypeAdapter(annotations[key])
                try:
                    value = adapter.validate_python(value)
                except ValidationError as e:
                    for err in e.errors():
                        msg = err.get("msg", str(err))
                        errors.append(f"'{key}': {msg}")
                    continue
            setattr(self, key, value)

        if errors:
            msg = "; ".join(errors)
            raise TypeError(f"Parameter validation failed: {msg}")

    @classmethod
    def get_params(cls) -> dict[str, dict[str, Any]]:
        """Return parameter metadata for this module."""
        return _get_module_params(cls)

    @abstractmethod
    def execute(self, ctx: Any) -> dict[str, Any]:
        """Execute the module's operation.

        Args:
            ctx: An :class:`ExecutionContext` providing AWS session,
                logger, execution ID, and dry-run flag.

        Returns:
            A JSON-serializable dict with the operation result.
        """
