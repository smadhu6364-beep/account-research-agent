"""Turn a validated brief + check report into a readable markdown file."""
from datetime import date

from .checks import CheckReport
from .schema import AccountBrief


def to_markdown(brief: AccountBrief, report: CheckReport, model: str) -> str:
    status = "PASSED" if report.passed else "FAILED (do not use without fixing)"
    lines = [
        f"# Account brief: {brief.company}",
        "",
        f"{brief.website} | generated {date.today().isoformat()} | model `{model}` | "
        f"confidence **{brief.confidence}** | checks **{status}**",
        "",
        f"> {brief.one_liner}",
        "",
        "## Snapshot",
    ]
    lines += [f"- {f.claim} ([source]({f.source_url}))" for f in brief.snapshot]

    lines += ["", "## AI use cases (ranked)"]
    for i, uc in enumerate(brief.use_cases, 1):
        lines.append(f"{i}. **{uc.title}**: {uc.why_this_company} ([evidence]({uc.evidence_url}))")

    lines += ["", "## Discovery questions"]
    lines += [f"{i}. {q}" for i, q in enumerate(brief.discovery_questions, 1)]

    o = brief.outreach
    lines += [
        "",
        "## Outreach drafts (DRAFT ONLY, nothing is sent)",
        "",
        f"**Email subject:** {o.email_subject}",
        "",
        o.email_body,
        "",
        f"**LinkedIn note ({len(o.linkedin_note)}/300):** {o.linkedin_note}",
        "",
        "## Gaps",
    ]
    lines += [f"- {g}" for g in brief.gaps] or ["- None reported"]

    lines += ["", "## Guardrail checks"]
    lines += [f"- ERROR: {e}" for e in report.errors]
    lines += [f"- Warning: {w}" for w in report.warnings]
    if not report.errors and not report.warnings:
        lines.append("- All checks passed")
    return "\n".join(lines) + "\n"
