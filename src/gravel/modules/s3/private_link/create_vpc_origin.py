from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.create_vpc_origin",
    description="Create a VPC origin for AWS PrivateLink for an S3 bucket",
    tags=["s3", "private-link"],
)
class CreateVpcOrigin(Module):
    """Create a VPC origin for AWS PrivateLink for an S3 bucket.

    Parameters:
        bucket: Bucket name.
        vpc_id: VPC ID to create the origin for.
    """

    bucket: str
    vpc_id: str

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Creating VPC origin for s3://%s in VPC %s", self.bucket, self.vpc_id,
        )

        if ctx.dry_run:
            return {
                "would_create": {"bucket": self.bucket, "vpc_id": self.vpc_id},
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")
        response = s3.create_vpc_origin(Bucket=self.bucket, VpcId=self.vpc_id)

        return {
            "created": True,
            "vpc_origin_id": response.get("VPCOriginID"),
            "bucket": self.bucket,
            "vpc_id": self.vpc_id,
            "status": response.get("Status"),
        }