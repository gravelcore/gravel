from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.download_file",
    description="Download a file from S3 to a local path",
    tags=["s3", "downloading"],
)
class DownloadFile(Module):
    """Download an S3 object to a local file.

    Parameters:
        bucket: Source bucket name.
        key: Object key to download.
        file_path: Local destination file path.
    """

    bucket: str
    key: str
    file_path: str

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Downloading s3://%s/%s to '%s'",
            self.bucket, self.key, self.file_path,
        )

        if ctx.dry_run:
            return {
                "would_download": {
                    "bucket": self.bucket,
                    "key": self.key,
                    "file_path": self.file_path,
                },
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")
        s3.download_file(Bucket=self.bucket, Key=self.key, Filepath=self.file_path)

        return {
            "downloaded": True,
            "bucket": self.bucket,
            "key": self.key,
            "file_path": self.file_path,
        }