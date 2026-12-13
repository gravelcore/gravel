from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.reboot_instances",
    description="Reboot one or more EC2 instances",
    tags=["ec2", "instances"],
)
class RebootInstances(Module):
    """Reboot EC2 instances by ID.

    Parameters:
        instance_ids: One or more EC2 instance IDs to reboot.
    """

    instance_ids: list[str]

    def execute(self, ctx) -> dict:
        ctx.logger.info("Rebooting instances: %s", self.instance_ids)

        if ctx.dry_run:
            return {
                "would_reboot": self.instance_ids,
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        ec2.reboot_instances(InstanceIds=self.instance_ids)

        return {"rebooted": self.instance_ids, "count": len(self.instance_ids)}