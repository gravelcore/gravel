from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.stop_instances",
    description="Stop one or more EC2 instances",
    tags=["ec2", "instances"],
)
class StopInstances(Module):
    """Stop EC2 instances by ID.

    Parameters:
        instance_ids: One or more EC2 instance IDs to stop.
    """

    instance_ids: list[str]

    def execute(self, ctx) -> dict:
        ctx.logger.info("Stopping instances: %s", self.instance_ids)

        if ctx.dry_run:
            return {
                "would_stop": self.instance_ids,
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        response = ec2.stop_instances(InstanceIds=self.instance_ids)

        stopping = []
        for inst in response.get("StoppingInstances", []):
            stopping.append(
                {
                    "instance_id": inst["InstanceId"],
                    "current_state": inst["CurrentState"]["Name"],
                    "previous_state": inst["PreviousState"]["Name"],
                }
            )

        return {"stopped": stopping, "count": len(stopping)}