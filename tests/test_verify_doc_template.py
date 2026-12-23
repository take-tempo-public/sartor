"""Tests for scripts/verify_doc_template.py's pure validation logic."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, replace
from pathlib import Path

import pytest

from scripts.verify_doc_template import (
    GENERATED_LINE_CHECKERS,
    Heading,
    append_ledger_event,
    check_generated_lines,
    check_verbatim,
    fingerprint,
    generated_line_kinds,
    heading_pattern,
    latest_generated_fingerprint,
    main,
    match_headings,
    parse_headings,
    read_ledger,
    required_headings,
    stamp_commit,
    validate,
    verbatim_sections,
)

_REPO_ROOT = Path(__file__).resolve().parent.parent

_TEMPLATE = """# Template title

## Documents to read
<!-- verbatim -->
Read AGENTS.md first.
Read the failure patterns doc.

## What just landed on `<!-- base-branch -->`

<!-- fill in per branch -->

## Binding rules
<!-- verbatim -->
1. Evidence before mechanism.
2. Durable before deep.
"""

_WELL_FORMED_DOC = (
    "# B06 handoff\n\n"
    "## Documents to read\n"
    "Read AGENTS.md first.\n"
    "Read the failure patterns doc.\n\n"
    "## What just landed on `main`\n\ncommit abc123\n\n"
    "## Binding rules\n"
    "1. Evidence before mechanism.\n"
    "2. Durable before deep.\n"
)


class TestParseHeadings:
    def test_extracts_headings_with_level_and_text(self) -> None:
        headings = parse_headings(_TEMPLATE)
        assert headings[0] == Heading(level=1, text="Template title", line=0)
        assert headings[1].text == "Documents to read"
        assert headings[1].level == 2

    def test_skips_headings_inside_fenced_code_blocks(self) -> None:
        content = "# Real heading\n\n```\n# Not a heading\n```\n\n## Also real\n"
        headings = parse_headings(content)
        assert [h.text for h in headings] == ["Real heading", "Also real"]


class TestHeadingPattern:
    def test_literal_text_matches_itself_only(self) -> None:
        pattern = heading_pattern("Documents to read")
        assert pattern.match("Documents to read")
        assert not pattern.match("Documents to read more")

    def test_placeholder_span_matches_anything(self) -> None:
        pattern = heading_pattern("What just landed on `<!-- base-branch -->`")
        assert pattern.match("What just landed on `main`")
        assert pattern.match("What just landed on `b06-freshrss`")
        assert not pattern.match("What just landed on nothing at all")


class TestRequiredHeadings:
    def test_excludes_the_title_heading(self) -> None:
        required = required_headings(parse_headings(_TEMPLATE))
        assert all(h.level >= 2 for h in required)
        assert "Template title" not in [h.text for h in required]


class TestMatchHeadings:
    def test_matches_headings_present_in_order(self) -> None:
        template_headings = required_headings(parse_headings(_TEMPLATE))
        doc_headings = parse_headings(_WELL_FORMED_DOC)
        matches, errors = match_headings(template_headings, doc_headings)
        assert errors == []
        assert all(m is not None for m in matches)

    def test_reports_missing_headings(self) -> None:
        template_headings = required_headings(parse_headings(_TEMPLATE))
        doc = (
            "# B06 handoff\n\n## Documents to read\n"
            "Read AGENTS.md first.\nRead the failure patterns doc.\n"
        )
        doc_headings = parse_headings(doc)
        _matches, errors = match_headings(template_headings, doc_headings)
        assert len(errors) == 2
        assert any("What just landed" in e for e in errors)
        assert any("Binding rules" in e for e in errors)

    def test_reports_out_of_order_heading(self) -> None:
        template_headings = required_headings(parse_headings(_TEMPLATE))
        # "Binding rules" appears before "What just landed" -- out of order.
        doc = (
            "# B06 handoff\n\n"
            "## Documents to read\nRead AGENTS.md first.\nRead the failure patterns doc.\n\n"
            "## Binding rules\n1. Evidence before mechanism.\n2. Durable before deep.\n\n"
            "## What just landed on `main`\n\n"
        )
        doc_headings = parse_headings(doc)
        _matches, errors = match_headings(template_headings, doc_headings)
        assert any("Binding rules" in e for e in errors)


class TestVerbatimSections:
    def test_extracts_body_after_marker(self) -> None:
        headings = parse_headings(_TEMPLATE)
        sections = verbatim_sections(_TEMPLATE, headings)
        assert sections[1] == "Read AGENTS.md first.\nRead the failure patterns doc."

    def test_skips_sections_without_marker(self) -> None:
        headings = parse_headings(_TEMPLATE)
        sections = verbatim_sections(_TEMPLATE, headings)
        assert 2 not in sections


class TestCheckVerbatim:
    def test_byte_identical_section_passes(self) -> None:
        template_headings = required_headings(parse_headings(_TEMPLATE))
        doc_headings = parse_headings(_WELL_FORMED_DOC)
        matches, _errors = match_headings(template_headings, doc_headings)
        errors = check_verbatim(
            _WELL_FORMED_DOC, _TEMPLATE, template_headings, doc_headings, matches
        )
        assert errors == []

    def test_modified_verbatim_section_fails(self) -> None:
        template_headings = required_headings(parse_headings(_TEMPLATE))
        doc = (
            "# B06 handoff\n\n"
            "## Documents to read\n"
            "Read AGENTS.md first.\n\n"  # dropped the second line -- corruption
            "## What just landed on `main`\n\ncommit abc123\n\n"
            "## Binding rules\n"
            "1. Evidence before mechanism.\n"
            "2. Durable before deep.\n"
        )
        doc_headings = parse_headings(doc)
        matches, _errors = match_headings(template_headings, doc_headings)
        errors = check_verbatim(doc, _TEMPLATE, template_headings, doc_headings, matches)
        assert len(errors) == 1
        assert "Documents to read" in errors[0]

    def test_trailing_whitespace_is_ignored(self) -> None:
        template_headings = required_headings(parse_headings(_TEMPLATE))
        doc = _WELL_FORMED_DOC.replace("Read AGENTS.md first.", "Read AGENTS.md first.   ")
        doc_headings = parse_headings(doc)
        matches, _errors = match_headings(template_headings, doc_headings)
        errors = check_verbatim(doc, _TEMPLATE, template_headings, doc_headings, matches)
        assert errors == []


class TestValidate:
    def test_well_formed_doc_has_no_errors(self) -> None:
        assert validate(_WELL_FORMED_DOC, _TEMPLATE) == []

    def test_missing_sections_are_all_reported(self) -> None:
        # Two headings missing entirely, plus the present "Documents to read"
        # section is itself truncated (missing its second verbatim line) --
        # three independent errors, none masking another.
        doc = "# B06 handoff\n\n## Documents to read\nRead AGENTS.md first.\n"
        errors = validate(doc, _TEMPLATE)
        assert len(errors) == 3


class TestFingerprint:
    def test_returns_12_char_hex_and_is_stable(self, tmp_path: Path) -> None:
        doc = tmp_path / "doc.md"
        doc.write_text("hello world", encoding="utf-8")
        fp = fingerprint(doc)
        assert len(fp) == 12
        assert fp == fingerprint(doc)

    def test_changes_when_content_changes(self, tmp_path: Path) -> None:
        doc = tmp_path / "doc.md"
        doc.write_text("hello world", encoding="utf-8")
        before = fingerprint(doc)
        doc.write_text("hello world!", encoding="utf-8")
        assert fingerprint(doc) != before

    def test_crlf_and_lf_checkouts_of_the_same_content_match(self, tmp_path: Path) -> None:
        # Regression: a Windows checkout with core.autocrlf=true rewrites a git
        # blob's LF endings to CRLF on disk. The fingerprint must be blind to
        # that, or a doc validated at generation time on one checkout style
        # spuriously "changes" when read back on the other.
        lf_doc = tmp_path / "lf.md"
        crlf_doc = tmp_path / "crlf.md"
        lf_doc.write_bytes(b"line one\nline two\n")
        crlf_doc.write_bytes(b"line one\r\nline two\r\n")
        assert fingerprint(lf_doc) == fingerprint(crlf_doc)


class TestLedger:
    def test_append_then_read_round_trips(self, tmp_path: Path) -> None:
        ledger_dir = tmp_path / "ledger"
        record = {
            "event": "generated",
            "doc": "docs/dev/handoffs/b06.md",
            "session": "sess-1",
            "branch": "b06-freshrss",
            "commit": "abc1234",
            "actor": "Cooksey",
            "agent": "anthropic/claude-sonnet-5",
            "ts": "2026-07-18T00:00:00Z",
            "fingerprint": "deadbeef0000",
        }
        append_ledger_event(ledger_dir, "sess-1", record)
        assert read_ledger(ledger_dir) == [record]

    def test_shards_by_session(self, tmp_path: Path) -> None:
        ledger_dir = tmp_path / "ledger"
        append_ledger_event(ledger_dir, "sess-a", {"event": "generated", "doc": "x.md", "ts": "t"})
        append_ledger_event(ledger_dir, "sess-b", {"event": "consumed", "doc": "x.md", "ts": "t"})
        shard_names = sorted(p.name for p in ledger_dir.glob("*.jsonl"))
        assert shard_names == ["sess-a.jsonl", "sess-b.jsonl"]
        assert len(read_ledger(ledger_dir)) == 2

    def test_missing_ledger_dir_returns_empty(self, tmp_path: Path) -> None:
        assert read_ledger(tmp_path / "does-not-exist") == []

    def test_appended_shard_bytes_are_lf_only(self, tmp_path: Path) -> None:
        """**The RED for the CRLF ledger class (fix/n1-invoker-context-budget).**

        `append_ledger_event` opened the shard in text mode with no `newline=` argument,
        so on Windows every appended row's `\\n` was translated to CRLF in the WORKING
        TREE. Observed live: this very branch's session shard carried 1 CR byte written
        by `--event consumed` (dossier: docs/dev/diagnosis/n1-invoker-context-budget.md).
        """
        ledger_dir = tmp_path / "ledger"
        append_ledger_event(ledger_dir, "sess-lf", {"event": "generated", "doc": "x.md", "ts": "t"})
        raw = (ledger_dir / "sess-lf.jsonl").read_bytes()
        assert b"\r" not in raw, f"appended ledger row carries CR bytes: {raw!r}"


def _cr_offenders(paths: list[Path]) -> list[str]:
    """Return the ledger shards whose WORKING-TREE bytes contain a CR.

    Deliberately a local mirror of tests/test_n1_pipeline.py::_cr_offenders rather than a
    cross-test-module import — same two lines, no coupling between test modules.
    """
    return [p.name for p in paths if b"\r" in p.read_bytes()]


class TestLedgerWorkingTreeBytes:
    """fix/n1-invoker-context-budget: the CRLF class is a WORKING-TREE defect.

    Mirrors tests/test_n1_pipeline.py::TestWorkflowWorkingTreeBytes (S3), widened to the
    provenance-ledger shards: `.gitattributes` pins `*.jsonl` at CHECKOUT, but both
    ledger writers append AFTER checkout, and until this branch they emitted platform
    line endings — a shard carried CR bytes in the working tree on three separate
    sessions (2026-08-13 ×2, 2026-08-14) while every committed blob was clean. This
    sweep makes the class fail closed in the gate's pytest step instead of surfacing as
    unexplained working-tree drift during a pipeline run's step-6 assertion.
    """

    def test_checker_flags_synthetic_cr(self, tmp_path: Path) -> None:
        crlf = tmp_path / "crlf.jsonl"
        crlf.write_bytes(b'{"event": "compacted"}\r\n')
        clean = tmp_path / "clean.jsonl"
        clean.write_bytes(b'{"event": "compacted"}\n')
        assert _cr_offenders([crlf, clean]) == ["crlf.jsonl"], (
            "the checker itself must flag a CR byte -- if this fails, the "
            "real-tree assertion below proves nothing"
        )

    def test_ledger_shards_are_cr_free_in_the_working_tree(self) -> None:
        shards = sorted((_REPO_ROOT / "docs" / "dev" / "ledger").glob("*.jsonl"))
        assert shards, "no ledger shards found -- the glob itself is broken"
        offenders = _cr_offenders(shards)
        assert offenders == [], (
            f"CR bytes in working-tree ledger shard(s) {offenders}: a ledger writer is "
            "emitting platform line endings again (see "
            "docs/dev/diagnosis/n1-invoker-context-budget.md). Fix the writer, then "
            "re-normalize the shard bytes (\\r\\n -> \\n; content is unchanged)."
        )


_LEDGER_APPEND_WRITERS = {
    "scripts/enforcement/adapters/claude_context_hook.py",
    "scripts/verify_doc_template.py",
    "scripts/enforcement/plan_gate.py",  # the plan-archived receipt (was a bash helper)
    "scripts/wiki_freshness.py",  # docs/wiki/coverage.jsonl, the wiki coverage ledger (item 98)
}


def _append_open_args(text: str) -> list[str]:
    """Arg text of every append-mode open() call in `text`.

    `[^)]*` spans newlines, so a call broken across lines is matched whole -- which
    matters, because the writer this check was authored for is formatted that way.
    """
    return [
        m.group(1)
        for m in re.finditer(r"\bopen\(([^)]*)\)", text)
        if re.search(r"""["']a["']""", m.group(1))
    ]


