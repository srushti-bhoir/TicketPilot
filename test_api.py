"""Offline tests: no Groq calls. Run: python test_api.py"""
from unittest.mock import patch

from fastapi.testclient import TestClient

import api
import triage

api.app.dependency_overrides[api.get_client] = lambda: None
web = TestClient(api.app)
triage.LOG_FILE = triage.LOG_FILE.with_name("test.log")


def fake(category, tools, sources):
    return {"tools": tools, "sources": sources, "category": category,
            "answer": f"Category: {category}\nReply: A confident guess."}


def post(body, result=None, error=None):
    api.hits.clear()
    with patch("agent_rag.run_ticket", return_value=result, side_effect=error):
        return web.post("/triage", json=body)


ticket = {"subject": "Refund", "body": "I want a refund for this order."}
assert post({}).status_code == 422
assert post({"subject": " ", "body": ""}).status_code == 422
good = post(ticket, fake("billing", ["search_policy_docs"], ["refund_policy#1"])).json()
assert good["outcome"] == "reply" and good["reply"] == "A confident guess."
for result in (fake("billing", [], []), fake("billing", ["search_policy_docs"], [])):
    data = post(ticket, result).json()
    assert data["outcome"] == "escalate_to_human" and data["reply"] == triage.SAFE_REPLY
vague = {"subject": "HELP", "body": "it broke, charged, never arrived?? or maybe it did"}
data = post(vague, fake("billing", ["search_policy_docs"], ["refund_policy#1"])).json()
assert data["category"] == "other" and data["outcome"] == "escalate_to_human"
failed = post(ticket, error=RuntimeError("tool broke"))
assert failed.status_code == 500 and "human" in failed.json()["detail"]
api.hits.clear()
codes = []
with patch("agent_rag.run_ticket", return_value=fake("bug", ["search_policy_docs"], ["bug_policy#1"])):
    codes = [web.post("/triage", json=ticket).status_code for _ in range(11)]
assert codes[-1] == 429
triage.LOG_FILE.unlink(missing_ok=True)
print("PASS: validation, guardrails, safe failure and rate limit")
