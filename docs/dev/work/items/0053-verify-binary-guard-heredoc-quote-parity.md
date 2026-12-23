```toml
schema = 1
id = 53
kind = "item"
title = "verify-binary-on-path false-BLOCKs on heredoc bodies containing prose quotes (quote-parity desync)"
status = "closed"
decision_owner = "agent"
refs = [
  "scripts/enforcement/guards/verify_binary_on_path.py",
  "docs/dev/handoffs/fix-plan-approval-marker-pr-merge.md",
]
summary = "Quote-parity tracker ignores heredoc semantics; prose quotes in a commit-message heredoc caused a live false-BLOCK."
resolution = "verify-binary-on-path no longer blocks a heredoc body holding prose quotes: a command it cannot model anywhere is passed over, as its fail-open rule says."
verified_by = [
  "tests/test_verify_binary_quote53.py",
  "docs/dev/diagnosis/run-a2-guards/quote53.md",
]
```

Observed live 2026-08-06 during `fix/plan-approval-marker-pr-merge` (the same
chain that shipped the guard one branch earlier): a
`git commit -m "$(cat <<'EOF' ...)"` invocation whose heredoc body contained
ordinary prose punctuation (`holds "HEAD is a genuine...`) desynchronized
`_split_top_level`'s quote-parity tracking, which then treated a later prose
word as an unresolved top-level command segment and blocked the whole commit
with `'genuine' not found on PATH`.

Worked around in-session per the guard's own documented false-positive
allowance (rephrase: `git commit -F <file>`), which is exactly the fail-open
posture the block message describes — so the defect costs an inconvenience,
not a wedge. Still a real defect: the guard's design contract is "when parsing
is uncertain, ALLOW", and a heredoc body is a case where its parser is
*confidently wrong* rather than uncertain. Candidate fix: detect a `<<`
heredoc operator in the segment and fail open on the entire remainder (the
existing docstring already lists heredocs as a fail-open family — the tracker
just doesn't implement that exclusion on this path). Small, testable against
the exact observed command shape; out of scope for the chain that found it.

## Updates

### 2026-10-22 -- second recorded recurrence (feat/eval-dataset-format, item 183)

A commit run as `git commit -m "$(cat <<'EOF' ... EOF)"` was BLOCKED with the whole message reported as a binary "not found on PATH". The message contained a single apostrophe ("the persona's own resume"). Same class as the first observation: the quote-parity tracker reads prose inside the heredoc body as shell. The guard's own text says to proceed on a false positive; the clean way through, used for every later commit on that branch, was to write the message with the Write tool and commit with `git commit -F <file>`. The candidate fix above (fail open on the remainder after a `<<` heredoc operator) is unchanged and still unbuilt.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-guards` (round 1, "The owner's picks, 2026-12-18"): "Yes, all, test first" (rec.).
- **Run:** A2 ("Guards"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

**Mapping basis, stated:** the card's id does not carry this item's number, and its text was not read (the run brief forbids reading the page). The doc's 2026-12-17 run A row groups "Guards that false-block or go quiet (53, 226, 227, 229, 234)" with the cards it waits on, `a1-guards` among them. That this card covers this item is this unit's reading of that row, not a quoted fact.

### 2026-12-21 -- reproduced from both observed messages and fixed red-first (run `a2-guards`, unit `quote53`)

The original commands are gone (the oldest transcript on the machine is 2026-12-09), but both commits were later made with `-F`, so their messages are in history: `b8ab857a` (2026-08-06) and `6e177c5b` (2026-10-22). Put back into `git commit -m "$(cat <<'EOF' ... EOF)"`, both block at HEAD and at the guard's creation (`ee2ee0f5`): `BLOCKED (verify-binary-on-path): 'genuine' not found on PATH.`, the first observation's message word for word. **Correction to the 2026-10-22 entry above:** the apostrophe was not the cause; the line alone is allowed. The cause in both is a pair of `"` in the body that spans a line break, inside `"$(...)"`, where the shell starts a new quoting context and the splitter does not. Fixed in the guard only (`_UNMODELED_ANYWHERE_RE`: `$(` or a backtick anywhere fails the whole command open); the shared splitter is unchanged. Red: `5 failed, 5 passed` (`tests/test_verify_binary_quote53.py`); after: `12 passed`; mutation four of four killed. Evidence: `docs/dev/diagnosis/run-a2-guards/quote53.md`. Status unchanged here; the close-out makes the call with the owner.

### 2026-12-23 -- closed (run `a2-guards`, close-out)

Closed by the owner, question dialog, 2026-12-23: "Close all four (Recommended)". Unit `quote53`; the full gate passed at `378f4031`. The other false blocks that unit met are filed on their own item at this close-out. Evidence: `docs/dev/diagnosis/run-a2-guards/quote53.md`.
