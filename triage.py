"""The one code path used by both the API and evaluate.py: agent + guardrails + logging."""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import agent
import agent_rag

LOG_FILE = Path(__file__).parent / "ticketpilot.log"
CATEGORIES = ("billing", "shipping", "bug", "other")
SAFE_REPLY = "Thank you for contacting us. A member of our support team needs to review this before we can answer."


def is_unclear(text):
    """Low confidence: the customer is unsure, or two categories tie for first place."""
    text = text.lower()
    if any(w in text for w in ("refund", "money back", "reimbursement")):
        return False  # an explicit refund request is always billing
    result = agent.classify_ticket_category(text)
    scores = sorted(result["scores"].values(), reverse=True)
    mixed_other = result["category"] == "other" and scores[0] > 0
    return mixed_other or (scores[0] > 0 and scores[0] == scores[1])


def guard_reason(ticket, result):
    text = f"{ticket['subject']} {ticket['body']}".lower()
    needs_policy = any(w in text for w in agent_rag.NEEDS_POLICY)
    lookups = [t for t in result["tools"] if t != "escalate_to_human"]
    if is_unclear(text):
        return "low category confidence"
    if ticket.get("order_id") and agent.verify_customer_order(ticket.get("email", ""), ticket["order_id"])[1]:
        return "order not found or not owned by this customer"
    if result["category"] not in CATEGORIES:
        return "no valid category"
    if needs_policy and not lookups:
        return "no tools called for a policy-related ticket"
    if needs_policy and not result["sources"]:
        return "reply is not grounded in a policy"
    return None


def write_log(entry):
    entry["timestamp"] = datetime.now(timezone.utc).isoformat()
    try:
        with LOG_FILE.open("a", encoding="utf-8") as file:
            file.write(json.dumps(entry) + "\n")
    except OSError as error:  # logging must never break a request
        print(f"log write failed: {error}")


def triage(ticket, client):
    ticket = {**ticket, "id": ticket.get("id") or uuid.uuid4().hex[:8]}
    try:
        result = agent_rag.run_ticket(client, ticket)
    except Exception as error:
        write_log({"ticket_id": ticket["id"], "error": type(error).__name__})
        raise

    reason = guard_reason(ticket, result)
    category = result["category"]
    reply = result["answer"].partition("Reply:")[2].strip() or SAFE_REPLY
    tools = list(result["tools"])
    if reason:
        reply = SAFE_REPLY  # never send a guess
        if reason == "low category confidence" or category not in CATEGORIES:
            category = "other"
        if "escalate_to_human" not in tools:
            agent.escalate_to_human(reason)
            tools.append("escalate_to_human")

    # If the reply says it was handed off, make sure it really is.
    if any(w in reply.lower() for w in ("forward", "escalat")) and "escalate_to_human" not in tools:
        agent.escalate_to_human("reply says the ticket was handed off")
        tools.append("escalate_to_human")

    response = {
        "ticket_id": str(ticket["id"]),
        "category": category,
        "reply": reply,
        "outcome": "escalate_to_human" if "escalate_to_human" in tools else "reply",
        "guardrail": reason,
        "tools_used": tools,
        "sources": result["sources"],
    }
    write_log({k: response[k] for k in ("ticket_id", "category", "tools_used", "outcome", "guardrail")})
    return response