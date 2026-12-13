from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.describe_key_pairs",
    description="Describe available EC2 key pairs",
    tags=["ec2", "key-pairs"],
)
class DescribeKeyPairs(Module):
    """List EC2 key pairs, optionally filtered by name.

    Parameters:
        key_names: Specific key pair names to describe (optional — describes all if omitted).
    """

    key_names: list[str] | None = None

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing key pairs")

        ec2 = ctx.aws.client("ec2")
        params: dict = {}
        if self.key_names:
            params["KeyNames"] = self.key_names

        response = ec2.describe_key_pairs(**params)

        key_pairs = []
        for kp in response.get("KeyPairs", []):
            key_pairs.append(
                {
                    "key_name": kp["KeyName"],
                    "key_type": kp.get("KeyType"),
                    "key_fingerprint": kp.get("KeyFingerprint"),
                    "create_time": kp.get("CreateTime").isoformat() if kp.get("CreateTime") else None,
                }
            )

        return {
            "key_pairs": key_pairs,
            "total_count": len(key_pairs),
        }