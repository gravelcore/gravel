from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.describe_instances_in_detail",
    description="Get detailed information about a specific EC2 instance",
    tags=["ec2", "instances"],
)
class DescribeInstancesInDetail(Module):
    """Retrieve full details for a single EC2 instance by ID.

    Parameters:
        instance_id: The EC2 instance ID to inspect (e.g. "i-1234567890abcdef0").
    """

    instance_id: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Inspecting instance %s", self.instance_id)

        ec2 = ctx.aws.client("ec2")
        response = ec2.describe_instances(InstanceIds=[self.instance_id])

        reservations = response.get("Reservations", [])
        if not reservations or not reservations[0].get("Instances"):
            return {"found": False, "instance_id": self.instance_id}

        instance = reservations[0]["Instances"][0]

        return {
            "found": True,
            "instance_id": instance["InstanceId"],
            "state": instance["State"]["Name"],
            "instance_type": instance.get("InstanceType"),
            "launch_time": instance["LaunchTime"].isoformat(),
            "availability_zone": instance.get("Placement", {}).get("AvailabilityZone"),
            "vpc_id": instance.get("VpcId"),
            "subnet_id": instance.get("SubnetId"),
            "public_ip": instance.get("PublicIpAddress"),
            "public_dns": instance.get("PublicDnsName"),
            "private_ip": instance.get("PrivateIpAddress"),
            "private_dns": instance.get("PrivateDnsName"),
            "security_groups": [
                {"id": sg["GroupId"], "name": sg["GroupName"]}
                for sg in instance.get("SecurityGroups", [])
            ],
            "tags": {
                t["Key"]: t["Value"] for t in instance.get("Tags", [])
            },
            "block_devices": [
                {
                    "device_name": bd["DeviceName"],
                    "volume_id": bd["Ebs"]["VolumeId"],
                    "status": bd["Ebs"]["Status"],
                }
                for bd in instance.get("BlockDeviceMappings", [])
                if "Ebs" in bd
            ],
        }