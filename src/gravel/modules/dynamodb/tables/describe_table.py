from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.describe_table",
    description="Get detailed information about a DynamoDB table",
    tags=["dynamodb", "tables"],
)
class DescribeTable(Module):
    """Get detailed information about a DynamoDB table.

    Parameters:
        table_name: Name of the table.
    """

    table_name: str

    def execute(self, ctx) -> dict:
        ctx.logger.info("Describing DynamoDB table '%s'", self.table_name)

        dynamodb = ctx.aws.client("dynamodb")
        response = dynamodb.describe_table(TableName=self.table_name)

        table = response.get("Table", {})

        return {
            "table_name": table.get("TableName"),
            "status": table.get("TableStatus"),
            "item_count": table.get("ItemCount"),
            "size_bytes": table.get("TableSizeInBytes"),
            "create_time": table.get("CreationDateTime").isoformat() if table.get("CreationDateTime") else None,
            "key_schema": [
                {"name": k["AttributeName"], "type": k["KeyType"]}
                for k in table.get("KeySchema", [])
            ],
        }