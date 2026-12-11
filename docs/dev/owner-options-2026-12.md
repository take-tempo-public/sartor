# Owner options — board reduction, item 201, and what the calibration run raised (2026-12-10)

> **Purpose:** set out the choices the owner asked to see before deciding: how to bring the open board
> down, what shape a repair for item 201 could take, and the new questions the golden-v1 calibration
> run raised. Each option has its gain, its risk, how it was checked and a recommendation.
> **Audience:** `dev` — the owner, and the next session that carries out whatever is picked.
> **Authoritative for:** nothing. **Nothing here is decided and nothing was built.** The work items
> stay the home of each question; this page is a reading aid and can be deleted once the picks are
> recorded on the items.

Facts about the items were gathered by a read-only agent from the item files and
`scripts/work_items.py` at `aa35a3f9`; where a fact was not checked it says so. Run figures are from
[`diagnosis/eval-calibration-run.md`](diagnosis/eval-calibration-run.md).

---

## 1. The board: Open 27 against a ceiling of 10

The 27 counts every file with `status = "open"`: 22 top-level items, 2 children of epic 180 (137, 194)
and 3 epics (19, 36, 180). The five moves below would take it to about 23 at best. **Reaching 10 needs
a reduction sprint or a different ceiling; neither is proposed here.**

What the script requires: `closed` needs a `resolution` and either a `verified_by` artifact or a
`closure_exception` naming the owner; `deferred` and `blocked` need a `blocked_on`; `watching` needs
nothing extra; a closed epic needs every child closed.

### Item 140 (handles in model output)

The extraction-pass leak is measured gone: 0 of 132 first replies rejected in the calibration run.
Still true: `q1`-style handles in `clarify.reasoning` in 40 of 132 cells; a handle in a `recommend`
rationale on 15 of 132 first replies (one cell shipped them after the retry also leaked); the original
cover-letter carrier never reproduced (0 of 132 letters carried a handle).

| Option | Gain | Risk |
|---|---|---|
| A. Leave open | No bookkeeping | An item whose title is mostly fixed stays on the board |
| B. Close by `closure_exception`, file one narrow item for `clarify.reasoning` and `recommend` rationales | The board says what is true; the remaining work gets a title that matches it | Open count does not fall (one closes, one opens) |
| C. Move to `watching` | Open falls by one | The two measured leaks are live in every run, which is not what watching means |

**Recommendation: B.** Checked by: the run's `leaked_handles` records and `rejection` rows.

### Item 25 (threaded server; already `deferred`, so not in the 27)

Its premise was falsified on 2026-10-18: Flask's `run()` is threaded by default. The board summary and
`docs/dev/RELEASE_ARC.md:1471-1474` still state the false premise. The freeze it reported was never
observed.

| Option | Gain | Risk |
|---|---|---|
| A. Close, citing the concurrency test as `verified_by`, and correct the two stale texts | A false statement leaves the board and the arc | The unexplained freeze loses its only home unless the resolution says so |
| B. Keep deferred | None | The board keeps repeating a falsified claim |

**Recommendation: A.** Not checked: that `tests/test_production_server_concurrency.py` exists (named in
the item, not listed).

### Item 129 (personal framing in two frozen records)

Two lines still match: `docs/dev/archive/app-blueprints-design.md:41` and
`docs/dev/perf/R1_PHASE2_RESULTS.md:3`, both the phrase "portfolio-grade".

| Option | Gain | Risk |
|---|---|---|
| A. Edit the two phrases, no wider sweep | The owner's direction holds everywhere outside handoffs and the ledger | A frozen record is edited once, which is a precedent |
| B. Leave them, close by `closure_exception` | Record-freezing stays absolute | The framing the owner asked to remove stays in two files |
| C. Sweep handoffs and the ledger too | Complete | Rewrites provenance-stamped files; fingerprints would no longer match |

**Recommendation: A.** C is the one to avoid. Checked by: `git grep` for the two terms at `aa35a3f9`.

### Item 133 (no way to delete a candidate profile)

No route, UI or script removes a user (checked: the route list in `blueprints/users.py`).

| Option | Gain | Risk |
|---|---|---|
| A. Defer past 1.1.0 with a `blocked_on` | Open falls by one; the user docs already state the gap | Users cannot remove their data from inside the app at launch |
| B. A manual script, dry-run by default | A supported way to delete exists | Destructive code touching four data locations; needs its own design and tests |
| C. Route and UI | The complete feature | The largest change; a destructive action in the UI before 1.1.0 |

