from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.list_objects",
    description="List objects in an S3 bucket with optional prefix filter",
    tags=["s3", "downloading"],
)
class ListObjects(Module):
    """List objects in an S3 bucket.

    Parameters:
        bucket: Bucket name.
        prefix: Optional prefix filter (e.g. "folder/").
        delimiter: Optional delimiter (e.g. "/" for directory-like listing).
        max_results: Maximum number of objects to return.
    """

    bucket: str
    prefix: str | None = None
    delimiter: str | None = None
    max_results: int = 200

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Listing objects in s3://%s%s",
            self.bucket, f"/{self.prefix}" if self.prefix else "",
        )

        s3 = ctx.aws.client("s3")
        params: dict = {
            "Bucket": self.bucket,
            "MaxResults": min(self.max_results, 1000),
        }
        if self.prefix:
            params["Prefix"] = self.prefix
        if self.delimiter:
            params["Delimiter"] = self.delimiter

        response = s3.list_objects_v2(**params)

        objects = []
        for obj in response.get("Contents", []):
            objects.append(
                {
                    "key": obj["Key"],
                    "size_bytes": obj["Size"],
                    "last_modified": obj["LastModified"].isoformat(),
                }
            )

        prefixes = response.get("CommonPrefixes", [])
        folders = [p["Prefix"] for p in prefixes] if prefixes else []

        return {
            "objects": objects,
            "folders": folders,
            "total_count": len(objects),
            "is_truncated": response.get("IsTruncated", False),
        }