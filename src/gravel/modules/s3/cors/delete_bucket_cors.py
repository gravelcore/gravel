from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.delete_bucket_cors",
    description="Delete the CORS configuration from an S3 bucket",
    tags=["s3", "cors"],
)
class DeleteBucketCors(Module):
    """Delete the CORS configuration from an S3 bucket.

    Parameters:
        bucket: Bucket name.
    """

    bucket: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Deleting CORS config for s3://%s", self.bucket)

        if ctx.dry_run:
            return {"would_delete_cors": self.bucket, "dry_run": True}

        s3 = ctx.aws.client("s3")
        s3.delete_bucket_cors(Bucket=self.bucket)

        return {"bucket": self.bucket, "cors_deleted": True}