"""memory/query.py — CLI to query the SDR memory database."""

import typer
from rich.console import Console
from rich.table import Table
from db import get_all_leads, init_db

app = typer.Typer()
console = Console()


@app.command()
def show(status: str = typer.Option(None, help="Filter by status: sent, replied, skipped, pending")):
    """Display leads from the SDR memory database."""
    init_db()
    leads = get_all_leads(status=status)

    if not leads:
        console.print(f"[yellow]No leads found{' with status: ' + status if status else ''}.[/yellow]")
        return

    table = Table(title=f"SDR Memory — {len(leads)} record(s)")
    table.add_column("ID", style="dim")
    table.add_column("Company")
    table.add_column("Contact")
    table.add_column("Role")
    table.add_column("Status", style="bold")
    table.add_column("Subject")
    table.add_column("Sent at")

    for lead in leads:
        status_color = {
            "sent": "green",
            "replied": "cyan",
            "skipped": "yellow",
            "pending": "dim",
        }.get(lead["status"], "white")

        table.add_row(
            str(lead["id"]),
            lead["company"] or "-",
            lead["contact_name"] or "-",
            lead["contact_role"] or "-",
            f"[{status_color}]{lead['status']}[/{status_color}]",
            (lead["subject"] or "-")[:50],
            (lead["sent_at"] or "-")[:16],
        )

    console.print(table)


if __name__ == "__main__":
    app()
