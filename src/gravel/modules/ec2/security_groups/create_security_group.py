from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.create_security_group",
    description="Create a new security group",
    tags=["ec2", "security-groups"],
)
class CreateSecurityGroup(Module):
    """Create a new security group.

    Parameters:
        group_name: Name for the new security group.
        description: Description for the security group.
        vpc_id: VPC ID to create the group in (optional — uses default VPC if omitted).
    """

    group_name: str
    description: str
    vpc_id: str | None = None

    def execute(self, ctx) -> dict:
        ctx.logger.info("Creating security group '%s'", self.group_name)

        if ctx.dry_run:
            return {
                "would_create": {
                    "group_name": self.group_name,
                    "description": self.description,
                    "vpc_id": self.vpc_id,
                },
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        params: dict = {
            "GroupName": self.group_name,
            "Description": self.description,
        }
        if self.vpc_id:
            params["VpcId"] = self.vpc_id

        response = ec2.create_security_group(**params)

        return {
            "group_id": response["GroupId"],
            "group_name": self.group_name,
            "vpc_id": self.vpc_id,
            "tags": response.get("Tags", []),
        }