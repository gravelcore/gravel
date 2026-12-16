from __future__ import annotations

import importlib
import json
import logging
from pathlib import Path
from uuid import uuid4

import pytest
from typer.testing import CliRunner

from gravel import Gravel
from gravel.cli.app import app
from gravel.core.base import Module
from gravel.core.decorator import module
from gravel.core.registry import DuplicateModuleError, Registry


def _unique(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def _write_package(tmp_path: Path, package_name: str, files: dict[str, str]) -> Path:
    package_dir = tmp_path / package_name
    package_dir.mkdir(parents=True)
    (package_dir / "__init__.py").write_text("")
    for relative, content in files.items():
        target = package_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    return package_dir


def _module_source(module_name: str, class_name: str) -> str:
    return f'''\
from gravel.core.base import Module
from gravel.core.decorator import module


@module(name="{module_name}", description="Discovered test module")
class {class_name}(Module):
    def execute(self, ctx) -> dict:
        return {{"ok": True}}
'''


class _FakeEntryPoint:
    def __init__(self, name: str, value: str, module_name: str) -> None:
        self.name = name
        self.value = value
        self._module_name = module_name

    def load(self):
        return importlib.import_module(self._module_name)


def test_gravel_instances_have_isolated_registries() -> None:
    name = _unique("test.instance")

    @module(name=name)
    class Example(Module):
        def execute(self, ctx) -> dict:
            return {"ok": True}

    first = Gravel(auto_discover=False)
    second = Gravel(auto_discover=False)
    first.register(Example)

    assert name in first.list_modules()
    assert name not in second.list_modules()


def test_gravel_register_rejects_duplicate_name() -> None:
    name = _unique("test.gravel_duplicate")

    @module(name=name)
    class First(Module):
        def execute(self, ctx) -> dict:
            return {}

    @module(name=name)
    class Second(Module):
        def execute(self, ctx) -> dict:
            return {}

    g = Gravel(auto_discover=False)
    g.register(First)

    with pytest.raises(DuplicateModuleError):
        g.register(Second)


def test_discover_reports_broken_module_and_keeps_valid_ones(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    package = _unique("discovery_pkg")
    module_name = f"pkg.{_unique('good')}"
    _write_package(
        tmp_path,
        package,
        {
            "good.py": _module_source(module_name, "Good"),
            "broken.py": 'raise ImportError("missing optional dependency")\n',
        },
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    registry = Registry()
    with caplog.at_level(logging.WARNING):
        registry.discover(package)

    assert registry.contains(module_name)
    assert "Skipping Gravel module" in caplog.text
    assert "missing optional dependency" in caplog.text


def test_discover_reports_duplicate_names_and_keeps_first(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    first_package = _unique("dup_a")
    second_package = _unique("dup_b")
    module_name = "test.discovery.duplicate"
    _write_package(
        tmp_path,
        first_package,
        {"modules.py": _module_source(module_name, "First")},
    )
    _write_package(
        tmp_path,
        second_package,
        {"modules.py": _module_source(module_name, "Second")},
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    registry = Registry()
    with caplog.at_level(logging.WARNING):
        registry.discover(first_package, second_package)

    assert registry.get(module_name).__name__ == "First"
    assert "Duplicate Gravel module ignored" in caplog.text
    assert module_name in caplog.text


def test_entry_point_discovery_loads_package(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    package = _unique("plugin_pkg")
    module_name = f"plugin.{_unique('op')}"
    _write_package(
        tmp_path,
        package,
        {"operations.py": _module_source(module_name, "PluginOperation")},
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    fake_entry_points = [
        _FakeEntryPoint("my-plugin", package, package),
    ]
    monkeypatch.setattr(
        "gravel.core.registry.entry_points",
        lambda **kwargs: fake_entry_points,
    )

    g = Gravel(auto_discover=True)

    assert module_name in g.list_modules()
    assert "ec2.describe_instances" in g.list_modules()


def test_entry_point_discovery_logs_clear_errors(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    tmp_path: Path,
) -> None:
    package = _unique("bad_plugin_pkg")
    _write_package(tmp_path, package, {})
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    bad_load = _FakeEntryPoint("broken", "missing_pkg", "does.not.exist")
    not_a_module_ep = _FakeEntryPoint("wrong-target", "some:object", package)
    not_a_module_ep.load = lambda: object()  # type: ignore[method-assign]

    monkeypatch.setattr(
        "gravel.core.registry.entry_points",
        lambda **kwargs: [bad_load, not_a_module_ep],
    )

    registry = Registry()
    with caplog.at_level(logging.WARNING):
        registry.discover_entry_points()

    assert "Failed to load Gravel plugin 'broken'" in caplog.text
    assert "must reference a package or module" in caplog.text


def test_cli_discovers_installed_plugin_entry_point(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    package = _unique("cli_plugin_pkg")
    module_name = f"cli_plugin.{_unique('op')}"
    _write_package(
        tmp_path,
        package,
        {"operations.py": _module_source(module_name, "CliPluginOperation")},
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    class FakeEntryPoints:
        def __iter__(self):
            return iter([_FakeEntryPoint("cli-plugin", package, package)])

    monkeypatch.setattr(
        "gravel.core.registry.entry_points",
        lambda **kwargs: FakeEntryPoints(),
    )

    result = CliRunner().invoke(app, ["list", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    names = {entry["name"] for entry in payload}
    assert module_name in names