def _discover_ledger_appenders() -> set[str]:
    found = set()
    for sub, patterns in (("scripts", ("*.py",)), ("hooks", ("*.sh", "*.py"))):
        for pattern in patterns:
            for path in (_REPO_ROOT / sub).rglob(pattern):
                text = path.read_text(encoding="utf-8", errors="replace")
                if "ledger" in text and _append_open_args(text):
                    found.add(path.relative_to(_REPO_ROOT).as_posix())
    return found


class TestLedgerWritersPinLf:
    """The WRITER-side half of the CRLF class -- fifth instance, run-6 preflight.

    TestLedgerWorkingTreeBytes above catches a shard that already carries CR bytes.
    It cannot stop a NEW writer from shipping without `newline="\\n"`, which is
    exactly how the class recurred: the fix that covered the two Python writers
    missed `hooks/lib/retire-approved-plan.sh`, whose `plan-archived` receipt put a
    CR byte in a fresh session's shard and would have failed gate #1 mid-run.

    Curated list + discovery scan, mirroring the egress-allowlist dual check: the
    list alone rots silently, the scan alone cannot say which writers are known.
    """

    def test_matcher_finds_a_synthetic_append_open(self) -> None:
        multiline = 'x.open(\n    "a", encoding="utf-8", newline="\\n"\n)'
        assert _append_open_args(multiline), (
            "the matcher must find a call broken across lines -- if this fails, the "
            "per-writer assertion below passes vacuously"
        )
        assert _append_open_args('x.open("r", encoding="utf-8")') == [], (
            "the matcher must ignore read-mode opens"
        )

    def test_every_known_ledger_writer_pins_lf(self) -> None:
        for rel in sorted(_LEDGER_APPEND_WRITERS):
            path = _REPO_ROOT / rel
            assert path.exists(), f"{rel} is on the ledger-writer list but does not exist"
            calls = _append_open_args(path.read_text(encoding="utf-8"))
            assert calls, (
                f"no append-mode open() found in {rel} -- either the writer moved or "
                "the matcher broke; a silent zero here is a vacuous pass"
            )
            for args in calls:
                assert 'newline="\\n"' in args, (
                    f'{rel} appends in text mode without newline="\\n": on Windows '
                    "that translates \\n to \\r\\n and puts CR bytes in the working "
                    "tree, which TestLedgerWorkingTreeBytes then fails the gate on."
                )

    def test_no_unregistered_ledger_appender(self) -> None:
        discovered = _discover_ledger_appenders()
        unregistered = discovered - _LEDGER_APPEND_WRITERS
        assert unregistered == set(), (
            f"new ledger-appending writer(s) {sorted(unregistered)} are not on "
            "_LEDGER_APPEND_WRITERS. Add them to the list AND confirm each passes "
            'newline="\\n" -- an unlisted writer is how this class reached a fifth '
            "instance."
        )


