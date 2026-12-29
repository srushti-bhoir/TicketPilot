# TicketPilot – RAG Policy-Grounded Support Ticket Triage Agent

TicketPilot is a Python-based AI support ticket triage agent built using the Groq API. It combines multi-tool orchestration with Retrieval-Augmented Generation (RAG) to produce policy-grounded customer support replies.

In **Week 3**, TicketPilot was upgraded with RAG. Instead of guessing store rules, the agent searches a local policy knowledge base through a callable tool (`search_policy_docs`) inside the multi-turn tool-calling loop. Policy-related replies identify the retrieved policy chunk IDs used as sources.

## Week 3 Features

- **Local Policy Knowledge Base:** Four `.txt` files stored under `policies/`, covering refund, shipping, bug, and escalation policies.
- **Text Chunking:** Splits policy documents into smaller chunks using `chunk_text` with `max_words=40`.
- **Cached Embeddings:** Uses FastEmbed (`BAAI/bge-small-en-v1.5`) to generate 384-dimensional embeddings and stores them in `embeddings_cache.json`, keyed by SHA-256 hashes.
- **Callable Retrieval Tool:** Provides `search_policy_docs(query, top_k=3)` using cosine similarity.
- **Grounded Replies:** Policy-related replies include the IDs of retrieved chunks used as sources.
- **Safe Abstention:** When the available documents do not establish a policy, the agent avoids inventing an answer and can escalate the inquiry to a human.
- **Top-K Sensitivity Test:** Compares `top_k=1` and `top_k=3` retrieval results offline without additional Groq API calls.

## Project Structure

```text
TicketPilot/
├── agent_rag.py          # Week 3 RAG-enabled agent
├── rag.py                # Chunking, embedding cache and retrieval
├── policies/
│   ├── bug_policy.txt
│   ├── escalation_policy.txt
│   ├── refund_policy.txt
│   └── shipping_policy.txt
├── embeddings_cache.json # Cached policy embeddings
├── results_week3.json    # Saved Week 3 ticket results
├── agent.py              # Week 2 tools and orchestration
├── tickets.json          # Sample support tickets
├── test_multi_tool.py    # Offline multi-tool test
├── main.py               # Week 1 starter assistant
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

Run the three-ticket Week 3 demo:

```bash
python agent_rag.py --demo
```

Run the full ticket batch:

```bash
python agent_rag.py
```

Run the offline Top-K comparison:

```bash
python agent_rag.py --top-k
```

The demo and full agent runs require an available Groq API quota. The Top-K comparison uses cached embeddings and does not require additional Groq API calls.

## Available Tools

| Tool | Purpose |
|---|---|
| `classify_ticket_category(text)` | Classifies tickets as billing, shipping, bug, or other |
| `lookup_order_status(order_id, email)` | Retrieves order status with ownership verification |
| `lookup_customer(email)` | Retrieves customer details and associated orders |
| `check_refund_eligibility(order_id, email)` | Checks refund eligibility against the sample 30-day window |
| `search_policy_docs(query, top_k=3)` | Retrieves relevant policy chunks using cosine similarity |
| `escalate_to_human(reason)` | Simulates escalation for human review |

## How Retrieval Fits Into the Tool-Calling Loop

1. The agent receives a support ticket.
2. It classifies the ticket and calls relevant order or customer lookup tools.
3. When a policy-related question needs an answer, it calls `search_policy_docs`.
4. The retrieval tool returns the most relevant policy chunks.
5. The agent uses the retrieved information to draft a grounded reply.
6. Retrieved chunk IDs are included as sources when used.
7. If the documents do not establish an answer, the agent avoids inventing a rule and can escalate the inquiry.

## Week 3 Test Evidence

The saved `results_week3.json` contains three sample ticket outcomes:

- **Ticket 4:** Refund request outside the 30-day window, with a refund-policy source.
- **Ticket 5:** Cancelled order that was charged, with retrieved refund-policy sources.
- **Ticket 14:** Unsupported price-match question, handled through safe abstention and human escalation.

The offline Top-K comparison also demonstrates retrieval results for different values of `top_k`.

## Week 4: API, Evals and Guardrails

### Setup
```bash
pip install -r requirements.txt
```
Add `GROQ_API_KEY=...` to `.env`. The first run downloads the embedding model.

### Run the API
```bash
uvicorn api:app
```
Open http://127.0.0.1:8000/docs and try `POST /triage`:
```json
{"subject": "Old order refund", "body": "I want my money back for this order.", "email": "rahul@example.com", "order_id": "A128"}
```
The response has `category`, `reply`, `outcome`, `guardrail`, `tools_used` and `sources`.
`POST /triage/batch` takes `{"tickets": [...]}` (up to 10) and returns per-ticket and total time.

| Status | Meaning |
|---|---|
| 422 | Invalid request, such as an empty subject or body |
| 429 | More than 10 tickets a minute from one client |
| 500 / 502 / 503 / 504 | Agent failure / model error / no key or quota / timeout |

### Guardrails
A ticket is escalated with a safe reply if category confidence is low (the customer is unsure, or two keyword categories tie), no valid category is returned, or a policy-related ticket has no tool calls or no cited policy, or the order is missing or not owned by the customer.

### Evaluate and test
```bash
python evaluate.py      # live run on 12 tickets, writes eval_results.json
python test_api.py      # offline, no Groq calls
```
A case passes only if category, policy topic, outcome, required tools and forbidden phrases all check out.

Requests are logged to `ticketpilot.log` (ticket ID, category, tools, outcome, timestamp).

### Results

| Run | Model | Passed |
|---|---|---|
| Before fixes | openai/gpt-oss-20b | 10/12 (83.3%) |
| After fixes | openai/gpt-oss-120b | 12/12 (100%) |

Fixes: added log in to the bug keywords, escalated tickets whose order is missing or not owned by the customer, and recorded an escalation when a reply says it was handed off. The model also changed between runs, so the improvement cannot be credited to the fixes alone.

### Known limitations
- The email in a request is not verified, so anyone who knows it can ask about that customer's orders. Real use needs authentication.
- Confidence is a keyword heuristic, not a model probability.
- The eval set is small and written alongside the agent, so its score does not predict accuracy on new tickets.
- A cited policy shows it was retrieved, not that every sentence of the reply follows from it.
- The rate limit is in memory and resets on restart. Escalation is simulated. The date is fixed at 2026-12-27.

## Safety & Limitations

- Customer, order, and policy data are fictional samples for learning purposes.
- Human escalation is simulated locally and does not notify a real support team.
- Retrieval results depend on the relevance and completeness of the available policy documents.
- Drafted replies should be reviewed by a human before being sent.
- Groq API request limits may affect live demo execution.