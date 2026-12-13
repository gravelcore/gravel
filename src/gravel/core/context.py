from __future__ import annotations

import logging
import uuid
from typing import Any

from gravel.aws.session import AWSSession

class ExecutionContext:
    """Context passed to every module's ``execute()`` method.

    Modules access AWS via ``ctx.aws.client("ec2")``, log via
    ``ctx.logger.info(...)``, and check ``ctx.dry_run`` before
    making mutating calls.
    """
    def __init__(
            self,
            region: str | None=None,
            profile: str | None=None,
            dry_run: bool = False,
            logger: logging.Logger | None=None
            ) -> None:
        self.execution_id: str = f"grv-{uuid.uuid4().hex[:12]}"
        self.dry_run: bool = dry_run
        self.aws: AWSSession = AWSSession(region=region, profile=profile)
        self.logger: logging.Logger = logger or logging.getLogger(__name__)
    def __repr__(self) -> str:
        return (
            f"ExecutionContext("
            f"execution_id={self.execution_id!r}, "
            f"dry_run={self.dry_run}, "
            f"region={self.aws._session.region_name!r}"
            f")"
        )     