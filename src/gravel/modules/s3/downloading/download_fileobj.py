from __future__ import annotations

import base64

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.download_fileobj",
    description="Download an S3 object as base64-encoded data",
    tags=["s3", "downloading"],
)
class DownloadFileobj(Module):
    """Download an S3 object and return its content as base64-encoded string.

    Parameters:
        bucket: Source bucket name.
        key: Object key to download.
    """

    bucket: str
    key: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Downloading s3://%s/%s to memory", self.bucket, self.key)

        s3 = ctx.aws.client("s3")
        response = s3.get_object(Bucket=self.bucket, Key=self.key)

        body = response["Body"].read()

        return {
            "bucket": self.bucket,
            "key": self.key,
            "size_bytes": len(body),
            "data_base64": base64.b64encode(body).decode("ascii"),
            "content_type": response.get("ContentType"),
        }