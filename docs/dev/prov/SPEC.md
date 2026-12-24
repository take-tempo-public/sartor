<!-- provenance: schema=1 session=43e0e87c-9df9-4209-81bc-e3ead85b2813 branch=feat/handoff-integrity-kit commit=0daf6df actor=amodal1 agent=anthropic/claude-sonnet-5 generated_at=2026-07-17 -->

# Provenance spec (schema 1)

One page. Defines the doc stamp, the privacy tiers, and the ledger event
schema that `scripts/verify_doc_template.py` and every durable doc under
this repo's handoff-integrity conventions implement. Vendored from spolia
(`c:/Dev/spolia`, formerly ai-research), where this design was built and
proved through two real branches; rationale (the handoff-corruption
incident) lives in [`../handoff-integrity-design.md`](../handoff-integrity-design.md).

Design constraints (non-negotiable, inherited from spolia's own source):
generic names, self-contained, each part usable independently, stdlib
only, no daemons/databases — graphs are derived on demand by joining
files, never stored.

## 1. The provenance stamp

Every durable doc this kit governs (handoffs, this spec) opens with one
HTML comment on its own line, before the title:

```
<!-- provenance: schema=1 session=<uuid> branch=<name> commit=<short-sha> actor=<name> agent=<vendor/model-or-human> generated_at=<YYYY-MM-DD> -->
```

Fields:

- `schema` — this document's format version (currently `1`). Bump when the
  stamp vocabulary changes; records outlive tools.
- `session` — the writing session's own transcript id (the `<uuid>` in
  `~/.claude/projects/<project-slug>/<uuid>.jsonl`). Tier 1 (below) — an
  opaque join key, not resolvable by anyone but the transcript's owner.
