
import os
import json
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

print("TicketPilot is starting...")

# Sample order database
orders = {
    "A123": {
        "status": "Shipped",
        "delivery": "28 December 2026"
    },
    "A124": {
        "status": "Processing",
        "delivery": "30 December 2026"
    },
    "A125": {
        "status": "Delivered",
        "delivery": "24 December 2026"
    },
    "A126": {
        "status": "Out for delivery",
        "delivery": "26 December 2026"
    },
    "A127": {
        "status": "Cancelled",
        "delivery": "Not applicable"
    }
}


def lookup_order_status(order_id: str) -> dict:
    if order_id in orders:
        return orders[order_id]
    else:
        return {"error": "Order not found"}
 
 # Tool schema for the AI
tools = [
    {
        "type": "function",
        "function": {
            "name": "lookup_order_status",
            "description": "Look up the status and delivery date of a customer's order using their order ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The customer's order ID, for example A123."
                    }
                },
                "required": ["order_id"]
            }
        }
    }
]       

messages = [
    {
        "role": "user",
        "content": "What is the status of order A123?"
    }
]

response = client.chat.completions.create(
    model="openai/gpt-oss-20b",
    messages=messages,
    tools=tools,
    tool_choice="auto"
)
# Get the AI's response
assistant_message = response.choices[0].message

# Check whether the AI requested a tool
if assistant_message.tool_calls:
    print("AI requested a tool call!")

    for tool_call in assistant_message.tool_calls:
        function_name = tool_call.function.name
        function_args = json.loads(tool_call.function.arguments)

        print("Function selected:", function_name)
        print("Function arguments:", function_args)

        if function_name == "lookup_order_status":
            tool_result = lookup_order_status(**function_args)
            print("Tool result:", tool_result)

            # Add AI's tool request to conversation
            messages.append(assistant_message)

            # Send Python's result back to AI
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(tool_result)
            })

            # Ask AI to generate the final answer
            final_response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=messages
            )

            print("\nTicketPilot:", final_response.choices[0].message.content)