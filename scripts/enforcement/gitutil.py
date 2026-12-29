"""Shared git subprocess helpers for the enforcement core.

Every call is a fixed, trusted argv (`git` resolved from `PATH`, no shell) —
mirrors the existing `scripts/build_vector_index.py:_git` / `recall/sources/
git_grep_source.py` pattern.
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path

#: The one pattern every hook uses to decide a Bash command is a commit (item 226's class;
#: `tests/test_shared_commit_pattern.py` fails on a private copy). `git`, then anything but a
#: command separator, then `commit`: so `git -C <dir> commit`, `git -c k=v commit` and
#: `git --no-pager commit` match too. It is wider than a commit on purpose: a command that only
#: mentions the word (`git log --grep commit`) costs its caller one look, and a guard refuses
#: only on a finding the next commit would have been refused for anyway. Known limit:
#: `git -C <dir> commit` is judged on the session's index, not `<dir>`'s.
GIT_COMMIT_RE = re.compile(r"\bgit\b[^;&|\n]*\bcommit\b")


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


def in_a_repository(cwd: str | None = None) -> bool:
    """Whether `cwd` (default: the process's) lies in a checkout. A file lookup, no process.

    For a Bash-hook guard whose read of the index failed: outside a checkout there is nothing
    to commit, so it allows; inside one it refuses.
    """
    here = cwd or os.getcwd()
    return (repo_root(here, {}, default=here) / ".git").exists()


class StagedReadError(RuntimeError):
    """git's answer about the index could not be read; what was not read was not checked."""


def staged_files(diff_filter: str = "ACM", pathspec: str | None = None) -> list[str]:
    """Staged (index) file paths, repo-root-relative.

    `diff_filter="ACM"` (Added/Copied/Modified) excludes deletions by default,
    matching the original `ruff-changed.sh` / `block-secrets.sh` intent — a
    deleted file has no staged content left to lint or scan.

    Rename detection is off (item 226), as in `staged_blob_ids`: a file renamed and
    edited in one commit is staged as `R`, which `ACM` dropped, so no caller checked it.
    It is now listed under its new name as an addition; a pure rename is listed too.

    Raises `StagedReadError` when git fails or cannot be started (item 251), so a failed read is
    never an empty commit. `-z` keeps a name outside ASCII as it is: git's quoted form of it
    names no file, and `staged_content` could not read it.
    """
    args = ["diff", "--cached", "--name-only", "-z", "--no-renames", f"--diff-filter={diff_filter}"]
    if pathspec:
        args += ["--", pathspec]
    try:
        result = _run(args)
    except OSError as exc:
        raise StagedReadError("git could not be started") from exc
    if result.returncode != 0:
        raise StagedReadError(f"git diff failed with exit code {result.returncode}")
    return [name for name in result.stdout.split("\0") if name]


def staged_changes(cwd: str | None = None) -> list[str]:
    """Every path this commit itself adds, changes or deletes, repo-root-relative.

    For a rule about *which* files a commit touches, where `staged_files` serves one that reads
    their content: a deletion counts, a rename is its old name and its new one, and `-z` keeps a
    name outside ASCII as it is. While a merge is being concluded, a path staged exactly as the
    other side has it is left out: that side changed it, not this branch. Raises
    `StagedReadError` when git fails, so a failed read is never an empty commit.
    """
    listing = ["diff", "--cached", "--name-only", "-z", "--no-renames"]

    def names(*against: str) -> list[str]:
        result = _run([*listing, *against], cwd=cwd)
        if result.returncode != 0:
            raise StagedReadError(result.stderr.strip()[:200] or "git diff failed")
        return [name for name in result.stdout.split("\0") if name]

    try:
        changed = names()
        merging = _run(["rev-parse", "--verify", "--quiet", "MERGE_HEAD"], cwd=cwd)
        if not changed or merging.returncode != 0:
            return changed
        ours = set(names("MERGE_HEAD"))
    except OSError as exc:
        raise StagedReadError("git could not be started") from exc
    return [name for name in changed if name in ours]


_GITLINK_MODE = "160000"  # a submodule entry: its id names a commit in another repository
_DISCARD_CHUNK = 1 << 20


def staged_blob_ids(cwd: str | None = None) -> list[tuple[str, str]]:
    """`(path, staged blob id)` for each file this commit adds or changes.

    One `git diff --cached --raw -z`. The path is for reports only and is never handed back
    to git: a name that is not valid UTF-8 is decoded with its odd bytes escaped, which is
    safe to print and would not find the file again. The blob id is what `staged_blobs`
    asks for. Rename detection is off, so a file renamed and edited in one commit is listed
    under its new name as an addition instead of being dropped by the filter. A deletion has
    no staged content and is left out, as is a submodule entry. Raises `StagedReadError` when
    git cannot be run or fails, a folder in no repository included, so a failed read is never
    an empty commit. The error holds git's exit code and not its text, which can hold a path.
    """
    try:
        result = subprocess.run(  # fixed argv, no shell, local git only
            [  # noqa: S607 - `git` intentionally resolved from PATH
                "git",
                "diff",
                "--cached",
                "--raw",
                "-z",
                "--no-renames",
                "--no-abbrev",
                "--diff-filter=ACM",
            ],
            cwd=cwd,
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        raise StagedReadError("git could not be started") from exc
    if result.returncode != 0:
        raise StagedReadError(f"git diff failed with exit code {result.returncode}")
    # `:<old mode> <new mode> <old id> <new id> <status>` NUL `<path>` NUL, repeated.
    fields = result.stdout.split(b"\0")
    entries: list[tuple[str, str]] = []
    for meta, raw_path in zip(fields[0::2], fields[1::2], strict=False):
        parts = meta.decode("ascii", errors="replace").split(" ")
        if len(parts) != 5 or not parts[0].startswith(":"):
            raise StagedReadError("git's staged listing is not in the expected form")
        if parts[1] == _GITLINK_MODE:
            continue
        entries.append((raw_path.decode("utf-8", errors="backslashreplace"), parts[3]))
    return entries


def staged_blobs(
    entries: Sequence[tuple[str, str]], cwd: str | None = None, max_bytes: int = 1 << 24
) -> Iterator[tuple[str, bytes]]:
    """Yield `(path, staged bytes)` for each `(path, blob id)`, from ONE `git cat-file --batch`.

    One process for the whole list, where `staged_content` costs one `git show` per path:
    a guard that reads every staged file runs inside a hook with a timeout, and a hook that
    outruns its timeout does not block. The request list goes in through a temporary file
    and the answer is read one object at a time, so the pipe cannot fill while git waits on
    its input and at most `max_bytes` of one blob is held in memory. The rest of a larger
    blob is read and dropped, which keeps the stream in step for the next one.

    Raises `StagedReadError` when git cannot be started, an id is missing, or an answer does
    not parse. Nothing is skipped quietly: the caller decides what an unread file means.
    """
    if not entries:
        return
    with tempfile.TemporaryFile() as request:
        request.write("".join(f"{blob_id}\n" for _, blob_id in entries).encode("ascii"))
        request.seek(0)
        try:
            proc = subprocess.Popen(  # fixed argv, no shell, local git only
                ["git", "cat-file", "--batch"],  # noqa: S607 - `git` resolved from PATH
                cwd=cwd,
                stdin=request,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
        except OSError as exc:
            raise StagedReadError("git could not be started") from exc
        try:
            out = proc.stdout
            if out is None:  # stdout=PIPE always gives a stream; this narrows the type
                raise StagedReadError("git gave no output stream")
            for path, blob_id in entries:
                header = out.readline().rstrip(b"\n").split(b" ")
                if len(header) != 3 or header[0].decode("ascii", "replace") != blob_id:
                    raise StagedReadError("git's answer for a staged file did not parse")
                try:
                    size = int(header[2])
                except ValueError as exc:
                    raise StagedReadError("git's answer carried no size") from exc
                data = out.read(min(size, max_bytes))
                unread = size - len(data)
                while unread > 0:
                    dropped = out.read(min(unread, _DISCARD_CHUNK))
                    if not dropped:
                        raise StagedReadError("git's answer ended early")
                    unread -= len(dropped)
                if out.read(1) != b"\n":  # the newline git writes after each object
                    raise StagedReadError("git's answer ended early")
                if header[1] == b"blob":
                    yield path, data
        finally:
            if proc.stdout is not None:
                proc.stdout.close()
            if proc.poll() is None:
                proc.kill()  # the reader stopped early; do not leave git writing to no one
            proc.wait()


def staged_content(path: str) -> str:
    """The staged (index) content of `path`. Raises `StagedReadError` when git cannot give it.

    One process a call: for the rare staged file a guard's path pattern matches. A guard that
    reads every staged file uses `staged_blobs`.
    """
    try:
        result = _run(["show", f":{path}"])
    except OSError as exc:
        raise StagedReadError("git could not be started") from exc
    if result.returncode != 0:
        raise StagedReadError(f"git show of {path} failed with exit code {result.returncode}")
    return result.stdout
