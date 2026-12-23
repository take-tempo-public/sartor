#!/usr/bin/env python3
"""Claude Code SessionStart / PreCompact adapter — the charter **C-8** controls.

C-8 ("durable before deep") says the context window is not a durable store. These two hooks
make that structurally true rather than merely aspirational: the branch's diagnosis dossier
becomes the source of truth, and it is replayed into every fresh context automatically.

    restore-evidence      SessionStart (startup|resume|compact|clear)
    capture-before-compact  PreCompact (auto|manual)

**What each one can actually do** — verified against the hooks reference, not assumed, because
assuming a mechanism is the exact sin these hooks exist to prevent:

- **SessionStart**: plain stdout **is added to Claude's context**, on every matcher — including
  `compact`, which fires on the fresh context *after* a compaction. That is the whole ballgame:
  the evidence re-enters the window every time the window is rebuilt. Output is capped at
  10,000 characters, so we budget below that.
- **PreCompact**: **cannot inject context.** It supports `{"decision": "block"}` and
  `{"systemMessage": ...}` (shown to the *user*, not to Claude); plain stdout goes to the debug
  log only. So `capture-before-compact` warns **the human** that a window is about to be
  discarded while this fix branch has no captured evidence. It deliberately does **not** block
  compaction — a blocked auto-compact can wedge a session, and the cure would be worse than the
  disease.

The real enforcement of C-8 on a `fix/*` branch is therefore structural, not advisory: the
`require-evidence-before-fix` PreToolUse guard means no production code gets written until the
dossier exists — so by the time any compaction happens, there is always something for
`restore-evidence` to replay.

Launched by `scripts/enforcement/adapters/hook.py` as the `restore-evidence` and
`capture-before-compact` hooks (item 152: no shell wrapper).
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Make `scripts.enforcement.*` importable however this file is invoked (a direct script path,
# as the wrapper `.sh` files do — not `-m`). Mirrors `claude_hook.py`.
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.enforcement.evidence import (  # noqa: E402
    diagnosis_path,
    has_observed_evidence,
    replay_text,
    template_text,
)
from scripts.enforcement.gitutil import git_branch, repo_root  # noqa: E402
from scripts.enforcement.ledger_spool import all_shards, hook_shard, spool_shard  # noqa: E402

_HOOK_NAMES = ("restore-evidence", "capture-before-compact")

#: Claude Code caps hook output at 10,000 characters (anything longer is spilled to a file and
#: replaced by a preview). Stay comfortably under it: a dossier long enough to hit this has
#: outgrown what belongs in every fresh context anyway, and the file is one Read away.
_MAX_REPLAY_CHARS = 8_000

_PREAMBLE = (
    "=== EVIDENCE ON THIS BRANCH (charter C-8 — replayed from {path}) ===",
    "",
    "This is the DURABLE record for the bug you are working on. It was expensive to produce.",
    "Do not re-derive it, and do not re-chase anything under '## Falsified' — those are dead,",
    "and each one cost real money to kill.",
    "",
    "'## Inferred' is deliberately NOT replayed here. If you need the current hypothesis, open",
    "the file and read it as a hypothesis — an unproven mechanism, re-injected as context, reads",
    "like established fact within a few turns. That is the rot this hook exists to prevent.",
    "",
)

_TRUNCATED = "\n\n[... truncated — read the full dossier at {path} ...]"


def _project_dir(payload: dict[str, Any]) -> Path:
    """The checkout holding the payload's `cwd` -- a worktree session's own (item 148)."""
    cwd = payload.get("cwd") or "."
    return repo_root(cwd, os.environ, default=cwd)


def _dossier(payload: dict[str, Any]) -> tuple[str, Path, str | None]:
    """`(branch, dossier_path, text_or_None)` for the checked-out branch."""
    repo_root = _project_dir(payload)
    branch = git_branch(str(repo_root))
    path = diagnosis_path(repo_root, branch)
    try:
        return branch, path, path.read_text(encoding="utf-8")
    except OSError:
        return branch, path, None


#: Charter **C-12**. Injected on SessionStart(`compact`) REGARDLESS of branch type. The
#: pre-C-12 hook keyed entirely off a `fix/*` dossier and returned "" otherwise -- so a
#: compaction on a `feat/*`/`chore/*` branch (i.e. most branches) injected NOTHING, and the
#: rebuilt context had no way to know it had lost anything. That silence is the failure mode:
#: the model fills the gap from plausibility and proceeds as though it were sourced.
_COMPACTION_NOTICE = (
    "=== INFORMATION WAS LOST (charter C-12 - a compaction just occurred) ===",
    "",
    "This context was REBUILT from a summary. You are missing things you previously knew,",
    "and you cannot tell from the inside which things. Compactions on record this session: {n}.",
    "",
    "Before you assert ANY fact you cannot see in front of you right now - a file's contents,",
    "a command's output, what a test did, what was already decided - reconcile against the",
    "repo and git. Do not continue from the summary as though it were the evidence.",
    "",
    "If you find a gap, SAY SO. 'I no longer have this' and 'I did not verify this' are",
    "required outputs, not admissions of failure. Reconstructing a lost fact from",
    "plausibility, and then proceeding as though it were sourced, is a C-0 violation and is",
    "the single mechanism underneath most of this project's expensive wrong turns.",
    "",
    "",
)


#: Pre-Epic-B robustness design pass (2026-08-11). Sessions bounded to roughly one branch's
#: worth of work measured 1-5 compactions in this repo's own ledger history; sessions that
#: chained multiple sprints in one continuous window measured 11 and 14. This threshold sits
#: just above the single-branch range -- a deliberate margin, not a precise measurement.
_COMPACTION_THRESHOLD = 5

#: Deliberately EXTERNAL, unlike a self-assessed "I'm running low" -- stop 3 of Epic A already
#: falsified that an agent's own predicted remaining capacity is a reliable trigger (it declared
#: a limit early, then worked productively well past the point it had declared). Advisory only:
#: PreCompact cannot block (see the module docstring), and neither does this -- it fires on
#: SessionStart, where the only lever is what enters context, not whether the session continues.
_COMPACTION_THRESHOLD_NOTICE = (
    "=== COMPACTION THRESHOLD ({n} on record this session/branch) ===",
    "",
    "This count is EXTERNAL evidence, not a self-assessment of how much capacity remains.",
    "Treat it, not how capable you currently feel, as the signal to seriously consider",
    "handing off now rather than continuing further sprints/branches in this session.",
    "",
)


def compaction_threshold_notice(payload: dict[str, Any]) -> str:
    """A deterministic nudge once `compaction_count` crosses `_COMPACTION_THRESHOLD` ("" below
    it). Fires on EVERY SessionStart, not only `source == "compact"` like `compaction_notice`
    above -- the count must stay visible even on a fresh, non-compacted start within the same
    session lineage, since that is exactly when a hand-off decision is still actionable."""
    count = compaction_count(payload)
    if count < _COMPACTION_THRESHOLD:
        return ""
    return "\n".join(line.format(n=count) for line in _COMPACTION_THRESHOLD_NOTICE)


def _session_id(payload: dict[str, Any]) -> str:
    """The payload's session id, falling back to the environment's; "" when neither is set."""
    return str(payload.get("session_id") or os.environ.get("CLAUDE_CODE_SESSION_ID") or "")


def compaction_count(payload: dict[str, Any]) -> int:
    """How many `compacted` receipts this session has on record.

    A session's receipts are in the tracked shard (written on a branch) and/or the untracked
    trunk spool (written while HEAD was on `main`, item 165), so both are read.
    """
    session = _session_id(payload)
    if not session:
        return 0
    count = 0
    for shard in all_shards(_project_dir(payload), session):
        try:
            lines = shard.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        count += sum(1 for line in lines if '"event": "compacted"' in line)
    return count


#: How far back from the transcript's end `_last_own_branch` looks, and in what steps. The
#: session's last own entry is normally among the last few lines; a tool result can run to
#: megabytes, so the read steps back past one, but never further than the cap: the hook runs
#: on every compaction and must stay cheap and bounded.
_TRANSCRIPT_TAIL_CAP = 16 * 1024 * 1024
_TRANSCRIPT_CHUNK = 256 * 1024

#: Transcript entry types the session itself writes: its prompts and tool results (`user`)
#: and its turns (`assistant`). Harness `system` entries are written while it sits idle
#: (`away_summary`), so they record whatever the shared checkout shows by then.
_OWN_ENTRY_TYPES = frozenset({"user", "assistant"})

#: A cheap test before parsing: a line with no `"type": "user"`/`"assistant"` anywhere cannot
#: be an own entry, so a multi-megabyte progress or tool line is not JSON-parsed for nothing.
#: Spacing-tolerant; a match nested inside other JSON is parsed and then rejected by the
#: top-level `type` check in `_own_entry_branch`. Built from `_OWN_ENTRY_TYPES`, so the rule
#: has one source: a hand-copied list here masked a change to the set (mutation check, entry).
_OWN_TYPE_RE = re.compile(
    rb'"type"\s*:\s*"(?:'
    + b"|".join(re.escape(t.encode()) for t in sorted(_OWN_ENTRY_TYPES))
    + rb')"'
)


def _own_entry_branch(raw: bytes) -> str | None:
    """None for a line that is not the session's own entry; else its `gitBranch` ("" if none)."""
    try:
        entry = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(entry, dict) or entry.get("type") not in _OWN_ENTRY_TYPES:
        return None
    if entry.get("isSidechain"):
        return None
    branch = entry.get("gitBranch")
    return branch if isinstance(branch, str) else ""


