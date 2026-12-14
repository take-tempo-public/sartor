```toml
schema = 1
id = 212
kind = "item"
title = "Extraction retries report no cached tokens, and pair prompts may carry no handles for the leak guard"
status = "closed"
decision_owner = "agent"
branches = ["chore/session-wrap-2026-12-11", "chore/extraction-cache-and-pair-handles", "chore/later-run-picks"]
resolution = "Both observations were explained on 2026-12-12 and need no fix. The two analyzer.py comments now state the per-model cache minimum; the judge-caching idea is item 220."
closure_exception = "Owner, decisions page, 2026-12-13: 'Fix comments, file the judge idea, close'. A comment fix has no test that would fail without it."
refs = [
  "docs/dev/diagnosis/extraction-retry-rate.md",
  "docs/dev/work/items/0203-call-log-omits-why-a-reply-was-rejected.md",
  "analyzer.py:_parse_or_retry",
]
summary = "Split from item 203, neither examined: 0 cached tokens on extraction retries; pair prompts may ship no handles."
```

Split from item 203 on 2026-12-11 at the owner's direction ("close 203 and file new item with 2 new issues"). Both were seen on 2026-12-09 by a read-only look at the 2026-11-01 calibration sweep's logs and recorded as **not verified**. Nobody has examined either since. The evidence and counts are in `docs/dev/diagnosis/extraction-retry-rate.md`.

## 1. Extraction rows report no cached input tokens (look at this first)

- **Seen:** all 41 extraction rows in the sweep, first-pass and retry, report 0 cached and 0 created input tokens.
- **Against it:** a code comment says the retry hits the prompt cache.
- **Not known:** why. Candidates nobody has tested: the extraction prompt is below the model's minimum cacheable length; the cache marker is not on the block the retry repeats; the retry changes a prefix; the fields are not read back for this call kind.
- **Why first:** if retries really pay full input price, that is a cost in every run that rejects a reply, and the paid calibration run (item 194) is the next large one.
- **How to look, with no model call:** read the request the extraction call builds (where the cache marker sits, how long the cached prefix is) and the rows already in `logs/llm_calls.jsonl` from 2026-12-10, which include 64 rejected-and-retried rows. Compare against a call kind whose rows do show cached tokens.

## 2. Pair prompts may carry no corpus handles

- **Seen:** 0 of the 4 pair fixtures in the sweep had a rejection.
- **Not known:** whether the pair prompts ship any corpus handles. If they ship none, the handle-leak guard has nothing to match for them, and "no rejection" does not mean "no leak".
- **How to look, with no model call:** build the pair prompts from the committed fixtures and search them for handle strings.

## Done when

Each observation has a dossier entry saying what was seen (with its citation) and either a fix with a test, or a recorded reason it needs none.

## Updates

### 2026-12-11 -- filed on chore/session-wrap-2026-12-11

Filed from item 203's "Two things the same look saw and did not examine". Nothing was examined in filing it. The candidate causes under 1 are guesses and are labelled as such.

### 2026-12-12 -- both looked at on chore/extraction-cache-and-pair-handles, no model call

Evidence, outputs and citations: `docs/dev/diagnosis/extraction-retry-rate.md`, section "2026-12-12".

- **Both questions were already answered when this item was filed.** The first by item 137's Finding 3 (2026-10-19) and `docs/dev/architecture.md:748`; the second, for the sweep's four pairs, by `docs/dev/diagnosis/extraction-placement-handle-leak.md:134` (2026-12-10). The split from item 203 did not look there.
- **1. Cached tokens: the cause is request length.** Haiku 4.5's minimum cacheable length is 4,096 tokens (the provider's prompt-caching page, read 2026-12-12). Every extraction request since 2026-12-10 is 1,998 to 2,953 input tokens. Across the whole call log, 0 of 437 extraction rows under 4,096 tokens show cached tokens and 38 of 43 at or above it do, so the cache marker works when the request is long enough. Retries on Haiku pay the full input price: 66 retry rows and 100,625 input tokens since 2026-12-10.
- **Reason it needs no fix:** a request under the minimum cannot be cached by moving the marker, and padding it is not proposed. It reopens only if the Haiku pin moves (item 137; the minimum for Haiku 5.5 is 512).
- **2. Pair handles: all 36 pair fixtures ship handles and have the guard on** (6 to 21 handles each), as do all 96 cells. Reason it needs no fix: the thing feared is not the case.
- **Seen and proposed, not done:**
  - Two comments in `analyzer.py` (`:2056`, `:2470`) state the caching rule in a way that is false for the Haiku calls. A comment fix; not in this branch's scope.
  - The eval judge sends no cache marker. `judge_grade` is 84% of the Haiku input tokens since 2026-12-10 (984 rows, 9,674,752 tokens, each request over the minimum). Whether to restructure the judge request so the graded material is cached is the owner's call and needs a calibration check; it is not filed as its own item.
- **Stays open** until the owner says whether the two proposals are filed, done or dropped. The "done when" above is otherwise met: each observation has a dossier entry with its citation and a recorded reason it needs no fix.

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:29 UTC: "Fix comments, file the judge idea, close". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded only. The two comment lines in `analyzer.py` are not edited, the judge idea is not filed and the item is not closed in this session: the owner's answer on scope left items 212 and 206 for a later run.

### 2026-12-13 -- the pick carried out: comments fixed, the judge idea filed, closed (`chore/later-run-picks`)

Owner, decisions page, saved 2026-12-13 11:29 UTC: "Fix comments, file the judge idea, close". Owner, question dialog,
2026-12-13, on the overnight run's scope: "Small picks and free reads".

- **The two comments** are docstring text in `analyzer.py`, in `_call_llm_streaming` (the cache-minimum sentence) and
  `_parse_or_retry` (the retry sentence). Each now says the minimum is per model and that a Haiku 4.5 request under
  4,096 tokens is not cached. No prompt text changed, so `PROMPT_VERSION` is unchanged; `ruff check` passes on the file.
- **The judge idea** is item 220, filed `deferred`: it needs a calibration check and a paid run, both the owner's.
- **Closed on the owner's pick,** with a `closure_exception` in place of `verified_by`: nothing here can be re-run to
  show a comment is right.
- **Not gated.** This branch's tree has not passed `python -m scripts.gate` (see the handoff written on this branch).
