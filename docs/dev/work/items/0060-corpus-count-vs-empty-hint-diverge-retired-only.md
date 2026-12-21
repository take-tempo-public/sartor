```toml
schema = 1
id = 60
kind = "item"
title = "Corpus count reads \"0 experiences\" while retired cards render, when every role is retired and Show retired is ticked"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-19"]
refs = [
  "static/app.js",
]
summary = "Count reports live roles; the empty hint branches on total rows, so they disagree when every role is retired."
verified_by = [
  "tests/ux/regression/test_20261209_corpus_count_retired.py",
]
resolution = "The count appends ' · N retired' when the list shows retired roles (static/app.js _corpusLiveCountText)."
```

**Found by the sprint A1b adversarial review of the staged diff**
(`fix/experience-soft-retire`), not in production use.

Sprint A1b made the "Show retired" toggle govern the role LIST, not just card
bodies. Two nearby readers of `_corpusExperiences` now use different denominators:

1. `_corpusLiveCountText()` filters to `e.is_active !== false` — the count
   deliberately reports **live** roles, so the user is not told they have more
   experience available to a résumé than can actually reach one.
2. `_renderCorpusList` branches its empty-state hint on
   `_corpusExperiences.length === 0` — the **total**, retired included.

When a candidate's only roles are retired and the box is ticked, the list renders
those cards (each correctly flagged `RETIRED`) while the count above reads
"0 experiences". No crash, no wrong data, and "0 live roles" is defensible on its
own terms — but the two numbers visibly disagree on the same screen.

**Deliberately not fixed mid-sprint.** The A1b brief was the zero-bullet retire
no-op; this is a cosmetic seam the fix exposed rather than a defect in it, and the
per-sprint sequence files lower-severity review findings rather than chasing them.

Candidate fix when picked up: have the count append a retired suffix when the two
denominators diverge (e.g. `0 experiences · 2 retired`), which also removes the
only case where the count is silent about why the list is non-empty. That is a
copy decision as much as a code one.

**Not verified in a browser.** The divergence is read off both functions in
`static/app.js`; no UX-tier test covers role-level retire at all (recorded as an
inherited open risk in `docs/dev/handoffs/experience-soft-retire.md`), so this is
a reading, not an observation (C-7).

## Updates

### 2026-08-08 — filed on `fix/experience-soft-retire` (sprint A1b review finding, non-blocking)

### 2026-12-09 — reproduced in a browser and fixed on `fix/corpus-count-retired` (unattended run, package S3)

Reproduced in headless Chromium (UX tier, temp DB, no model call): with every role retired and
"Show retired" ticked, the screen shows the retired cards (flagged `RETIRED`), the non-empty hint
("Click a card to expand...") and the count "0 experiences". The same seam shows in a mix: one live and
one retired role reads "1 experience" above two cards. Evidence: `docs/dev/diagnosis/corpus-count-retired.md`.

Two corrections to the filing. The hint is not an "empty hint" in this case: it branches on the total
list length (`static/app.js` `_renderCorpusList`), so with retired rows present it shows the non-empty
text, which is right because the list is not empty. And the count is deliberately live-only
(comment above `_corpusLiveCountText`), so neither reading was wrong; the count simply had no word for
the retired cards beside it.

Fix, the candidate this item proposed: `_corpusLiveCountText()` appends ` · N retired` when the loaded
list carries retired roles ("0 experiences · 2 retired"). The suffix can only appear with the box ticked,
because the route drops retired roles otherwise; the count is still live-only, so it never overstates
what can reach a résumé. No-roles, retired-only with the box unticked and live-only text are unchanged
(pinned by the same test). Test:
`tests/ux/regression/test_20261209_corpus_count_retired.py` (5 cases; 2 red on HEAD, 5 green after).
This item also closes the "no UX-tier test covers role-level retire" gap for the count and card list
(not for retiring or restoring a role itself, which stays untested at this tier).

Not changed, and noticed: with the box unticked and only retired roles, the hint reads "No experiences
yet. Click + Import résumé..." although retired roles exist; arguably misleading, outside this item's
scope and not decided here. `docs/wiki/pages/frontend-wizard.md` lines 96-101 describe the count as
"N experiences" live-only and should gain the suffix (wiki step owed to the close-out pass; not edited
by this change). Status left as it was (`watching`).

### 2026-12-10 -- two neighbouring states left as found, for the owner (orchestrator, from the review)

Read from the code by an independent reviewer; neither was changed on `fix/corpus-count-retired`, because each is a user-facing copy decision.

- "Show retired" unticked, every role retired: the server sends no roles, so the count reads "0 experiences" and the hint reads "No experiences yet", and nothing says retired roles exist.
- "Show retired" ticked, every role retired: the onboarding banner tests the total list length and can read "Your career corpus is ready" with a "Start tailoring" button beside "0 experiences · N retired". Predates the branch.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-fixed` (round 1, "The owner's picks, 2026-12-18"): "Close all" (rec.). This item is on the card's list ("Close as already fixed").
- **Run:** A1, close as fixed (unit `closes`), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-20 -- closed (run `loop-2026-12-19`, unit `closes`)

The owner's pick `a1-b-fixed`: "Close all" (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, "Close as already fixed"; recorded on this item by unit `picks`). Re-read at `223050db`. Where a bullet says the test fails, that was run with the fix mutated out in memory (the repo untouched). Evidence: `docs/dev/diagnosis/run-loop-2026-12-19/closes.md`, "Item 60".

- Run now: `5 passed in 54.38s`. Its red without the fix is on record, not re-made here: `docs/dev/diagnosis/corpus-count-retired.md:24` (`2 failed, 3 passed`).
- Left for the owner, as the 2026-12-10 entry records: the unticked retired-only hint and the onboarding banner.
