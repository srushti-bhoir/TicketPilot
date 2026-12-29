# TicketPilot – Support Ticket Triage Agent

TicketPilot is a Python AI agent that triages customer support tickets using the Groq API. It calls tools to look up orders, retrieves company policy (RAG) before replying, and sends unclear or unsupported tickets to a human. It is available as a FastAPI endpoint and has its own evaluation set.

## Features

- **API:** `POST /triage` for one ticket and `POST /triage/batch` for up to 10.
- **Tool calling:** category classification, customer and order lookup, refund eligibility, policy search and human escalation.
- **Policy retrieval:** four policy files are chunked (`max_words=40`), embedded with FastEmbed (`BAAI/bge-small-en-v1.5`), cached, and searched by cosine similarity.
- **Guardrails:** input validation, rate limiting, safe error messages and forced escalation.
- **Evaluation:** 12 tickets with expected categories, policy topics and outcomes.
- **Logging:** each triaged ticket is written to a local log file.

## Project Structure

```text
TicketPilot/
├── api.py                # FastAPI endpoints
├── triage.py             # Guardrails and logging, shared by API and eval
├── agent_rag.py          # RAG-enabled agent loop
├── rag.py                # Chunking, embedding cache and retrieval
├── agent.py              # Tools and ownership checks
├── policies/             # Bug, escalation, refund and shipping policies
├── embeddings_cache.json # Cached policy embeddings
├── evaluate.py           # Runs the eval set
├── eval_tickets.json     # Eval tickets with expected answers
├── eval_before.json      # First eval run
├── eval_after_120b.json  # Eval run after fixes
├── test_api.py           # Offline API and guardrail tests
├── test_multi_tool.py    # Offline multi-tool test
├── tickets.json          # Sample tickets
├── results_week3.json    # Saved Week 3 results
├── main.py               # Week 1 starter assistant
└── requirements.txt
```

## Setup

```bash
git clone https://github.com/srushti-bhoir/TicketPilot.git
cd TicketPilot
pip install -r requirements.txt
```

Create a `.env` file in the project folder:

```env
GROQ_API_KEY=your_groq_api_key_here
```

The first run downloads the embedding model.

## Run the API

```bash
python -m uvicorn api:app
```

Open http://127.0.0.1:8000/docs and try `POST /triage`:

```json
{"subject": "Old order refund", "body": "I want my money back for this order.", "email": "rahul@example.com", "order_id": "A128"}
```

`subject` (up to 200 characters) and `body` (up to 4000) are required. `email`, `order_id` and `id` are optional.

The response contains `ticket_id`, `category`, `reply`, `outcome`, `guardrail`, `tools_used` and `sources`.

The batch endpoint takes `{"tickets": [...]}` and returns each result with its time, plus the total time.

| Status | Meaning |
|---|---|
| 422 | Invalid request, such as an empty subject or body |
| 429 | More than 10 tickets a minute from one client |
| 500 | The agent or a tool failed |
| 502 | The model service returned an error |
| 503 | No API key, or the model quota is used up |
| 504 | The model took too long |

## Guardrails

A ticket gets a safe reply and goes to a human if:

- category confidence is low (the customer is unsure, or two keyword categories tie)
- no valid category is returned
- the order is not found or does not belong to the customer
- a policy-related ticket has no tool calls or no cited policy

If a reply says the ticket was forwarded or escalated, an escalation is also recorded.

## Evaluate and Test

```bash
python evaluate.py         # live run, writes eval_results.json
python test_api.py         # offline, no Groq calls
python test_multi_tool.py  # offline multi-tool test
```

A case passes only if the category, policy topic, outcome, required tools and forbidden phrases all check out. A full eval uses many Groq requests, so free-tier limits can stop it.

### Results

| Run | Model | Passed |
|---|---|---|
| Before fixes | openai/gpt-oss-20b | 10/12 (83.3%) |
| After fixes | openai/gpt-oss-120b | 12/12 (100%) |

Fixes: added "log in" to the bug keywords, escalated tickets whose order is missing or not owned by the customer, and recorded an escalation when a reply says it was handed off. The model also changed between runs, so the improvement cannot be credited to the fixes alone.

## Logging

Requests are logged to `ticketpilot.log` with the ticket ID, category, tools called, outcome and timestamp.

## Run the Agent Without the API

```bash
python agent_rag.py --demo    # three sample tickets
python agent_rag.py           # all sample tickets
python agent_rag.py --top-k   # compare top_k 1 and 3, no Groq calls
```

The first two commands overwrite `results_week3.json`.

## Known Limitations

- The email in a request is not verified, so anyone who knows it can ask about that customer's orders. Real use needs authentication.
- Confidence is a keyword heuristic, not a model probability.
- The eval set is small and written alongside the agent, so its score does not predict accuracy on new tickets.
- A cited policy shows it was retrieved, not that every sentence of the reply follows from it.
- The rate limit is kept in memory and resets on restart.
- Customer, order and policy data are fictional, and the date is fixed at 2026-12-27.
- Human escalation is simulated and does not notify a real support team.
- Drafted replies should be reviewed by a human before being sent.