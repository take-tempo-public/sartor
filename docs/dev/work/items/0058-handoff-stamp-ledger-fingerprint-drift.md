```toml
schema = 1
id = 58
kind = "item"
title = "A handoff amended after its `generated` stamp blocks the next session, with nothing warning at authoring time"
status = "watching"
decision_owner = "user"
refs = [
  "docs/dev/handoffs/epic-a-chain-design-corrections.md",
  "scripts/verify_doc_template.py",
  "docs/dev/prov/SPEC.md",
]
summary = "Handoff amended after its generated row; fingerprint and stamp both drift, and the next session hits a C-9 block."
```

**Observed, 2026-08-08, at the start of `feat/corpus-polish`.** The incoming
handoff failed its C-9 consumption gate:

```
python scripts/verify_doc_template.py \
  docs/dev/handoffs/epic-a-chain-design-corrections.md \
  docs/dev/AGENT_HANDOFF_TEMPLATE.md --event consumed --agent claude-opus-5
-> BLOCKED: fingerprint mismatch: doc is c5b7dac135ae,
   last 'generated' ledger record was 0ff3cae9f13c
```

The cause was benign in origin and is fully reconstructible from the artifacts:

1. The authoring session stamped `generated` at `2026-08-08T16:16:10Z`,
   fingerprint `0ff3cae9f13c`, commit `d9c9f6f`
   (`docs/dev/ledger/808060be-fabe-421c-9cf3-c13945ac1c6e.jsonl`).
2. Commit `b191de5` (2026-08-08T17:01:26Z, the CI-red fix on PR #115) then
   **amended the handoff** — +19 lines adding finding 10, and "Three recognized
   recurrences" → "Four" with a new recurrence 4.
3. No `generated` event was ever written for the amended content.

Structural and verbatim validation of the amended file **passes** (a bare
`verify_doc_template.py` run returns `OK (fingerprint c5b7dac135ae)`), so this is
a provenance-chain break, not content corruption. The guard failed closed
correctly. Resolution required an out-of-band re-stamp by the authoring session.

**A second, quieter half of the same drift:** the handoff's own in-doc stamp
(`docs/dev/handoffs/epic-a-chain-design-corrections.md:1`) still reads
`commit=d9c9f6f` while the content it describes is `b191de5`'s. Nothing compares
the stamp's `commit=` against reality, so that half produced no block at all — it
was found only by reading the line.

**Candidate mechanism, deliberately not built here.** A commit-time check could
compare a changed `docs/dev/handoffs/*.md` against the most recent `generated`
row for that path and refuse the commit when they disagree — catching both halves
at authoring time instead of at the next session's first move. It is not built on
this branch: `docs/dev/prov/SPEC.md` and the verifier are C-10 gated surfaces, the
change belongs on its own branch with a blast-radius dossier, and it is outside
sprint A1's scope.

**C-11 status, stated explicitly:** this is the **first** observed instance of
this shape, not a recurrence, so filing rather than gating is compliant *this
time*. A second instance triggers C-11 and the response is then a mechanism that
fails closed, not another item update. That is the clock this entry starts.

## Updates

### 2026-08-08 — filed on `feat/corpus-polish` (found consuming the incoming handoff)

### 2026-12-15 -- from the frozen declared-not-filed lines (run `loop-2026-12-15`, unit a3-2, `chore/a3-frozen-lines-migration`)

Two more declared gaps in the same area, carried here. Status unchanged.

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:597 (session `ab3743fb`): "Stamps carry 8 characters. An ambiguous one blocks (git refuses it), which is the safe side, and the fix
  then is to lengthen the stamp by hand, which changes the fingerprint. Not handled."
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:600 (session `ab3743fb`): `scripts/enforcement/blast_radius.py:119-121` still says editing a verbatim section "can block a handoff
  already in flight". Since item 135's option C (consume checks the template at the handoff's own commit) that is true
  only for a handoff whose stamped commit already holds the edit. Re-checked at `627be01f`: the text is unchanged.
  The registry is a gated surface; correcting it needs its own blast-radius entry.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-limits` (round 1, "The owner's picks, 2026-12-18"): "Show me each first". Each limit became its own card in round 2. This item is on the card's list ("Accept as documented limits").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Limits, one by one"): "Fix before the alpha".
- **Run:** A3 ("58's warning"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
