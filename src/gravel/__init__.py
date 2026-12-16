from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from gravel.core.engine import ExecutionEngine, ExecutionResult
from gravel.core.history import ExecutionHistory, resolve_history_path
from gravel.core.registry import DuplicateModuleError, Registry, local_module_paths

__all__ = [
    "DuplicateModuleError",
    "ExecutionResult",
    "Gravel",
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
        log: bool = False,
        log_db: str | Path | None = None,
        modules_path: str | Path | Sequence[str | Path] | None = None,
    ) -> None:
        """Create a Gravel instance.

        Args:
            region: Default AWS region.
            profile: Default AWS profile.
            auto_discover: If True, discover built-in modules, local module
                directories, and optional entry-point plugins.
            log: Default execution-history logging flag.
            log_db: Path to the SQLite execution-history database.
            modules_path: Optional directory or sequence of directories to
                scan for custom modules instead of the default
                ``./gravel_modules`` and ``GRAVEL_MODULES_PATH`` lookup.
                Relative paths resolve from the current working directory.
        """
        self._region = region
        self._profile = profile
        self._log = log
        self._history = ExecutionHistory(resolve_history_path(log_db))
        self._registry = Registry()
        self._engine = ExecutionEngine(registry=self._registry, history=self._history)
        if auto_discover:
            self._registry.discover("gravel.modules")
            local_paths = local_module_paths(modules_path)
            if local_paths:
                self._registry.discover_paths(*local_paths)
            self._registry.discover_entry_points()

    def discover(self, *packages: str) -> None:
        """Import all modules in *packages* so their ``@module`` decorators register them.

        Args:
            *packages: One or more package names to scan, e.g. ``"gravel.modules.ec2"``.
        """
        self._registry.discover(*packages)

    def discover_paths(self, *paths: str | Path) -> None:
        """Discover modules under local filesystem directories.

        Args:
            *paths: Directories containing ``@module``-decorated classes.
        """
        self._registry.discover_paths(*paths)

    def discover_entry_points(self) -> None:
        """Discover optional plugin packages advertised via ``gravel.modules`` entry points."""
        self._registry.discover_entry_points()

    def register(self, module_cls: type) -> None:
        """Register a single ``@module``-decorated class on this instance.

        Args:
            module_cls: The decorated module class to register.
        """
        self._registry.register(module_cls)

    def execute(
        self,
        module_name: str,
        /,
        dry_run: bool = False,
        region: str | None = None,
        profile: str | None = None,
        log: bool | None = None,
        **params: Any,
    ) -> ExecutionResult:
        """Execute a module by name.

        Args:
            module_name: Dotted module name, e.g. ``"ec2.list_instances"``.
            dry_run: If True, skip mutating operations.
            region: AWS region override (overrides instance default).
            profile: AWS profile override (overrides instance default).
            log: If True, save the result to the execution history. When None,
                the instance default is used.
            **params: Module parameters as keyword arguments.

        Returns:
            An ``ExecutionResult`` — always, even on error.
        """
        should_log = self._log if log is None else log
        return self._engine.execute(
            module_name,
            params=params,
            region=region or self._region,
            profile=profile or self._profile,
            dry_run=dry_run,
            log=should_log,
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