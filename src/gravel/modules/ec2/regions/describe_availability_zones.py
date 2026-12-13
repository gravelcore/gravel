from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.describe_availability_zones",
    description="Describe Availability Zones in the current region",
    tags=["ec2", "regions"],
)
class DescribeAvailabilityZones(Module):
    """List Availability Zones in the current region.

    Parameters:
        zone_names: Specific zone names to describe (optional — describes all if omitted).
        all_zones: If True, include zones that are not available (default: False).
    """

    zone_names: list[str] | None = None
    all_zones: bool = False

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing Availability Zones")

        ec2 = ctx.aws.client("ec2")
        params: dict = {"AllAvailabilityZones": self.all_zones}
        if self.zone_names:
            params["ZoneNames"] = self.zone_names

        response = ec2.describe_availability_zones(**params)

        zones = []
        for zone in response.get("AvailabilityZones", []):
            zones.append(
                {
                    "zone_name": zone["ZoneName"],
                    "zone_id": zone.get("ZoneId"),
                    "state": zone["State"],
                    "region_name": zone.get("RegionName"),
                    "messages": [msg["Message"] for msg in zone.get("Messages", [])],
                }
            )

        return {
            "availability_zones": zones,
            "total_count": len(zones),
        }