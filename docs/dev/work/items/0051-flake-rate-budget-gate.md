```toml
schema = 1
id = 51
kind = "item"
title = "Flake-rate budget gate: report --check against a committed threshold"
status = "watching"
decision_owner = "agent"
refs = [
  "scripts/flake_rates.py",
  "docs/dev/flake-rates/README.md",
]
summary = "flake_rates.py is an instrument, not a gate; report --check against a committed budget is a named, unbuilt successor."
```

Filed at close-out of `feat/flake-rate-measurement`, the branch that built the
instrument this item is the successor to — per charter **C-12**, a declared future
capability belongs in a tracked item, not left implicit in a README's prose.

`scripts/flake_rates.py` extracts real per-test, per-attempt CI failure rates into a
committed store (`docs/dev/flake-rates/`), but **nothing built on that branch fails
closed on a test's rate** — deliberately: a threshold cannot be set before there is
data, and the first backfill (30 runs, 2026-08-03 → 2026-08-06) is nowhere near
enough history to set one responsibly. `docs/dev/flake-rates/README.md`'s own LIMITS
section names this gap explicitly rather than letting the store read as enforcement.

**What this item is, when someone picks it up:** a `report --check` mode that exits
nonzero when any test's Wilson lower bound exceeds a committed per-tier budget,
wired into `scripts/gate.py` or CI as an optional/advisory step first. The budget
itself needs enough accumulated history to set without guessing — this is explicitly
**not** ready to build the moment this item is filed.

**Why `watching` and not `open` or `deferred`:** there is no decision blocking it
(`deferred` would need a `blocked_on`) and no active work queued (`open` would claim a
WIP slot) — it needs *time and accumulated data*, not a decision. Escalate once
`docs/dev/flake-rates/runs/` spans enough calendar time and run count that a budget
could be set from real distributions rather than a guess (no fixed number chosen here
on purpose — that number is itself part of the future work, not a precondition to
filing this item).

## Updates

### 2026-08-06 — filed during feat/flake-rate-measurement

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Pull in before the alpha".
- Scope (owner, chat, "The owner's go-ahead on the scope recommendations, 2026-12-18"): "Item 51: the flake data is collected through runs A to K and the budget is set in run L."
- **Run:** L ("51's budget from the data collected since run A1"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
