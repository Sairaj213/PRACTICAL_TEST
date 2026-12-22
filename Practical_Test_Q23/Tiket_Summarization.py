import json

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


class TicketRequest(BaseModel):
    ticket_id: str = Field(min_length=1)
    text: str = Field(min_length=1)


class TicketSummaryResponse(BaseModel):
    ticket_id: str
    summary: str
    category: str
    priority: str
    fallback_used: bool


def build_prompt(ticket_id: str, text: str) -> str:
    return (
        "Summarize this support ticket and return only valid JSON with keys "
        "'summary', 'category', and 'priority'.\n"
        f"Ticket ID: {ticket_id}\n"
        f"Message: {text}"
    )


def call_llm(prompt: str) -> str:
    return json.dumps(
        {
            "summary": "User cannot log in after resetting password.",
            "category": "Authentication",
            "priority": "High",
        }
    )


def parse_llm_output(raw_output: str, original_text: str) -> tuple[dict, bool]:
    try:
        data = json.loads(raw_output)
        if not all(key in data for key in ("summary", "category", "priority")):
            raise ValueError("Missing required keys")
        return data, False
    except (json.JSONDecodeError, ValueError, TypeError):
        return {
            "summary": original_text[:120].strip(),
            "category": "General",
            "priority": "Medium",
        }, True


@app.post("/summarize-ticket", response_model=TicketSummaryResponse)
def summarize_ticket(ticket: TicketRequest):
    prompt = build_prompt(ticket.ticket_id, ticket.text)
    raw_response = call_llm(prompt)
    parsed, used_fallback = parse_llm_output(raw_response, ticket.text)

    return TicketSummaryResponse(
        ticket_id=ticket.ticket_id,
        summary=parsed["summary"],
        category=parsed["category"],
        priority=parsed["priority"],
        fallback_used=used_fallback,
    )
