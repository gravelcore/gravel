from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="ec2.describe_instance_types",
    description="List available EC2 instance types",
    tags=["ec2", "instances"],
)
class DescribeInstanceTypes(Module):
    """List available EC2 instance types, optionally filtered.

    Parameters:
        max_results: Maximum number of instance types to return.
    """

    max_results: int = 50

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing instance types, max_results=%d", self.max_results)

        ec2 = ctx.aws.client("ec2")
        response = ec2.describe_instance_types(MaxResults=min(self.max_results, 100))

        types = []
        for it in response.get("InstanceTypes", []):
            types.append(
                {
                    "instance_type": it["InstanceType"],
                    "vcpu": it.get("VCpuInfo", {}).get("DefaultVCpus"),
                    "memory_mb": it.get("MemoryInfo", {}).get("SizeInMiB"),
                    "architecture": it.get("ProcessorInfo", {}).get("SupportedArchitectures", []),
                    "current_generation": it.get("CurrentGeneration", False),
                    "network_performance": it.get("NetworkInfo", {}).get("NetworkPerformance"),
                }
            )

        return {
            "instance_types": types,
            "total_count": len(types),
        }