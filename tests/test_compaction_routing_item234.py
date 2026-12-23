"""A compaction row follows the session's own branch, not whatever the shared checkout shows (item 234).

Item 233's case: session `9d6a37fd` sat idle in a clone on `main`; another session checked out
`feat/run-loop-hardening` there; the harness compacted the idle session and its PreCompact hook
appended a `compacted` row to the tracked shard on the other session's branch. The transcript
knew: its last own turn records `gitBranch: "main"`, its compaction entry the other branch
(`docs/dev/diagnosis/run-a2-guards/precompact234.md`). The owner's pick of 2026-12-22: when the
session's last own turn was on another branch, the row goes to the untracked spool, as on `main`.
Anything unreadable falls back to today's routing.

These drive real throwaway git repositories, as `tests/test_ledger_spool.py` does: the property is
which file `git status` sees, not which path a function returned.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from scripts.enforcement.adapters import claude_context_hook as ctx

_SESSION = "sess-route-234"


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert result.returncode == 0, f"git {args} failed: {result.stderr}"
    return result.stdout


def _repo(tmp_path: Path, branch: str) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    (repo / ".gitignore").write_text(".claude/*\n", encoding="utf-8")
    _git(repo, "add", ".gitignore")
    _git(repo, "commit", "-q", "-m", "init")
    if branch != "main":
        _git(repo, "checkout", "-q", "-b", branch)
    return repo


def _entry(kind: str, branch: str | None, **extra: object) -> dict[str, object]:
    entry: dict[str, object] = {"type": kind, "timestamp": "2026-12-16T04:02:17.382Z", **extra}
    if branch is not None:
        entry["gitBranch"] = branch
    return entry


def _transcript(tmp_path: Path, entries: list[dict[str, object]], tail: str = "") -> Path:
    path = tmp_path / "transcript.jsonl"
    lines = [json.dumps(e, separators=(",", ":")) for e in entries]
    path.write_text("\n".join(lines) + "\n" + tail, encoding="utf-8")
    return path


def _payload(repo: Path, transcript: Path | None) -> dict[str, str]:
    payload = {"session_id": _SESSION, "cwd": str(repo), "trigger": "auto"}
    if transcript is not None:
        payload["transcript_path"] = str(transcript)
    return payload


def _tracked(repo: Path) -> Path:
    return repo / "docs" / "dev" / "ledger" / f"{_SESSION}.jsonl"


def _spool(repo: Path) -> Path:
    return repo / ".claude" / "state" / "ledger" / f"{_SESSION}.jsonl"


def _rows(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


#: Item 233's transcript, by shape: the session's own turns on `main`, then a harness entry
#: written while it sat idle, also on `main`.
_IDLE_ON_MAIN = [
    _entry("user", "main"),
    _entry("assistant", "main"),
    _entry("system", "main", subtype="turn_duration"),
    _entry("system", "main", subtype="away_summary"),
]


class TestTheRowFollowsTheSessionsOwnBranch:
    def test_item_233s_case_goes_to_the_spool(self, tmp_path: Path) -> None:
        """**The RED**: the row landed in the tracked shard on the other session's branch."""
        repo = _repo(tmp_path, "feat/run-loop-hardening")
        assert ctx.record_compaction(_payload(repo, _transcript(tmp_path, _IDLE_ON_MAIN)))
        assert not _tracked(repo).exists()
        assert _git(repo, "status", "--porcelain") == ""
        (row,) = _rows(_spool(repo))
        assert row["branch"] == "feat/run-loop-hardening"
        assert row["session_branch"] == "main"

    def test_a_move_between_two_feature_branches_goes_to_the_spool(self, tmp_path: Path) -> None:
        repo = _repo(tmp_path, "feat/b")
        entries = [_entry("user", "feat/a"), _entry("assistant", "feat/a")]
        assert ctx.record_compaction(_payload(repo, _transcript(tmp_path, entries)))
        assert not _tracked(repo).exists()
        assert _rows(_spool(repo))[0]["session_branch"] == "feat/a"

    def test_harness_entries_after_the_move_do_not_count(self, tmp_path: Path) -> None:
        """A `system` entry written while idle, after the move, carries the other branch."""
        repo = _repo(tmp_path, "feat/other")
        entries = [_entry("assistant", "main"), _entry("system", "feat/other", subtype="x")]
        assert ctx.record_compaction(_payload(repo, _transcript(tmp_path, entries)))
        assert not _tracked(repo).exists()
        assert _spool(repo).exists()

    def test_a_sidechain_entry_does_not_count(self, tmp_path: Path) -> None:
        repo = _repo(tmp_path, "feat/other")
        entries = [_entry("assistant", "main"), _entry("user", "feat/other", isSidechain=True)]
        assert ctx.record_compaction(_payload(repo, _transcript(tmp_path, entries)))
        assert _spool(repo).exists()

    def test_the_own_entry_is_found_past_a_large_last_line(self, tmp_path: Path) -> None:
        """A tool result can run to megabytes; the read steps back past it."""
        repo = _repo(tmp_path, "feat/other")
        entries = [_entry("assistant", "main"), _entry("progress", None, blob="x" * 3_000_000)]
        assert ctx.record_compaction(_payload(repo, _transcript(tmp_path, entries)))
        assert _spool(repo).exists()

    def test_an_own_entry_longer_than_many_chunks_is_reassembled(self, tmp_path: Path) -> None:
        """The branch value itself spans the chunks, so a dropped piece changes what is read."""
        repo = _repo(tmp_path, "feat/other")
        long_branch = "feat/" + "".join(f"{i:07d}" for i in range(200_000))  # 1.4 MB
        entries = [_entry("user", "feat/other"), _entry("assistant", long_branch)]
        assert ctx.record_compaction(_payload(repo, _transcript(tmp_path, entries)))
        assert _rows(_spool(repo))[0]["session_branch"] == long_branch

    def test_spaced_json_is_read_too(self, tmp_path: Path) -> None:
        repo = _repo(tmp_path, "feat/other")
        path = tmp_path / "spaced.jsonl"
        path.write_text(json.dumps({"type": "assistant", "gitBranch": "main"}) + "\n")
        assert ctx.record_compaction(_payload(repo, path))
        assert _spool(repo).exists()


