from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.create_multi_region_access_point",
    description="Create a Multi-Region Access Point (MRAP) for an S3 bucket",
    tags=["s3", "multi-region-access-points"],
)
class CreateMultiRegionAccessPoint(Module):
    """Create a Multi-Region Access Point for an S3 bucket (MRAP).

    Parameters:
        bucket: Bucket name.
        name: Name for the access point.
        regions: List of regions to include (e.g. ["ap-south-1", "us-east-1"]).
        public: If True, make the access point public (default: False).
    """

    bucket: str
    name: str
    regions: list[str]
    public: bool = False

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Creating MRAP '%s' for s3://%s in regions %s",
            self.name, self.bucket, ", ".join(self.regions),
        )

        if ctx.dry_run:
            return {
                "would_create": {
                    "bucket": self.bucket,
                    "name": self.name,
                    "regions": self.regions,
                    "public": self.public,
                },
                "dry_run": True,
            }

        s3 = ctx.aws.client("s3")
        response = s3.create_multi_region_access_point(
            Bucket=self.bucket,
            Name=self.name,
            RegionList=[{"Name": r} for r in self.regions],
            PublicAccessPointConfiguration={"Public": self.public},
        )

        return {
            "created": True,
            "access_point_name": self.name,
            "access_point_domain": response.get("AccessPointDomain"),
            "bucket": self.bucket,
        }