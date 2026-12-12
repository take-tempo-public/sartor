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

_Filled in after the checks above have run._

---

## Acceptance bar

- Mutation A and mutation B each fail as predicted, are recorded here, and are reverted.
- 200 local runs of the changed test with 0 failures, no retry.
- The full gate passes with no `RERUN` line.
- **Not claimed:** that CI will never fail this test again. The bar for closing item 46 is the
  py3.13 leg over enough CI runs to mean something; this branch can only start that count.