**Recommendation: A for 1.1.0, B as the first step after it.** This is a product call.

### Epic 19 (UX-suite flakes)

It cannot close: children 30 and 57 are `watching`, and item 30 has no falsifiable `verified_by`. Its
summary still ends "CLOSED." while its status is open. Item 10 (the 1.1.0 cut) lists 19 in
`depends_on`.

| Option | Gain | Risk |
|---|---|---|
| A. Leave open, correct the summary | Honest | Stays in the count; the cut stays tied to it |
| B. Set the epic to `watching` like its two live children, correct the summary | Open falls by one; the status matches the owner's 2026-10-15 "stop at Phase A" | **Not checked: whether item 10's `depends_on` accepts a watching dependency** |
| C. A `fix/*` branch for item 30 | The only path to a real closure | A campaign at 3.3% per attempt; the owner already chose to stop |

**Recommendation: B, after checking what `depends_on` requires.**

## 2. Item 201: a one-time repair for candidate rows that went stale before item 130

A Settings save now copies six fields to the row the AI reads. A row that was stale before that fix
stays stale until Settings is saved again. How many such rows exist was never measured. The item names
no repair option; these are new.

| Option | Gain | Risk |
|---|---|---|
| A. Nothing; rows heal on the next Settings save | No code | The AI reads old Notes and contact fields until then, silently |
| B. A manual script, dry-run by default, that reads each config file and calls `sync_candidate_profile` | Follows `scripts/backfill_application_titles.py`; the dry run measures the problem first; reuses the tested function | It overwrites and clears: a row value that differs from config for any other reason is lost. The dossier says Settings is the only writer; not re-verified |
| C. A data migration | Runs once, automatically | A poor fit: the source of truth is the config files, which a migration has no path to (inferred from reading, not tested) |
| D. Sync when a profile is loaded and its row differs from its config | No manual step, heals every machine | New behaviour on a hot path; a write on read |

**Recommendation: B, and run its dry run before deciding whether anything more is needed.** If the dry
run shows no stale row on the owner's machine, close on A.

## 3. Raised by the calibration run

### The banned-phrase search punishes an honest gap statement

Grounding averages 2.50 over the 75 cells with a hit and 4.77 over the 57 without. 111 of 115 hits are
in the cover letter; most of those read are the letter saying it lacks the skill, or asking the
employer about it. The 4 résumé hits are `Interaction Design` matching the candidate's own degree.

| Option | Gain | Risk |
|---|---|---|
| A. Leave it | The owner's item 195 pick stands; scores stay comparable with this run | Grounding keeps measuring "names a gap" more than "invents" |
| B. Code searches the résumé only; the rubric tells the judge a stated gap in the letter is not an invention | Removes the main false positive; a real claim in the letter is still the judge's to catch | The letter loses its deterministic check; a rubric change moves every grounding score |
| C. Code skips sentences with a negation | Keeps the letter check | A word list decides meaning; it missed about a third of the gap statements read here |
| D. Correct the `Interaction Design` entries in the golden cells | Removes 4 certain false positives | A golden cell edit: the owner's alone, and it changes fixture hashes |

**Recommendation: B and D together, then re-judge the kept texts to see the new split.** `tone` has
the sister problem (it marks "I haven't yet" as hedging); decide both at once.

### `recommend_summary` returns invalid JSON on 31 of 132 first replies

Every retry succeeded, so the cost is a retry on about a quarter of runs. The call log keeps no reply
text, so the cause is unread.

**Recommendation: file an item and run a small first-reply probe that keeps the raw replies** (the item
140 probe did this for about $0.25 a pass). `recommend` has 14 of 132 of the same kind.

### Three writers to the call log lose rows

A free check in this session: three processes appending 3000 rows each kept 7383 of 9000, 43 of them
torn. The calibration run used one worker for that reason and took 4.5 hours.

**Recommendation: file an item.** A lock around the append or one log file per process would let
eval runs go three wide; neither is designed here.

### Judge-to-judge agreement is still unmeasured

Each cell was judged once. The kept texts make a re-judge possible without re-running the pipeline;
whether the runner can judge a kept text as it stands was not checked.

**Recommendation: decide after the banned-phrase question,** since that changes what the grounding
judge sees.
