from __future__ import annotations

import logging
import re

from gravel.aws.session import AWSSession
from gravel.core.context import ExecutionContext


def test_context_creates_execution_id_and_aws_session() -> None:
    ctx = ExecutionContext(region="us-east-1", dry_run=True)

    assert re.fullmatch(r"grv-[0-9a-f]{12}", ctx.execution_id)
    assert ctx.dry_run is True
    assert isinstance(ctx.aws, AWSSession)
    assert ctx.aws._session.region_name == "us-east-1"


def test_context_accepts_custom_logger() -> None:
    custom = logging.getLogger("test.custom")

    ctx = ExecutionContext(logger=custom)

    assert ctx.logger is custom


def test_context_default_logger() -> None:
    ctx = ExecutionContext()

    assert ctx.logger.name == "gravel.core.context"


def test_context_repr_contains_execution_details() -> None:
    ctx = ExecutionContext(region="ap-south-1", dry_run=True)

    text = repr(ctx)

    assert ctx.execution_id in text
    assert "dry_run=True" in text
    assert "ap-south-1" in text
