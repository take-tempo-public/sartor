# Implementer report — item 202, the study field and the issuer in `<candidate_profile>`

> **Branch:** `fix/corpus-prompt-field-issuer`, cut from `main` at `a2edc24`.
> **Work item:** 202. **Evidence and consumer list:** `docs/dev/diagnosis/corpus-prompt-field-issuer.md`.
> **Not done here, by brief:** the paid A/B, the full gate, push, PR, merge.

---

## Commits

| Commit | What |
|---|---|
| `6e95aae` | Diagnosis: `## Observed` (prefix printed for seven golden seeds, no model call), consumer list |
| `9f7e16f` | Red tests, committed failing (14 failed, 40 passed) |
| `5f20de8` | The change, `PROMPT_VERSION` bump and prompt-lock refresh |
| `73e9147` | Diagnosis: before/after prefix diff |
| `6022b4b` | Item 202 update, TUNING_LOG entry, CHANGELOG, new deferred item 204, BOARD |

---

## What changed, per file

- `db/build_context.py` — `_education_line(ed)` and `_certification_line(c)` format one row each (the text
  `_synthesize_resume_markdown` printed after `- `, unchanged). `_synthesize_resume_markdown` now calls them, and
  `build_context_set_from_db` adds `candidate["education_lines"]` and `candidate["certification_lines"]` (lists of
  strings, one per row, same order as the résumé text). `certifications` (names) and `education_summary` (institutions
  joined by `"; "`) are unchanged.
- `analyzer.py` — in `_stable_user_prefix`, when `certification_lines` is present and non-empty, `<candidate_profile>`
  prints `Certifications:` then `- <line>` per entry in place of `Certifications: <names>`; the same for
  `education_lines` and `Education:`. Absent or empty: the old line, byte for byte. Each key replaces only its own line.
  `PROMPT_VERSION` `2026-10-17.2` → `2026-12-10.1`, in the same commit.
- `evals/prompt_hashes.json` — refreshed with `python -m scripts.prompt_lock --write` (version label only; no system
  prompt hash changed). `--check` exit 0.
- `hardening.py` — `CandidateInfo` gains `education_lines` and `certification_lines` as `NotRequired[list[str]]`.
- `json_resume.py` — new `education_study_type(entry)`: the field to show, or `""` when `area` already names it.
  `education_position_text` uses it. Rule, as stated in the docstring: `studyType` is dropped when its casefolded,
  whitespace-collapsed text occurs in `area`'s casefolded, whitespace-collapsed text as a whole run, the characters on
  each side being neither a word character nor a dot. An empty `area` drops nothing; `area` is never changed; the
  returned field is stripped, never re-cased.
- `pdf_render.py` — `_register_date_range_global` also registers `education_study_type` as a Jinja global (both persona
  render paths call it).
- `personas/bundled/{classic,spacious,modern,tech}.html` — each reads the field through
  `{% set study = education_study_type(ed) %}` instead of `ed.studyType`.
- Tests: `tests/test_json_resume.py` (`TestEducationFieldNotRepeated`, plus `import pytest`), `tests/test_pdf_render.py`
  (`test_field_shown_exactly_when_the_joiner_shows_it`, `test_doubled_field_renders_once`),
  `tests/test_corpus_mode_prompt.py` (`TestCandidateProfileEducationAndCertifications`),
  `tests/test_build_context_db.py` (`TestCandidateProfileCarriesFieldAndIssuer`; the comment on the doubled row of
  `test_degree_and_field_text_equals_the_product_rendering` updated: it said the field prints twice).
- Docs: the two diagnosis files, item 202's update, new item 204, `docs/dev/work/BOARD.md`, `evals/TUNING_LOG.md`,
  `CHANGELOG.md`.

`evals/schemas/context_set.schema.json` is NOT changed: the `candidate` object has `"additionalProperties": true`
(`evals/schemas/context_set.schema.json:21-37`), so no blast-radius dossier was needed. No gated surface was edited.

---

## Red, then green

On `9f7e16f` (tests only), command
`python -m pytest -q -p no:randomly tests/test_json_resume.py::TestEducationFieldNotRepeated tests/test_pdf_render.py::TestEducationStudyTypeRender tests/test_corpus_mode_prompt.py::TestCandidateProfileEducationAndCertifications tests/test_build_context_db.py::TestCandidateProfileCarriesFieldAndIssuer tests/test_build_context_db.py::TestEducationAndCertificationLineEdges`,
exit 1, `14 failed, 40 passed`. The failures were the expected ones: the joiner returning
`B.S. in Computer Science — Computer Science` (4 rows and the markdown test), each persona counting
`Computer Science` twice (4), the prefix lacking the new lines (2 in `test_corpus_mode_prompt.py`, 1 in
`test_build_context_db.py`), and `KeyError: 'education_lines'` (2). Passing on that commit, as designed: the legacy and
pre-202 byte-identity tests, the distinct-field joiner rows, and the persona parity test.

On `5f20de8`: the twelve test files around the change, `481 passed, 4 deselected` (`-m "not slow"`), exit 0. Then the
step-4 run below.

---

## Checks (on `5f20de8`; the later commits change docs only)

