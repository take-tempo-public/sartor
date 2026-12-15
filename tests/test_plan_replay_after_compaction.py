"""After a compaction, the live approved plan's answers and stop rules come back.

The run of 2026-12-13 lost a plan step to a compaction: the C-12 notice said information was
lost, and nothing put back what the owner had decided or when the run must stop
(`docs/dev/handoffs/later-run-picks.md`, "The compaction"). `plan_replay` re-injects those
sections of the plan the plan gate holds as approved. It adds context and blocks nothing, so
every failure path must leave today's notice exactly as it was.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from scripts.enforcement import plan_gate
from scripts.enforcement.adapters import claude_context_hook as ctx

_PLAN = """# A run

## Context

Background that must not come back: CONTEXT-BODY.

## Owner's answers (question dialog, quoted)

- Landing: "One gate at the tip, one PR". ANSWER-BODY.

## What this approval covers

Four PRs only. COVERS-BODY.

## Method for this run

- **Stop rules.** A hook refusal: name it, stop that branch. METHOD-BODY.

## Branch A

Build steps that must not come back: BRANCH-BODY.

## Not in this run

Any paid call. NOT-IN-BODY.

## Verification

VERIFY-BODY.
"""

_COMPACT = {"source": "compact"}
_CITED_LINE = "CI run 30968745766 saw it. "


def _marker(plan: Path) -> Path:
    return next(plan.parent.glob(".approved-*"))


def _approve(plan: Path, text: str | bytes) -> None:
    """Write the plan, then date its approval one second later, as an approval is."""
    if isinstance(text, bytes):
        plan.write_bytes(text)
    else:
        plan.write_text(text, encoding="utf-8")
    after = plan.stat().st_mtime + 1
    os.utime(_marker(plan), (after, after))


@pytest.fixture
def live_plan(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A plans dir whose marker approves `plan.md` for a project at `tmp_path/repo`."""
    repo = tmp_path / "repo"
    repo.mkdir()
    plans = tmp_path / "plans"
    plans.mkdir()
    plan = plans / "plan.md"
    monkeypatch.setenv(plan_gate.PLANS_DIR_ENV, str(plans))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(repo))
    marker = plans / f".approved-{plan_gate.project_key(str(repo))}"
    marker.write_text(plan.as_posix() + "\n", encoding="utf-8")
    _approve(plan, _PLAN)
    return plan


