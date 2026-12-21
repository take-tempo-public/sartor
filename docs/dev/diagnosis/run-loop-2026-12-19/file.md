# Run loop-2026-12-19, unit file

Branch `chore/run-loop-2026-12-19`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-19.md`.

The owner's pick, quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md` (line 245): `a1-b-file` "File
them in run A". The lines are `docs/dev/handoffs/run-loop-2026-12-18.md` part 1 lines 20, 22, 26, 27, 46, 61 and 68.
Each line's run is the program doc's table "The handoff lines" (lines 155-196): 20 and 22 run L, 26 and 27 run D, 46
run A, 61 run M (`a1-licence`), 68 run E.

## Facts observed (written as found, at `ddb7e65a`)

The brief says the handoff lines were not re-read when it was written, so each was checked before filing.

- **Line 20 (vulnerability notice, Dependabot PRs).** `gh pr list --state open --author app/dependabot --limit 100`:
  **20** open. `gh api repos/{owner}/{repo}/dependabot/alerts?state=open --paginate`, by
  `security_advisory.severity`: **6 critical, 15 high, 14 medium, 9 low (44 open)**. The line said 44 and 19 PRs;
  the alert count matches, the PRs are one more. Which packages and manifests they sit in was not read.
- **Line 22 (PR #264's CodeQL failure).** `gh pr view 264`: `MERGED` 2026-12-14T01:35:24Z, every check `SUCCESS`
  except `CodeQL` `FAILURE` (smoke eval `SKIPPED`). Check run `151230252899`: title "6 new alerts including 2
  errors", summary "2 errors / 4 notes". Its annotations:
  - `failure tests/test_education_import_trace.py:226` An assert statement has a side-effect
  - `failure tests/test_education_review_state.py:185` An assert statement has a side-effect
  - `notice db/migrations/versions/0017_education_review_state.py:35` to `:38` Unused global variable (four)

  Whether these alerts are still open on `main`, and whether the two asserts' side effects matter, was not read.
- **Line 26 (pending and retired skills reach the prompt).** Holds. `db/build_context.py:104-109`: `select(Skill).where(Skill.candidate_id == candidate.id).order_by(Skill.name)`,
  no lifecycle filter, beside `Experience.is_active == 1` (`:100`) and item 105's accepted-only education query
  (`:120-122`). `Skill` has both `is_active` and `is_pending_review` (`db/models.py:559-560`). Not run: a test that
  seeds a pending or retired skill and reads the prompt.
- **Line 27 (the Edit drawer has no help bubble).** Holds. `#editDrawer` (`templates/index.html:1272`) has class
  `settings-drawer`, which `_initHelp` (`static/app.js:2790-2799`) accepts, but `_HELP_REGISTRY` (`:2560`) has a
  `settingsDrawer` entry (`:2710`) and none for `editDrawer`. Item 138 (closed) says so at `0138:47` ("the edit drawer
  (`#editDrawer`) has the same shape and no help; nobody asked for it"). Not seen in a browser.
- **Line 46 (`work_items check` and a user-owned close).** Holds. `scripts/work_items.py:312-323`: the closure bar
  asks for `verified_by` or `closure_exception` and does not read `decision_owner`. Unit `tools1` builds the check.
- **Line 61 (DDaT ladders, the OGL text, the O\*NET possessive).** The unread half holds as far as the repo records:
  `docs/dev/eval-redesign-design.md:617` and `:731` still say only the software-developer ladder was read and the OGL
  v3.0 text was not. `git grep -F "NET's"` finds the possessive in live, non-record files:
  `docs/dev/eval-redesign-design.md:504`, `:538`, `:733`; `docs/dev/work/items/0183-eval-dataset-v1.md:40`;
  `evals/golden/golden-v1/manifest.json:1641` (a golden manifest's `evidence` string). Every other hit is a
  handoff (a record). **Not found:** the source of the rule itself (that the O\*NET name may not be used in the
  possessive); the line states it and I did not trace it to the licence text.
- **Line 68 (the arrival-draft race).** Holds on record, not reproduced. Item 140 (closed) declares it, 2026-10-17
  entry: "a real user who clicks Save and continue while an arrival draft is in flight hits the same lock, with a
  message saying they changed something they did not". The message is `static/app.js:7765`;
  `tests/test_composition_staleness.py:217` `TestDraftLandingAfterTheFreeze` pins today's behaviour. No open item
  holds it (`grep -il "arrival draft"` over the items: 140 only).
- **No duplicates.** Item searches for each line's words: line 26's words appear only in item 105's "Not done"
  (item 105, open, names it as not its own); line 22's run L is named on item 217 ("217 and PR #264's alerts") but 217 is
  the CodeQL policy, not these six alerts; the rest match only closed items quoted above.

## What was done

Seven items filed, ids allocated in filing order. Each quotes its handoff line and `a1-b-file`, records what was
re-read above, and names its run from the program doc's revised table ("The program as revised, 2026-12-18
(current)"). Every one carries `branches = ["chore/run-loop-2026-12-19"]` and an empty `## Updates` filing entry.

| Line | Item | Status | Owner | Run |
|---|---|---|---|---|
| 20 | 238, vulnerability notice and Dependabot PRs | watching | user | L |
| 22 | 239, PR #264's CodeQL alerts | watching | agent | L |
| 26 | 240, pending and retired skills reach the prompt | blocked | user | D1 |
| 27 | 241, the Edit drawer has no help bubble | blocked | user | D1 |
| 46 | 242, `work_items check` accepts a bare close of a user item | watching | agent | A1 (unit `tools1`) |
| 61 | 243, licence texts unread and the O\*NET possessive | watching | agent | M |
| 68 | 244, Save during an arrival draft locks Generate | blocked | agent | E |

Status per the brief: `blocked` (with `blocked_on` naming the run) for the three a user can hit, `watching` for the
rest. Owners, as each line implies: 238 the owner (Dependabot merges and the alert response are the owner's); 240 and
241 the owner (what reaches the prompt, and help copy, were the owner's on items 105 and 138); 244 the agent, since
`a1-race` "Reproduce and fix in run E" settled item 140's "the owner's call".

**Inferred, not read:** that `a1-skills` ("File and fix in run D") is line 26's card and `a1-race` is line 68's. The
program doc prints those picks but not the cards' questions; items 240 and 244 say so.

Two Updates entries from that handoff's part 3, no status change:

- **Item 237** (closed): motion's 40.7 s run, quoted from `run-loop-2026-12-18/motion.md:38-39`. Stays closed; reopen
  only on a second slow run.
- **Item 236** (open): i264's wider refusal (a PUT retire is a 400), quoted from `run-loop-2026-12-18/i264.md:28-32`,
  with what was read for the owner: the page never sends `is_active` (`static/app.js:5038`, `:5054`, `:5168`,
  `:5183`), and the certification PUT beside it still sets `is_active` (`career_assets.py:446-447`).

Item 239 also got the six lines read at `ddb7e65a`: the four migration notices are Alembic's module globals (a false
positive); `tests/test_education_review_state.py:185` makes its DELETE inside an `assert`; the
`test_education_import_trace.py:226` line has moved since #264, so that assert was not located.

`python -m scripts.work_items check`: first run refused two summaries over the 120-character cap (243, 244);
shortened, then `work_items: OK (244 files)`. `board --write`: `Open 9 / 10 ceiling | Blocked 17 | Deferred 13 |
Watching 43 | Epics 7 | Closed 146` (from Blocked 14, Watching 39: +3, +4).

Items written with the Write and Edit tools; two later text fixes in the items and this entry by a scratch Python
replace with asserts on the anchor. No code file, no gated surface touched.

## Gate

Free memory just before the fast gate: 3.13 GB (`scripts.gate._available_memory_gb`). The gate's result lines go in
the card, not here (this entry is committed before the gate).

## Stops and refusals

The item-87 witness paused the first Write once; re-run, as designed. No other refusal.

## Not seen

- Line 20: which packages the 44 alerts sit in, and which PRs would clear which.
- Line 22: whether the six alerts are still open on `main`.
- Line 26: no test seeding a pending or retired skill was run.
- Line 27: not seen in a browser; whether `#editDrawer` has a `.settings-drawer-header` not checked.
- Line 61: the source of the O\*NET possessive rule (the design doc says "follow its trademark rules" and quotes none).
- Line 68: not reproduced; the record is item 140's.
- The decisions page: not read, per the brief.
