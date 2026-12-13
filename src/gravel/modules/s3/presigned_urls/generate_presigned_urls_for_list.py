from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.generate_presigned_urls_for_list",
    description="Generate presigned URLs for listing bucket objects",
    tags=["s3", "presigned-urls"],
)
class GeneratePresignedUrlsForList(Module):
    """Generate a presigned URL for listing objects in a bucket.

    Parameters:
        bucket: Bucket name.
        expiration_seconds: URL expiration in seconds (default: 3600).
        prefix: Optional prefix filter.
    """

    bucket: str
    expiration_seconds: int = 3600
    prefix: str | None = None

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Generating presigned list URL for s3://%s (expires in %ds)",
            self.bucket, self.expiration_seconds,
        )

        s3 = ctx.aws.client("s3")
        params: dict = {"Bucket": self.bucket}
        if self.prefix:
            params["Prefix"] = self.prefix

        url = s3.generate_presigned_url(
            ClientMethod="list_objects_v2",
            Params=params,
            ExpiresIn=self.expiration_seconds,
        )

        return {
            "url": url,
            "bucket": self.bucket,
            "expiration_seconds": self.expiration_seconds,
            "prefix": self.prefix,
        }