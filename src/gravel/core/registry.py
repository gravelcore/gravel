from __future__ import annotations

import hashlib
import importlib
import logging
import os
import pkgutil
import sys
from collections.abc import Sequence
from importlib.machinery import ModuleSpec
from importlib.metadata import entry_points
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType

from gravel.core.decorator import ModuleMeta

logger = logging.getLogger(__name__)

ENTRY_POINT_GROUP = "gravel.modules"
DEFAULT_MODULES_DIR = "gravel_modules"
MODULES_PATH_ENV = "GRAVEL_MODULES_PATH"


def _resolve_local_path(raw_path: str | Path, cwd: Path) -> Path:
    candidate = Path(raw_path).expanduser()
    if not candidate.is_absolute():
        candidate = cwd / candidate
    return candidate.resolve()


def local_module_paths(
    modules_path: str | Path | Sequence[str | Path] | None = None,
) -> list[Path]:
    """Return local module directories to scan.

    When *modules_path* is provided, it replaces the conventional
    ``./gravel_modules`` and ``GRAVEL_MODULES_PATH`` lookup. It may be a single
    path or a sequence of paths; relative paths resolve from the current
    working directory. Nonexistent explicit paths are returned so discovery
    can report a warning instead of silently ignoring them.

    When *modules_path* is ``None``, includes ``./gravel_modules`` when it
    exists, plus any directories listed in the ``GRAVEL_MODULES_PATH``
    environment variable (separated by ``os.pathsep``).
    """
    cwd = Path.cwd()
    paths: list[Path] = []

    if modules_path is not None:
        if isinstance(modules_path, (str, os.PathLike)):
            raw_paths: list[str | Path] = [modules_path]
        else:
            raw_paths = list(modules_path)
        for raw_path in raw_paths:
            candidate = _resolve_local_path(raw_path, cwd)
            if candidate not in paths:
                paths.append(candidate)
        return paths

    default_dir = cwd / DEFAULT_MODULES_DIR
    if default_dir.is_dir():
        paths.append(default_dir.resolve())

    env_value = os.environ.get(MODULES_PATH_ENV, "")
    for entry in env_value.split(os.pathsep):
        entry = entry.strip()
        if not entry:
            continue
        candidate = _resolve_local_path(entry, cwd)
        if candidate not in paths:
            paths.append(candidate)

    return paths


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

    def discover_paths(self, *paths: str | Path) -> None:
        """Discover all modules under one or more filesystem directories."""
        for path in paths:
            self.discover_path(path)

    def discover_path(self, path: str | Path) -> None:
        """Discover ``@module`` classes under a filesystem directory.

        Every ``*.py`` file below *path* is loaded (including nested
        directories, which do not require ``__init__.py`` files). Loaded files
        get an internal package namespace unique to the resolved directory, so
        relative imports between local module files work without putting the
        directory on ``sys.path``.
        """
        root = Path(path).expanduser().resolve()
        if not root.is_dir():
            logger.warning(
                "Gravel module path '%s' does not exist or is not a directory",
                path,
            )
            return

        digest = hashlib.sha1(str(root).encode()).hexdigest()[:12]
        package_name = f"_gravel_local_{digest}"
        self._load_directory(root, package_name)

    def _load_directory(self, directory: Path, package_name: str) -> None:
        init_file = directory / "__init__.py"
        if init_file.is_file():
            try:
                package = _load_file(
                    init_file,
                    package_name,
                    is_package=True,
                )
            except Exception as exc:  # noqa: BLE001 - report and continue
                logger.warning(
                    "Could not import Gravel package '%s': %s",
                    init_file,
                    exc,
                )
                package = _ensure_namespace_package(package_name, directory)
        else:
            package = _ensure_namespace_package(package_name, directory)

        self._register_declared(package)

        for entry in sorted(directory.iterdir(), key=lambda item: item.name):
            if entry.is_dir():
                if entry.name.startswith(".") or entry.name == "__pycache__":
                    continue
                if not entry.name.isidentifier():
                    logger.warning(
                        "Skipping Gravel module directory '%s': name is not a "
                        "valid Python identifier",
                        entry,
                    )
                    continue
                self._load_directory(entry, f"{package_name}.{entry.name}")
            elif entry.is_file() and entry.suffix == ".py" and entry.name != "__init__.py":
                if not entry.stem.isidentifier():
                    logger.warning(
                        "Skipping Gravel module file '%s': name is not a valid "
                        "Python identifier",
                        entry,
                    )
                    continue
                module_name = f"{package_name}.{entry.stem}"
                try:
                    module = _load_file(entry, module_name)
                except Exception as exc:  # noqa: BLE001 - report and continue
                    logger.warning(
                        "Skipping Gravel module '%s' because it failed to import: %s",
                        entry,
                        exc,
                    )
                    continue
                self._register_declared(module)

    def discover_entry_points(self) -> None:
        """Discover module packages advertised via ``gravel.modules`` entry points.

        This is optional packaging metadata for distributing modules as a
        standalone plugin package::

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


def _link_to_parent(module: ModuleType, module_name: str) -> None:
    parent_name, _, child_name = module_name.rpartition(".")
    parent = sys.modules.get(parent_name)
    if parent is not None:
        setattr(parent, child_name, module)


def _ensure_namespace_package(module_name: str, directory: Path) -> ModuleType:
    existing = sys.modules.get(module_name)
    if existing is not None:
        return existing

    module = ModuleType(module_name)
    module.__package__ = module_name
    module.__path__ = [str(directory)]  # type: ignore[attr-defined]
    spec = ModuleSpec(module_name, None, is_package=True)
    spec.submodule_search_locations = [str(directory)]
    module.__spec__ = spec
    sys.modules[module_name] = module
    _link_to_parent(module, module_name)
    return module


def _load_file(
    path: Path,
    module_name: str,
    *,
    is_package: bool = False,
) -> ModuleType:
    existing = sys.modules.get(module_name)
    if existing is not None and getattr(existing, "__file__", None) == str(path):
        return existing

    if is_package:
        spec = spec_from_file_location(
            module_name,
            path,
            submodule_search_locations=[str(path.parent)],
        )
    else:
        spec = spec_from_file_location(module_name, path)

    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {path}")

    module = module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    _link_to_parent(module, module_name)
    return module
