from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.create_table",
    description="Create a new DynamoDB table",
    tags=["dynamodb", "tables"],
)
class CreateTable(Module):
    """Create a new DynamoDB table.

    Parameters:
        table_name: Name of the table.
        key_schema: List of key attribute definitions. Each is a dict with
            "name" and "type" (S, N, or B). Example:
            [{"name": "id", "type": "S"}, {"name": "created_at", "type": "S"}]
        primary_key: Name of the primary key attribute (must match a key_schema entry).
        primary_key_type: Type of the primary key (S, N, or B).
        sort_key: Name of the sort key attribute (optional).
        sort_key_type: Type of the sort key (S, N, or B) — required if sort_key is set.
        read_capacity: Read capacity units (default: 5).
        write_capacity: Write capacity units (default: 5).
    """

    table_name: str
    primary_key: str
    primary_key_type: str = "S"
    sort_key: str | None = None
    sort_key_type: str | None = None
    key_schema: list[dict] | None = None
    read_capacity: int = 5
    write_capacity: int = 5

    def execute(self, ctx) -> dict:
        ctx.logger.info("Creating DynamoDB table '%s'", self.table_name)

        if ctx.dry_run:
            return {
                "would_create": {
                    "table_name": self.table_name,
                    "primary_key": self.primary_key,
                    "sort_key": self.sort_key,
                },
                "dry_run": True,
            }

        dynamodb = ctx.aws.client("dynamodb")

        # Build key schema
        if self.key_schema:
            key_schema = [
                {"AttributeName": k["name"], "KeyType": k.get("type", "S")}
                for k in self.key_schema
            ]
        else:
            key_schema = [{"AttributeName": self.primary_key, "KeyType": "HASH"}]
            if self.sort_key:
                key_schema.append({"AttributeName": self.sort_key, "KeyType": "RANGE"})

        # Build attribute definitions
        attr_defs = {}
        for ks in key_schema:
            attr_name = ks["AttributeName"]
            if attr_name not in attr_defs:
                attr_type = self.primary_key_type if attr_name == self.primary_key else (self.sort_key_type or "S")
                attr_defs[attr_name] = attr_type

        response = dynamodb.create_table(
            TableName=self.table_name,
            KeySchema=key_schema,
            AttributeDefinitions=[
                {"AttributeName": name, "AttributeType": atype}
                for name, atype in attr_defs.items()
            ],
            ProvisionedThroughput={
                "ReadCapacityUnits": self.read_capacity,
                "WriteCapacityUnits": self.write_capacity,
            },
        )

        return {
            "created": True,
            "table_name": self.table_name,
            "status": response.get("TableDescription", {}).get("TableStatus"),
        }