def _last_own_branch(payload: dict[str, Any]) -> str:
    """The branch the session's last own transcript entry records; "" when it cannot be read.

    Item 234. The harness stamps every transcript entry with `gitBranch`, the checkout at the
    moment the entry is written: a session's own `git checkout -b` shows in its very next
    entry, and another session's checkout shows only in entries written after it (both
    observed, `docs/dev/diagnosis/run-a2-guards/precompact234.md`). `gitBranch` is not a
    documented field; a missing file, field or entry gives "", which keeps today's routing.
    Only the newest own entry is read: one without a branch gives "", never an older one's.
    """
    path = payload.get("transcript_path")
    if not isinstance(path, str) or not path:
        return ""
    try:
        with open(path, "rb") as handle:
            end = handle.seek(0, os.SEEK_END)
            pos = end
            # The pieces of a line whose start is not read yet, earliest first. Kept as a list
            # and joined once: re-concatenating a multi-megabyte line at every step back cost
            # 482 ms at the cap (quadratic copying); joined once, see the entry.
            carry: list[bytes] = []
            while pos > 0 and end - pos < _TRANSCRIPT_TAIL_CAP:
                step = min(_TRANSCRIPT_CHUNK, pos)
                pos -= step
                handle.seek(pos)
                chunk = handle.read(step)
                if pos > 0:
                    if b"\n" not in chunk:
                        carry.insert(0, chunk)
                        continue
                    head, chunk = chunk.split(b"\n", 1)  # head: a line begun further back
                else:
                    head = b""
                lines = chunk.split(b"\n")
                lines[-1] += b"".join(carry)
                for raw in reversed(lines):
                    if _OWN_TYPE_RE.search(raw):
                        branch = _own_entry_branch(raw)
                        if branch is not None:
                            return branch
                carry = [head]
    except OSError:
        return ""
    return ""


