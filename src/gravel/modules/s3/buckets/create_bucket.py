from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.create_bucket",
    description="Create a new S3 bucket",
    tags=["s3", "buckets"],
)
class CreateBucket(Module):
    """Create a new S3 bucket.

    Parameters:
        bucket: Name of the bucket to create.
        region: AWS region for the bucket (e.g. "ap-south-1"). Defaults to session region.
        object_ownership: Object ownership rule ("BucketOwnerPreferred", "ObjectWriter", "ObjectOwner").
    """

    bucket: str
    region: str | None = None
    object_ownership: str = "BucketOwnerPreferred"

    def execute(self, ctx) -> dict:
        ctx.logger.info("Creating bucket '%s'", self.bucket)

        if ctx.dry_run:
            return {"would_create": self.bucket, "dry_run": True}

        s3 = ctx.aws.client("s3")
        params: dict = {
            "Bucket": self.bucket,
            "ObjectOwnership": self.object_ownership,
            "CreateBucketConfiguration": {
                "LocationConstraint": {"Name": self.region or ctx.aws._session.region_name}
            },
        }

        s3.create_bucket(**params)

        return {
            "bucket": self.bucket,
            "region": self.region or ctx.aws._session.region_name,
            "created": True,
        }