@pytest.mark.usefixtures("live_plan")
class TestReplay:
    def test_the_decision_sections_come_back(self) -> None:
        text = ctx.plan_replay(_COMPACT)
        for kept in ("ANSWER-BODY", "COVERS-BODY", "METHOD-BODY", "NOT-IN-BODY"):
            assert kept in text
        assert "One gate at the tip, one PR" in text

    def test_a_clear_gets_the_same_replay_as_a_compaction(self) -> None:
        """`/clear` empties the context on purpose between units of a long run (feat/run-queue-loop)."""
        assert ctx.plan_replay({"source": "clear"}) == ctx.plan_replay(_COMPACT) != ""

    def test_the_other_sections_stay_out(self) -> None:
        text = ctx.plan_replay(_COMPACT)
        for dropped in ("CONTEXT-BODY", "BRANCH-BODY", "VERIFY-BODY"):
            assert dropped not in text

    def test_it_names_the_plan_file(self, live_plan: Path) -> None:
        assert live_plan.as_posix() in ctx.plan_replay(_COMPACT)

    def test_the_frame_does_not_call_the_sessions_text_the_owners(self) -> None:
        """Only quoted text is the owner's; "Method" and the rest are the session's wording."""
        frame = ctx.plan_replay(_COMPACT).split("## ")[0]
        assert "the session's own wording" in frame
        assert "holds as" in frame

    def test_restore_evidence_carries_it_after_the_loss_notice(self, live_plan: Path) -> None:
        replayed = ctx.restore_evidence({"source": "compact", "cwd": str(live_plan.parent)})
        assert "INFORMATION WAS LOST" in replayed
        assert replayed.index("INFORMATION WAS LOST") < replayed.index("ANSWER-BODY")

    @pytest.mark.parametrize(
        "heading",
        [
            "Decisions the owner made in this sitting (question dialog, 2026-12-12)",
            "Authority and limits",
            "Authority and limits (from the handoff, unchanged)",
            "Limits, said now",
            "Not in this plan",
            "Method (the practice of the last runs)",
            "STOP RULES",
        ],
    )
    def test_the_headings_earlier_plans_used_are_kept(self, live_plan: Path, heading: str) -> None:
        """Headings read from the approved plans of 2026-12-12 to 2026-12-14."""
        _approve(live_plan, f"## Context\n\nNO\n\n## {heading}\n\nKEPT-BODY\n")
        text = ctx.plan_replay(_COMPACT)
        assert "KEPT-BODY" in text
        assert "NO\n" not in text

    @pytest.mark.parametrize(
        "heading", ["Methodology of the eval", "Limitsless", "Decisionsmaking", "Steps", "Files"]
    )
    def test_a_heading_that_only_starts_alike_is_not_kept(
        self, live_plan: Path, heading: str
    ) -> None:
        _approve(live_plan, f"## {heading}\n\nOTHER-BODY\n\n## Not in this run\n\nKEPT\n")
        assert "OTHER-BODY" not in ctx.plan_replay(_COMPACT)

    def test_a_heading_line_inside_a_code_block_is_not_a_heading(self, live_plan: Path) -> None:
        _approve(
            live_plan,
            "## Method\n\n```md\n## Verification\n# a comment\n```\n\nAFTER-BLOCK\n\n## Steps\n\nNO\n",
        )
        text = ctx.plan_replay(_COMPACT)
        assert "AFTER-BLOCK" in text
        assert "NO\n" not in text

    def test_a_lower_heading_stays_with_its_section(self, live_plan: Path) -> None:
        _approve(live_plan, "## Method\n\n### Stop rules\n\nSUB-BODY\n\n## Steps\n\nNO\n")
        assert "SUB-BODY" in ctx.plan_replay(_COMPACT)

    def test_a_long_section_is_cut_and_the_file_is_named(self, live_plan: Path) -> None:
        _approve(live_plan, "## Owner's answers\n\n" + ("word " * 5_000) + "TAIL-MARK\n")
        text = ctx.plan_replay(_COMPACT)
        assert "TAIL-MARK" not in text
        # The cap is on the plan's own text; the frame around it names the file twice.
        assert len(text) <= ctx._MAX_PLAN_REPLAY_CHARS + 400 + 2 * len(live_plan.as_posix())
        assert "truncated" in text

    def test_alone_the_plan_gets_the_larger_share(self, live_plan: Path) -> None:
        """With no dossier beside it, a plan of about 5,000 characters comes back whole: the
        smaller share cut the stop rules out of the first real plan this was run against."""
        _approve(
            live_plan,
            "## Owner's answers\n\n" + ("word " * 1_000) + "\n\n## Not in this run\n\nLAST-MARK\n",
        )
        replayed = ctx.restore_evidence({"source": "compact", "cwd": str(live_plan.parent)})
        assert "LAST-MARK" in replayed
        assert "truncated" not in replayed
        assert len(replayed) < ctx._HOOK_OUTPUT_CAP


