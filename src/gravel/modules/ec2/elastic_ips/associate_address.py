from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.associate_address",
    description="Associate an Elastic IP with an instance or network interface",
    tags=["ec2", "elastic-ips"],
)
class AssociateAddress(Module):
    """Associate an Elastic IP address with an EC2 instance.

    Parameters:
        allocation_id: The allocation ID of the Elastic IP.
        instance_id: The instance ID to associate the IP with.
    """

    allocation_id: str
    instance_id: str

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Associating Elastic IP '%s' with instance '%s'",
            self.allocation_id, self.instance_id,
        )

        if ctx.dry_run:
            return {
                "would_associate": {
                    "allocation_id": self.allocation_id,
                    "instance_id": self.instance_id,
                },
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        response = ec2.associate_address(
            AllocationId=self.allocation_id,
            InstanceId=self.instance_id,
        )

        return {
            "association_id": response.get("AssociationId"),
            "allocation_id": self.allocation_id,
            "instance_id": self.instance_id,
        }