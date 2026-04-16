"""graph.py — LangGraph orchestration for the SDR Agent pipeline."""

import json
from typing import TypedDict, Optional, Literal

from langgraph.graph import StateGraph, END
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

from agents.lead_profiler import profile_lead
from agents.email_writer import write_email
from tools.sender import send_email
from memory.db import init_db, upsert_lead, already_contacted

console = Console()


class SDRState(TypedDict):
    company: str
    contact_name: str
    contact_role: str
    contact_email: str
    website_url: Optional[str]
    lead_profile: Optional[dict]
    email_draft: Optional[dict]
    review_decision: Optional[Literal["send", "regenerate", "skip"]]
    regenerate_count: int
    final_status: Optional[str]


def node_check_memory(state: SDRState) -> SDRState:
    if already_contacted(state["contact_email"]):
        console.print(f"[yellow]⚠ Skipping {state['contact_email']} — already sent.[/yellow]")
        return {**state, "final_status": "already_sent"}
    return state


def node_profile_lead(state: SDRState) -> SDRState:
    console.print(f"\n[bold]🔍 Profiling lead:[/bold] {state['company']} / {state['contact_name']}")
    profile = profile_lead(
        company=state["company"],
        contact_name=state["contact_name"],
        contact_role=state["contact_role"],
        website_url=state.get("website_url"),
    )
    console.print(f"  [dim]Hook:[/dim] {profile.get('personalisation_hook', '—')}")
    return {**state, "lead_profile": profile}


def node_write_email(state: SDRState) -> SDRState:
    attempt = state.get("regenerate_count", 0)
    label = f"[dim](attempt {attempt + 1})[/dim]" if attempt > 0 else ""
    console.print(f"[bold]✍  Writing email...[/bold] {label}")
    draft = write_email(state["lead_profile"], attempt=attempt)
    return {**state, "email_draft": draft}


def node_review_gate(state: SDRState) -> SDRState:
    draft = state["email_draft"]
    subject = draft.get("subject", "") if isinstance(draft, dict) else ""
    body = draft.get("body", str(draft)) if isinstance(draft, dict) else str(draft)

    console.print(Panel(
        f"[bold]To:[/bold] {state['contact_name']} <{state['contact_email']}>\n"
        f"[bold]Subject:[/bold] {subject}\n\n"
        f"{body}",
        title="📧 Email draft",
        border_style="blue",
    ))

    choice = Prompt.ask(
        "\n[bold]Decision[/bold]",
        choices=["send", "regenerate", "skip"],
        default="send",
    )

    count = state.get("regenerate_count", 0)
    new_count = count + 1 if choice == "regenerate" else count
    console.print(f"[dim]regenerate_count: {count} → {new_count}[/dim]")
    return {**state, "review_decision": choice, "regenerate_count": new_count}


def node_send_email(state: SDRState) -> SDRState:
    draft = state["email_draft"]
    try:
        send_email(
            to_address=state["contact_email"],
            subject=draft["subject"],
            body=draft["body"],
        )
        upsert_lead(
            company=state["company"],
            contact_name=state["contact_name"],
            contact_email=state["contact_email"],
            contact_role=state["contact_role"],
            status="sent",
            subject=draft["subject"],
            email_body=draft["body"],
            lead_profile_json=json.dumps(state["lead_profile"]),
        )
        console.print(f"[green]✅ Email sent to {state['contact_email']}[/green]")
        return {**state, "final_status": "sent"}
    except Exception as e:
        console.print(f"[red]❌ Failed to send: {e}[/red]")
        return {**state, "final_status": "send_failed"}


def node_skip(state: SDRState) -> SDRState:
    upsert_lead(
        company=state["company"],
        contact_name=state["contact_name"],
        contact_email=state["contact_email"],
        contact_role=state["contact_role"],
        status="skipped",
    )
    console.print(f"[yellow]⏭ Skipped {state['contact_email']}[/yellow]")
    return {**state, "final_status": "skipped"}


def route_after_memory(state: SDRState) -> str:
    if state.get("final_status") == "already_sent":
        return END
    return "profile_lead"


def route_after_review(state: SDRState) -> str:
    decision = state.get("review_decision")
    if decision == "send":
        return "send_email"
    elif decision == "regenerate":
        return "write_email"
    else:
        return "skip"


def build_graph() -> StateGraph:
    init_db()
    builder = StateGraph(SDRState)
    builder.add_node("check_memory", node_check_memory)
    builder.add_node("profile_lead", node_profile_lead)
    builder.add_node("write_email", node_write_email)
    builder.add_node("review_gate", node_review_gate)
    builder.add_node("send_email", node_send_email)
    builder.add_node("skip", node_skip)
    builder.set_entry_point("check_memory")
    builder.add_conditional_edges("check_memory", route_after_memory)
    builder.add_edge("profile_lead", "write_email")
    builder.add_edge("write_email", "review_gate")
    builder.add_conditional_edges("review_gate", route_after_review)
    builder.add_edge("send_email", END)
    builder.add_edge("skip", END)
    return builder.compile()
