from __future__ import annotations

import json

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.put_item",
    description="Insert or replace an item in a DynamoDB table",
    tags=["dynamodb", "items"],
)
class PutItem(Module):
    """Insert or replace an item in a DynamoDB table.

    Parameters:
        table_name: Name of the table.
        item_json: The item data as a JSON string. All values must be
            JSON-serializable. The item must include the primary key.
    """

    table_name: str
    item_json: str

    def execute(self, ctx) -> dict:
        item = json.loads(self.item_json)
        ctx.logger.info("Putting item into DynamoDB table '%s'", self.table_name)

        if ctx.dry_run:
            return {
                "would_put": {"table_name": self.table_name, "item": item},
                "dry_run": True,
            }

        dynamodb = ctx.aws.client("dynamodb")
        dynamodb.put_item(TableName=self.table_name, Item=item)

        return {
            "put": True,
            "table_name": self.table_name,
        }