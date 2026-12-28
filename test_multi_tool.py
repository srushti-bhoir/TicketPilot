
"""Offline multi-tool orchestration test for TicketPilot."""

import json
from types import SimpleNamespace

import agent


class FakeToolCall:
    """Create a simulated tool call."""

    def __init__(self, call_id, name, arguments):
        self.id = call_id
        self.type = "function"

        self.function = SimpleNamespace(
            name=name,
            arguments=json.dumps(arguments),
        )

    def model_dump(self):
        return {
            "id": self.id,
            "type": self.type,
            "function": {
                "name": self.function.name,
                "arguments": self.function.arguments,
            },
        }


class FakeClient:
    """Simulate multiple model rounds without using the API."""

    def __init__(self, ticket):
        self.ticket = ticket
        self.round_number = 0

        self.chat = SimpleNamespace(
            completions=SimpleNamespace(
                create=self.create
            )
        )

    def create(self, **kwargs):
        self.round_number += 1

        ticket_text = (
            self.ticket.get("subject", "")
            + " "
            + self.ticket.get("body", "")
        )

        email = self.ticket["email"]
        order_id = self.ticket["order_id"]

        if self.round_number == 1:

            call = FakeToolCall(
                "call_1",
                "classify_ticket_category",
                {"text": ticket_text},
            )

            calls = [call]
            content = None

        elif self.round_number == 2:

            call = FakeToolCall(
                "call_2",
                "lookup_order_status",
                {
                    "order_id": order_id,
                    "email": email,
                },
            )

            calls = [call]
            content = None

        elif self.round_number == 3:

            call = FakeToolCall(
                "call_3",
                "check_refund_eligibility",
                {
                    "order_id": order_id,
                    "email": email,
                },
            )

            calls = [call]
            content = None

        else:

            calls = []
            content = (
                "Category: billing\n"
                "Reply: Your refund eligibility has been checked."
            )

        message = SimpleNamespace(
            content=content,
            tool_calls=calls,
        )

        return SimpleNamespace(
            choices=[
                SimpleNamespace(message=message)
            ]
        )


def main():

    with open("tickets.json", encoding="utf-8") as file:
        tickets = json.load(file)

    # Ticket 3 is the sample refund request.
    ticket = next(
        item for item in tickets
        if item.get("id") == 3
    )

    print("=" * 60)
    print("TICKETPILOT OFFLINE MULTI-TOOL TEST")
    print("=" * 60)

    print("Testing ticket:", ticket["id"])
    print("Subject:", ticket["subject"])

    fake_client = FakeClient(ticket)

    result = agent.run_ticket(
        fake_client,
        ticket,
        max_rounds=5,
    )

    print("\n" + "=" * 60)
    print("MULTI-TOOL TEST RESULTS")
    print("=" * 60)

    print("Tools executed:", result["tools"])
    print("Final category:", agent.category_of(result["answer"]))
    print("Rounds simulated:", fake_client.round_number)
    print("API used: No")

    required_tools = {
        "classify_ticket_category",
        "lookup_order_status",
        "check_refund_eligibility",
    }

    executed_tools = set(result["tools"])

    passed = (
        required_tools.issubset(executed_tools)
        and not result["api_error"]
        and not result["capped"]
       and agent.category_of(result["answer"]) == "billing"
    )

    if passed:
        print("\nPASS: Multiple tools executed across rounds.")
    else:
        print("\nFAIL: Multi-tool test needs investigation.")

    print("\nFinal response:")
    print(result["answer"])


if __name__ == "__main__":
    main()
