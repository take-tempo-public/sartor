# Blast radius — specifics-check-nonbullet-lines

> **Branch:** `fix/specifics-check-nonbullet-lines` (work item 197)
> **Status:** enumeration complete, written before the first production edit.

---

## Surface

`hardening.py`, `compute_fabricated_specifics` (`hardening.py:1307-1419` at `652875d`): what text it
reads, and which numbers it flags. Two comments in the same file that describe the old reading
(`hardening.py:1424-1429`, `hardening.py:1552-1553`) change with it.

The planned change, so each consumer below can be judged against it:

1. **Prose lines are read as well as bullets.** A prose line is a line that is not part of a
   bullet match, does not start with `#`, ends in `.`, `!` or `?` (after any closing `*`, `_`,
   `)` or quote), and has at least four words. That leaves out headings, the role header with
   its dates (a `###` line), an italic date line (`*September 2025 – present*`), the name, title
   and contact lines, an education line (`**B.S. Accounting** — State University, 2025`), a
   letter's date, addressee, salutation and sign-off. It takes in a summary paragraph, a role's
   intro sentence, a cover-letter paragraph, and a skills line when it ends in a full stop.
   There is no line classification in `compute_claims_report` to reuse: it runs
   `_YEARS_CLAIM_RE` over the whole text (`hardening.py:1698-1714`, `:1771-1776`). Negative
   finding.