class TestLatestGeneratedFingerprint:
    def test_returns_none_when_no_generated_event(self) -> None:
        assert latest_generated_fingerprint([], "doc.md") is None

    def test_returns_most_recent_by_timestamp(self) -> None:
        records = [
            {
                "doc": "doc.md",
                "event": "generated",
                "ts": "2026-07-17T00:00:00Z",
                "fingerprint": "old",
            },
            {
                "doc": "doc.md",
                "event": "generated",
                "ts": "2026-07-18T00:00:00Z",
                "fingerprint": "new",
            },
            {
                "doc": "other.md",
                "event": "generated",
                "ts": "2026-07-19T00:00:00Z",
                "fingerprint": "irrelevant",
            },
        ]
        assert latest_generated_fingerprint(records, "doc.md") == "new"

    def test_ignores_non_generated_events(self) -> None:
        records = [
            {
                "doc": "doc.md",
                "event": "consumed",
                "ts": "2026-07-19T00:00:00Z",
                "fingerprint": "x",
            },
        ]
        assert latest_generated_fingerprint(records, "doc.md") is None


class TestRealTemplate:
    def test_agent_handoff_template_has_the_four_named_verbatim_sections(self) -> None:
        """Regression bridge to the real template: its own intro paragraph names
        exactly these four sections as copied verbatim into every handoff."""
        template_path = _REPO_ROOT / "docs" / "dev" / "AGENT_HANDOFF_TEMPLATE.md"
        content = template_path.read_text(encoding="utf-8")
        headings = parse_headings(content)
        sections = verbatim_sections(content, headings)
        verbatim_titles = {headings[i].text for i in sections}
        assert verbatim_titles == {
            "Documents to read before any tool call (in this order)",
            "Binding rules — no discretion (copy verbatim — MANDATORY in every handoff)",
            "Hard constraints (copy verbatim — do not shorten)",
            "Branch close-out checklist (do in this order before closing the window)",
        }

    def test_the_c11_recurrence_section_is_required_of_every_handoff(self) -> None:
        """Charter **C-11**'s enforcement (M4), and the reason it is not merely advice.

        `required_headings()` selects every `##`-or-deeper heading with no allowlist, and
        `match_headings()` demands each one be present *in relative order*. So the mere
        presence of this section in the template is what makes a handoff lacking it a hard
        `failed` — no code in `verify_doc_template.py` names it specially, and none needs to.

        Deliberately **not** a `<!-- verbatim -->` section: its content is per-session (what
        recurred, what mechanism was built), not boilerplate to reproduce byte-for-byte.
        What is enforced is that the question gets answered at all.

        **Stated limit (C-0):** this forces the question to be answered. It cannot check the
        answer is true, or that the named mechanism exists.
        """
        template_path = _REPO_ROOT / "docs" / "dev" / "AGENT_HANDOFF_TEMPLATE.md"
        content = template_path.read_text(encoding="utf-8")
        required = required_headings(parse_headings(content))
        titles = [h.text for h in required]
        assert "Recurrences observed this session → guardrail authored" in titles

    def test_a_handoff_missing_the_c11_section_is_rejected(self) -> None:
        """The teeth, asserted directly: strip the section, validation must fail.

        Without this, the test above would only prove the heading exists in the template —
        not that its absence from a handoff is actually caught.
        """
        template_path = _REPO_ROOT / "docs" / "dev" / "AGENT_HANDOFF_TEMPLATE.md"
        template = template_path.read_text(encoding="utf-8")
        # A "handoff" that reproduces the template exactly, minus the C-11 section.
        doc = template.replace("## Recurrences observed this session → guardrail authored", "")
        errors = validate(doc, template)
        assert any("Recurrences observed this session" in e for e in errors), errors


