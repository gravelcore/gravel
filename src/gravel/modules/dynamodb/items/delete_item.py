from __future__ import annotations

import json

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.delete_item",
    description="Delete an item from a DynamoDB table",
    tags=["dynamodb", "items"],
)
class DeleteItem(Module):
    """Delete an item from a DynamoDB table by its primary key.

    Parameters:
        table_name: Name of the table.
        key_json: The primary key as a JSON string. For a simple primary key
            use ``{"id": {"S": "value"}}``.
    """

    table_name: str
    key_json: str

    def execute(self, ctx) -> dict:
        key = json.loads(self.key_json)
        ctx.logger.info("Deleting item from DynamoDB table '%s'", self.table_name)

        if ctx.dry_run:
            return {
                "would_delete": {"table_name": self.table_name, "key": key},
                "dry_run": True,
            }

        dynamodb = ctx.aws.client("dynamodb")
        dynamodb.delete_item(TableName=self.table_name, Key=key)

        return {
            "deleted": True,
            "table_name": self.table_name,
        }