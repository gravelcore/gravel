from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.scan",
    description="Scan a DynamoDB table (read all items)",
    tags=["dynamodb", "querying"],
)
class Scan(Module):
    """Scan a DynamoDB table (read all items, no filter).

    Parameters:
        table_name: Name of the table.
        max_results: Maximum number of items to return (default: 100).
    """

    table_name: str
    max_results: int = 100

    def execute(self, ctx) -> dict:
        ctx.logger.info("Scanning DynamoDB table '%s'", self.table_name)

        dynamodb = ctx.aws.client("dynamodb")
        response = dynamodb.scan(
            TableName=self.table_name,
            Limit=min(self.max_results, 1000),
        )

        items = response.get("Items", [])

        return {
            "items": items,
            "total_count": len(items),
            "scored_count": response.get("ScannedCount", 0),
        }