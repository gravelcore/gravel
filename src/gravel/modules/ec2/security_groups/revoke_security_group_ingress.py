from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.revoke_security_group_ingress",
    description="Remove an inbound rule from a security group",
    tags=["ec2", "security-groups"],
)
class RevokeSecurityGroupIngress(Module):
    """Remove an inbound (ingress) rule from a security group.

    Parameters:
        group_id: The security group ID to modify.
        ip_protocol: Protocol ("tcp", "udp", "icmp", or "-1" for all).
        from_port: Start of port range (e.g. 22).
        to_port: End of port range (e.g. 22).
        cidr_ip: CIDR block to remove (e.g. "0.0.0.0/0").
    """

    group_id: str
    ip_protocol: str = "tcp"
    from_port: int = 0
    to_port: int = 0
    cidr_ip: str = "0.0.0.0/0"

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Revoking ingress from %s: %s %d-%d from %s",
            self.group_id, self.ip_protocol, self.from_port, self.to_port, self.cidr_ip,
        )

        if ctx.dry_run:
            return {
                "would_revoke": {
                    "group_id": self.group_id,
                    "ip_protocol": self.ip_protocol,
                    "from_port": self.from_port,
                    "to_port": self.to_port,
                    "cidr_ip": self.cidr_ip,
                },
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")
        ec2.revoke_security_group_ingress(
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
            "revoked": True,
            "group_id": self.group_id,
            "rule": {
                "ip_protocol": self.ip_protocol,
                "from_port": self.from_port,
                "to_port": self.to_port,
                "cidr_ip": self.cidr_ip,
            },
        }