- `branch` — the git branch checked out when the doc was written.
- `commit` — the short commit sha the doc was written against (usually
  `HEAD` at generation time, before this doc's own commit exists).
- `actor` — the accountable human, matching the git author identity
  (`git config user.name`). Accountability always stays with a person.
- `agent` — the executing instrument, vendor-qualified: `anthropic/
  claude-sonnet-5`, `anthropic/claude-fable-5`, `human` for hand-authored
  content. Never inferred — always stated explicitly by whatever wrote the
  doc.
- `generated_at` — the date the doc was written, `YYYY-MM-DD`.

No `fingerprint` field lives in the stamp itself — a fingerprint embedded
in a doc would need updating every time the doc changes, which is
circular. Fingerprints instead live in the **ledger** (§3), recorded
externally at generation time and re-checked at consumption time. That
comparison — not a self-reported field — is what catches corruption.

## 2. Privacy tiers

Stated guarantees for what crosses which boundary:

- **Tier 0 — shared.** `branch`, `commit`, `actor`, `generated_at`,
  `fingerprint`. Nothing here that git itself doesn't already disclose to
  anyone with repo access.
- **Tier 1 — opaque join key.** `session`. Resolvable only by whoever owns
  `~/.claude/projects/<slug>/`. Lets the owner trace a doc back to its full
  transcript without exposing that transcript to anyone else.
- **Tier 2 — never shared.** Transcript content itself. Crosses a trust
  boundary only via a curated doc (a runbook, a memory entry, a handoff) —
  never by raw transcript excerpt or pointer-plus-access.

## 3. Ledger event schema

One JSON object per line, one physical file per **writing session**
(never a single shared file — concurrent sessions would merge-conflict on
it):

```
docs/dev/ledger/<session>.jsonl
```

Each line, in this field order:

```json
{"event": "generated", "doc": "docs/dev/handoffs/feat-handoff-integrity-kit.md", "session": "<uuid>", "branch": "feat/handoff-integrity-kit", "commit": "abc1234", "actor": "amodal1", "agent": "anthropic/claude-sonnet-5", "ts": "2026-07-17T21:03:00Z", "fingerprint": "9f3a1c2e8b7d"}
```

- `event` — one of `generated`, `consumed`, `failed`, `blocked`.
  - `generated`: a doc was produced and passed structural + verbatim
    validation against its template, and its stamp's `commit=` passed the
    check in §4.
  - `failed`: a doc was produced but validation failed at generation time
    (authoring corruption — e.g. a heading dropped mid-edit, or a stamp
    naming a commit the doc cannot have been written against). Surfaced,
    never silently patched over.
  - `consumed`: a later session read the doc, validation passed, and its
    fingerprint matched the most recent `generated` event on record for
    that same `doc` path.
  - `blocked`: a later session read the doc and either validation failed
    or the fingerprint did not match the last `generated` record —
    corrupted input is a blocked gate: surface and stop, never silently
    reconstruct.
- `doc` — the doc's path, relative to repo root, POSIX separators.
- `session`, `branch`, `commit`, `actor`, `agent` — same meaning as the
  stamp (§1), describing the session that ran the check, not necessarily
  the session that originally wrote the doc.
- `ts` — UTC timestamp, `YYYY-MM-DDTHH:MM:SSZ`.
- `fingerprint` — `sha256` of the doc's newline-normalized text,
  hex-digest truncated to 12 chars, computed fresh by the checking tool at
  the moment it runs. This is the value compared across `generated` →
  `consumed`/`blocked` pairs for the same `doc` path.

**Hook-originated events.** Two events are written by hooks, not by
`scripts/verify_doc_template.py`. They carry no `doc` or `fingerprint`, and
the verifier's reads ignore them:

- `compacted` (the PreCompact hook, `scripts/enforcement/adapters/claude_context_hook.py`):
  `event`, `session`, `branch` (the checkout's), `session_branch` only when the
  session's own branch differs from it (item 234, below), `agent_id` and
  `agent_type` when the compaction was a subagent's, `trigger`, `ts`. The
  SessionStart hook counts them to announce a context loss (charter C-12).
- `plan-archived` (the plan gate, `scripts/enforcement/plan_gate.py`):
  `event`, `session`, `branch`, `archive_id`, `plan` (a basename, never an
  absolute path), `ts`.

**Where a hook-originated receipt goes.** On a feature branch it is appended
to the tracked shard above, so it rides that branch's commits. While HEAD is
on `main`, `master` or a detached HEAD it is appended to an **untracked spool**,
`.claude/state/ledger/<session>.jsonl`, instead: a hook that fires after a
close-out (a compaction, an approval retirement) must not leave a tracked file
modified on the trunk checkout. The spool is local state: it is not joined
into the provenance reads below, and `compaction_count` reads both places.
The routing lives in `scripts/enforcement/ledger_spool.py`; an unreadable
branch name (`""`) keeps the tracked shard, which is today's behavior. The
spool is machine-local and is not part of the committed record.

A `compacted` receipt also goes to the spool when the checkout moved under the
session (item 234): when the session's last own transcript entry (`user` or
`assistant`, from the payload's `transcript_path`) records a `gitBranch` other
than the branch checked out now, another session checked out its branch in the
same clone, and the row is not that branch's to carry. The row then names both
(`branch`, `session_branch`). A missing transcript, entry or field keeps the
routing above. `gitBranch` is the harness's undocumented field.
`plan-archived` keeps the trunk-only rule.

Reads join across every shard (`docs/dev/ledger/*.jsonl`) on demand — the
ledger is never aggregated into a second stored form.

## 4. Verbatim sections and structural checks

A template (e.g. `docs/dev/AGENT_HANDOFF_TEMPLATE.md`) declares two kinds
of content:

- **Structural headings** — any ATX heading (`##` or deeper; the template's
  own `#` title is exempt, since instantiated docs get their own title).
  A doc built from the template must contain every one of these headings,
  in the same relative order. Placeholder spans in a template's heading
  text (`<!-- like-this -->`) match anything in the doc's corresponding
  heading.
- **Verbatim sections** — a heading whose body's first non-blank line is
  exactly the marker `<!-- verbatim -->`. Everything from the line after
  that marker to the next heading of equal-or-shallower depth is canonical
  text that every instantiated doc must reproduce byte-for-byte (trailing
  whitespace per line ignored). Headings without the marker are
  structural-only — required to exist, free-form underneath.

`scripts/verify_doc_template.py <doc> <template>` implements both checks,
generically, for any doc/template pair — see that script's own docstring
for the CLI.

**Which version of the template each event reads.**

- `--event generated`, and a run with no `--event`: the template file as
  it is in the working tree. The doc is being written now, so it must
  match today's template.
- `--event consumed`: the template as it was at the commit the doc's own
  stamp names (`commit=`, §1), read with `git show
  <commit>:<template path>`. The `<template>` argument only says which
  file. A doc is checked against the template it was written under, so an
  edit to a verbatim section made after a doc was written does not block
  that doc. When that template differs from the working-tree one, the
  script prints a note: a rule added to the template since then is not in
  the doc, and the reader should know.

A consume is **blocked** when the template the doc was written under
cannot be read: the doc's first non-blank line is not a stamp, the stamp
has no `commit=` or its value is not a hex sha of 7 to 40 characters, the
template is outside the repo, or git cannot produce the file at that
commit (an unknown or ambiguous commit, or no template in it). The script
does not fall back to the working-tree template in any of these cases.

**The stamp's commit at `generated`.** `--event generated` also **fails** a
doc whose stamp's `commit=` git cannot resolve, or resolves to a commit that
is neither `HEAD` nor an ancestor of it: the doc cannot have been written
against it (§1). A doc with no usable `commit=` (no stamp, or a value that is
not a hex sha, such as a placeholder) fails too, since a consume would block
it. An older ancestor than the one really written against passes. A run with
no `--event` does not look at the stamp.

**Stated limits.** `commit=` is usually the tip *before* the doc's own
commit (§1). A branch that edits the template and stamps its handoff
before committing that edit passes `generated` (working tree) and is then
blocked on `consumed` (the stamped commit holds the old template): commit
a template edit before stamping a handoff on the same branch. Nothing
enforces that order. And the stamp is read from the doc itself, so the
check trusts the doc to name its own commit; the fingerprint comparison
(§3) is what catches a doc altered after generation.

## 5. Workflow

1. **Generation.** The writing session builds the doc from its template,
   fills in the stamp (§1), then runs:
   `python scripts/verify_doc_template.py <doc> <template> --event generated --agent <agent>`.
   A failure here is authoring corruption — fix the doc, don't silence the
   check.
2. **Consumption.** The reading session, before acting on the doc's
   content, runs the same command with `--event consumed`. That run
   compares the doc with the template at the doc's own stamped commit
   (§4), not with today's. A `blocked`
   result is the doc's first output to the user — surface it and stop.
   Never reconstruct silently, even if the reconstruction looks obviously
   correct.
3. **Landing the consumption record.** This step writes a new, untracked
   `docs/dev/ledger/<session>.jsonl` — consumption happens at session
   start, on `main`, before any branch exists, so unlike a `generated`
   event (which rides along with the branch that produced the doc it
   describes) nothing automatically picks this file up. **This session
   owns landing it:** commit it as part of the **first commit** of the
   next branch this session creates — do not open a branch (let alone a
   PR) just to land a one-line `.jsonl`; that was the ad hoc pattern used
   twice (`docs/record-orphaned-ledger-event`, then
   `docs/record-handoff-consumed-event`) before this rule existed, and
   it is needless process overhead repeated every session. If a session
   ends without creating any branch, name the stray file explicitly in
   `RELEASE_CHECKLIST.md`'s carry-forward ledger before closing, so the
   next session's first branch folds it in rather than it sitting
   silently untracked (an orphaned record is exactly the gap
   `docs/dev/handoffs/docs-record-orphaned-ledger-event.md` recorded and
   fixed once already).
