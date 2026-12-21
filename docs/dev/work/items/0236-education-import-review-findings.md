```toml
schema = 1
id = 236
kind = "item"
title = "PR #264's review findings: update_education flags, split import counts, institution cap, seeded-school duplicate"
status = "open"
decision_owner = "agent"
refs = [
  "docs/dev/blast-radius/education-import-review.md",
  "docs/dev/blast-radius/run-loop-2026-12-18.md",
  "docs/dev/diagnosis/run-loop-2026-12-18.md",
]
summary = "PR #264's four review findings; three fixed in run loop-2026-12-18, the seeded-school duplicate open."
```

Filed on 2026-12-17 on `chore/run-loop-2026-12-18` (unattended run, unit `i264`). The four findings are
`docs/dev/blast-radius/education-import-review.md:134-146` (Deferred 6), found by the read-only review of PR #264's
diff and stated in that PR. No item held them before this one.

**The four** (quoted from that file):

1. "A profile whose education was seeded from the Settings text has one row holding the whole summary as its
   institution (site 12). An import's structured entry never matches it, so that school is offered for review, and
   accepting it gives two rows. The same holds for a row edited after it was accepted."
2. "`update_education` (site 9) lets an API client set `is_active` on a rejected row or `is_pending_review` on a typed
   row. The page offers neither. A string such as `"false"` is read as true, as it already was for `is_active`."
3. "The import report's `education_created` (site 14) counts the config import's accepted rows and a résumé import's
   pending rows in one number."
4. "An institution name has no length cap."

**Owner's answer** (run plan, question dialog 2026-12-17): "3 fixes, park the 4th (Rec.)" — fix 2, 3 and 4; write 1
as a test and put the options here. This item stays open for finding 1.

## Options for finding 1 (the seeded-school duplicate)

Not decided; the agent's recommendation is the first.

- **Match by containment.** In `_insert_pending_education`, also skip an entry whose institution appears, case
  ignored, inside the institution of an existing row whose `notes` mark it as the seeded summary. Gain: no data
  change, the duplicate stops being offered. Risk: a short name ("MIT") contained in an unrelated summary is
  suppressed; a seeded summary naming two schools suppresses both, which is the wanted result. Cost: one extra
  string test per entry against the few seeded rows, in the query the function already runs.
- **A one-time split of the seeded row.** Parse the summary into structured rows (or ask the model to) and retire the
  summary row. Gain: the profile gets real rows and the whole class goes away. Risk: a parse that guesses wrong
  writes wrong rows into the corpus; an LLM split is a paid call and needs review like an import.
- **Accept.** The person sees the school offered once and rejects it. Gain: nothing to build. Risk: the person
  accepts it and the résumé lists the school twice.

The test is `tests/test_education_review_findings.py::test_seeded_summary_school_is_not_offered_again`
(`xfail(strict=True)`), so a fix turns it into an XPASS failure that forces the marker off.

## Updates

### 2026-12-17 -- filed on `chore/run-loop-2026-12-18`

Filed by run unit `i264`, which fixes findings 2, 3 and 4 in the same unit; see the run entry
`docs/dev/diagnosis/run-loop-2026-12-18/i264.md` for the commits and the red-first failures.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-236` (round 1, "The owner's picks, 2026-12-18"): "Containment match" (rec.).
- **Run:** D1, per the revised run sequence ("The program as revised, 2026-12-18 (current)").
