```toml
schema = 1
id = 230
kind = "item"
title = "The call-log rejection field: an untested keyless row, unverified subkey coverage, and a nameless validator error"
status = "watching"
decision_owner = "agent"
branches = ["chore/a3-frozen-lines-migration"]
refs = [
  "docs/dev/work/items/0203-call-log-omits-why-a-reply-was-rejected.md",
]
summary = "Item 203's rejection field: no test for a keyless row, unchecked subkey coverage, no guard name on a ValueError."
```

Filed 2026-12-15 by unit a3-3 of run `loop-2026-12-15`, from three frozen declared-not-filed lines. Item 203
(closed) built the field; its closing fixed none of these.

## Seen (carried, not re-run)

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:761 (session `corpus-prompt-field-issuer`): **No test pins the call-log row for a keyless client inside a parse loop** (the wiki sentence about it was verified by reading the code).
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:728 (session `call-log-rejection-reason`): **Not verified:** `_PROMPT_SUBKEYS` covers every prompt skeleton (the implementer read the skeletons of the untyped fields, not every template); behaviour on a pydantic release below 2.12 (2.12.5 is installed; the helper cannot raise either way).
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:727 (session `call-log-rejection-reason`): **Known gap in the new field:** a custom `ValueError` from a model validator (for example the `ClarifyResponse` composition rules) records only an empty path and `value_error`, with no guard name. In the item 203 file.

## What it means

Watching. None is a known fault in use. The first to act on is the missing test for a keyless client inside a
parse loop. The other two are worth settling when the rejection field is next touched.

## Updates
