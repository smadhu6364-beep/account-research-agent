"""The shape of an account brief.

Pydantic models do two jobs here:
1. They become the JSON schema Claude must fill in (structured output), so the
   brief always has the same sections.
2. They validate the JSON that comes back before anything else touches it.
"""
from typing import List, Literal

from pydantic import BaseModel, Field


class Fact(BaseModel):
    """One factual claim about the company, with the page it came from."""
    claim: str = Field(description="One short factual sentence about the company.")
    source_url: str = Field(description="URL of the page that states this. Must be a URL seen during research.")


class UseCase(BaseModel):
    title: str
    why_this_company: str = Field(description="Tie it to something the company itself says or does.")
    evidence_url: str = Field(description="URL backing the 'why'. Must be a URL seen during research.")


class OutreachDraft(BaseModel):
    email_subject: str
    email_body: str = Field(description="Under 120 words. Plain, specific, one clear ask.")
    linkedin_note: str = Field(description="Connection note, 300 characters or fewer.")


class AccountBrief(BaseModel):
    company: str
    website: str
    one_liner: str = Field(description="What the company sells, in one sentence.")
    snapshot: List[Fact] = Field(description="4-8 sourced facts: products, customers, size signals, recent news.")
    use_cases: List[UseCase] = Field(description="Exactly 3, ranked best first.")
    discovery_questions: List[str] = Field(description="Exactly 5 questions for a first call.")
    outreach: OutreachDraft
    gaps: List[str] = Field(description="Things that could not be verified. Empty list if none.")
    confidence: Literal["low", "medium", "high"]