def _trace_precompact(payload: dict[str, Any]) -> None:
    """Instrument (item 234): the PreCompact payload's key names, and whether a branch was read.

    No PreCompact payload has been recorded in this repo; `transcript_path` is observed in
    UserPromptSubmit and PreToolUse payloads only. Appended to the interrogative witness's
    untracked trace beside its state file (item 169's instrument), names only, never values.
    Never raises.
    """
    try:
        from scripts.enforcement.guards import interrogative_witness

        fields = {"keys": sorted(payload), "own_branch_read": bool(_last_own_branch(payload))}
        interrogative_witness.trace(_session_id(payload), "precompact", fields, os.environ)
    except Exception:  # an instrument must never disturb a compaction
        return


def record_compaction(payload: dict[str, Any]) -> bool:
    """PreCompact: append a durable `compacted` receipt. True iff one was written.

    PreCompact cannot inject context (see the module docstring), so the loss would otherwise
    leave no trace at all once the window is gone. Writing it to the session's own ledger
    shard makes the data-loss event **auditable after the fact** rather than merely warned
    about in the moment -- and it is what `restore_evidence` counts on the way back in.
    """
    session = _session_id(payload)
    if not session:
        return False
    project_dir = _project_dir(payload)
    branch = git_branch(str(project_dir))
    # Item 234: the checkout may have moved under an idle session (another session checked out
    # its own branch in the same clone). When the session's last own turn was on another branch,
    # the row is not this branch's to carry; it goes to the untracked spool, as on trunk.
    own_branch = _last_own_branch(payload)
    moved = bool(own_branch) and bool(branch) and own_branch != branch
    # The row's `session` field and the shard filename share one fallback (`_session_id`).
    # Before D1 the field read `payload.get("session_id", "unknown")` with no environment
    # fallback, so every row recorded "unknown" while the filename (which did fall back to
    # CLAUDE_CODE_SESSION_ID) was right: 52/52 historical rows. Two reads of the same input
    # with different fallbacks; one helper keeps them in agreement.
    record = {
        "event": "compacted",
        "session": session,
        "branch": branch,
        # The session's own branch, only when it differs from the checkout (item 234); omitted
        # otherwise, so an ordinary row stays exactly as it was.
        **({"session_branch": own_branch} if moved else {}),
        # `agent_id` / `agent_type` are present in the PreToolUse payload inside a subagent
        # per the Claude Code hooks reference (see docs/dev/epic-a-chain-design-corrections.md
        # §14.7); captured here too, when present, so a `compacted` row can be attributed to
        # a subagent rather than conflated with the orchestrator's own compactions -- pure
        # enrichment of an existing non-blocking record, omitted (not null-padded) when absent
        # so a main-session compaction's row stays exactly as it was before this change.
        **({"agent_id": payload["agent_id"]} if payload.get("agent_id") else {}),
        **({"agent_type": payload["agent_type"]} if payload.get("agent_type") else {}),
        # `trigger` is read straight from the payload (round-trip test:
        # tests/test_c12_disclosure_gate.py:156-168). Every `compacted` row up to
        # 2026-10-04 reads "unknown"; every one from 2026-10-10 reads "auto" (23 ledger
        # files; item 85). This line did not change between them; the hooks went
        # Python-direct on 2026-10-07 (`0fd590f8`). Which of that or the harness supplied
        # the key is not established. The "unknown" default stays for a payload without it.
        "trigger": payload.get("trigger", "unknown"),
        "ts": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    # On trunk the receipt goes to the untracked spool, so a compaction after a close-out does
    # not leave a tracked file modified on `main` (item 165, `scripts/enforcement/ledger_spool.py`);
    # and so does a receipt from a session whose checkout moved under it (item 234).
    shard = spool_shard(project_dir, session) if moved else hook_shard(project_dir, session, branch)
    try:
        shard.parent.mkdir(parents=True, exist_ok=True)
        # newline="\n": text-mode append otherwise translates \n to the platform ending,
        # putting CR bytes in the working tree that .gitattributes (checkout-time only)
        # cannot prevent — the class tests/test_verify_doc_template.py::
        # TestLedgerWorkingTreeBytes now fails closed on.
        with shard.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(record) + "\n")
    except OSError:
        return False  # never wedge a compaction over a failed write
    return True


