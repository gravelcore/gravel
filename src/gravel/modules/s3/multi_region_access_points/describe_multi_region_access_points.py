from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.describe_multi_region_access_points",
    description="Describe Multi-Region Access Points for a bucket",
    tags=["s3", "multi-region-access-points"],
)
class DescribeMultiRegionAccessPoints(Module):
    """Describe Multi-Region Access Points (MRAPs) for a bucket.

    Parameters:
        bucket: Bucket name.
    """

    bucket: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing MRAPs for s3://%s", self.bucket)

        s3 = ctx.aws.client("s3")
        response = s3.describe_multi_region_access_points(Bucket=self.bucket)

        access_points = []
        for ap in response.get("AccessPoints", []):
            access_points.append(
                {
                    "name": ap.get("Name"),
                    "bucket": ap.get("Bucket"),
                    "regions": [r["Name"] for r in ap.get("RegionList", [])],
                    "public": ap.get("PublicAccessPointConfiguration", {}).get("Public", False),
                    "domain": ap.get("AccessPointDomain"),
                }
            )

        return {
            "access_points": access_points,
            "total_count": len(access_points),
        }