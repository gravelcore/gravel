from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.create_key_pair",
    description="Create a new EC2 key pair",
    tags=["ec2", "key-pairs"],
)
class CreateKeyPair(Module):
    """Create a new EC2 key pair.

    Parameters:
        key_name: Name for the new key pair.
        key_type: Key type ("rsa" or "ed25519", defaults to "rsa").
    """

    key_name: str
    key_type: str = "rsa"

    def execute(self, ctx) -> dict:
        ctx.logger.info("Creating key pair '%s' (type=%s)", self.key_name, self.key_type)

        if ctx.dry_run:
            return {
                "would_create": {"key_name": self.key_name, "key_type": self.key_type},
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        response = ec2.create_key_pair(KeyName=self.key_name, KeyType=self.key_type)

        return {
            "key_name": response["KeyName"],
            "key_type": response.get("KeyType"),
            "key_fingerprint": response.get("KeyFingerprint"),
            "key_material": response.get("KeyMaterial"),
            "warning": "Save the key_material now — it cannot be retrieved later.",
        }