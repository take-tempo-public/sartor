```toml
schema = 1
id = 105
kind = "item"
title = "Corpus import produced bullets and skills but no education entries"
status = "open"
decision_owner = "agent"
branches = ["docs/container-persistence-guidance", "fix/education-import", "feat/education-import-review"]
refs = [
  "corpus_to_json_resume.py:906",
  "blueprints/corpus/_shared.py:270",
  "onboarding/corpus_import.py",
]
summary = "Merged (#264). The second education call was measured: the role shift stays (30% against 45%). The owner picks next."
```

**Observed by the owner during a live import** (2026-09-02, macOS native install). Bullets
and skills imported correctly. Education did not appear.

**Two rival explanations, not yet distinguished** — the owner explicitly flagged this as
unresolved: either the source document's education section was never parsed, or it was
parsed and never persisted through the import path.

**Distinguishing evidence needed** (do not fix before collecting it, C-7): whether education
rows exist in the DB at all, versus reaching the proposal/review stage and being dropped
there. Instrument the import run; do not reason from the code alone.

**Candidate mechanism — HYPOTHESIS, not a finding.** `Education` is documented in two places
as lacking the pending-review/curation lifecycle the other corpus entities carry:
`corpus_to_json_resume.py:906` ("`Education` (db/models.py) has no pending-review/curation
lifecycle") and `blueprints/corpus/_shared.py:270`. If the import flow routes everything
through proposal-and-review, an entity with no review lifecycle is the right shape to be
silently dropped while bullets and skills — which have one — come through. **This is
read-from-code plausibility about a run nobody has inspected.** It is exactly the kind of
plausible mechanism C-7 exists to stop being treated as the diagnosis.

**Good signal worth keeping:** bullets and skills landing clean narrows this to something
specific to education rather than a broken import path.

## Updates

### 2026-09-02 — filed at owner request during a live install session

Owner's words: "not sure if it just wasn't parsed or missing from import." Filed as a thing
to verify, not a defect with a known cause.

### 2026-12-13 -- traced stage by stage; no fix built (`fix/education-import`)

Owner's scope, 2026-12-12: "Item 105 education import". Trace and evidence: `docs/dev/diagnosis/education-import.md`;
the committed trace is `tests/test_education_import_trace.py`. Only the committed synthetic résumé was used, and no
model was called.

- **The question the item asks is answered: parsed, and never stored.** The parser keeps the Education section, and
  the section is in the text the extraction call receives. That call's instructions say to ignore education, its
  answer has two parts (roles and skills), and nothing after it handles education. An upload wrote one role, two
  skills and no education row, even with a model answer that carried education.
- **The candidate mechanism above is falsified.** Education is not dropped at review; it never reaches it.
- **The one import path that writes education** is the config's `education_summary`, which a new profile starts
  with empty.
- **No fix was built.** Owner, question dialog, 2026-12-12, for a trace that shows the fix needs a prompt change or a
  new flow: "Stop that branch, report (Recommended)". The dossier lists three ways to close the gap and the decision
  each needs: the extraction call also returns education (a prompt change, a version bump and an eval run); a
  deterministic step that stores the parsed section as one row (rows would be live without review); or leave the
  import and say plainly that education is added by hand.
- **Not run:** a `.docx` or `.pdf` résumé. The owner's own import of 2026-09-02 was not inspected.
- **Stays open**, waiting on the owner's choice of fix.

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:25 UTC: "Build in this run". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". It matches the plan approved for this session: the build is the session's last branch, `feat/education-import-review`.

### 2026-12-13 -- built, as an open PR for the owner to read (`feat/education-import-review`)

Owner's picks (question dialog, 2026-12-12): "Extraction returns education (Recommended)", "Add a review state (Recommended)", "Approve up to $2", "Leave those two as open PRs (Recommended)".

- **Built.** The extraction call returns education (`extract_resume`, `onboarding/extract_experiences.py`); the import stores each entry as a row waiting for review (`_insert_pending_education`, `onboarding/corpus_import.py`; migration `0017` adds `is_pending_review` and `source`); the Career corpus tab lists them with Accept and Reject. A pending or rejected row reaches no prompt, résumé or seed export. Consumer list, written before the first edit: `docs/dev/blast-radius/education-import-review.md`.
- **A behaviour change beyond the item, declared.** The prompt builder (`db/build_context.py`) used to read every education row, retired ones included. A rejected import row is a retired row, so it now reads accepted, active rows only. A row retired by hand therefore also stops reaching the prompt; the rendered résumé already left it out.
- **A side effect on roles, measured and not removed.** On the committed `pm-senior` résumé the call moved two roles' bulleted scope lines into the role intro in 1 of 8 calls with the old prompt, 8 of 8 with the first new arrangement and 5 of 12 with the committed one. Education was correct in all 34 calls of the new code. Table, method and spend (about $0.30 of the $2): `evals/TUNING_LOG.md`. **For the owner:** accept the shift, or take education out of this call (a second call, or a deterministic read of the parsed section).
- **Not done.** No eval suite covers the call (its catalog entry waits on item 184). No `.docx` or `.pdf` résumé and no real résumé was run. Lines under an education entry (coursework) are not carried. Pending and retired skills still reach the prompt (`db/build_context.py`, the `Skill` query); not this item.
- **Stays open:** the PR is the owner's to read and merge.

### 2026-12-16 -- the PR above has merged (`chore/close-run-loop-2026-12-16`)

PR #264 (`feat/education-import-review`) merged on 2026-12-14T01:35:24Z as `61716c5c` (`gh pr view 264`), so the
line "the PR is the owner's to read and merge" above is out of date. The board-reduction report recommends closing
(`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:51`). The owner chose to leave that pick for a later
sitting. Status unchanged.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-105` (round 1, "The owner's picks, 2026-12-18"): "A second short call for education" (differs). The doc: "A new LLM call kind: a `PROMPT_VERSION` bump, a catalog entry, a paid before-and-after check; it must land before the calibration".
- `a2-105` (round 2, "Round 2 picks, 2026-12-18"): "Run B and C, $3 cap".
- **Run:** B ("the second education call (105)") and C ("105's check"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-27 -- the second education call was measured and parked (run `b-evalprep`, unit `edu105`)

The record is `docs/dev/diagnosis/run-b-evalprep/edu105.md`; `evals/TUNING_LOG.md` has the corrected rate.

- The picked fix (`a1-105`) was built and measured on the committed `pm-senior` résumé. Education was right in 70 of 70
  calls. The role lines still moved into intros in 21 of 70 calls, against 32 of 71 with the shipped prompt. The plan
  said to park if the shift remains, so nothing was committed but the record.
- The earlier figure for the pre-education prompt, 1 of 8, was a small sample. That prompt moves the lines in about 3
  calls of 10.
- All 106 moved lines are word-for-word copies of a line the source bullets, so code could put them back without a
  model call. Not built.
- The built code is `git stash` entry `4bd59e24585c3f1b4ba6b4b0995fc97626c93514`, on the owner's clone only. Two
  neighbouring tests fail on it and its docs are not written.
- Spend: $1.1627 of the $3 shared with run C.

**Waiting on the owner:** put the lines back in code (recommended), take the second call as built, both, or accept the
shift. A prompt change, if chosen, lands before run C's calibration.
