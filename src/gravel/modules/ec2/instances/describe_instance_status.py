from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.describe_instance_status",
    description="Describe the status of EC2 instances (health checks)",
    tags=["ec2", "instances"],
)
class DescribeInstanceStatus(Module):
    """Describe the status (health checks) of EC2 instances.

    Parameters:
        instance_ids: Specific instance IDs to check (optional — checks all if omitted).
        max_results: Maximum number of results to return.
    """

    instance_ids: list[str] | None = None
    max_results: int = 100

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing instance status, max_results=%d", self.max_results)

        ec2 = ctx.aws.client("ec2")
        params: dict = {"MaxResults": min(self.max_results, 1000)}
        if self.instance_ids:
            params["InstanceIds"] = self.instance_ids

        response = ec2.describe_instance_status(**params)

        statuses = []
        for status in response.get("InstanceStatuses", []):
            statuses.append(
                {
                    "instance_id": status["InstanceId"],
                    "availability_zone": status.get("AvailabilityZone"),
                    "instance_state": status["InstanceState"]["Name"],
                    "system_status": status["SystemStatus"]["Status"],
                    "instance_status": status["InstanceStatus"]["Status"],
                }
            )

        return {
            "instance_statuses": statuses,
            "total_count": len(statuses),
        }