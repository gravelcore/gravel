from __future__ import annotations

import json
import logging
from typing import Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from gravel import ExecutionResult, Gravel

# Keep noisy info/debug logs quiet while letting discovery warnings surface
logging.getLogger("gravel").setLevel(logging.WARNING)

app = typer.Typer(
    name="gravel",
    help="Gravel — A Python-native AWS operations framework.",
    rich_markup_mode="rich",
)

console = Console()


def _print_json(data: Any) -> None:
    """Print data as pretty-printed JSON to stdout."""
    print(json.dumps(data, indent=2, default=str))


@app.command(name="list")
def list_modules(
    ctx: typer.Context,
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
) -> None:
    """List all registered modules."""
    g: Gravel = ctx.obj
    modules = g.list_modules()

    if not modules:
        if json_output:
            console.print("[]")
        else:
            console.print("[yellow]No modules registered.[/yellow]")
        raise typer.Exit()

    if json_output:
        data = [
            {
                "name": name,
                "description": meta.description,
                "tags": list(meta.tags),
                "params": list(meta.params),
            }
            for name, meta in sorted(modules.items())
        ]
        _print_json(data)
        return

    table = Table(title="Available Modules")
    table.add_column("Name", style="cyan", no_wrap=True)
    table.add_column("Description", style="white")

    for name, meta in sorted(modules.items()):
        table.add_row(name, meta.description)

    console.print(table)


@app.command()
def info(
    ctx: typer.Context,
    module_name: str = typer.Argument(..., help="Dotted module name, e.g. ec2.list_instances"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
) -> None:
    """Show detailed information about a module."""
    g: Gravel = ctx.obj
    meta = g.get_module_info(module_name)

    if meta is None:
        if json_output:
            _print_json({"error": f"Module '{module_name}' not found."})
        else:
            console.print(f"[red]Module '{module_name}' not found.[/red]")
            console.print("Use [bold]gravel list[/bold] to see available modules.")
        raise typer.Exit(code=1)

    if json_output:
        _print_json({
            "name": meta.name,
            "description": meta.description,
            "tags": list(meta.tags),
            "params": list(meta.params),
        })
        return

    # Build parameters section
    params_lines = []
    for p in meta.params:
        required = "[red](required)[/red]" if p["required"] else ""
        default = f" (default: [cyan]{p['default']!r}[/cyan])" if not p["required"] else ""
        params_lines.append(
            f"  [bold]{p['name']}[/bold]: [yellow]{p['type']}[/yellow] {required}{default}"
        )
    params_text = "\n".join(params_lines) if params_lines else "  [dim]No parameters[/dim]"

    console.print(Panel(
        f"[bold]Name:[/bold] {meta.name}\n"
        f"[bold]Description:[/bold] {meta.description}\n"
        f"[bold]Tags:[/bold] {', '.join(meta.tags) if meta.tags else '—'}\n"
        f"[bold]Parameters:[/bold]\n{params_text}",
        title=f"Module: {meta.name}",
    ))


@app.command()
def run(
    ctx: typer.Context,
    module_name: str = typer.Argument(..., help="Dotted module name, e.g. ec2.list_instances"),
    param: list[str] | None = typer.Option(
        None, "--param", "-p",
        help="Parameter as key=value (can be repeated, e.g. -p state=running -p max_results=50)",
    ),
    dry_run: bool = typer.Option(False, "--dry-run", help="Simulate execution without making changes"),
    region: str | None = typer.Option(None, "--region", help="AWS region override"),
    profile: str | None = typer.Option(None, "--profile", help="AWS profile override"),
    log: bool = typer.Option(False, "--log", help="Save this execution to the local SQLite history"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
) -> None:
    """Execute a module."""
    g: Gravel = ctx.obj

    # Parse --param key=value pairs into a dict with type inference
    params: dict[str, Any] = {}
    if param:
        for p in param:
            if "=" not in p:
                if json_output:
                    _print_json({"error": f"Invalid parameter format: '{p}'. Use key=value."})
                else:
                    console.print(f"[red]Invalid parameter format: '{p}'[/red]")
                    console.print("Use [bold]--param key=value[/bold] (e.g. --param state=running)")
                raise typer.Exit(code=1)
            key, value = p.split("=", 1)
            try:
                params[key] = json.loads(value)
            except (json.JSONDecodeError, ValueError):
                params[key] = value

    if not json_output:
        console.print(f"[dim]Executing [bold]{module_name}[/bold]...[/dim]")

    result: ExecutionResult = g.execute(
        module_name,
        dry_run=dry_run,
        region=region,
        profile=profile,
        log=log,
        **params,
    )

    # ── JSON output ──────────────────────────────────────────
    if json_output:
        _print_json({
            "execution_id": result.execution_id,
            "module_name": result.module_name,
            "status": result.status,
            "data": result.data,
            "error": result.error,
            "duration_ms": result.duration_ms,
            "params": result.params,
            "dry_run": result.dry_run,
        })
        if result.status == "error":
            raise typer.Exit(code=1)
        return

    # ── Rich output ──────────────────────────────────────────
    if result.status == "error":
        console.print(f"[red]✗ {result.module_name} failed[/red]")
        console.print(f"  [red]Error:[/red] {result.error}")
        raise typer.Exit(code=1)

    console.print(f"[green]✓ {result.module_name} completed[/green]")
    console.print(f"  [dim]Execution ID:[/dim] {result.execution_id}")
    console.print(f"  [dim]Duration:[/dim] {result.duration_ms:.0f}ms")

    if result.data:
        console.print()
        console.print(Panel(
            _format_result(result.data),
            title="Result",
        ))


def _format_result(data: dict, indent: int = 0) -> str:
    """Format a result dict as indented key: value lines."""
    lines: list[str] = []
    prefix = "  " * indent
    for key, value in data.items():
        if isinstance(value, list):
            lines.append(f"{prefix}[bold]{key}:[/bold] ({len(value)} items)")
            for item in value:
                if isinstance(item, dict):
                    lines.append(f"{prefix}  - {_format_result(item, indent + 2)}")
                else:
                    lines.append(f"{prefix}  - {item}")
        elif isinstance(value, dict):
            lines.append(f"{prefix}[bold]{key}:[/bold]")
            for k, v in value.items():
                lines.append(f"{prefix}  {k}: {v}")
        else:
            lines.append(f"{prefix}[bold]{key}:[/bold] {value}")
    return "\n".join(lines)


@app.callback()
def main(
    ctx: typer.Context,
    region: str | None = typer.Option(None, "--region", help="Default AWS region"),
    profile: str | None = typer.Option(None, "--profile", help="Default AWS profile"),
    modules_path: list[str] | None = typer.Option(
        None,
        "--modules-path",
        help="Directory containing custom Gravel modules (repeatable)",
    ),
) -> None:
    """Gravel — AWS operations framework."""
    g = Gravel(region=region, profile=profile, modules_path=modules_path)
    ctx.obj = g
