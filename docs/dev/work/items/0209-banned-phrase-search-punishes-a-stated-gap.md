```toml
schema = 1
id = 209
kind = "item"
title = "The banned-phrase search marks down a letter for honestly naming a skill the candidate lacks"
status = "blocked"
decision_owner = "user"
blocked_on = "run C: the four ux-design cells rebuilt from the changed facts, then the paid re-judge"
epic = 180
branches = ["chore/board-picks-2026-12", "chore/run-b-evalprep"]
refs = [
  "docs/dev/diagnosis/eval-calibration-run.md",
  "docs/dev/diagnosis/owner-options-2026-12.md",
  "docs/dev/diagnosis/run-b-evalprep/i209.md",
]
summary = "Résumé-only search, rubric and ux-design degree field built (run b-evalprep); 4 cells stale for run C."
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

### 2026-12-16 -- run loop-2026-12-16, unit `i209`: parked before any edit (`fix/item-209-resume-only-banned-search`)

Nothing was built. The cell half cannot be done within the cells. Measured on `main` (`cf74a5fe`):
- **The trap is in 2 cells, not 4.** Only `ux-design-entry` and `ux-design-mid` ban `(?i)Interaction\ design`, and all
  four ux-design profiles hold that degree. The "four" above were four résumé hits across fixtures, pairs included.
  This agrees with item 194's read of 2026-12-16.
- **A cell cannot be corrected alone.** `evals/golden_set.py:build_profile` derives the trap from the facts' absent
  skill (`:1927-1983`). That same skill feeds the posting's requirements and the clarifications. `check_suite` requires
  each generated profile to equal a fresh build of its facts (`_check_cell_matches_facts`), and each prose file to name
  its profile's hash (`provenance.profile_sha256`).

  Probe on a temp copy, dropping the trap or changing the degree field in the two cells: both cells fail both checks.
  The way through is the facts file (all four ux-design cells move) or the builder (the absent skill changes, so the
  prose is regenerated, which is paid).

The run's limit, "Narrow; park on any spill", parked it. The code half was held back with it: `evals/rubrics/grounding.md:15`
tells the judge that the hits cover "the output" and not to search itself, so a résumé-only search needs that sentence
changed in the same commit.

**Owner decision needed:** correct the cells through the facts (a) or the builder (b), or another way. Detail and the
probe's output: `docs/dev/diagnosis/run-loop-2026-12-16/i209.md`. Status unchanged.

### 2026-12-17 -- blocked on the owner (run `loop-2026-12-18`, unit reclass)

Status `open` to `blocked`, `blocked_on = "the owner's decision on the two trap cells (handoff run-loop-2026-12-17.md part 1 line 2)"`, from the report's row (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:63`). The owner's answer 8 in the sitting of 2026-12-17 (plan of run `loop-2026-12-18`): "The report's list (Rec.)". The report's text named branch `fix/item-209-resume-only-banned-search`, which was never cut; the run's brief (`docs/dev/diagnosis/run-loop-2026-12-18.md`, unit reclass) gives this wording instead.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-209` (round 1, "The owner's picks, 2026-12-18"): "(a) Change the degree field in the facts file" (rec.).
- **Run:** B ("209's code half"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-26 -- run `b-evalprep`, unit `i209`: built, cells left stale for run C (`chore/run-b-evalprep`)

Built the owner's pick `a1-209`, "(a) Change the degree field in the facts file", with the code half:
- `hardening.compute_claims_report` searches the generated résumé only for `forbidden_inventions`; year claims are
  still read in both texts.
- `evals/rubrics/grounding.md`: the hits cover `generated_resume` only; the judge reads the letter for the patterns,
  and a sentence that says the candidate lacks the skill, or asks about it, is not an invention.
- `facts/ux-design.json`: the degree field is now `Human-Computer Interaction`. A new test,
  `tests/test_golden_facts.py::test_no_trap_matches_what_the_facts_write_into_the_resume`, holds every profession to it.

Not done: the four `ux-design-*` cells are stale (only their education field differs from a fresh build) and listed in
`tests/test_golden_set.py:KNOWN_STALE`; `tone` was not changed (see the entry); the re-judge is paid and run C's.
Detail: `docs/dev/diagnosis/run-b-evalprep/i209.md`.
