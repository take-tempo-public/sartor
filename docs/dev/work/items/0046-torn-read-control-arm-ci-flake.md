```toml
schema = 1
id = 46
kind = "item"
title = "CI flake: test_reader_never_observes_a_partial_file's control arm fails when the naive writer doesn't tear"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-19"]
refs = [
  "tests/test_hardening.py",
  "https://github.com/take-tempo-public/sartor/actions/runs/30940947527/job/92098846975",
]
summary = "Control assertion (`assert naive`) is itself a timing race; a quiet runner completes write_text between reader polls."
verified_by = [
  "tests/test_hardening.py::TestWriteContextAtomic::test_reader_never_observes_a_partial_file",
  "CI: 107 green ci.yml runs after #248 merged (2026-12-12T10:43Z) up to 2026-12-21, and no failed run naming this test (gh run list; gh run view --log-failed on the 5 failures)",
]
resolution = "The control holds the file half-written until a reader sees the tear (1cec6823, #248). No CI failure of this test since."
```

Observed 2026-08-04 on PR #99 (`feat/consumer-enumeration-gate`). The py3.13 leg of
the `quality` job failed; py3.11 and py3.12 passed on the **same commit, same
workflow run**.

```
tests/test_hardening.py:1041: in test_reader_never_observes_a_partial_file
    assert naive, "harness never reproduced a torn read — the assertion below proves nothing"
E   AssertionError: harness never reproduced a torn read
E   assert []
1 failed, 2196 passed, 6 skipped in 45.13s
```

**Not the subject arm.** `assert not atomic` — the real invariant, that
`write_context_atomic` never exposes a partial file — did not fire. What failed is the
**control**: `_write_naive` (a plain `path.write_text`) was supposed to produce at least
one `JSONDecodeError` in a concurrent reader, and produced none. The test correctly
refuses to report a vacuous pass, which is good design; the control is simply a race in
its own right.

**Mechanism (inferred, not proven):** `_torn_reads` has the writer sleep 0.002s and each
reader sleep 0.004s (`tests/test_hardening.py:1001,1017`). On a fast, unloaded runner a
small-payload `write_text` can complete entirely between two reader polls, so no reader
ever samples a half-written file. Nothing establishes a minimum payload size or forces
interleaving. **Not verified** — no instrumented run was made; this is a code read.

**Attribution — why this is not PR #99's doing:**

- `hardening.py` and `tests/test_hardening.py` are **not in that branch's diff**
  (`git diff --name-only origin/main..HEAD`, 26 files, neither present).
- The identical commit passed the same job on **py3.11 and py3.12**.
- The full gate, including this test, passed **locally on Python 3.13.14** — the same
  version as the failing leg — with zero reruns.

**Rerun masking is not a factor either way:** `--reruns` is enabled only for the CI `ux`
tier (`pyproject.toml:94-95`); the `quality`/`gate` pytest is strict single-attempt. So
this was one honest attempt that failed, not a rerun-exhausted lottery.

**Deliberately not fixed here.** A robust control would need a real change of shape —
retry the naive harness N times before failing, force interleaving, or grow the payload
past a page boundary so a partial write is unavoidable. That is its own `fix/*` with a
C-7 dossier and an instrumented reproduction, not a same-branch patch on a governance
change. Do **not** paper over it by deleting or weakening the control assertion — the
control is the only thing that makes the subject assertion mean anything
(`tests/test_hardening.py:1029-1032` says so explicitly).

Escalation signal: if this blocks a second PR, it stops being a watch item and gets its
own investigation. One sample so far.

## Updates

### 2026-08-04 — filed during feat/consumer-enumeration-gate (CI observation on PR #99)

### 2026-08-06 — independently reproduced by the flake-rate instrument; still n=1

