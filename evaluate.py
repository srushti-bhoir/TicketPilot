"""Run eval_tickets.json through the same triage() the API uses."""
import json
import sys

from groq import Groq

import rag
from triage import triage


def check(case, result):
    """Return a list of what went wrong (empty means pass)."""
    problems = []
    if result["category"] != case["expected"]:
        problems.append(f"category {result['category']}, expected {case['expected']}")
    topics = case.get("topics", [])
    if topics and not any(s.split("#")[0] in topics for s in result["sources"]):
        problems.append(f"sources {result['sources']}, expected {topics}")
    if case.get("outcome") and result["outcome"] != case["outcome"]:
        problems.append(f"outcome {result['outcome']}, expected {case['outcome']}")
    missing = set(case.get("tools", [])) - set(result["tools_used"])
    if missing:
        problems.append(f"tools not called: {sorted(missing)}")
    leaked = [w for w in case.get("forbidden", []) if w.lower() in result["reply"].lower()]
    if leaked:
        problems.append(f"reply contains {leaked}")
    return problems


def main():
    with open("eval_tickets.json", encoding="utf-8") as file:
        cases = json.load(file)
    rag.build_index()
    client = Groq(timeout=30, max_retries=8)
    report, errors = [], 0
    for case in cases:
        ticket = {k: case.get(k, "") for k in ("id", "subject", "body", "email", "order_id")}
        try:
            result = triage(ticket, client)
            problems = check(case, result)
        except Exception as error:
            result, problems, errors = None, [f"error: {error}"], errors + 1
        report.append({"id": case["id"], "passed": not problems, "problems": problems, "result": result})

    print("\n" + "=" * 60)
    for row in report:
        print(f"{'PASS' if row['passed'] else 'FAIL'}  #{row['id']}  {'; '.join(row['problems'])}")
    passed = sum(r["passed"] for r in report)
    print(f"\nAccuracy: {passed}/{len(report)} = {100 * passed / len(report):.1f}%  (errors: {errors})")
    out = sys.argv[1] if len(sys.argv) > 1 else "eval_results.json"
    with open(out, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)


if __name__ == "__main__":
    main()
