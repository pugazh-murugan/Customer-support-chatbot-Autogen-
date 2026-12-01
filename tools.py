"""Tools the agents can call. All data here is SAMPLE data - swap in your real
core-banking / ticketing / knowledge-base integrations."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Literal

BASE_DIR = Path(__file__).parent
FAQ_FILE = BASE_DIR / "knowledge" / "faq.json"

# Demo customer shown in the sidebar and given to the agents as context.
CUSTOMER = {
    "name": "Pugazh Murugan",
    "id": "CUST-48213",
    "tier": "Gold",
    "account": "XXXX XXXX 4821",
}

# ---- sample service requests -------------------------------------------------
_REQUESTS = {
    "REQ1042": {
        "type": "Debit card replacement",
        "status": "Dispatched",
        "detail": "Courier picked it up yesterday; expected delivery in 2 working days.",
        "tracking": "https://example.com/track/REQ1042",
    },
    "TXN2088": {
        "type": "IMPS transfer of Rs 12,500",
        "status": "Failed - auto reversal in progress",
        "detail": "The amount will be credited back within 3-5 working days.",
        "tracking": "",
    },
    "LN3310": {
        "type": "Personal loan application",
        "status": "Under review",
        "detail": "Documents verified; a decision is expected within 2 working days.",
        "tracking": "",
    },
}


def get_request_status(reference_id: str) -> str:
    """Look up the status of a service request, transfer or loan application.

    Args:
        reference_id: The reference ID the customer gave, e.g. REQ1042, TXN2088 or LN3310.
    """
    key = reference_id.strip().lstrip("#").upper()
    rec = _REQUESTS.get(key)
    if not rec:
        return f"No request found with reference ID '{reference_id}'. Ask the customer to re-check the ID."
    lines = [f"Reference: {key}", f"Type: {rec['type']}", f"Status: {rec['status']}", f"Details: {rec['detail']}"]
    if rec["tracking"]:
        lines.append(f"Tracking link: {rec['tracking']}")
    return "\n".join(lines)


# ---- FAQ search ----------------------------------------------------------------
def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 2}


def search_faq(query: str) -> str:
    """Search the bank's FAQ / knowledge base and return the best matching answers.

    Args:
        query: A short description of the customer's question.
    """
    try:
        faqs = json.loads(FAQ_FILE.read_text(encoding="utf-8"))
    except Exception as exc:
        return f"Knowledge base unavailable: {exc}"
    q = _tokens(query)
    scored = []
    for item in faqs:
        score = 2 * len(q & _tokens(item["q"] + " " + " ".join(item.get("tags", [])))) + len(
            q & _tokens(item["a"])
        )
        if score:
            scored.append((score, item))
    scored.sort(key=lambda x: -x[0])
    if not scored:
        return "No matching FAQ found."
    return "\n\n".join(f"Q: {i['q']}\nA: {i['a']}" for _, i in scored[:2])


# ---- ticketing -------------------------------------------------------------------
_SLA = {"high": "within 1 hour", "normal": "within 1 working day", "low": "within 2 working days"}


def _tickets_path() -> Path:
    return Path(os.getenv("TICKETS_FILE", BASE_DIR / "tickets.json"))


def create_ticket(summary: str, priority: Literal["low", "normal", "high"] = "normal") -> str:
    """Create a support ticket for a human specialist.

    Args:
        summary: A short, self-contained summary of the problem (no PINs, OTPs or card numbers).
        priority: 'high' for fraud/angry/urgent cases, otherwise 'normal' or 'low'.
    """
    path = _tickets_path()
    try:
        tickets = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    except Exception:
        tickets = []
    ticket_id = f"T-{880 + len(tickets) + 1}"
    priority = priority if priority in _SLA else "normal"
    tickets.append({"id": ticket_id, "summary": summary, "priority": priority, "customer": CUSTOMER["id"]})
    try:
        path.write_text(json.dumps(tickets, indent=2), encoding="utf-8")
    except Exception as exc:
        return f"Ticket could not be saved: {exc}"
    return f"Ticket {ticket_id} created (priority: {priority}). A specialist will contact the customer {_SLA[priority]}."
