```toml
schema = 1
id = 178
kind = "item"
title = "The wiki cite check passes a line cite whose content moved: it checks only that the line exists"
status = "closed"
decision_owner = "agent"
branches = ["chore/wiki-checkpoint-pass", "chore/run-a3-commit-gate"]
refs = [
  "scripts/wiki_cites.py",
  "docs/wiki/log.md",
  "docs/dev/work/items/0065-wiki-freshness-counter-measures-the-wrong-thing.md",
  "docs/dev/work/items/0168-measure-sonnet-wiki-auditor-against-haiku.md",
]
summary = "wiki_cites passed 4 line cites that no longer pointed at their claim; 17 bare line cites remain allowed."
resolution = "2026-12-23, chore/run-a3-commit-gate (owner answer 6 at the run A3 sitting: convert all to symbol cites). Every line cite in the wiki is a symbol or heading cite, and a bare line cite is an error on every page, with no allowance."
verified_by = [
  "tests/test_wiki_cites.py::TestE1LineCitesAreCounted",
  "tests/test_wiki_cites.py::TestTheRealTree",
]
```

**Observed (2026-10-19, `chore/wiki-checkpoint-pass`).** `python -m scripts.wiki_cites` read clean before the
checkpoint pass. Reading the seven line cites into files the window had changed, by hand, found four that no longer
pointed at their claim: `web_infra/openapi.py:138` (`needs_month` had moved to :143) and
`corpus_to_json_resume.py:914-915`, `:916-917`, `:920-922` (now inside `_collect_education`'s docstring), plus a prose
"lines 939–941". The check's E2 rule asks only that a line cite not run past the end of its file, so a cite that
still exists but points at other text passes. Two further drifted cites turned up in the auditors' reports
(`json_resume.py` "lines 389–394", `b1-education-render.md` "lines 357–360"); the check could not have caught those either.

**Why it is a mechanism gap, not a note (charter C-11).** This is a recurrence: item 166 introduced the ratchet
because line cites rot, and the ratchet only stops *new* ones. 17 bare line cites are still allowed
(`ALLOWED_LINE_CITES`: `diagnostics-console` 2, `document-rendering` 3, `education-degree-field-rendering` 8,
`governance-extraction` 2, `route-surface` 2), and each can rot silently.

**What a mechanism could be (none evaluated, none built):**

1. Drive `ALLOWED_LINE_CITES` to zero by converting the remaining 17 to symbol cites, then make a line cite an
   error with no allowance.
2. A content check for a line cite that sits beside a named symbol (`path:symbol (lines a-b)`): the symbol must
   appear within `a-b`.
3. Leave it and accept the 17, stating that the gate does not check what a line cite points at.

**Known limit of this record:** the four were found by reading, not by instrument. How many of the 17 have already
drifted is not measured.

## Updates

### 2026-10-19 — filed on `chore/wiki-checkpoint-pass`

Filed at close-out so the gap is on the board and not only in the `log.md` entry. The four drifted cites named above
were re-anchored to symbols on that branch; the 17 remaining were not touched.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-limits` (round 1, "The owner's picks, 2026-12-18"): "Show me each first". Each limit became its own card in round 2. This item is on the card's list ("Accept as documented limits").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Limits, one by one"): "Fix before the alpha".
- **Run:** A3 ("178's quoted-text check for wiki line cites"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-23 -- closed (run `a3-commit-gate`, unit `cites178`)

Mechanism 1 of the three above, by the owner's answer at the run's sitting: "Convert all 17 to symbol cites
(Recommended)". The count was 15 in `ALLOWED_LINE_CITES` by then, not 17, and six more line references were on the same
pages in forms the check did not see; all 21 are converted. `ALLOWED_LINE_CITES` and the ratchet are gone, and the check
now sees those forms. None of the 21 had drifted off its claim. Details and limits:
`docs/dev/diagnosis/run-a3-commit-gate/cites178.md`.
