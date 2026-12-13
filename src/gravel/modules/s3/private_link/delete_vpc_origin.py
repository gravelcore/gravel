from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.delete_vpc_origin",
    description="Delete a VPC origin for AWS PrivateLink for an S3 bucket",
    tags=["s3", "private-link"],
)
class DeleteVpcOrigin(Module):
    """Delete a VPC origin for AWS PrivateLink for an S3 bucket.

    Parameters:
        vpc_origin_id: VPC origin ID to delete.
    """

    vpc_origin_id: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Deleting VPC origin '%s'", self.vpc_origin_id)

        if ctx.dry_run:
            return {"would_delete": self.vpc_origin_id, "dry_run": True}

        s3 = ctx.aws.client("s3")
        s3.delete_vpc_origin(VPCOriginID=self.vpc_origin_id)

        return {
            "deleted": self.vpc_origin_id,
        }