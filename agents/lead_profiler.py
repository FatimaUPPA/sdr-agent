"""agents/lead_profiler.py — Scrape and summarise a lead into a structured profile."""

import json
import os
from pathlib import Path
from typing import Optional

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from tools.scraper import build_raw_context


def _load_system_prompt() -> str:
    path = Path("prompts/profiler_system.txt")
    return path.read_text()


def profile_lead(
    company: str,
    contact_name: str,
    contact_role: str,
    website_url: Optional[str] = None,
) -> dict:
    """
    Scrape raw context about a company and distill it into a structured
    lead profile using an LLM. Returns a dict (the parsed JSON profile).
    """
    # 1. Scrape raw context
    raw_context = build_raw_context(company, website_url)

    # 2. Build LLM prompt
    system_prompt = _load_system_prompt()
    user_prompt = f"""
Company: {company}
Contact: {contact_name} ({contact_role})
Website: {website_url or 'not provided'}

=== RAW CONTEXT ===
{raw_context}

Extract the structured lead profile JSON as instructed.
"""

    # 3. Call LLM
    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.2,
    )

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    response = llm.invoke(messages)
    raw_output = response.content.strip()

    # 4. Parse JSON — strip markdown fences if present
    if raw_output.startswith("```"):
        raw_output = raw_output.split("```")[1]
        if raw_output.startswith("json"):
            raw_output = raw_output[4:]

    try:
        profile = json.loads(raw_output)
    except json.JSONDecodeError as e:
        # Fallback: return a minimal profile so the pipeline doesn't break
        profile = {
            "company_name": company,
            "company_description": "Could not extract — check scraper output.",
            "contact_name": contact_name,
            "contact_role": contact_role,
            "personalisation_hook": f"{contact_name} leads {company}.",
            "likely_pain_points": [],
            "recent_signals": [],
            "tone_hint": "formal",
            "_parse_error": str(e),
        }

    # Ensure contact fields are populated
    profile.setdefault("contact_name", contact_name)
    profile.setdefault("contact_role", contact_role)

    return profile
