"""A fresh context of a long run is handed the run's state, and a `/clear` gets the plan back.

The plan of 2026-12-14 (session 3283f461): each unit of an unattended run starts in a fresh
context (a headless session, a `/clear`, or after a compaction). The SessionStart hook now
fires on `clear` too; it replays the approved plan's decision sections after a `/clear` as
after a compaction, and the active run's queue view on every start. Context only: every fault
leaves the hook's output as it was.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from scripts import run_queue as rq
from scripts.enforcement.adapters import claude_context_hook as ctx

_REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    for argv in (
        ["init", "-q", "-b", "feat/a"],
        ["config", "user.email", "t@example.com"],
        ["config", "user.name", "t"],
        ["commit", "-q", "--allow-empty", "-m", "c0"],
    ):
        subprocess.run(["git", "-C", str(path), *argv], check=True)  # noqa: S603
    return path


def _activate(repo: Path, card: str | None = None) -> None:
    root = rq.runs_root(repo)
    queue = rq.new_queue(
        "night-1", "plan.md", [{"id": "u1", "branch": "feat/a"}, {"id": "u2", "branch": "feat/b"}]
    )
    if card:
        rq.set_card(queue, card, by="u0")
    rq.save(root, queue)
    (root / "ACTIVE").write_text("night-1\n", encoding="utf-8")


class TestRunReplay:
    def test_silent_with_no_active_run(self, repo: Path) -> None:
        assert ctx.run_replay({"cwd": str(repo), "source": "startup"}) == ""

    def test_the_queue_view_and_card_come_back(self, repo: Path) -> None:
        _activate(repo, card="u2: read the dossier first")
        text = ctx.run_replay({"cwd": str(repo), "source": "startup"})
        assert "=== ACTIVE RUN" in text and "Run night-1" in text
        assert "Next: u1" in text and "u2: read the dossier first" in text
        assert "docs/dev/run-unit-orientation.md" in text

    def test_the_replay_carries_the_newest_card_only(self, repo: Path) -> None:
        """Answer 4 of 2026-12-20: "show = all; replay = newest (Rec.)"."""
        _activate(repo, card="an older card")
        root = rq.runs_root(repo)
        queue = rq.load(root, "night-1")
        rq.set_card(queue, "the newest card", by="u1")
        rq.save(root, queue)
        text = ctx.run_replay({"cwd": str(repo), "source": "startup"})
        assert "the newest card" in text and "an older card" not in text

    @pytest.mark.parametrize("source", ["startup", "resume", "compact", "clear"])
    def test_it_comes_with_every_start(self, repo: Path, source: str) -> None:
        _activate(repo)
        assert "ACTIVE RUN" in ctx.restore_evidence({"cwd": str(repo), "source": source})

    def test_an_active_pointer_to_a_missing_queue_is_silent(self, repo: Path) -> None:
        root = rq.runs_root(repo)
        root.mkdir(parents=True)
        (root / "ACTIVE").write_text("gone\n", encoding="utf-8")
        assert ctx.run_replay({"cwd": str(repo)}) == ""

    def test_a_corrupt_queue_is_silent(self, repo: Path) -> None:
        _activate(repo)
        (rq.runs_root(repo) / "night-1" / "queue.json").write_text("{not json", encoding="utf-8")
        assert ctx.run_replay({"cwd": str(repo)}) == ""

    def test_outside_a_git_checkout_is_silent(self, tmp_path: Path) -> None:
        assert ctx.run_replay({"cwd": str(tmp_path)}) == ""

    def test_the_replay_is_bounded(self, repo: Path) -> None:
        root = rq.runs_root(repo)
        units = [{"id": f"u{i}", "branch": f"feat/{'x' * 80}-{i}"} for i in range(200)]
        rq.save(root, rq.new_queue("night-1", "plan.md", units))
        (root / "ACTIVE").write_text("night-1\n", encoding="utf-8")
        text = ctx.run_replay({"cwd": str(repo)})
        assert len(text) < ctx._MAX_RUN_REPLAY_CHARS + 400 and "[... cut" in text

    def test_the_whole_output_stays_under_the_hook_cap_with_a_run_and_a_compaction(
        self, repo: Path
    ) -> None:
        _activate(repo, card="c" * 5_000)
        out = ctx.restore_evidence({"cwd": str(repo), "source": "compact"})
        assert len(out) <= ctx._HOOK_OUTPUT_CAP


class TestClearReplaysThePlan:
    @pytest.mark.parametrize("source", ["startup", "resume"])
    def test_a_plain_start_does_not_replay_the_plan(self, source: str) -> None:
        assert ctx.plan_replay({"source": source}) == ""

    def test_clear_gets_no_loss_notice(self) -> None:
        """A `/clear` empties the context on purpose; it is not a C-12 information loss."""
        assert ctx.compaction_notice({"source": "clear"}) == ""


def test_the_session_start_hook_fires_on_clear() -> None:
    settings = json.loads((_REPO_ROOT / ".claude" / "settings.json").read_text("utf-8"))
    entries = settings["hooks"]["SessionStart"]
    restore = [e for e in entries if any("restore-evidence" in h["command"] for h in e["hooks"])]
    assert len(restore) == 1
    assert set(restore[0]["matcher"].split("|")) == {"startup", "resume", "compact", "clear"}
