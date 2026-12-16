from __future__ import annotations

from uuid import uuid4

import gravel.core.engine as engine_module
from gravel.core.base import Module
from gravel.core.decorator import module
from gravel.core.engine import ExecutionEngine, ExecutionResult
from gravel.core.registry import Registry


def _name(prefix: str) -> str:
    return f"test.{prefix}.{uuid4().hex}"


def _engine_with(module_cls: type, **kwargs) -> ExecutionEngine:
    registry = Registry()
    registry.register(module_cls)
    return ExecutionEngine(registry=registry, **kwargs)


class RecordingHistory:
    def __init__(self) -> None:
        self.records: list[ExecutionResult] = []

    def record(self, result: ExecutionResult) -> None:
        self.records.append(result)


def test_engine_returns_error_for_missing_module() -> None:
    engine = ExecutionEngine()

    result = engine.execute("test.does_not_exist")

    assert result.status == "error"
    assert result.module_name == "test.does_not_exist"
    assert result.execution_id == ""
    assert result.data is None
    assert "not found" in result.error
    assert result.duration_ms == 0.0


def test_engine_executes_module_successfully() -> None:
    name = _name("success")

    @module(name=name)
    class Example(Module):
        value: str = "default"

        def execute(self, ctx) -> dict:
            return {"value": self.value, "dry_run": ctx.dry_run}

    result = _engine_with(Example).execute(name, {"value": "hello"}, dry_run=True)

    assert result.status == "success"
    assert result.module_name == name
    assert result.data == {"value": "hello", "dry_run": True}
    assert result.error is None
    assert result.params == {"value": "hello"}
    assert result.dry_run is True
    assert result.duration_ms >= 0


def test_engine_returns_invalid_parameter_error() -> None:
    name = _name("invalid")

    @module(name=name)
    class Example(Module):
        value: str

        def execute(self, ctx) -> dict:
            return {"value": self.value}

    result = _engine_with(Example).execute(name, {"value": 123})

    assert result.status == "error"
    assert result.data is None
    assert result.error is not None
    assert "Invalid parameters" in result.error


def test_engine_returns_runtime_error() -> None:
    name = _name("error")

    @module(name=name)
    class Example(Module):
        def execute(self, ctx) -> dict:
            raise RuntimeError("boom")

    result = _engine_with(Example).execute(name)

    assert result.status == "error"
    assert result.data is None
    assert result.error == "boom"
    assert result.duration_ms >= 0


def test_engine_records_only_when_logged() -> None:
    name = _name("history")

    @module(name=name)
    class Example(Module):
        def execute(self, ctx) -> dict:
            return {"ok": True}

    history = RecordingHistory()
    engine = _engine_with(Example, history=history)

    first = engine.execute(name)
    assert history.records == []

    second = engine.execute(name, log=True)
    assert history.records == [second]
    assert first.execution_id != second.execution_id


def test_engine_does_not_record_missing_module() -> None:
    history = RecordingHistory()
    engine = ExecutionEngine(history=history)

    result = engine.execute("test.missing.for_history", log=True)

    assert result.status == "error"
    assert history.records == []


def test_engine_passes_region_profile_and_dry_run_to_context(monkeypatch) -> None:
    name = _name("context")

    class FakeContext:
        def __init__(
            self,
            region: str | None = None,
            profile: str | None = None,
            dry_run: bool = False,
        ) -> None:
            self.region = region
            self.profile = profile
            self.dry_run = dry_run
            self.execution_id = "grv-fake"

    @module(name=name)
    class Example(Module):
        def execute(self, ctx) -> dict:
            return {
                "region": ctx.region,
                "profile": ctx.profile,
                "dry_run": ctx.dry_run,
            }

    monkeypatch.setattr(engine_module, "ExecutionContext", FakeContext)

    result = _engine_with(Example).execute(
        name,
        region="eu-west-1",
        profile="production",
        dry_run=True,
    )

    assert result.status == "success"
    assert result.data == {
        "region": "eu-west-1",
        "profile": "production",
        "dry_run": True,
    }
    assert result.execution_id == "grv-fake"
