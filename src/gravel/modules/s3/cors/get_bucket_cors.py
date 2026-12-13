from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.get_bucket_cors",
    description="Get the CORS configuration of an S3 bucket",
    tags=["s3", "cors"],
)
class GetBucketCors(Module):
    """Get the CORS configuration of an S3 bucket.

    Parameters:
        bucket: Bucket name.
    """

    bucket: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Getting CORS config for s3://%s", self.bucket)

        s3 = ctx.aws.client("s3")
        response = s3.get_bucket_cors(Bucket=self.bucket)

        rules = []
        for rule in response.get("CORSRules", []):
            rules.append(rule)

        return {
            "bucket": self.bucket,
            "cors_rules": rules,
        }