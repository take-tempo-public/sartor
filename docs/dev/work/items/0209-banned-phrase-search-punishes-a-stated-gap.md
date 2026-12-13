```toml
schema = 1
id = 209
kind = "item"
title = "The banned-phrase search marks down a letter for honestly naming a skill the candidate lacks"
status = "open"
decision_owner = "user"
epic = 180
branches = ["chore/board-picks-2026-12"]
refs = [
  "docs/dev/diagnosis/eval-calibration-run.md",
  "docs/dev/diagnosis/owner-options-2026-12.md",
]
summary = "Grounding 2.50 with a banned-phrase hit, 4.77 without. Owner picked: search the résumé only and fix 4 cells."
```

Filed on 2026-12-11 at the owner's direction, from the golden-v1 calibration run of 2026-12-10
(`docs/dev/diagnosis/eval-calibration-run.md`). The search itself is item 195's design: each fixture lists
`forbidden_inventions`, code searches the résumé and the cover letter for them literally, and the judge is given
the hits.

**Observed**

| Grounding cells | Count | Mean |
|---|---|---|
| No banned-phrase hit | 57 | 4.77 |
| At least one hit | 75 | 2.50 |

- 115 hits in 75 cells: 111 in the cover letter, 4 in the résumé.
- An automatic check classed 34 of the 115 as an honest statement of the gap and 32 as the letter's closing question
  to the employer. Of the other 49, 14 were read by hand: most were also gap statements, a minority asserted the
  skill. **The 49 were sampled, not counted.**
- **The 4 résumé hits are all `Interaction Design`**, matching the candidate's own degree field. The banned list and
  the candidate's facts disagree in those golden cells. Three fixtures were seen in the sample
  (`ux-design-entry--consumer-app`, `pair--ux-design-entry-to-ux-design-mid`,
  `pair--ux-design-mid-to-visual-design-mid`); the fourth was not named in the dossier.
- **`tone` has the sister problem:** it counts honest gap sentences as hedging and cites banned phrases too. Seen in
  3 of 5 cells read; not counted across the run. `keyword_coverage` also cites `banned_phrase_violation`.

**The owner's pick (2026-12-10, question dialog): "Résumé-only + fix cells (Recommended)".** That is options B and D
of `docs/dev/diagnosis/owner-options-2026-12.md`:

- Code searches the résumé only.
- The rubric tells the judge that a gap stated in the letter is not an invention.
- The `Interaction Design` entries in the golden cells are corrected.
- Then the kept texts are re-judged to see the new split.

**Nothing was built on the filing branch.** What the build has to respect:

- **A golden cell edit is the owner's alone** and changes fixture hashes. The pick names the direction; the edit
  itself still needs the owner's go at the time, and the manifest is not frozen yet (item 194).
- **A rubric change moves every grounding score.** Figures from the 2026-12-10 run stop being comparable.
- The letter loses its deterministic check; a real invented claim in a letter is then the judge's alone to catch.
- The re-judge is a paid run and needs spend approval. Whether the runner can judge a kept text as it stands was
  not checked.
- Decide `tone` in the same change, or say why not.
- Judge-to-judge agreement (item 189) should be measured after this, not before.

## Updates

### 2026-12-11 -- filed on `chore/board-picks-2026-12`

### 2026-12-13 -- the owner's go for the four cell edits (`chore/board-picks-sweep`)

Asked in the item 194 walk-through (question dialog) whether the four golden cell edits have the owner's go, and when. The owner: "Go, on its own branch later (Recommended)". The go is given for the four cells whose banned list names the candidate's own degree field (`Interaction Design`), to be built with the résumé-only search on a branch of its own in a later run, before `golden-v1` freezes. Nothing was edited in this session. The re-judge is still a paid run with its own ask. Status unchanged.

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:20 UTC: "Hold with item 194". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded. It agrees with the owner's dialog answer of the same day in the entry above: the go for the four cell edits is given, and they are built later, before the freeze.
