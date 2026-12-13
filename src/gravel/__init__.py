from __future__ import annotations

from typing import Any

from gravel.core.engine import ExecutionEngine, ExecutionResult
from gravel.core.registry import Registry


__all__ = [
    "Gravel",
    "ExecutionResult",
]


class Gravel:
    """Central entry point for the Gravel framework.

    Usage::

        g = Gravel(region="ap-south-1", profile="production")
        result = g.execute("ec2.list_instances", state="running")
        print(result.data)
    """

    def __init__(
        self,
        region: str | None = None,
        profile: str | None = None,
        auto_discover: bool = True,
    ) -> None:
        self._region = region
        self._profile = profile
        self._registry = Registry()
        self._engine = ExecutionEngine(registry=self._registry)
        if auto_discover:
            self._registry.discover("gravel.modules")

    def discover(self, *packages: str) -> None:
        """Import all modules in *packages* so their ``@module`` decorators register them.

        Args:
            *packages: One or more package names to scan, e.g. ``"gravel.modules.ec2"``.
        """
        self._registry.discover(*packages)

    def execute(
        self,
        module_name: str,
        /,
        dry_run: bool = False,
        region: str | None = None,
        profile: str | None = None,
        **params: Any,
    ) -> ExecutionResult:
        """Execute a module by name.

        Args:
            module_name: Dotted module name, e.g. ``"ec2.list_instances"``.
            dry_run: If True, skip mutating operations.
            region: AWS region override (overrides instance default).
            profile: AWS profile override (overrides instance default).
            **params: Module parameters as keyword arguments.

        Returns:
            An ``ExecutionResult`` — always, even on error.
        """
        return self._engine.execute(
            module_name,
            params=params,
            region=region or self._region,
            profile=profile or self._profile,
            dry_run=dry_run,
        )

    def list_modules(self) -> dict[str, Any]:
        """Return all registered modules and their metadata.

        Returns:
            A dict mapping module names to their ``ModuleMeta``.
        """
        return self._registry.list_modules()

    def get_module_info(self, name: str) -> Any | None:
        """Return metadata for a single module, or ``None`` if not found."""
        if self._registry.contains(name):
            return self._registry.get_meta(name)
        return None