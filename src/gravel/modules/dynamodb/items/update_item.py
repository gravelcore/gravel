from __future__ import annotations

import json

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.update_item",
    description="Update attributes of an existing DynamoDB item",
    tags=["dynamodb", "items"],
)
class UpdateItem(Module):
    """Update attributes of an existing DynamoDB item.

    Parameters:
        table_name: Name of the table.
        key_json: Primary key as JSON (e.g. ``{"id": {"S": "value"}}``).
        update_expression: Update expression (e.g. "SET #attr = :val").
        expression_attributes: Optional expression attribute names as JSON
            (e.g. ``{"#attr": "status"}``).
        expression_values: Optional expression values as JSON
            (e.g. ``{":val": {"S": "active"}}``).
    """

    table_name: str
    key_json: str
    update_expression: str
    expression_attributes: str | None = None
    expression_values: str | None = None

    def execute(self, ctx) -> dict:
        key = json.loads(self.key_json)
        ctx.logger.info("Updating item in DynamoDB table '%s'", self.table_name)

        if ctx.dry_run:
            return {
                "would_update": {
                    "table_name": self.table_name,
                    "key": key,
                    "update_expression": self.update_expression,
                },
                "dry_run": True,
            }

        dynamodb = ctx.aws.client("dynamodb")
        params: dict = {
            "TableName": self.table_name,
            "Key": key,
            "UpdateExpression": self.update_expression,
        }
        if self.expression_attributes:
            params["ExpressionAttributeNames"] = json.loads(self.expression_attributes)
        if self.expression_values:
            params["ExpressionAttributeValues"] = json.loads(self.expression_values)

        dynamodb.update_item(**params)

        return {
            "updated": True,
            "table_name": self.table_name,
        }