from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.delete_bucket",
    description="Delete an S3 bucket",
    tags=["s3", "buckets"],
)
class DeleteBucket(Module):
    """Delete an S3 bucket (must be empty first).

    Parameters:
        bucket: Name of the bucket to delete.
    """

    bucket: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Deleting bucket '%s'", self.bucket)

        if ctx.dry_run:
            return {"would_delete": self.bucket, "dry_run": True}

        s3 = ctx.aws.client("s3")
        s3.delete_bucket(Bucket=self.bucket)

        return {"deleted": self.bucket}