"""Offline tests for the guardrails and renderer. No API calls, no cost."""
from agent.checks import normalise_url, run_checks
from agent.render import to_markdown
from agent.schema import AccountBrief, Fact, OutreachDraft, UseCase

SEEN = {"https://www.example.com/about", "https://news.example.org/story?id=7"}


def make_brief(**over):
    data = dict(
        company="ExampleCo",
        website="https://example.com",
        one_liner="ExampleCo sells widgets.",
        snapshot=[
            Fact(claim="ExampleCo has 1,200 employees.", source_url="https://example.com/about/"),
            Fact(claim="It serves retailers.", source_url="https://example.com/about"),
            Fact(claim="It opened a Dublin office.", source_url="http://news.example.org/story"),
            Fact(claim="Revenue grew 40% in 2026.", source_url="https://news.example.org/story"),
        ],
        use_cases=[
            UseCase(title=f"UC{i}", why_this_company="x", evidence_url="https://example.com/about")
            for i in range(3)
        ],
        discovery_questions=[f"Q{i}?" for i in range(5)],
        outreach=OutreachDraft(
            email_subject="Your Dublin office",
            email_body="Saw ExampleCo grew 40% and opened in Dublin.",
            linkedin_note="Hi, saw the Dublin news.",
        ),
        gaps=[],
        confidence="medium",
    )
    data.update(over)
    return AccountBrief(**data)


def test_normalise_url_ignores_scheme_www_slash_query():
    assert normalise_url("https://www.Example.com/about/") == normalise_url("http://example.com/about")
    assert normalise_url("https://news.example.org/story?id=7") == "news.example.org/story"


def test_clean_brief_passes():
    report = run_checks(make_brief(), SEEN)
    assert report.passed, report.errors


def test_unseen_source_url_fails():
    bad = make_brief(snapshot=make_brief().snapshot + [Fact(claim="Made up.", source_url="https://fake.io/x")])
    report = run_checks(bad, SEEN)
    assert any("fake.io" in e for e in report.errors)


def test_invented_number_in_draft_fails():
    b = make_brief()
    b.outreach.email_body = "Congrats on 500 new customers."
    report = run_checks(b, SEEN)
    assert any("'500'" in e for e in report.errors)


def test_linkedin_limit():
    b = make_brief()
    b.outreach.linkedin_note = "a" * 301
    assert not run_checks(b, SEEN).passed


def test_counts_enforced():
    b = make_brief(discovery_questions=["Q?"] * 4)
    assert any("5 discovery" in e for e in run_checks(b, SEEN).errors)


def test_render_marks_drafts_and_status():
    b = make_brief()
    md = to_markdown(b, run_checks(b, SEEN), "claude-opus-5-5")
    assert "DRAFT ONLY" in md and "checks **PASSED**" in md and "(24/300)" in md
