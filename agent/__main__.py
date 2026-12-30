"""Command line: python -m agent "Company" https://site --persona "Head of X"."""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import anthropic

from . import config
from .brief import write_brief
from .checks import run_checks
from .render import to_markdown
from .research import RefusedError, research


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Sourced account brief + outreach drafts (drafts are never sent).")
    ap.add_argument("company")
    ap.add_argument("website")
    ap.add_argument("--persona", default="")
    ap.add_argument("--out", default="out")
    args = ap.parse_args(argv)

    client = anthropic.Anthropic()  # ANTHROPIC_API_KEY or an `ant auth login` profile
    started = time.time()
    try:
        print(f"[1/3] Researching {args.company} ...", flush=True)
        res = research(client, args.company, args.website, args.persona)
        print(f"      {len(res.seen_urls)} source URLs seen", flush=True)

        print("[2/3] Writing brief ...", flush=True)
        brief, brief_usage = write_brief(client, args.company, args.website, args.persona, res.notes, res.seen_urls)
    except RefusedError as e:
        print(f"Refused: {e}", file=sys.stderr)
        return 2
    except anthropic.AuthenticationError:
        print("Not signed in. Run `ant auth login` or set ANTHROPIC_API_KEY.", file=sys.stderr)
        return 3
    except anthropic.RateLimitError:
        print("Rate limited after retries. Try again later.", file=sys.stderr)
        return 4
    except anthropic.APIStatusError as e:
        print(f"API error {e.status_code}: {e.message}", file=sys.stderr)
        return 5
    except anthropic.APIConnectionError:
        print("Network error.", file=sys.stderr)
        return 6

    print("[3/3] Running guardrail checks ...", flush=True)
    report = run_checks(brief, res.seen_urls)
    seconds = round(time.time() - started)

    out = Path(args.out)
    out.mkdir(exist_ok=True)
    name = slug(args.company)
    (out / f"{name}.md").write_text(to_markdown(brief, report, res.served_by), encoding="utf-8")
    usage = res.usage + [brief_usage]
    (out / f"{name}.json").write_text(
        json.dumps(
            {
                "brief": brief.model_dump(),
                "seen_urls": sorted(res.seen_urls),
                "checks": {"errors": report.errors, "warnings": report.warnings},
                "seconds": seconds,
                "input_tokens": sum(getattr(u, "input_tokens", 0) or 0 for u in usage),
                "output_tokens": sum(getattr(u, "output_tokens", 0) or 0 for u in usage),
                "model": config.MODEL,
                "served_by": res.served_by,
                "research_notes": res.notes,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    status = "PASSED" if report.passed else f"FAILED ({len(report.errors)} errors)"
    print(f"Done in {seconds}s. Checks {status}. Wrote {out / (name + '.md')}")
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
