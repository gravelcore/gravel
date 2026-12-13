from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.list_buckets",
    description="List all S3 buckets in the account",
    tags=["s3", "buckets"],
)
class ListBuckets(Module):
    """List all S3 buckets in the account/region.

    Parameters:
        max_results: Maximum number of buckets to return.
    """

    max_results: int = 100

    def execute(self, ctx) -> dict:
        ctx.logger.info("Listing S3 buckets")

        s3 = ctx.aws.client("s3")
        response = s3.list_buckets()

        buckets = []
        for bucket in response.get("Buckets", [])[: self.max_results]:
            buckets.append(
                {
                    "name": bucket["Name"],
                    "create_time": bucket["CreationDate"].isoformat(),
                }
            )

        return {
            "buckets": buckets,
            "total_count": len(buckets),
            "owner": {
                "id": response.get("Owner", {}).get("ID"),
                "display_name": response.get("Owner", {}).get("DisplayName"),
            },
        }