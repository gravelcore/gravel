from __future__ import annotations

import dataclasses
import sys
from typing import Any

from gravel.core.base import _get_module_params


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


def _record_declaration(cls: type) -> None:
    """Track a decorated class on its defining module for discovery."""
    module = sys.modules.get(getattr(cls, "__module__", ""))
    if module is None:
        return
    declared = getattr(module, "__gravel_modules__", None)
    if declared is None:
        declared = []
        module.__gravel_modules__ = declared  # type: ignore[attr-defined]
    if cls not in declared:
        declared.append(cls)


def module(
    name: str,
    description: str = "",
    tags: list[str] | None = None,
) -> Any:
    """Decorator that marks a module class for Gravel discovery.

    The decorator attaches metadata to the class and records it on the
    defining module. A :class:`~gravel.core.registry.Registry` collects the
    decorated classes when the module's package is discovered (or when the
    class is registered explicitly).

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
        _record_declaration(cls)
        return cls

    return decorator
