from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.delete_security_group",
    description="Delete a security group",
    tags=["ec2", "security-groups"],
)
class DeleteSecurityGroup(Module):
    """Delete a security group by ID.

    Parameters:
        group_id: The security group ID to delete.
    """

    group_id: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Deleting security group '%s'", self.group_id)

        if ctx.dry_run:
            return {"would_delete": self.group_id, "dry_run": True}

        ec2 = ctx.aws.client("ec2")
        ec2.delete_security_group(GroupId=self.group_id)

        return {"deleted": self.group_id}