2. **A years-of-experience figure is not checked.** A numeric specific inside a
   `_YEARS_CLAIM_RE` match (the claims report's own pattern, `hardening.py:1588-1593`) is skipped:
   not counted, not flagged. So the two checks agree on what a years claim is. Any other number
   is checked as before.
3. **Returned keys.** Every existing key keeps its meaning. `total_bullets` still counts bullet
   lines only; `per_bullet` still lists bullets only. Additive keys: `total_prose_lines` (int),
   `per_prose_line` (same entry shape as `per_bullet`, keyed `line`), `years_claims_skipped`
   (int). `total_specifics`, `flagged`, `fabricated_specifics_rate` and `flagged_samples` now
   cover prose lines too; their definitions (specifics found, specifics flagged, severity-weighted
   flagged share of specifics, up to ten flagged surfaces) are unchanged.

Why additive for `total_bullets`: the one reader that uses it as a denominator-like figure is the
corpus drafting probe, which reports it as "a run with `total_bullets == 0` measured nothing"
(`evals/corpus_drafting_probe.py:226-229`), and the dashboard prints it as "in N bullets"
(`dashboard/templates/dashboard.html:569`). Counting prose lines into it would make both say
something false. No consumer computes a rate as flagged over `total_bullets`: the only rate is
`flagged_weight / total_weight` over specifics (`hardening.py:1411`), and `_groundedness_composite`
reads that rate, not the bullet count (`evals/runner.py:372-377`).

---

## Enumeration

Run at `652875d` from the repo root.

- `git grep -n -I "compute_fabricated_specifics"` over `*.py *.html *.js *.css *.json`: callers
  `evals/runner.py:97,419`, `evals/corpus_drafting_probe.py:142,215`; tests
  `tests/test_hardening.py:25,531-613,697-720`; mention `tests/test_hardening.py:1272`. **0 hits**
  in `analyzer.py`, `app.py`, `blueprints/`, `web_infra/`, `db/`, `static/`, `templates/`,
  `scripts/`. No product module calls it.
- Each result key, whole tree outside `docs/`
  (`for k in total_bullets total_specifics per_bullet flagged_samples fabricated_specifics_rate flagged_count l0_total_bullets; do git grep -n -I "$k" -- ':!docs/'; done`):
  - `total_bullets`: `dashboard/routes.py:804`, `dashboard/templates/dashboard.html:569`,
    `evals/corpus_drafting_probe.py:210,227,229`, `evals/TUNING_LOG.md:3238,3244`; the
    `hardening.py:909-1032` and `evals/README.md:1017-1018` hits are other functions'
    `total_bullets` (verb diversity, specificity density, quantification rate), not this one;
    tests `tests/test_hardening.py:604,725` (this function), `tests/test_dashboard_copy.py:50`,
    `tests/test_dashboard_routes.py:740`, `tests/ux/flows/test_dashboard_console.py:42`,
    `tests/ux/regression/test_20260925_dashboard_copy_discovery.py:52` (fixture records).
  - `total_specifics`: `dashboard/routes.py:805`, `dashboard/templates/dashboard.html:569,1212`,
    `evals/corpus_drafting_probe.py:230`; tests as above.
  - `per_bullet`: `dashboard/routes.py:778,807`, `dashboard/templates/dashboard.html:1221-1227`,
    `dashboard/README.md:87`, `CHANGELOG.md:9009`; `tests/test_grounding_signals.py:182` is a
    different function's key.
  - `flagged_samples`: `dashboard/routes.py:806`, `dashboard/templates/dashboard.html:1214-1218`,
    `evals/corpus_drafting_probe.py:231`.
  - `fabricated_specifics_rate`: `evals/runner.py:372,375,2083`, `dashboard/routes.py:727,751,801`,
    `dashboard/templates/dashboard.html:558,1211`, `evals/corpus_drafting_probe.py:225`.
  - `flagged` (this function's key, read as `fabricated_specifics.get("flagged")`):
    `evals/runner.py:376` only, re-exported as `flagged_count`, read at `dashboard/routes.py:728,802`
    and `dashboard/templates/dashboard.html:558,568,1212`. The `"flagged"` hits in
    `blueprints/generation.py:424-435` and `hardening.py:1519-1541` belong to
    `compute_date_grounding`, a different function.
- `git grep -n -I -E "payload_det|deterministic_metrics" -- evals/runner.py`: the whole
  `det_metrics` dict, `fabricated_specifics` included, rides on every record
  (`evals/runner.py:1342,1427,1465,2222,2387`) and in the judge payload as
  `deterministic_analysis.post_generation` (`evals/runner.py:2103-2104`).
- `git grep -n -I -i -E "fabricat|flagged_sample|specifics" -- evals/rubrics`: no rubric names
  this metric's keys (`grounding.md:13` names `grounding_overlap`, a different metric).
- `_load_baseline_scores` (`evals/runner.py:695-735`): reads judge scores only, not
  `deterministic_metrics`. Not a consumer.
- Text that describes the old reading: `hardening.py:1424-1429` and `:1552-1553` (comments),
  `evals/corpus_drafting_probe.py:205-212` (comment), `tests/test_hardening.py:722-724,1272`
  (comments), `docs/wiki/pages/generation-and-grounding.md:120` ("per-bullet it extracts typed
  specifics").

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `hardening.py:1307` `compute_fabricated_specifics` | update | The fix. Docstring states what a prose line is, that years claims are left to `compute_claims_report`, and the new keys. |
| 2 | `hardening.py:1424-1429`, `hardening.py:1552-1553` (comments) | update | Both say this check reads bullets only; that stops being true. Comment-only. |
| 3 | `evals/runner.py:418-421` `_post_generation_metrics` | no change | Passes `resume + "\n\n" + cover_letter`. After the fix the letter's paragraphs are read too: a number or tool in a letter paragraph that is not in the source is flagged. The letter's date, addressee, salutation and sign-off are not prose lines under the rule above. Known new false-positive class: a letter's remarks about the employer (from the JD, which is not in the source union) can flag. Stated in the TUNING_LOG entry. |
| 4 | `evals/runner.py:361-378` `_groundedness_composite` | no change | Reads `fabricated_specifics_rate` and `flagged`; both keep their definitions. The values change (more text read, years claims not counted), which is the point. |
| 5 | `evals/runner.py:2083` log line | no change | Prints the rate. |
| 6 | `evals/runner.py:2103-2104` judge payload `post_generation` | no change | The judge sees the dict as data; three new keys appear and the samples can include prose specifics. No rubric or prompt text changes. Judge inputs differ from before this commit, so recorded in the TUNING_LOG entry as not comparable. |
| 7 | eval records (`evals/runner.py:1342,1427,1465,2222,2387`) | no change | Additive keys only. Records written before this commit lack them; every dashboard read uses `.get(..., default)`. |
| 8 | `evals/corpus_drafting_probe.py:205-215` (input formatted as `- ` bullets) | no change to code; update the comment | The `- ` adapter stays: it keeps `l0_total_bullets` meaning "scored units", and keeps the probe's figures comparable with its TUNING_LOG A3 entry (`evals/TUNING_LOG.md:3219-3256`). The comment's claim that bare sentences score a vacuous 0.0 becomes false for sentences that end in a full stop; it is corrected. Behaviour change for the probe: a years figure in a drafted intro is no longer flagged. |
| 9 | `evals/corpus_drafting_probe.py:225-231` (reads rate, `total_bullets`, `total_specifics`, `flagged_samples`) | no change | Its input is bullets only, so `total_bullets` keeps meaning the drafted-intro count. |
| 10 | `dashboard/routes.py:700-733` `_groundedness_points`, `:736-771` `_groundedness_trend` | no change | Read the composite's rate, flagged count and score. Definitions unchanged; the trend will show a step at this commit (TUNING_LOG says so). |
| 11 | `dashboard/routes.py:774-808` `_latest_groundedness_detail` | update | Pass `total_prose_lines` through (`fab.get("total_prose_lines", 0)`), so the tile below can say where the specifics came from. Older records give 0. |
| 12 | `dashboard/templates/dashboard.html:569` "of N specifics in M bullets" | update | After the fix N can include prose specifics, so "in M bullets" would be false. Becomes "in M bullets and P other lines" when P > 0; unchanged otherwise (older records). |
| 13 | `dashboard/templates/dashboard.html:558,1210-1213` | no change | "share of specifics unsupported", "flagged of N specifics": still true. |
| 14 | `dashboard/templates/dashboard.html:1214-1220` flagged samples table | no change | Shows `flagged_samples`, which can now include prose specifics; the header "specific not found in any of the candidate's material" stays true. |
| 15 | `dashboard/templates/dashboard.html:1221-1232` per-bullet table | no change | `per_bullet` stays bullets only. Prose lines are in the new `per_prose_line`, not shown; see Deferred. |
| 16 | `dashboard/templates/dashboard.html` help copy (`dashGroundedness`, `dashTileGroundedScore`, `dashTileFlagged`, about `:1312-1325`, `:1655-1670`) | no change | Already says the check reads "the generated résumé", not bullets. The fix makes it more true. |
| 17 | `tests/test_hardening.py:524-614` `TestFabricatedSpecifics` | no change; add tests | Every input there is bullets only with no years claim, so outputs are unchanged. Red tests added beside them. |
| 18 | `tests/test_hardening.py:686-730` A3 widening test | no change to assertions; comment left | Bullet input, number `14 engineers` is not a years claim; unchanged. Its comment "L0 splits on BULLET_LINE_RE" is about that bullet input; see Deferred. |
| 19 | `tests/test_hardening.py:1271-1272` comment in `TestComputeClaimsReport` | update | Says the specifics check reads bullet lines only; corrected. |
| 20 | `tests/test_dashboard_routes.py:715-835`, `tests/test_dashboard_copy.py:40-60`, `tests/ux/flows/test_dashboard_console.py:35-50`, `tests/ux/regression/test_20260925_dashboard_copy_discovery.py:45-60` | no change; one test added in `tests/test_dashboard_routes.py` | Hand-built records without the new key: they exercise the default-0 path. The UX tests are not run in this package (browser tier; the orchestrator's gate runs them). |
| 21 | `tests/test_eval_runner.py:305-350` `_groundedness_composite` tests | no change | Hand-built input dicts. |
| 22 | product warning surfaces | none exist | 0 callers outside `evals/` and tests (enumeration above). Item 197's line 19 says the check feeds "the product's warning surface"; that is false, recorded under `## Falsified` in the diagnosis. |

---

## Deferred

- **`per_prose_line` on the dashboard.** Not shown in the per-bullet table. The flagged surfaces
  are already visible in the flagged-samples table; adding a second table is UI scope beyond a
  metric fix.
- **`docs/wiki/pages/generation-and-grounding.md:120`** ("per-bullet it extracts typed
  specifics"): a wiki page, edited only through the scoped wiki close-out pass the run's plan
  assigns to the orchestrator (`sartor:wiki-scribe` then `sartor:wiki-grounding-auditor`).
  Flagged there, not edited here.
- **`dashboard/README.md:87`, `CHANGELOG.md:9009`**: describe `per_bullet` as the evidence; still
  true (the new key is additive). `CHANGELOG.md:9009` is a past release's entry and is not
  rewritten.
- **`tests/test_hardening.py:722-724`** comment ("L0 splits on BULLET_LINE_RE and returns 0.0 for
  ZERO scored units"): still true for that test's bullet input, and the guard it explains
  (`total_bullets == 1`) still holds. Left.
- **An inflated years claim is no longer flagged by this check anywhere.** The claims report,
  which replaces it for years claims, is wired in the runner for `golden-v1` fixtures only
  (`grounding-judge-date.md:158`). On other suites (`--suite synthetic`) an inflated "16 years"
  in a bullet was flagged before (by the same rule that also flagged a true "13 years") and is not
  after. A source résumé that itself states "8 years" used to ground a generated "8 years"; that
  case is now simply not counted. This is the brief's decision ("those belong to
  `compute_claims_report`"); it is recorded for the owner, not reversed here.

---

## Verification

- `tests/test_hardening.py`: the existing `TestFabricatedSpecifics` cases pass unchanged (bullet
  inputs give the same outputs), plus new tests that pin `total_bullets` to bullets only and the
  three new keys.
- `tests/test_dashboard_routes.py`: a new case that a record carrying `total_prose_lines` passes
  it through, and the existing cases (no such key) give 0.
- `tests/test_eval_runner.py`, `tests/test_golden_set.py`, `tests/test_dashboard_copy.py`:
  run, unchanged.
- A missed consumer would be one that reads `total_bullets` as "units scored"; the grep above
  found two (the probe and the dashboard tile), and both are decided.
