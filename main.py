"""main.py — SDR Agent CLI entry point."""

import csv
import os
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console

load_dotenv()

from graph import build_graph

app = typer.Typer(help="SDR Agent — AI-powered sales outreach.")
console = Console()


def run_single(
    company: str,
    name: str,
    role: str,
    email: str,
    website: Optional[str] = None,
):
    graph = build_graph()
    initial_state = {
        "company": company,
        "contact_name": name,
        "contact_role": role,
        "contact_email": email,
        "website_url": website,
        "lead_profile": None,
        "email_draft": None,
        "review_decision": None,
        "final_status": None,
        "regenerate_count": 0,
        "regenerate_count": 0,
    }
    graph.invoke(initial_state)


@app.command()
def single(
    company: str = typer.Option(..., help="Company name"),
    name: str = typer.Option(..., help="Contact full name"),
    role: str = typer.Option(..., help="Contact job title"),
    email: str = typer.Option(..., help="Contact email address"),
    website: Optional[str] = typer.Option(None, help="Company website URL"),
):
    """Run the SDR agent for a single lead."""
    console.print(f"\n[bold cyan]SDR Agent[/bold cyan] — starting for [bold]{name}[/bold] @ {company}\n")
    run_single(company, name, role, email, website)


@app.command()
def batch(
    csv_file: Path = typer.Argument(..., help="CSV file with leads"),
):
    """
    Run the SDR agent for a batch of leads from a CSV file.

    CSV format:
        company,name,role,email,website
    """
    if not csv_file.exists():
        console.print(f"[red]File not found: {csv_file}[/red]")
        raise typer.Exit(1)

    with open(csv_file, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        leads = list(reader)

    console.print(f"\n[bold cyan]SDR Agent[/bold cyan] — batch mode, {len(leads)} lead(s)\n")

    for i, lead in enumerate(leads, 1):
        console.rule(f"Lead {i}/{len(leads)}")
        run_single(
            company=lead.get("company", ""),
            name=lead.get("name", ""),
            role=lead.get("role", ""),
            email=lead.get("email", ""),
            website=lead.get("website") or None,
        )

    console.print("\n[bold green]✅ Batch complete.[/bold green]")


if __name__ == "__main__":
    app()
