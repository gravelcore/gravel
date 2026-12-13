from __future__ import annotations

import dataclasses
from typing import Any

from gravel.core._base import _get_module_params


@dataclasses.dataclass(frozen=True)
class ModuleMeta:
    """Metadata attached to every registered module."""
    name: str
    description: str
    tags: tuple[str, ...] = ()
    params: tuple[dict[str, Any], ...] = ()

    def get_param_names(self) -> list[str]:
        """Return a list of parameter names."""
        return [p["name"] for p in self.params]


# Global registry: module_name -> (class, metadata)
_registry: dict[str, tuple[type, "ModuleMeta"]] = {}


def module(
    name: str,
    description: str = "",
    tags: list[str] | None = None,
) -> Any:
    """Decorator that registers a module class with Gravel.

    Usage::

        @module(
            name="ec2.list_instances",
            description="List EC2 instances",
            tags=["ec2", "compute"],
        )
        class ListInstances(Module):
            ...
    """

    def decorator(cls: type) -> type:
        params = tuple(_get_module_params(cls).values())
        meta = ModuleMeta(
            name=name,
            description=description,
            tags=tuple(tags or []),
            params=params,
        )
        cls.__gravel_meta__ = meta
        _registry[name] = (cls, meta)
        return cls

    return decorator