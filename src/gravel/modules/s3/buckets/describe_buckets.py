from __future__ import annotations

from gravel.core.base import Module
from gravel.core.decorator import module


@module(
    name="s3.describe_buckets",
    description="Get detailed information about one or more S3 buckets",
    tags=["s3", "buckets"],
)
class DescribeBuckets(Module):
    """Get detailed information about S3 buckets.

    Parameters:
        buckets: Specific bucket names to describe (optional — describes all if omitted).
        include_stats: If True, include approximate bucket stats (size, object count).
    """

    buckets: list[str] | None = None
    include_stats: bool = False

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing S3 buckets")

        s3 = ctx.aws.client("s3")

        if self.buckets:
            names = self.buckets
        else:
            response = s3.list_buckets()
            names = [b["Name"] for b in response.get("Buckets", [])]

        details = []
        for name in names:
            try:
                info = {"name": name}
                head = s3.head_bucket(Bucket=name)
                info["region"] = head.get("BucketRegion", "")
                if self.include_stats:
                    try:
                        stats = self._get_bucket_stats(s3, name)
                        info.update(stats)
                    except Exception:  # noqa: BLE001, S110 - stats are optional
                        pass
                details.append(info)
            except Exception:  # noqa: BLE001 - report inaccessible buckets
                details.append({"name": name, "error": "Unable to access"})

        return {"buckets": details, "total_count": len(details)}

    def _get_bucket_stats(self, s3, name: str) -> dict:
        count = 0
        total_size = 0
        for page in s3.get_paginator("list_objects_v2").paginate(Bucket=name):
            for obj in page.get("Contents", []):
                count += 1
                total_size += obj.get("Size", 0)
        return {"approximate_object_count": count, "approximate_total_size_bytes": total_size}