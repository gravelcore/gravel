from __future__ import annotations

import base64

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.get_object",
    description="Get an S3 object's metadata and content",
    tags=["s3", "downloading"],
)
class GetObject(Module):
    """Get metadata and content of an S3 object.

    Parameters:
        bucket: Bucket name.
        key: Object key.
        range_start: Optional byte range start.
        range_end: Optional byte range end.
    """

    bucket: str
    key: str
    range_start: int | None = None
    range_end: int | None = None

    def execute(self, ctx) -> dict:
        ctx.logger.info("Getting s3://%s/%s", self.bucket, self.key)

        s3 = ctx.aws.client("s3")
        params: dict = {"Bucket": self.bucket, "Key": self.key}
        if self.range_start is not None and self.range_end is not None:
            params["Range"] = f"bytes={self.range_start}-{self.range_end}"

        response = s3.get_object(**params)
        body = response["Body"].read()

        return {
            "bucket": self.bucket,
            "key": self.key,
            "size_bytes": response.get("ContentLength") or len(body),
            "content_type": response.get("ContentType"),
            "etag": response.get("ETag"),
            "last_modified": response.get("LastModified").isoformat() if response.get("LastModified") else None,
            "data_base64": base64.b64encode(body).decode("ascii"),
            "metadata": response.get("Metadata", {}),
        }