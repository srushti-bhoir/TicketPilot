"""FastAPI wrapper. Run: uvicorn api:app --reload"""
import time
from collections import defaultdict, deque

import groq
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from triage import triage

app = FastAPI(title="TicketPilot")
LIMIT, WINDOW = 10, 60  # tickets per minute per client
hits = defaultdict(deque)
_client = None


class Ticket(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    id: int | str | None = None
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=4000)
    email: str = Field("", max_length=200)
    order_id: str = Field("", max_length=20)


class Batch(BaseModel):
    tickets: list[Ticket] = Field(min_length=1, max_length=LIMIT)


def get_client():
    global _client
    if _client is None:
        try:
            _client = groq.Groq(timeout=20, max_retries=2)
        except groq.GroqError:
            raise HTTPException(503, "Model service is not configured. Set GROQ_API_KEY.")
    return _client


def check_rate(request, cost=1):
    now = time.monotonic()
    recent = hits[request.client.host]
    while recent and now - recent[0] >= WINDOW:
        recent.popleft()
    if len(recent) + cost > LIMIT:
        raise HTTPException(429, "Rate limit reached. Try again in a minute.")
    recent.extend([now] * cost)


def safe_triage(ticket, client):
    """Turn every failure into a clear error instead of a crash."""
    try:
        return triage(ticket.model_dump(), client)
    except groq.APITimeoutError:
        raise HTTPException(504, "The model took too long to respond.")
    except groq.RateLimitError:
        raise HTTPException(503, "Model quota reached. Try again later.")
    except groq.APIError:
        raise HTTPException(502, "The model service returned an error.")
    except Exception as error:
        print(f"triage failed: {error!r}")
        raise HTTPException(500, "Triage failed. Please send this ticket to a human.")


@app.exception_handler(RequestValidationError)
def invalid_request(request, exc):
    details = [f"{'.'.join(map(str, e['loc'][1:])) or 'body'}: {e['msg']}" for e in exc.errors()]
    return JSONResponse({"error": "invalid request", "details": details}, status_code=422)


@app.post("/triage")
def triage_one(ticket: Ticket, request: Request, client=Depends(get_client)):
    check_rate(request)
    return safe_triage(ticket, client)


@app.post("/triage/batch")
def triage_batch(batch: Batch, request: Request, client=Depends(get_client)):
    check_rate(request, len(batch.tickets))
    start, results = time.perf_counter(), []
    for ticket in batch.tickets:
        began = time.perf_counter()
        try:
            result = safe_triage(ticket, client)
        except HTTPException as error:
            result = {"ticket_id": str(ticket.id), "error": error.detail}
        results.append({**result, "seconds": round(time.perf_counter() - began, 2)})
    return {"total_seconds": round(time.perf_counter() - start, 2), "results": results}
