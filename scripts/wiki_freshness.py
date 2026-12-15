#!/usr/bin/env python3
"""Deterministic, stdlib-only wiki-freshness checker — the merge=publish gate item 5.

**Why this exists.** `docs/dev/documentation-architecture.md` ("Gates — merge = publish")
lists "wiki-freshness: the wiki is staler than threshold vs HEAD" as a merge-blocking check,
with an explicit "freshness nuance": CI *checks* `docs/wiki/.last_ingest_sha` vs HEAD and
warns/blocks past a threshold — it does **not** run the LLM `/wiki-ingest` (cost + manual by
`docs/wiki/SCHEMA.md`). This script is that check, deterministic and LLM-free (no
`anthropic` import, no network) — the same drift computation the
`wiki-freshness-reminder` hook (`scripts/enforcement/adapters/wiki_reminder_hook.py`)
uses for its non-blocking post-commit nudge, through `drift_count()` here.

**Two thresholds, two jobs, deliberately distinct:**
  - `wiki_reminder_hook.THRESHOLD` (10) is a soft, non-blocking nudge fired after
    every `git commit` — cheap to trip often, meant to keep drift visible.
  - `BLOCK_THRESHOLD` here is a hard, merge-blocking gate — calibrated well above the nudge
    threshold (2026-07 efficiency review F-doc-08: a nudge threshold of 10 alarm-fatigued on
    every commit once real drift reached 119-434 files) but well below the drift level that
    actually went unblocked for ~7 weeks before the 2026-07-10 catch-up ingest
    (`docs/dev/RELEASE_CHECKLIST.md` Carry-forward ledger, "Wiki ingest refresh"). The gate
    exists to catch exactly that failure mode before it recurs, not to fire on ordinary
    multi-file branches.

**Where this is wired:**
  1. `tests/test_wiki_freshness_gate.py` re-runs this CLI as a pytest gate (rides the existing
     `pytest` run — no new CI job).
  2. `scripts/enforcement/guards/block_merge_to_main.py` imports `check()` directly and
     blocks a confirmed `git merge`/`git push` onto `main` when the wiki is stale past
     `BLOCK_THRESHOLD` — this is the actual "merge = publish" enforcement point, since a
     merge to `main` is the moment the site would republish a stale wiki. Unlike the
     `CLAUDE_CONFIRM_MERGE=1` escape hatch (which confirms the merge *target*), this check has
     no bypass token — the only way through is running `/wiki-self-update` (or `/wiki-ingest`)
     to genuinely advance the checkpoint, matching the `DOC-STATUS` gate's no-escape-hatch
     design.

**What the figure counts (item 98 option 1, the coverage ledger).** `.last_ingest_sha` is the
full-pass anchor and only a full pass (`/wiki-ingest`, a full `/wiki-self-update`) moves it.
A scoped close-out pass inspects one branch's slice and does not move it; it appends a record
to `docs/wiki/coverage.jsonl` instead (`record` subcommand, schema at `LEDGER_SCHEMA`). The
gate's figure is the **un-inspected** count: wiki-relevant paths changed since the anchor,
minus those a record inspected at their current content. The CLI prints all three numbers,
`N relevant / M covered / K un-inspected`; `check()` and `drift_count()` return K.

**Silent-by-design cases** (shared with the `wiki-freshness-reminder` hook): no `.last_ingest_sha` file,
or it holds the sentinel (no 40-char SHA) — "not yet ingested" is a known state, not staleness.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scripts.wiki_relevance import is_wiki_relevant

REPO_ROOT = Path(__file__).resolve().parent.parent

_SHA_RE = re.compile(r"[0-9a-f]{40}")

# See module docstring "Two thresholds, two jobs" for the rationale. Comfortably above
# ordinary branch-scale drift (a single lane touches tens of files, not 75+) and comfortably
# below the historical 119-434 file drift this gate exists to catch before it recurs.
BLOCK_THRESHOLD = 75


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
        ["git", *args],  # noqa: S607 - `git` intentionally resolved from PATH
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def last_ingest_sha(repo_root: Path = REPO_ROOT) -> str | None:
    """The 40-char checkpoint SHA in `docs/wiki/.last_ingest_sha`, or None (no real baseline
    yet — absent file or sentinel content)."""
    sha_file = repo_root / "docs" / "wiki" / ".last_ingest_sha"
    if not sha_file.is_file():
        return None
    try:
        text = sha_file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = _SHA_RE.search(text)
    return m.group(0) if m else None


#: Coverage-ledger schema version (item 98 option 1). One JSON object per line in
#: `docs/wiki/coverage.jsonl`, appended by `append_record` (the `record` subcommand), never
#: hand-written:
#:
#:   {"schema": 1, "branch": str, "base": sha40, "tip": sha40, "date": "YYYY-MM-DD",
#:    "paths": [{"path": str, "verdict": "edited" | "verified-no-edit", "blob": sha40 | null}],
#:    "pages": [str, ...]}
#:
#: `blob` is the path's git blob id at `tip` (`null`: the path did not exist there, i.e. the
#: inspection covered its deletion). A wiki-relevant path counts as covered when some record
#: lists it with the blob it has at HEAD: a record stays true exactly as long as the content
#: it inspected is unchanged, so a later edit un-covers the path with no bookkeeping.
LEDGER_SCHEMA = 1
LEDGER_REL = "docs/wiki/coverage.jsonl"
VERDICTS = ("edited", "verified-no-edit")
_RECORD_KEYS = ("schema", "branch", "base", "tip", "date", "paths", "pages")
_NULL_BLOB = "0" * 40


class LedgerError(ValueError):
    """A ledger line that does not match schema `LEDGER_SCHEMA`; the message starts with
    `docs/wiki/coverage.jsonl:<line>`."""


@dataclass(frozen=True)
class Coverage:
    """Wiki-relevant paths changed since `.last_ingest_sha`, split by ledger coverage.

    `ledger_error` is set when the ledger did not parse; then nothing counts as covered, so a
    broken ledger can only make the figure larger, never smaller.
    """

    relevant: int
    covered: int
    uninspected: int
    ledger_error: str | None = None


def _changed_relevant(repo_root: Path, sha: str) -> dict[str, str | None] | None:
    """`{path: blob at HEAD or None if deleted}` for every wiki-relevant path changed since
    `sha`, from ONE `git diff --raw`, which carries both the path set `--name-only` gave
    (renames and copies report the new path, as before) and the post-image blob ids.
    None when the diff fails."""
    result = _run_git(["diff", "--raw", "--no-abbrev", "-z", sha, "HEAD"], cwd=repo_root)
    if result.returncode != 0:
        return None
    tokens = result.stdout.split("\0")
    changed: dict[str, str | None] = {}
    i = 0
    while i < len(tokens):
        meta = tokens[i]
        if not meta.startswith(":"):
            i += 1
            continue
        fields = meta[1:].split()
        status = fields[-1] if fields else ""
        step = 2 if status[:1] in ("R", "C") else 1
        path = tokens[i + step] if i + step < len(tokens) else ""
        i += step + 1
        if path and is_wiki_relevant(path):
            blob = fields[3] if len(fields) > 3 else _NULL_BLOB
            changed[path] = None if blob == _NULL_BLOB else blob
    return changed


def _validate_record(record: object, where: str) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise LedgerError(f"{where}: not a JSON object")
    missing = [k for k in _RECORD_KEYS if k not in record]
    if missing:
        raise LedgerError(f"{where}: missing key(s) {', '.join(missing)}")
    if record["schema"] != LEDGER_SCHEMA:
        raise LedgerError(f"{where}: schema {record['schema']!r}, expected {LEDGER_SCHEMA}")
    paths = record["paths"]
    if not isinstance(paths, list) or not paths:
        raise LedgerError(f"{where}: 'paths' must be a non-empty list")
    for entry in paths:
        if not isinstance(entry, dict) or set(entry) != {"path", "verdict", "blob"}:
            raise LedgerError(f"{where}: each path entry needs exactly path, verdict, blob")
        if not isinstance(entry["path"], str) or entry["verdict"] not in VERDICTS:
            raise LedgerError(f"{where}: bad path or verdict in {entry!r}")
        blob = entry["blob"]
        if blob is not None and not (isinstance(blob, str) and _SHA_RE.fullmatch(blob)):
            raise LedgerError(f"{where}: blob must be a 40-char sha or null in {entry!r}")
    if not isinstance(record["pages"], list):
        raise LedgerError(f"{where}: 'pages' must be a list")
    return record


def load_ledger(repo_root: Path = REPO_ROOT) -> list[dict[str, Any]]:
    """Every record in the ledger, validated; `[]` when the file does not exist.

    Raises `LedgerError` naming the first bad line."""
    path = repo_root / LEDGER_REL
    if not path.is_file():
        return []
    records = []
    text = path.read_text(encoding="utf-8")
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        where = f"{LEDGER_REL}:{lineno}"
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError as exc:
            raise LedgerError(f"{where}: not JSON ({exc.msg})") from exc
        records.append(_validate_record(parsed, where))
    return records


def coverage(repo_root: Path = REPO_ROOT, sha: str | None = None) -> Coverage | None:
    """Relevant / covered / un-inspected paths since the checkpoint.

    None when there is no real baseline (see `last_ingest_sha`) or the git diff fails
    (not a git checkout, checkpoint SHA not reachable) — callers treat None as "can't judge,
    don't block", mirroring every other guard's fail-open-on-uncertainty convention in this
    enforcement core. Cost: one `git diff` and one read of the ledger, however many records
    it holds.
    """
    resolved_sha = sha if sha is not None else last_ingest_sha(repo_root)
    if resolved_sha is None:
        return None
    changed = _changed_relevant(repo_root, resolved_sha)
    if changed is None:
        return None
    try:
        records = load_ledger(repo_root)
    except (LedgerError, OSError, UnicodeDecodeError) as exc:
        n = len(changed)
        return Coverage(relevant=n, covered=0, uninspected=n, ledger_error=str(exc))
    seen: dict[str, set[str | None]] = {}
    for record in records:
        for entry in record["paths"]:
            if entry["path"] in changed:
                seen.setdefault(entry["path"], set()).add(entry["blob"])
    covered = sum(1 for p, blob in changed.items() if blob in seen.get(p, ()))
    return Coverage(relevant=len(changed), covered=covered, uninspected=len(changed) - covered)


def drift_count(repo_root: Path = REPO_ROOT, sha: str | None = None) -> int | None:
    """The **un-inspected** wiki-relevant paths since the checkpoint: tracked files changed
    since `.last_ingest_sha` that are wiki-relevant per
    `scripts.wiki_relevance.is_wiki_relevant` (which always excludes `docs/wiki/` and
    `docs-site/` — the artifact and its L3 projection, never a wiki source; Carry-forward
    ledger #1, `docs-site/` over-count), minus those a coverage-ledger record inspected at
    their current content (`coverage`). With no ledger this is every relevant changed path.

    Process/provenance/test-infrastructure churn (session handoffs, the provenance
    ledger, per-item work filings, evidence dossiers, test files, etc.) is excluded
    too — none of it is ever cited by a wiki page, and counting it produced two prior
    false-positive gate trips before this filter existed
    (`docs/dev/diagnosis/wiki-freshness-relevance-classification.md`).

    None as for `coverage`.
    """
    cov = coverage(repo_root, sha)
    return None if cov is None else cov.uninspected


def check(repo_root: Path = REPO_ROOT) -> tuple[bool, int | None]:
    """`(ok, drift)`. `ok=True` means fresh enough (or no baseline yet — `drift=None`)."""
    drift = drift_count(repo_root)
    if drift is None:
        return True, None
    return drift < BLOCK_THRESHOLD, drift


def _resolve_commit(repo_root: Path, rev: str, label: str) -> str:
    result = _run_git(["rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"], cwd=repo_root)
    sha = result.stdout.strip()
    if result.returncode != 0 or not _SHA_RE.fullmatch(sha):
        raise ValueError(f"{label} {rev!r} does not resolve to a commit")
    return sha


def append_record(
    repo_root: Path,
    *,
    base: str,
    tip: str,
    branch: str,
    verdicts: dict[str, str],
    pages: list[str],
) -> dict[str, Any]:
    """Append one schema-`LEDGER_SCHEMA` record: the paths a scoped pass inspected over
    `base..tip`, each with its verdict and its blob at `tip` (read here, never typed).

    Raises ValueError, writing nothing, for an empty or unknown verdict, a path that is not
    wiki-relevant (the ledger covers the gate's set only), or an unresolvable base/tip.
    Cost: two `git rev-parse` and one `git ls-tree` for all the paths."""
    if not verdicts:
        raise ValueError("no paths given; a record covers at least one path")
    for path, verdict in verdicts.items():
        if verdict not in VERDICTS:
            raise ValueError(f"verdict {verdict!r} for {path} is not one of {VERDICTS}")
        if not is_wiki_relevant(path):
            raise ValueError(
                f"{path} is not wiki-relevant; the ledger covers the gate's paths only"
            )
    base_sha = _resolve_commit(repo_root, base, "base")
    tip_sha = _resolve_commit(repo_root, tip, "tip")
    listing = _run_git(["ls-tree", "-z", tip_sha, "--", *verdicts], cwd=repo_root)
    if listing.returncode != 0:
        raise ValueError(f"git ls-tree failed at {tip_sha}: {listing.stderr.strip()}")
    blobs: dict[str, str] = {}
    for item in listing.stdout.split("\0"):
        if "\t" not in item:
            continue
        meta, path = item.split("\t", 1)
        kind, obj = meta.split()[1:3]
        if kind == "blob":
            blobs[path] = obj
    record = {
        "schema": LEDGER_SCHEMA,
        "branch": branch,
        "base": base_sha,
        "tip": tip_sha,
        "date": datetime.date.today().isoformat(),
        "paths": [{"path": p, "verdict": v, "blob": blobs.get(p)} for p, v in verdicts.items()],
        "pages": list(pages),
    }
    _validate_record(record, "new record")
    ledger = repo_root / LEDGER_REL
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def _record_main(argv: list[str], repo_root: Path) -> int:
    parser = argparse.ArgumentParser(
        prog="wiki_freshness.py record",
        description="Append a coverage-ledger record for a scoped wiki pass (item 98).",
    )
    parser.add_argument("--base", required=True, help="the branch's base commit")
    parser.add_argument("--tip", required=True, help="the commit the pass inspected")
    parser.add_argument("--branch", required=True)
    parser.add_argument("--edited", action="append", default=[], metavar="PATH")
    parser.add_argument("--verified-no-edit", action="append", default=[], metavar="PATH")
    parser.add_argument("--page", action="append", default=[], metavar="PAGE")
    args = parser.parse_args(argv)
    verdicts = {p: "edited" for p in args.edited}
    for p in args.verified_no_edit:
        if p in verdicts:
            print(f"wiki_freshness record: REFUSED — {p} given two verdicts.")
            return 2
        verdicts[p] = "verified-no-edit"
    try:
        record = append_record(
            repo_root,
            base=args.base,
            tip=args.tip,
            branch=args.branch,
            verdicts=verdicts,
            pages=args.page,
        )
    except ValueError as exc:
        print(f"wiki_freshness record: REFUSED — {exc}")
        return 2
    print(
        f"wiki_freshness record: appended {len(record['paths'])} path(s) at "
        f"{record['tip'][:8]} to {LEDGER_REL}."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    # Resolve against the invocation's own cwd, not this file's on-disk location — the same
    # "invocation cwd, never the process's ambient/install location" discipline
    # `block_merge_to_main.py` documents as "defect (ii)" for the parallel-worktree case (W-1):
    # this script must judge whichever repo/worktree it was actually run from.
    args = sys.argv[1:] if argv is None else argv
    root = Path.cwd()
    if args[:1] == ["record"]:
        return _record_main(args[1:], root)
    cov = coverage(root)
    if cov is None:
        print(
            "wiki_freshness: OK — no ingest baseline yet (docs/wiki/.last_ingest_sha is "
            "absent or the sentinel); nothing to measure drift against."
        )
        return 0
    figures = (
        f"{cov.relevant} relevant / {cov.covered} covered / {cov.uninspected} un-inspected "
        "wiki-relevant file(s) since the last full ingest"
    )
    ok = cov.uninspected < BLOCK_THRESHOLD
    if ok:
        print(f"wiki_freshness: OK — {figures} (< {BLOCK_THRESHOLD}-file block threshold).")
    else:
        print(
            f"wiki_freshness: STALE — {figures} (>= {BLOCK_THRESHOLD}-file block threshold). "
            "Run /wiki-self-update (bounded Haiku diff-pass) or /wiki-ingest (full cold pass) "
            "to advance docs/wiki/.last_ingest_sha before merging to main; /wiki-lint for the "
            "drift report."
        )
    if cov.ledger_error is not None:
        print(
            f"wiki_freshness: LEDGER ERROR — {cov.ledger_error}. Nothing counts as covered "
            "until the line is fixed."
        )
        return 1
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
