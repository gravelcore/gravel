from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.delete_key_pair",
    description="Delete an EC2 key pair",
    tags=["ec2", "key-pairs"],
)
class DeleteKeyPair(Module):
    """Delete an EC2 key pair by name.

    Parameters:
        key_name: Name of the key pair to delete.
    """

    key_name: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Deleting key pair '%s'", self.key_name)

        if ctx.dry_run:
            return {
                "would_delete": self.key_name,
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        ec2.delete_key_pair(KeyName=self.key_name)

        return {"deleted": self.key_name}