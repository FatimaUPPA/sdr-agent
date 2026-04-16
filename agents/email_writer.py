"""agents/email_writer.py"""
import json, re, os
from pathlib import Path
import yaml
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

def _load_persona():
    config = yaml.safe_load(Path("config/persona.yaml").read_text())
    return config["personas"][config["active_persona"]]

def write_email(lead_profile: dict, attempt: int = 0) -> dict:
    persona = _load_persona()
    template = Path("prompts/writer_system.txt").read_text()
    system_prompt = template.format(
        max_words=persona.get("max_words", 130),
        cta=persona.get("cta", "15-minute call"),
        tone=persona.get("tone", "warm_professional"),
    )
    sdr_company = os.getenv("SDR_COMPANY", "YourCompany")
    banned = "\n".join(f'- "{p}"' for p in persona.get("avoid", []))
    regen_note = f"\n\nIMPORTANT — REGENERATION #{attempt+1}: Write a COMPLETELY DIFFERENT email. Different opening, angle, and subject. Do NOT repeat any previous phrasing." if attempt > 0 else ""

    user_prompt = f"""
=== LEAD PROFILE ===
{json.dumps(lead_profile, indent=2, ensure_ascii=False)}

=== SENDER ===
Company: {sdr_company}

=== PERSONA ===
Tone: {persona['tone']}
Opening style: {persona.get('opening_style', 'insight_hook')}
CTA: {persona['cta']}
Max words: {persona['max_words']}

=== BANNED PHRASES ===
{banned}

=== CRITICAL RULES ===
- Write TO {lead_profile.get('contact_name', 'the contact')} directly — use "you" and "your"
- NEVER write about them in third person
- Do NOT include any signature, name, or sign-off — end after the CTA only{regen_note}

Return ONLY valid JSON: {{"subject": "...", "body": "..."}}
"""

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=min(0.6 + attempt * 0.2, 1.0),
    )
    response = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
    raw = response.content.strip()

    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"): raw = raw[4:]

    s, e = raw.find('{'), raw.rfind('}')
    if s != -1 and e != -1: raw = raw[s:e+1]

    sub = re.search(r'"subject"\s*:\s*"([^"]+)"', raw)
    bod = re.search(r'"body"\s*:\s*"(.*?)"\s*\}?\s*$', raw, re.DOTALL)
    if sub and bod:
        return {"subject": sub.group(1).strip(), "body": bod.group(1).replace('\\n', '\n').strip()}
    try:
        return json.loads(raw)
    except:
        return {"subject": "Quick question", "body": raw.strip()}
