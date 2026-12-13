from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.disassociate_address",
    description="Disassociate an Elastic IP from an instance or network interface",
    tags=["ec2", "elastic-ips"],
)
class DisassociateAddress(Module):
    """Disassociate an Elastic IP address by association ID.

    Parameters:
        association_id: The association ID of the Elastic IP to disassociate.
    """

    association_id: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Disassociating Elastic IP '%s'", self.association_id)

        if ctx.dry_run:
            return {"would_disassociate": self.association_id, "dry_run": True}

        ec2 = ctx.aws.client("ec2")
        ec2.disassociate_address(AssociationId=self.association_id)

        return {"disassociated": self.association_id}