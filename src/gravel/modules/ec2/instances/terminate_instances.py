from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.terminate_instances",
    description="Terminate one or more EC2 instances",
    tags=["ec2", "instances"],
)
class TerminateInstances(Module):
    """Terminate EC2 instances by ID.

    Parameters:
        instance_ids: One or more EC2 instance IDs to terminate.
    """

    instance_ids: list[str]

    def execute(self, ctx) -> dict:
        ctx.logger.info("Terminating instances: %s", self.instance_ids)

        if ctx.dry_run:
            return {
                "would_terminate": self.instance_ids,
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        response = ec2.terminate_instances(InstanceIds=self.instance_ids)

        terminating = []
        for inst in response.get("TerminatingInstances", []):
            terminating.append(
                {
                    "instance_id": inst["InstanceId"],
                    "current_state": inst["CurrentState"]["Name"],
                    "previous_state": inst["PreviousState"]["Name"],
                }
            )

        return {"terminated": terminating, "count": len(terminating)}