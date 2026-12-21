```toml
schema = 1
id = 217
kind = "item"
title = "CodeQL findings never block a merge, and the open alerts are untracked"
status = "blocked"
decision_owner = "user"
blocked_on = "the owner's two answers"
branches = ["chore/board-picks-sweep"]
refs = [
  ".github/workflows/codeql.yml",
  "hardening.py",
  "web_infra/security.py",
  "docs/dev/work/items/0200-ci-gaps-found-in-the-release-readiness-review.md",
]
summary = "The required CodeQL checks pass when the scan completes; 311 open alerts on 2026-12-17, 48 high, none reviewed."
```

Split out of item 200 (point 2) on the owner's pick of 2026-12-13: "Split into three items".

**Observed 2026-12-08 on `main` at `14b3352` (item 200's observation, not re-checked today):**

- The required checks are the two `Analyze` jobs, which pass when the scan completes. The separate `CodeQL` result
  check failed on PR #214 ("48 new alerts including 10 high") and is advisory.
- Compared against `main`, that PR added 4 alerts, all `py/import-and-import-from` notes in
  `tests/test_eval_runner.py`.
- `main` had 276 open alerts, 48 of them high (46 after the PR). The high ones are mostly `py/path-injection` in
  `hardening.py` and `web_infra/security.py`, plus `py/bad-tag-filter` in two scripts. **They were not reviewed.**
- `codeql.yml` scans `tests/` too (no `paths-ignore`).

**For the owner:** do the high alerts get a triage branch before 1.1.0, and should a new high alert block a merge?
A memory note records that CodeQL loses track of the `_within` containment check, so some path-injection alerts
may be false; that is a reading to test in the triage, not a finding.

## Updates

### 2026-12-13 -- filed on `chore/board-picks-sweep`

Filed from item 200's point 2. Nothing built; the alert counts are five days old.

### 2026-12-16 -- the alert counts, re-read (`chore/close-run-loop-2026-12-16`)

The board-reduction run unit counted **311** open alerts, **48 high**, 38 medium and 225 with no security
severity (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:66`). The count above, from 2026-12-08, was 276
and 46. Not re-counted at this close-out. Status unchanged.

### 2026-12-17 -- blocked on the owner (run `loop-2026-12-18`, unit reclass)

Status `open` to `blocked`, `blocked_on = "the owner's two answers"`, from the report's row (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:66`). The owner's answer 8 in the sitting of 2026-12-17 (plan of run `loop-2026-12-18`): "The report's list (Rec.)".

Re-measured at run time: `gh api "repos/{owner}/{repo}/code-scanning/alerts?state=open&per_page=100" --paginate` returns **311** open alerts: **48 high**, 38 medium, 225 with no security severity, the same as the report's count of 2026-12-16. The summary now says 311 and 48.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-217` (round 1, "The owner's picks, 2026-12-18"): "Triage, then block new high" (rec.).
- **Run:** L ("217 and PR #264's alerts"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
