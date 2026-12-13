from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.configure_bucket_for_static_website",
    description="Configure an S3 bucket for static web hosting",
    tags=["s3", "static-website"],
)
class ConfigureBucketForStaticWebsite(Module):
    """Configure an S3 bucket to serve as a static website.

    Parameters:
        bucket: Bucket name.
        index_document: Index document (e.g. "index.html"). Defaults to "index.html".
        error_document: Error document (e.g. "error.html"). Defaults to "error.html".
        make_public: If True, also applies a bucket policy for public read access.
    """

    bucket: str
    index_document: str = "index.html"
    error_document: str = "error.html"
    make_public: bool = False

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Configuring s3://%s as static website (index=%s, error=%s)",
            self.bucket, self.index_document, self.error_document,
        )

        if ctx.dry_run:
            return {
                "would_configure": {
                    "bucket": self.bucket,
                    "index_document": self.index_document,
                    "error_document": self.error_document,
                    "make_public": self.make_public,
                },
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")

        # Enable static web hosting
        s3.put_bucket_website(
            Bucket=self.bucket,
            WebsiteConfiguration={
                "IndexDocument": {"Suffix": self.index_document},
                "ErrorDocument": {"Key": self.error_document},
            },
        )

        actions_taken = ["static_website_enabled"]

        # Optional: make bucket public
        if self.make_public:
            policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": "*",
                        "Action": "s3:GetObject",
                        "Resource": f"urn:ads:are:s3:::::{self.bucket}/*",
                    }
                ],
            }
            import json
            s3.put_bucket_policy(Bucket=self.bucket, Policy=json.dumps(policy))
            actions_taken.append("public_read_policy_applied")

        return {
            "configured": True,
            "bucket": self.bucket,
            "website_endpoint": f"{self.bucket}.s3-website.{ctx.aws._session.region_name}.amazonaws.com",
            "actions_taken": actions_taken,
        }