class TestTodaysRoutingWhereNothingMoved:
    def test_the_sessions_own_branch_stays_tracked(self, tmp_path: Path) -> None:
        """An ordinary compaction mid-work: the row rides the branch, exactly as before."""
        repo = _repo(tmp_path, "chore/x")
        entries = [_entry("user", "chore/x"), _entry("assistant", "chore/x")]
        assert ctx.record_compaction(_payload(repo, _transcript(tmp_path, entries)))
        (row,) = _rows(_tracked(repo))
        assert "session_branch" not in row
        assert not _spool(repo).exists()

    def test_the_sessions_own_switch_counts_as_its_own(self, tmp_path: Path) -> None:
        """Its `git checkout -b` result entry already carries the new branch (observed)."""
        repo = _repo(tmp_path, "chore/x")
        entries = [_entry("assistant", "main"), _entry("user", "chore/x")]
        assert ctx.record_compaction(_payload(repo, _transcript(tmp_path, entries)))
        assert _tracked(repo).exists()

    @pytest.mark.parametrize(
        "case",
        [
            "no transcript_path",
            "missing file",
            "no own entry",
            "own entry without gitBranch",
            "own entry with empty gitBranch",
            "garbage lines",
            "empty file",
        ],
    )
    def test_anything_unreadable_falls_back_to_todays_routing(
        self, tmp_path: Path, case: str
    ) -> None:
        repo = _repo(tmp_path, "feat/other")
        transcript: Path | None
        if case == "no transcript_path":
            transcript = None
        elif case == "missing file":
            transcript = tmp_path / "nope.jsonl"
        elif case == "no own entry":
            transcript = _transcript(tmp_path, [_entry("system", "main", subtype="x")])
        elif case == "own entry without gitBranch":
            # An older own entry on `main` must not be read past the newest own entry.
            transcript = _transcript(tmp_path, [_entry("user", "main"), _entry("assistant", None)])
        elif case == "own entry with empty gitBranch":
            transcript = _transcript(tmp_path, [_entry("user", "main"), _entry("assistant", "")])
        elif case == "garbage lines":
            transcript = _transcript(tmp_path, [], tail="{not json\n\x00\x01\n[1, 2]\n")
        else:
            transcript = _transcript(tmp_path, [])
            transcript.write_bytes(b"")
        assert ctx.record_compaction(_payload(repo, transcript))
        assert _tracked(repo).exists()
        assert not _spool(repo).exists()

    def test_past_the_read_cap_it_falls_back(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The read is bounded; an own entry further back than the cap is not looked for."""
        monkeypatch.setattr(ctx, "_TRANSCRIPT_TAIL_CAP", 64 * 1024)
        monkeypatch.setattr(ctx, "_TRANSCRIPT_CHUNK", 16 * 1024)
        repo = _repo(tmp_path, "feat/other")
        entries = [_entry("assistant", "main"), _entry("progress", None, blob="x" * 200_000)]
        assert ctx.record_compaction(_payload(repo, _transcript(tmp_path, entries)))
        assert _tracked(repo).exists()

    def test_on_trunk_it_is_spooled_as_before(self, tmp_path: Path) -> None:
        repo = _repo(tmp_path, "main")
        entries = [_entry("assistant", "main")]
        assert ctx.record_compaction(_payload(repo, _transcript(tmp_path, entries)))
        (row,) = _rows(_spool(repo))
        assert "session_branch" not in row

    def test_the_hook_traces_precompact_key_names_only(self, tmp_path: Path) -> None:
        """The instrument: the next real compaction shows whether PreCompact has the path."""
        import os
        import sys

        from scripts.enforcement.guards import interrogative_witness as iw

        repo = _repo(tmp_path, "feat/other")
        state = tmp_path / "witness"
        transcript = _transcript(tmp_path, [_entry("assistant", "feat/other")])
        payload = {**_payload(repo, transcript), "hook_event_name": "PreCompact"}
        hook = Path(ctx.__file__)
        env = {**os.environ, iw.STATE_DIR_ENV: str(state)}
        done = subprocess.run(  # noqa: S603 - fixed argv: this interpreter and the repo's hook
            [sys.executable, str(hook), "capture-before-compact"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )
        assert done.returncode == 0, done.stderr
        (record,) = _rows(
            iw.state_path(_SESSION, {iw.STATE_DIR_ENV: str(state)}).with_suffix(".trace.jsonl")
        )
        assert record["event"] == "precompact"
        assert "transcript_path" in str(record["keys"])
        assert record["own_branch_read"] is True
        assert str(tmp_path) not in json.dumps(record)
        assert _tracked(repo).exists()

    def test_both_places_are_still_counted(self, tmp_path: Path) -> None:
        repo = _repo(tmp_path, "feat/other")
        ctx.record_compaction(_payload(repo, _transcript(tmp_path, [_entry("user", "feat/other")])))
        ctx.record_compaction(_payload(repo, _transcript(tmp_path, _IDLE_ON_MAIN)))
        assert len(_rows(_tracked(repo))) == 1
        assert len(_rows(_spool(repo))) == 1
        assert ctx.compaction_count(_payload(repo, None)) == 2
