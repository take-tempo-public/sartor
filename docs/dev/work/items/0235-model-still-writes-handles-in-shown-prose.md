```toml
schema = 1
id = 235
kind = "item"
title = "The model still writes internal handles in clarify reasoning and recommend rationales"
status = "deferred"
decision_owner = "user"
blocked_on = "the owner's approval of a paid before-and-after probe of a prompt change (item 140's probe cost $0.87)"
refs = [
  "docs/dev/work/items/0205-handles-ship-in-clarify-reasoning-and-recommend-rationales.md",
  "docs/dev/diagnosis/handle-strip.md",
  "docs/dev/diagnosis/board-reduction-options-2026-12-16.md",
]
summary = "Handles are stripped after parsing (item 205), but the model still writes them, so recommend pays a retry per leak."
```

Filed on 2026-12-17 on `chore/run-loop-2026-12-17` (unattended run, unit `picks`), by the owner's pick at the scope
sitting of 2026-12-16 (session `dba396da`), question dialog: "Close 205 + file remainder". The row is
`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:60`: "The remainder (the model still writes handles;
`recommend` pays a retry) as a new `user` item, `deferred` on a paid probe."

**What item 205 left open** (its 2026-12-14 entry, quoted): "the model still writes the handles, so `recommend` still
pays a retry when a rationale leaks, and the eval leak report now counts the cleaned `clarify.reasoning` and
recommend rationales (the call log still records each rationale the guard rejected). Changing the model's behaviour
needs a prompt change and a paid probe, which is the owner's call."

**The last measurement** (item 205, from the golden-v1 calibration run of 2026-12-10, `PROMPT_VERSION`
`2026-12-10.2`, assemble mode, 132 fixtures): handles in `clarify.reasoning` in 40 of 132 cells; 15 of 132 first
`recommend` replies rejected by the handle guard for a rationale. Not re-measured here.

**Before any prompt change:** its own branch, a `PROMPT_VERSION` bump in the same commit, and a paid before-and-after
probe. The spend is the owner's to approve.

## Updates

### 2026-12-17 -- filed on `chore/run-loop-2026-12-17`
