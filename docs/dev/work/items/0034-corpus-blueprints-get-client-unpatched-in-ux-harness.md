```toml
schema = 1
id = 34
kind = "item"
title = "Corpus blueprints' _get_client is never patched in the UX test harness"
status = "closed"
resolution = "The UX harness stubs _get_client on every blueprint that binds it, the corpus ones included (tests/ux/stubs.py), and a test fails on a blueprint missing from that list. Read against the tree on 2026-12-13 (chore/later-run-picks); closed on the owner's pick 2026-12-14."
verified_by = [
  "tests/test_ux_stub_coverage.py::test_every_blueprint_binding_get_client_is_stubbed_in_the_ux_harness",
  "tests/test_ux_stub_coverage.py::test_the_walk_actually_finds_something",
]
decision_owner = "agent"
epic = 36
refs = [
  "blueprints/corpus/skills.py:29",
  "blueprints/corpus/proposals.py:22",
  "tests/ux/stubs.py:install_llm_stubs",
  "docs/dev/diagnosis/never-logged-call-kinds.md",
]
summary = "Closed: install_llm_stubs patches _get_client on 4 blueprints but not the corpus ones - real API risk if ever hit."
```

Found 2026-08-03 while diagnosing item 22 (`fix/never-logged-call-kinds`). `tests/ux/stubs.py::install_llm_stubs` patches `_get_client` to `lambda: None` on the analysis, generation, diagnostics, and applications blueprint modules — but `blueprints/corpus/skills.py` and `blueprints/corpus/proposals.py` each import `_get_client` at module load time, and neither is covered by any of those four patches.

This is a worse variant of the same shape as the (separately filed, prophylactically fixed) `draft_surgical_refinement` UX-stub gap: that one risks an uncaught `AttributeError`/500 against a `None` client. This one, on a developer machine with a valid `.api_key` present (confirmed the norm — this repo's own `CLAUDE.local.md` documents `.api_key` at the project root), risks a **real, billed Anthropic API call** the moment any future UX test drives `POST /api/users/<username>/skills/suggest-from-corpus` or the clarification-promotion route in `blueprints/corpus/proposals.py` — silently, with no test assertion pointing at cost.

Latent today: a grep of `tests/ux/` found no test currently reaching either route, so there is nothing to reproduce. Filed rather than fixed on the branch that found it, per one-item-per-branch discipline (item 22's own scope was the telemetry gap, not this).

## Updates

### 2026-08-03 — filed during fix/never-logged-call-kinds

### 2026-08-04 — folded into Final March epic A (sprint A3)

Sprint A3 (`feat/role-summary-drafting`) adds UX coverage in exactly the corpus
area this gap makes dangerous, so the fix — extending the `install_llm_stubs`
autouse `_get_client` patch to the corpus blueprints — is an explicit A3 step
before any new UX test lands. Latent until then; status stays watching.

### 2026-12-13 -- read against the tree: the fix is in (`chore/later-run-picks`)

Read for item 36's report (the entry there has the citations). `tests/ux/stubs.py:45-54` now lists the corpus
blueprints and `tests/test_ux_stub_coverage.py:90` fails on a blueprint missing from the list. Status left at
`watching`: closing it was not asked for. Proposed to the owner: close, with that test as `verified_by`.

### 2026-12-14 -- closed on the owner's pick (`chore/run-picks-2026-12-14`)

Owner, question dialog, 2026-12-14: "Close item 34". `verified_by` is the coverage test the 2026-12-13 read found.
