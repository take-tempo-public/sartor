# Diagnosis — the torn-read test's control arm fails on CI when the naive writer does not tear

> **Status:** hypothesis only for *why* the control misses on CI. What is proven: it misses there
> (O-1), and it did not miss in 300 local calls (O-3). The change on this branch removes the
> control's dependence on timing; it does not rest on the unproven mechanism.
> **Branch:** `fix/torn-read-control-arm` (item 46). Test-only: `tests/test_hardening.py`.

---

## Symptom

`tests/test_hardening.py::TestWriteContextAtomic::test_reader_never_observes_a_partial_file`
fails on CI's py3.13 leg with `AssertionError: harness never reproduced a torn read`. It is the
test's control assertion, not the one about `write_context_atomic`. It has turned three PRs red
on branches that touch neither the test nor `hardening.py`.

---

## Observed

- **O-1. The failure on PR #246, read from the job log on 2026-12-12.**
  `gh run view 48928429342 --log-failed`, job "Lint, type-check, test (py3.13)":

  ```
  platform linux -- Python 3.13.18, pytest-9.2.0, pluggy-1.7.0
  tests/test_hardening.py:1704: in test_reader_never_observes_a_partial_file
      assert naive, "harness never reproduced a torn read — the assertion below proves nothing"
  E   AssertionError: harness never reproduced a torn read — the assertion below proves nothing
  E   assert []
  ============ 1 failed, 4741 passed, 24 skipped in 67.12s (0:01:07) =============
  ```

  So the naive arm's list of torn reads was empty: 40 rewrites of a file of about 1 MB by
  `Path.write_text`, three readers polling, and no reader saw a partial file.
- **O-2. Earlier occurrences, cited and not re-read here:**
  `docs/dev/work/items/0046-torn-read-control-arm-ci-flake.md:15` (PR #99, run `30940947527`,
  py3.13 leg only, py3.11 and py3.12 green on the same commit) and `:111` (PR #216, run
  `48255618096`, as the handoffs record it).
- **O-3. Locally the control never misses.** A scratch loop called the test's own harness,
  `TestWriteContextAtomic._torn_reads`, with the test's own naive writer 300 times in one process,
  each on a fresh file, and wrote one line per call. The whole output is
  `docs/dev/diagnosis/torn-read-control-arm/before-300.txt`. Its first and last lines:

  ```
  python 3.13.14 Windows-11-10.0.26300-SP0 n=300
  DONE calls=300 misses=0
  ```

  Torn reads per call: minimum 33, median 48, maximum 59. This is Windows, one machine, no
  other load measured. It says the miss is not reproducible here on demand. It says nothing
  about Linux.
- **O-4. What the harness leaves to timing.** `tests/test_hardening.py:1664` (the writer sleeps
  0.002 s between rewrites), `:1680` (each reader sleeps 0.004 s between reads), and no step that
  makes a read fall inside a rewrite. Whether a read lands in the window between `write_text`'s
  truncate and the end of its write is decided by scheduling alone.

---

## Falsified

- **"The control can be made to miss on this machine by looping it."** 300 calls, 0 misses, the
  smallest count 33 (O-3). A local rate campaign is not a way to study this.

---

## Inferred

**Every entry below is a hypothesis, not a finding.**

- **I-1.** On the CI runner the rewrite of 1 MB completes faster than on this machine, so the
  truncate-to-rewrite window is short enough for all three readers to miss it 40 times in a row.
  **Not measured:** nothing here ran on Linux; the window's length on CI is unknown.
- **I-2.** Why the py3.13 leg and not py3.11 or py3.12: unknown. Three failures are too few to
  say the leg matters; it may be chance.
- **I-3. A consequence, if I-1 holds:** on such a runner the subject arm is also weak. If a
  plain `write_text` can go 40 rewrites unseen, a regression of `write_context_atomic` to a
  non-atomic write could go unseen on that run too. The control failing is the test saying so.
  Not measured.

---

## Falsification

The claim the change makes is narrow: **the control arm fails because nothing forces a read to
fall inside a rewrite, and it will not fail if something does.** It can be wrong in two ways, and
each has a check that can fail:

- **The changed control might pass for a reason other than a reader seeing a partial file.**
  Mutation A: with the reader's `JSONDecodeError` branch turned off, the control must fail.
  If it passes, the control proves nothing and the design is dead.
- **The subject assertion might have lost its meaning.** Mutation B: with the naive writer put
  in the subject arm, `assert not atomic` must fail. If it passes, stop.
- **The changed control might still miss.** 200 local runs of the changed test, 0 control misses
  expected; one miss kills the design. (This machine could not make the old control miss, so
  this is a weak check on its own; the two mutations carry the weight.)

No test that "fails on HEAD" exists for this defect, because the defect is a rate on a machine
this session cannot drive. That is stated, not worked around.

---

## The fix

`tests/test_hardening.py`, `TestWriteContextAtomic` only (commit `1cec6823`). No production code.

- The control writer does what `Path.write_text` does, truncate then write, in two halves. After
  the first half it holds the file, **once and for at most 10 s** (`_HOLD_S`), until a reader has
  reported a torn read. `_torn_reads` gained an optional `on_torn` callback for that; the readers
  and the hammer are otherwise as they were. The subject arm is unchanged.
- The control assertion and its message are unchanged. It now fails only if no reader reports a
  partial file while one is held in front of it for 10 s.

What the checks showed, all on 2026-12-12, local Windows, Python 3.13.14:

- **The hold path works when nothing else produces a tear.** On this machine the first half of
  a 1 MB write is slow enough that a reader sees it before the hold is reached, so the test
  itself does not exercise the hold here. A scratch probe did, with a payload small enough that
  the half-write is instant: 50 rounds of one held write against one polling reader. Its output
  is `docs/dev/diagnosis/torn-read-control-arm/hold-probe.txt`; last line:
  `DONE rounds=50 hold_engaged=49 released_by_reader=49 worst_hold_s=0.0146`. In the fiftieth
  round the reader saw the tear before the hold was reached.
- **Mutation A** (the reader's `JSONDecodeError` branch turned off): the test failed at the
  control, `assert []`, after one hold (`11.57s call`, `1 failed in 13.99s`). As predicted.
- **Mutation B** (a plain `write_text` in the subject arm): the test failed at the subject,
  `AssertionError: write_context_atomic exposed a partial file: ['Expecting value: line 1 column
  1 (char 0)', ...`, `1 failed in 3.11s`. As predicted.
- Both mutations were reverted with the same tool that made them; `git diff -- tests/` printed
  nothing afterwards.
- **200 runs of the committed test method in one process: 0 failures.** Output:
  `docs/dev/diagnosis/torn-read-control-arm/after-200.txt`, last line `DONE runs=200 fails=0`.

**Limits, stated:**

- Nothing here ran on Linux. The first evidence that the control holds on the CI runner will be
  CI itself.
- The control now proves the readers can see a partial file when one exists. It no longer
  proves they would catch a window as short as a real `write_text` leaves on a fast machine
  (I-3). Mutation B shows the subject arm catches a real `write_text` on this machine; on the CI
  runner that power is unmeasured, and the old control's failures suggest it is not total.
- The mutation checks are not committed tests. They were run by hand once.

---

## Acceptance bar

- Mutation A and mutation B each fail as predicted, are recorded here, and are reverted.
- 200 local runs of the changed test with 0 failures, no retry.
- The full gate passes with no `RERUN` line.
- **Not claimed:** that CI will never fail this test again. The bar for closing item 46 is the
  py3.13 leg over enough CI runs to mean something; this branch can only start that count.