def compaction_notice(payload: dict[str, Any]) -> str:
    """The C-12 information-loss declaration, or "" when this is not a post-compaction start."""
    if payload.get("source") != "compact":
        return ""
    return "\n".join(line.format(n=compaction_count(payload)) for line in _COMPACTION_NOTICE)


#: The approved plan's sections that hold what the owner decided and when the work must stop,
#: matched on the start of a level-two heading, case ignored. The run of 2026-12-13 lost a
#: plan step to a compaction: the notice above said something was lost, and nothing put these
#: back (`docs/dev/handoffs/later-run-picks.md`, "The compaction"). Build steps are left out
#: on purpose: they are long, and the plan file is one Read away.
#:
#: The list is the headings the plans of 2026-12-12 to 2026-12-14 used for these sections; a
#: heading matches when it starts with an entry as whole words. Plans are free text, so a plan
#: that names its sections otherwise matches nothing, and the replay then says so and names
#: the file (`_PLAN_POINTER`) so the miss is not read as "there was no plan".
_PLAN_REPLAY_HEADINGS = (
    "owner's answers",
    "decisions",
    "what this approval covers",
    "authority and limits",
    "limits",
    "method",
    "stop rules",
    "not in this run",
    "not in this plan",
)

#: Claude Code's cap on a hook's output (see `_MAX_REPLAY_CHARS` above for the same figure).
_HOOK_OUTPUT_CAP = 10_000

