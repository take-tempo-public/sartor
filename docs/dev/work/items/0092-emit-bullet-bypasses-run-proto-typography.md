```toml
schema = 1
id = 92
kind = "item"
title = "generator.emit_bullet bypasses run-proto typography — bullets inherit no template fonts at all"
status = "watching"
decision_owner = "agent"
branches = ["fix/b1-education-render"]
refs = [
  "generator.py",
  "docs/dev/blast-radius/b1-education-render.md",
]
summary = "Bullets bypass the run-proto path, so no captured template typography (size/bold/font) applies to them."
```

**Origin.** Observed by B1b's implementer while closing the font-name
capture gap (blast-radius dossier `## Deferred` via the implementer report),
handed to the closer for filing, filed by the invoking session at the sprint
gate (closer's `itemsFiled` was empty — recorded in item 84's run evidence).

**The gap.** `generator.emit_bullet` calls `_add_inline_runs`, not
`_add_inline_runs_with_proto`, so bullet paragraphs inherit no template
typography — this predates B1b (size/bold were already not applied) and now
also means bullets get none of the captured `run_font_name`. B1b's font
tests deliberately assert nothing about bullets.

**Why deferred rather than fixed in B1b.** Extending proto application to
bullets changes which paragraphs receive template typography — a
rendering-policy change with visible output differences across every
persona, not a capture-gap fix. It needs its own before/after review of
rendered output, not a ride-along on an evidence-first `fix/*` branch.

## Updates

### 2026-08-13 — filed during `fix/b1-education-render` (B1b) by the invoking session

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Pull in before the alpha".
- **Run:** D2 ("92's bullet fonts with a before-and-after review"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
