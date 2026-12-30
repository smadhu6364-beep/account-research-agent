"""One place for model settings, so every call uses the same ones."""
MODEL = "claude-opus-5-5"

# Server-side refusal fallback: if a safety classifier declines, the API re-runs
# the request on a fallback model it picks by refusal category.
BETAS = ["server-side-fallback-2026-07-01"]
FALLBACKS = "default"

# Opus 5.5 always thinks; effort sets how hard. Default is "medium", so set it.
RESEARCH_EFFORT = "high"   # research needs judgment about which sources to trust
BRIEF_EFFORT = "medium"    # turning notes into a schema is easier

# Server tools (run on Anthropic's side; no code of ours executes them).
WEB_TOOLS = [
    {"type": "web_search_20260318", "name": "web_search", "max_uses": 8},
    {"type": "web_fetch_20260318", "name": "web_fetch", "max_uses": 6},
]

MAX_TOKENS = 64000   # streaming, so a large ceiling is safe
MAX_RESUMES = 5      # cap on pause_turn resumes
