from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.describe_addresses",
    description="Describe Elastic IP addresses",
    tags=["ec2", "elastic-ips"],
)
class DescribeAddresses(Module):
    """List Elastic IP addresses, optionally filtered.

    Parameters:
        allocation_ids: Specific allocation IDs to describe (optional).
        public_ips: Specific public IPs to describe (optional).
    """

    allocation_ids: list[str] | None = None
    public_ips: list[str] | None = None

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing Elastic IP addresses")

        ec2 = ctx.aws.client("ec2")
        params: dict = {}
        if self.allocation_ids:
            params["AllocationIds"] = self.allocation_ids
        if self.public_ips:
            params["PublicIps"] = self.public_ips

        response = ec2.describe_addresses(**params)

        addresses = []
        for addr in response.get("Addresses", []):
            addresses.append(
                {
                    "public_ip": addr.get("PublicIp"),
                    "allocation_id": addr.get("AllocationId"),
                    "association_id": addr.get("AssociationId"),
                    "instance_id": addr.get("InstanceId"),
                    "private_ip_address": addr.get("PrivateIpAddress"),
                    "domain": addr.get("Domain"),
                    "tags": {
                        t["Key"]: t["Value"] for t in addr.get("Tags", [])
                    },
                }
            )

        return {
            "addresses": addresses,
            "total_count": len(addresses),
        }