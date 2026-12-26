# TicketPilot – AI-Powered Order Support Assistant

TicketPilot is a beginner-friendly AI tool-calling project built with Python and the Groq API (model: `openai/gpt-oss-20b`).

## What is a tool call?

Instead of answering directly, the model asks the program to run a function with certain arguments. The program runs it and sends the result back, and the model uses that result to write its answer.

## Features

- `lookup_order_status(order_id)` checks the status and delivery date of an order.
- `lookup_customer(email)` finds a customer's name and latest order ID.
- Chains both tools to answer a question about a customer's latest order.
- Prints the raw tool call and the tool result before the final answer.
- Reports honestly when an order is not found.

The data is sample data: five fake orders and one fake customer.

## Project Structure

```text
TicketPilot/
├── main.py
├── .gitignore
└── README.md
```

## Setup

```bash
git clone https://github.com/srushti-bhoir/TicketPilot.git
cd TicketPilot
pip install groq python-dotenv
```

Create a `.env` file in the project folder (it is not uploaded to GitHub):

```env
GROQ_API_KEY=your_groq_api_key_here
```

Run the project:

```bash
python main.py
```

## Example Questions

| Question | Tools used | Result |
|---|---|---|
| What is the status of order A123? | `lookup_order_status` | Shipped, delivery 28 December 2026 |
| What is the status of order Z999? | `lookup_order_status` | Not found |
| My email is priya@example.com. What is the status of my latest order? | `lookup_customer`, then `lookup_order_status` | A124 is Processing, delivery 31 December 2026 |

## How It Works

1. The user asks a question.
2. The model chooses a tool and its arguments.
3. Python runs the function.
4. The result goes back to the model.
5. The model either calls another tool or writes the final answer.

## What I Learned

How to use an LLM API, describe tools with JSON schemas, run the function the model asks for and send the result back.