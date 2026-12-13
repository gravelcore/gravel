from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.generate_presigned_url",
    description="Generate a presigned URL for S3 object access",
    tags=["s3", "presigned-urls"],
)
class GeneratePresignedUrl(Module):
    """Generate a presigned URL for an S3 object.

    Parameters:
        bucket: Bucket name.
        key: Object key.
        method: HTTP method ("get", "put", "delete", "head"). Defaults to "get".
        expiration_seconds: URL expiration in seconds (default: 3600 = 1 hour).
    """

    bucket: str
    key: str
    method: str = "get"
    expiration_seconds: int = 3600

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Generating presigned %s URL for s3://%s/%s (expires in %ds)",
            self.method.upper(), self.bucket, self.key, self.expiration_seconds,
        )

        method_map = {
            "get": "get_object",
            "put": "put_object",
            "delete": "delete_object",
            "head": "head_object",
        }

        s3 = ctx.aws.client("s3")
        url = s3.generate_presigned_url(
            ClientMethod=method_map[self.method],
            Params={"Bucket": self.bucket, "Key": self.key},
            ExpiresIn=self.expiration_seconds,
        )

        return {
            "url": url,
            "method": self.method.upper(),
            "bucket": self.bucket,
            "key": self.key,
            "expiration_seconds": self.expiration_seconds,
        }