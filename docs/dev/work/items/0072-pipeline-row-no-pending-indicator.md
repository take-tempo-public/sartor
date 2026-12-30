```toml
schema = 1
id = 72
kind = "item"
title = "Pipeline rows have no pending-proposals indicator -- the removed panel's pill has no equivalent"
status = "closed"
decision_owner = "user"
branches = ["chore/run-f1-followups"]
refs = [
  "docs/dev/blast-radius/prior-apps-pipeline.md",
  "docs/dev/blast-radius/run-f1-followups.md",
  "docs/dev/diagnosis/run-f1-followups/pipeline72.md",
  "static/app.js",
  "ui_pages/selectors.py",
]
summary = "At-a-glance pending-review discoverability regressed -- count is still reachable in the detail modal, not on the row."
resolution = "Restored on the owner's pick: a Pipeline row shows 'N to review' when proposals wait; the roster route counts them in one grouped query."
verified_by = [
  "tests/test_users_routes.py::TestCandidateRoster::test_applications_carry_their_pending_proposal_count",
  "tests/ux/regression/test_20261229_pipeline_row_pending_count.py",
]
```

**Filed per the A4 dossier's own `## Deferred` #3, tracked here rather than
left to rest only in the dossier.** `feat/prior-apps-pipeline` (Epic A, sprint
A4) removed the Applications panel and its `.application-card-pending` pill
(`PriorApps.PENDING_PILL`, `ui_pages/selectors.py`, removed by that branch's
row 6). The Pipeline board that replaced the panel as the sole surviving
surface has no equivalent — `_renderPipelineRow` shows status, company, title,
and date, but not a pending-proposals count.

**Nothing is unreachable.** The underlying value (`runs[].pending_proposals`)
is still returned by the API and still visible once a candidate opens the
detail modal for a given application — this is a discoverability regression,
not a data-loss one. Before this branch, a user scanning the Applications list
could see which applications had unreviewed proposals without opening
anything; after, they have to open each application's modal to find out.

**Scope note.** The A4 sprint brief was "remove the panel, rewrite
`activate()`" — adding a new indicator to `_renderPipelineRow` (plus its own
selector, plus a new UX regression assertion) is feature work beyond that
scope, which is why A4 deferred it rather than building it inline.

**Candidate shape, not evaluated or endorsed:** a small badge or count on the
Pipeline row driven by the same `pending_proposals` field the modal already
reads, with a new selector (e.g. `Pipeline.ROW_PENDING_COUNT`) and a UX
assertion exercising it.

## Updates

### 2026-08-09 — filed at `feat/prior-apps-pipeline` close-out (Epic A, sprint A4)

Filed per the dossier's own `## Deferred` #3, which named this gap and said
"worth a work item at epic close if the owner wants parity restored." Filed
now, at sprint close, rather than waiting — `decision_owner = "user"` because
whether to restore this parity (and in what shape) is a product/UX call.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-72` (round 1, "The owner's picks, 2026-12-18"): "Restore it" (rec.).
- **Run:** F1/F2, per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-29 -- restored and closed (run `f1-followups`, unit `pipeline72`)

Built on the owner's pick above, "Restore it". A row whose application has pending proposals shows "N to review", the
text the removed badge had; a row with none shows nothing. The browser test accepts the proposals and sees the badge
go from 2 to 1 to gone.

**Correction to the filing.** "Still visible once a candidate opens the detail modal" was wrong. The API returns the
count there, but `git grep pending_proposals -- static` found nothing at `0f7dc092`: since `3cfb98da` the count was
shown nowhere in the page. The summary above is left as filed. The detail window still doesn't show it.
