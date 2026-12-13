from __future__ import annotations

import json

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.put_bucket_policy",
    description="Set the policy document on an S3 bucket",
    tags=["s3", "policies"],
)
class PutBucketPolicy(Module):
    """Set the policy document on an S3 bucket.

    Parameters:
        bucket: Bucket name.
        policy_json: The policy as a JSON string.
    """

    bucket: str
    policy_json: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Setting policy for s3://%s", self.bucket)

        if ctx.dry_run:
            return {
                "would_set_policy": {
                    "bucket": self.bucket,
                    "policy": json.loads(self.policy_json) if self._is_json(self.policy_json) else self.policy_json,
                },
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")
        s3.put_bucket_policy(Bucket=self.bucket, Policy=self.policy_json)

        return {
            "bucket": self.bucket,
            "policy_set": True,
        }

    def _is_json(self, s: str) -> bool:
        try:
            json.loads(s)
            return True
        except json.JSONDecodeError:
            return False