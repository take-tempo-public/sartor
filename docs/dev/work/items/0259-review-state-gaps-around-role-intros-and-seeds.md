```toml
schema = 1
id = 259
kind = "item"
title = "Review-state gaps: an imported role intro cannot be accepted, a role merge drops intros, and two paths ignore review state"
status = "open"
decision_owner = "agent"
branches = ["chore/run-d1-correctness", "chore/run-f1-followups"]
refs = [
  "blueprints/corpus/experiences.py",
  "blueprints/applications.py",
  "scripts/export_corpus_seed.py",
  "docs/dev/diagnosis/run-d1-correctness/summary59.md",
  "docs/dev/diagnosis/run-d1-correctness/intro69.md",
  "docs/dev/diagnosis/run-d1-correctness/skills240.md",
  "docs/dev/handoffs/run-d1-correctness.md",
]
summary = "Left: a role merge drops the other role's intros and Summary. A proposal waits for the owner's pick."
```

Filed on 2026-12-28 on `chore/run-d1-correctness`, at the close-out of run `d1-correctness`, on the owner's pick
"Bundle into 4 items (Recommended)" (question dialog, 2026-12-28). It bundles lines 5 and 9 of part 1 of
`docs/dev/handoffs/run-d1-correctness.md` as that handoff stood at `8bb894b1`.

## Read, not run

Every point below was read in the code by a unit of run `d1-correctness` and was not reproduced. Each is a
hypothesis until it is seen (charter C-7).

1. **An imported role intro cannot be accepted from the page.** It is stored waiting for review, and the role card has
   no Accept for it, so it never reaches Compose or a résumé. The old Summary text that item 59's fix keeps as a
   pending variant is in the same position. (unit `summary59`)
2. **Merging two roles drops the source role's intros and its Summary** (`merge_experience`). (unit `summary59`)
3. **`/recommend-experience-summaries` stages intros on `is_active` only,** so another application's unreviewed intro
   reaches the selector, which can recommend one the person cannot pick. (unit `intro69`)
4. **`scripts/export_corpus_seed.py` (`_skill_row`) drops a skill's review state,** so an eval seed imports pending and
   retired skills as accepted. (unit `skills240`)

## What would close it

For each point: a reproduction first, then the fix or a written reason it does not hold. Points 1 to 3 were
recommended before the alpha. Point 4 matters before run C uses an exported seed. Point 2 changes what a merge keeps,
so the owner sees the proposed behaviour before it is built.

## Updates

**2026-12-29, run `f1-followups`, unit `intro259`: point 1 is done.** A pending role intro shows `Pending` and `Accept`
on its role card, and once accepted Compose offers it. The cause was wider than filed: an opened card listed no intros
at all, pending or not, because the list was asked for before it was on the page (since `598aef8d`). Both are fixed.
"Accept all pending" leaves intros alone on purpose. Three browser tests in
`tests/ux/regression/test_20261229_accept_pending_role_intro.py`; the evidence, and three smaller findings, are in
`docs/dev/diagnosis/run-f1-followups/intro259.md`. Points 2 to 4 are unit `review259`'s, so the item stays open.

**2026-12-29, run `f1-followups`, unit `review259`: points 3 and 4 are done, point 2 waits on the owner.** The
recommend route stages only the intros Compose offers for that application. A seed export carries a skill's retired or
pending state, and the import reads it; a seed exported earlier needs exporting again. Point 2 is confirmed: a merge
loses the merged-in role's intros and its Summary (a strict expected failure in
`tests/test_corpus_merge_and_retire.py`). `merge_experience` is unchanged. What a merge would keep is proposed, for the
owner to pick, in `docs/dev/diagnosis/run-f1-followups/review259.md`.

### 2026-12-29 -- found beside the points (run `f1-followups`, unit `closeout`)

1. **Seen:** the corpus banner says "Your career corpus is ready." while an imported intro waits for review. The
   pending counts cover bullets and titles only.
2. By reading: "Accept all pending" leaves a pending intro, and its message does not say so.
3. By reading: the intro text boxes have no accessible name.
4. By reading: a merge is refused only when a generated run used the role, so an application still being composed loses
   the intro it had picked from the merged-in role.

Detail: `docs/dev/diagnosis/run-f1-followups/intro259.md` and `review259.md`.
