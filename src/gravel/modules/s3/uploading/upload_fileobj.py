from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.upload_fileobj",
    description="Upload a file-like object or bytes to an S3 bucket",
    tags=["s3", "uploading"],
)
class UploadFileobj(Module):
    """Upload binary data to an S3 bucket as a new object.

    Parameters:
        bucket: Target bucket name.
        key: Object key (path) in the bucket.
        data: The raw data string or base64-encoded binary content to upload.
        content_type: MIME content type (e.g. "application/json", "image/png").
        public_read: If True, make the uploaded file publicly readable.
    """

    bucket: str
    key: str
    data: str
    content_type: str | None = None
    public_read: bool = False

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Uploading data to s3://%s/%s (%d bytes)",
            self.bucket, self.key, len(self.data),
        )

        if ctx.dry_run:
            return {
                "would_upload": {
                    "bucket": self.bucket,
                    "key": self.key,
                    "size_bytes": len(self.data),
                },
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")

        extra_args = {}
        if self.content_type:
            extra_args["ContentType"] = self.content_type
        if self.public_read:
            extra_args["ACL"] = "public-read"

        s3.put_object(
            Bucket=self.bucket,
            Key=self.key,
            Body=self.data.encode("utf-8"),
            **extra_args,
        )

        return {
            "uploaded": True,
            "bucket": self.bucket,
            "key": self.key,
            "size_bytes": len(self.data),
        }