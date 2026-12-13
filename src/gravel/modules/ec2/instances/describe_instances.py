from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.describe_instances",
    description="Describe EC2 instances with optional filters",
    tags=["ec2", "instances"],
)
class DescribeInstances(Module):
    """Describe EC2 instances in the current account/region.

    Parameters:
        state: Filter by instance state ("running", "stopped", "terminated", "pending", or "all").
        instance_ids: Specific instance IDs to describe (e.g. ["i-abc", "i-def"]).
        max_results: Maximum number of instances to return.
    """

    state: str = "all"
    instance_ids: list[str] | None = None
    max_results: int = 100

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Describing EC2 instances, state=%s, max_results=%d",
            self.state,
            self.max_results,
        )

        ec2 = ctx.aws.client("ec2")

        if self.instance_ids:
            # InstanceIds cannot be combined with MaxResults or Filters
            params: dict = {"InstanceIds": self.instance_ids}
        else:
            params: dict = {"MaxResults": min(self.max_results, 1000)}
            if self.state != "all":
                params["Filters"] = [
                    {"Name": "instance-state-name", "Values": [self.state]}
                ]

        response = ec2.describe_instances(**params)

        instances = []
        for reservation in response.get("Reservations", []):
            for instance in reservation.get("Instances", []):
                instances.append(
                    {
                        "instance_id": instance["InstanceId"],
                        "state": instance["State"]["Name"],
                        "instance_type": instance.get("InstanceType"),
                        "launch_time": instance["LaunchTime"].isoformat(),
                        "availability_zone": instance.get("Placement", {}).get("AvailabilityZone"),
                        "vpc_id": instance.get("VpcId"),
                        "subnet_id": instance.get("SubnetId"),
                        "public_ip": instance.get("PublicIpAddress"),
                        "private_ip": instance.get("PrivateIpAddress"),
                        "tags": {
                            t["Key"]: t["Value"] for t in instance.get("Tags", [])
                        },
                    }
                )

        return {
            "instances": instances,
            "total_count": len(instances),
        }