# Diagnosis — internal handles ship in clarify reasoning and recommend rationales (item 205)

> **Status:** the leak is measured, not caused here: the model writes the handles. This file
> records where they sit in their sentences, which decides what a deterministic strip can do.
> **Branch:** `fix/handle-strip`

---

## Symptom

Item 205: in the golden-v1 calibration run of 2026-12-10, `clarify.reasoning` carried `q1`-style
handles in 40 of 132 cells (182 handles), and one cell shipped 7 handles in its `recommend`
rationales after a retry leaked again.

---

## Observed

- **The user sees `clarify.reasoning`.** `static/app.js:1585-1590` puts it into a
  `div.clarify-reasoning` above the analyze-time questions, and `static/app.js:3514-3519` does the
  same for the iteration questions. Item 205 listed this as not known.
- **The questions are not numbered on screen.** `static/app.js:1592-1620` renders each question's
  text and a Scope or Experience badge; the `q` id goes only into `data-qid`. So a reader cannot
  map "q4" to anything they see.
- **Where each leaked handle sits.** A scratch script (session scratchpad, `b/measure.py`) read the
  leak report kept in every record of `evals/results/calibration-2026-12/` (gitignored; one report
  per fixture) and classified each handle by its place in the 100-character snippet the report
  kept. Output, `b/measure.log`:

  ```
  findings in scope: 189
  clarify.reasoning {'paren-label': 16, 'paren-only': 158, 'bare': 5, 'paren-cut': 3} cells: 40
  recommend.bullets.recommendations[].rationale {'paren-only': 7} cells: 1
  ```

  The 182 `clarify.reasoning` handles match item 205's count.

- **What each class looks like** (snippets as kept by the report):
  - *paren-only*, 165 handles: "Two additional scope probes (q4, q5) clarify the degree of
    stakeholder ownership"; "Four of five questions (q1, q2, q3, q5) are EXPERIENCE_PROBE";
    "design reviews and debugging (b301), firmware scripting in Python (b302)". Removing the whole
    parenthesis leaves a sentence that reads.
  - *paren-label*, 16 handles: "(q1 experience_probe)", "(context_probe, q1)", "(q1–q4)". Removing
    the handle leaves "(experience_probe)" or "(context_probe)"; a range "(q1–q4)" needs the whole
    parenthesis removed.
  - *bare*, 5 handles in 3 sentences: "q4 and q5 directly probe the two most severe gaps",
    "Question q5 clarifies the degree of informal leadership", "while q3 and q5 translate the JD's
    managed-services". Removing the handle breaks the sentence.
  - *paren-cut*, 3 handles in 1 sentence: "(q1, q2, q4 probe Terraform, Prometheus tuning, and
    scripting". The handles are the subject of the clause inside the parenthesis; removing them
    breaks it.

So **a strip that only deletes handles leaves 4 sentences in 4 of 40 cells that no longer read.**
That is the plan's stop rule for this branch: the alternatives are the owner's to pick.

- **The recommend rationale is shown too.** `blueprints/applications.py:2045` copies each
  `rationale` into `llm_recommendations`, and `static/app.js:9588-9591` renders it on the Compose
  experience card (`div.compose-exp-rationale`).

---

## The owner's choice (question dialog, 2026-12-14)

"Ordinals for bare question ids (Recommended)": delete parenthesized handle groups; replace a bare
question id with its position in words ("the fourth and fifth questions probe…"); leave a bare
handle that is not a question id as it is (none was seen).

## The design

A deterministic function in `hardening.py` (the deterministic side of the LLM boundary), called by
`analyzer.py` on the parsed reply before it returns, so every caller gets the cleaned text:

1. A parenthesis whose content is only handles and separators (commas, "and", "&", dashes,
   semicolons) is removed with the space before it.
2. A parenthesis holding handles plus one other word keeps the word: "(q1 experience_probe)"
   becomes "(experience_probe)".
3. A run of bare question ids, joined by commas or "and", with or without a "question(s)" word
   before it, becomes "the fourth and fifth questions"; capitalized at the start of a sentence. The
   same applies inside a parenthesis that holds more than one other word ("(q1, q2, q4 probe
   Terraform…)").
4. Handles are the ones the call shipped plus the reply's own question ids, minus tokens that occur
   in real source text, exactly as the leak guard reads them (`hardening.find_leaked_handles`).

No prompt text changes, so no `PROMPT_VERSION` bump. The reject-and-retry guard on rationales is
unchanged; the strip runs after it, on what would otherwise ship.

## Consumers (charter C-10)

Searched: `grep -rn -E "\bclarify\(|clarify_iteration\(|recommend_bullets\("` and the
`reasoning` / `rationale` keys over `*.py`, and `static/app.js`.

- `blueprints/analysis.py:472,500` (`clarify`) and `:798,877` (`clarify_iteration`): return
  `reasoning` to the page. Get the cleaned text. No change.
