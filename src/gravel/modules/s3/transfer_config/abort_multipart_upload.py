from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.abort_multipart_upload",
    description="Abort an in-progress multipart upload",
    tags=["s3", "transfer-config"],
)
class AbortMultipartUpload(Module):
    """Abort a multipart upload.

    Parameters:
        bucket: Bucket name.
        key: Object key.
        upload_id: The upload ID to abort.
    """

    bucket: str
    key: str
    upload_id: str

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Aborting multipart upload %s for s3://%s/%s",
            self.upload_id, self.bucket, self.key,
        )

        if ctx.dry_run:
            return {
                "would_abort": {
                    "bucket": self.bucket,
                    "key": self.key,
                    "upload_id": self.upload_id,
                },
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")
        s3.abort_multipart_upload(
            Bucket=self.bucket,
            Key=self.key,
            UploadId=self.upload_id,
        )

        return {
            "aborted": True,
            "upload_id": self.upload_id,
        }