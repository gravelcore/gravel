from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.start_instances",
    description="Start one or more EC2 instances",
    tags=["ec2", "instances"],
)
class StartInstances(Module):
    """Start EC2 instances by ID.

    Parameters:
        instance_ids: One or more EC2 instance IDs to start.
    """

    instance_ids: list[str]

    def execute(self, ctx) -> dict:
        ctx.logger.info("Starting instances: %s", self.instance_ids)

        if ctx.dry_run:
            return {
                "would_start": self.instance_ids,
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        response = ec2.start_instances(InstanceIds=self.instance_ids)

        starting = []
        for inst in response.get("StartingInstances", []):
            starting.append(
                {
                    "instance_id": inst["InstanceId"],
                    "current_state": inst["CurrentState"]["Name"],
                    "previous_state": inst["PreviousState"]["Name"],
                }
            )

        return {"started": starting, "count": len(starting)}