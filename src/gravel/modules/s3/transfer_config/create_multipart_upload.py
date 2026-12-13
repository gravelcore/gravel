from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.create_multipart_upload",
    description="Initiate a multipart upload for an S3 object",
    tags=["s3", "transfer-config"],
)
class CreateMultipartUpload(Module):
    """Initiate a multipart upload for an S3 object.

    Parameters:
        bucket: Bucket name.
        key: Object key.
        content_type: MIME content type (optional).
    """

    bucket: str
    key: str
    content_type: str | None = None

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Creating multipart upload for s3://%s/%s", self.bucket, self.key,
        )

        if ctx.dry_run:
            return {
                "would_create": {
                    "bucket": self.bucket,
                    "key": self.key,
                },
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")
        params: dict = {"Bucket": self.bucket, "Key": self.key}
        if self.content_type:
            params["ContentType"] = self.content_type

        response = s3.create_multipart_upload(**params)

        return {
            "upload_id": response["UploadId"],
            "bucket": self.bucket,
            "key": self.key,
        }