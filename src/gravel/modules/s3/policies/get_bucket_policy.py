from __future__ import annotations

import json

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.get_bucket_policy",
    description="Get the policy document of an S3 bucket",
    tags=["s3", "policies"],
)
class GetBucketPolicy(Module):
    """Get the policy document of an S3 bucket.

    Parameters:
        bucket: Bucket name.
    """

    bucket: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Getting policy for s3://%s", self.bucket)

        s3 = ctx.aws.client("s3")
        response = s3.get_bucket_policy(Bucket=self.bucket)

        policy = json.loads(response["Policy"])

        return {
            "bucket": self.bucket,
            "policy": policy,
        }