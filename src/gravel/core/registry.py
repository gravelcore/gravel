from __future__ import annotations

import importlib
import logging
import pkgutil
from importlib.metadata import entry_points
from types import ModuleType

from gravel.core.decorator import ModuleMeta

logger = logging.getLogger(__name__)

ENTRY_POINT_GROUP = "gravel.modules"


class DuplicateModuleError(ValueError):
    """Raised when two different classes register the same module name."""

    def __init__(self, module_name: str, existing_cls: type, new_cls: type) -> None:
        self.module_name = module_name
        self.existing_cls = existing_cls
        self.new_cls = new_cls
        existing = f"{existing_cls.__module__}.{existing_cls.__qualname__}"
        new = f"{new_cls.__module__}.{new_cls.__qualname__}"
        super().__init__(
            f"Module '{module_name}' is already registered by {existing}; "
            f"cannot register {new}"
        )


class Registry:
    """Per-instance catalog of available modules.

    Each registry owns its own module map. Modules enter a registry explicitly
    via :meth:`register` or through :meth:`discover` /
    :meth:`discover_entry_points`.
    """

    def __init__(self) -> None:
        self._modules: dict[str, tuple[type, ModuleMeta]] = {}

    def register(self, cls: type) -> None:
        """Register a class decorated with ``@module``.

        Re-registering the exact same class is a no-op. Registering a
        different class under an existing module name raises
        :class:`DuplicateModuleError`.
        """
        meta = cls.__dict__.get("__gravel_meta__")
        if not isinstance(meta, ModuleMeta):
            raise TypeError(
                f"{cls!r} is not a Gravel module; decorate it with @module first"
            )

        existing = self._modules.get(meta.name)
        if existing is not None:
            if existing[0] is cls:
                return
            raise DuplicateModuleError(meta.name, existing[0], cls)

        self._modules[meta.name] = (cls, meta)

    def get(self, name: str) -> type:
        """Look up a module class by its dotted name."""
        cls, _ = self._modules[name]
        return cls

    def get_meta(self, name: str) -> ModuleMeta:
        """Look up module metadata by its dotted name."""
        _, meta = self._modules[name]
        return meta

    def list_modules(self) -> dict[str, ModuleMeta]:
        """Return all registered modules and their metadata."""
        return {name: meta for name, (_, meta) in self._modules.items()}

    def contains(self, name: str) -> bool:
        """Check if a module is registered."""
        return name in self._modules

    def _register_declared(self, module: ModuleType) -> None:
        """Register all ``@module`` classes declared in *module*."""
        for cls in getattr(module, "__gravel_modules__", ()):
            try:
                self.register(cls)
            except DuplicateModuleError as exc:
                logger.warning(
                    "Duplicate Gravel module ignored: %s (keeping the first registration)",
                    exc,
                )

    def discover(self, *packages: str) -> None:
        """Import all modules in *packages* and register their decorated classes.

        Uses ``pkgutil.walk_packages`` to find every Python module in each
        package. Import failures and duplicate module names are reported as
        warnings instead of being silently ignored.

        Args:
            *packages: One or more package names to scan, e.g.
                ``"gravel.modules.ec2"`` or ``"my_app.gravel_modules"``.
        """
        for package_name in packages:
            try:
                package = importlib.import_module(package_name)
            except Exception as exc:  # noqa: BLE001 - report and continue
                logger.warning(
                    "Could not import Gravel package '%s': %s",
                    package_name,
                    exc,
                )
                continue

            self._register_declared(package)

            package_path = getattr(package, "__path__", None)
            if package_path is None:
                continue

            for _finder, module_name, _ispkg in pkgutil.walk_packages(
                path=package_path,
                prefix=f"{package_name}.",
            ):
                try:
                    module = importlib.import_module(module_name)
                except Exception as exc:  # noqa: BLE001 - report and continue
                    logger.warning(
                        "Skipping Gravel module '%s' because it failed to import: %s",
                        module_name,
                        exc,
                    )
                    continue
                self._register_declared(module)

    def discover_entry_points(self) -> None:
        """Discover module packages advertised via ``gravel.modules`` entry points.

        Third-party packages (or your own application package) can advertise a
        module package in ``pyproject.toml``::

            [project.entry-points."gravel.modules"]
            my_app = "my_app.gravel_modules"

        Each entry point must load to an importable package or module. Installed
        entry points are loaded automatically by :class:`~gravel.Gravel` when
        ``auto_discover`` is enabled.
        """
        for entry_point in entry_points(group=ENTRY_POINT_GROUP):
            try:
                plugin = entry_point.load()
            except Exception as exc:  # noqa: BLE001 - report and continue
                logger.warning(
                    "Failed to load Gravel plugin '%s' (%s): %s",
                    entry_point.name,
                    entry_point.value,
                    exc,
                )
                continue

            module_name = getattr(plugin, "__name__", None)
            if not isinstance(plugin, ModuleType) or not module_name:
                logger.warning(
                    "Gravel entry point '%s' (%s) must reference a package or "
                    "module, got %r",
                    entry_point.name,
                    entry_point.value,
                    plugin,
                )
                continue

            self.discover(module_name)
