"""Portable-enforcement-core equivalence + regression suite (`feat/portable-
enforcement-core`, 2026-07-08).

Two layers:

1. **Unit matrix** — each guard's pure `decide()` (or nearest equivalent)
   exercised directly with a block/allow/edge matrix (>=3 cases per guard).
   Fast; no subprocesses.
2. **OLD-vs-NEW equivalence** — the pre-migration standalone
   `.claude-plugin/hooks/*.sh` scripts (extracted from git history at
   `OLD_SHA`, the merge-train-4 base / `main` tip at authoring time) run
   side-by-side with the migrated wrappers (which now exec the shared
   `scripts/enforcement/` core) against byte-correct PreToolUse JSON (built
   with `json.dumps`, never echo/heredoc — see `docs/dev/AGENT_FAILURE_
   PATTERNS.md` precedent), asserting matching exit codes + block-message
   substance. Includes the two dedicated regression cases for the defects
   fixed while lifting `block-merge-to-main` (RELEASE_CHECKLIST.md
   "Portable-enforcement-core migration" ledger row, Train-1 note,
   2026-07-07): the `merge-base`/`merge-tree` false positive, and resolving
   HEAD against the invocation's own cwd instead of the hook process's
   ambient cwd.

Both layers matter: layer 1 is what keeps working after `OLD_SHA` eventually
scrolls out of easy reach; layer 2 is the actual migration proof this branch
needs to land safely (CRITICAL SAFETY: a behavior regression here governs
every future agent session in this repo).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.enforcement.adapters import bash_dispatcher, claude_dispatcher
from scripts.enforcement.guards import (
    block_doubled_backslash,
    block_long_bash_command,
    block_merge_to_main,
    block_secrets,
    block_subagent_git_stash,
    require_feature_branch,
    route_security_lint,
    ruff_changed,
    validate_context,
    verify_binary_on_path,
)
from scripts.wiki_freshness import BLOCK_THRESHOLD as WIKI_BLOCK_THRESHOLD

REPO_ROOT = Path(__file__).resolve().parents[1]
# Every Claude hook is `python3 hook.py <name>` (item 152); the NEW side runs that entry.
HOOK_PY = REPO_ROOT / "scripts" / "enforcement" / "adapters" / "hook.py"
# The merge-train-4 base this branch forked from (env block: "isolated git
# worktree of this repo at main b2c83d2") — the last commit before this
# migration, so `git show OLD_SHA:<path>` is the pre-migration standalone hook.
OLD_SHA = "b2c83d2"

# NEW-side hook each guard's equivalence test runs against: the dispatcher that runs it
# in production (PX-37 for Edit|Write, `feat/verify-dont-assume-guard` for Bash), launched
# as `hook.py <name>` since item 152. No short-circuit: the dispatcher's other guards also
# run on these payloads, but none of the fixtures below incidentally trips a second one.
# The plan gate also runs first in `edit-write-dispatcher`; `tests/conftest.py`
# pre-approves this repo in a per-test state dir, so it allows here. block-secrets's
# default is `bash-dispatcher` (the real path of a Bash-shaped payload); its Edit/Write
# equivalence tests override to `edit-write-dispatcher`, the real path of those.
GUARD_FILES = {
    "require-feature-branch": "edit-write-dispatcher",
    "block-merge-to-main": "bash-dispatcher",
    "block-secrets": "bash-dispatcher",
    "route-security-lint": "edit-write-dispatcher",
    "ruff-changed": "bash-dispatcher",
    "validate-context": "edit-write-dispatcher",
}

# OLD_SHA-side filename per guard (unchanged — the pre-migration standalone
# scripts still live in git history at their original .claude-plugin/hooks/
# path regardless of where the NEW side now lives).
OLD_GUARD_FILES = {
    "require-feature-branch": "require-feature-branch.sh",
    "block-merge-to-main": "block-merge-to-main.sh",
    "block-secrets": "block-secrets.sh",
    "route-security-lint": "route-security-lint.sh",
    "ruff-changed": "ruff-changed.sh",
    "validate-context": "validate-context.sh",
}


def _git(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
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
    return result


def _make_repo(tmp_path: Path, name: str, branch: str) -> Path:
    """A throwaway git repo checked out to `branch`, one empty commit."""
    repo = tmp_path / name
    repo.mkdir()
    _git(["init", "-q", "-b", branch], cwd=repo)
    _git(["config", "user.email", "test@example.com"], cwd=repo)
    _git(["config", "user.name", "Test"], cwd=repo)
    _git(["commit", "-q", "--allow-empty", "-m", "init"], cwd=repo)
    return repo


def _add_wiki_checkpoint(repo: Path, drift_file_count: int = 0) -> None:
    """Layer a `docs/wiki/.last_ingest_sha` checkpoint onto a `_make_repo` repo (checkpoint =
    current HEAD), then optionally commit `drift_file_count` more tracked files after it —
    `ci/doc-merge-gate`'s wiki-freshness extension to `block_merge_to_main` fixture helper."""
    wiki_dir = repo / "docs" / "wiki"
    wiki_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_sha = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
    (wiki_dir / ".last_ingest_sha").write_text(f"{checkpoint_sha}\n", encoding="utf-8")
    _git(["add", "."], cwd=repo)
    _git(["commit", "-q", "-m", "record wiki checkpoint"], cwd=repo)
    if drift_file_count:
        for i in range(drift_file_count):
            (repo / f"drift_{i}.md").write_text(f"drift {i}\n", encoding="utf-8")
        _git(["add", "."], cwd=repo)
        _git(["commit", "-q", "-m", f"{drift_file_count} drift file(s)"], cwd=repo)


