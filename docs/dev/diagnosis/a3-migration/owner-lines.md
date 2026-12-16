# A3 owner lines, for unit h

Lines from the frozen declared-not-filed blocks of `docs/dev/handoffs/run-queue-loop.md@0b449e16` that ask the owner to decide something. Unit h carries
each into the run handoff's owner list. Format: source line, the ask, the options the source gives.

- **:630** (session `c23c39fc`, unit a3-2): **a sixth merge-guard over-block, not among the five the owner
  accepted** (`docs/dev/tooling.md:100-114`). A path holding `~`, `*`, `?` or `$` is unreadable to the guard, so a
  merge after a `cd` to such a path blocks, Windows short names such as `PROGRA~1` included
  (`scripts/enforcement/guards/block_merge_to_main.py:178-179`). Accept and document it like the five, or narrow the
  guard? Belongs beside owner line 39 (`docs/dev/handoffs/handoff-ledger-shrink.md:130`, the merge guard's over-blocks), which stays open.

- **:1109** (session `item194-findings-1-2`, unit a3-3): **tighten the certification-year cap for the top tier?**
  `logistics-driving-lead` dates all four credentials 2011, the year of its first role, including a Dispatch
  Coordinator Certificate for a supervisor role that starts in 2018. The cap rules allow it; the source calls
  tightening it the owner's call. The observation is on item 194 (`docs/dev/work/items/0194-eval-dataset-v1-finish.md:64`).
  Options the source gives: tighten the cap for the top tier, or leave it.

**Owner lines this file's verdicts depend on** (DUPLICATE rows point at them; unit h must carry them forward, or those
drops lose their home): 36 (`docs/dev/handoffs/handoff-ledger-shrink.md:127`), 37 (`:128`), 39 (`:130`).