#: With no dossier to replay the plan gets most of the room: the approved plan of 2026-12-14
#: has about 5,200 characters in these sections, and a 3,500 cut lost its stop rules. Beside a
#: `fix/*` dossier the plan takes the smaller share and the dossier, which is the evidence
#: record, keeps the rest; `restore_evidence` does that sum.
_MAX_PLAN_REPLAY_CHARS = 7_000
_MAX_PLAN_REPLAY_CHARS_BESIDE_DOSSIER = 3_500

_PLAN_PREAMBLE = (
    "=== FROM THE APPROVED PLAN (copied from {path}) ===",
    "",
    "These sections are copied, not summarized, from the plan file the plan gate holds as",
    "approved. Text in quotation marks is the owner's; the rest is the session's own wording,",
    "approved with the plan. The plan's build steps are NOT replayed: read the file.",
    "",
    "",
)

_PLAN_POINTER = (
    "=== AN APPROVED PLAN EXISTS AND WAS NOT REPLAYED ({reason}) ===\n"
    "Read it before continuing: {path}\n\n"
)

_TRUNCATED_PLAN = "\n\n[... truncated — read the full plan at {path} ...]"


def _is_decision_heading(heading: str) -> bool:
    """True when ``heading`` starts with a `_PLAN_REPLAY_HEADINGS` entry as whole words."""
    low = heading.strip().lower()
    return any(
        low.startswith(entry) and not low[len(entry) : len(entry) + 1].isalnum()
        for entry in _PLAN_REPLAY_HEADINGS
    )


def _plan_sections(text: str) -> str:
    """The `## ` sections of a plan whose heading is a decision heading.

    A `## ` line inside a fenced code block is not a heading. Lower-level headings stay with
    the section they sit in.
    """
    kept: list[str] = []
    keeping = False
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            keeping = _is_decision_heading(line[3:])
        if keeping:
            kept.append(line)
    return "\n".join(kept).strip()


#: The starts after which the context no longer holds the plan: a compaction (rebuilt from a
#: summary) and a `/clear` (emptied on purpose, to reclaim room between units of a long run;
#: plan of 2026-12-14). A plain `startup` or `resume` is not replayed: a new session reads its
#: own plan, and a resumed one still holds it.
_REBUILT_SOURCES = frozenset({"compact", "clear"})


