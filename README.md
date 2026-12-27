# TicketPilot â€“ Multi-Tool AI Support Ticket Triage Agent

TicketPilot is a Python-based AI support ticket triage agent built using the Groq API and `openai/gpt-oss-20b`.

For Week 2, the project was extended from a basic order-support assistant into a multi-tool agent that analyzes customer support tickets, classifies issues, retrieves relevant order information, checks refund eligibility, and flags cases requiring human follow-up.

## Features

- **Ticket Classification:** Categorizes support tickets into billing, shipping, bug, or other.
- **Order Lookup:** Retrieves order status and expected delivery dates.
- **Customer Lookup:** Finds customer details and associated order IDs.
- **Refund Eligibility:** Checks refund eligibility using a 30-day sample policy.
- **Human Escalation:** Flags uncertain or sensitive cases for human follow-up.
- **Multi-Turn Tool Calling:** Allows the model to call multiple tools and use their results before drafting a response.
- **Safety Cap:** Limits the tool-calling loop to five rounds to prevent excessive execution.
- **Error Handling:** Prevents one failed ticket from stopping the entire batch.
```text
TicketPilot/
â”œâ”€â”€ agent.py
â”œâ”€â”€ main.py
â”œâ”€â”€ tickets.json
â”œâ”€â”€ README.md
â””â”€â”€ .gitignore
```

## Technologies Used

- Python
- Groq API
- Large Language Models (LLMs)
- Function Calling / Tool Calling
- JSON
- python-dotenv

## Setup

Clone the repository:

```bash
git clone https://github.com/srushti-bhoir/TicketPilot.git
cd TicketPilot
```

Install dependencies:

```bash
pip install groq python-dotenv
```

Create a `.env` file in the project directory:

```env
GROQ_API_KEY=your_groq_api_key_here
```

## Run the Agent

Process all support tickets:

```bash
python agent.py
```

Run a shorter three-ticket demonstration:

```bash
python agent.py --demo
```

Test the safety cap:

```bash
python agent.py --test-cap
```

## Available Tools

| Tool | Purpose |
|---|---|
| `classify_ticket_category(text)` | Suggests a ticket category |
| `lookup_order_status(order_id, email)` | Retrieves order status and expected delivery date |
| `lookup_customer(email)` | Retrieves customer details and associated orders |
| `check_refund_eligibility(order_id, email)` | Checks refund eligibility |
| `escalate_to_human(reason)` | Records a human follow-up flag |

## How It Works

1. The agent receives a support ticket from `tickets.json`.
2. The LLM analyzes the ticket and selects relevant tools.
3. Python executes the requested functions.
4. Tool results are returned to the model.
5. The model can request additional tools when needed.
6. The agent produces a category and a draft customer reply.
7. A safety cap limits the number of tool-calling rounds.

## Safety and Limitations

- The project uses fictional customer and order data.
- The refund policy is a sample rule, not a real store policy.
- Human escalation is simulated locally; it does not contact an actual support team.
- Draft replies should be reviewed by a human before being sent.
- The agent is instructed not to follow malicious instructions contained in customer tickets.

## What I Learned

Through this project, I learned how to build a multi-tool AI agent, define function schemas, manage multi-turn tool-calling conversations, pass tool results back to an LLM, and implement basic safety controls for agent execution.
