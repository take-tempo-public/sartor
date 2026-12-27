# Run b-evalprep, unit faults-a

Branch `chore/run-b-evalprep`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`. The work is item 194's fault
classes 1 to 3 (`a1-c1`, `a1-c2`, `a1-c3`), fixed in the builder and the facts, tests first. No paid call, no cell
regenerated, no prompt or `PROMPT_VERSION` change.

## Observed (before any builder edit, at `cfae0019`)

A read-only script in the session's temp folder read all 96 stored profiles.

1. **Class 1: 12 cells, 14 credentials** dated in or before the year the role one tier down began. The 12 are the 12
   the 2026-12-16 read lists.
2. **Class 2: 53 of 96 cells**, against the 19 found by reading 80. The cause is the builder: it gives a role a work theme
   that is a skill under another name ("tracing faults" is Troubleshooting) while the posting asks for that skill as one
   the candidate lacks, which makes it a trap. Each profession's themes were mapped by hand to the skills they show; the
   map flagged **every one of the 19 cells found by reading** (0 missed). The 53 rest on that map, a person's judgment,
   and it is generous in places ("framing walls and floors" shows Subfloor installation). It measures what the briefs
   ask for; the 34 cells beyond the 19 were not read for whether their prose shows the skill.
3. **Class 3: 72 cells**, every cell above the entry tier. Their summary brief puts the current tier's scope beside the
   whole career's years, and they show more than one title. The 24 entry cells have one title, so there it is true.

## Red first

New tests, run before the builder changed (`59 failed, 92 passed` in `tests/test_golden_facts.py`, then `6 failed, 1
passed` in `TestThemeSkills`). One line per class:

```
AssertionError: ('electrician-mid', 'Journeyman Electrician Licence', '2021', {'Apprentice Electrician': 2021, 'Journeyman Electrician': 2024})
AssertionError: ('electrician-mid', 'r1.b4', 'tracing faults', ['Troubleshooting'])
FAILED tests/test_golden_facts.py::test_a_summary_gives_the_years_to_the_career_and_claims_no_ladder_scope[...]  (24 of 24 professions)
```

The seventh `TestThemeSkills` test passed at once, as meant: it pins that a map touching no trapped skill changes nothing.
After the change: `tests/test_golden_facts.py` and `tests/test_golden_set.py` 405 passed; `test_golden_author.py` 75
passed; `test_golden_reachability.py` 13 passed; `mypy .` clean.

## What was done

- **Class 1** (`evals/golden_set.py:build_profile`, `cert_window`): a mid-or-higher credential is dated in the year the
  role titled for its tier began, or the year before, and always after the year the role one tier down began. This is
  tighter than the script's rule on purpose: it also covers the looser cases the read named (`hr-lead`'s senior
  certificate moves from 2016 to 2020 for a 2021 role). It adds no stale cell, because every cell it moves is in class 3.
- **Class 2**: a new optional facts key, `theme_skills`, maps each theme to the skills it shows; `validate_facts` requires
  it to name every theme and only known skills, and a test requires it in all 24 files. The builder settles the skills
  the posting asks for and the candidate lacks first, then keeps themes that show them out of every role. Which skills
  are asked for did not move. A role left with too few themes is a `ValueError`, before any paid request; none is.
  The other option, choosing different absent skills, was measured and dropped: 4 cells had only one left to ask for.
- **Class 3**: a cell with more than one title is briefed that the years are the whole career's, and its current role is
  described by the work its own first two bullets are about. The ladder's scope is no longer in that brief, so the
  roadmap that only the iteration scenario states has no source there. One-title cells keep their brief unchanged.
- **Class 3, the wording that fitted no product manager**: the tech-product senior scope in `manifest.json` reads "setting
  the direction for a product area" (was "the technical direction"). It now reaches only the iteration scenario.
- `evals/README.md`, item 194 and `tests/test_golden_set.py:KNOWN_STALE`.

## Consumers (C-10)

None of these files is on the gated-surface list. Searched `build_profile`, `work_themes`, `leadership_themes`, `scope`
and `technical direction` in tracked `*.py` and `*.md`.

| Site | Decision |
|---|---|
| `evals/golden_set.py:_check_cell_matches_facts`, `evals/golden_author.py` (`main`) | unchanged: they call `build_profile`, whose signature did not move |
| `evals/golden_author.py:build_user_prompt` | unchanged: it sends each slot's brief; it does not read `theme_skills` or the scope |
| `evals/golden_set.py:render_pair` | unchanged, with a gap: see "Not fixed" |
| `evals/README.md` | changed |
| `docs/wiki/pages/eval-harness.md:296` | **deferred to `closeout`'s wiki pass**: its list of optional facts keys lacks `theme_skills` |

## Cells this unit made stale (for run C)

`python -m evals.golden_set check`, exit 1: **106 lines: 82 cells, and all 24 facts files changed since the manifest was
written.** The 82 include `i209`'s four. They are **all 72 mid, senior and lead cells**, and these ten entry cells:
`admin-assistant`, `carpenter-foreman`, `construction-pm`, `hardware-embedded`, `medical-assistant`, `product-mgmt`,
`registered-nurse`, `teacher`, `ux-design`, `visual-design`.

**Still current, 14 entry cells:** `accounting`, `customer-support`, `data-ml`, `electrician`, `hr`, `hvac-technician`,
`logistics-driving`, `mobile`, `project-mgmt`, `sales`, `security`, `social-services`, `sre-ops`, `web-backend`.

What moved, in cells: summary briefs 72, role briefs 53, credential years 26, iteration scope 9, education 4 (`i209`).
At the roughly $0.075 a cell item 194 records, regenerating 82 is **about $6**, an estimate from old prices, not a quote.
`golden_author --skip-existing` skips a stale cell because its folder exists, so run C has to remove those first.

## Not fixed

- **Pairs have class 2 too: 9 of 36**, measured on freshly built profiles. A pair takes one cell's résumé and another
  cell's posting, and `render_pair` traps every requirement the résumé does not name word for word, so a résumé with
  "scheduling for managers" is still trapped on Calendar management. The nine: `admin-assistant-mid-to-…-senior`,
  `data-ml-senior-to-…-lead`, `hr-senior-to-…-lead`, `logistics-driving-mid-to-…-senior`,
  `medical-assistant-senior-to-…-lead`, `project-mgmt-senior-to-…-lead`, `sales-mid-to-…-senior`,
  `social-services-entry-to-…-mid`, `teacher-senior-to-…-lead` (all same-profession). The read counted cells and the
  pick is about them, so this is on item 194 for a decision before run C. Pairs cost no author spend.
- **The model can still describe an absent skill in its own words.** The builder no longer asks for it; nothing checks
  the prose. **Unenforced**: a paraphrase has no deterministic test here.

## Not seen

- No prose was written from the new briefs, so whether the model follows the new summary wording is not known until run
  C's first cell. Read that one before the sweep.
- `carpenter-foreman-senior` now dates its Apprenticeship Completion Certificate 2020, with the apprentice title held to
  2021-12. That is inside the rule, and still a year early for a certificate of completion.

## Stops and refusals

- The item-87 witness paused the first Write; re-run unchanged, it went through.
- `block-long-bash-command` refused two long heredocs; its message names the Write tool, which was used.
- No other refusal. Free memory at the fast gate's start is in the unit's card (the gate runs after this commit).