# --- a section's line limit (charter W-1.4 as amended 2026-12-15, the carried ledger) ---

_LIMIT_TEMPLATE = (
    "# Template\n\n## Rules\n<!-- verbatim -->\nRule one.\n\n"
    "## Carried\n\n<!-- max-lines: 3 -->\n<!-- guidance the doc does not copy -->\n\n"
    "## After\n\nfree\n"
)


def _limited_doc(carried_lines: list[str]) -> str:
    body = "\n".join(carried_lines)
    return f"# Doc\n\n## Rules\nRule one.\n\n## Carried\n\n{body}\n\n## After\n\nfree\n"


class TestSectionLineLimit:
    def test_a_section_over_its_limit_is_refused(self) -> None:
        errors = validate(_limited_doc(["- a", "- b", "- c", "- d"]), _LIMIT_TEMPLATE)
        assert len(errors) == 1, errors
        assert "## Carried" in errors[0]
        assert "4 lines" in errors[0]
        assert "limit 3" in errors[0]

    def test_a_section_at_its_limit_passes(self) -> None:
        assert validate(_limited_doc(["- a", "- b", "- c"]), _LIMIT_TEMPLATE) == []

    def test_blank_lines_do_not_count(self) -> None:
        assert validate(_limited_doc(["- a", "", "- b", "", "", "- c"]), _LIMIT_TEMPLATE) == []

    def test_deeper_headings_inside_the_section_count(self) -> None:
        """A `###` block inside the section is part of it: copying blocks under
        sub-headings is exactly the growth the limit exists to stop."""
        errors = validate(_limited_doc(["### Block", "- a", "- b", "- c"]), _LIMIT_TEMPLATE)
        assert any("4 lines" in e for e in errors), errors

    def test_a_marker_under_a_deeper_heading_bounds_only_that_heading(self) -> None:
        """A marker belongs to the section whose own body holds it: one placed
        under a `###` must not bound the `##` above it as well."""
        template = "# T\n\n## Parent\n\n<!-- free -->\n\n### Child\n\n<!-- max-lines: 1 -->\n"
        doc = "# D\n\n## Parent\n\n- a\n- b\n- c\n\n### Child\n\n- one\n"
        assert validate(doc, template) == []
        over = doc + "- two\n"
        errors = validate(over, template)
        assert len(errors) == 1 and "### Child" in errors[0], errors

    # The review of 2026-12-15 padded the section past its limit behind each of
    # these and saw it pass: the count ran only to the next same-level heading.
    @pytest.mark.parametrize(
        "closer",
        ["## padding", "# padding", "## Carried", "~~~\n## inside a tilde fence\n~~~"],
        ids=["same-level heading", "higher-level heading", "decoy copy", "tilde fence"],
    )
    def test_a_heading_inside_the_section_does_not_end_the_count(self, closer: str) -> None:
        lines = ["- a", *closer.split("\n"), *[f"- pad {i}" for i in range(10)]]
        errors = validate(_limited_doc(lines), _LIMIT_TEMPLATE)
        assert any("section too long" in e for e in errors), errors

    @pytest.mark.parametrize("fence", ["```", "~~~"])
    def test_the_next_sections_heading_inside_a_fence_does_not_end_the_count(
        self, fence: str
    ) -> None:
        """The count runs to the heading matched for the NEXT section, so a copy
        of that heading inside a fence must not be the one matched."""
        lines = ["- a", fence, "## After", fence, *[f"- pad {i}" for i in range(10)]]
        errors = validate(_limited_doc(lines), _LIMIT_TEMPLATE)
        assert any("section too long" in e for e in errors), errors

    def test_a_template_with_no_marker_puts_no_bound(self) -> None:
        template = _LIMIT_TEMPLATE.replace("<!-- max-lines: 3 -->\n", "")
        doc = _limited_doc([f"- line {i}" for i in range(1000)])
        assert validate(doc, template) == []

    def test_a_missing_section_is_reported_once_not_also_as_over_the_limit(self) -> None:
        doc = "# Doc\n\n## Rules\nRule one.\n\n## After\n\nfree\n"
        errors = validate(doc, _LIMIT_TEMPLATE)
        assert len(errors) == 1, errors
        assert "required heading not found" in errors[0]

    def test_the_real_template_bounds_the_carried_section_at_150(self) -> None:
        """The owner's figure (question dialog, 2026-12-15: "Yes, 150 lines
        (Recommended)"). A doc that copies the template and pads that section to
        151 lines is refused; at 150 it is not."""
        template_path = _REPO_ROOT / "docs" / "dev" / "AGENT_HANDOFF_TEMPLATE.md"
        template = template_path.read_text(encoding="utf-8")
        headings = parse_headings(template)
        carried = [h for h in headings if h.text.startswith("Carried-forward observations")]
        assert len(carried) == 1, [h.text for h in headings]
        heading_line = f"## {carried[0].text}\n"

        def padded(n: int) -> str:
            filler = "".join(f"- carried line {i}\n" for i in range(n))
            # Replace the section's own body (marker and guidance) with n lines.
            lines = template.splitlines(keepends=True)
            start = lines.index(heading_line) + 1
            end = next(i for i in range(start, len(lines)) if lines[i].startswith("## "))
            return "".join(lines[:start]) + "\n" + filler + "\n" + "".join(lines[end:])

        assert validate(padded(150), template) == []
        errors = validate(padded(151), template)
        assert any("151 lines" in e and "limit 150" in e for e in errors), errors


