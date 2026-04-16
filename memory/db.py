"""memory/db.py — SQLite memory layer for SDR Agent."""

import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional

DB_PATH = Path("memory/sdr_memory.db")


def _get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                contact_name TEXT,
                contact_email TEXT,
                contact_role TEXT,
                status TEXT DEFAULT 'pending',
                subject TEXT,
                email_body TEXT,
                lead_profile_json TEXT,
                sent_at TEXT,
                replied_at TEXT,
                notes TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.commit()


def upsert_lead(
    company: str,
    contact_name: str,
    contact_email: str,
    contact_role: str,
    status: str,
    subject: Optional[str] = None,
    email_body: Optional[str] = None,
    lead_profile_json: Optional[str] = None,
    notes: Optional[str] = None,
) -> int:
    """Insert or update a lead record. Returns the row id."""
    with _get_conn() as conn:
        # Check if this lead already exists
        existing = conn.execute(
            "SELECT id FROM leads WHERE company = ? AND contact_email = ?",
            (company, contact_email),
        ).fetchone()

        now = datetime.now().isoformat()
        sent_at = now if status == "sent" else None

        if existing:
            conn.execute(
                """UPDATE leads SET status=?, subject=?, email_body=?,
                   lead_profile_json=?, sent_at=COALESCE(sent_at, ?), notes=?
                   WHERE id=?""",
                (status, subject, email_body, lead_profile_json, sent_at, notes, existing["id"]),
            )
            return existing["id"]
        else:
            cursor = conn.execute(
                """INSERT INTO leads
                   (company, contact_name, contact_email, contact_role,
                    status, subject, email_body, lead_profile_json, sent_at, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (company, contact_name, contact_email, contact_role,
                 status, subject, email_body, lead_profile_json, sent_at, notes),
            )
            return cursor.lastrowid


def mark_replied(contact_email: str):
    """Mark a lead as replied."""
    with _get_conn() as conn:
        conn.execute(
            "UPDATE leads SET status='replied', replied_at=? WHERE contact_email=?",
            (datetime.now().isoformat(), contact_email),
        )
        conn.commit()


def already_contacted(contact_email: str) -> bool:
    """Return True if this email was already sent to this address."""
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM leads WHERE contact_email=? AND status='sent'",
            (contact_email,),
        ).fetchone()
        return row is not None


def get_all_leads(status: Optional[str] = None) -> list:
    with _get_conn() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM leads WHERE status=? ORDER BY created_at DESC", (status,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM leads ORDER BY created_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]
