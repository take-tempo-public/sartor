# The alpha-readiness program, 2026-12-17

> **Status:** the owner's picks are recorded below and the revised program was approved as a plan on 2026-12-18. No item's status was changed here; the runs do that.
> **Branch:** `docs/alpha-readiness-program`, cut from `main` at `c0c0942d` (run `loop-2026-12-18` merged as PR #292).

---

## What this is

The owner asked for a review of every open item and every owner line in the latest handoff, and for a set of long runs
that closes all of them before the `1.1.0-alpha.1` cut. The aim, in the owner's words: "a robust complete app with
little maintenance until receiving feedback", from the front end to the evaluations, for users and for developers,
with a strong alpha test at the end.

**Read from `main` at `c0c0942d`.** The board header read `Open 10 / 10 ceiling | Blocked 14 | Deferred 13 | Watching 53
| Epics 7 | Closed 131` (`docs/dev/work/BOARD.md:5`). Every item file whose status is not `closed` was read for its
header and latest update, and the 69 numbered lines of `docs/dev/handoffs/run-loop-2026-12-18.md` part 1 were mapped.

**How it was checked, and what was not.** Three read-only reviewer subagents (Sonnet) each took a share of the items
and checked each one against the code at `c0c0942d`: product-side items, developer-tooling items, and the evaluation
items with the handoff lines. Their findings carry `path:line` evidence, but **they are the reviewers' reports, not
mine, except where this doc says "checked"**. One was checked by hand: item 59, where
`corpus_to_json_resume.py:217-220` confirms that a role intro comes only from a chosen variant, with "No auto-fallback
to the legacy exp.summary". Every other finding is to be re-checked by the run that acts on it, before it acts.

## The sitting

The owner decides on the "Sartor board decisions" page (address and how to read the store: the memory note
`reference-board-decisions-page`). It was refreshed on 2026-12-17 to version `1797552341-0444`, with 59 cards whose ids
start `a1-`, in seven sections: the runs, evaluations, spend caps, product, release, developer tooling and batch closes.
Picks are read with `db_list` on collection `picks`. The 2026-12-13 picks stay in the store; their cards are retired
from view.

**A contradiction to settle at the sitting.** The 2026-12-13 card about a first name in a performance measurement file
holds the pick "Leave it", and its note says the name "should not be taken and should be cleaned up (with an exception
if necessary) to get us to release readiness". The note and the pick disagree. Card `a1-privacy` asks it again, with
the full-name and account-path lines (16 and 40) beside it.

## The run sequence

**Superseded on 2026-12-18** by "The program as revised" below; kept as the 2026-12-17 proposal.

One branch and one pull request a run, sequential, each merged by the owner on `ci_wait` exit 0 (card `a1-merge`). The
order is card `a1-order`'s proposal. Spend is "none" unless named; every paid step runs attended under the paid
ladder, against the caps the spend cards set.

| Run | Contents | Spend | Waits on |
|---|---|---|---|
| Sitting | The decisions page | none | — |
| **A. Developer friction** | Guards that false-block or go quiet (53, 226, 227, 229, 234); the pause after each subagent hand-back (169); local-green, CI-red (52, narrowly); `ci_wait` delivery faults and stacked pull requests (79, 224); the board header (82); a fail-closed stub guard for browser tests (77); the audit 47; handoff line 46's closing check; line 49's one-line `threaded=True`; `run_queue.py card` keeps every card (owner answer, 2026-12-17: "Yes, keep all cards (Rec.)"); the batch closes and accepts; filing the handoff lines that have no item | none | `a1-guards`, `a1-227`, `a1-206`, `a1-small`, the batch cards |
| **B. Evaluation prep** | Item 209's code half (résumé-only search and the rubric sentence); builder fixes, tests first, for the fault classes picked; the freeze code and its git-history check; the synthetic-set consumer list, re-derived; a tier membership proposal; step 4's run-size flags if `a1-52` allows; item 184's scope gains the `generate` and `generate_cover_letter` single-call evals; item 137's `depends_on` and `blocked_on` made consistent | none | `a1-209`, `a1-c1` to `a1-c6`, `a1-52` |
| **C. Evaluation paid, attended** | 207 and 235 checks and their prompt changes; 220's judge restructure; regeneration of the picked cells; calibration in both modes; tiers confirmed; `eval_catalog measure --write`; retire `evals/fixtures/synthetic/`; freeze `golden-v1` (closes 194) | caps `a1-cap-regen`, `a1-cap-calib`, `a1-cap-probes` | run B |
| **D. Product correctness** | 59, 63, 68, 69, 91, 228, 236; item 107's three small changes, and its full flow if designed at the sitting; pending and retired skills reaching the prompt (line 26); the Edit drawer help bubble (line 27); 201's one-time repair if picked; 105 closed if its side effect is accepted | none | the product cards |
| **E. Concurrency** (`fix/*`, evidence first) | Item 177 point 12, context reads outside the lock on a threaded server; the Save-during-draft race (line 68); 215's id reuse; 223's database path in the configuration if pulled forward | none | `a1-threaded`, `a1-race`, `a1-215`, `a1-223` |
| **F. Console UX** | Item 113's six majors and the triage of its twelve minors; 197's narrower rule, help wording and browser check; 72's pending count; 60's copy | none | `a1-113`, `a1-197`, `a1-72` |
| **G, H, I. Evaluation steps 4, 5, 6** | Items 184, 185, 186, one run each, in order; the deterministic checks first (they block the cut, owner decision 2, 2026-10-20) | `a1-cap-steps` | run C (the freeze) |
| **J. Evaluation steps 7 to 10** | 187, 188, 190; 189 attended with the judge pick; the model move off Haiku 4.5 (137) | `a1-cap-model` | run I; `a1-later`, `a1-judge`, `a1-137` |
| **K. Launcher** | Item 145's branches 2 and 3, and the container recall index (its H2); Windows and macOS CI jobs (216) | none | `a1-145`, `a1-216` |
| **L. Security and dependencies** | 217's high alerts and PR #264's CodeQL alerts (line 22); GitHub's vulnerability notice (line 20); 171's policy, starting with the ruff finding that turns the pip group red | none | `a1-217`, `a1-171` |
| **M. Release readiness** | A full wiki pass and an audit of item 178's pages (and 231); the compliance witness; a fresh clone on three systems; the licence and wording check (line 61); the privacy scrub (lines 16 and 40, and the 2026-12-13 note above); the user-docs onboarding audit; screenshots and 199's key-free import if picked; memory (7, 176); the **alpha test plan**: user, developer and evaluation flows; the board at zero open | none | `a1-privacy`, `a1-7`, `a1-licence`, `a1-testers`, `a1-199` |
| **Owner** | Item 3's console steps, from a checklist run M prepares; then the cut (item 10) | — | everything above |

