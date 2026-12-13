from __future__ import annotations

from gravel.core._base import Module
from gravel.core._decorator import module


@module(
    name="dynamodb.update_table",
    description="Update DynamoDB table settings (throughput, etc.)",
    tags=["dynamodb", "tables"],
)
class UpdateTable(Module):
    """Update a DynamoDB table's settings.

    Parameters:
        table_name: Name of the table.
        read_capacity: New read capacity units.
        write_capacity: New write capacity units.
    """

    table_name: str
    read_capacity: int = 5
    write_capacity: int = 5

    def execute(self, ctx) -> dict:
        ctx.logger.info(
            "Updating DynamoDB table '%s' (read=%d, write=%d)",
            self.table_name, self.read_capacity, self.write_capacity,
        )

        if ctx.dry_run:
            return {
                "would_update": {
                    "table_name": self.table_name,
                    "read_capacity": self.read_capacity,
                    "write_capacity": self.write_capacity,
                },
                "dry_run": True,
            }

        dynamodb = ctx.aws.client("dynamodb")
        dynamodb.update_table(
            TableName=self.table_name,
            ProvisionedThroughput={
                "ReadCapacityUnits": self.read_capacity,
                "WriteCapacityUnits": self.write_capacity,
            },
        )

        return {"updated": self.table_name}