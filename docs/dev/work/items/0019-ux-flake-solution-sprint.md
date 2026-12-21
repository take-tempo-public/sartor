```toml
schema = 1
id = 19
kind = "epic"
title = "UX-suite flakiness solution sprint - mode-C residual + newly observed instances"
status = "watching"
resolution = "All 5 children closed 2026-07-31 (spanning 27-31): 27 already-fixed-before-filing (no code change); 28 not-reproduced (24-run campaign, owner-directed close); 29 mechanism observed + two-phase fix landed; 30 capability-proven mechanism + harness fix landed; 31 (last child) capability-proven mechanism + two-phase app+harness fix landed. Not one mechanism, as the original filing itself predicted -- five independent investigations, five different dispositions. Unblocks item 10's depends_on = [3, 6, 7, 9, 19] (still gated on 3/6/7/9)."
decision_owner = "agent"
guardrail = "Charter C-11 + the closure bar in scripts/work_items.py: a child of this epic can no longer be closed on prose alone, which is how 27/28/30 closed on weaker evidence than they claimed. Plus scripts/ci_wait.py exit 3, which is why child 30's recurrence was seen. The flake CLASS itself remains unguarded -- no mechanism prevents the next one, only the next premature closure."
refs = [
  "docs/dev/diagnosis/ux-scroll-position-flake.md",
]
summary = "Epic for the UX-suite flake candidates, not one mechanism. Watching since 2026-12-17: no child open; 30, 57, 222 watch."
```

Owner-directed 2026-07-28: "make sure you add any discoveries to the documentation of this
flake and schedule a solution sprint for it," after this session's gate-performance
investigation incidentally surfaced several UX-tier failures. Documentation landed in
`docs/dev/diagnosis/ux-scroll-position-flake.md` (O-12, O-13) for the two scroll-family
instances. This item is the scheduled follow-on to actually investigate and fix, not a
diagnosis in itself — none of what's below has been root-caused.

**Explicitly not one mechanism — do not conflate them.** This document's own existing
discipline (Observed/Inferred kept strictly separate, F-3's falsification of "all four modes
are one race") is the reason for treating each of these as a separate candidate until proven
otherwise:

1. **Mode C's own already-flagged residual** (`ux-scroll-position-flake.md`'s Acceptance bar
   section, ~17%/attempt, `_wizardRender`'s smooth-scroll racing a `refreshCorpus` baseline
   read) — explicitly scoped out of the original fix, explicitly flagged there as "worth a
   deliberate, separate pickup." The oldest, best-understood item in this sprint.
2. **O-13 (new):** `test_compose_reload_preserves_scroll_position` failed once
   (`before=400 after=796`) at the `loadComposition` call site (`app.js:7036`) of the *same*
   `_captureScrollY`/`_restoreScrollY` primitive — a call site neither of the existing fix's
   regression tests (O-10, O-11) exercises. One sample; plausibly mode-C-class recurring at an
   untested site, not proven.
3. **O-12 (new):** the O-10 regression test itself (`test_restore_scroll_y_stale_invocation_
   overwrites_later_scroll`) failed twice under confirmed resource contention (once under
   deliberate `-n 2` parallelism, once during an accidental process/CPU-contention overlap),
   then passed 5/5 in verified isolation. A new load-generation vector (real concurrent
   processes / a stray orphaned server) distinct from every existing campaign in that document
   (all pure CPU busy-loop). Needs its own busy-loop-style campaign using this vector before
   concluding anything about mechanism.
4. **New, unrelated to scroll:** `test_keyboard_reorder_persists_and_reset_reverts`
   (`tests/ux/regression/test_20260604_bullet_drag_reorder.py`) — one Playwright
   `wait_for_load_state` 30s timeout, single sample, believed-uncontended run. No diagnosis
   exists yet.
5. **New, unrelated to scroll:** `test_surgical_refinement_network_failure_surfaces_error_
   with_retry` (`tests/ux/regression/test_20260708_review_surface_and_flows.py`) — one
   assertion failure (`'error' not in status_text`), observed only under deliberate `-n 2`
   contention so far; not yet reproduced in isolation. No diagnosis exists yet.

