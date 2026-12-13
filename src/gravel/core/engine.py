from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from gravel.core.base import Module
from gravel.core.context import ExecutionContext
from gravel.core.registry import Registry


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ExecutionResult:
    """Structured result returned for every module execution.

    The caller always gets one of these — never an unhandled exception.
    """
    execution_id: str
    module_name: str
    status: str                     # "success" or "error"
    data: dict[str, Any] | None     # module's return value, or None on error
    error: str | None               # error message, or None on success
    duration_ms: float
    params: dict[str, Any]          # what parameters were passed in
    dry_run: bool = False


class ExecutionEngine:
    """Orchestrates module loading, validation, and execution."""

    def __init__(self, registry: Registry | None = None) -> None:
        self._registry = registry or Registry()

    def execute(
        self,
        module_name: str,
        params: dict[str, Any] | None = None,
        *,
        region: str | None = None,
        profile: str | None = None,
        dry_run: bool = False,
    ) -> ExecutionResult:
        """Load, validate, and execute a module.

        Args:
            module_name: Dotted module name, e.g. ``"ec2.list_instances"``.
            params: Parameter values to pass to the module.
            region:  AWS region override.
            profile: AWS profile override.
            dry_run: If True, skip mutating operations.

        Returns:
            An ``ExecutionResult`` — always, even on error.
        """
        params = params or {}

        # ── 1. Look up the module ──────────────────────────────────
        if not self._registry.contains(module_name):
            return ExecutionResult(
                execution_id="",
                module_name=module_name,
                status="error",
                data=None,
                error=f"Module '{module_name}' not found. Use 'gravel list' to see available modules.",
                duration_ms=0.0,
                params=params,
                dry_run=dry_run,
            )

        cls = self._registry.get(module_name)

        # ── 2. Create context ──────────────────────────────────────
        ctx = ExecutionContext(
            region=region,
            profile=profile,
            dry_run=dry_run,
        )

        # ── 3. Instantiate module with parameters ──────────────────
        try:
            instance: Module = cls(**params)
        except TypeError as e:
            return ExecutionResult(
                execution_id=ctx.execution_id,
                module_name=module_name,
                status="error",
                data=None,
                error=f"Invalid parameters: {e}",
                duration_ms=0.0,
                params=params,
                dry_run=dry_run,
            )
        except ValidationError as e:
            return ExecutionResult(
                execution_id=ctx.execution_id,
                module_name=module_name,
                status="error",
                data=None,
                error=f"Invalid parameters: {e}",
                duration_ms=0.0,
                params=params,
                dry_run=dry_run,
            )

        # ── 4. Execute ─────────────────────────────────────────────
        start = time.perf_counter()
        try:
            data = instance.execute(ctx)
            duration_ms = (time.perf_counter() - start) * 1000
        except Exception as e:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.debug("Module '%s' failed", module_name, exc_info=True)
            return ExecutionResult(
                execution_id=ctx.execution_id,
                module_name=module_name,
                status="error",
                data=None,
                error=str(e),
                duration_ms=duration_ms,
                params=params,
                dry_run=dry_run,
            )

        # ── 5. Return success ──────────────────────────────────────
        return ExecutionResult(
            execution_id=ctx.execution_id,
            module_name=module_name,
            status="success",
            data=data,
            error=None,
            duration_ms=duration_ms,
            params=params,
            dry_run=dry_run,
        )
