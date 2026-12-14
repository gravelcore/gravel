from __future__ import annotations

import importlib
import pkgutil

from gravel.core.decorator import ModuleMeta, _registry


class Registry:
    """Catalog of all registered modules."""

    def get(self, name: str) -> type:
        """Look up a module class by its dotted name."""
        cls, _ = _registry[name]
        return cls

    def get_meta(self, name: str) -> ModuleMeta:
        """Look up module metadata by its dotted name."""
        _, meta = _registry[name]
        return meta

    def list_modules(self) -> dict[str, ModuleMeta]:
        """Return all registered modules and their metadata."""
        return {name: meta for name, (_, meta) in _registry.items()}

    def contains(self, name: str) -> bool:
        """Check if a module is registered."""
        return name in _registry

    def discover(self, *packages: str) -> None:
        """Import all modules in *packages* so their ``@module`` decorators register them.

        Uses ``pkgutil.walk_packages`` to find every Python file in each package
        and imports it, triggering the ``@module`` decorator on each class.

        Args:
            *packages: One or more package names to scan, e.g. ``"gravel.modules.ec2"``.
        """
        for package_name in packages:
            try:
                package = importlib.import_module(package_name)
            except ModuleNotFoundError:
                continue

            # Walk all submodules in the package
            for _finder, module_name, _ispkg in pkgutil.walk_packages(
                path=getattr(package, "__path__", []),
                prefix=f"{package_name}.",
            ):
                try:
                    importlib.import_module(module_name)
                except Exception:  # noqa: BLE001, S110 - skip broken optional modules
                    # Silently skip modules that fail to import (e.g., missing deps)
                    pass