# --- consume checks the template at the handoff's own commit (items 135, 177 point 11) ---

_T_REL = "docs/dev/TEMPLATE_UNDER_TEST.md"
_D_REL = "docs/dev/handoffs/h.md"

_T_V1 = "# Template\n\n## Rules\n<!-- verbatim -->\nRule one.\n\n## Notes\n\n<!-- free -->\n"
_REWORDED = "Rule one, reworded after the handoff was written."
_T_V2 = _T_V1.replace("Rule one.", _REWORDED)


def _git(args: list[str], cwd: Path) -> str:
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert result.returncode == 0, f"git {args} failed: {result.stderr}"
    return result.stdout.strip()


def _stamp(commit: str) -> str:
    return (
        f"<!-- provenance: schema=1 session=s branch=b commit={commit} "
        "actor=a agent=human generated_at=2026-12-11 -->\n\n"
    )


def _handoff(commit: str | None, rule: str = "Rule one.") -> str:
    body = f"# A handoff\n\n## Rules\n<!-- verbatim -->\n{rule}\n\n## Notes\n\nfree text\n"
    return (_stamp(commit) if commit is not None else "") + body


@dataclass(frozen=True)
class _Repo:
    root: Path
    before_template: str  # a commit with no template in it
    with_template: str  # the commit that holds template v1

    @property
    def doc(self) -> Path:
        return self.root / _D_REL

    @property
    def template(self) -> Path:
        return self.root / _T_REL

    @property
    def ledger(self) -> Path:
        return self.root / "ledger"

    def write_doc(self, content: str) -> None:
        self.doc.parent.mkdir(parents=True, exist_ok=True)
        self.doc.write_text(content, encoding="utf-8")

    def run(self, *extra: str, template: Path | None = None) -> int:
        return main(
            [
                str(self.doc),
                str(template or self.template),
                "--ledger-dir",
                str(self.ledger),
                *extra,
            ],
            repo_root=self.root,
        )

    def consume(self, template: Path | None = None) -> int:
        return self.run(
            "--event", "consumed", "--agent", "human", "--session", "sess", template=template
        )

    def generate(self) -> int:
        return self.run("--event", "generated", "--agent", "human", "--session", "sess")

    def last_event(self) -> str:
        return read_ledger(self.ledger)[-1]["event"]


@pytest.fixture(scope="module")
def _base_repo(tmp_path_factory: pytest.TempPathFactory) -> _Repo:
    """A throwaway git repo: an empty commit, then template v1 committed, then
    v2 in the working tree only.

    Built once per module and copied per test (`repo` below). Building it per
    test cost eight git subprocesses each, about 1.2 s a test on Windows
    (`--durations`, 2026-12-11); a copy of this small tree is file I/O only.
    """
    root = tmp_path_factory.mktemp("base") / "repo"
    root.mkdir()
    _git(["init", "-q", "-b", "main"], cwd=root)
    _git(["config", "user.email", "test@example.com"], cwd=root)
    _git(["config", "user.name", "Test"], cwd=root)
    _git(["commit", "-q", "--allow-empty", "-m", "init"], cwd=root)
    before = _git(["rev-parse", "--short", "HEAD"], cwd=root)
    template = root / _T_REL
    template.parent.mkdir(parents=True)
    template.write_text(_T_V1, encoding="utf-8", newline="\n")
    _git(["add", _T_REL], cwd=root)
    _git(["commit", "-q", "-m", "template v1"], cwd=root)
    with_template = _git(["rev-parse", "--short", "HEAD"], cwd=root)
    template.write_text(_T_V2, encoding="utf-8", newline="\n")
    return _Repo(root=root, before_template=before, with_template=with_template)


