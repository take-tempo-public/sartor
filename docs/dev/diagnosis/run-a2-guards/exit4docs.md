# Run a2-guards, unit exit4docs

Branch `chore/run-a2-guards`. The run's brief is `docs/dev/diagnosis/run-a2-guards.md` (unit 10). Item 224.

**State: done.** A docs edit the owner approved on 2026-12-21 (item 224's Updates).

- **Before:** close-out step 4 listed `ci_wait`'s exits 0, 3, 1, 8 and 2 in both copies
  (`docs/dev/maintainer-lane.md:79`, `docs/dev/AGENT_HANDOFF_TEMPLATE.md:375-380`). The code also returns 4
  (`scripts/ci_wait.py:123`, `EXIT_BASE_NOT_MAIN`, "NOT GREEN - base is not main", returned at `:638` before anything
  is watched).
- **Dossier first:** `docs/dev/blast-radius/run-a2-guards.md`, rows 34 to 43, naming the template (a gated surface)
  before its edit. The `require-consumer-enumeration` guard let the edit through on that section.
- **The edit:** one clause, the same words in both copies, between exits 1 and 8: "**4** a pull request whose base
  is not `main`, so no required check will ever report on it: not green, and nothing is watched". The template
  wraps it over three lines; the lane keeps its one-line step.
- **Checks:** `tests/test_close_out_copies_in_step.py`, `tests/test_verify_doc_template.py`,
  `tests/test_doc_lints.py`, `tests/test_n1_pipeline.py`: `171 passed`. No red-first test: this unit fixes no guard,
  and the copies test compares commands, not prose (its own docstring), so it cannot see this clause either way.
  **Unenforced, stated:** nothing checks that the docs' list of exits matches `ci_wait.py`'s.
- **Not edited:** merged handoffs (records). A handoff is checked against the template as it was at its own stamped
  commit (`docs/dev/prov/SPEC.md` section 4), so none starts failing. This run's handoff reproduces the new text.
- Item 224: an Updates entry; status unchanged, the owner's choice among its options still open.
