```toml
schema = 1
id = 212
kind = "item"
title = "Extraction retries report no cached tokens, and pair prompts may carry no handles for the leak guard"
status = "open"
decision_owner = "agent"
branches = ["chore/session-wrap-2026-12-11"]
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
