from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.put_bucket_cors",
    description="Set the CORS configuration on an S3 bucket",
    tags=["s3", "cors"],
)
class PutBucketCors(Module):
    """Set the CORS configuration on an S3 bucket.

    Parameters:
        bucket: Bucket name.
        allowed_origins: List of allowed origins (e.g. ["https://example.com"]).
        allowed_methods: List of allowed HTTP methods (e.g. ["GET", "HEAD"]).
        allowed_headers: List of allowed headers (e.g. ["Authorization", "Content-Type"]).
        expose_headers: List of exposed headers (optional).
        max_age_seconds: Max age in seconds for preflight (optional, default 3600).
    """

    bucket: str
    allowed_origins: list[str]
    allowed_methods: list[str]
    allowed_headers: list[str] | None = None
    expose_headers: list[str] | None = None
    max_age_seconds: int = 3600

    def execute(self, ctx) -> dict:
        ctx.logger.info("Setting CORS config for s3://%s", self.bucket)

        if ctx.dry_run:
            return {
                "would_set_cors": {
                    "bucket": self.bucket,
                    "allowed_origins": self.allowed_origins,
                    "allowed_methods": self.allowed_methods,
                },
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")
        rule: dict = {
            "AllowedOrigins": self.allowed_origins,
            "AllowedMethods": self.allowed_methods,
        }
        if self.allowed_headers:
            rule["AllowedHeaders"] = self.allowed_headers
        if self.expose_headers:
            rule["ExposeHeaders"] = self.expose_headers
        rule["MaxAgeSeconds"] = self.max_age_seconds

        s3.put_bucket_cors(
            Bucket=self.bucket,
            CORSRules={"CORSRules": [rule]},
        )

        return {
            "cors_set": True,
            "bucket": self.bucket,
            "rule": rule,
        }