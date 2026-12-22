import json
import re
from fastapi import FastAPI
from pydantic import ValidationError

app = FastAPI()

CONFIDENCE_THRESHOLD = 0.70

SYSTEM_PROMPT = """
You are a support ticket triage classifier.
Return ONLY valid JSON with no extra text or markdown fences.
Required keys:
- category: "billing" | "bug" | "access" | "feature_request"
- urgency: "low" | "medium" | "high"
- confidence_score: float between 0.0 and 1.0
- summary: plain text, maximum 20 words
"""


def mask_pii(text: str) -> str:
    text = re.sub(r"\b[\w\.-]+@[\w\.-]+\.\w+\b", "[EMAIL]", text)
    text = re.sub(r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b", "[CARD]", text)
    text = re.sub(r"\b\d{10,12}\b", "[PHONE]", text)
    return " ".join(text.split())


def safe_fallback(reason: str, confidence: float = 0.0) -> TriageResult:
    return TriageResult(
        category="bug",
        urgency="medium",
        confidence_score=confidence,
        needs_human_review=True,
        summary=reason[:120],
    )


def call_llm(cleaned_text: str) -> str:
    # Replace this stub with your OpenAI / Gemini / Anthropic SDK call with timeout=10s
    return json.dumps({
        "category": "billing",
        "urgency": "high",
        "confidence_score": 0.92,
        "summary": "Customer charged twice for monthly subscription and requests refund."
    })


@app.post("/triage", response_model=TriageResult)
def triage_ticket(ticket: TicketInput) -> TriageResult:
    cleaned = mask_pii(ticket.raw_text)

    if len(cleaned) < 5:
        return safe_fallback("Empty or unusable ticket text submitted for review.")

    try:
        raw_output = call_llm(f"{SYSTEM_PROMPT}\n\nTicket:\n{cleaned}")
        data = json.loads(raw_output)
        confidence = float(data.get("confidence_score", 0.0))

        result = TriageResult(
            category=data["category"],
            urgency=data["urgency"],
            confidence_score=confidence,
            needs_human_review=confidence < CONFIDENCE_THRESHOLD,
            summary=data.get("summary", ""),
        )
        return result

    except (TimeoutError, json.JSONDecodeError, KeyError, ValueError, ValidationError):
        return safe_fallback("Automatic triage failed; routed for human review.")
