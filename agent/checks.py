"""Guardrails that run in plain Python, with no AI involved.

The model is told to cite sources and not invent facts. These checks make sure
it actually did, so a made-up URL or number cannot reach a draft unnoticed.
"""
import re
from dataclasses import dataclass, field
from typing import List, Set
from urllib.parse import urlsplit

from .schema import AccountBrief

LINKEDIN_LIMIT = 300


@dataclass
class CheckReport:
    errors: List[str] = field(default_factory=list)    # brief should not be used as-is
    warnings: List[str] = field(default_factory=list)  # worth a human look

    @property
    def passed(self) -> bool:
        return not self.errors


def normalise_url(url: str) -> str:
    """Compare URLs loosely: ignore scheme, 'www.', trailing slash, query and fragment."""
    parts = urlsplit(url.strip())
    host = parts.netloc.lower().removeprefix("www.")
    path = parts.path.rstrip("/")
    return f"{host}{path}"


def _numbers(text: str) -> Set[str]:
    """Numbers that carry meaning (e.g. 25,000 / 40% / 3.5), ignoring single digits."""
    found = re.findall(r"\d[\d,.]*\d%?|\d{2,}%?", text)
    return {n.replace(",", "").rstrip(".") for n in found}


def run_checks(brief: AccountBrief, seen_urls: Set[str]) -> CheckReport:
    report = CheckReport()
    seen = {normalise_url(u) for u in seen_urls}

    # 1. Every fact and use case must cite a URL the research step actually saw.
    for i, fact in enumerate(brief.snapshot, 1):
        if normalise_url(fact.source_url) not in seen:
            report.errors.append(f"Snapshot fact {i} cites a URL not seen in research: {fact.source_url}")
    for i, uc in enumerate(brief.use_cases, 1):
        if normalise_url(uc.evidence_url) not in seen:
            report.errors.append(f"Use case {i} cites a URL not seen in research: {uc.evidence_url}")

    # 2. Section counts the brief promises.
    if len(brief.use_cases) != 3:
        report.errors.append(f"Expected 3 use cases, got {len(brief.use_cases)}")
    if len(brief.discovery_questions) != 5:
        report.errors.append(f"Expected 5 discovery questions, got {len(brief.discovery_questions)}")
    if len(brief.snapshot) < 4:
        report.warnings.append(f"Only {len(brief.snapshot)} sourced facts (target 4-8)")

    # 3. LinkedIn hard limit.
    note_len = len(brief.outreach.linkedin_note)
    if note_len > LINKEDIN_LIMIT:
        report.errors.append(f"LinkedIn note is {note_len} chars (limit {LINKEDIN_LIMIT})")

    # 4. No invented numbers: any number in the drafts must appear in a sourced fact.
    fact_numbers = set()
    for fact in brief.snapshot:
        fact_numbers |= _numbers(fact.claim)
    draft_text = " ".join([brief.outreach.email_subject, brief.outreach.email_body, brief.outreach.linkedin_note])
    for n in sorted(_numbers(draft_text) - fact_numbers):
        report.errors.append(f"Draft uses the number '{n}', which is not in any sourced fact")

    # 5. Drafts must not contain links (keeps first touches clean, avoids spam filters).
    if re.search(r"https?://", draft_text):
        report.warnings.append("Outreach draft contains a link")

    if brief.confidence == "low":
        report.warnings.append("Model rated its own confidence as low")
    return report
