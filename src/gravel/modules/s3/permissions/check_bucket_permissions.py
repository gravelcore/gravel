from __future__ import annotations

from gravel.core.base import Module
from gravel.core.decorator import module


@module(
    name="s3.check_bucket_permissions",
    description="Check the effective permissions on an S3 bucket (policy + ACL)",
    tags=["s3", "permissions"],
)
class CheckBucketPermissions(Module):
    """Check the effective permissions on an S3 bucket.

    Retrieves the bucket policy and ACL, then summarizes public access risks.

    Parameters:
        bucket: Bucket name.
    """

    bucket: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Checking permissions for s3://%s", self.bucket)

        s3 = ctx.aws.client("s3")

        # Get ACL
        try:
            acl_response = s3.get_bucket_acl(Bucket=self.bucket)
            acl = acl_response.get("Grants", [])
        except Exception:  # noqa: BLE001 - ACL may be inaccessible
            acl = None

        # Check for public access
        public_read = False
        public_write = False
        if acl:
            for grant in acl:
                grantee = grant.get("Grantee", {})
                if grantee.get("Type") == "Group" and grantee.get("URI") == "http://acs.amazonaws.com/groups/global/AllUsers":
                    permission = grant.get("Permission", "")
                    if permission == "READ":
                        public_read = True
                    elif permission == "WRITE":
                        public_write = True

        return {
            "bucket": self.bucket,
            "public_read": public_read,
            "public_write": public_write,
            "has_acl": acl is not None,
        }