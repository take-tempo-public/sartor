"""Shared git subprocess helpers for the enforcement core.

Every call is a fixed, trusted argv (`git` resolved from `PATH`, no shell) —
mirrors the existing `scripts/build_vector_index.py:_git` / `recall/sources/
git_grep_source.py` pattern.
"""

from __future__ import annotations

import subprocess
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path


def repo_root(start: str | Path, env: Mapping[str, str], default: str | Path = ".") -> Path:
    """The checkout that holds `start` (a file or directory, existing or not).

    Walks up from the nearest existing directory to the first one containing `.git` — a
    directory in a main checkout, a *file* in a `git worktree` — so a guard judging an edit
    reads the dossier of the worktree being edited, not the session's main checkout (item
    148). For a path in no repo at all: `CLAUDE_PROJECT_DIR` if set, else `default`. A caller
    whose `start` is a payload `cwd` passes that `cwd` as `default`, so a non-repo directory
    never resolves to the hook process's own cwd (the real repo, where a ledger write lands
    in a tracked shard).

    This is the one place a guard or context hook may read `CLAUDE_PROJECT_DIR` for a repo
    root; `tests/test_enforcement_core.py` fails if another one starts to. No subprocess: a
    stat per ancestor, run once per hook call.
    """
    path = Path(start).absolute()
    while not path.is_dir() and path.parent != path:
        path = path.parent
    for candidate in (path, *path.parents):
        if (candidate / ".git").exists():
            return candidate
    return Path(env.get("CLAUDE_PROJECT_DIR") or default)


def _run(args: list[str], cwd: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
        ["git", *args],  # noqa: S607 - `git` intentionally resolved from PATH
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def git_branch(cwd: str) -> str:
    """Abbreviated current branch at `cwd`.

    Returns "" on any failure (not a git repo, detached HEAD, `git` missing) —
    callers treat an empty/`"HEAD"` result as "don't know, allow" rather than
    wedging the caller on an edge case.
    """
    try:
        result = _run(["rev-parse", "--abbrev-ref", "HEAD"], cwd=cwd or None)
    except OSError:
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def staged_files(diff_filter: str = "ACM", pathspec: str | None = None) -> list[str]:
    """Staged (index) file paths, repo-root-relative.

    `diff_filter="ACM"` (Added/Copied/Modified) excludes deletions by default,
    matching the original `ruff-changed.sh` / `block-secrets.sh` intent — a
    deleted file has no staged content left to lint or scan.
    """
    args = ["diff", "--cached", "--name-only", f"--diff-filter={diff_filter}"]
    if pathspec:
        args += ["--", pathspec]
    result = _run(args)
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line]


def staged_paths(cwd: str | None = None) -> list[str]:
    """Paths whose staged content this commit adds or changes, repo-root-relative.

    Unlike `staged_files`, the listing is NUL-separated, so a path is never quoted or
    escaped, and rename detection is off, so a file renamed and edited in one commit is
    listed under its new name as an addition instead of being dropped by the filter. A
    deletion has no staged content and is left out. `[]` when git fails (not a repository).
    """
    try:
        result = subprocess.run(  # fixed argv, no shell, local git only
            [  # noqa: S607 - `git` intentionally resolved from PATH
                "git",
                "diff",
                "--cached",
                "--name-only",
                "-z",
                "--no-renames",
                "--diff-filter=ACM",
            ],
            cwd=cwd,
            capture_output=True,
            check=False,
        )
    except OSError:
        return []
    if result.returncode != 0:
        return []
    return [path for path in result.stdout.decode("utf-8", errors="replace").split("\0") if path]


def staged_blobs(paths: Sequence[str], cwd: str | None = None) -> Iterator[tuple[str, bytes]]:
    """Yield `(path, staged bytes)` for each of `paths`, from ONE `git cat-file --batch`.

    One process for the whole list, where `staged_content` costs one `git show` per path:
    a guard that reads every staged file runs inside a hook with a timeout, and a hook that
    outruns its timeout does not block. The request list goes in through a temporary file
    and the answer is read one object at a time, so at most one blob is held in memory and
    the pipe cannot fill while git waits on its input.

    A path git cannot resolve in the index, an entry that is not a blob (a submodule), and
    a path holding a newline (the batch protocol is line-based) are skipped, not raised.
    """
    wanted = [path for path in paths if "\n" not in path]
    if not wanted:
        return
    with tempfile.TemporaryFile() as request:
        request.write("".join(f":{path}\n" for path in wanted).encode("utf-8"))
        request.seek(0)
        try:
            proc = subprocess.Popen(  # fixed argv, no shell, local git only
                ["git", "cat-file", "--batch"],  # noqa: S607 - `git` resolved from PATH
                cwd=cwd,
                stdin=request,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            return
        try:
            out = proc.stdout
            if out is None:  # stdout=PIPE always gives a stream; this narrows the type
                return
            for path in wanted:
                header = out.readline().rstrip(b"\n").split(b" ")
                if header == [b""]:
                    return  # git stopped early
                if header[-1] in (b"missing", b"ambiguous"):
                    continue
                size = int(header[-1])
                data = out.read(size)
                out.read(1)  # the newline git writes after each object
                if header[-2] == b"blob":
                    yield path, data
        finally:
            if proc.stdout is not None:
                proc.stdout.close()
            proc.wait()


def staged_content(path: str) -> str:
    """The staged (index) content of `path`; "" if unreadable."""
    result = _run(["show", f":{path}"])
    if result.returncode != 0:
        return ""
    return result.stdout
