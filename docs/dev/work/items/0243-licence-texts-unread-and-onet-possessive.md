```toml
schema = 1
id = 243
kind = "item"
title = "The DDaT ladders and the OGL v3.0 text are unread, and live prose uses the O*NET name in the possessive"
status = "watching"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-19"]
refs = [
  "docs/dev/eval-redesign-design.md:617",
  "docs/dev/eval-redesign-design.md:731",
  "docs/dev/handoffs/run-loop-2026-12-18.md",
  "docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md",
]
summary = "Read the other DDaT ladders and the OGL text before relying on them; check the O*NET possessive rule and its 5 uses."
```

Filed on 2026-12-20 on `chore/run-loop-2026-12-19` (unattended run `loop-2026-12-19`, unit `file`), by the owner's
pick `a1-b-file` "File them in run A", quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md` (line
245). The line is `docs/dev/handoffs/run-loop-2026-12-18.md` part 1 line 61, quoted: "**Before relying on them:** the
DDaT ladders other than software developer and the OGL v3.0 text are unread; the O\*NET name may not be used in the
possessive, and other prose in the repo may still use it (a grep would show). Item 194 findings 1 and 2 session
[1037]".

## Seen (2026-12-20, read at `ddb7e65a`)

- **Unread, as the repo records it:** `docs/dev/eval-redesign-design.md:617` ("Only the software-developer ladder was
  read"; "The OGL text, the download file and every role's ladder except software developer ... were not read") and
  `:731`. Nothing in the repo records a later read.
- **The grep the line asked for**, `git grep -F "NET's"`, outside the handoffs (records, not rewritten):
  - `docs/dev/eval-redesign-design.md:504`, `:538`, `:733`
  - `docs/dev/work/items/0183-eval-dataset-v1.md:40`
  - `evals/golden/golden-v1/manifest.json:1641`, inside a cell's `evidence` string ("not by O*NET's ranking"); a golden
    manifest, so a change there is a dataset edit, not a wording fix.

  51 handoffs repeat one carried line holding the possessive; they are records.
- **Not found:** where the possessive rule comes from. The line states it; this unit did not trace it.
  `docs/dev/eval-redesign-design.md:504-506` lists the terms "as the page states them", ending "and follow its
  trademark rules", which it does not quote. That the rule is one of those trademark rules is a guess. Confirm it
  from the source before changing any prose.

## Where it goes

Run M, "Release readiness": "licences" (the program doc, "The program as revised, 2026-12-18 (current)"). The owner's
pick `a1-licence`: "Read and check in run M".

## Updates

### 2026-12-20 -- filed on `chore/run-loop-2026-12-19` (unit `file`)
