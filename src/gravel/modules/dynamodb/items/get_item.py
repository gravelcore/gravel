from __future__ import annotations

import json

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.get_item",
    description="Get an item from a DynamoDB table by its primary key",
    tags=["dynamodb", "items"],
)
class GetItem(Module):
    """Get an item from a DynamoDB table by its primary key.

    Parameters:
        table_name: Name of the table.
        key_json: The primary key as a JSON string. For a simple primary key
            use ``{"id": {"S": "value"}}``. For a composite key use
            ``{"id": {"S": "value"}, "created_at": {"S": "2024-01-01"}}``.
    """

    table_name: str
    key_json: str

    def execute(self, ctx) -> dict:
        key = json.loads(self.key_json)
        ctx.logger.info("Getting item from DynamoDB table '%s'", self.table_name)

        dynamodb = ctx.aws.client("dynamodb")
        response = dynamodb.get_item(TableName=self.table_name, Key=key)

        item = response.get("Item")

        if item is None:
            return {"found": False}

        return {
            "found": True,
            "item": item,
        }