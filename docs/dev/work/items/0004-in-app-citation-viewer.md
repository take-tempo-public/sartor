```toml
schema = 1
id = 4
kind = "item"
title = "In-app rendered citation viewer"
status = "deferred"
decision_owner = "user"
blocked_on = "no friction signal yet; owner reaffirmed 2026-07-23, build only if friction warrants"
refs = ["docs/dev/RELEASE_CHECKLIST.md:1442-1456"]
summary = "Avatar citations link out to GitHub; an in-app viewer needs a new route + sanitizer, deliberately not built yet."
```

Migrated from `RELEASE_CHECKLIST.md`'s Carry-forward ledger. Known
trade-off of the current GitHub-link approach: a code citation on an
unpushed local sha can 404 until pushed.

## Updates

### 2026-07-28 — filed during chore/work-item-tracking (migrated, not new)

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Keep deferred until alpha feedback".
- **Run:** none. the revised run sequence ("The program as revised, 2026-12-18 (current)") lists it as "Still deferred until alpha feedback".
