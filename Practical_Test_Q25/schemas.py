from typing import Literal
from pydantic import BaseModel, Field, field_validator


class TicketInput(BaseModel):
    ticket_id: str = Field(min_length=1)
    raw_text: str = Field(default="")


class TriageResult(BaseModel):
    category: Literal["billing", "bug", "access", "feature_request"]
    urgency: Literal["low", "medium", "high"]
    confidence_score: float = Field(ge=0.0, le=1.0)
    needs_human_review: bool
    summary: str

    @field_validator("summary")
    @classmethod
    def check_word_limit(cls, v: str) -> str:
        words = v.strip().split()
        if len(words) > 20:
            return " ".join(words[:20])
        return v.strip()
