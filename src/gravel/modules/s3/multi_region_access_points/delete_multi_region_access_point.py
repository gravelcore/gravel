from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="s3.delete_multi_region_access_point",
    description="Delete a Multi-Region Access Point",
    tags=["s3", "multi-region-access-points"],
)
class DeleteMultiRegionAccessPoint(Module):
    """Delete a Multi-Region Access Point by name.

    Parameters:
        name: Name of the access point to delete.
    """

    name: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Deleting MRAP '%s'", self.name)

        if ctx.dry_run:
            return {"would_delete": self.name, "dry_run": True}

        s3 = ctx.aws.client("s3")
        s3.delete_multi_region_access_point(Name=self.name)

        return {"deleted": self.name}