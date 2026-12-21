```toml
schema = 1
id = 43
kind = "item"
title = "Approved-fonts list expansion beyond Arial/Calibri/Georgia"
status = "deferred"
decision_owner = "user"
blocked_on = "post-1.1.0 - additions only after per-font ATS verification, owner-gated"
refs = ["docs/dev/RELEASE_ARC.md", "docs/template_authoring.md"]
summary = "v1.1.0 ships an approved-fonts list of Arial, Calibri, Georgia (sprint B2); verified additions considered later."
```

Owner-captured 2026-08-03: the ATS conformance pass (sprint B2) enforces an
approved-fonts list of exactly Arial, Calibri, and Georgia. Possible additions
come later, one at a time, once verified ATS-safe.

## Updates

### 2026-08-04 — filed during chore/v11-march-kickoff

### 2026-08-14 — B2 landed the list (`feat/ats-conformance`)

The dependency this item waits on is now satisfied: `json_resume.APPROVED_FONTS`
(Arial/Calibri/Georgia) + `map_to_approved_font` shipped, enforced at every
output write boundary and gated by `tests/test_ats_structure.py` (allow-list-
exact assertions on generated `.docx`). Expansion remains deferred and
owner-gated — adding a family is now: extend `APPROVED_FONTS` + `_FONT_MAP`,
and the structural gate accepts it everywhere at once.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Keep deferred until alpha feedback".
- **Run:** none. the revised run sequence ("The program as revised, 2026-12-18 (current)") lists it as "Still deferred until alpha feedback".
