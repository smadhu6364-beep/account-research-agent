# Account Research Agent

Give it a company name and website. It researches the company on the open web with Claude, then writes a one-page **account brief** that a sales development rep (SDR/BDR) can use before a first call:

1. **Company snapshot**: what they sell, size signals, recent news. Every fact has a source URL.
2. **Three AI use cases**, ranked, each tied to something the company itself says.
3. **Five discovery questions** for a first call.
4. **Outreach drafts**: one short email and one LinkedIn note (300 characters max). These are drafts only, because the tool has no sending code at all.
5. **Gaps**: what it could not verify.

## How it works

```
company + website
      |
      v
[1] research.py   Claude Opus 5.5 + server-side web_search / web_fetch
      |           -> research notes + the list of URLs it actually opened/saw
      v
[2] brief.py      Claude turns the notes into a fixed JSON schema (structured output)
      |
      v
[3] checks.py     Python guardrails, no AI: every fact must cite a URL from step 1,
      |           the LinkedIn note must be <= 300 chars, and any number in a draft must appear in a sourced fact
      v
[4] render.py     markdown brief in out/<company>.md (+ raw JSON for audit)
```

Why there are two Claude calls and not one: the research call is free-form, so it can search, read and follow leads. The brief call is constrained to a schema, so the output is always the same shape. The guardrails then run in plain Python, which means a hallucinated source cannot slip through just because the model says it is fine.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt
ant auth login                    # or set ANTHROPIC_API_KEY
```

No keys are stored in this repo (`.env` is git-ignored).

## Run

```bash
python -m agent "Intercom" https://www.intercom.com --persona "Head of Support"
```

Output: `out/intercom.md` and `out/intercom.json`.

## Tests (offline, no API cost)

```bash
pytest -q
```

## Limits (honest)

- Web search results can be stale or wrong. The brief cites sources so a human can check them, so read them before you use the brief.
- "Size signals" come only from public pages, so no paid databases are used.
- The guardrails check that each fact cites a URL the agent actually saw. They cannot prove that the page says what the fact claims, so spot-check that part by hand (the eval does this).
- Each run costs real API money (Opus 5.5: $4 / $20 per million input/output tokens, plus web search fees).

## Eval

See `eval/` and the results table in `eval/RESULTS.md` (filled only from real runs).
