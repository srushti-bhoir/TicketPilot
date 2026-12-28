# TicketPilot – RAG Policy-Grounded Support Ticket Triage Agent

TicketPilot is a Python-based AI support ticket triage agent built with the Groq API (`openai/gpt-oss-120b` in Week 3, `openai/gpt-oss-20b` in Week 2).

In **Week 3**, TicketPilot was upgraded with **Retrieval-Augmented Generation (RAG)**. Instead of guessing store rules, the agent searches a local policy knowledge base as a callable tool (`search_policy_docs`) inside the same multi-turn tool-calling loop from Week 2 and cites the exact policy chunk IDs in every reply.

## Week 3 Features

- **Local Policy Knowledge Base:** Short `.txt` policy files stored under `policies/` covering refund, shipping, and escalation rules.
- **Chunking & Cached Embeddings:** Splits policy files into small chunks (`chunk_text` with `max_words=40` for focused retrieval), embeds each chunk once using `fastembed` (`BAAI/bge-small-en-v1.5`), and caches the 384-dim vectors in `embeddings_cache.json` keyed by a SHA-256 hash.
- **Callable Retrieval Tool:** Exposes `search_policy_docs(query, top_k=3)` using cosine similarity alongside Week 2's tools.
- **Grounded Replies & Citations:** Replies include a `Sources:` line listing only chunk IDs that were actually retrieved during the run.
- **Safe Abstention:** If retrieved policy chunks don't cover a question (for example, price matching), the agent states *"I cannot confirm this from our policy documents"* and calls `escalate_to_human`.
- **`top_k` Sensitivity Test:** Compares retrieval results at `top_k=1` vs `top_k=3` offline (no API calls).

## Project Structure

```text
TicketPilot/
├── agent_rag.py          # Week 3 agent loop with RAG tool & citation guard
├── rag.py                # Chunking, fastembed caching, cosine similarity search
├── policies/             # Policy .txt documents (refund, shipping, escalation, etc.)
├── embeddings_cache.json # Cached chunk embedding vectors (SHA-256 keyed)
├── results_week3.json    # Sample Week 3 outputs
├── agent.py              # Week 2 tools and ownership checks
├── tickets.json          # Sample customer support tickets
├── main.py               # Week 1 starter assistant
├── test_multi_tool.py    # Offline multi-tool orchestration test
├── README.md
└── .gitignore
```

## Setup

```bash
git clone https://github.com/srushti-bhoir/TicketPilot.git

cd TicketPilot
pip install groq python-dotenv fastembed
```

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key_here
```

## Running the Agent

Run the 3-ticket Week 3 demo (refund >30 days, cancelled order charged, and uncovered price-match policy):

```bash
python agent_rag.py --demo
```

Run the full ticket batch:

```bash
python agent_rag.py
```

Run the stretch-goal `top_k=1` vs `top_k=3` comparison (offline, no Groq API calls):

```bash
python agent_rag.py --top-k
```

## Available Tools

| Tool | Purpose |
|---|---|
| `classify_ticket_category(text)` | Suggests a ticket category (`billing`, `shipping`, `bug`, or `other`) |
| `lookup_order_status(order_id, email)` | Retrieves order status and expected delivery date (ownership checked) |
| `lookup_customer(email)` | Retrieves customer details and associated orders |
| `check_refund_eligibility(order_id, email)` | Checks refund eligibility against the sample 30-day window |
| `search_policy_docs(query, top_k=3)` | Searches cached policy chunk embeddings via cosine similarity |
| `escalate_to_human(reason)` | Flags a ticket for human review (simulated locally) |

## How Retrieval Fits Into the Tool-Calling Loop

1. The agent receives a ticket from `tickets.json` (plus Ticket 14 for the uncovered price-match test).
2. `classify_ticket_category` is called first, followed by order/customer lookups as needed.
3. For any reply involving refunds, deadlines, shipping, bugs, or policies, the agent calls `search_policy_docs`.
4. The top matching chunks are returned to the model as tool output.
5. `agent_rag.py` verifies that every ID listed in `Sources:` was actually retrieved in that run.
6. If the policy chunks don't support an answer, the agent refuses to invent a rule and calls `escalate_to_human`.

## Safety & Limitations

- Customer, order, and policy data are fictional samples for learning purposes.
- Human escalation is simulated locally and does not notify a real team.
- Drafted replies should always be reviewed by a human before sending.