| Check | Exit |
|---|---|
| `python -m ruff check .` | 0 |
| `python -m ruff format --check .` | 0 |
| `python -m mypy .` | 0 |
| `python -m scripts.prompt_lock --check` | 0 |
| targeted pytest (below) | **1**: `1 failed, 1268 passed, 1 skipped` |
| `python -m scripts.work_items board --write` / `check` (on `6022b4b`'s tree) | 0 / 0 |
| `python scripts/check_doc_links.py` (same tree) | 0 |

Targeted pytest: `tests/test_corpus_mode_prompt.py tests/test_build_context_db.py tests/test_prompt_hash_gate.py
tests/test_json_resume.py tests/test_pdf_render.py tests/test_render_parity.py tests/test_docx_to_persona_html.py
tests/test_ats_structure.py tests/test_corpus_to_json_resume.py tests/test_resume_date_formatting.py
tests/test_live_preview_route.py tests/test_frozen_composition_staleness.py tests/test_generator*.py
tests/test_golden_set.py tests/test_hardening.py tests/test_hardening_iteration.py tests/test_eval_runner.py
tests/test_seed_import.py tests/test_profile_edits_reach_context.py tests/test_skill_composition.py
tests/test_apply_chosen_summary.py tests/*_gate.py` (all seventeen `*_gate.py` files, including
`test_tree_walk_gate.py` and `test_xfail_controls_gate.py`).

**The one failure:** `tests/test_wiki_freshness_gate.py::test_this_repos_wiki_is_fresh_enough_to_merge`:

```text
wiki_freshness: STALE — 76 file(s) changed since the last ingest (>= 75-file block threshold).
```

Measured (script `i202/wikicount.py`, exit 0): the wiki-relevant drift since `docs/wiki/.last_ingest_sha`
(`619549a`) is 70 at `a2edc24` and 76 at this branch's head; the branch adds 10 relevant files (`analyzer.py`,
`db/build_context.py`, `evals/prompt_hashes.json`, `hardening.py`, `json_resume.py`, `pdf_render.py`, the four persona
templates). So the branch crosses the merge-blocking threshold. The remedy is `/wiki-self-update`, which runs model
subagents; this brief forbids any model call, so it was **not run**. The orchestrator owns it (the plan's step 4 "wiki
check").

No test under `tests/test_golden_set.py` and no golden manifest needed a change.

---

## Free end-to-end

Seven golden seeds, prefix before (on `a2edc24`'s code) and after (on `5f20de8`), whole-prefix line diff: only the
`Certifications:` and `Education:` lines change, 0 other lines (diff in the diagnosis file). The example seed's new
lines (medical-assistant-lead--medical-group):

```text
Certifications:
- Certified Medical Assistant Credential — Medical Assisting Certification Board, 2013
- Phlebotomy Certificate — Clinical Skills Council, 2013
Education:
- Certificate — Medical Assisting, Lakeshore Career College (2013)
```

None of the six other seeds shows doubled text, an empty part, a stray separator or `None`. Two seeds with no
certification keep the old empty `Certifications: ` line.

---

## Choices the plan did not specify

- **The dedupe rule's boundary.** A plain substring test would drop `CS` inside `B.S. Physics` and `A` inside `B.A.`
  (the cases item 196's review raised). The match must be a whole run bounded by neither a word character nor a dot.
- **Templates read a Jinja global, not an inline copy of the rule.** Jinja's `lower` is not `casefold`, and an inline
  regex in four templates would be four copies; one global keeps a single definition. Both persona render paths register
  it (`pdf_render.py`); no other code renders a persona.
- **`classic.html` changed, so generated companions regenerate.** `docx_to_persona_html.skeleton_version()` is a content
  hash of `classic.html`, so every generated companion is marked stale and is rebuilt on its next resolve (the designed
  path). A companion not yet rebuilt does not call the new global and keeps the old doubled rendering until then.
- **The markdown round-trip of a doubled row.** `json_resume_to_markdown` now writes the degree alone, so reading it back
  gives `area` only, no `studyType`. Accepted: the dropped text is inside `area`. Pinned by
  `test_markdown_carries_the_degree_once`.
- **The prefix format.** `Certifications:` / `Education:` with nothing after the colon, then one `- ` line per row; an
  empty list behaves as absent, so a candidate with no rows prints the old empty line.
- **`PROMPT_VERSION` date.** `2026-12-10.1`, the date of the owner's decision in the plan; the machine clock read
  2026-12-09.
- **`hardening.CandidateInfo`** gained the two keys as `NotRequired` (the plan named only `db/build_context.py`).

---

## Not verified

- The effect on any model output: no model call was made. The paid A/B is the orchestrator's; `evals/TUNING_LOG.md`
  carries the line `A/B result: pending (orchestrator)`.
- The full gate (`python -m scripts.gate`) and `pytest -m ux` were not run, by brief. The 4 `slow` tests
  in the first green run were deselected there, but the step-4 run did not deselect them.
- A real user's corpus with a doubled degree/field row was not looked at (no personal data read); no golden seed has one.
- Whether any user has retired education or certification rows (recorded on item 204, not fixed).
