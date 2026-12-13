from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.describe_vpc_origins",
    description="Describe VPC origins for AWS PrivateLink for S3",
    tags=["s3", "private-link"],
)
class DescribeVpcOrigins(Module):
    """Describe VPC origins for an S3 bucket (PrivateLink).

    Parameters:
        bucket: Bucket name.
    """

    bucket: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing VPC origins for s3://%s", self.bucket)

        s3 = ctx.aws.client("s3")
        response = s3.describe_vpc_origins(Bucket=self.bucket)

        origins = []
        for origin in response.get("VPCOrigins", []):
            origins.append(
                {
                    "vpc_origin_id": origin.get("VPCOriginID"),
                    "vpc_id": origin.get("VpcId"),
                    "status": origin.get("Status"),
                    "status_message": origin.get("StatusMessage"),
                }
            )

        return {
            "vpc_origins": origins,
            "total_count": len(origins),
        }