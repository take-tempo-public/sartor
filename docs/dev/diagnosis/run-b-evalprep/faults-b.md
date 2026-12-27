# Run b-evalprep, unit faults-b

Branch `chore/run-b-evalprep`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`. The work is item 194's fault
classes 4 to 6 (`a1-c4`, `a1-c5`, `a1-c6`), fixed in the builder and the facts, tests first. No paid call, no cell
regenerated, no prompt or `PROMPT_VERSION` change.

**For the owner: all 96 cells are now stale** (82 after `faults-a`). Regenerating them is about $7.20 at the roughly
$0.075 a cell item 194 records, an estimate from old prices, against the picked cap of $12 (`a1-cap-regen`).

## Observed (stored prose, before any builder edit, at `d056438a`)

1. **Class 4 is the enterprise voice, not five cells.** That voice asked the opening paragraph for "a short minimum list
   and a shorter preferred list", though the needs list is a separate section. Holding every stored posting to the new
   check: **36 opening paragraphs state requirements, 34 of the 34 enterprise postings** and 2 of the 22 health ones.
   19 enterprise needs lists add a preference their brief did not give, and in **9 they mark a skill the brief requires as
   preferred**: `customer-support-mid`, `customer-support-lead`, `electrician-senior`, `hardware-embedded-entry`,
   `hardware-embedded-senior`, `product-mgmt-mid`, `sales-senior`, `sales-lead`, `visual-design-senior`. The read
   counted five contradictions; the 36 are postings that state requirements twice, not 36 contradictions.
2. **`construction-pm-lead`** ("on site, not behind a desk", then "hybrid"): the small-business voice says "with the work
   on site" whatever the industry's location is.
3. **Class 5:** the heading is fixed per setting, so 22 health postings carry "Licensure".
4. **Class 6, what the builder causes:** figures are drawn independently, so most cells above the entry tier repeat one;
   each role's themes were walked from its own pool, so work repeated while other work was unused; an intro could take
   the theme of its own role's bullet; entry roles drew results up to 55 percent.

## Red first

`124 failed, 421 passed` in `tests/test_golden_facts.py` and `tests/test_golden_set.py` before the builder changed (33 of
those only because the new constant or the new check did not exist yet). Failure lines:

```
AssertionError: A 'Licensure and qualifications' heading and four to six bullet lines. Require Docker, GitHub, Jenkins, ...
AssertionError: ('logistics-driving-entry', [20, 20])
AssertionError: ('accounting-mid', {'degree': 'B.S.', 'field': 'Accounting', ..., 'year': '2022', ...})
AttributeError: module 'evals.golden_set' has no attribute 'JD_NO_REQUIREMENTS'
```

After: 277, 269, 75 and 13 passed in the four golden test files; `mypy .` clean.

## What was done (`evals/golden_set.py`)

- **Class 4.** Requirements are said once. Every opening paragraph's brief says to state none, and every needs brief says
  what may be marked preferred: the one credential above the tier, or nothing. "Minimum and preferred qualifications"
  heads the list only when something is preferred. "Work on site" is said only where the location is on site. A new
  check, `check_jd_requirement_status`, runs in `check_prose`, so a paid reply that breaks the rule is rejected and
  rewritten.
- **Class 5.** "Licensure and qualifications" only where the career holds or is asked for a licence; otherwise
  "Qualifications". Fresh briefs: 7 health postings keep it, 15 lose it.
- **Class 6**, the faults with a cause in the builder or the facts:

| Fault read | Fix |
|---|---|
| Repeated bullets and figures (`product-mgmt-lead`, `carpenter-foreman-lead`, `sre-ops-lead`) | each figure once in a cell; a theme repeats only when the role has no less-used one, never with the same skill; an intro takes work its role's bullets do not |
| A first-year apprentice's 55 percent (`carpenter-foreman-entry`) | an entry-tier role's results are 10 to 30 percent |
| "Completed an Apprenticeship Certificate" while an apprentice | the school credential in the carpenter and electrician facts is "Certificate" |
| Trailer coupling before the licence (`logistics-driving-senior`, and the entry posting) | optional skill key `level`: not listed, shown in a role or asked for below that tier |
| Python libraries with Python trapped (`data-ml-senior`) | optional skill key `requires`: the skill it rests on comes with it |
| An apprentice posting that prefers the journeyman licence (`electrician-entry`) | not asked of an apprentice (electrician, carpenter, HVAC); still a trap |
| Degree dated the year a January job began (`registered-nurse-mid`, `project-mgmt-entry`) | a career that starts before May has the degree the year before |

## Decisions that are mine

- **The new check holds a slot only when the slot's own brief states the rule.** Applied to all stored prose it marked 36
  cells unsound, and `check_pairs` refuses to compare a pair built on one, so pair checking would have been off until
  run C. Every fresh brief states the rule, so nothing run C writes escapes it.
- **The class 4 sentence is in all five settings, not only the two with the fault.** The other fixes had already reached
  most of the 14 cells `faults-a` left current; one rule for every posting cost the last few, at about $0.08 each.

## Consumers (C-10)

None of these files is on the gated-surface list. Searched `_JD_VOICE`, `Licensure`, `build_profile`, `prefer` and
`theme-order` in `evals`, `tests`, `docs/wiki` and `evals/README.md`.

| Site | Decision |
|---|---|
| `evals/golden_set.py:check_jd_credential_status`, `_certification_problems` | unchanged: both read the credential phrases, whose wording did not move |
| `evals/golden_author.py` | unchanged: it sends each slot's brief, and gets the new check through `check_prose` |
| `evals/golden_set.py:render_pair` | unchanged: reads the stored cell |
| `evals/README.md` | changed |
| `docs/wiki/pages/eval-harness.md` | **deferred to `closeout`'s wiki pass**: its facts keys lack a skill's `level` and `requires` |

## Cells this unit made stale (for run C)

`python -m evals.golden_set check`, exit 1: **120 lines: all 96 cells, and all 24 facts files changed since the manifest
was written.** New here are the 14 entry cells `faults-a` listed as current. `tests/test_golden_set.py:KNOWN_STALE` lists
all of them; `_CURRENT_CELLS` is gone.

## Not fixed: for run C to read after regeneration

- **A skill forced onto work it does not fit.** The builder pairs a bullet's theme and skill by hash, and that is the
  cause of `admin-assistant-lead` r1.b1 (purchase ordering on follow-up actions), `hr-mid` r1.b1 (policies published
  through applicant tracking), `medical-assistant-lead` r1.b1 and `sales-mid` r2.b1 (an SDR raising upsell revenue).
  Those bullets will be rewritten, but **the cause remains, so new ones can appear**. Which skill fits which work is a
  judgment over 24 professions that no record holds, so it was not guessed here.
- `faults-a`'s open owner decision on the 9 pairs stands. The skills of some `data-ml` and `logistics-driving` cells
  moved here, and the 9 were not measured again.

## Not seen

- No prose was written from the new briefs. Whether the model obeys them, and how often the new check costs a second
  request, is not known until run C's first cells. Read an enterprise one first.
- The check is a word list. It misses "ideally", "a plus" and "must have", and it does not read the duties section.

## Stops and refusals

- The item-87 witness paused the first Write; re-run unchanged, it went through.
- `block-doubled-backslash` and `block-long-bash-command` refused one long heredoc; the Write tool was used, as they say.
- No other refusal. Free memory at the fast gate's start is in the unit's card (the gate runs after this commit).