Epic 19 (flaky browser tests) is on item 10's `depends_on`. Card `a1-19` proposes closing it before the cut if none of
items 30, 57 or 222 recurs across these runs.

## Every open item

"Run" is where the work lands. "Reviewer" marks a finding the reviewers reported and nobody re-checked; "checked"
marks one checked by hand for this doc. A disposition here is a proposal until its card is picked.

### Fix before the alpha

| Item | What | Run | Evidence |
|---|---|---|---|
| 52 | The landed tree is never the tree the gate examined; narrow fix: a Linux type check and an untracked-file refusal | A | reviewer: `scripts/gate.py:414-420`, `:101` |
| 53 | False block on a quote inside a heredoc | A | reviewer reproduced it; `scripts/enforcement/shell_split.py:46-66` |
| 77 | Nothing stops a browser test reaching a paid call without stubs | A | reviewer: `tests/ux/conftest.py` has no such guard |
| 79 | `ci_wait` delivery faults end in exit 2 | A | reviewer: `scripts/ci_wait.py:388`, `:414-418` |
| 82 | The board header mixes two populations | A | reviewer: `scripts/work_items.py:442-443` |
| 169 | The pause re-arms after every subagent hand-back | A | reviewer: `interrogative_witness.py:77`; seen five times in this session |
| 224 | A stacked pull request gets no checks | A | reviewer: `.github/workflows/ci.yml:3-7` |
| 226 | Commit guards miss a renamed and edited file | A | reviewer: `scripts/enforcement/gitutil.py:68-80` |
| 227 | One guard's exception silences the others | A | reviewer: `bash_dispatcher.py`, `claude_hook.py:74-86` |
| 229 | Three heredoc split forms unprobed in the merge guard | A | reviewer: probe only |
| 234 | A compaction row lands in another branch's tree | A | reviewer: `ledger_spool.py:55-59` |
| 47 | Sibling scroll-spy tests never audited | A | reviewer: an audit, then close |
| 194 | Golden-v1: fault classes, calibration, tiers, retire synthetic, freeze | B, C | item file; manifest still `draft` (reviewer) |
| 209 | The banned-phrase search marks down an honest gap | B, C | item file |
| 207 | A quarter of one call's first replies are invalid JSON | C | item file |
| 220 | The judge request caches nothing (pulled forward) | C | item file |
| 235 | The model writes internal handles (pulled forward) | C | item file |
| 59 | The role Summary box writes a field no résumé reads | D | **checked**: `corpus_to_json_resume.py:217-220`; reviewer: `static/app.js:5687`, `:6258` |
| 63 | The busy banner blocks nothing | D | reviewer: `static/app.js:6158`, `:6161`; `style.css:1698-1716` |
| 68 | The step 5 lock names the wrong recovery | D | reviewer: `static/app.js:7768-7771` |
| 69 | A pending intro reaches the draft prompt | D | reviewer: `blueprints/applications.py:2865-2875` |
| 91 | A GPA renders in one persona of four | D | reviewer: only `classic.html:136` |
| 107 | First run names the account after the email | D | reviewer: `templates/index.html:154`, `static/app.js:455-456` |
| 201 | Stale profile rows before item 130's fix | D | item file (measured 1 of 4) |
| 228 | A new run keeps the old application handle | D | reviewer: `static/app.js:655-686` |
| 236 | A Settings school is offered again at import | D | strict xfail at `tests/test_education_review_findings.py:312` (reviewer) |
| 105 | The import's side effect on roles; close on the owner's answer | D | item file |
| 177 | Point 12 (the threaded read race) in E; points 8, 10, 13 in D | D, E | reviewer: `static/app.js:2789`, `diagnostics-run-cancel.md:75` |
| 215 | A deleted application's id is reused | E | reviewer: `db/models.py:763`, no `autoincrement` |
| 223 | The database path outside the configuration (pulled forward) | E | item file |
| 113 | 18 console findings never triaged (pulled forward) | F | item file |
| 197 | The fabricated-specifics check and its tile | F | item file |
| 72 | Pipeline rows lost their pending marker | F | reviewer: `static/app.js:364-380` |
| 184, 185, 186 | Evaluation steps 4 to 6 | G, H, I | item files |
| 187, 188, 189, 190 | Evaluation steps 7 to 10 (pulled forward) | J | item files |
| 137 | The model review: the move off Haiku 4.5 (pulled forward) | J | item file |
| 145 | The launcher | K | item file |
| 216 | No Windows or macOS CI job | K | item file |
| 217 | CodeQL alerts unreviewed and never blocking | L | item file (311 open, 48 high, re-measured 2026-12-17) |
| 171 | Dependabot policy | L | item file; reviewer: the pip group is red on a ruff finding at `onboarding/corpus_import.py:906` |
| 7, 176 | Memory clean-up and its fold-ins | M | item files |
| 199 | The screenshot workflow needs a key | M | item file |
| 231 | Two wiki pages omit facts | M | reviewer |
| 99 | Install docs describe unpublished paths | owner, with 3 | item file |
| 3, 10, 40 | The console steps, the cut, the release epic | owner | item files |
| 16 | `--suite real` has no fixtures | D | reviewer: only `seed.json` under `evals/fixtures/real/` |
| 98 | One stale guard message, then close | A | reviewer: `block_merge_to_main.py:225-231` |
| 19 | Close before the cut if no flake recurs | M | item file |
| 180 | The evaluation epic closes with 190 | J | item file |