**Context this sprint should start from:** this project's own CI data already shows ~42% of
real CI runs fire a rerun across "5 distinct settle/restore-family tests" (per
`RELEASE_ARC.md`'s scroll-flake-ci-data note) — none of today's 5 observations are evidence of
a NEW regression; they're samples of an already-known, already-partially-mitigated
(`--reruns 2` in CI) class that has never been fully closed out. The sprint's job is to narrow
"5 distinct tests flake sometimes" into named, individually falsified-or-confirmed mechanisms,
the same rigor `ux-scroll-position-flake.md` already modeled for the original bug.

**Suggested first step, not prescriptive:** this item may want to become an epic once scoped —
items 2-5 above are plausibly 3-4 independent investigations, not one. Do not pick a shape
before reading the existing diagnosis doc in full and deciding with the owner whether to split.

## Updates

### 2026-07-28 — filed during chore/work-item-tracking, per explicit owner direction

### 2026-07-29 — new evidence on candidates #3 and #5, owner directs v1.1.0-blocking priority

During `fix/eval-judge-parse-failure` (an unrelated dashboard/eval fix)'s quality gate,
candidate #3 (`test_restore_scroll_y_stale_invocation_overwrites_later_scroll`) recurred a
fourth time, logged as O-14 in `docs/dev/diagnosis/ux-scroll-position-flake.md`. New this
time: a stash-based A/B confirmed it is unrelated to that branch's own diff (fails at the same
rate with the diff entirely absent), and the process check found no orphaned same-project
server (ruling out O-12's specific second-occurrence vector) but did find genuine concurrent
load from an unrelated project's python processes on the same machine — widening "resource
contention" to a cross-project vector, not just an orphaned sartor server or deliberate `-n 2`.

Candidate #5 (`test_surgical_refinement_network_failure_surfaces_error_with_retry`) also
recurred once, in the same gate run (not under deliberate `-n 2` this time — a plain serial
`pytest -m ux` run), and **passed cleanly on an immediate isolated rerun** — the first
isolation data point for this candidate (previously "not yet reproduced in isolation"); still
one sample, not a diagnosis.

**Owner direction (2026-07-29): this item must be solved before the v1.1.0 cut.** Item 10
(`chore/release-v1.1.0`) now lists `19` in `depends_on` to make this explicit and enforced by
the schema's sequencing semantics, rather than left as a same-priority parallel `open` item.

### 2026-07-29 — promoted to epic, split into 5 children, per explicit owner direction

Owner confirmed (on `chore/ux-flake-epic-split`, handling the `fix/eval-judge-parse-failure`
handoff's recommendation) that this item's own "explicitly not one mechanism" framing above
should become 5 separately tracked children rather than one sprint branch: items 27-31, one per
candidate in the "Explicitly not one mechanism" list above (27 = candidate 1 / mode C's own
residual, 28 = candidate 2 / O-13, 29 = candidate 3 / O-12+O-14, 30 = candidate 4 / keyboard
reorder, 31 = candidate 5 / network-failure retry). This item's `kind` changed to `"epic"`;
`refs` trimmed to the diagnosis doc only since the per-test-file refs now live on the relevant
child. Per schema §4, this epic cannot close while any child is non-terminal — item 10's
existing `depends_on = [3, 6, 7, 9, 19]` therefore still gates the v1.1.0 cut correctly on all
five investigations closing, with no further edit needed there. Next step (not decided this
branch): which child to instrument first — a separate decision, deferred to whichever session
opens the first `fix/*` branch against one of these children.

### 2026-07-30 — child 27 closed as already-resolved (stale filing, not new work)

`fix/ux-mode-c-scroll-residual` found that candidate 1 (item 27) had already been root-caused
and fixed on a separate branch, `fix/ux-scroll-wizard-rail-flake` (merged `27d349b`/`90e495d`,
2026-07-26) — three days before this epic's own filing (2026-07-28) and four before the split
(2026-07-29). Neither filing cross-referenced that dossier. See item 27's own Updates for the
full evidence chain and live re-verification. Epic 19 stays open — items 28-31 remain
non-terminal — but the "oldest, best-understood" candidate closed with no code change, not by
being solved on this branch.

### 2026-07-30 — cross-item review (owner-directed pause on the per-item approach)

`fix/ux-scroll-flake-cross-item-review` read all three scroll-family diagnosis docs together
(the original, item 27's own, and item 29's own) rather than continuing item 29 in isolation.
Finding: item 29's dossier had inferred its `291`/`306` landing values might be the
already-fixed mode-C/D anchoring mechanism (item 27) bleeding into a different test — that
inference is **falsified by dated git evidence**, not merely unconfirmed: the anchoring fix
(`27d349b`, 2026-07-26) predates every capture it was applied to by 2-4 days, and was
independently re-verified effective on the same day (2026-07-30) as this branch's own campaign.
A different, untested hypothesis (a transient max-scroll clamp hit while the corpus DOM is
still mid-render) fits the observed values better and comes with a concrete next instrument.
Full detail: `docs/dev/diagnosis/ux-scroll-flake-cross-item-review.md`. No item closed; item 29
gets a corrected, sharper next step (see its own Updates); items 28/30/31 unchanged.

### 2026-07-30 — child item 29 closed (mechanism observed, two-phase fix landed)

`fix/ux-restore-scroll-y-resource-contention` round 3 closed item 29: the writer behind the
O-12/O-14 family was the user-select tail's stale smart-landing (tab flip + wizard smooth
scroll) plus that smooth animation surviving an explicit tab switch — geometry, not
restore-logic, end to end. Epic children remaining: 28 (has a concrete inherited first
check — see its Updates), 30, 31. The O-8 `#panel*` visibility-timeout load class recurred
once during this branch's gate (test_compose_skills_card_drop_persists, 2/2 clean isolated)
— logged as the known class, no new item.

### 2026-07-31 — child item 28 closed (not reproduced, 24-run campaign)

`fix/ux-compose-reload-scroll-restore` instrumented the previously-bare
`test_compose_reload_preserves_scroll_position` (geometry read + scroll-spy stack, new dossier
`docs/dev/diagnosis/ux-compose-reload-scroll-restore.md`), confirmed by direct code read that
item 29's fix does not reach this call site, then ran a 24-iteration campaign under the same
`-n2`-within-suite vector that elevated item 29's own target test to 25%: zero failures, fully
invariant geometry every run. Owner-directed close on that evidence — not proven fixed, not
proven absent; disclosed confounds on record in the dossier's `## Acceptance bar`. Epic
children remaining: 30, 31.

### 2026-07-31 (same day, cont'd) — child item 30 closed (capability-proven mechanism, fixed)

`fix/ux-keyboard-reorder-timeout` first found the item's own filing had drifted: the
`wait_for_load_state` specificity was an unsourced narrowing one document downstream of the
original record, which said only "a plain Playwright 30s timeout" — no traceback for the
failure exists anywhere in the repo. Wide instrument (all three `_wait_settled` sub-waits, full
network census) never caught a live recurrence in 7 baseline runs, but found one reach
consistently ~15-20x every sibling's cost on every run. Two pre-registered deterministic
capability probes: the Compose-cascade-retry candidate came back dead (a code-read correction —
its failure paths don't recurse, confirmed empirically); the live-preview-iframe candidate was
confirmed — a stalled iframe load reproduces the exact symptom, a genuine `networkidle`
`TimeoutError` at ~31s, at the exact flagged call site. An app-side alternative (cancel the
iframe nav on leaving Step 4) was investigated and rejected (no existing mechanism reaches
wizard-step transitions; would trade away a plausible pre-load benefit for no product-side win).
Fixed in the harness: `ui_pages/wizard_compose.py::_wait_settled` bounds the pre-drain wait to
5s instead of leaving it open to Playwright's 30s default; the real settle gate is unchanged.
Verified against the proven mechanism (not just the repro) and a full clean `pytest -m ux` run.
Not claimed as confirmed proof of item 30's one historical sample's cause — no artifact from
that sample survives to check — but the demonstrated vulnerability with the identical symptom
is closed. Dossier: `docs/dev/diagnosis/ux-keyboard-reorder-timeout.md`. Epic children
remaining: 31.

### 2026-07-31 (same day, cont'd) — child item 31 closed, epic 19 closed (last child)

`fix/ux-surgical-refinement-network-retry-flake` first corrected this epic's own filing: the
"-n 2 contention" attribution on item 31's first occurrence was an unsourced downstream
narrowing (added by this epic's own split filing, `6bb7d47`) — both surviving artifacts confirm
plain serial runs, the same drift shape item 30 found for `wait_for_load_state`. A direct code
read of `onUserSelect`/`setStatus` (`static/app.js`) produced a specific candidate mechanism —
a stale async tail's `setStatus('READY')` clobbering a more meaningful status set while it was
still in flight — and a deterministic `page.route()` capability probe confirmed it on the first
run, reproducing the exact historical pill text (`"ready"`) byte-for-byte; a reverse control
confirmed the race is necessary, not just sufficient. Two-phase fix (owner-approved, same
pattern item 29 used): an app-side `_statusGen` generation guard (mirrors item 29's own
`_navGen`) plus a harness settle contract (`UserPicker.SELECT_READY`, mirrors `data-compose-ready`)
so `UserPickerPage.select()` waits for the real cascade instead of just the `<select>` value.
One collateral regression (item 29's own `test_smart_landing_tail_defers_to_user_navigation`,
which relied on the old narrow contract to hold part of the cascade open on purpose) found and
fixed. Full `pytest -m ux` clean (136 passed, 2 xfailed, zero reruns); full gate green. Dossier:
`docs/dev/diagnosis/ux-surgical-refinement-network-retry-flake.md`.

**Epic 19 closes here — item 31 was the last open child.** Final disposition across all five:
27 already-fixed-before-filing (no code change); 28 not-reproduced (owner-directed close); 29
mechanism observed, two-phase fix; 30 capability-proven mechanism, harness fix; 31
capability-proven mechanism, two-phase app+harness fix. The epic's own original framing —
"explicitly not one mechanism, do not conflate them" — held throughout: five independent
investigations, five different dispositions, zero shared root cause. Unblocks one of item 10's
five `depends_on` entries (still gated on 3, 6, 7, 9).

### 2026-08-05 — REOPENED (child 30 recurred in CI)

Status `closed` → `open`. Child **30** recurred in CI on PR #102 five days after its
closure, with a captured instrument artifact showing a 30s timeout while every quiescence
signal read ready — a mechanism the 2026-07-31 fix does not cover. See item 30's
2026-08-05 update for the raw evidence.

The `resolution` line above is left unedited as the record of what was believed on
2026-07-31. Reading it now, the disposition mix is itself the finding: of five children,
**27** was already fixed before it was filed, **28** was closed as *not reproduced* (not
proven fixed), and **30** was closed on a fix for *a* vulnerability with a matching symptom
that its own text admitted was "not confirmed as the historical cause." Only **29** and
**31** were closed on an observed-and-reproduced mechanism.

So three of five closures rested on something weaker than "we saw this fail, we fixed that,
it stopped failing" — and the one that came back is one of the three. That is a
**systematic** weakness in the closure bar, not bad luck on a single item.

**Consequence for item 10** (`depends_on = [3, 6, 7, 9, 19]`): the v1.1.0 release chain is
gated on 19 again. This is not a scheduling technicality — it is the correct signal, and it
should not be routed around by re-closing 19 without evidence.

### 2026-08-06 — the closure-bar's `verified_by` artifact now exists (`feat/flake-rate-measurement`)

**Owner-decided next branch after C-11/C-12 landed: build the instrument that can
produce a falsifiable rate, not another investigation.** `scripts/flake_rates.py` +
the committed store at `docs/dev/flake-rates/` now extract true per-test, per-attempt
failure rates from CI job logs — the thing every prior measurement on this epic (the
~42% figure above, item 44's ~67%, the 64%/11-run measurement) had to reconstruct by
hand, and each of which is separately marked unusable now. **This branch measures; it
does not diagnose or close anything.**

First backfill, 30 real CI runs (2026-08-03 → 2026-08-06, 233 pytest sessions, all
reconciled): **exactly 4 tests failed at least once.** Two are this epic's own
territory:

- **Item 44's test** (closed 2026-08-04, not a child of this epic but the epic's
  guardrail names it) — 21/48 attempts failed, 11 distinct SHAs, but the failures
  **cleanly stop at the fix's own landing**: every one of the 15 runs since
  `fix/ux-scroll-spy-overlapping-refresh` merged is clean (zero reruns, zero
  failures); every one of the 15 runs before it shows a rerun or a 3/3 exhaustion.
  Independent confirmation the fix held, from data outside the closure's own PR.
- **Item 30** (this epic's own reopened child) — a previously unfiled third
  occurrence found (2026-08-03, four days after its "fix," two days before the known
  PR #102 recurrence) — see item 30's own 2026-08-06 update for the citation.

The other two (`tests/test_wiki_freshness_gate.py` — a real, non-flaky merge-block on
a specific historical commit, not relevant to this epic; and item 46's already-known
sample, independently reproduced) are outside this epic. Full breakdown, per-test
rates, and the store's own stated limits: `docs/dev/flake-rates/README.md`.

**What this does not do:** set a threshold, propose a fix, or argue any item should
close. The instrument is a `verified_by`-shaped artifact for whichever branch next
picks up item 30 or a similar recurrence — it does not spend that artifact here.

### 2026-10-02 — child 30 re-measured; 19 stays open (`chore/release-v1.1.0`, E1 pre-flight)

The owner asked for 19 to be resolved **with evidence** before the v1.1.0 cut. The
measurement (the 2026-10-02 `flake_rates collect` shard `985e9282` (held uncommitted for slimming, item 144); detail in item 30's 2026-10-02 update):
- **Child 30:** 5/153 failed attempts (3.3%), including two occurrences not filed before
  (08-11, 09-03). The last one was 2026-09-03.
- **Since then:** 0 in 47 runs, with no code change on the path. At the measured rate that
  streak has about a 21% chance by luck alone.
- **Item 44's test** (`test_scroll_spy_attributes_overlapping_refresh_corpus_calls`): all 21
  failures are dated 08-03/08-04, before its fix, and there are none after it. That
  independently confirms the 08-06 finding.

**Verdict:** there is no falsifiable `verified_by` for 30, so 19 cannot close on this
evidence. Per C-7, the way forward is a `fix/*` branch for item 30, with a diagnosis
dossier as its first commit. The owner decides that next step at the E1 decision point.

### 2026-12-10 — the owner's pick: a `fix/*` branch for item 30 (`chore/board-picks-2026-12`)

The owner chose "fix/* branch for item 30" from the three options in `docs/dev/diagnosis/owner-options-2026-12.md`
(the page recommended setting the epic to `watching`; the owner did not take that). This is the decision the
2026-10-02 update left open.

- The branch was not started on `chore/board-picks-2026-12`. The epic stays `open`.
- The summary said "CLOSED." while the status was `open`; it now says what is true.
- For whoever takes the branch: the options page put the campaign at 3.3% per attempt, and on 2026-10-15 the owner
  had chosen to stop at Phase A. This pick supersedes that. Neither figure was re-measured here.
- Checked on this branch: `scripts/work_items.py` requires only that a `depends_on` id exists, so nothing in the
  script makes item 10 wait on this epic's status.

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:21 UTC: "Keep open, item 30 fix next". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded only. Item 30's fix is not in this session's approved plan and was not started.

### 2026-12-17 -- set to `watching` on `chore/run-loop-2026-12-17` (unattended run, unit `picks`)

Owner, scope sitting of 2026-12-16 (session `dba396da`), question dialog: "19 watching, 50 deferred". This reverses
the 2026-12-13 pick "Keep open, item 30 fix next". The row is `docs/dev/diagnosis/board-reduction-options-2026-12-16.md:47`.

Re-checked on this branch with `grep '^status'` over the files carrying `epic = 19`: 27, 28, 29, 31 `closed`; 30, 57,
222 `watching`. No child is open. The epic keeps its `guardrail`, which `watching` allows for a reopened item. Item
30's fix, if it is taken up, would reopen the epic.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-19` (round 1, "The owner's picks, 2026-12-18"): "Close before the cut if nothing recurs" (rec.).
- **Run:** M ("epic 19's close"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