`feat/flake-rate-measurement`'s 30-run backfill (2026-08-03 → 2026-08-06) parsed the
same run this item already cites
([`30940947527`](https://github.com/take-tempo-public/sartor/actions/runs/30940947527))
and independently arrived at the identical result: `tests/test_hardening.py::
TestWriteContextAtomic::test_reader_never_observes_a_partial_file`, py3.13 leg only, 1
of 1 attempts failed. **This is cross-validation of the parsing instrument against a
known artifact, not a new occurrence** — no second failure of this test appears
anywhere in the 30-run window (which spans both before and after this item's own
2026-08-04 filing date). The item's own escalation signal ("if this blocks a second
PR, it stops being a watch item") has not fired. No status change.

### 2026-08-12 — second member of the class observed (`feat/interrogative-prompt-witness` gate run)

`tests/ux/regression/test_20260708_busy_states_and_chip.py::test_restore_scroll_y_loses_to_post_restore_growth`
failed its own control arm under full-suite load — `assert filler_present,
"growth trigger didn't fire -- experiment invalid, not a defect finding"`
(`[chip2-experiment] before=300 after=300 filler_present=False`) — during a
`python -m scripts.gate` run whose diff touched only hooks/enforcement (no
app or JS code). 5/5 isolated re-runs pass on the same tree; the same gate
run also produced item 62's documented XPASS flip in the same file. Same
shape as this item's original finding: the control assertion is itself a
timing race under load. No mechanism authored on that branch (declared,
C-11): the right fix — skip-vs-fail semantics for an invalid experiment
arm, or a load-tolerant trigger wait — is a deliberate design choice for
the UX-flake cluster (46/47/62), not a drive-by edit from a hooks branch;
an always-skipping experiment silently rots, which is presumably why the
author made invalid-experiment a FAILURE.

### 2026-12-11 — blocked PR #246; the escalation signal above has fired

PR #246 (`chore/session-wrap-2026-12-11`, a branch that changes docs, work items,
flake-rate data and a handoff, and no code) went red on the required check "Lint,
type-check, test (py3.13)", CI run `48928429342`:

```
FAILED tests/test_hardening.py::TestWriteContextAtomic::test_reader_never_observes_a_partial_file - AssertionError: harness never reproduced a torn read — the assertion below proves nothing
1 failed, 4741 passed, 24 skipped in 67.12s
```

The py3.11 and py3.12 legs passed on the same commit (`55557425`) in the same run.
`python -m scripts.ci_wait 246` exited 1 and the PR was not merged on that run.

Counting PRs this test has turned red: #99 (this item's filing, run `30940947527`),
#246 (above), and PR #216 (run `48255618096`, py3.13 leg, green on attempt 2) as the
handoffs record it; the #216 run was not re-read for this entry and was never written
on this item before now. All three are the py3.13 leg only. That is past this item's
own line, "if this blocks a second PR, it stops being a watch item".

**No mechanism authored on that branch (declared, C-11).** The owner's approval covered
recording this here and in the handoff; a change to the test was not in scope. The
status is left at `watching` for the same reason; the next session should move it to
`open` and take it. What a fix has to decide is unchanged from the 2026-08-12 entry:
the control arm must tear on demand (a writer the test makes slow on purpose, so the
reader cannot miss the window) instead of hoping the runner is slow enough. Why only
py3.13 loses the race is not known; nobody has measured it.

### 2026-12-12 — taken; measured locally first (`fix/torn-read-control-arm`)

The owner put this in scope on 2026-12-12 ("Item 46 torn-read test"). Status moved to `open`.
Dossier: `docs/dev/diagnosis/torn-read-control-arm.md`.

- **The PR #246 failure was read from the job log** (run `48928429342`, py3.13 leg, Linux):
  `assert []`, so no reader saw a partial file in 40 rewrites.
- **Locally the control does not miss:** 300 calls of the test's own harness with its own naive
  writer, 0 misses, between 33 and 59 torn reads per call (Windows, Python 3.13.14; the output
  is `docs/dev/diagnosis/torn-read-control-arm/before-300.txt`). So the miss cannot be studied
  here by looping, and why the CI runner misses stays a hypothesis.
- **Changed, test only:** the control writer truncates and writes as `write_text` does and holds
  the file half-written, once and for at most 10 s, until a reader has reported a torn read. The
  subject arm is unchanged.
- **Checked:** with the reader's torn-read branch turned off the control fails; with a plain
  `write_text` in the subject arm the subject assertion fails; both reverted. 200 local runs of
  the changed test, 0 failures. A probe with a small payload shows the hold engaging and being
  released by the reader (49 of 50 rounds, longest hold 0.015 s).
- **Not shown:** anything on Linux. Whether the subject arm would catch a non-atomic write on a
  fast CI runner is unmeasured; the old control's failures suggest not always.
- **Stays open.** What would close it: the py3.13 leg green on this test over enough CI runs to
  mean something. Proposed `verified_by`, for the owner or a later session once that count
  exists: `tests/test_hardening.py::TestWriteContextAtomic::test_reader_never_observes_a_partial_file`
  with the run ids.

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:22 UTC: "Move to watching". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Done: status is now `watching`.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-fixed` (round 1, "The owner's picks, 2026-12-18"): "Close all" (rec.). This item is on the card's list ("Close as already fixed").
- **Run:** A1, close as fixed (unit `closes`), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-20 -- closed (run `loop-2026-12-19`, unit `closes`)

The owner's pick `a1-b-fixed`: "Close all" (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, "Close as already fixed"; recorded on this item by unit `picks`). Re-read at `223050db`. Where a bullet says the test fails, that was run with the fix mutated out in memory (the repo untouched). Evidence: `docs/dev/diagnosis/run-loop-2026-12-19/closes.md`, "Item 46".

- The bar this item set on 2026-12-12, the py3.13 leg green over enough CI runs: 116 `ci.yml` runs after #248, 107 green on attempt 1, 4 cancelled, 5 failed on mypy with 0 log lines naming this test.
- Mutation: with the subject's `write_context_atomic` swapped for a plain `write_text`, the test fails (`write_context_atomic exposed a partial file`).
- Not seen: whether every one of those runs was on a tree holding the fix; the subject arm's power on a fast Linux runner.
