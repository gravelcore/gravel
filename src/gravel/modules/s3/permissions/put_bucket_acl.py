from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.put_bucket_acl",
    description="Set the ACL on an S3 bucket",
    tags=["s3", "permissions"],
)
class PutBucketAcl(Module):
    """Set the ACL on an S3 bucket.

    Parameters:
        bucket: Bucket name.
        acl: The ACL to apply ("private", "public-read", "public-read-write", "authenticated-read").
    """

    bucket: str
    acl: str = "private"

    def execute(self, ctx) -> dict:
        ctx.logger.info("Setting ACL '%s' for s3://%s", self.acl, self.bucket)

        if ctx.dry_run:
            return {"would_set_acl": {"bucket": self.bucket, "acl": self.acl}, "dry_run": True}

        s3 = ctx.aws.client("s3")
        s3.put_bucket_acl(Bucket=self.bucket, ACL=self.acl)

        return {
            "bucket": self.bucket,
            "acl": self.acl,
            "acl_set": True,
        }