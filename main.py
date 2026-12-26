import json

from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq()
MODEL = "openai/gpt-oss-20b"

ORDERS = {
    "A123": {"status": "Shipped", "delivery": "28 December 2026"},
    "A124": {"status": "Processing", "delivery": "31 December 2026"},
    "A125": {"status": "Delivered", "delivery": "20 December 2026"},
    "A126": {"status": "Cancelled", "delivery": None},
    "A127": {"status": "Out for delivery", "delivery": "27 December 2026"},
}
CUSTOMERS = {"priya@example.com": {"name": "Priya", "order_id": "A124"}}


def lookup_order_status(order_id: str) -> dict:
    return ORDERS.get(order_id.strip().upper(), {"status": "not found"})


def lookup_customer(email: str) -> dict:
    return CUSTOMERS.get(email.strip().lower(), {"error": "customer not found"})


FUNCTIONS = {"lookup_order_status": lookup_order_status, "lookup_customer": lookup_customer}


def make_tool(name, description, parameter):
    return {"type": "function", "function": {
        "name": name,
        "description": description,
        "parameters": {"type": "object",
                       "properties": {parameter: {"type": "string"}},
                       "required": [parameter]},
    }}


TOOLS = [
    make_tool("lookup_order_status", "Look up the current shipping status of an order by its ID.", "order_id"),
    make_tool("lookup_customer", "Look up a customer's name and latest order ID by email.", "email"),
]


def ask(question):
    print(f"\n{'=' * 60}\nUSER: {question}")
    messages = [
        {"role": "system", "content": "You are a support assistant. Use the tools, never guess, and say so if something is not found. Reply in plain text."},
        {"role": "user", "content": question},
    ]
    for _ in range(5):  # allows one tool call to lead to another
        reply = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS).choices[0].message
        if not reply.tool_calls:
            print("TicketPilot:", reply.content)
            return
        calls = [call.model_dump() for call in reply.tool_calls]
        print("RAW TOOL CALL:", json.dumps(calls, indent=2))
        messages.append({"role": "assistant", "tool_calls": calls})
        for call in reply.tool_calls:
            args = json.loads(call.function.arguments)
            result = FUNCTIONS[call.function.name](**args)
            print("TOOL RESULT:", result)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})
    print("TicketPilot: Sorry, I could not finish this request.")


ask("What is the status of order A123?")
ask("What is the status of order Z999?")
ask("My email is priya@example.com. What is the status of my latest order?")
