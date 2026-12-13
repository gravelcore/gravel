from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.describe_regions",
    description="Describe available AWS regions",
    tags=["ec2", "regions"],
)
class DescribeRegions(Module):
    """List all available AWS regions.

    Parameters:
        all_regions: If True, include regions that are opt-in-not-enabled (default: False).
    """

    all_regions: bool = False

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing regions (all_regions=%s)", self.all_regions)

        ec2 = ctx.aws.client("ec2")
        response = ec2.describe_regions(AllRegions=self.all_regions)

        regions = []
        for region in response.get("Regions", []):
            regions.append(
                {
                    "region_name": region["RegionName"],
                    "endpoint": region.get("Endpoint"),
                    "opt_in_status": region.get("OptInStatus"),
                }
            )

        return {
            "regions": regions,
            "total_count": len(regions),
        }