@pytest.fixture
def repo(_base_repo: _Repo, tmp_path: Path) -> _Repo:
    """A private copy of the base repo. Each test writes its own handoff."""
    root = tmp_path / "repo"
    shutil.copytree(_base_repo.root, root)
    return replace(_base_repo, root=root)


class TestStampCommit:
    def test_reads_the_commit_from_the_stamp(self) -> None:
        assert stamp_commit(_handoff("4be56357")) == "4be56357"

    def test_leading_blank_lines_are_skipped(self) -> None:
        assert stamp_commit("\n\n" + _handoff("4be56357")) == "4be56357"

    def test_no_stamp_gives_none(self) -> None:
        assert stamp_commit(_handoff(None)) is None

    def test_a_stamp_without_a_commit_field_gives_none(self) -> None:
        doc = "<!-- provenance: schema=1 session=s branch=b -->\n\n# T\n"
        assert stamp_commit(doc) is None

    def test_a_stamp_quoted_further_down_is_not_the_stamp(self) -> None:
        """The stamp is the doc's first non-blank line (SPEC section 1). A stamp
        line quoted in the body must not stand in for a missing one."""
        doc = "# Title\n\n" + _stamp("4be56357") + "## Rules\n"
        assert stamp_commit(doc) is None

    @pytest.mark.parametrize("value", ["--output=x", "HEAD", "main", "abc", "zzzzzzzz"])
    def test_a_commit_that_is_not_a_hex_sha_gives_none(self, value: str) -> None:
        """The value goes into a git argument, so only a hex sha is accepted: no
        option, and no ref name that could move after the handoff was written."""
        assert stamp_commit(_stamp(value) + "# T\n") is None


