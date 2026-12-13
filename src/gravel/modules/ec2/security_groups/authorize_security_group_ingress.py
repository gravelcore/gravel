from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.authorize_security_group_ingress",
    description="Add an inbound rule to a security group",
    tags=["ec2", "security-groups"],
)
class AuthorizeSecurityGroupIngress(Module):
    """Add an inbound (ingress) rule to a security group.

    Parameters:
        group_id: The security group ID to modify.
        ip_protocol: Protocol ("tcp", "udp", "icmp", or "-1" for all).
        from_port: Start of port range (e.g. 22).
        to_port: End of port range (e.g. 22).
        cidr_ip: CIDR block to allow (e.g. "0.0.0.0/0"). Mutually exclusive with source_group_id.
        source_group_id: Source security group ID. Mutually exclusive with cidr_ip.
    """

    group_id: str
    ip_protocol: str = "tcp"
    from_port: int = 0
    to_port: int = 0
    cidr_ip: str | None = None
    source_group_id: str | None = None

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Authorizing ingress to %s: %s %d-%d",
            self.group_id, self.ip_protocol, self.from_port, self.to_port,
        )

        if ctx.dry_run:
            return {
                "would_authorize": {
                    "group_id": self.group_id,
                    "ip_protocol": self.ip_protocol,
                    "from_port": self.from_port,
                    "to_port": self.to_port,
                    "cidr_ip": self.cidr_ip,
                    "source_group_id": self.source_group_id,
                },
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        params: dict = {
            "GroupId": self.group_id,
            "IpPermissions": [
                {
                    "IpProtocol": self.ip_protocol,
                    "FromPort": self.from_port,
                    "ToPort": self.to_port,
                    "IpRanges": [{"CidrIp": self.cidr_ip}] if self.cidr_ip else [],
                    "UserIdGroupPairs": [{"GroupId": self.source_group_id}] if self.source_group_id else [],
                }
            ],
        }

        ec2.authorize_security_group_ingress(**params)

        return {
            "authorized": True,
            "group_id": self.group_id,
            "rule": {
                "ip_protocol": self.ip_protocol,
                "from_port": self.from_port,
                "to_port": self.to_port,
                "cidr_ip": self.cidr_ip,
                "source_group_id": self.source_group_id,
            },
        }