def plan_replay(payload: dict[str, Any], limit: int = _MAX_PLAN_REPLAY_CHARS) -> str:
    """After a compaction or a `/clear`, the approved plan's decision sections ("" = none).

    Reads one file, and only when `source` is `compact` or `clear`. The plan is the one the plan gate
    holds as approved (its marker's first line), so a retired or absent approval replays
    nothing. A plan edited after its approval is not what was approved, and a plan with none
    of the headings has nothing to copy: both get a one-line pointer to the file. Context,
    not a gate: any failure returns "" and the notice goes out unchanged.

    Stated limit: the plan gate's other staleness checks (a newer plan written beside the
    approved one; an approval whose branch has merged but no edit has yet retired it) are not
    repeated here, so the frame says "holds as approved", not "is in force".
    """
    if payload.get("source") not in _REBUILT_SOURCES:
        return ""
    try:
        from scripts.enforcement import plan_gate  # only a rebuilt context pays for this import

        state = plan_gate._State(os.environ)
        approved = plan_gate._first_line(state.marker)
        if not approved:
            return ""
        path = Path(plan_gate._native(approved))
        shown = path.as_posix()
        if plan_gate._newer(path, state.marker):
            return _PLAN_POINTER.format(reason="it was edited after its approval", path=shown)
        body = _plan_sections(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:  # fail open: a replay fault must never cost the notice
        return ""
    if not body:
        return _PLAN_POINTER.format(reason="none of its headings are decision headings", path=shown)
    if len(body) > limit:
        body = body[: max(limit, 0)].rstrip() + _TRUNCATED_PLAN.format(path=shown)
    preamble = "\n".join(line.format(path=shown) for line in _PLAN_PREAMBLE)
    return preamble + body + "\n\n"


#: fix/n1-scope-dedup (S4, owner-approved 2026-08-13): the epic-state banner. Run 3 stopped a
#: three-sprint epic after one sprint and the NEXT sessions had no way to know — the owner
#: lost a day to a stopped epic that read as running (item 84, tenth failure). This makes the
#: epic's remainder visible to every fresh context in this project, deterministically, so a
#: silently stopped epic can never hide past the next session start. Context, NOT a gate:
#: it blocks nothing and instructs nothing (a banner that read as tasking would recreate the
#: item-87 question-treated-as-work-order class in reverse).
_EPIC_BRANCH = "epic/b-render-ats"

#: Completion is derived from which closer-written briefs exist as COMMITTED BLOBS at the
#: epic tip — deliberately NOT from branch refs: runbook step 9 prunes each sprint branch
#: after its ff-merge, so refs are gone for exactly the sprints that finished (adversarial
#: review 2026-08-13, reproduced live on B1a). A brief's existence at the tip proves the
#: PREVIOUS sprint's closer completed. Stable mid-run too: a closer's working-tree write
#: does not change the committed tip until the invoker's ff-merge.
_EPIC_B2_BRIEF = "docs/dev/handoffs/epic-b-b2-brief.md"


def _git_ok(repo_root: Path, *argv: str) -> bool:
    """True iff `git <argv>` exits 0. Fail-open: any error reads as False."""
    import subprocess

    try:
        return (
            subprocess.run(  # noqa: S603 - fixed binary, no shell, args are literals
                ["git", "-C", str(repo_root), *argv],  # noqa: S607 - git from PATH (gitutil.py precedent)
                capture_output=True,
                timeout=5,
                check=False,
            ).returncode
            == 0
        )
    except (OSError, subprocess.TimeoutExpired):
        return False


def epic_remainder(b2_brief_exists: bool, epic_on_main: bool) -> list[str]:
    """The pure derivation: which Epic B units remain, given the two committed facts."""
    if epic_on_main:
        return []
    remainder = [] if b2_brief_exists else ["B1b (sprint 2 of 3)"]
    remainder.append("B2 (sprint 3 of 3)")
    remainder.append("epic close + PR")
    return remainder


def epic_state_banner(payload: dict[str, Any]) -> str:
    """SessionStart: Epic B's derived remainder, or "" once the epic has landed on main.

    Every failure path is fail-open ("") — a broken banner must never cost a session.
    """
    try:
        repo_root = _project_dir(payload)
        if not _git_ok(repo_root, "rev-parse", "--verify", "--quiet", _EPIC_BRANCH):
            return ""  # no epic branch here (other clone, or epic retired) — nothing to say
        epic_on_main = _git_ok(repo_root, "merge-base", "--is-ancestor", _EPIC_BRANCH, "main")
        b2_exists = _git_ok(repo_root, "cat-file", "-e", f"{_EPIC_BRANCH}:{_EPIC_B2_BRIEF}")
        remainder = epic_remainder(b2_exists, epic_on_main)
        if not remainder:
            return ""
        return (
            "=== EPIC B STATE (derived from committed briefs at the "
            f"{_EPIC_BRANCH} tip) ===\n"
            f"REMAINDER: {', '.join(remainder)} — the epic is NOT complete, whatever any\n"
            "prior session's close-out implied.\n"
            "Scope source (single, owner-ratified): docs/dev/handoffs/epic-b-design-brief.md\n"
            '§"Execution mode + authorization record". Context only, NOT a work order:\n'
            "pipeline runs start only on the owner's explicit opt-in\n"
            "(docs/dev/n1-baseline-pipeline.md).\n\n"
        )
    except Exception:  # context injection must never wedge a session start
        return ""


#: Room for the active-run replay; small, because the queue view is one line per unit plus a
#: card that `run_queue.MAX_CARD_CHARS` already bounds.
_MAX_RUN_REPLAY_CHARS = 2_500


def run_replay(payload: dict[str, Any]) -> str:
    """While a long run is active, its queue view on every session start ("" = no run).

    A unit of a long run starts in a fresh context (a headless session, a `/clear`, or after a
    compaction); this puts the run's state in front of it before it reads anything else. The
    queue lives under the git directory (`scripts/run_queue.py`), so this is one small file
    read. Context, not a gate: any fault returns "".
    """
    try:
        from scripts import run_queue  # only a repo with the queue module pays for this

        root = run_queue.runs_root(_project_dir(payload))
        run = run_queue.active_run(root)
        if not run:
            return ""
        view = run_queue.render(run_queue.load(root, run))
    except Exception:  # context injection must never wedge a session start
        return ""
    if len(view) > _MAX_RUN_REPLAY_CHARS:
        view = (
            view[:_MAX_RUN_REPLAY_CHARS].rstrip()
            + "\n[... cut: run `python scripts/run_queue.py show` ...]"
        )
    return (
        "=== ACTIVE RUN (from the run queue; status changes only through "
        "scripts/run_queue.py) ===\n"
        f"{view}\n"
        "A unit of this run follows docs/dev/run-unit-orientation.md. Context, not a work order.\n\n"
    )


def restore_evidence(payload: dict[str, Any]) -> str:
    """SessionStart: the text to replay into the fresh context ("" = stay silent).

    Silent unless there is genuinely something to say — a hook that greets every session with
    boilerplate trains the reader to skip it, and then it is worthless on the day it matters.
    (The epic-state banner is the one deliberate exception while an epic is mid-flight: state
    that vanishes when the epic lands, not boilerplate that never does.)
    """
    notice = (
        epic_state_banner(payload)
        + run_replay(payload)
        + compaction_notice(payload)
        + compaction_threshold_notice(payload)
    )
    branch, path, text = _dossier(payload)
    body = replay_text(text) if branch.startswith("fix/") and text is not None else ""
    # Room for the frame lines around a replayed plan, which name its path twice.
    frame = 1_000
    if not body:
        # C-12: the loss is announced even with no dossier to replay
        room = _HOOK_OUTPUT_CAP - len(notice) - frame
        return notice + plan_replay(payload, min(_MAX_PLAN_REPLAY_CHARS, room))
    plan = plan_replay(payload, _MAX_PLAN_REPLAY_CHARS_BESIDE_DOSSIER)
    notice += plan
    shown = path.as_posix()
    preamble = "\n".join(line.format(path=shown) for line in _PREAMBLE)
    cut = _TRUNCATED.format(path=shown)
    # The dossier gets what is left under the cap: a replayed plan comes out of its share,
    # and so do the banner and the threshold notice when they are present.
    limit = min(
        _MAX_REPLAY_CHARS,
        _HOOK_OUTPUT_CAP - len(notice) - len(preamble) - len(cut) - 50,
    )
    if len(body) > limit:
        body = body[: max(limit, 0)].rstrip() + cut
    return notice + preamble + body


def capture_before_compact(payload: dict[str, Any]) -> str:
    """PreCompact: a warning **for the user** ("" = stay silent).

    Cannot reach Claude (PreCompact has no context injection — see the module docstring), so
    this speaks to the one party who can actually intervene: the human watching the session.
    """
    branch, path, text = _dossier(payload)
    if not branch.startswith("fix/"):
        return ""
    if text is not None and has_observed_evidence(text, template_text(_project_dir(payload))):
        return ""  # evidence is on disk — the compaction is safe, say nothing
    return (
        f"⚠ Context is about to be compacted, and '{branch}' has no captured evidence "
        f"({path.as_posix()} is missing or its '## Observed' section is empty). "
        "Anything learned this session that is not written down is about to be lost — "
        "that is charter C-8, and it is exactly how a day got burned once already."
    )


def main(argv: list[str]) -> int:
    """CLI entry point: `argv[1]` is the hook name, stdin is the hook payload."""
    # `restore-evidence` replays whatever prose the dossier holds -- em-dashes, arrows, box
    # characters. On Windows stdout defaults to the locale codepage (cp1252), which mangles
    # all of it, so the context Claude gets back would be corrupted exactly where it is most
    # load-bearing. Force UTF-8; the hook runner reads it as UTF-8.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

    if len(argv) != 2 or argv[1] not in _HOOK_NAMES:
        print(f"usage: claude_context_hook.py <{'|'.join(_HOOK_NAMES)}>", file=sys.stderr)
        return 2

    raw = sys.stdin.read()
    try:
        payload: dict[str, Any] = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        payload = {}

    if argv[1] == "restore-evidence":
        # Plain stdout — SessionStart adds it to Claude's context verbatim, no JSON needed.
        if message := restore_evidence(payload):
            print(message)
    else:
        # PreCompact. The receipt is written UNCONDITIONALLY -- the warning below fires
        # only when evidence is missing, but the data-loss EVENT is always worth recording
        # (charter C-12), and it is what the SessionStart notice counts on the way back in.
        record_compaction(payload)
        _trace_precompact(payload)
        if message := capture_before_compact(payload):
            # PreCompact reaches the USER only, and only via `systemMessage`.
            print(json.dumps({"systemMessage": message}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
