"""Step 2: turn research notes into a fixed-shape brief (structured output).

`output_format=AccountBrief` makes the API constrain Claude's answer to the
Pydantic schema in schema.py, and the SDK hands back a validated object as
`parsed_output`. No tools here: the model may only use the notes it is given,
plus the list of allowed URLs.
"""
from typing import Any, Set, Tuple

import anthropic

from . import config
from .research import RefusedError
from .schema import AccountBrief

SYSTEM = """You write account briefs for a sales development rep.
Rules:
- Use ONLY the research notes provided. Do not add outside knowledge.
- Every snapshot fact and use case must cite a URL from the ALLOWED URLS list, copied exactly.
- If the notes do not support something, leave it out and add it to 'gaps'.
- Outreach drafts: plain English, specific to this company, no hype words, no links, no numbers that are not in your sourced facts.
  The email is under 120 words with one clear ask. The LinkedIn note is 300 characters or fewer.
- Rate confidence low/medium/high from how well-sourced the notes are."""


def write_brief(
    client: anthropic.Anthropic, company: str, website: str, persona: str, notes: str, seen_urls: Set[str]
) -> Tuple[AccountBrief, Any]:
    allowed = "\n".join(sorted(seen_urls)) or "(none)"
    prompt = (
        f"Company: {company}\nWebsite: {website}\nTarget persona: {persona or 'not specified'}\n\n"
        f"ALLOWED URLS:\n{allowed}\n\nRESEARCH NOTES:\n{notes}"
    )
    with client.beta.messages.stream(
        model=config.MODEL,
        max_tokens=config.MAX_TOKENS,
        betas=config.BETAS,
        fallbacks=config.FALLBACKS,
        thinking={"type": "adaptive"},
        output_config={"effort": config.BRIEF_EFFORT},
        output_format=AccountBrief,
        system=SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        response = stream.get_final_message()

    if response.stop_reason == "refusal":
        raise RefusedError(f"Brief refused: {getattr(response, 'stop_details', None)}")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Brief was cut off at max_tokens")
    brief = response.parsed_output
    if brief is None:
        raise RuntimeError("No structured brief came back")
    return brief, response.usage