### Close as already fixed (card `a1-b-fixed`)

| Item | Reviewer's evidence |
|---|---|
| 2 | `scripts/doc_lints.py:77` excludes the two folders, as the item required |
| 46 | The control holds the file half-written (`tests/test_hardening.py:1702-1743`, `1cec6823`); no recurrence since |
| 56 | `scripts/enforcement/plan_gate.py:229-241` unlinks pointers before `mkdir` |
| 60 | `static/app.js:4224-4228` appends the retired count |
| 65 | The coverage ledger (`scripts/wiki_freshness.py:112-235`) is the coverage-shaped answer |
| 85 | Compacted ledger rows carry `trigger: "auto"` since 2026-10-10; one stale comment to fix |
| 139 | `scripts/capture_screenshots.py:708` runs clean-up in `try/finally` |
| 218 | `.github/dependabot.yml:82-94` has the docker entry; PR #280 is its first bump |

### Accept as documented limits (card `a1-b-limits`)

48, 49, 58, 64, 67, 70, 73, 74, 81, 83, 178 (with a pre-tag audit of its pages) and 221. The reviewers' reasons: none
reaches a user, each fails closed or is disclosed, or the fix costs more than the risk. One correction for item 74: the
test file it cites does not exist (reviewer).

### Deferred until alpha feedback (card `a1-b-defer`)

4, 5, 24, 41, 42, 43, 50, 51, 61, 71, 84, 88, 90, 92, 97, 114, 168, 204, 230. These are template and font work, the
citation viewer, vocabulary, governance strategy, test-architecture precision, and checks that need alpha data. None is
a defect a tester would hit, by the reviews.

### Watching, folded into epic 19's close

30, 57, 222: single sightings, watched for a second.

## The handoff lines

`docs/dev/handoffs/run-loop-2026-12-18.md` part 1, by line number.

| Lines | Where they go |
|---|---|
| 1 | Run A (the card fix, answered) |
| 2, 4, 8, 29 | `a1-209` and `a1-c1` to `a1-c6`, runs B and C |
| 3 | Settled except closing 7 and 105: `a1-7`, `a1-105` |
| 5, 13, 19, 42 | `a1-order-prompt`, run C |
| 6 | Item 234, run A |
| 7, 9, 17, 37, 38, 44, 45, 47, 55, 58, 59 | Accepted as limits (`a1-b-limits`) |
| 10, 34, 67 | Memory, run M (`a1-7`) |
| 12 | Item 224, run A |
| 14 | Item 206, `a1-206` |
| 15, 20, 22 | Run L |
| 16, 39, 40 | `a1-privacy`, run M |
| 18 | One eval worker until a measured need (accepted) |
| 24 | Epic 19, `a1-19` |
| 25 | `a1-105` |
| 26, 27 | New items, run D |
| 28 | `a1-107` |
| 30 | `a1-215`, run E |
| 31 | `a1-216`, `a1-217`; 218 closes as fixed |
| 32 | `a1-201` |
| 33 | `a1-177` and `a1-threaded` |
| 35, 56 | `a1-199`; `--purge-demo` gets a guard in run M |
| 43 | Item 46 closes as fixed |
| 46 | New item, run A |
| 48, 60, 62, 63 | Runs G to J |
| 49 | One line, run A |
| 50 | `a1-197` |
| 51 | Kept as now unless step 9 needs the replies |
| 52 | `a1-52` |
| 53, 54 | `a1-3`, the owner |
| 57 | `a1-145`, run K |
| 61 | `a1-licence`, run M |
| 64 | One batch at the sitting's end |
| 65 | Item 52, run A |
| 66 | Items 168 (deferred), 178 (accepted), 65 (fixed) |
| 68 | New item, run E |
| 69 | The owner's call; it touches a gated surface |
| 11, 21, 23 (its scroll part), 36 (its settled picks), 41 | Settled: dropped (`a1-b-drop`) |

