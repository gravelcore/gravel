from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.list_multipart_uploads",
    description="List in-progress multipart uploads",
    tags=["s3", "transfer-config"],
)
class ListMultipartUploads(Module):
    """List in-progress multipart uploads in a bucket.

    Parameters:
        bucket: Bucket name.
        prefix: Optional prefix filter.
    """

    bucket: str
    prefix: str | None = None

    def execute(self, ctx) -> dict:
        ctx.logger.info("Listing multipart uploads in s3://%s", self.bucket)

        s3 = ctx.aws.client("s3")
        params: dict = {"Bucket": self.bucket}
        if self.prefix:
            params["Prefix"] = self.prefix

        response = s3.list_multipart_uploads(**params)

        uploads = []
        for upload in response.get("Uploads", []):
            uploads.append(
                {
                    "key": upload["Key"],
                    "upload_id": upload["UploadId"],
                    "initiated": upload["Initiated"].isoformat(),
                    "initiator": upload.get("Initiator", {}).get("DisplayName"),
                }
            )

        return {
            "uploads": uploads,
            "total_count": len(uploads),
        }