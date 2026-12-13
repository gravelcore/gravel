from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.upload_part",
    description="Upload a single part in a multipart upload",
    tags=["s3", "uploading"],
)
class UploadPart(Module):
    """Upload a part in an existing multipart upload.

    Parameters:
        bucket: Target bucket name.
        key: Object key.
        upload_id: The upload ID from ``s3.create_multipart_upload``.
        part_number: Part number (1-based).
        data: The raw data to upload for this part.
    """

    bucket: str
    key: str
    upload_id: str
    part_number: int
    data: str

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Uploading part %d for s3://%s/%s (upload %s)",
            self.part_number, self.bucket, self.key, self.upload_id,
        )

        if ctx.dry_run:
            return {
                "would_upload_part": {
                    "bucket": self.bucket,
                    "key": self.key,
                    "upload_id": self.upload_id,
                    "part_number": self.part_number,
                },
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")
        response = s3.upload_part(
            Bucket=self.bucket,
            Key=self.key,
            UploadId=self.upload_id,
            PartNumber=self.part_number,
            Body=self.data.encode("utf-8"),
        )

        return {
            "uploaded": True,
            "part_number": self.part_number,
            "etag": response.get("ETag"),
        }