## The owner's picks, 2026-12-18

Read from the page's store (`db_list`, collection `picks`) on 2026-12-18, after the owner said "choices made". The
picks were saved between 15:49 and 17:42 UTC. Each is quoted as saved. A note is the owner's text, quoted; it arrived
through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on.
"(rec.)" marks a pick that matches the card's recommendation.

**Picks that differ from the recommendation, and what each changes:**

| Card | Pick | What it changes |
|---|---|---|
| `a1-59` | "Make the box save as a variant" | Run D keeps the Summary box and makes it write a role-intro variant |
| `a1-68` | "Reason code from the server" | A payload change: consumers enumerated first (C-10), run D |
| `a1-105` | "A second short call for education" | A new LLM call kind: a `PROMPT_VERSION` bump, a catalog entry, a paid before-and-after check; it must land before the calibration |
| `a1-107` | "Full flow only" | No small changes first; the flow's design is drafted for the owner's confirmation before run D |
| `a1-113` | "All eighteen fixed" | Run F grows; it may split in two |
| `a1-177` | "Also build tab-level help". Note: "tab level help would be searchable links to documentation and the assistant?" | A design question back to the owner (round 2) |
| `a1-227` | "Isolate and block on error". Note: "this one we need to discuss pros/cons to decide" | Discussed, then confirmed in round 2 |
| `a1-testers` | "Public alpha from the start" | Item 3, the privacy scrub and the CodeQL triage must all be done before the cut |
| `a1-b-limits` | "Show me each first" | Each limit becomes its own card (round 2) |
| `a1-b-defer` | "Pull some in (note which)". Note: "need to review these to know which" | Each deferred item becomes its own card (round 2) |

