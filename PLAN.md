# Account Research -> Outreach Draft agent (proof project for the Anthropic BDR role)

Why: the Anthropic BDR posting (Dublin, job 5496910008) has "Examples of tools or workflows you've built with AI" as a minimum qualification. It also asks BDRs to "build agents and workflows the whole team can use" and to "use Claude to research accounts, prepare for calls". This project is a small, honest, working example of exactly that.

Status: PLAN ONLY (30 Dec 2026). Code to be built with Madhu, phase by phase, with a commit per phase as Madhu (no Claude trailers). Push to his GitHub only when he says.

## What it does (v1 scope)
Input: a company name + website (+ optional target persona, e.g. "Head of Data").
Output, one markdown "account brief":
1. **Company snapshot**: what they sell, size signals, recent news. Every claim has a source URL.
2. **Likely AI use cases**: 3 ranked ideas tied to the company's own words (e.g. support volume, analytics team, regulated data).
3. **Discovery questions**: 5 sharp questions for a first call.
4. **Outreach draft**: one short email + one LinkedIn note (<= 300 chars), personalised, with no invented facts. Marked DRAFT; never sent.
5. **Confidence + gaps**: what it couldn't verify.

## Build (Claude API, Python)
- Model: `claude-opus-5-5`, adaptive thinking, streaming. Server-side web search/fetch tools for research; structured output (JSON schema) for the brief, rendered to markdown.
- Auth: `ant auth login` (or ANTHROPIC_API_KEY). No keys in the repo.
- Guardrails: a source URL is required for every factual line; the agent must say "not found" rather than guess; drafts are only written to files (no email/LinkedIn sending code at all).
- Eval: 10 public companies (Irish mix: e.g. Stripe, Intercom, Workhuman, Fenergo, Flutter, AIB, Ryanair, Kerry, Version 1, Wayflyer). Score each brief on factual accuracy (spot-check sources), specificity (no generic lines), and time saved vs manual (Madhu times one manual brief as the baseline).

## Phases (one commit each)
1. Repo skeleton + README (goal, how to run, limits)
2. Research step (web search + fetch) -> raw notes with sources
3. Brief generator (structured output) -> markdown
4. Outreach drafts + "no invented facts" checks
5. Eval on 10 companies + results table (baseline = Madhu's manual time)
6. Demo GIF + 1-page write-up for the portfolio (madhu.is-a.dev) and the CV line

## CV / interview line (fill in ONLY after the eval gives real numbers)
"Built a Claude-based account-research agent that produces sourced briefs and outreach drafts for [N] companies; cut research time from [X] min to [Y] min per account in a [N]-company test."

## Facts needed from Madhu (not invented)
- Real outreach numbers (Trewox emails sent / replies / meetings / clients), Thomas Cook targets, if any.
