```toml
schema = 1
id = 202
kind = "item"
title = "The career_corpus block the product prompts read carries no field of study and no certification issuer"
status = "closed"
resolution = "The product prompts are shown the stored field of study and certification issuer in corpus mode (fix/corpus-prompt-field-issuer, PROMPT_VERSION 2026-12-10.1). A paid A/B of 16 runs showed no composite change. Closed on the owner's pick of 2026-12-13."
verified_by = [
  "tests/test_corpus_mode_prompt.py::TestCandidateProfileEducationAndCertifications::test_new_keys_replace_the_names_only_lines",
]
decision_owner = "user"
branches = ["fix/judge-source-field-issuer", "fix/corpus-prompt-field-issuer"]
refs = [
  "analyzer.py",
  "db/build_context.py",
  "docs/dev/diagnosis/corpus-prompt-field-issuer.md",
  "docs/dev/diagnosis/judge-source-field-issuer.md",
  "docs/dev/work/items/0196-judge-source-drops-study-field-and-issuer.md",
]
summary = "In corpus mode the product prompts read career_corpus, which has no study field and no cert issuer. Should it?"
```

Found while fixing item 196 (2026-12-09), by building the prompt prefix for a corpus-mode context with no model call (evidence and the script's output: `docs/dev/diagnosis/judge-source-field-issuer.md`).

- When `career_corpus` is populated, `analyzer._stable_user_prefix` sends `<career_corpus>` in place of `<resume>`, so the product prompts do not read `context_set["resume"]["text"]` at all in corpus mode. Item 196's fix therefore reaches the eval judge, the grounding and keyword checks and the fallback paths, and not the main product prompts.
- `<career_corpus>` carries no field of study and no certification issuer. `<candidate_profile>` carries certification names and institutions only.
- So the product model is never shown those two facts for a corpus-mode candidate. A résumé assembled from the database still prints them, because rendering reads the rows directly.

Open question for the owner: should the product prompts be shown the field of study and the issuer? It is a prompt-input change: its own branch, a consumer list for the block's builder, and an eval before and after. Whether the absence changes any output today was not measured.

Also observed on the same branch and not changed: the product rendering prints the field twice when a degree already names it ("B.S. in Computer Science" with field "Computer Science"), and the degree placeholder in `static/app.js` invites that input. No golden seed has that shape. Recorded in the same dossier.

## Updates

### 2026-12-09 -- filed on fix/judge-source-field-issuer

### 2026-12-10 -- built on fix/corpus-prompt-field-issuer; paid A/B pending

Owner decision (2026-12-10): yes, show the stored field and issuer. Built, status stays `open` until the owner closes it.

- `<candidate_profile>` now prints `Certifications:` and `Education:` followed by one line per row (`name — issuer, issued`; `degree — field, institution (dates)`) when the context carries the new `candidate["certification_lines"]` / `["education_lines"]`; legacy contexts keep the old lines byte for byte. `PROMPT_VERSION` is `2026-12-10.1`.
- The shared joiner prints a field the degree already names once, in every renderer.
- Evidence, the consumer list and a before/after prefix diff for seven golden seeds (only the two profile lines change): `docs/dev/diagnosis/corpus-prompt-field-issuer.md`. Implementer report: `docs/dev/diagnosis/corpus-prompt-field-issuer-implementer.md`.
- Not yet measured: the effect on outputs. The paid A/B is the orchestrator's (`evals/TUNING_LOG.md`, entry for `2026-12-10.1`).
- Follow-on, optional and deferred: item 204 (JSON Resume alignment, and retired education and certification rows reaching the context).

### 2026-12-10 -- reviewed, wiki pass, gate green, paid A/B run (orchestrator)

- Reviewer findings fixed in `46e6eeeb` (red tests) and `63cad259` (fold Unicode forms; skip blank profile lines).
- `python -m scripts.gate` passed on `fd8cecf5` (`python -m scripts.gate --result`: PASSED, exit 0, no rerun in the log).
- Paid A/B, 16 runs, $2.76 of a $3 cap: the composite did not move (3.79 before, 3.77 after, six cells); no rubric
  difference is larger than the spread between two runs of the same arm. Table and reading: `evals/TUNING_LOG.md`,
  entry for `2026-12-10.1`.
- Open observation, not settled: `analyze_extraction` was retried in 4 of 8 after-arm runs and 1 of 8 before-arm runs
  (the item 140 handle guard). Recorded on item 140 for its probe.
- Status stays `open` until the owner closes it.

### 2026-12-13 -- closed on the owner's pick (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:11 UTC: "Close". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Closed. The `verified_by` test was found by a search of `tests/` for the two new context keys and read by name and docstring; it was not run alone in this session (it runs in the gate). Still open elsewhere, not here: item 204, and the extraction-retry observation on item 140.
