from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.complete_multipart_upload",
    description="Complete a multipart upload",
    tags=["s3", "transfer-config"],
)
class CompleteMultipartUpload(Module):
    """Complete a multipart upload, assembling all uploaded parts.

    Parameters:
        bucket: Bucket name.
        key: Object key.
        upload_id: The upload ID from ``s3.create_multipart_upload``.
        parts: A list of part info dicts with ``part_number`` and ``etag``.
            Example: [{"part_number": 1, "etag": "abc123"}, {"part_number": 2, "etag": "def456"}]
    """

    bucket: str
    key: str
    upload_id: str
    parts: list[dict]

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Completing multipart upload %s for s3://%s/%s (%d parts)",
            self.upload_id, self.bucket, self.key, len(self.parts),
        )

        if ctx.dry_run:
            return {
                "would_complete": {
                    "bucket": self.bucket,
                    "key": self.key,
                    "upload_id": self.upload_id,
                    "parts_count": len(self.parts),
                },
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")
        formatted_parts = [
            {"PartNumber": p["part_number"], "ETag": p["etag"]}
            for p in self.parts
        ]

        response = s3.complete_multipart_upload(
            Bucket=self.bucket,
            Key=self.key,
            UploadId=self.upload_id,
            MultipartUpload={"Parts": formatted_parts},
        )

        return {
            "completed": True,
            "bucket": self.bucket,
            "key": self.key,
            "etag": response.get("ETag"),
            "location": response.get("Location"),
        }