class TestConsumeChecksTheTemplateAtTheHandoffsOwnCommit:
    def test_a_handoff_still_passes_after_the_template_is_edited(
        self, repo: _Repo, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The point of the change: a verbatim edit made after a handoff was
        written no longer blocks that handoff."""
        repo.write_doc(_handoff(repo.with_template))
        assert repo.consume() == 0
        assert repo.last_event() == "consumed"
        err = capsys.readouterr().err
        assert "differs from the working-tree template" in err
        assert repo.with_template in err

    def test_it_also_passes_once_the_template_edit_is_committed(self, repo: _Repo) -> None:
        _git(["commit", "-q", "-am", "template v2"], cwd=repo.root)
        repo.write_doc(_handoff(repo.with_template))
        assert repo.consume() == 0

    def test_no_notice_when_the_template_has_not_changed(
        self, repo: _Repo, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo.template.write_text(_T_V1, encoding="utf-8", newline="\n")
        repo.write_doc(_handoff(repo.with_template))
        assert repo.consume() == 0
        assert "differs" not in capsys.readouterr().err

    def test_a_crlf_checkout_of_the_same_template_is_not_a_difference(
        self, repo: _Repo, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo.template.write_bytes(_T_V1.replace("\n", "\r\n").encode("utf-8"))
        repo.write_doc(_handoff(repo.with_template))
        assert repo.consume() == 0
        assert "differs" not in capsys.readouterr().err

    def test_a_handoff_damaged_against_its_own_template_blocks(self, repo: _Repo) -> None:
        repo.write_doc(_handoff(repo.with_template, rule="Rule one, damaged in transit."))
        assert repo.consume() == 1
        assert repo.last_event() == "blocked"

    def test_a_handoff_matching_only_the_newer_template_blocks(self, repo: _Repo) -> None:
        """The stamp says which template the handoff was written under. Text that
        matches today's template and not that one is not what was written."""
        repo.write_doc(_handoff(repo.with_template, rule=_REWORDED))
        assert repo.consume() == 1
        assert repo.last_event() == "blocked"

    def test_a_handoff_with_no_stamp_blocks(
        self, repo: _Repo, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo.write_doc(_handoff(None))
        assert repo.consume() == 1
        assert repo.last_event() == "blocked"
        assert "provenance stamp" in capsys.readouterr().err

    def test_a_commit_git_cannot_resolve_blocks(
        self, repo: _Repo, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo.write_doc(_handoff("deadbeefdeadbeef"))
        assert repo.consume() == 1
        assert repo.last_event() == "blocked"
        assert "deadbeefdeadbeef" in capsys.readouterr().err

    def test_a_commit_with_no_template_in_it_blocks(self, repo: _Repo) -> None:
        repo.write_doc(_handoff(repo.before_template))
        assert repo.consume() == 1
        assert repo.last_event() == "blocked"

    def test_a_template_outside_the_repo_blocks(self, repo: _Repo, tmp_path: Path) -> None:
        outside = tmp_path / "outside.md"
        outside.write_text(_T_V1, encoding="utf-8")
        repo.write_doc(_handoff(repo.with_template))
        assert repo.consume(template=outside) == 1
        assert repo.last_event() == "blocked"

    def test_the_fingerprint_check_still_applies(self, repo: _Repo) -> None:
        """Checking the right template does not replace the corruption check:
        a doc changed since its `generated` record still blocks."""
        repo.write_doc(_handoff(repo.with_template))
        append_ledger_event(
            repo.ledger,
            "earlier",
            {
                "event": "generated",
                "doc": _D_REL,
                "ts": "2026-12-01T00:00:00Z",
                "fingerprint": "000000000000",
            },
        )
        assert repo.consume() == 1
        assert repo.last_event() == "blocked"


class TestOtherModesStillReadTheWorkingTreeTemplate:
    """`generated` and the no-event mode check a doc being written now, so they
    compare against today's template. Only `consumed` looks back."""

    def test_no_event_mode(self, repo: _Repo) -> None:
        repo.write_doc(_handoff(repo.with_template))
        assert repo.run() == 1
        repo.write_doc(_handoff(repo.with_template, rule=_REWORDED))
        assert repo.run() == 0
        assert not repo.ledger.exists()

    def test_generated(self, repo: _Repo) -> None:
        repo.write_doc(_handoff(repo.with_template))
        assert repo.generate() == 1
        assert repo.last_event() == "failed"


class TestGeneratedChecksTheStampsCommit:
    """`--event generated` refuses a stamp whose `commit=` cannot be the commit the doc
    was written against (SPEC section 1): it must resolve and be `HEAD` or an ancestor
    of it. The handoff text here matches today's template, so the stamp is the only
    thing that can fail."""

    def _refused(self, repo: _Repo, capsys: pytest.CaptureFixture[str]) -> str:
        assert repo.generate() == 1
        assert repo.last_event() == "failed"
        return capsys.readouterr().err

    def test_head_passes(self, repo: _Repo) -> None:
        repo.write_doc(_handoff(repo.with_template, rule=_REWORDED))
        assert repo.generate() == 0
        assert repo.last_event() == "generated"

    def test_an_ancestor_of_head_passes(self, repo: _Repo) -> None:
        """A handoff validated again after its own commit names an older commit."""
        repo.write_doc(_handoff(repo.with_template, rule=_REWORDED))
        _git(["commit", "-q", "--allow-empty", "-m", "later"], cwd=repo.root)
        assert repo.generate() == 0

    def test_a_commit_that_does_not_exist_fails(
        self, repo: _Repo, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo.write_doc(_handoff("deadbeefdeadbeef", rule=_REWORDED))
        err = self._refused(repo, capsys)
        assert "deadbeefdeadbeef" in err
        assert "cannot be resolved" in err

    def test_a_commit_on_another_line_of_history_fails(
        self, repo: _Repo, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _git(["checkout", "-q", "-b", "side"], cwd=repo.root)
        _git(["commit", "-q", "--allow-empty", "-m", "side"], cwd=repo.root)
        side = _git(["rev-parse", "--short", "HEAD"], cwd=repo.root)
        _git(["checkout", "-q", "main"], cwd=repo.root)
        repo.write_doc(_handoff(side, rule=_REWORDED))
        err = self._refused(repo, capsys)
        assert side in err
        assert "not HEAD or an ancestor" in err

    @pytest.mark.parametrize("commit", [None, "PENDING"], ids=["no stamp", "placeholder"])
    def test_a_doc_naming_no_usable_commit_fails(
        self, repo: _Repo, capsys: pytest.CaptureFixture[str], commit: str | None
    ) -> None:
        """`consumed` blocks such a doc, so it must not pass at its writing."""
        repo.write_doc(_handoff(commit, rule=_REWORDED))
        assert "provenance stamp" in self._refused(repo, capsys)

    def test_no_event_mode_does_not_look_at_the_stamp(self, repo: _Repo) -> None:
        repo.write_doc(_handoff("deadbeefdeadbeef", rule=_REWORDED))
        assert repo.run() == 0


class TestTheLimitIsTheOneInForceWhenTheDocWasWritten:
    """The limit is read from the template the doc is validated against. On
    `consumed` that is the template at the doc's stamp commit, so a handoff
    written before the limit existed (`run-queue-loop.md`, 1,091 carried lines)
    still consumes; a doc being written now meets the working-tree limit."""

    _LIMITED = _T_V1.replace("<!-- free -->", "<!-- max-lines: 3 -->")

    def _long_handoff(self, commit: str | None) -> str:
        notes = "".join(f"- carried line {i}\n" for i in range(1000))
        return _handoff(commit).replace("free text\n", notes)

    def test_a_handoff_stamped_before_the_marker_consumes_at_1000_lines(self, repo: _Repo) -> None:
        repo.template.write_text(self._LIMITED, encoding="utf-8", newline="\n")
        repo.write_doc(self._long_handoff(repo.with_template))
        assert repo.consume() == 0
        assert repo.last_event() == "consumed"

    def test_a_handoff_written_now_is_held_to_the_marker(
        self, repo: _Repo, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo.template.write_text(self._LIMITED, encoding="utf-8", newline="\n")
        repo.write_doc(self._long_handoff(None))
        assert repo.generate() == 1
        assert repo.last_event() == "failed"
        assert "limit 3" in capsys.readouterr().err

    def test_a_handoff_over_the_limit_of_its_own_template_blocks_on_consume(
        self, repo: _Repo, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The consumed path applies the limit too, when the stamp commit's
        template carries it."""
        repo.template.write_text(self._LIMITED, encoding="utf-8", newline="\n")
        _git(["commit", "-q", "-am", "template with a limit"], cwd=repo.root)
        limited_commit = _git(["rev-parse", "--short", "HEAD"], cwd=repo.root)
        repo.write_doc(self._long_handoff(limited_commit))
        assert repo.consume() == 1
        assert repo.last_event() == "blocked"
        assert "limit 3" in capsys.readouterr().err


# --- a generated line the doc must carry (item 98 option 2, run loop-2026-12-15) ---

_MARKED = _T_V1 + "\n<!-- generated-line: fake -->\n"


class TestGeneratedLineMarker:
    """A template line `<!-- generated-line: <kind> -->` makes `main()` run that kind's
    checker on the doc. `validate()` stays a pure function of the two texts."""

    def test_kinds_are_read_from_the_template(self) -> None:
        template = "# T\n\n## A\n<!-- generated-line: wiki-freshness -->\n<!-- other -->\n"
        assert generated_line_kinds(template) == ["wiki-freshness"]

    def test_a_marker_inside_a_fence_is_not_a_marker(self) -> None:
        template = "# T\n\n## A\n```\n<!-- generated-line: wiki-freshness -->\n```\n"
        assert generated_line_kinds(template) == []

    def test_no_marker_runs_no_checker(self, monkeypatch: pytest.MonkeyPatch) -> None:
        calls: list[str] = []

        def fake(*_args: object) -> list[str]:
            calls.append("x")
            return []

        monkeypatch.setitem(GENERATED_LINE_CHECKERS, "fake", fake)
        assert check_generated_lines("# D\n", _T_V1, _REPO_ROOT) == []
        assert calls == []

    def test_an_unknown_kind_is_an_error(self) -> None:
        errors = check_generated_lines(
            "# D\n", _T_V1 + "<!-- generated-line: nope -->\n", _REPO_ROOT
        )
        assert len(errors) == 1
        assert "unknown kind 'nope'" in errors[0]

    def test_the_checker_gets_the_doc_and_its_stamp_commit(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        seen: list[tuple[str, str | None, Path]] = []

        def fake(doc: str, stamp: str | None, root: Path) -> list[str]:
            seen.append((doc, stamp, root))
            return ["fake says no"]

        monkeypatch.setitem(GENERATED_LINE_CHECKERS, "fake", fake)
        doc = _handoff("4be56357")
        assert check_generated_lines(doc, _MARKED, _REPO_ROOT) == ["fake says no"]
        assert seen == [(doc, "4be56357", _REPO_ROOT)]

    def test_validate_alone_does_not_run_it(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setitem(GENERATED_LINE_CHECKERS, "fake", lambda *a: ["fake says no"])
        assert validate(_handoff("4be56357"), _MARKED) == []

    def test_generated_event_fails_on_a_checker_error(
        self, repo: _Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setitem(GENERATED_LINE_CHECKERS, "fake", lambda *a: ["fake says no"])
        repo.template.write_text(_MARKED, encoding="utf-8", newline="\n")
        repo.write_doc(_handoff(repo.with_template))
        assert repo.generate() == 1
        assert repo.last_event() == "failed"
        assert "fake says no" in capsys.readouterr().err

    def test_no_event_mode_fails_on_a_checker_error(
        self, repo: _Repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setitem(GENERATED_LINE_CHECKERS, "fake", lambda *a: ["fake says no"])
        repo.template.write_text(_MARKED, encoding="utf-8", newline="\n")
        repo.write_doc(_handoff(repo.with_template))
        assert repo.run() == 1

    def test_consume_uses_the_stamp_commits_template(
        self, repo: _Repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A handoff stamped before the marker existed is not asked for the line; one
        stamped after it is."""
        monkeypatch.setitem(GENERATED_LINE_CHECKERS, "fake", lambda *a: ["fake says no"])
        repo.template.write_text(_MARKED, encoding="utf-8", newline="\n")
        repo.write_doc(_handoff(repo.with_template))
        assert repo.consume() == 0
        _git(["commit", "-q", "-am", "template with the marker"], cwd=repo.root)
        marked = _git(["rev-parse", "--short", "HEAD"], cwd=repo.root)
        repo.write_doc(_handoff(marked))
        assert repo.consume() == 1
        assert repo.last_event() == "blocked"

    @staticmethod
    def _generated_then_rules_change(repo: _Repo, monkeypatch: pytest.MonkeyPatch) -> str:
        """A doc that passes `generated`, after which the checker's verdict turns: what a
        change to the relevance rules does to an older handoff (item 232)."""
        verdict: list[str] = []
        monkeypatch.setitem(GENERATED_LINE_CHECKERS, "fake", lambda *a: list(verdict))
        repo.template.write_text(_MARKED, encoding="utf-8", newline="\n")
        _git(["commit", "-q", "-am", "template with the marker"], cwd=repo.root)
        doc = _handoff(_git(["rev-parse", "--short", "HEAD"], cwd=repo.root))
        repo.write_doc(doc)
        assert repo.generate() == 0
        verdict.append("fake says the rules moved")
        return doc

    def test_consume_of_an_unchanged_generated_doc_skips_the_line_check(
        self, repo: _Repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._generated_then_rules_change(repo, monkeypatch)
        assert repo.consume() == 0
        assert repo.last_event() == "consumed"

    def test_consume_of_an_edited_doc_still_runs_the_line_check(
        self, repo: _Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        doc = self._generated_then_rules_change(repo, monkeypatch)
        repo.write_doc(doc + "\nEdited after generation.\n")
        assert repo.consume() == 1
        err = capsys.readouterr().err
        assert "fingerprint mismatch" in err
        assert "fake says the rules moved" in err

    def test_the_real_template_asks_for_the_wiki_freshness_line_outside_verbatim(self) -> None:
        template = (_REPO_ROOT / "docs" / "dev" / "AGENT_HANDOFF_TEMPLATE.md").read_text(
            encoding="utf-8"
        )
        assert generated_line_kinds(template) == ["wiki-freshness"]
        headings = parse_headings(template)
        marker_line = next(
            i for i, line in enumerate(template.splitlines()) if "generated-line:" in line
        )
        owner = max((h for h in headings if h.line < marker_line), key=lambda h: h.line)
        assert owner.text.startswith("What just landed on")
        verbatim = verbatim_sections(template, headings)
        assert all(headings[i] is not owner for i in verbatim)
