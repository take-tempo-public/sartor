"""block-stale-handoff-stamp guard: a handoff is committed as it was stamped (item 58).

`verify_doc_template.py --event generated` checks a handoff and records its fingerprint in the
provenance ledger. A handoff edited after that has no row for its new text, and the next
session's `--event consumed` refuses it: the author is gone by then. This guard refuses the
commit instead, while the author can still run the one command that clears it.

**The rule.** Each staged `docs/dev/handoffs/**.md` (not a `README.md`) must have a `generated`
row in the *staged* ledger, and the newest one must hold the staged text's fingerprint. Both
sides are read from the index: a row that exists only in the working tree would not be in the
commit. The fingerprint and "the newest row" are `scripts/verify_doc_template.py`'s own
functions, so this guard and the consume check cannot disagree about either.

**Where `block-record-rewrite` takes over.** A handoff already on `main` is that guard's: it
refuses the edit, and it runs first. This guard leaves alone any handoff `main` holds, which
also lets a merge of `main` bring in the old handoffs that predate the ledger. An edit to one
that the owner approved in the errata file is therefore not checked here.

**git pre-commit only.** It binds any tool that commits, in a clone with `core.hooksPath` set
to `.githooks`. There is no Claude Code adapter: that check runs before the command, on the
index as it was.

**Cost.** One git call for a commit with no handoff in it. With one, a batched read of the
staged handoffs and one `git grep` for the ledger lines that name them, however many shards
there are. Only a handoff about to be refused is looked up on `main`.

**It refuses when it cannot read** the staged files, the ledger or a row, and says so.

**Known limits (C-0).**
- It proves the text is the stamped text, not that the stamp was honest: a row written by hand
  passes.
- Two `generated` rows for one handoff in the same second tie, and the first one found wins,
  as at consume. Running the command again clears it.
- `git commit --no-verify`, and a clone without the hooks, skip it. The next consume still
  refuses the drift.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from scripts.enforcement import gitutil, record_rules
from scripts.enforcement.guards.result import GuardResult

_LEDGER_PATHSPEC = ":(top)docs/dev/ledger"
_TEMPLATE = "docs/dev/AGENT_HANDOFF_TEMPLATE.md"


class _LedgerReadError(RuntimeError):
    """git could not search the staged ledger."""


def _ledger_rows(repo: Path, docs: Sequence[str]) -> list[dict[str, Any]]:
    """The staged ledger's rows that name one of `docs`, from one `git grep` of the index.

    Each path is searched for in the form the validator writes it (a JSON string), so a name
    outside ASCII matches and a longer name does not. Raises `ValueError` on a line that is
    not JSON.
    """
    patterns = [arg for doc in docs for arg in ("-e", json.dumps(doc))]
    done = record_rules._git(
        repo,
        *("grep", "--cached", "--no-color", "--no-line-number", "--no-column", "-h", "-F"),
        *patterns,
        "--",
        _LEDGER_PATHSPEC,
    )
    if done.returncode not in (0, 1):  # 1 is "no line matched"
        raise _LedgerReadError(done.stderr.strip()[:200] or "git grep failed")
    return [json.loads(line) for line in done.stdout.splitlines() if line.strip()]


def _on_main(repo: Path, doc: str) -> bool:
    return any(
        record_rules._git(repo, "rev-parse", "--verify", "--quiet", f"{ref}:{doc}").returncode == 0
        for ref in ("main", "origin/main")
    )


def _is_handoff(path: str) -> bool:
    return record_rules.frozen_class(path) == "handoff" and path.endswith(".md")


def _drifted(repo: Path) -> list[str]:
    """One line for each staged handoff whose text is not the text last stamped."""
    entries = [entry for entry in gitutil.staged_blob_ids(str(repo)) if _is_handoff(entry[0])]
    if not entries:
        return []
    # Imported here: only a commit that holds a handoff needs the validator.
    from scripts.verify_doc_template import fingerprint_bytes, latest_generated_fingerprint

    rows = _ledger_rows(repo, [doc for doc, _ in entries])
    found: list[str] = []
    for doc, data in gitutil.staged_blobs(entries, str(repo)):
        stamped = latest_generated_fingerprint(rows, doc)
        staged = fingerprint_bytes(data)
        if stamped == staged or _on_main(repo, doc):
            continue
        why = (
            "has no `generated` row in the staged ledger"
            if stamped is None
            else f"is {staged}, but its last `generated` row in the staged ledger says {stamped}"
        )
        found.append(
            f"  {doc} {why}. Run: python scripts/verify_doc_template.py {doc} {_TEMPLATE} "
            "--event generated --agent <agent>"
        )
    return found


def git_precommit_check() -> GuardResult:
    """git pre-commit adapter (cwd = the repository being committed to)."""
    try:
        found = _drifted(Path.cwd())
    except (gitutil.StagedReadError, _LedgerReadError, OSError, ValueError, KeyError) as exc:
        return GuardResult.block(
            "BLOCKED (block-stale-handoff-stamp): a staged handoff could not be checked against "
            f"the staged ledger ({type(exc).__name__}: {exc}).",
            "Look for a damaged row in docs/dev/ledger/, or run `git status` and `git fsck`.",
        )
    if not found:
        return GuardResult.allow()
    return GuardResult.block(
        "BLOCKED (block-stale-handoff-stamp): a staged handoff is not the text that was last "
        "stamped, so the next session could not consume it (item 58).",
        *found,
        "Then stage the handoff and docs/dev/ledger/ together, and commit again.",
    )
