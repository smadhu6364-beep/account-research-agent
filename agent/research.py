"""Step 1: research the company on the open web.

Claude gets two server-side tools, web_search and web_fetch. They run on
Anthropic's infrastructure, so there is no tool loop to write here: one request
can search, read pages and write notes. We also collect every URL that came
back from a search or fetch, because checks.py later demands that each fact in
the brief cites one of these URLs.
"""
from dataclasses import dataclass, field
from typing import Any, List, Optional, Set

import anthropic

from . import config

SYSTEM = """You are a careful B2B account researcher preparing a sales rep for a first call.
Rules:
- Use web_search and web_fetch. Prefer the company's own site, its newsroom, filings and reputable press.
- Write notes as short bullet points. Put the source URL at the end of every bullet.
- Only state what a source says. If you cannot find something, write "NOT FOUND: <what>" instead of guessing.
- Note dates for news so staleness is visible."""


class RefusedError(RuntimeError):
    """The whole fallback chain declined the request."""


@dataclass
class ResearchResult:
    notes: str
    seen_urls: Set[str] = field(default_factory=set)
    usage: List[Any] = field(default_factory=list)
    served_by: str = config.MODEL


def collect_urls(content: list) -> Set[str]:
    """Pull URLs out of search results, fetch results and citations in a response."""
    urls: Set[str] = set()
    for block in content:
        btype = getattr(block, "type", None)
        if btype == "web_search_tool_result" and isinstance(block.content, list):
            # Success = a list of results. An error is a single object, so skip it.
            urls.update(r.url for r in block.content if getattr(r, "url", None))
        elif btype == "web_fetch_tool_result":
            url = getattr(block.content, "url", None)  # error objects have no url
            if url:
                urls.add(url)
        elif btype == "text":
            for cite in getattr(block, "citations", None) or []:
                if getattr(cite, "url", None):
                    urls.add(cite.url)
    return urls


def _stream_once(client: anthropic.Anthropic, messages: list, container: Optional[str]):
    kwargs = dict(
        model=config.MODEL,
        max_tokens=config.MAX_TOKENS,
        betas=config.BETAS,
        fallbacks=config.FALLBACKS,
        thinking={"type": "adaptive"},
        output_config={"effort": config.RESEARCH_EFFORT},
        system=SYSTEM,
        tools=config.WEB_TOOLS,
        messages=messages,
    )
    if container:
        kwargs["container"] = container
    with client.beta.messages.stream(**kwargs) as stream:
        return stream.get_final_message()


def research(client: anthropic.Anthropic, company: str, website: str, persona: str = "") -> ResearchResult:
    ask = (
        f"Research {company} ({website}) for a first sales call"
        + (f" with their {persona}" if persona else "")
        + ". Cover: what they sell and to whom; size signals (employees, offices, funding or revenue if public); "
        "news from the last 12 months; signs of AI, data or customer-support work (job posts, blog posts, product pages); "
        "anything that hints at pain points. End with a 'NOT FOUND' list."
    )
    messages: list = [{"role": "user", "content": ask}]
    seen: Set[str] = set()
    usage: List[Any] = []
    container: Optional[str] = None

    response = _stream_once(client, messages, container)
    for _ in range(config.MAX_RESUMES + 1):
        seen |= collect_urls(response.content)
        usage.append(response.usage)
        if getattr(response, "container", None):
            container = response.container.id  # keep files across a resumed turn
        if response.stop_reason != "pause_turn":
            break
        # Long server-tool turn paused: send it back unchanged and the server resumes.
        messages.append({"role": "assistant", "content": response.content})
        response = _stream_once(client, messages, container)
    else:
        raise RuntimeError("Research turn still paused after the resume cap")

    if response.stop_reason == "refusal":
        raise RefusedError(f"Research refused: {getattr(response, 'stop_details', None)}")

    # Notes = all text the model wrote across the (possibly resumed) turn.
    texts = [b.text for m in messages if m["role"] == "assistant" for b in m["content"] if b.type == "text"]
    texts += [b.text for b in response.content if b.type == "text"]
    return ResearchResult(notes="\n".join(texts).strip(), seen_urls=seen, usage=usage, served_by=response.model)
