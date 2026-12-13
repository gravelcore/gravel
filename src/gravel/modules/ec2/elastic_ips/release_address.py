from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.release_address",
    description="Release an Elastic IP address",
    tags=["ec2", "elastic-ips"],
)
class ReleaseAddress(Module):
    """Release an Elastic IP address by allocation ID.

    Parameters:
        allocation_id: The allocation ID of the Elastic IP to release.
    """

    allocation_id: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Releasing Elastic IP '%s'", self.allocation_id)

        if ctx.dry_run:
            return {"would_release": self.allocation_id, "dry_run": True}

        ec2 = ctx.aws.client("ec2")
        ec2.release_address(AllocationId=self.allocation_id)

        return {"released": self.allocation_id}