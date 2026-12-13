from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.describe_security_groups",
    description="Describe EC2 security groups",
    tags=["ec2", "security-groups"],
)
class DescribeSecurityGroups(Module):
    """List security groups, optionally filtered.

    Parameters:
        group_ids: Specific security group IDs to describe (optional).
        group_names: Specific security group names to describe (optional).
        max_results: Maximum number of results to return.
    """

    group_ids: list[str] | None = None
    group_names: list[str] | None = None
    max_results: int = 100

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing security groups, max_results=%d", self.max_results)

        ec2 = ctx.aws.client("ec2")
        params: dict = {"MaxResults": min(self.max_results, 1000)}
        if self.group_ids:
            params["GroupIds"] = self.group_ids
        if self.group_names:
            params["GroupNames"] = self.group_names

        response = ec2.describe_security_groups(**params)

        groups = []
        for sg in response.get("SecurityGroups", []):
            groups.append(
                {
                    "group_id": sg["GroupId"],
                    "group_name": sg["GroupName"],
                    "description": sg.get("Description"),
                    "vpc_id": sg.get("VpcId"),
                    "owner_id": sg.get("OwnerId"),
                    "tags": {
                        t["Key"]: t["Value"] for t in sg.get("Tags", [])
                    },
                    "inbound_rules_count": len(sg.get("IpPermissions", [])),
                    "outbound_rules_count": len(sg.get("IpPermissionsEgress", [])),
                }
            )

        return {
            "security_groups": groups,
            "total_count": len(groups),
        }