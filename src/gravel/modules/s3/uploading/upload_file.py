from __future__ import annotations

import os

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.upload_file",
    description="Upload a file to an S3 bucket",
    tags=["s3", "uploading"],
)
class UploadFile(Module):
    """Upload a local file to an S3 bucket.

    Parameters:
        bucket: Target bucket name.
        key: Object key (path) in the bucket, e.g. "folder/file.txt".
        file_path: Local file path to upload.
        content_type: MIME content type (optional — inferred from file extension).
        public_read: If True, make the uploaded file publicly readable.
    """

    bucket: str
    key: str
    file_path: str
    content_type: str | None = None
    public_read: bool = False

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Uploading '%s' to s3://%s/%s",
            self.file_path, self.bucket, self.key,
        )

        if ctx.dry_run:
            return {
                "would_upload": {
                    "bucket": self.bucket,
                    "key": self.key,
                    "file_path": self.file_path,
                    "size_bytes": os.path.getsize(self.file_path) if os.path.exists(self.file_path) else None,
                },
                "dry_run": True,
            }

        if not os.path.exists(self.file_path):
            return {"uploaded": False, "error": f"File not found: {self.file_path}"}

        s3 = ctx.aws.client("s3")
        upload_kwargs: dict = {
            "Bucket": self.bucket,
            "Key": self.key,
            "Filepath": self.file_path,
        }
        if self.content_type:
            upload_kwargs["ContentType"] = self.content_type
        if self.public_read:
            upload_kwargs["ACL"] = "public-read"

        s3.upload_file(**upload_kwargs)

        return {
            "uploaded": True,
            "bucket": self.bucket,
            "key": self.key,
            "file_path": self.file_path,
            "public_read": self.public_read,
        }