from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.authorize_security_group_egress",
    description="Add an outbound rule to a security group",
    tags=["ec2", "security-groups"],
)
class AuthorizeSecurityGroupEgress(Module):
    """Add an outbound (egress) rule to a security group.

    Parameters:
        group_id: The security group ID to modify.
        ip_protocol: Protocol ("tcp", "udp", "icmp", or "-1" for all).
        from_port: Start of port range (e.g. 443).
        to_port: End of port range (e.g. 443).
        cidr_ip: CIDR block to allow (e.g. "0.0.0.0/0").
    """

    group_id: str
    ip_protocol: str = "tcp"
    from_port: int = 0
    to_port: int = 0
    cidr_ip: str = "0.0.0.0/0"

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Authorizing egress from %s: %s %d-%d to %s",
            self.group_id, self.ip_protocol, self.from_port, self.to_port, self.cidr_ip,
        )

        if ctx.dry_run:
            return {
                "would_authorize": {
                    "group_id": self.group_id,
                    "ip_protocol": self.ip_protocol,
                    "from_port": self.from_port,
                    "to_port": self.to_port,
                    "cidr_ip": self.cidr_ip,
                },
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        ec2.authorize_security_group_egress(
            GroupId=self.group_id,
            IpPermissions=[
                {
                    "IpProtocol": self.ip_protocol,
                    "FromPort": self.from_port,
                    "ToPort": self.to_port,
                    "IpRanges": [{"CidrIp": self.cidr_ip}],
                }
            ],
        )

        return {
            "authorized": True,
            "group_id": self.group_id,
            "rule": {
                "ip_protocol": self.ip_protocol,
                "from_port": self.from_port,
                "to_port": self.to_port,
                "cidr_ip": self.cidr_ip,
            },
        }