- `blueprints/applications.py:1998,2045`: persists `rationale` into `llm_recommendations`. Gets
  the cleaned text. No change.
- `static/app.js:1585-1590`, `:3514-3519`, `:9588-9591`: render the text. No change.
- `evals/runner.py:2108-2116` and `:469`: the item 140 leak report reads `clarify_reasoning` after
  `clarify()` returns, so from this change it measures the cleaned text, which is what ships. Its
  counts for `clarify.reasoning` will drop for that reason, not because the model leaks less. To
  be said in the CHANGELOG and on item 205.
- `evals/runner.py:1733` and `:1754` (`recommend_bullets`): the result goes into
  `capture["bullets"]`, which the same leak report reads. **Missed in the first version of this
  list and found by the reviewer:** its counts for the recommend rationales drop for the same
  reason. Said in the CHANGELOG, on item 205 and on the wiki page. The guard's rejection before
  the retry is still in the call log, so the model's own leak rate for rationales stays readable
  there.
- `evals/runner.py:1552-1565` (`clarify_iteration`), `evals/bootstrap.py:437-439`: get the
  cleaned text. No change.
- `demo_fixtures.py:158-208, 363`: the demo replies return before the model is called and hold no
  handles. Not stripped; no change.

## What was built and how it was checked

- `hardening.strip_prose_handles` (`hardening.py:2207`); `analyzer._strip_shown_handles` and
  `_strip_clarify_reasoning` (`analyzer.py:597`, `:634`), called at `analyzer.py:3273`
  (`clarify`), `:3411` (`clarify_iteration`) and `:4421` (`recommend_bullets`).
- `tests/test_handle_strip.py`: 27 tests, one or more per measured class, plus the three analyzer
  calls with `_parse_or_retry` patched. Written before the code; red by import error until
  `strip_prose_handles` existed (not run red separately). One test was wrong on first run (it left
  `q7` out of the handle set, which the analyzer always adds); the test was fixed, not the code.
- **Replay over the kept snippets** (scratchpad `b/replay.py`, output `b/replay.log`): each of the
  188 distinct snippets the leak report kept was run through the strip with its handles and
  `q1`-`q7` as question ids. `snippets: 188 changed: 188`, and 188 of 188 with `LEFT: []` (no
  handle left). All 187 distinct outputs were read by hand; each reads as a sentence, apart from
  the report's own cuts at the snippet edges. Example of a bare id: "operating context—q3 clar…"
  became "operating context—the third question clar…".
- The handle-guard, clarify, recommend, eval-runner and demo test files with the new file:
  `455 passed in 19.24s`.
- Limit: the snippets are 100 characters, not whole fields, so a sentence shape that never fell
  inside a snippet was not replayed.

### The review, and what it changed

One read-only Sonnet reviewer, told to refute, reasoned (it had no shell) nine findings. Each
input was then run (scratchpad `b/probe.py`); all held:

| Input | Before the fix | After |
| --- | --- | --- |
| `The q1 probe covers tools.` | `The the first question probe…` | `The first question probe…` |
| `our questions q4 and q5 probe` | `our the fourth and fifth questions probe` | `The fourth and fifth questions probe` |
| `Four of five questions (q1-q4) are…` | unchanged: the guard's tokenizer sees no handle in an ASCII range | `Four of five questions are…` |
| `gaps (see q4)` / `(e.g., q4)` | `gaps (see)` / `(e.g.)` | `gaps` / removed |
| `(q1 context probe)` | `(the first question context probe)` | `(context probe)` |
| `(q4, q5) probe scope.` | ` probe scope.` | `The fourth and fifth questions probe scope.` |
| `word(q1)word` | `wordword` | `word word` |
| `e.g. q4 probes scope` | `e.g. The fourth question…` | `e.g. the fourth question…` |

Also fixed: a question with no id now keeps its place in the count, and a duplicated id takes
its first place (`analyzer._strip_clarify_reasoning`). Found while fixing: "(q1–q3, 80% mix)"
became "(the first question–the third question, 80% mix)", and the first fix for "(see q4)"
dropped "(60%)" from two measured passages ("probes (q1–q3, 60%)"). The parenthesis is now taken
part by part: a comma-separated part that is only handles goes, and a lone pointer word ("see",
"e.g.") goes with it. Finding 7 (the eval's recommend capture) is under Consumers above.

After the fixes: `tests/test_handle_strip.py` has 54 tests, `54 passed`; the replay's 188 outputs
are identical to the first replay's (`diff` of the two `OUT:` lists: no lines); the related test
files: `482 passed in 18.37s`.

---

## Falsified

- *(none yet)*

---

## Inferred

- The model refers to questions by id because the prompt shows it the ids. Not checked against the
  prompt text on this branch, and not to be fixed here: a prompt change needs a paid probe.
