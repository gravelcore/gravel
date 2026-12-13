from __future__ import annotations

import json

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.query",
    description="Query a DynamoDB table using a key condition",
    tags=["dynamodb", "querying"],
)
class Query(Module):
    """Query a DynamoDB table by primary key with optional filters.

    Parameters:
        table_name: Name of the table.
        key_condition_expression: Key condition expression
            (e.g. "id = :val").
        expression_values_json: Expression values as JSON
            (e.g. ``{":val": {"S": "my-id"}}``).
        expression_names_json: Optional attribute names as JSON
            (e.g. ``{"#attr": "status"}``).
        filter_expression: Optional filter expression (e.g. "#attr = :val2").
        max_results: Maximum number of items to return (default: 100).
    """

    table_name: str
    key_condition_expression: str
    expression_values_json: str
    expression_names_json: str | None = None
    filter_expression: str | None = None
    max_results: int = 100

    def execute(self, ctx) -> dict:
        ctx.logger.info("Querying DynamoDB table '%s'", self.table_name)

        dynamodb = ctx.aws.client("dynamodb")

        params: dict = {
            "TableName": self.table_name,
            "KeyConditionExpression": self.key_condition_expression,
            "ExpressionAttributeValues": json.loads(self.expression_values_json),
            "Limit": min(self.max_results, 1000),
        }
        if self.expression_names_json:
            params["ExpressionAttributeNames"] = json.loads(self.expression_names_json)
        if self.filter_expression:
            params["FilterExpression"] = self.filter_expression

        response = dynamodb.query(**params)

        items = response.get("Items", [])

        return {
            "items": items,
            "total_count": len(items),
            "scored_count": response.get("ScannedCount", 0),
        }