**No pick yet:** `a1-16` (note: "need more information about this to make decision") and `a1-199` (note: "let's discuss
this for best method"). Both are re-asked in round 2.

**Notes on picks that match the recommendation:**

- `a1-cap-calib`, "$60, both modes". Note: "review this. why did we previously run assemble if it needs run again? did
  more cells change? if so, run both, but we need to get better at planning these paid runs or find a way to have them
  run on our subscription for these instead of the API. review this one and all like it."
- `a1-cap-model`, "$60, confirm each". Note: "same as note aboout evals above. is it possible to manually run these
  using the subscritpion instead of the API?"
- `a1-judge`, "Decide at step 9 with the measurement". Note: "sonnet 5.5 or haiku 5.5, but retire 4.5".

**Every other pick matches its recommendation (rec.):** `a1-order` "As proposed"; `a1-merge` "Keep it: I merge each
morning"; `a1-19` "Close before the cut if nothing recurs"; `a1-209` "(a) Change the degree field in the facts file";
`a1-c1`, `a1-c3`, `a1-c4`, `a1-c5` "Fix and regenerate"; `a1-c2` "Measure, fix and regenerate"; `a1-c6` "Fix the ones
not already redone"; `a1-order-prompt` "All three before calibration"; `a1-52` "Yes, code first, paid runs after the
freeze"; `a1-tiers` "Agent proposes, I confirm here"; `a1-effort` "Keep medium"; `a1-later` "All four before the
alpha"; `a1-137` "Before the alpha"; `a1-197` "Narrow, apply, check, close"; `a1-cap-regen` "$12"; `a1-cap-probes`
"$5"; `a1-cap-steps` "$10 a step"; `a1-63` "Advisory wording"; `a1-91` "Show it in all four"; `a1-236` "Containment
match"; `a1-215` "Migrate to stop reuse"; `a1-201` "Repair once at start-up"; `a1-skills` "File and fix in run D";
`a1-race` "Reproduce and fix in run E"; `a1-threaded` "Audit and fix in run E"; `a1-72` "Restore it"; `a1-3` "During
run M, from a checklist"; `a1-216` "Windows and macOS, required once stable"; `a1-217` "Triage, then block new high";
`a1-171` "Fix ruff, clear by class, then that policy"; `a1-145` "In the alpha; agent drafts, I confirm"; `a1-privacy`
"Scrub all, leave history alone"; `a1-7` "As recommended"; `a1-licence` "Read and check in run M"; `a1-guards` "Yes,
all, test first"; `a1-206` "A guard on record paths"; `a1-small` "All in run A"; `a1-223` "Pull into run E";
`a1-b-fixed` "Close all"; `a1-b-file` "File them in run A"; `a1-b-drop` "Drop them".

**The spend caps these picks set** (each a ceiling the agent stops at, every paid step attended): cell regeneration
$12; calibration $60 for both modes; the two small checks $5; evaluation steps 4 to 6 $10 a step; the judge comparison
and the model A/B $60, confirmed before each starts. No cap covers the second education call's check yet (round 2).

**Round 2** is on the same page, cards `a2-*`: the two unpicked cards, the three notes that ask a question, the
second education call's place in the order, and one card for each limit and each deferred item. Run A's brief waits on
`a2-227` and the limit cards, because run A does those closes.

## Round 2 picks, 2026-12-18

Read from the store after the owner asked for a review of the updated answers. All 47 `a2-*` cards hold a pick, saved
between 17:55 and 18:40 UTC. Quoted as saved.

**Questions and confirmations:** `a2-calib` "Adopt the rule; both modes once in run C"; `a2-subscription` "Do the study
in run B and report"; `a2-judge` "Those two candidates; 4.5 once as the baseline, then removed"; `a2-227` "Block on
error, with the message and the malformed-input tests"; `a2-tabhelp` "Description, guide links and assistant button"
(note: "the documentation (not the local md, the web based documentation) has a search. this should be sufficient for
search for v1 along with the in-app assistant link"); `a2-16` "Keep as bring-your-own, with the message and the guide";
`a2-199` "Key-free monthly check, real capture by hand at release"; `a2-105` "Run B and C, $3 cap"; `a2-testers`
"Confirm: public from the start, install check gates the cut".

**A later note on the first-round card `a1-16`** (18:42 UTC, after the `a2-16` pick): "need more information about this
to make decision. is this included in the git? how do we get real fixtures without pii? should this be a local,
end-user application only?" Checked: `.gitignore:67` ignores `evals/fixtures/real/*`, and `git ls-files` shows only
`.gitkeep` tracked there. The answers go to the owner in chat; the `a2-16` pick stands unless the owner changes it.

**The paid-run rule the owner adopted (`a2-calib`):** no full paid run starts until its inputs are frozen (cells read
and fixed; rubric, judge and prompts settled), and each full run's brief names what would make its results stale.

**Limits, one by one.** "Accept as a limit": 48, 64, 67, 70, 73, 81, 83, 221, and handoff lines 7 and 47, 9, 17, 55,
58 and 59. "Fix before the alpha": 49, 58, 178, and handoff lines 37, 38, 44, 45; also 74, whose note reads "not sure
which of the selections match your recommendation, but follow the recommended text", so the reload is accepted and the
missing test is added.

**Deferred, one by one.** "Pull in before the alpha": 5, 41, 50, 51, 61, 88, 90, 92, 168, 204. "Keep deferred until
alpha feedback": 4, 24, 42, 43, 71 (with 84 and 97), 114, 230.

**What these picks add to the runs** (a proposal until the owner confirms the open points below):

| Run | Added |
|---|---|
| A | Guard isolation that blocks on error, with malformed-input tests (227); the handoff stamp's commit check (line 44) and a warning when a stamped handoff is edited (58); a stricter wiki line-cite check (178); the temp-file litter fix (49); a time limit on the browser-test job (48, accepted with that line) |
| B | The second education call (105); the subscription judge study; the paid-run rule written into `docs/dev/unattended-runs.md` |
| D | 74's missing test; profile-delete messages and leftovers (line 37); example-named profiles in another letter case (line 38); 90's import check; 92's bullet fonts, with a before-and-after review; the bring-your-own guide and message for the real suite (16); 88's end-to-end template test |
| E | 61's upgrade tests, before 215's migration |
| F | Tab-level help: description, guide links, assistant button |
| M | The key-free screenshot check (199) |
| New, unplaced | 5, 41, 50, 51, 168, 204 and handoff line 45: each needs a scope answer from the owner first |

**Open points these picks generate**, put to the owner on 2026-12-18:

1. Item 50 waits on item 97, which stays deferred. Pulling 50 in means deciding its own open question now: a commit-time
   check for the evidence and consumer-list rules, for agents other than Claude Code.
2. Item 41 (field vocabulary) is a feature with no design; the owner scheduled it after 1.1.0 on 2026-08-04.
3. Item 51 needs a budget figure; the data so far is ten shards, last collected 2026-12-11.
4. Item 168 needs a measurement design and may spend.
5. Item 204 changes stored fields: a migration and a consumer list.
6. Item 5 needs a reproduction first.
7. Handoff line 45 (a shell write to a tracked file is seen by no guard) has no known complete mechanism.
8. Item 107's flow and item 145's design calls are drafted by the agent for the owner's confirmation, before runs D
   and K.

## The owner's go-ahead on the scope recommendations, 2026-12-18

Owner, chat, 2026-12-18, after the round 2 report: "go ahead on the recommendations and present me with item 50 and
line 45 answers so we can unblock". What that settles, from the table put to the owner in that report:

- **Item 51:** the flake data is collected through runs A to K and the budget is set in run L.
- **Item 168:** a free measurement, replaying the three logged passes where review caught what the auditor passed.
- **Item 204:** run E, with the other migration, after a consumer list.
- **Item 5:** reproduce first in run B; fix only if it still fails.
- **Item 50 and handoff line 45:** one commit-time check for both. Its shape is the owner's, asked in round 3.
- **Item 41:** the recommendation was to reconsider pulling it in. That is not read as an answer; it is asked again
  in round 3 (`a3-41`).

**Round 3** is on the same page, cards `a3-*`, 12 of them:

- `a3-50-where`, `a3-50-who`, `a3-45`: the commit-time check. Run A's brief waits on these three.
- `a3-41`: field vocabulary, deferred again or designed.
- `a3-107-flow`, `a3-107-guard`: the first-run naming flow, drafted for run D.
- `a3-145-bare`, `a3-145-pip`, `a3-145-data`, `a3-145-charter`, `a3-145-name`, `a3-145-index`: the launcher's open
  design calls, drafted for run K.

**The commit-time check as proposed** (read from code on 2026-12-18, not built):

- `scripts/enforcement/adapters/git_hook.py` routes seven guards at `pre-commit`; `require_evidence_before_fix` and
  `require_consumer_enumeration` are not among them (item 50's `## Observed`, still true).
- Both guards' decisions already live in functions that take a file path and read the branch themselves
  (`scripts/enforcement/guards/require_evidence_before_fix.py`, `decide`; `require_consumer_enumeration.py`,
  `decide`), so a `git_precommit_check` for each loops the staged paths through the same decision. No rule is
  restated.
- The pull-request half extends `scripts/enforcement/ci_backstop.py`, which CI's `quality` job already runs
  (`.github/workflows/ci.yml:66`), to judge the pull request's changed files against its head branch name.
- `tests/test_enforcement_coverage.py` and `docs/governance/enforcement.md` §"Enforcement reach" both pin the present
  gap, so both change in the same commit.
- **Limits, stated:** the check judges a finished change, so the ordering C-7 and C-10 ask for (write it down first)
  is not enforced outside Claude Code; the local hook binds only a clone with `core.hooksPath` set; the fix-branch
  rule keys on the branch name, so a fix on a branch not named `fix/` is not caught by either half; the plan gate and
  the interrogative pause have no commit-time form.

## Round 3 picks, 2026-12-18

Read from the store after the owner asked for the remaining opens. Saved between 18:53 and 19:05 UTC; quoted as saved.

- `a3-50-where` "Both: local hook and pull-request check"; `a3-50-who` "Required for everyone"; `a3-45` "Commit-time
  check, plan-gate gap stated as a limit". **Run A's brief is unblocked.**
- `a3-107-flow` "By rule, empty when unsure"; `a3-107-guard` "Refuse '@' now and build the rename tool before the
  alpha" (differs from the recommendation: the rename tool joins run D).
- `a3-145-bare` "Start when installed; check and advise when not"; `a3-145-pip` "Always a private environment";
  `a3-145-charter` "Amend the clause, same module, same test"; `a3-145-name` "Agent looks it up".
- `a3-145-index` "Ship the index without measuring" (differs). Note: "the assistant is a key feature and must perform
  as good as it possibly can with every install type".
- `a3-41` "Keep it in: draft a design for me first". Note: "the goal here is not to match the job description language
  too closely, but to match industry standard language for the job field and title. present ideas as to how to
  approach this efficiently with defferred as a remaining option".
- `a3-145-data`: no pick. Note: "i lean towards separate with container being the default. what are the consequences
  of the file sbeing saved in the container. how does a user move a file form the container to their loca file system
  for editing or viewing?"

**The PyPI lookup the owner asked for** (`curl https://pypi.org/pypi/sartor/json`, 2026-12-18, HTTP 200): the name
`sartor` is taken. Latest version `0.3.1`; five releases, `0.0.1` uploaded `2026-11-22T02:37:16` to `0.3.1` uploaded
`2026-11-23T07:57:12`. Its summary begins "Privacy-first resume tailoring: your evidence in, a tailored resume out".
Its repository link names a GitHub account other than this repository's `origin`. Whether that account is the owner's
is **not known**. `pyproject.toml:6-7` names this package `sartor` at `1.0.9`. If the project is not the owner's, the
install guide, `release.yml` and item 145's launcher all assume a name that installs other software.

**Round 4** is on the same page, three cards: `a4-name` (the finding above), `a4-145-data` (the owner's question
answered, with a backup command proposed), `a4-41` (four approaches to field vocabulary). None blocks run A.

## Round 4 picks and the PyPI project compared, 2026-12-18

Round 4, read from the store, saved 19:28 to 19:30 UTC: `a4-145-data` "Separate, container default, with backup and
restore"; `a4-41` "(a) and (c) together" (the prompt instruction in run B, and a measure of field-standard language);
`a4-name` no pick, note: "we will need to review options. let's walk the options together".

Owner, chat, 2026-12-18: "that sartor is not mine and looks to be very similar. i'm not chaning the name."

**The other project, as observed on 2026-12-18** (PyPI's JSON for the name, the public GitHub API for the repository
its metadata links, its `docs/BRIEF.md` and `docs/SPEC.md`, and the files inside its `0.3.1` wheel; nothing was run):

- Its repository was created `2026-11-22T02:33:47Z`; 25 commits from `2026-11-22T02:31:53Z` to `2026-11-23T07:56:48Z`;
  PyPI uploads `0.0.1` on 2026-11-22 to `0.3.1` on 2026-11-23. Not a fork; MIT.
- Its `docs/SPEC.md` says: "PyPI name `sartor` verified available 2026-11-22 (also npm and" its own GitHub path.
- This repository: first commit `ce150e03` on 2026-04-10; renamed to Sartor in `e20e12f5` on 2026-07-02; the public
  GitHub repository created `2026-07-09T22:43:10Z`; tags to `v1.0.9` (2026-07-11); never uploaded to PyPI.
- The wheel holds 19 Python files, 6,535 lines: a Typer command line, a FastAPI local page, two model providers. A
  search of it for names particular to this repository (`_safe_username`, `context_set`, `grounding_overlap`,
  `PROMPT_VERSION`, `clarif`, `corpus`, `cover letter`, `Flask`, the earlier product name, this repository's GitHub
  path) found none; the one hit on the earlier product name is a command-line library call.
- **Not established:** whether its author knew of this repository. Nothing read shows copied code or text. The shared
  parts are the name, the Latin gloss, the subject, and the no-invention and local-data claims.

**What follows whichever way the name is settled:** PyPI holds one project per name, so this package cannot be
uploaded as `sartor` while that project exists. The options are walked with the owner; none is chosen.

## The alpha's install method, decided 2026-12-18

Owner, chat, 2026-12-18, in order: "my main users are not technical. this has to be ridiculsouly easy and simple to
install and use"; "let's assume those OS floors. we cant use pypi for this, so what is the github only install method
that is dead simple. preference for running in a container and keeping things simple that way"; and, on the method
put to them, "let's run with this for the alpha".

**What was decided:**

- **Floors:** macOS 13 and Windows 10. A system below the floor is refused with one message.
- **No PyPI.** Everything is fetched from GitHub: the image from GitHub's container registry, and one starter file
  per system attached to each release.
- **One install, the container.** The starter finds or helps install a container engine (Podman Desktop is the one
  pointed at), fetches the image by version, creates the data volume, takes the API key once and keeps it in the data
  folder, starts the app and opens the browser. It also stops, updates, backs up and restores.
- **The gate for the cut:** one non-technical person installs on Windows and one on a Mac, unaided, with the owner
  watching. If the engine step stops them, a bundled installer is the next piece of work. This replaces the
  three-system install check in `a2-testers`.

**Earlier picks this supersedes or changes** (the picks stay quoted above; none is rewritten):

| Pick | Now |
|---|---|
| `a3-145-pip` "Always a private environment" | Superseded: there is no native install in the alpha |
| `a3-145-bare` (what typing `sartor` does) | Superseded for users: the starter is the entry. A source clone is unchanged |
| `a4-145-data` "Separate, container default, with backup and restore" | Container only; backup and restore stay, in the starter |
| `a3-145-index` "Ship the index without measuring" | Stands: the index is built into the image |
| `a3-145-charter` "Amend the clause, same module, same test" | To re-check in run K: a starter outside the app may need no amendment |
| `a3-145-name`, `a4-name` | The lookup is done; PyPI is not used |
| `a1-3` (the owner's console steps) | The PyPI publisher setup drops out; the registry and release steps stay |
| Item 145's design (launcher package, two backends, three wrappers) | Rewritten in run K around the starter |

**What follows, not yet done:**

- `.github/workflows/release.yml` publishes to PyPI on a `v*` tag push (read 2026-12-18, the `publish` job). That job
  must be removed or disabled before any tag, and the workflow must attach the starter files and checksums to the
  GitHub release. Release workflows are not touched without the owner; run K asks.
- `docs/user/install.md` loses its PyPI sections and its source install stops being "the path that works today" once
  an image is published.
- **Read on 2026-12-18 from Electron's published documentation, for the record:** current Electron needs macOS 13 or
  later because Chromium dropped macOS 12, the same cause as the PDF failure in item 100. No Chromium-based path
  supports macOS 12 going forward. That is what the macOS floor rests on.
- **Not tested:** Podman Desktop's own install on Windows and on macOS 13 or later; rootless Podman; the image as CI
  builds it; Docker.

**Round 5** is on the page, cards `a5-*`: signing the starter files, whether Linux gets a starter for the alpha, and whether the Windows and macOS CI you picked in round 1 is still
wanted now that users run one Linux image.

## The program as revised, 2026-12-18 (current)

The owner approved this revision as a plan on 2026-12-18. It replaces the run table under "The run sequence" above,
which stays as the record of what was proposed on 2026-12-17. Run A1's brief is
`docs/dev/diagnosis/run-loop-2026-12-19.md`.

### The owner's answers at the planning session (question dialogs, 2026-12-18)

- **First run:** "Developer friction first".
- **Signing:** "i will not pay for the apple developer fee. we need a method that a user can install themselves
  without the grace of apple or anyone else". Then, on the method proposed: "One pasted line, then an icon
  (Recommended)". No signing, no fees.
- **Linux:** "Yes, same one-line install (Recommended)".
- **CI systems:** "Starter tests and the image check only (Recommended)". This replaces the round 1 pick on item 216.
- **Earlier, in chat:** the note to the other project's author is not part of this project. It is removed from the
  doc and the page (`3942c694`), and nothing in this plan touches it.

### The install method, as decided

1. The install page shows one line per system. The person pastes it into Terminal (macOS, Linux) or PowerShell
   (Windows) and presses Enter. A pasted line fetches the starter without the "downloaded" flag that triggers the
   system's block. **Not tested yet**; the install run proves it on real machines.
2. The starter checks the system floor, finds or installs a container engine (Podman; Podman Desktop's installer on
   Windows and macOS, the package manager on Linux), fetches the image by version from GitHub's registry, creates the
   data volume, takes the API key once into the data folder, starts the app and opens the browser.
3. It puts a Sartor icon on the desktop. From then on the icon starts the app; the starter also stops, updates, backs
   up and restores.
4. CI: one required check that the image builds, starts and makes a PDF; each starter tested on its own system, with
   the engine stubbed where a runner cannot run one.
5. **The gate for the cut:** one non-technical person on Windows and one on a Mac install unaided while the owner
   watches. If the engine step stops them, a bundled installer becomes the next piece of work.

### The revised run sequence

One branch and one pull request a run, in this order, each merged by the owner on `ci_wait` exit 0. Run A is split in
three because the picks roughly tripled it, and the last run did five units in a night. Sizes are estimates.

| Run | Contents | Spend |
|---|---|---|
| **A1. Board and small tooling** | Close as fixed: 2, 46, 56, 60, 65, 85, 139, 218, and 98 after its wording fix. Close as accepted limits: 48 (with a job time limit), 67, 70, 73, 81, 83, 221. File the handoff lines with no item (20, 22, 26, 27, 46, 61, 68); drop the settled lines. Small fixes: 82, 224, 79, 47, line 46's closing check, line 49, the run-queue card history, 49's temp-file litter. Write the paid-run rule into `docs/dev/unattended-runs.md`. | none |
| **A2. Guards** | 53, 226, 229, 234, 169; 227 as isolate and block on error, with a named message and a malformed-input test for every guard; 206's guard on record paths; 77's stub guard for browser tests. Each with a failing test first. | none |
| **A3. Commit-time check and the gate** | Items 50 and line 45: the two rules at `pre-commit` and in the pull-request check, required for everyone, with the limits stated; `enforcement.md`, the coverage test and one paragraph in `CONTRIBUTING.md`. 52's narrow fix. Line 44's stamp check; 58's warning; 178's quoted-text check for wiki line cites. | none |
| **K1. Install proof** | The starters for Windows, macOS and Linux; backup and restore; the index built into the image; the image check and starter tests in CI; item 145 and item 216 rewritten; the install guide rewritten without PyPI. Ends with an **attended** real-machine test on the owner's Windows machine. The release workflow's PyPI job is changed only with the owner present. | none |
| **B. Evaluation prep** | 209's code half; builder fixes for the six fault classes; the freeze code; the synthetic-set consumer list; the tier proposal; step 4's run-size flags; the second education call (105); the field-vocabulary instruction and its measure (41); item 5's reproduction; the subscription-judge study (free); 184's scope and 137's frontmatter. | none |
| **C. Evaluation paid, attended** | 207 and 235 checks and prompt changes; 220; 105's check; cell regeneration; calibration in both modes, once, under the paid-run rule; tiers confirmed; retire the synthetic set; freeze `golden-v1` (closes 194). | caps: $12, $60, $5, $3 |
| **D1. Product correctness** | 59, 63, 68 (consumer list first), 69, 91, 228 with 64, 236; pending and retired skills in the prompt; the Edit drawer help; 201; 177 points 8, 10, 13; 74's test; delete messages and leftovers (line 37); example-named profiles (line 38); 90's import check; the bring-your-own guide for the real suite (16). | none |
| **D2. First run and documents** | 107's naming flow (name read by rule, `@` refused) and the rename tool for existing profiles; 92's bullet fonts with a before-and-after review; 88's end-to-end template test. | none |
| **E. Concurrency and data** (`fix/*`, evidence first) | 61's upgrade tests first; 177 point 12; the Save race; 215's migration; 204's migration; 223. | none |
| **F1, F2. Console UX** | 113's six majors, then its twelve minors; 197; 72; tab-level help (description, guide links, assistant button). | none |
| **G, H, I. Evaluation steps 4 to 6** | 184, 185, 186, one run each. | $10 a step |
| **J. Evaluation steps 7 to 10** | 187, 188, 190; 189 attended (Haiku 5.5 against Sonnet 5.5, Haiku 4.5 once as baseline); 137's model move. | $60, confirmed each |
| **L. Security and dependencies** | 217 and PR #264's alerts; the vulnerability notice; 171 from the ruff finding; 51's budget from the data collected since run A1; 168's free replay. | none |
| **M. Release readiness** | Full wiki pass and 231; compliance witness; licences; the privacy scrub; the onboarding audit; 199's key-free monthly check; memory (7, 176); the alpha test plan; epic 19's close; item 3's checklist without PyPI. | none |
| **K2. Install test** (attended) | The two-person install test. Then the owner's console steps and the cut. | none |

**Every unattended run is watched by the read-only monitor** in its own worktree, as the last three runs were: the
setup and prompt are in `docs/dev/unattended-runs.md`, "The monitor: a read-only status report every 30 minutes". Each
run's brief names the run id to put in that prompt, and each sitting includes starting it.

Seventeen runs, where the earlier table had thirteen. K1 sits straight after the A runs because it is the largest
unknown and its real-machine test needs the owner. Still deferred until alpha feedback: 4, 24, 42, 43, 71, 84, 97,
114, 230.

## What changes on approval

- The owner's picks are recorded in this doc on this branch, and the run-A brief is written beside it. One pull
  request carries both, and the branch's handoff and close-out happen then.
- `docs/dev/RELEASE_ARC.md`, the Final March's epic E, gains a pointer to this program once card `a1-order` is picked.
  The arc changes only with the owner's sign-off, so this branch does not edit it yet.
- Each run re-checks the reviewers' evidence for its own items before it acts. A finding that no longer holds goes
  back to the owner, not into a fix.
