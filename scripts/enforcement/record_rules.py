"""Which records are frozen, and what counts as rewriting one (item 206).

`docs/dev/docs-ia-design.md` section 3 rule 1 says records are never rewritten; until this
module nothing refused a rewrite. The owner's picks (sitting of 2026-12-21, plan of run
`a2-guards`) name what is enforced:

* **A handoff** (`docs/dev/handoffs/**`, not a `README.md`) may not change once it is on `main`.
* **A ledger shard** (`docs/dev/ledger/**`) only gains rows: every row `main` holds stays,
  unchanged and in the same order; a new row may land anywhere. (Not append-only: a
  session that works on several branches gets rows that sit, in time order, between rows
  `main` already holds. 3 of 64 ledger changes in 30 days were that shape; the owner
  changed the rule on 2026-12-23, `docs/dev/diagnosis/run-a2-guards/record206.md`.)
* **A changelog** (`CHANGELOG*.md` at the root) is frozen from its first released version
  heading down; the unreleased section above it is living, and a release puts a new heading
  above the released ones.

Everything else `scripts/doc_registry.py:is_record` names (work items, the board, diagnosis
entries, dossiers, reviews) is **not** enforced here, by the owner's pick: those are edited on
most branches. `tests/test_record_rules.py` holds the frozen classes to that registry.

**A record still being written is exempt:** a file its branch's merge-base with `main` does
not hold is the branch's own.

**The way through is the owner's:** a row under "Rewrites the owner approved" in
`docs/dev/record-errata.md` naming the path, with a reason and a decision. It counts only on
the branch that adds it (a row the merge-base already holds is spent), so an approval never
leaves a record open for good.

One module, three readers, so they cannot disagree: the Edit|Write guard and the git
pre-commit check (`guards/block_record_rewrite.py`) and the gate's branch check
(`check_branch`, run by `tests/test_record_rules.py` inside `python -m scripts.gate` and CI,
and by hand as `python -m scripts.enforcement.record_rules`).

**Declared limits (C-0):**

* Nothing can tell an owner's row from one a session typed. The rule that a session never
  adds one on its own initiative is prose; the gate's report lists every row a branch used,
  so a row is at least seen in review.
* The comparison is against HEAD's merge-base with `main` or `origin/main`, the newer of
  the two when both exist (a stale local `main` would exempt what `main` gained since).
  A repository with neither is not judged by the guard (it allows) and is an error for
  the branch check (it fails), so the gate cannot pass by not looking. With neither ref
  fresh, the comparison is as stale as they are; CI fetches `main`.
* A git read that fails is an error (`GitReadError`), never "the file is not on main":
  the guard blocks on it and the branch check reports it.
* The changelog rule also refuses text above the released section that leaves an HTML
  comment or a code fence open, or repeats a released version's heading. Comment and fence
  markers are read in order, and a fence closes only on its own kind and length, but this
  is not a Markdown parser: a marker inside a comment or an indented code block is read as
  a marker.
* The pre-commit and Edit|Write guards judge one write. A rewrite committed with hooks off is
  caught by the branch check only.
* Lines are compared with CRLF folded to LF; no other normalisation.
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ERRATA_PATH = "docs/dev/record-errata.md"
APPROVED_HEADING = "## Rewrites the owner approved"
ERRATA_HEADING = "## Errata"

_HANDOFF_PREFIX = "docs/dev/handoffs/"
_LEDGER_PREFIX = "docs/dev/ledger/"
#: The first released version heading: `## [1.0.9]`, never `## [Unreleased]`.
_RELEASED_HEADING_RE = re.compile(r"^## \[\d", re.MULTILINE)
#: Each released version heading's version, for the repeated-heading check.
_RELEASED_VERSION_RE = re.compile(r"^## \[(\d[^\]]*)\]", re.MULTILINE)
#: A fence line: its marker run, and whatever follows it on the line (an info string).
_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$", re.MULTILINE)
_BACKTICKED_RE = re.compile(r"`([^`]+)`")

#: Substrings one of which every frozen path holds: a cheap test before any path work, so an
#: edit to any other file costs the guard two string searches and no stat or git call.
_HINTS = ("handoffs/", "ledger/", "changelog")


def may_be_frozen(raw_path: str) -> bool:
    """False for a path that cannot be in a frozen class, whatever repository it is in.

    Letter case is ignored: a case-insensitive filesystem opens the frozen file under any
    casing.
    """
    lowered = raw_path.lower()
    return any(hint in lowered for hint in _HINTS)


def frozen_class(rel_path: str) -> str | None:
    """`"handoff"`, `"ledger"` or `"changelog"` for a frozen repo-relative POSIX path, else None."""
    if rel_path.startswith(_HANDOFF_PREFIX):
        return None if rel_path.rsplit("/", 1)[-1] == "README.md" else "handoff"
    if rel_path.startswith(_LEDGER_PREFIX):
        return "ledger"
    if rel_path.startswith("CHANGELOG") and "/" not in rel_path and rel_path.endswith(".md"):
        return "changelog"
    return None


def frozen_ignoring_case(rel_path: str) -> bool:
    """True when `rel_path` would be frozen under some other casing of its letters."""
    lowered = rel_path.lower()
    if lowered.startswith((_HANDOFF_PREFIX, _LEDGER_PREFIX)):
        return lowered.rsplit("/", 1)[-1] != "readme.md" or lowered.startswith(_LEDGER_PREFIX)
    return lowered.startswith("changelog") and "/" not in lowered and lowered.endswith(".md")


def _lf(text: str) -> str:
    return text.replace("\r\n", "\n")


def released_tail(text: str) -> str:
    """The changelog from its first released version heading to the end; "" if none yet."""
    match = _RELEASED_HEADING_RE.search(text)
    return text[match.start() :] if match else ""


def judge(rel_path: str, base: str | None, new: str | None) -> str | None:
    """Why writing `new` over `base` rewrites a record, or None when it does not.

    `base` is the file at the branch's merge-base with `main` (None: not there, so the file is
    the branch's own). `new` is the proposed content (None: the file is removed or renamed).
    """
    kind = frozen_class(rel_path)
    if kind is None or base is None:
        return None
    base = _lf(base)
    new = None if new is None else _lf(new)
    if kind == "handoff":
        if new == base:
            return None
        return "a handoff does not change once it is on main"
    if kind == "ledger":
        if new is not None and _rows_kept(base, new):
            return None
        return (
            "rows are only added to a ledger shard: every row main holds stays, unchanged "
            "and in the same order"
        )
    tail = released_tail(base)
    if not tail:
        return None
    if new is None or not new.endswith(tail):
        return (
            "a changelog's released section (from its first released version heading down) "
            "does not change; the unreleased section above it does"
        )
    # Only what this write introduces: a problem main's own text already has is not this
    # branch's rewrite.
    introduced = _above_problems(new[: -len(tail)], tail) - _above_problems(
        base[: -len(tail)], tail
    )
    if introduced:
        return "text above a changelog's released section " + "; ".join(sorted(introduced))
    return None


def _rows_kept(base: str, new: str) -> bool:
    """True when every line of `base` is still in `new`, in order (one pass over `new`)."""
    remaining = iter(new.split("\n"))
    return all(any(row == line for line in remaining) for row in base.split("\n") if row)


def _fence_left_open(text: str) -> bool:
    """True when `text` ends inside a fenced code block.

    A fence closes only on a line of the same character, at least as long, with nothing
    after it (CommonMark's rule), so `~~~` does not close a block opened with three
    backticks and three backticks do not close one opened with four.
    """
    open_mark = ""
    for match in _FENCE_RE.finditer(text):
        mark, rest = match.group(1), match.group(2)
        if not open_mark:
            open_mark = mark
        elif mark[0] == open_mark[0] and len(mark) >= len(open_mark) and not rest.strip():
            open_mark = ""
    return bool(open_mark)


def _above_problems(above: str, tail: str) -> set[str]:
    """Ways the text above the released section hides or shadows it."""
    problems: set[str] = set()
    if above and not above.endswith("\n"):
        problems.add("must end its last line, so the released section starts on its own")
    # Read in order, not counted: `--> <!--` has one of each and is still open.
    if above.rfind("<!--") > above.rfind("-->"):
        problems.add("leaves an HTML comment open, which hides the released section")
    if _fence_left_open(above):
        problems.add("leaves a code fence open, which hides the released section")
    released = set(_RELEASED_VERSION_RE.findall(tail))
    if released & set(_RELEASED_VERSION_RE.findall(above)):
        problems.add("repeats a released version's heading above the released section")
    return problems


# --------------------------------------------------------------------------- #
# The errata file
# --------------------------------------------------------------------------- #


def _section_rows(text: str, heading: str) -> list[list[str]]:
    """The data rows (cells stripped) of the first table under `heading`, to the next `## `."""
    lines = _lf(text).split("\n")
    try:
        start = lines.index(heading) + 1
    except ValueError:
        return []
    rows: list[list[str]] = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if all(set(cell) <= set("-: ") for cell in cells):
            continue  # the separator row
        rows.append(cells)
    return rows[1:]  # drop the header row


def approved_rewrites(errata_text: str) -> dict[str, str]:
    """`{record path: reason}` from the approved-rewrites table.

    Columns: Date, Record (paths in backticks), Reason, Decision. A row with an empty reason
    or decision approves nothing.
    """
    approved: dict[str, str] = {}
    for cells in _section_rows(errata_text, APPROVED_HEADING):
        if len(cells) < 4 or not cells[2] or not cells[3]:
            continue
        for path in _BACKTICKED_RE.findall(cells[1]):
            approved[path] = cells[2]
    return approved


def new_approvals(base_errata: str | None, errata: str | None) -> dict[str, str]:
    """Approvals `errata` holds that the merge-base's errata file does not: this branch's own."""
    if errata is None:
        return {}
    spent = approved_rewrites(base_errata) if base_errata is not None else {}
    return {p: why for p, why in approved_rewrites(errata).items() if p not in spent}


def erratum_rows(errata_text: str) -> int:
    """How many erratum rows the file holds (the tripwire for item 206's quote check)."""
    return len(_section_rows(errata_text, ERRATA_HEADING))


# --------------------------------------------------------------------------- #
# Git
# --------------------------------------------------------------------------- #


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
        ["git", *args],  # noqa: S607 - `git` intentionally resolved from PATH
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


class GitReadError(RuntimeError):
    """A git read failed. Never treated as "the file is not there", which would exempt it."""


def merge_base(repo: Path) -> str | None:
    """HEAD's merge-base with `main` or `origin/main`, the newer when both resolve.

    None when neither resolves. A local `main` that is behind gives an older merge-base,
    against which a record `main` gained since would read as the branch's own.
    """
    bases: list[str] = []
    for ref in ("main", "origin/main"):
        done = _git(repo, "merge-base", "HEAD", ref)
        sha = done.stdout.strip()
        if done.returncode == 0 and sha and sha not in bases:
            bases.append(sha)
    if len(bases) < 2:
        return bases[0] if bases else None
    older, newer = bases
    if _git(repo, "merge-base", "--is-ancestor", older, newer).returncode == 0:
        return newer
    return older


def text_at(repo: Path, rev: str, rel_path: str) -> str | None:
    """`rel_path` at `rev` (`""` reads the index); None when it is not there.

    Raises `GitReadError` when git cannot answer: absence is asked first, by listing, so
    a failed read is never mistaken for it.
    """
    if rev:
        listed = _git(repo, "ls-tree", "--name-only", rev, "--", rel_path)
    else:
        listed = _git(repo, "ls-files", "--cached", "--", rel_path)
    if listed.returncode != 0:
        raise GitReadError(
            f"could not list {rel_path} at {rev or 'the index'}: {listed.stderr.strip()[:200]}"
        )
    if not listed.stdout.strip():
        return None
    done = _git(repo, "show", f"{rev}:{rel_path}")
    if done.returncode != 0:
        raise GitReadError(
            f"could not read {rel_path} at {rev or 'the index'}: {done.stderr.strip()[:200]}"
        )
    return done.stdout


def tracked_spelling(repo: Path, rel_path: str) -> str:
    """The casing git knows `rel_path` under, or `rel_path` itself when it knows none.

    Asked of the index first, then of the merge-base's tree (a record removed with `git rm`
    is in the second only). `-z` throughout: without it git prints a non-ASCII path quoted
    and escaped, which is not the path. Raises `GitReadError` when git cannot answer.
    """
    done = _git(repo, "ls-files", "--cached", "-z", "--", f":(icase,literal){rel_path}")
    if done.returncode != 0:
        raise GitReadError(f"could not look up {rel_path}: {done.stderr.strip()[:200]}")
    found = [path for path in done.stdout.split("\0") if path]
    if rel_path in found:
        return rel_path
    if found:
        return found[0]
    base_rev = merge_base(repo)
    if base_rev is None:
        return rel_path
    # The whole tree in one call: a folder of the path may be respelled too, so there is no
    # narrower listing to ask for. Reached only for a candidate path the index does not hold.
    listed = _git(repo, "ls-tree", "-r", "-z", "--name-only", base_rev)
    if listed.returncode != 0:
        raise GitReadError(f"could not list {base_rev[:12]}: {listed.stderr.strip()[:200]}")
    lowered = rel_path.lower()
    for path in listed.stdout.split("\0"):
        if path.lower() == lowered:
            return path
    return rel_path


def judge_write(repo: Path, rel_path: str, new: str | None, errata: str | None) -> str | None:
    """`judge` for one proposed write in `repo`, the branch's own approvals applied.

    `errata` is the errata file's text as the caller sees it now (working tree or index). No
    git call is made for a path outside the frozen classes.
    """
    if frozen_class(rel_path) is None:
        return None
    base_rev = merge_base(repo)
    if base_rev is None:
        return None
    verdict = judge(rel_path, text_at(repo, base_rev, rel_path), new)
    if verdict is None:
        return None
    if rel_path in new_approvals(text_at(repo, base_rev, ERRATA_PATH), errata):
        return None
    return verdict


# --------------------------------------------------------------------------- #
# The branch check (the gate's half)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Finding:
    path: str
    why: str


@dataclass
class Report:
    violations: list[Finding] = field(default_factory=list)
    approved: list[Finding] = field(default_factory=list)
    error: str | None = None


def check_branch(repo: Path) -> Report:
    """Judge every frozen path the branch's commits changed since its merge-base with `main`."""
    report = Report()
    base_rev = merge_base(repo)
    if base_rev is None:
        report.error = (
            "record check: neither `main` nor `origin/main` resolves here, so there is no "
            "merge-base to compare the branch against. Fetch `main` and run it again."
        )
        return report
    done = _git(repo, "diff", "--name-only", "--no-renames", "-z", base_rev, "HEAD")
    if done.returncode != 0:
        report.error = f"record check: git diff failed ({done.stderr.strip()[:200]})"
        return report
    changed = [p for p in done.stdout.split("\0") if p and frozen_class(p) is not None]
    if not changed:
        return report
    try:
        approvals = new_approvals(
            text_at(repo, base_rev, ERRATA_PATH), text_at(repo, "HEAD", ERRATA_PATH)
        )
        for path in changed:
            why = judge(path, text_at(repo, base_rev, path), text_at(repo, "HEAD", path))
            if why is None:
                continue
            if path in approvals:
                report.approved.append(Finding(path, approvals[path]))
            else:
                report.violations.append(Finding(path, why))
    except GitReadError as exc:
        report.error = f"record check: {exc}"
    return report


WAY_THROUGH = (
    "Records are not rewritten (docs/dev/docs-ia-design.md section 3 rule 1). Leave the record "
    f"as it was written and put the correction in {ERRATA_PATH} (an erratum row). If the owner "
    "has decided this record is to be rewritten, the owner's row under "
    f'"{APPROVED_HEADING[3:]}" in that file, on this branch, lifts the refusal for the path it '
    "names. A session does not add that row on its own initiative."
)


def format_report(report: Report) -> list[str]:
    lines: list[str] = []
    if report.error:
        return [report.error]
    for found in report.approved:
        lines.append(f"record check: {found.path} rewritten under an approved row ({found.why})")
    for found in report.violations:
        lines.append(f"record check: {found.path} -- {found.why}")
    if report.violations:
        lines.append(WAY_THROUGH)
    elif not report.approved:
        lines.append("record check: OK -- this branch rewrites no frozen record.")
    return lines


def main(argv: list[str] | None = None) -> int:
    """`python -m scripts.enforcement.record_rules [--repo DIR]`: 0 clean, 1 a rewrite, 2 error."""
    args = list(sys.argv[1:] if argv is None else argv)
    repo = Path.cwd()
    if args[:1] == ["--repo"] and len(args) == 2:
        repo = Path(args[1])
    elif args:
        print("usage: python -m scripts.enforcement.record_rules [--repo DIR]", file=sys.stderr)
        return 2
    report = check_branch(repo)
    for line in format_report(report):
        print(line)
    if report.error:
        return 2
    return 1 if report.violations else 0


if __name__ == "__main__":
    sys.exit(main())
