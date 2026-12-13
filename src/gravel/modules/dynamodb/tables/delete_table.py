from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.delete_table",
    description="Delete a DynamoDB table",
    tags=["dynamodb", "tables"],
)
class DeleteTable(Module):
    """Delete a DynamoDB table (all data is permanently removed).

    Parameters:
        table_name: Name of the table to delete.
    """

    table_name: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Deleting DynamoDB table '%s'", self.table_name)

        if ctx.dry_run:
            return {"would_delete": self.table_name, "dry_run": True}

        dynamodb = ctx.aws.client("dynamodb")
        dynamodb.delete_table(TableName=self.table_name)

        return {"deleted": self.table_name}