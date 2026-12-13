from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.get_bucket_acl",
    description="Get the ACL of an S3 bucket",
    tags=["s3", "permissions"],
)
class GetBucketAcl(Module):
    """Get the ACL (Access Control List) of an S3 bucket.

    Parameters:
        bucket: Bucket name.
    """

    bucket: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Getting ACL for s3://%s", self.bucket)

        s3 = ctx.aws.client("s3")
        response = s3.get_bucket_acl(Bucket=self.bucket)

        return {
            "bucket": self.bucket,
            "owner": response.get("Owner", {}).get("DisplayName"),
            "grants": [
                {
                    "permission": g.get("Permission"),
                    "grantee_type": g.get("Grantee", {}).get("Type"),
                    "grantee_uri": g.get("Grantee", {}).get("URI"),
                }
                for g in response.get("Grants", [])
            ],
        }