class TestTheCap:
    """Claude Code spills a hook's output to a file past 10,000 characters."""

    @pytest.fixture
    def big_dossier(self, monkeypatch: pytest.MonkeyPatch) -> None:
        dossier = "# D\n\n## Observed\n\n" + (_CITED_LINE * 2_000)
        monkeypatch.setattr(
            ctx, "_dossier", lambda payload: ("fix/x", Path("docs/dev/diagnosis/x.md"), dossier)
        )

    @pytest.mark.usefixtures("big_dossier")
    def test_a_full_dossier_and_a_full_plan_fit(self, live_plan: Path) -> None:
        _approve(live_plan, "## Owner's answers\n\n" + ("word " * 5_000))
        replayed = ctx.restore_evidence({"source": "compact", "cwd": str(live_plan.parent)})
        assert "EVIDENCE ON THIS BRANCH" in replayed
        assert "Owner's answers" in replayed
        assert len(replayed) < ctx._HOOK_OUTPUT_CAP
        # The dossier is the evidence record: beside a plan it keeps about half the room
        # (near 4,000 characters here), not the few hundred the plan's larger share would leave.
        assert replayed.count(_CITED_LINE.strip()) * len(_CITED_LINE) > 3_000

    @pytest.mark.usefixtures("big_dossier")
    def test_they_still_fit_with_the_banner_and_the_threshold_notice(
        self, live_plan: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The epic banner and the threshold notice come out of the same 10,000. Their sizes
        here are the real texts' sizes, measured 2026-12-14 (473 and 313 characters)."""
        monkeypatch.setattr(ctx, "epic_state_banner", lambda payload: "B" * 473)
        monkeypatch.setattr(ctx, "compaction_threshold_notice", lambda payload: "T" * 313)
        _approve(live_plan, "## Owner's answers\n\n" + ("word " * 5_000))
        replayed = ctx.restore_evidence({"source": "compact", "cwd": str(live_plan.parent)})
        assert len(replayed) < ctx._HOOK_OUTPUT_CAP
        assert "EVIDENCE ON THIS BRANCH" in replayed

    @pytest.mark.usefixtures("big_dossier")
    def test_a_dossier_with_no_plan_fits_with_both_notices(
        self, live_plan: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Before the budget counted the notices, this case ran about 270 characters over."""
        monkeypatch.setattr(ctx, "epic_state_banner", lambda payload: "B" * 473)
        monkeypatch.setattr(ctx, "compaction_threshold_notice", lambda payload: "T" * 313)
        _marker(live_plan).unlink()
        replayed = ctx.restore_evidence({"source": "compact", "cwd": str(live_plan.parent)})
        assert len(replayed) < ctx._HOOK_OUTPUT_CAP

    def test_a_plan_alone_fits_with_both_notices(
        self, live_plan: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(ctx, "epic_state_banner", lambda payload: "B" * 473)
        monkeypatch.setattr(ctx, "compaction_threshold_notice", lambda payload: "T" * 313)
        _approve(live_plan, "## Owner's answers\n\n" + ("word " * 5_000))
        replayed = ctx.restore_evidence({"source": "compact", "cwd": str(live_plan.parent)})
        assert len(replayed) < ctx._HOOK_OUTPUT_CAP


class TestSilenceAndFailOpen:
    @pytest.mark.usefixtures("live_plan")
    def test_nothing_on_a_start_that_is_not_a_compaction(self) -> None:
        assert ctx.plan_replay({"source": "startup"}) == ""
        assert ctx.plan_replay({}) == ""

    def test_nothing_without_an_approval(self, live_plan: Path) -> None:
        _marker(live_plan).unlink()
        assert ctx.plan_replay(_COMPACT) == ""

    def test_nothing_for_an_approval_that_names_no_plan(self, live_plan: Path) -> None:
        _marker(live_plan).write_text("", encoding="utf-8")
        assert ctx.plan_replay(_COMPACT) == ""

    def test_nothing_when_the_plan_file_is_gone(self, live_plan: Path) -> None:
        live_plan.unlink()
        assert ctx.plan_replay(_COMPACT) == ""

    def test_a_plan_with_none_of_the_headings_is_pointed_at_not_copied(
        self, live_plan: Path
    ) -> None:
        """Silence here would read as "there was no plan"."""
        _approve(live_plan, "# A plan\n\n## Context\n\nONLY-THIS.\n")
        text = ctx.plan_replay(_COMPACT)
        assert "WAS NOT REPLAYED" in text
        assert live_plan.as_posix() in text
        assert "ONLY-THIS" not in text

    def test_a_plan_edited_after_its_approval_is_pointed_at_not_copied(
        self, live_plan: Path
    ) -> None:
        """What is in the file is then not what the owner approved."""
        after = _marker(live_plan).stat().st_mtime + 5
        os.utime(live_plan, (after, after))
        text = ctx.plan_replay(_COMPACT)
        assert "edited after its approval" in text
        assert live_plan.as_posix() in text
        assert "ANSWER-BODY" not in text

    def test_an_unreadable_plan_leaves_the_notice_as_it_was(self, live_plan: Path) -> None:
        """The marker names a directory: the read raises, and the hook must not."""
        live_plan.unlink()
        live_plan.mkdir()
        after = live_plan.stat().st_mtime + 1
        os.utime(_marker(live_plan), (after, after))
        payload = {"source": "compact", "cwd": str(live_plan.parent)}
        assert ctx.plan_replay(payload) == ""
        assert ctx.restore_evidence(payload) == ctx.compaction_notice(
            payload
        ) + ctx.compaction_threshold_notice(payload)

    def test_bytes_that_are_not_text_do_not_raise(self, live_plan: Path) -> None:
        _approve(live_plan, b"## Owner's answers\n\n\xff\xfe broken \xff\n")
        assert "Owner's answers" in ctx.plan_replay(_COMPACT)
