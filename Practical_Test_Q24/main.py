import json
import os
from datetime import datetime
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()

API_TOKEN = os.getenv("API_TOKEN", "dev-secret-token")
history = []


class ClassifyRequest(BaseModel):
    text: str = Field(min_length=5)


class ClassifyResponse(BaseModel):
    id: int
    category: str
    confidence: float
    rationale: str
    created_at: str


def build_prompt(text: str) -> str:
    return (
        "Classify the support query into one of: 'Bug', 'Billing', or 'Feature Request'. "
        "Return only valid JSON with keys: category, confidence (0.0 to 1.0), and rationale (1 sentence).\n"
        f"Query: {text}"
    )


def call_llm(prompt: str) -> str:
    return json.dumps({
        "category": "Bug",
        "confidence": 0.91,
        "rationale": "User reports the app crashing after clicking checkout."
    })


def parse_output(raw: str) -> dict:
    try:
        data = json.loads(raw)
        valid_categories = {"Bug", "Billing", "Feature Request"}
        if data.get("category") not in valid_categories:
            raise ValueError("Invalid category")
        return {
            "category": data["category"],
            "confidence": float(data.get("confidence", 0.5)),
            "rationale": str(data.get("rationale", "No rationale provided."))
        }
    except (json.JSONDecodeError, ValueError, TypeError):
        return {
            "category": "Bug",
            "confidence": 0.0,
            "rationale": "Fallback used due to invalid model response."
        }


@app.post("/classify", response_model=ClassifyResponse)
def classify_ticket(payload: ClassifyRequest, authorization: str = Header(None)):
    if authorization != f"Bearer {API_TOKEN}":
        raise HTTPException(status_code=401, detail="Unauthorized")

    raw_response = call_llm(build_prompt(payload.text))
    result = parse_output(raw_response)

    record = {
        "id": len(history) + 1,
        **result,
        "created_at": datetime.utcnow().isoformat()
    }
    history.append(record)
    return record
