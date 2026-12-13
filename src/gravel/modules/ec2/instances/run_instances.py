from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.run_instances",
    description="Launch one or more EC2 instances",
    tags=["ec2", "instances"],
)
class RunInstances(Module):
    """Launch new EC2 instances.

    Parameters:
        image_id: AMI ID to use (e.g. "ami-0abcdef1234567890").
        instance_type: Instance type (e.g. "t3.micro").
        min_count: Minimum number of instances to launch.
        max_count: Maximum number of instances to launch.
        key_name: Name of the key pair (optional).
        security_group_ids: List of security group IDs (optional).
        subnet_id: Subnet ID to launch into (optional).
    """

    image_id: str
    instance_type: str = "t3.micro"
    min_count: int = 1
    max_count: int = 1
    key_name: str | None = None
    security_group_ids: list[str] | None = None
    subnet_id: str | None = None

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Launching %d-%d instances of %s from AMI %s",
            self.min_count,
            self.max_count,
            self.instance_type,
            self.image_id,
        )

        if ctx.dry_run:
            return {
                "would_launch": {
                    "image_id": self.image_id,
                    "instance_type": self.instance_type,
                    "min_count": self.min_count,
                    "max_count": self.max_count,
                    "key_name": self.key_name,
                    "subnet_id": self.subnet_id,
                },
                "dry_run": True,
            }

        ec2 = ctx.aws.client("ec2")

        params: dict = {
            "ImageId": self.image_id,
            "InstanceType": self.instance_type,
            "MinCount": self.min_count,
            "MaxCount": self.max_count,
        }
        if self.key_name:
            params["KeyName"] = self.key_name
        if self.security_group_ids:
            params["SecurityGroupIds"] = self.security_group_ids
        if self.subnet_id:
            params["SubnetId"] = self.subnet_id

        response = ec2.run_instances(**params)

        instances = []
        for inst in response.get("Instances", []):
            instances.append(
                {
                    "instance_id": inst["InstanceId"],
                    "state": inst["State"]["Name"],
                    "instance_type": inst.get("InstanceType"),
                    "launch_time": inst["LaunchTime"].isoformat(),
                    "private_ip": inst.get("PrivateIpAddress"),
                }
            )

        return {"launched": instances, "count": len(instances)}