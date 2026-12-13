from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.list_tables",
    description="List all DynamoDB tables",
    tags=["dynamodb", "tables"],
)
class ListTables(Module):
    """List all DynamoDB tables in the account/region.

    Parameters:
        max_results: Maximum number of tables to return.
    """

    max_results: int = 100

    def execute(self, ctx) -> dict:
        ctx.logger.info("Listing DynamoDB tables")

        dynamodb = ctx.aws.client("dynamodb")
        response = dynamodb.list_tables()

        tables = response.get("TableNames", [])[: self.max_results]

        return {
            "tables": tables,
            "total_count": len(tables),
        }