@pytest.fixture(scope="module")
def old_hooks(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """Extract the pre-migration standalone hook scripts at OLD_SHA.

    OLD_SHA is a historical commit (pre hook-modularization). A shallow clone
    (GitHub Actions' default ``fetch-depth: 1``, or a contributor's ``git clone
    --depth``) doesn't fetch that object, so ``git show`` would hard-fail with
    "invalid object name". CI sets ``fetch-depth: 0`` so these equivalence tests
    run there; anywhere the object is genuinely unreachable, skip gracefully
    rather than fail.
    """
    probe = subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
        ["git", "cat-file", "-e", f"{OLD_SHA}^{{commit}}"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if probe.returncode != 0:
        pytest.skip(
            f"OLD_SHA {OLD_SHA} not reachable (shallow clone) — "
            "these pre-migration hook-equivalence checks need full git history"
        )
    out_dir = tmp_path_factory.mktemp("old_hooks")
    paths: dict[str, Path] = {}
    for name, filename in OLD_GUARD_FILES.items():
        result = _git(["show", f"{OLD_SHA}:.claude-plugin/hooks/{filename}"], cwd=REPO_ROOT)
        dest = out_dir / filename
        dest.write_text(result.stdout, encoding="utf-8", newline="\n")
        paths[name] = dest
    return paths


def _run_hook(
    script_path: Path | str,
    payload: dict,
    *,
    subprocess_cwd: Path,
    extra_env: dict[str, str] | None = None,
) -> tuple[int, str]:
    """Run one hook (old or new) against a PreToolUse-shaped payload.

    A `Path` is a pre-migration standalone `.sh` (the OLD side, run with bash); a `str` is
    a hook name, run the way settings.json runs it: `hook.py <name>` on this interpreter.

    `subprocess_cwd` is the hook PROCESS's own ambient cwd — this is
    deliberately a separate knob from `payload["cwd"]` (the PreToolUse
    hook-input field) so the equivalence tests can prove the two only matter
    to the OLD script (which conflates them) and not the NEW one (which reads
    `payload["cwd"]` explicitly) — see the defect-ii regression test below.
    """
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("CLAUDE_ALLOW_MAIN_EDITS", "CLAUDE_CONFIRM_MERGE")
    }
    env["CLAUDE_PROJECT_DIR"] = str(REPO_ROOT)
    if extra_env:
        env.update(extra_env)
    argv = (
        ["bash", str(script_path)]
        if isinstance(script_path, Path)
        else [sys.executable, str(HOOK_PY), script_path]
    )
    result = subprocess.run(  # noqa: S603 - fixed argv (bash + an old script, or hook.py + a name)
        argv,
        input=json.dumps(payload),
        cwd=str(subprocess_cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=False,
    )
    return result.returncode, result.stderr


def _run_old(old_hooks: dict[str, Path], name: str, payload: dict, **kwargs) -> tuple[int, str]:
    return _run_hook(old_hooks[name], payload, **kwargs)


def _run_new(name: str, payload: dict, *, file: str | None = None, **kwargs) -> tuple[int, str]:
    """`file` overrides the `GUARD_FILES[name]` default — needed for
    block-secrets, whose real production route depends on the payload's
    `tool_name` (Bash -> bash-dispatcher, Edit/Write -> edit-write-dispatcher), not on
    the guard name alone."""
    return _run_hook(file or GUARD_FILES[name], payload, **kwargs)


def _assert_equivalent(
    old_result: tuple[int, str],
    new_result: tuple[int, str],
    *,
    message_substrings: tuple[str, ...] = (),
) -> None:
    old_code, old_err = old_result
    new_code, new_err = new_result
    assert old_code == new_code, (
        f"exit code mismatch: old={old_code!r} new={new_code!r}\nold stderr={old_err!r}\nnew stderr={new_err!r}"
    )
    for substring in message_substrings:
        assert substring in old_err, f"OLD stderr missing {substring!r}: {old_err!r}"
        assert substring in new_err, f"NEW stderr missing {substring!r}: {new_err!r}"


# --------------------------------------------------------------------------- #
# 1. Unit matrix — pure decide() functions, >=3 cases each (block/allow/edge)
# --------------------------------------------------------------------------- #


class TestRequireFeatureBranchUnit:
    def test_block_on_main(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "on_main", "main")
        result = require_feature_branch.decide(str(repo / "app.py"), {})
        assert result.blocked
        assert "require-feature-branch" in result.messages[0]

    def test_allow_on_feature_branch(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "on_feature", "feat/x")
        result = require_feature_branch.decide(str(repo / "app.py"), {})
        assert not result.blocked

    def test_allow_escape_hatch(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "on_main_hatch", "main")
        result = require_feature_branch.decide(
            str(repo / "app.py"), {"CLAUDE_ALLOW_MAIN_EDITS": "1"}
        )
        assert not result.blocked

    def test_allow_plans_dir_exempt(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "on_main_plans", "main")
        result = require_feature_branch.decide(str(repo / ".claude" / "plans" / "x.md"), {})
        assert not result.blocked

    def test_allow_not_a_repo(self, tmp_path: Path) -> None:
        stray = tmp_path / "not_a_repo"
        stray.mkdir()
        result = require_feature_branch.decide(str(stray / "app.py"), {})
        assert not result.blocked


class TestBlockMergeToMainUnit:
    def test_block_merge_command_on_main(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "merge_main", "main")
        result = block_merge_to_main.decide("git merge feature-x --no-ff", str(repo))
        assert result.blocked

    def test_allow_merge_command_on_feature_branch(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "merge_feature", "feat/y")
        result = block_merge_to_main.decide("git merge other-branch --no-ff", str(repo))
        assert not result.blocked

    def test_allow_confirm_escape_hatch(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "merge_confirm", "main")
        result = block_merge_to_main.decide(
            "CLAUDE_CONFIRM_MERGE=1 git merge feature-x --no-ff", str(repo)
        )
        assert not result.blocked

    def test_block_push_to_main_directly(self, tmp_path: Path) -> None:
        # Direct regex match — doesn't need branch resolution at all.
        result = block_merge_to_main.decide("git push origin main", str(tmp_path))
        assert result.blocked

    def test_allow_push_to_feature_branch(self, tmp_path: Path) -> None:
        result = block_merge_to_main.decide("git push origin feature-x", str(tmp_path))
        assert not result.blocked

    def test_allow_unrelated_command(self, tmp_path: Path) -> None:
        result = block_merge_to_main.decide("git status", str(tmp_path))
        assert not result.blocked

    # --- item 136: merge text that is not a merge --------------------------
    @pytest.mark.parametrize(
        "command",
        [
            "grep -E 'git merge --no-ff|main' docs/dev/work/BOARD.md",
            'rg -n "git merge main" docs/',
            "echo 'never git merge main locally' >> notes.md",
            "git log --oneline --grep 'git merge main' -5",
            # The observed shape: a python heredoc plus a grep holding the phrase.
            "python - <<'EOF'\nprint('edit an item file')\nEOF\n"
            "grep -n 'git merge --no-ff' docs/dev/maintainer-lane.md | grep main",
        ],
    )
    def test_merge_text_in_arguments_is_not_a_merge(self, tmp_path: Path, command: str) -> None:
        repo = _make_repo(tmp_path, "merge_text", "main")  # cwd on main: the strictest case
        result = block_merge_to_main.decide(command, str(repo))
        assert not result.blocked, command

    # A merge the guard can parse and place: it names `main`, and lands wherever the command runs.
    _PLAIN_MERGES_NAMING_MAIN = (
        "git merge main",
        "git merge origin/main",
        "git merge --ff-only origin/main",
        "git status && git merge --no-ff main",
        "git fetch origin && git merge origin/main",
        "git -C . merge main",
        "git -c core.editor=true merge main",
        "FOO=1 git merge main",
        "command git merge main",
        "xargs git merge < branches.txt; git merge main",
        # The substitution only builds the commit message; the merge is its own plain segment.
        "git commit -m \"$(cat <<'EOF'\nx\nEOF\n)\" && git merge main",
    )
    # Text the guard cannot parse into commands: an interpreter, a heredoc body, a substitution.
    _OPAQUE_MERGES_NAMING_MAIN = (
        "bash -c 'git merge main'",
        'sh -c "git merge --no-ff master"',
        "eval 'git merge main'",
        "bash <<'EOF'\ngit merge main\nEOF",
        "python - <<'EOF'\nimport os; os.system('git merge main')\nEOF",
        'echo "$(git merge main)"',
    )

    @pytest.mark.parametrize(
        "command",
        [
            *_PLAIN_MERGES_NAMING_MAIN,
            *_OPAQUE_MERGES_NAMING_MAIN,
            "git push origin main",
            "git push -u origin main",
        ],
    )
    def test_real_merges_still_block(self, tmp_path: Path, command: str) -> None:
        """The fix for 136 must not loosen: on `main`, every real (or possibly-real) merge, and
        every push to main from anywhere, stays blocked, including through an interpreter or a
        heredoc body."""
        repo = _make_repo(tmp_path, "real_merge", "main")
        result = block_merge_to_main.decide(command, str(repo))
        assert result.blocked, command

    @pytest.mark.parametrize("command", ["git push origin main", "git push -u origin main"])
    def test_push_to_main_blocks_from_a_feature_branch(self, tmp_path: Path, command: str) -> None:
        repo = _make_repo(tmp_path, "push_from_feature", "feat/x")
        assert block_merge_to_main.decide(command, str(repo)).blocked, command

    # --- item 210: a merge is judged by where it lands, not by the word `main` ---
    @pytest.mark.parametrize("command", _PLAIN_MERGES_NAMING_MAIN)
    def test_merging_main_into_a_feature_branch_is_allowed(
        self, tmp_path: Path, command: str
    ) -> None:
        """Bringing a feature branch up to date lands on the feature branch, not on `main`."""
        repo = _make_repo(tmp_path, "main_into_feature", "feat/x")
        result = block_merge_to_main.decide(command, str(repo))
        assert not result.blocked, command

    @pytest.mark.parametrize("command", _OPAQUE_MERGES_NAMING_MAIN)
    def test_unparseable_merge_naming_main_still_blocks_on_a_feature_branch(
        self, tmp_path: Path, command: str
    ) -> None:
        """Declared limit: where the guard cannot place the merge, the old word rule stays."""
        repo = _make_repo(tmp_path, "opaque_on_feature", "feat/x")
        assert block_merge_to_main.decide(command, str(repo)).blocked, command

    @pytest.mark.parametrize(
        "command",
        [
            "git checkout main && git merge feat/y",
            "git switch main; git merge feat/y",
            "git checkout main\ngit merge feat/y",
            "git checkout -q main && git merge --no-ff feat/y",
            "git checkout -b main origin/x && git merge feat/y",
            "git switch -c master && git merge feat/y",
            "git checkout - && git merge feat/y",
            "git switch - && git merge feat/y",
            'git checkout "$TARGET" && git merge feat/y',
            "git checkout main && cd src && git merge feat/y",
            "bash -c 'git checkout main && git merge feat/y'",
            "bash -c 'git checkout main'; git merge feat/y",
            "bash -c 'git checkout other'; git merge feat/y",
            "git --git-dir=../elsewhere/.git merge feat/y",
            "git --work-tree ../elsewhere merge feat/y",
            "GIT_DIR=../elsewhere/.git git merge feat/y",
            # An escaped or upper-case name is still `main` to the shell or the file system.
            "git checkout ma\\in && git merge feat/y",
            "git checkout MAIN && git merge feat/y",
            "git switch Master; git merge feat/y",
            # An expansion can supply the option or the subcommand.
            "git $OPTS merge feat/y",
            'OPTS="-C ../elsewhere"; git $OPTS merge feat/y',
            "git `echo merge` feat/y && git merge feat/y",
            # A command the guard does not follow, holding something that can move.
            "tar -C ../elsewhere -xf a.tar && git merge feat/y",
            "bash -c 'cd ../elsewhere'; git merge feat/y",
            "env -C ../elsewhere git merge feat/y",
            # The shell drops a backslash inside a word.
            "c\\d ../elsewhere && git merge feat/y",
            "git ch\\eckout main && git merge feat/y",
            "gi\\t -C ../elsewhere merge feat/y",
            # An expansion beside the merge, inside a heredoc body.
            "bash <<EOF\ngit $OPTS merge feat/y\nEOF",
            "git checkout main && bash -c 'git merge feat/y'",
            "bash -c 'cd ../elsewhere && git merge feat/y'",
            'cd "$SOMEWHERE" && git merge feat/y',
            "cd && git merge feat/y",
            "cd - && git merge feat/y",
            "cd ../does-not-exist && git merge feat/y",
            "popd; git merge feat/y",
        ],
    )
    def test_getting_onto_main_or_somewhere_unknown_then_merging_blocks(
        self, tmp_path: Path, command: str
    ) -> None:
        """A switch or a move earlier in the line decides where the merge lands; a target the
        guard cannot read fails closed."""
        repo = _make_repo(tmp_path, "switch_then_merge", "feat/x")
        result = block_merge_to_main.decide(command, str(repo))
        assert result.blocked, command

    def test_merge_in_another_directory_is_judged_by_that_directory(self, tmp_path: Path) -> None:
        feature_repo = _make_repo(tmp_path, "elsewhere_feature", "feat/x")
        main_repo = _make_repo(tmp_path, "elsewhere_main", "main")
        to_main = main_repo.as_posix()
        to_feature = feature_repo.as_posix()
        for command in (
            f"git -C {to_main} merge feat/y",
            f"cd {to_main} && git merge feat/y",
            f"pushd {to_main} && git merge feat/y",
            "cd ../elsewhere_main && git merge feat/y",
            "git -C ../elsewhere_main merge feat/y",
            "git -C .. -C elsewhere_main merge feat/y",
            # A disguised `cd` is still a `cd`.
            "\\cd ../elsewhere_main && git merge feat/y",
            "builtin cd ../elsewhere_main && git merge feat/y",
            "command cd ../elsewhere_main && git merge feat/y",
            "command git -C ../elsewhere_main merge feat/y",
        ):
            assert block_merge_to_main.decide(command, str(feature_repo)).blocked, command
        for command in (
            f"git -C {to_feature} merge main",
            f"cd {to_feature} && git merge origin/main",
            "cd ../elsewhere_feature && git merge main",
        ):
            assert not block_merge_to_main.decide(command, str(main_repo)).blocked, command

    @pytest.mark.skipif(os.name != "nt", reason="the /c/ path form is Git Bash on Windows")
    def test_git_bash_drive_path_is_followed(self, tmp_path: Path) -> None:
        feature_repo = _make_repo(tmp_path, "msys_feature", "feat/x")
        main_repo = _make_repo(tmp_path, "msys_main", "main")

        def msys(path: Path) -> str:
            posix = path.as_posix()
            return "/" + posix[0].lower() + posix[2:]

        assert block_merge_to_main.decide(
            f"cd {msys(main_repo)} && git merge feat/y", str(feature_repo)
        ).blocked
        assert not block_merge_to_main.decide(
            f"cd {msys(feature_repo)} && git merge origin/main", str(main_repo)
        ).blocked

    @pytest.mark.parametrize(
        "command",
        [
            "git checkout feat/other && git merge main",
            "git switch -c feat/new && git merge origin/main",
            "git checkout -b feat/new main && git merge main",
            "git checkout -- notes.md && git merge origin/main",
            "cd src && git merge origin/main",
        ],
    )
    def test_switching_to_a_named_other_branch_then_merging_main_is_allowed(
        self, tmp_path: Path, command: str
    ) -> None:
        repo = _make_repo(tmp_path, "switch_other", "feat/x")
        (repo / "src").mkdir()
        result = block_merge_to_main.decide(command, str(repo))
        assert not result.blocked, command

    def test_a_switch_away_from_main_never_unblocks_a_merge(self, tmp_path: Path) -> None:
        """A switch can fail and leave the merge on `main` (`;` runs on regardless), so a switch
        to another branch only ever adds a block."""
        repo = _make_repo(tmp_path, "leave_main", "main")
        for command in (
            "git checkout -b feat/new && git merge origin/main",
            "git checkout feat/other; git merge feat/y",
        ):
            assert block_merge_to_main.decide(command, str(repo)).blocked, command

    def test_merge_naming_main_outside_a_repository_keeps_the_word_rule(
        self, tmp_path: Path
    ) -> None:
        """The payload's own cwd is not a repo, so the branch is unknown: the old rule stands."""
        assert block_merge_to_main.decide("git merge main", str(tmp_path)).blocked
        assert not block_merge_to_main.decide("git merge feat/y", str(tmp_path)).blocked

    def test_merge_on_main_cwd_without_target_still_blocks(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "cwd_main", "main")
        assert block_merge_to_main.decide("git merge feature-x", str(repo)).blocked
        assert block_merge_to_main.decide("bash -c 'git merge feature-x'", str(repo)).blocked

    @pytest.mark.parametrize(
        "command",
        [
            'echo "$(git merge feature-x)"',
            'printf "%s" "$(git merge feature-x)"',
            'git commit -m "$(git merge feature-x)"',
            "echo `git merge feature-x`",
        ],
    )
    def test_a_merge_inside_a_substitution_blocks_on_main(
        self, tmp_path: Path, command: str
    ) -> None:
        """Item 210, O-7: a text-only command still runs what a `$(...)` in its arguments holds."""
        repo = _make_repo(tmp_path, "subst_main", "main")
        assert block_merge_to_main.decide(command, str(repo)).blocked, command

    def test_a_substitution_without_a_merge_does_not_block(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "subst_plain", "main")
        for command in ('echo "$(date)"', "git commit -m \"$(cat <<'EOF'\nx\nEOF\n)\""):
            assert not block_merge_to_main.decide(command, str(repo)).blocked, command

    @pytest.mark.parametrize(
        "command",
        [
            "echo 'the form $(git merge main) is quoted text'",
            'printf "%s\\n" "escaped: \\$(git merge main)"',
            "echo 'a single-quoted $( and nothing else: git merge main'",
        ],
    )
    def test_quoted_or_escaped_substitution_text_is_still_text(
        self, tmp_path: Path, command: str
    ) -> None:
        """Item 136 must hold: a `$(` the shell would not run does not make text a command."""
        repo = _make_repo(tmp_path, "subst_text", "main")
        assert not block_merge_to_main.decide(command, str(repo)).blocked, command

    def test_heredoc_prose_with_a_dollar_on_another_line_is_allowed(self, tmp_path: Path) -> None:
        """On a feature branch, a `$` in a heredoc counts only on the line that holds the merge."""
        repo = _make_repo(tmp_path, "heredoc_prose", "feat/x")
        command = "git commit -F - <<'EOF'\ncost was $5\nran git merge feat/y earlier\nEOF"
        assert not block_merge_to_main.decide(command, str(repo)).blocked

    # --- item 211: a line continuation inside a heredoc body ------------------
    @pytest.mark.parametrize(
        "command",
        [
            "bash <<EOF\ngit $OPTS \\\nmerge x\nEOF",
            "bash <<EOF\ngit \\\n$OPTS \\\nmerge x\nEOF",
            "bash <<'EOF'\ngit $OPTS \\\nmerge x\nEOF",
            "bash <<EOF\ngit $OPTS \\\r\nmerge x\nEOF",
        ],
    )
    def test_heredoc_continuation_does_not_hide_an_expansion(
        self, tmp_path: Path, command: str
    ) -> None:
        """The shell joins a backslash-newline, so `git $OPTS \\` then `merge x` is one command
        with an expansion beside the merge: it cannot be placed, exactly as on one line."""
        repo = _make_repo(tmp_path, "heredoc_continued", "feat/x")
        one_line = "bash <<EOF\ngit $OPTS merge x\nEOF"
        assert block_merge_to_main.decide(one_line, str(repo)).blocked
        assert block_merge_to_main.decide(command, str(repo)).blocked, command

    @pytest.mark.parametrize(
        "command",
        [
            # No expansion anywhere: a continued merge on a feature branch stays allowed.
            "bash <<EOF\ngit \\\nmerge x\nEOF",
            # A continued prose line that holds no merge command.
            "git commit -F - <<EOF\nfix: price is $5 \\\nper merge\nEOF",
            # The `$` is on a line that is not continued into the merge's line.
            "cat <<EOF\nIt costs $5.\ngit merge \\\nx\nEOF",
        ],
    )
    def test_heredoc_continuation_without_an_expansion_beside_the_merge_is_allowed(
        self, tmp_path: Path, command: str
    ) -> None:
        repo = _make_repo(tmp_path, "heredoc_continued_ok", "feat/x")
        assert not block_merge_to_main.decide(command, str(repo)).blocked, command

    # --- defect (i): merge-base / merge-tree false positive -----------------
    def test_defect_i_merge_base_is_not_a_merge(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "merge_base_main", "main")
        result = block_merge_to_main.decide("git merge-base main HEAD", str(repo))
        assert not result.blocked, "read-only `git merge-base` must never block"

    def test_defect_i_merge_tree_is_not_a_merge(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "merge_tree_main", "main")
        result = block_merge_to_main.decide("git merge-tree main feature-x", str(repo))
        assert not result.blocked, "read-only `git merge-tree` must never block"

    def test_defect_i_real_merge_still_caught(self, tmp_path: Path) -> None:
        # The tightened regex must still catch the real thing right next to the
        # plumbing command it now excludes.
        repo = _make_repo(tmp_path, "merge_base_then_real", "main")
        result = block_merge_to_main.decide("git merge feature-x --no-ff", str(repo))
        assert result.blocked

    # --- defect (ii): cwd resolved in the invocation's own worktree ---------
    def test_defect_ii_resolves_invocation_cwd_not_ambient(self, tmp_path: Path) -> None:
        main_repo = _make_repo(tmp_path, "defect_ii_main", "main")
        feature_repo = _make_repo(tmp_path, "defect_ii_feature", "feat/z")
        # A command with no literal "main"/"master" token, so only the
        # dominant-direction (cwd-based) branch check can possibly fire.
        command = "git merge other-branch --no-ff"
        assert not block_merge_to_main.decide(command, str(feature_repo)).blocked
        assert block_merge_to_main.decide(command, str(main_repo)).blocked

    # --- wiki-freshness extension (ci/doc-merge-gate, merge=publish gate 5),
    # --- re-scoped to PUSH-only (chore/merge-channel-alignment, 2026-07-19).
    def test_stale_wiki_does_not_block_a_local_merge(self, tmp_path: Path) -> None:
        """Regression for carry-forward item 18 — the defect this re-scope dissolves.

        A local merge publishes nothing, so it must NOT be gated on doc freshness.
        Gating it made a branch that had just refreshed the wiki unmergeable: standing
        on `main`, the guard read main's still-stale checkpoint against main's HEAD and
        blocked — the block triggered by the very state the merge would fix. The publish
        moments are the push (below) and the PR merge (gated in CI).
        """
        repo = _make_repo(tmp_path, "merge_confirm_stale_wiki", "main")
        _add_wiki_checkpoint(repo, drift_file_count=WIKI_BLOCK_THRESHOLD)
        result = block_merge_to_main.decide(
            "CLAUDE_CONFIRM_MERGE=1 git merge feature-x --no-ff", str(repo)
        )
        assert not result.blocked, (
            "a local merge must not be gated on wiki freshness — it publishes nothing"
        )

    def test_stale_wiki_still_blocks_a_push_to_main(self, tmp_path: Path) -> None:
        """The other half of the re-scope: push IS the publish, so the arm stays here."""
        repo = _make_repo(tmp_path, "push_confirm_stale_wiki", "main")
        _add_wiki_checkpoint(repo, drift_file_count=WIKI_BLOCK_THRESHOLD)
        result = block_merge_to_main.decide(
            "CLAUDE_CONFIRM_MERGE=1 git push origin main", str(repo)
        )
        assert result.blocked, "a direct push to main republishes — stale wiki must block"
        assert "wiki" in " ".join(result.messages).lower()

    def test_stale_wiki_block_names_what_clears_it_today(self, tmp_path: Path) -> None:
        """Item 98: the block counts UN-INSPECTED paths, and a scoped pass's coverage record
        clears it without moving `.last_ingest_sha`. The message must say so, and must not
        send the reader to advance the checkpoint as the only way through."""
        repo = _make_repo(tmp_path, "push_confirm_stale_wiki_words", "main")
        _add_wiki_checkpoint(repo, drift_file_count=WIKI_BLOCK_THRESHOLD)
        result = block_merge_to_main.decide(
            "CLAUDE_CONFIRM_MERGE=1 git push origin main", str(repo)
        )
        assert result.blocked
        text = " ".join(result.messages)
        assert f"{WIKI_BLOCK_THRESHOLD} un-inspected" in text
        assert "python scripts/wiki_freshness.py record" in text
        assert "to advance docs/wiki/.last_ingest_sha before merging" not in text

    def test_wiki_freshness_allows_confirm_hatch_when_fresh(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "merge_confirm_fresh_wiki", "main")
        _add_wiki_checkpoint(repo, drift_file_count=1)
        result = block_merge_to_main.decide(
            "CLAUDE_CONFIRM_MERGE=1 git push origin main", str(repo)
        )
        assert not result.blocked

    def test_wiki_freshness_allows_when_no_baseline_yet(self, tmp_path: Path) -> None:
        # No docs/wiki/ dir at all — same repo shape every other test in this class uses.
        repo = _make_repo(tmp_path, "merge_confirm_no_wiki", "main")
        result = block_merge_to_main.decide(
            "CLAUDE_CONFIRM_MERGE=1 git push origin main", str(repo)
        )
        assert not result.blocked

    def test_wiki_freshness_not_reached_without_confirm_hatch(self, tmp_path: Path) -> None:
        # Missing-confirm blocks first, on its own message — the wiki check is never reached
        # (and if it were, this fixture's stale wiki would block too, so this also proves
        # ordering: the cheaper/simpler check short-circuits first).
        repo = _make_repo(tmp_path, "merge_no_confirm_stale_wiki", "main")
        _add_wiki_checkpoint(repo, drift_file_count=WIKI_BLOCK_THRESHOLD)
        result = block_merge_to_main.decide("git merge feature-x --no-ff", str(repo))
        assert result.blocked
        assert result.messages == block_merge_to_main._MESSAGE_LINES

    def test_git_operation_check_does_not_block_on_stale_wiki(self, tmp_path: Path) -> None:
        """Native `pre-merge-commit` adapter mirrors `decide`: merge is not a publish."""
        repo = _make_repo(tmp_path, "op_stale_wiki", "main")
        _add_wiki_checkpoint(repo, drift_file_count=WIKI_BLOCK_THRESHOLD)
        result = block_merge_to_main.git_operation_check(
            "main", env={"CLAUDE_CONFIRM_MERGE": "1"}, repo_root=str(repo)
        )
        assert not result.blocked

    def test_git_push_check_blocks_on_stale_wiki(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "push_stale_wiki", "main")
        _add_wiki_checkpoint(repo, drift_file_count=WIKI_BLOCK_THRESHOLD)
        result = block_merge_to_main.git_push_check(
            "refs/heads/main", env={"CLAUDE_CONFIRM_MERGE": "1"}, repo_root=str(repo)
        )
        assert result.blocked


class TestBlockSecretsUnit:
    def test_block_api_key_in_command(self) -> None:
        result = block_secrets.decide("Bash", {"command": "echo sk-ant-" + "a" * 30})
        assert result.blocked
        assert "Anthropic API key" in result.messages[0]

    def test_allow_ordinary_edit(self) -> None:
        result = block_secrets.decide("Edit", {"file_path": "app.py", "new_string": "x = 1"})
        assert not result.blocked

    def test_block_write_to_dotenv(self) -> None:
        result = block_secrets.decide(
            "Write", {"file_path": "configs/.env.local", "content": "X=1"}
        )
        assert result.blocked
        assert "secret file" in result.messages[0]

    def test_allow_write_to_lookalike_path(self) -> None:
        # "app.env" doesn't match the anchored secret-path pattern (must be
        # exactly `.env`/`.env.<suffix>`/`.api_key`/... as the whole basename).
        result = block_secrets.decide("Write", {"file_path": "configs/app.env", "content": "X=1"})
        assert not result.blocked

    def test_allow_read_of_secret_path(self) -> None:
        # Pattern 2 (secret-file path) only applies to Edit/Write.
        result = block_secrets.decide("Read", {"file_path": ".api_key"})
        assert not result.blocked

    def test_block_hardcoded_env_assignment(self) -> None:
        result = block_secrets.decide(
            "Bash", {"command": "ANTHROPIC_API_KEY=" + "b" * 20 + " python app.py"}
        )
        assert result.blocked
        assert "env-var assignment" in result.messages[0]


class TestRouteSecurityLintUnit:
    _GOOD = "_safe_username(u)\n_within(p, OUTPUT_DIR)\nopen(p)"
    _BAD = "p = OUTPUT_DIR / u\nopen(p)"

    def test_block_unguarded_fs_route(self) -> None:
        content = f'@bp.route("/x/<u>")\ndef f(u):\n    {self._BAD}'
        result = route_security_lint.decide("blueprints/foo.py", content)
        assert result.blocked
        assert "_safe_username()" in result.messages[1]
        assert "_within()" in result.messages[1]

    def test_allow_guarded_fs_route(self) -> None:
        content = f'@bp.route("/x/<u>")\ndef f(u):\n    {self._GOOD}'
        result = route_security_lint.decide("blueprints/foo.py", content)
        assert not result.blocked

    def test_allow_non_route_file(self) -> None:
        content = f'@bp.route("/x/<u>")\ndef f(u):\n    {self._BAD}'
        result = route_security_lint.decide("utils.py", content)
        assert not result.blocked

    def test_allow_route_without_fs_indicator(self) -> None:
        content = '@bp.route("/x")\ndef f():\n    return jsonify({})'
        result = route_security_lint.decide("blueprints/foo.py", content)
        assert not result.blocked

    def test_allow_partially_guarded_reports_only_missing(self) -> None:
        content = f'@bp.route("/x/<u>")\ndef f(u):\n    _safe_username(u)\n    {self._BAD}'
        result = route_security_lint.decide("blueprints/foo.py", content)
        assert result.blocked
        assert "_safe_username()" not in result.messages[1]
        assert "_within()" in result.messages[1]


class TestRuffChangedUnit:
    def test_allow_no_staged_files(self) -> None:
        result = ruff_changed.check_files([])
        assert not result.blocked

    def test_block_lint_violation(self, tmp_path: Path) -> None:
        bad = tmp_path / "bad.py"
        bad.write_text("import os\nx=1\n", encoding="utf-8")  # unused import + no-space-around-=
        result = ruff_changed.check_files([str(bad)])
        assert result.blocked
        assert "ruff-changed" in result.messages[-2] or "ruff-changed" in "".join(result.messages)

    def test_allow_clean_formatted_file(self, tmp_path: Path) -> None:
        good = tmp_path / "good.py"
        good.write_text('"""Module."""\n\nx = 1\n', encoding="utf-8")
        result = ruff_changed.check_files([str(good)])
        assert not result.blocked

    def test_claude_check_skips_non_commit_commands(self) -> None:
        result = ruff_changed.claude_check({"tool_input": {"command": "git status"}})
        assert not result.blocked


class TestVerifyBinaryOnPathUnit:
    """No OLD-side equivalent — this guard is new surface
    (`feat/verify-dont-assume-guard`). Hand-tested against the real
    `hooks/bash-dispatcher.sh` during authoring (this branch's design note
    has the transcripts); this class is the fast, subprocess-free unit
    matrix covering the same cases plus edge coverage."""

    def test_allow_real_binary(self) -> None:
        result = verify_binary_on_path.decide("python --version")
        assert not result.blocked

    def test_brace_group_braces_are_not_binaries(self) -> None:
        """Item 123: `{` and `}` are reserved words. Blocked an epic refuter as
        "'{', '}' not found on PATH"."""
        result = verify_binary_on_path.decide("{ python -V; python --version; } | python -V")
        assert not result.blocked, result.messages

    def test_brace_group_first_command_is_still_checked(self) -> None:
        result = verify_binary_on_path.decide("{ definitely_missing_tool_xyz; python -V; }")
        assert result.blocked
        assert "'definitely_missing_tool_xyz'" in result.messages[0]
        assert "'{'" not in result.messages[0] and "'}'" not in result.messages[0]

    def test_missing_python_tool_message_names_python_dash_m(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Item 124: a bare `ruff` (not on PATH here) stopped a pipeline implementer, and
        every agent rediscovered `python -m ruff`. When the missing name is importable as a
        module by this interpreter, the block says the exact replacement."""
        real_which = shutil.which
        monkeypatch.setattr(
            shutil,  # the same module object the guard calls `shutil.which` on
            "which",
            lambda name: None if name in ("ruff", "pytest") else real_which(name),
        )
        result = verify_binary_on_path.decide("ruff check . && pytest -q")
        assert result.blocked
        text = "\n".join(result.messages)
        assert "python -m ruff" in text
        assert "python -m pytest" in text

    def test_missing_non_module_tool_gets_no_python_hint(self) -> None:
        result = verify_binary_on_path.decide("definitely_missing_tool_xyz --flag")
        assert "python -m" not in "\n".join(result.messages)

    def test_block_missing_binary(self) -> None:
        result = verify_binary_on_path.decide("definitely_missing_tool_xyz --flag")
        assert result.blocked
        assert "definitely_missing_tool_xyz" in result.messages[0]
        assert "not found on PATH" in result.messages[0]

    def test_block_message_does_not_overclaim(self) -> None:
        """Charter C-0: the message must stay factual about a PATH lookup —
        never imply this guard verifies a claim or catches more than a
        missing binary (owner directive)."""
        result = verify_binary_on_path.decide("definitely_missing_tool_xyz")
        text = " ".join(result.messages)
        assert "never assume" not in text.lower()

    def test_allow_empty_command(self) -> None:
        assert not verify_binary_on_path.decide("").blocked
        assert not verify_binary_on_path.decide("   ").blocked

    def test_allow_stderr_redirect_fd_duplication(self) -> None:
        """Regression: hand-tested finding, not a hypothesis. `2>&1` was
        first mis-split — `&` read as the background operator — carving `1`
        out as its own segment and blocking it as a "missing binary". This
        exact command (`python -m mypy . 2>&1 | tail -5`) is one this
        branch's own gate run used; caught before it shipped."""
        result = verify_binary_on_path.decide("python -m mypy . 2>&1 | tail -5")
        assert not result.blocked

    def test_allow_combined_redirect_and_fd_dup_variants(self) -> None:
        for cmd in ("python 2>&1", "python >&2", "python 1>&2", "python &> out.log"):
            assert not verify_binary_on_path.decide(cmd).blocked, cmd

    def test_block_still_reached_through_a_redirect(self) -> None:
        """The redirect fix must not become a blanket exemption — a genuinely
        missing binary right next to a redirect is still caught."""
        result = verify_binary_on_path.decide("definitely_missing_tool_xyz 2>&1")
        assert result.blocked

    def test_allow_real_background_operator_still_splits(self) -> None:
        """A bare trailing `&` (real backgrounding, not a redirect) must
        still act as a segment boundary."""
        result = verify_binary_on_path.decide("sleep 5 & wait")
        assert not result.blocked

    def test_block_missing_binary_before_background_operator(self) -> None:
        result = verify_binary_on_path.decide("definitely_missing_tool_xyz &")
        assert result.blocked

    def test_allow_python_dash_m(self) -> None:
        """`python -m X` — the binary is `python`; `X` is a module name, not
        a separate token this guard should try to resolve on PATH."""
        result = verify_binary_on_path.decide("python -m ruff check .")
        assert not result.blocked

    def test_allow_env_assignment_prefix(self) -> None:
        result = verify_binary_on_path.decide('FOO=bar BAZ="a b" python -c "print(1)"')
        assert not result.blocked

    def test_block_through_chain_operator(self) -> None:
        result = verify_binary_on_path.decide("git status && definitely_missing_tool_xyz")
        assert result.blocked

    def test_block_through_pipe(self) -> None:
        result = verify_binary_on_path.decide("git status | definitely_missing_tool_xyz")
        assert result.blocked

    def test_allow_guarded_by_double_pipe(self) -> None:
        """A segment followed by `||` is a defensive probe the command's own
        author already handles — deliberately not checked (module docstring
        "Deliberate exemptions")."""
        result = verify_binary_on_path.decide("definitely_missing_tool_xyz || echo fallback")
        assert not result.blocked

    def test_allow_probe_commands(self) -> None:
        assert not verify_binary_on_path.decide("command -v definitely_missing_tool_xyz").blocked
        assert not verify_binary_on_path.decide("which definitely_missing_tool_xyz").blocked

    def test_allow_shell_builtin(self) -> None:
        assert not verify_binary_on_path.decide("cd /tmp && ls").blocked

    def test_allow_uncertain_command_substitution(self) -> None:
        """Fail-open: `$(...)` means this scanner cannot trust its own
        segment boundaries, so the whole command is allowed unchecked."""
        result = verify_binary_on_path.decide("echo $(definitely_missing_tool_xyz)")
        assert not result.blocked

    def test_allow_uncertain_backtick_substitution(self) -> None:
        result = verify_binary_on_path.decide("echo `definitely_missing_tool_xyz`")
        assert not result.blocked

    def test_allow_uncertain_subshell(self) -> None:
        result = verify_binary_on_path.decide("(definitely_missing_tool_xyz)")
        assert not result.blocked

    def test_allow_uncertain_unbalanced_quote(self) -> None:
        result = verify_binary_on_path.decide('echo "unterminated')
        assert not result.blocked

    def test_allow_windows_style_path_to_real_binary(self) -> None:
        """The historical false-ALLOW path shape, hand-tested: a native
        Windows absolute path to a binary that genuinely exists must resolve
        correctly, not be misread as missing."""
        py = shutil.which("python")
        assert py is not None, "this test environment must have python on PATH"
        result = verify_binary_on_path.decide(f'"{py}" --version')
        assert not result.blocked

    def test_block_windows_style_path_to_missing_binary(self) -> None:
        result = verify_binary_on_path.decide(r'"C:\NoSuchDir\NoSuchTool.exe" --flag')
        assert result.blocked

    def test_allow_msys_style_path_never_checked(self) -> None:
        """A Git-Bash `/c/...`-style path is skipped, not resolved — hand-
        tested finding: native Windows Python's `shutil.which` reads a REAL
        binary at this path shape as missing (a false BLOCK), so this guard
        deliberately does not check it at all rather than guess wrong."""
        result = verify_binary_on_path.decide("/c/NoSuchDir/NoSuchTool.exe --flag")
        assert not result.blocked

    def test_claude_check_reads_command_field(self) -> None:
        result = verify_binary_on_path.claude_check(
            {"tool_input": {"command": "definitely_missing_tool_xyz"}}
        )
        assert result.blocked

    def test_claude_check_allows_missing_command_field(self) -> None:
        result = verify_binary_on_path.claude_check({"tool_input": {}})
        assert not result.blocked


class TestValidateContextUnit:
    def test_block_invalid_json(self) -> None:
        result = validate_context.decide("output/alex/context_1.json", "{not valid", REPO_ROOT)
        assert result.blocked
        assert "not valid JSON" in result.messages[0]

    def test_allow_valid_json(self) -> None:
        result = validate_context.decide(
            "output/alex/context_1.json", json.dumps({"resume_text": "x"}), REPO_ROOT
        )
        assert not result.blocked

    def test_allow_non_context_path(self) -> None:
        result = validate_context.decide("output/alex/resume.md", "{not valid", REPO_ROOT)
        assert not result.blocked

    def test_allow_empty_content(self) -> None:
        result = validate_context.decide("output/alex/context_1.json", "", REPO_ROOT)
        assert not result.blocked


# --------------------------------------------------------------------------- #
# 2. OLD-vs-NEW equivalence — real subprocess execution through the real
#    `.claude-plugin/hooks/*.sh` wrappers, byte-correct JSON via json.dumps.
# --------------------------------------------------------------------------- #


class TestRequireFeatureBranchEquivalence:
    def test_clear_block_on_main(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "eq_rfb_main", "main")
        payload = {"tool_name": "Edit", "tool_input": {"file_path": str(repo / "app.py")}}
        old = _run_old(old_hooks, "require-feature-branch", payload, subprocess_cwd=repo)
        new = _run_new("require-feature-branch", payload, subprocess_cwd=repo)
        _assert_equivalent(old, new, message_substrings=("BLOCKED (require-feature-branch)",))
        assert old[0] == 2

    def test_clear_allow_on_feature_branch(
        self, old_hooks: dict[str, Path], tmp_path: Path
    ) -> None:
        repo = _make_repo(tmp_path, "eq_rfb_feature", "feat/thing")
        payload = {"tool_name": "Edit", "tool_input": {"file_path": str(repo / "app.py")}}
        old = _run_old(old_hooks, "require-feature-branch", payload, subprocess_cwd=repo)
        new = _run_new("require-feature-branch", payload, subprocess_cwd=repo)
        _assert_equivalent(old, new)
        assert old[0] == 0

    def test_edge_allow_hatch_env(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "eq_rfb_hatch", "main")
        payload = {"tool_name": "Edit", "tool_input": {"file_path": str(repo / "app.py")}}
        old = _run_old(
            old_hooks,
            "require-feature-branch",
            payload,
            subprocess_cwd=repo,
            extra_env={"CLAUDE_ALLOW_MAIN_EDITS": "1"},
        )
        new = _run_new(
            "require-feature-branch",
            payload,
            subprocess_cwd=repo,
            extra_env={"CLAUDE_ALLOW_MAIN_EDITS": "1"},
        )
        _assert_equivalent(old, new)
        assert old[0] == 0


class TestBlockMergeToMainEquivalence:
    def test_clear_block_dominant_direction(
        self, old_hooks: dict[str, Path], tmp_path: Path
    ) -> None:
        repo = _make_repo(tmp_path, "eq_bmtm_main", "main")
        payload = {"tool_input": {"command": "git merge feature-x --no-ff"}, "cwd": str(repo)}
        old = _run_old(old_hooks, "block-merge-to-main", payload, subprocess_cwd=repo)
        new = _run_new("block-merge-to-main", payload, subprocess_cwd=repo)
        _assert_equivalent(old, new, message_substrings=("BLOCKED (block-merge-to-main)",))
        assert old[0] == 2

    def test_clear_allow_unrelated_command(
        self, old_hooks: dict[str, Path], tmp_path: Path
    ) -> None:
        payload = {"tool_input": {"command": "git status"}, "cwd": str(tmp_path)}
        old = _run_old(old_hooks, "block-merge-to-main", payload, subprocess_cwd=tmp_path)
        new = _run_new("block-merge-to-main", payload, subprocess_cwd=tmp_path)
        _assert_equivalent(old, new)
        assert old[0] == 0

    def test_edge_allow_confirm_hatch(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "eq_bmtm_hatch", "main")
        payload = {
            "tool_input": {"command": "CLAUDE_CONFIRM_MERGE=1 git merge feature-x --no-ff"},
            "cwd": str(repo),
        }
        old = _run_old(old_hooks, "block-merge-to-main", payload, subprocess_cwd=repo)
        new = _run_new("block-merge-to-main", payload, subprocess_cwd=repo)
        _assert_equivalent(old, new)
        assert old[0] == 0

    def test_edge_block_push_to_main(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        payload = {"tool_input": {"command": "git push origin main"}, "cwd": str(tmp_path)}
        old = _run_old(old_hooks, "block-merge-to-main", payload, subprocess_cwd=tmp_path)
        new = _run_new("block-merge-to-main", payload, subprocess_cwd=tmp_path)
        _assert_equivalent(old, new, message_substrings=("BLOCKED (block-merge-to-main)",))
        assert old[0] == 2

    # --- defect (i) regression: OLD wrongly blocks, NEW correctly allows ----
    def test_defect_i_regression_merge_base(
        self, old_hooks: dict[str, Path], tmp_path: Path
    ) -> None:
        repo = _make_repo(tmp_path, "eq_defect_i", "main")
        payload = {"tool_input": {"command": "git merge-base main HEAD"}, "cwd": str(repo)}
        old = _run_old(old_hooks, "block-merge-to-main", payload, subprocess_cwd=repo)
        new = _run_new("block-merge-to-main", payload, subprocess_cwd=repo)
        assert old[0] == 2, "documents the pre-fix false positive on a read-only command"
        assert new[0] == 0, "the fixed guard must not block git merge-base"

    # --- defect (ii) regression: OLD misresolves via ambient cwd, NEW uses the
    #     PreToolUse `cwd` field ------------------------------------------------
    def test_defect_ii_regression_cross_worktree_cwd(
        self, old_hooks: dict[str, Path], tmp_path: Path
    ) -> None:
        main_repo = _make_repo(tmp_path, "eq_defect_ii_main", "main")
        feature_repo = _make_repo(tmp_path, "eq_defect_ii_feature", "feat/somewhere")
        # No literal "main"/"master" token in the command — only the
        # dominant-direction cwd-based branch check can fire.
        command = "git merge other-branch --no-ff"
        # The invoking agent's own worktree (the PreToolUse `cwd` field) is the
        # FEATURE repo; the hook PROCESS's ambient cwd is (simulating the
        # defect) the MAIN checkout.
        payload = {"tool_input": {"command": command}, "cwd": str(feature_repo)}
        old = _run_old(old_hooks, "block-merge-to-main", payload, subprocess_cwd=main_repo)
        new = _run_new("block-merge-to-main", payload, subprocess_cwd=main_repo)
        assert old[0] == 2, "documents the pre-fix cross-worktree misfire"
        assert new[0] == 0, (
            "the fixed guard resolves branch from payload['cwd'], not the ambient process cwd"
        )


class TestBlockSecretsEquivalence:
    def test_clear_block_api_key(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        payload = {"tool_name": "Bash", "tool_input": {"command": "echo sk-ant-" + "a" * 30}}
        old = _run_old(old_hooks, "block-secrets", payload, subprocess_cwd=tmp_path)
        new = _run_new("block-secrets", payload, subprocess_cwd=tmp_path)
        _assert_equivalent(old, new, message_substrings=("Anthropic API key",))
        assert old[0] == 2

    def test_clear_allow_ordinary_edit(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        # Edit's real production route is edit-write-dispatcher, not the
        # GUARD_FILES default (bash-dispatcher, for the Bash-shaped case
        # above) — override to the file this payload shape actually takes.
        payload = {
            "tool_name": "Edit",
            "tool_input": {"file_path": "app.py", "new_string": "x = 1"},
        }
        old = _run_old(old_hooks, "block-secrets", payload, subprocess_cwd=tmp_path)
        new = _run_new(
            "block-secrets", payload, file="edit-write-dispatcher", subprocess_cwd=tmp_path
        )
        _assert_equivalent(old, new)
        assert old[0] == 0

    def test_edge_block_secret_file_write(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        # Same override rationale as test_clear_allow_ordinary_edit above:
        # Write's real route is edit-write-dispatcher.
        payload = {"tool_name": "Write", "tool_input": {"file_path": ".api_key", "content": "sk-x"}}
        old = _run_old(old_hooks, "block-secrets", payload, subprocess_cwd=tmp_path)
        new = _run_new(
            "block-secrets", payload, file="edit-write-dispatcher", subprocess_cwd=tmp_path
        )
        _assert_equivalent(old, new, message_substrings=("secret file",))
        assert old[0] == 2


class TestRouteSecurityLintEquivalence:
    _BAD_ROUTE = '@bp.route("/x/<u>")\ndef f(u):\n    p = OUTPUT_DIR / u\n    open(p)'
    _GOOD_ROUTE = '@bp.route("/x/<u>")\ndef f(u):\n    _safe_username(u)\n    _within(p, OUTPUT_DIR)\n    open(p)'

    def test_clear_block_unguarded_route(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        payload = {"tool_input": {"file_path": "blueprints/foo.py", "new_string": self._BAD_ROUTE}}
        old = _run_old(old_hooks, "route-security-lint", payload, subprocess_cwd=tmp_path)
        new = _run_new("route-security-lint", payload, subprocess_cwd=tmp_path)
        _assert_equivalent(old, new, message_substrings=("route-security-lint",))
        assert old[0] == 2

    def test_clear_allow_guarded_route(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        payload = {"tool_input": {"file_path": "blueprints/foo.py", "new_string": self._GOOD_ROUTE}}
        old = _run_old(old_hooks, "route-security-lint", payload, subprocess_cwd=tmp_path)
        new = _run_new("route-security-lint", payload, subprocess_cwd=tmp_path)
        _assert_equivalent(old, new)
        assert old[0] == 0

    def test_edge_allow_non_route_file(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        payload = {"tool_input": {"file_path": "utils.py", "new_string": self._BAD_ROUTE}}
        old = _run_old(old_hooks, "route-security-lint", payload, subprocess_cwd=tmp_path)
        new = _run_new("route-security-lint", payload, subprocess_cwd=tmp_path)
        _assert_equivalent(old, new)
        assert old[0] == 0


class TestValidateContextEquivalence:
    def test_clear_block_invalid_json(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        payload = {
            "tool_input": {"file_path": "output/alex/context_1.json", "new_string": "{not valid"}
        }
        old = _run_old(old_hooks, "validate-context", payload, subprocess_cwd=tmp_path)
        new = _run_new("validate-context", payload, subprocess_cwd=tmp_path)
        _assert_equivalent(old, new, message_substrings=("not valid JSON",))
        assert old[0] == 2

    def test_clear_allow_valid_json(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        payload = {
            "tool_input": {"file_path": "output/alex/context_1.json", "new_string": '{"a": 1}'}
        }
        old = _run_old(old_hooks, "validate-context", payload, subprocess_cwd=tmp_path)
        new = _run_new("validate-context", payload, subprocess_cwd=tmp_path)
        _assert_equivalent(old, new)
        assert old[0] == 0

    def test_edge_allow_non_context_path(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        payload = {"tool_input": {"file_path": "resumes/alex.docx", "new_string": "{not valid"}}
        old = _run_old(old_hooks, "validate-context", payload, subprocess_cwd=tmp_path)
        new = _run_new("validate-context", payload, subprocess_cwd=tmp_path)
        _assert_equivalent(old, new)
        assert old[0] == 0


class TestRuffChangedEquivalence:
    def test_edge_allow_non_commit_command(
        self, old_hooks: dict[str, Path], tmp_path: Path
    ) -> None:
        payload = {"tool_input": {"command": "git status"}}
        old = _run_old(old_hooks, "ruff-changed", payload, subprocess_cwd=tmp_path)
        new = _run_new("ruff-changed", payload, subprocess_cwd=tmp_path)
        _assert_equivalent(old, new)
        assert old[0] == 0

    def test_clear_allow_no_staged_python(self, old_hooks: dict[str, Path], tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "eq_ruff_none", "feat/x")
        (repo / "README.md").write_text("hello\n", encoding="utf-8")
        _git(["add", "README.md"], cwd=repo)
        payload = {"tool_input": {"command": "git commit -m x"}}
        old = _run_old(old_hooks, "ruff-changed", payload, subprocess_cwd=repo)
        new = _run_new("ruff-changed", payload, subprocess_cwd=repo)
        _assert_equivalent(old, new)
        assert old[0] == 0

    def test_clear_block_staged_lint_violation(
        self, old_hooks: dict[str, Path], tmp_path: Path
    ) -> None:
        repo = _make_repo(tmp_path, "eq_ruff_bad", "feat/x")
        (repo / "bad.py").write_text("import os\nx=1\n", encoding="utf-8")
        _git(["add", "bad.py"], cwd=repo)
        payload = {"tool_input": {"command": "git commit -m x"}}
        old = _run_old(old_hooks, "ruff-changed", payload, subprocess_cwd=repo)
        new = _run_new("ruff-changed", payload, subprocess_cwd=repo)
        # ruff's exact diagnostic transcript is environment-dependent (line/col
        # noise), so compare exit code + the fixed guidance text, not the full
        # stderr byte-for-byte.
        assert old[0] == new[0] == 2
        assert "ruff-changed" in old[1]
        assert "ruff-changed" in new[1]


# --------------------------------------------------------------------------- #
# 3. Native git-hook adapters (no OLD equivalent — new surface).
# --------------------------------------------------------------------------- #


def _run_git_hook(
    event: str, *args: str, cwd: Path, stdin: str = ""
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed argv, test-authored input
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "enforcement" / "adapters" / "git_hook.py"),
            event,
            *args,
        ],
        cwd=str(cwd),
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class TestGitHookAdapter:
    def test_pre_commit_blocks_on_main(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "git_hook_main", "main")
        result = _run_git_hook("pre-commit", cwd=repo)
        assert result.returncode != 0
        assert "require-feature-branch" in result.stderr

    def test_pre_commit_allows_on_feature_branch(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "git_hook_feature", "feat/thing")
        result = _run_git_hook("pre-commit", cwd=repo)
        assert result.returncode == 0

    def test_pre_merge_commit_blocks_on_main(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "git_hook_merge_main", "main")
        result = _run_git_hook("pre-merge-commit", cwd=repo)
        assert result.returncode != 0
        assert "block-merge-to-main" in result.stderr

    def test_pre_merge_commit_allows_with_confirm_hatch(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "git_hook_merge_hatch", "main")
        env = dict(os.environ)
        env["CLAUDE_CONFIRM_MERGE"] = "1"
        result = subprocess.run(  # noqa: S603 - fixed argv, test-authored env
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "enforcement" / "adapters" / "git_hook.py"),
                "pre-merge-commit",
            ],
            cwd=str(repo),
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            check=False,
        )
        assert result.returncode == 0

    def test_pre_push_blocks_main_ref(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "git_hook_push_main", "feat/x")
        stdin = "refs/heads/feat/x abc123 refs/heads/main def456\n"
        result = _run_git_hook(
            "pre-push", "origin", "https://example.invalid/repo.git", cwd=repo, stdin=stdin
        )
        assert result.returncode != 0

    def test_pre_push_allows_feature_ref(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "git_hook_push_feature", "feat/x")
        stdin = "refs/heads/feat/x abc123 refs/heads/feat/x abc123\n"
        result = _run_git_hook(
            "pre-push", "origin", "https://example.invalid/repo.git", cwd=repo, stdin=stdin
        )
        assert result.returncode == 0


# --------------------------------------------------------------------------- #
# 4. Edit|Write dispatcher (PX-37) — one process, all five guards, no
#    short-circuit (no OLD equivalent — new surface). Exercises the real
#    edit-write-dispatcher hook via the same _run_hook helper the
#    OLD-vs-NEW equivalence classes above use.
# --------------------------------------------------------------------------- #


class TestEditWriteDispatcher:
    """PX-37: require-feature-branch, require-evidence-before-fix,
    require-consumer-enumeration, block-secrets, validate-context,
    route-security-lint, and (since work item 87) interrogative-witness all run
    in one process, and every blocked guard's messages appear — proving there's
    no short-circuit."""

    def test_guard_order_is_exactly_the_edit_write_guards(self) -> None:
        # The plan gate leads (fix/python-direct-hooks-plan-gate): it was its own hook.
        assert claude_dispatcher._GUARD_ORDER[0] == "check-plan-approved"
        assert set(claude_dispatcher._GUARD_ORDER) == {
            "check-plan-approved",
            "require-feature-branch",
            "require-evidence-before-fix",
            "require-consumer-enumeration",
            "block-secrets",
            "validate-context",
            "route-security-lint",
            "block-record-rewrite",
            "interrogative-witness",
        }

    def test_allow_when_all_five_allow(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "dispatch_allow", "feat/x")
        payload = {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(repo / "app.py"), "new_string": "x = 1\n"},
        }
        code, err = _run_hook("edit-write-dispatcher", payload, subprocess_cwd=repo)
        assert code == 0, err

    def test_block_on_main_single_guard(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path, "dispatch_main", "main")
        payload = {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(repo / "app.py"), "new_string": "x = 1\n"},
        }
        code, err = _run_hook("edit-write-dispatcher", payload, subprocess_cwd=repo)
        assert code == 2
        assert "require-feature-branch" in err

    def test_aggregates_two_simultaneous_blocks_no_short_circuit(self, tmp_path: Path) -> None:
        """require-feature-branch (on main) AND block-secrets (embedded key) both
        trip on one payload — both messages must appear, proving no short-circuit."""
        repo = _make_repo(tmp_path, "dispatch_double_block", "main")
        payload = {
            "tool_name": "Write",
            "tool_input": {
                "file_path": str(repo / "app.py"),
                "content": "KEY = 'sk-ant-" + "a" * 30 + "'\n",
            },
        }
        code, err = _run_hook("edit-write-dispatcher", payload, subprocess_cwd=repo)
        assert code == 2
        assert "require-feature-branch" in err
        assert "block-secrets" in err


# --------------------------------------------------------------------------- #
# 5. Bash dispatcher (feat/verify-dont-assume-guard) — one process, all four
#    guards, no short-circuit (no OLD equivalent for verify-binary-on-path;
#    the other three had standalone files, hand-tested byte-identical against
#    this dispatcher during authoring — see this branch's design note).
#    Exercises the real bash-dispatcher hook via the same
#    _run_hook helper the OLD-vs-NEW equivalence classes above use.
# --------------------------------------------------------------------------- #


class TestBlockSubagentGitStashUnit:
    """Epic C C1c (owner-directed 2026-09-24; C-11 recurrence): a subagent may not
    run a state-changing `git stash`. `list`/`show` stay allowed, and the main agent
    is never gated."""

    @pytest.mark.parametrize(
        "command",
        [
            "git stash",
            "git stash -u",
            "git stash push -m park",
            "git stash pop",
            "git stash apply stash@{0}",
            "git stash drop",
            "git stash clear",
            "git stash branch rescue",
            "git -C /c/Dev/sartor stash push",
            'git -C "a dir" stash pop',
            "git --no-pager stash apply",
            "git status; git stash drop",
            "git stash -u && pytest -q && git stash pop",
            "echo $(git stash)",
        ],
    )
    def test_subagent_mutation_blocks(self, command: str) -> None:
        result = block_subagent_git_stash.decide(command, is_subagent=True)
        assert result.blocked, command
        assert any("block-subagent-git-stash" in line for line in result.messages)

    @pytest.mark.parametrize(
        "command",
        [
            "git stash list",
            "git stash show -p stash@{0}",
            "git stash show --stat",
            'git commit -m "park the stash"',
            "git log --oneline | grep stash",
            "cat docs/stash.md",
            "git diff --cached --stat",
            "mygit stash",
            "",
        ],
    )
    def test_subagent_read_only_or_unrelated_allows(self, command: str) -> None:
        assert not block_subagent_git_stash.decide(command, is_subagent=True).blocked, command

    def test_main_agent_is_never_gated(self) -> None:
        assert not block_subagent_git_stash.decide("git stash -u", is_subagent=False).blocked

    def test_claude_check_keys_on_agent_id(self) -> None:
        sub_payload = {"agent_id": "x", "tool_input": {"command": "git stash pop"}}
        main_payload = {"tool_input": {"command": "git stash pop"}}
        blank_payload = {"agent_id": "", "tool_input": {"command": "git stash pop"}}
        assert block_subagent_git_stash.claude_check(sub_payload).blocked
        assert not block_subagent_git_stash.claude_check(main_payload).blocked
        assert not block_subagent_git_stash.claude_check(blank_payload).blocked


# Two backslash characters, built rather than typed: the defect this guard exists for
# is one layer silently halving a typed `\\`.
_B2 = "\\" * 2


class TestBlockDoubledBackslashUnit:
    """Item 142 (owner-directed 2026-10-07; C-11 recurrence): on Windows the Bash tool
    halves every doubled backslash before bash parses, so any command holding one is
    refused there. Other platforms are never gated
    (`docs/dev/diagnosis/heredoc-escape-guard.md`)."""

    @pytest.mark.parametrize(
        "command",
        [
            "python - <<'EOF'\nprint(\"a" + _B2 + 'nb")\nEOF',
            "cat > f.py <<'PYEOF'\nre.search(r\"" + _B2 + 'bword", t)\nPYEOF',
            "printf '%s' 'A" + _B2 + "b'",
            "grep -n 'Edit" + _B2 + "|Write' docs/dev/tooling.md",
            "sed -i 's/x/" + _B2 + "b/g' f.py",
            "ls C:" + _B2 + "Users",
            'echo "' + _B2 * 2 + '"',
        ],
    )
    def test_doubled_backslash_blocks_on_windows(self, command: str) -> None:
        result = block_doubled_backslash.decide(command, platform="win32")
        assert result.blocked, command
        assert result.messages[0].startswith("BLOCKED (block-doubled-backslash)")
        assert any("Write tool" in line for line in result.messages)

    @pytest.mark.parametrize(
        "command",
        [
            "printf '%s' 'A\\b'",
            "grep -n 'Edit\\|Write' docs/dev/tooling.md",
            "python - <<'EOF'\nprint(1)\nEOF",
            "echo hi",
            "",
        ],
    )
    def test_single_or_no_backslash_allows_on_windows(self, command: str) -> None:
        assert not block_doubled_backslash.decide(command, platform="win32").blocked, command

    @pytest.mark.parametrize("platform", ["linux", "darwin"])
    def test_other_platforms_are_never_gated(self, platform: str) -> None:
        command = "printf '%s' 'A" + _B2 + "b'"
        assert not block_doubled_backslash.decide(command, platform=platform).blocked

    def test_the_message_quotes_the_first_match(self) -> None:
        command = "echo start && grep 'x" + _B2 + "y' f"
        result = block_doubled_backslash.decide(command, platform="win32")
        assert result.messages[-1] == f"First match: {command!r}"

    def test_claude_check_follows_the_running_platform_and_gates_subagents(self) -> None:
        command = "printf '%s' 'A" + _B2 + "b'"
        main_payload = {"tool_input": {"command": command}}
        sub_payload = {"agent_id": "x", "tool_input": {"command": command}}
        expected = sys.platform == "win32"
        assert block_doubled_backslash.claude_check(main_payload).blocked is expected
        assert block_doubled_backslash.claude_check(sub_payload).blocked is expected
        assert not block_doubled_backslash.claude_check({}).blocked


# A command over the long-command budget: a heredoc'd script, the shape of all six
# recorded cuts (`docs/dev/diagnosis/bash-tool-transport.md` O7).
_LONG_SCRIPT = "python - <<'EOF'\n" + "print('padding')\n" * 600 + "EOF"


class TestBlockLongBashCommandUnit:
    """Item 158 (owner-directed 2026-10-08; C-11 recurrence): on Windows Git Bash cuts the
    Bash tool's command line at 8,186 characters, so a command whose wrapped length passes
    the budget is refused there. Other platforms are never gated
    (`docs/dev/diagnosis/bash-tool-transport.md`)."""

    def test_the_budget_leaves_room_for_the_measured_wrapper(self) -> None:
        """O4 measured the cut, O6 the harness's 408-character wrapper on this machine."""
        assert block_long_bash_command.CUT == 8186
        assert block_long_bash_command.BUDGET == 8186 - block_long_bash_command.RESERVE
        assert block_long_bash_command.BUDGET + 408 < block_long_bash_command.CUT

    def test_at_the_budget_allows_on_windows(self) -> None:
        command = "x" * block_long_bash_command.BUDGET
        assert not block_long_bash_command.decide(command, platform="win32").blocked

    def test_one_past_the_budget_blocks_on_windows(self) -> None:
        command = "x" * (block_long_bash_command.BUDGET + 1)
        result = block_long_bash_command.decide(command, platform="win32")
        assert result.blocked
        assert result.messages[0].startswith("BLOCKED (block-long-bash-command)")
        assert any("Write tool" in line for line in result.messages)

    def test_each_single_quote_costs_five(self) -> None:
        """The harness rewrites each ' as '"'"' (O1), so quotes reach the cut five times
        faster than other characters."""
        fits = block_long_bash_command.BUDGET // 5
        assert block_long_bash_command.wrapped_length("'" * fits) == 5 * fits
        assert not block_long_bash_command.decide("'" * fits, platform="win32").blocked
        assert block_long_bash_command.decide("'" * (fits + 1), platform="win32").blocked

    def test_a_recorded_cut_blocks(self) -> None:
        """O7 row 5, the shortest recorded cut: 7,846 characters with 58 single quotes."""
        command = "'" * 58 + "x" * (7846 - 58)
        assert block_long_bash_command.wrapped_length(command) == 8078
        assert block_long_bash_command.decide(command, platform="win32").blocked

    @pytest.mark.parametrize(
        "command",
        ["echo hi", "git status --short", "python - <<'EOF'\nprint(1)\nEOF", ""],
    )
    def test_ordinary_commands_allow_on_windows(self, command: str) -> None:
        assert not block_long_bash_command.decide(command, platform="win32").blocked, command

    @pytest.mark.parametrize("platform", ["linux", "darwin"])
    def test_other_platforms_are_never_gated(self, platform: str) -> None:
        assert not block_long_bash_command.decide(_LONG_SCRIPT, platform=platform).blocked

    def test_the_message_states_the_size_and_the_cut(self) -> None:
        result = block_long_bash_command.decide(_LONG_SCRIPT, platform="win32")
        size = block_long_bash_command.wrapped_length(_LONG_SCRIPT)
        assert f"{size:,} characters" in result.messages[0]
        assert "8,186" in result.messages[0]

    def test_claude_check_follows_the_running_platform_and_gates_subagents(self) -> None:
        main_payload = {"tool_input": {"command": _LONG_SCRIPT}}
        sub_payload = {"agent_id": "x", "tool_input": {"command": _LONG_SCRIPT}}
        expected = sys.platform == "win32"
        assert block_long_bash_command.claude_check(main_payload).blocked is expected
        assert block_long_bash_command.claude_check(sub_payload).blocked is expected
        assert not block_long_bash_command.claude_check({}).blocked


class TestBashDispatcher:
    """feat/verify-dont-assume-guard: block-secrets, block-merge-to-main,
    ruff-changed, and verify-binary-on-path all run in one process, and every
    blocked guard's messages appear — proving there's no short-circuit."""

    def test_guard_order_is_exactly_the_bash_guards(self) -> None:
        assert set(bash_dispatcher._GUARD_ORDER) == {
            "block-secrets",
            "block-merge-to-main",
            "ruff-changed",
            "verify-binary-on-path",
            "block-subagent-git-stash",
            "block-doubled-backslash",
            "block-long-bash-command",
            "block-personal-detail",
        }

    @pytest.mark.skipif(sys.platform != "win32", reason="the guard gates Windows only")
    def test_long_command_blocks_through_the_real_dispatcher(self, tmp_path: Path) -> None:
        """Item 158: an over-budget heredoc'd script exits 2 through bash-dispatcher, for the
        main agent and for a subagent alike."""
        for extra in ({}, {"agent_id": "a1b2c3"}):
            payload = {"tool_name": "Bash", **extra, "tool_input": {"command": _LONG_SCRIPT}}
            code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
            assert code == 2, extra
            assert "block-long-bash-command" in err

    @pytest.mark.skipif(sys.platform == "win32", reason="off Windows the guard allows")
    def test_long_command_allowed_off_windows(self, tmp_path: Path) -> None:
        payload = {
            "tool_name": "Bash",
            "tool_input": {"command": "python --version '" + "x" * 9000 + "'"},
        }
        code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
        assert code == 0, err
        assert "block-long-bash-command" not in err

    @pytest.mark.skipif(sys.platform != "win32", reason="the guard gates Windows only")
    def test_doubled_backslash_blocks_through_the_real_dispatcher(self, tmp_path: Path) -> None:
        """Item 142: the payload arrives as JSON on stdin, so the hook still sees both
        backslashes, and blocks, for the main agent and for a subagent alike."""
        command = "printf '%s' 'A" + _B2 + "b'"
        for extra in ({}, {"agent_id": "a1b2c3"}):
            payload = {"tool_name": "Bash", **extra, "tool_input": {"command": command}}
            code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
            assert code == 2, extra
            assert "block-doubled-backslash" in err

    @pytest.mark.skipif(sys.platform == "win32", reason="off Windows the guard allows")
    def test_doubled_backslash_allowed_off_windows(self, tmp_path: Path) -> None:
        payload = {
            "tool_name": "Bash",
            "tool_input": {"command": "python --version 'A" + _B2 + "b'"},
        }
        code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
        assert code == 0, err
        assert "block-doubled-backslash" not in err

    def test_subagent_git_stash_blocks_through_the_real_dispatcher(self, tmp_path: Path) -> None:
        """Epic C C1c: the exact command run wf_9f0c8afe-bf9's refuter ran, from a
        subagent payload (`agent_id` present), exits 2 through bash-dispatcher."""
        payload = {
            "tool_name": "Bash",
            "agent_id": "a1b2c3",
            "tool_input": {"command": "git stash -u && git diff --stat && git stash pop"},
        }
        code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
        assert code == 2
        assert "block-subagent-git-stash" in err

    def test_main_agent_git_stash_is_not_gated(self, tmp_path: Path) -> None:
        """The same command with no `agent_id` (the main agent) is allowed."""
        payload = {"tool_name": "Bash", "tool_input": {"command": "git stash list"}}
        code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
        assert code == 0, err
        payload = {"tool_name": "Bash", "tool_input": {"command": "git stash -u"}}
        code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
        assert "block-subagent-git-stash" not in err

    def test_allow_when_all_four_allow(self, tmp_path: Path) -> None:
        payload = {"tool_name": "Bash", "tool_input": {"command": "python --version"}}
        code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
        assert code == 0, err

    def test_block_missing_binary_single_guard(self, tmp_path: Path) -> None:
        payload = {
            "tool_name": "Bash",
            "tool_input": {"command": "definitely_missing_tool_xyz --flag"},
        }
        code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
        assert code == 2
        assert "verify-binary-on-path" in err

    def test_aggregates_two_simultaneous_blocks_no_short_circuit(self, tmp_path: Path) -> None:
        """verify-binary-on-path (missing binary) AND block-secrets (embedded
        key) both trip on one command — both messages must appear, proving
        no short-circuit."""
        command = "definitely_missing_tool_xyz " + "sk-ant-" + "b" * 30
        payload = {"tool_name": "Bash", "tool_input": {"command": command}}
        code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
        assert code == 2
        assert "verify-binary-on-path" in err
        assert "block-secrets" in err

    def test_uncertain_command_does_not_block(self, tmp_path: Path) -> None:
        """Fail-open, exercised through the real dispatcher: an uncertain
        command (command substitution) is allowed rather than guessed at."""
        payload = {
            "tool_name": "Bash",
            "tool_input": {"command": "echo $(definitely_missing_tool_xyz)"},
        }
        code, err = _run_hook("bash-dispatcher", payload, subprocess_cwd=tmp_path)
        assert code == 0, err
