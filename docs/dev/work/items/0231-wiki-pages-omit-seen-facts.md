```toml
schema = 1
id = 231
kind = "item"
title = "Two wiki pages omit facts a session saw: the deterministic floor table and route-surface"
status = "watching"
decision_owner = "agent"
branches = ["chore/a3-frozen-lines-migration"]
refs = [
  "docs/wiki/pages/code-module-map.md:71",
  "docs/wiki/pages/route-surface.md",
]
summary = "code-module-map's deterministic-floor table lacks docx_to_persona_html.py; route-surface misses two users.py behaviours."
```

Filed 2026-12-15 by unit a3-3 of run `loop-2026-12-15`, from one frozen declared-not-filed line.

## Seen

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:760 (session `corpus-prompt-field-issuer`): **Standing wiki omissions left as they are:** `code-module-map`'s deterministic-floor table lacks `docx_to_persona_html.py`; `route-surface` does not list two newer `users.py` behaviours.

On this branch: `grep docx_to_persona_html docs/wiki/pages/code-module-map.md` finds nothing (the floor table is at
`:71`), while `docs/wiki/pages/deterministic-llm-boundary.md:13` lists the module. Which two `users.py` behaviours
`route-surface` lacks was not named in the source and is not checked here.

## What it means

Watching. Fold the fix into the next wiki pass that touches either page.

## Updates
