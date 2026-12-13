from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.import_key_pair",
    description="Import an existing public key into EC2",
    tags=["ec2", "key-pairs"],
)
class ImportKeyPair(Module):
    """Import a public key into EC2 as a new key pair.

    Parameters:
        key_name: Name for the imported key pair.
        public_key_material: The public key (SSH-2 format, e.g. "ssh-rsa AAAAB3NzaC1...").
    """

    key_name: str
    public_key_material: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Importing key pair '%s'", self.key_name)

        if ctx.dry_run:
            return {
                "would_import": {"key_name": self.key_name},
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        response = ec2.import_key_pair(
            KeyName=self.key_name,
            PublicKeyMaterial=self.public_key_material.encode("utf-8"),
        )

        return {
            "key_name": response["KeyName"],
            "key_fingerprint": response.get("KeyFingerprint"),
        }