from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.delete_bucket_policy",
    description="Delete the policy document from an S3 bucket",
    tags=["s3", "policies"],
)
class DeleteBucketPolicy(Module):
    """Delete the policy document from an S3 bucket.

    Parameters:
        bucket: Bucket name.
    """

    bucket: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Deleting policy for s3://%s", self.bucket)

        if ctx.dry_run:
            return {"would_delete_policy": self.bucket, "dry_run": True}

        s3 = ctx.aws.client("s3")
        s3.delete_bucket_policy(Bucket=self.bucket)

        return {"bucket": self.bucket, "policy_deleted": True}