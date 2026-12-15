# A3 owner lines, for unit h

Lines from the frozen declared-not-filed blocks of `docs/dev/handoffs/run-queue-loop.md@0b449e16` that ask the owner to decide something. Unit h carries
each into the run handoff's owner list. Format: source line, the ask, the options the source gives.

- **:630** (session `c23c39fc`, unit a3-2): **a sixth merge-guard over-block, not among the five the owner
  accepted** (`docs/dev/tooling.md:100-114`). A path holding `~`, `*`, `?` or `$` is unreadable to the guard, so a
  merge after a `cd` to such a path blocks, Windows short names such as `PROGRA~1` included
  (`scripts/enforcement/guards/block_merge_to_main.py:178-179`). Accept and document it like the five, or narrow the
  guard? Belongs beside owner line 39 (`docs/dev/handoffs/handoff-ledger-shrink.md:130`, the merge guard's over-blocks), which stays open.

**Owner lines this file's verdicts depend on** (DUPLICATE rows point at them; unit h must carry them forward, or those
drops lose their home): 36 (`docs/dev/handoffs/handoff-ledger-shrink.md:127`), 37 (`:128`), 39 (`:130`).
