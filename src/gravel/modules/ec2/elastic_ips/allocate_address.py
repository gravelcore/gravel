from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.allocate_address",
    description="Allocate an Elastic IP address",
    tags=["ec2", "elastic-ips"],
)
class AllocateAddress(Module):
    """Allocate a new Elastic IP address.

    Parameters:
        domain: Domain for the IP ("vpc" or "standard", defaults to "vpc").
    """

    domain: str = "vpc"

    def execute(self, ctx) -> dict:
        ctx.logger.info("Allocating Elastic IP (domain=%s)", self.domain)

        if ctx.dry_run:
            return {"would_allocate": {"domain": self.domain}, "dry_run": True}

        ec2 = ctx.aws.client("ec2")
        response = ec2.allocate_address(Domain=self.domain)

        return {
            "public_ip": response["PublicIp"],
            "allocation_id": response.get("AllocationId"),
            "domain": response.get("Domain"),
        }