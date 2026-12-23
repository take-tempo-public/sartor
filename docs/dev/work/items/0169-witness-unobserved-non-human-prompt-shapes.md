```toml
schema = 1
id = 169
kind = "item"
title = "Non-human prompt shapes the witness has not seen (scheduled wakeup, cron, usage-limit resume) still arm the pause"
status = "watching"
decision_owner = "agent"
branches = ["fix/recurrence-guardrails"]
refs = [
  "scripts/enforcement/guards/interrogative_witness.py",
  "docs/governance/enforcement.md",
  "docs/dev/work/items/0143-witness-pause-batched-with-exitplanmode-approves-stale-plan.md",
  "docs/dev/diagnosis/recurrence-guardrails.md",
]
summary = "Only a <task-notification> prompt is exempt from arming; other injected turns, not yet observed, still arm it."
```

Item 164 exempts a `UserPromptSubmit` whose `prompt` begins `<task-notification>`
(observed 2 of 2, `docs/dev/diagnosis/recurrence-guardrails.md` O6). Item 143's record names
other turns that re-armed the pause and were never captured at the hook: a usage-limit resume
prompt (`docs/dev/work/items/0143-…md:86`), and a `/loop` or `ScheduleWakeup` firing is the
same kind of event. The witness treats every shape it has not seen as a human prompt, which is
the safe direction and today's behavior.

**What would close this:** the witness trace (removed in `960dcd9`; `git show d3e5296` has it)
re-enabled for a session that receives one of those turns, to see whether the payload has a
distinguishing leading tag. Do **not** guess a tag from the transcript: the transcript's
`origin.kind` was not in the hook payload (O6).

**Also recorded here, same class:** `plan_gate` reads `.git/HEAD` itself and reports a detached
HEAD as `""`, so its `plan-archived` receipt stays in the tracked shard there (item 165's
declared limit). Rare; deferred with the reason.

## Updates

### 2026-10-14 — filed on `fix/recurrence-guardrails`

Filed while closing item 164 so the unobserved shapes are on the board.

### 2026-10-14 — one more instance, on `fix/run-row-letter-edit-shadow`

The first `Edit` after a subagent hand-back message paused (the message arrived as "Another
Claude session sent a message ... [Subagent hand-back]"), although the owner had typed nothing
and the preceding turn had already cleared a pause for the same task. The identical call
succeeded on re-run, as designed.

**Not captured:** the `UserPromptSubmit` payload, so which shape armed the pause is unverified;
this is one observation, and it is consistent with the hand-back message being treated as a
prompt. The instrument that shows the payload is the one `fix/recurrence-guardrails` built and
removed (`git show d3e5296 a2bdc9c`). The item's rule stands: no tag is guessed from the transcript.

### 2026-10-18 — five more instances, on `chore/memory-consolidation` (item 7)

During a session that delegated work to background agents, five `Write` calls were paused by the interrogative witness
immediately after a "[Subagent hand-back]" message arrived while the agent was working, each when the owner's last typed
message was a directive. Each identical re-run succeeded. (Two further pauses, on the first `Write` after each of the owner's
own messages, are the designed behaviour and are not counted.) The count is from the session's own tool results; the
`UserPromptSubmit` payload was again **not captured**, so which shape armed the pause is still unverified. This matches the
2026-10-14 observation above and the sibling memory `reference-subagent-pretooluse-agent-id` ("peer hand-backs still do").
Cost in this session: five avoidable refusals and re-runs, no lost work. The item's rule stands: no tag is guessed.

### 2026-10-19 — more instances, on `chore/wiki-checkpoint-pass`

While 18 and then 14 background audit agents ran, the pause refused `Edit`/`Write` calls more than eight times in a row after
"[Subagent hand-back]" messages and `<task-notification>` events arrived, each time the owner's last typed message was a directive. The
batch form ("sibling of a paused call") refused up to five calls issued together and let later ones through, so several edits needed two
or three attempts. The count is from the session's own tool results, by hand; the `UserPromptSubmit` payload was **not captured**, so which shape
armed the pause is still unverified (the `<task-notification>` exemption was in force and the pauses still occurred; why is not established).
No work was lost. The item's rule stands: no tag is guessed.

### 2026-12-15 -- from the frozen declared-not-filed lines (run `loop-2026-12-15`, unit a3-2, `chore/a3-frozen-lines-migration`)

Three more sessions recorded the same recurrence: the pause firing on the first Edit or Write after each
subagent hand-back, refusing sibling calls in the batch. Status unchanged.

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:420 (session `105db186`): twice a later command in the same batch ran against a file the refused Write had not made.
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:448 (session `9aa81270`): three times on that branch.
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:577 (session `e265219a`): "A `gh pr create` in the same batch as a refused Write of its body file fails; re-run it."

This unit (a3-2, a headless session) saw it too: the first Write after the prompt paused, as designed.

### 2026-12-15 -- from the frozen declared-not-filed lines (run `loop-2026-12-15`, unit a3-3, `chore/a3-frozen-lines-migration`)

Four more sessions recorded the same recurrence: the pause firing on the first Edit or Write after each
subagent hand-back (and, at :730 and :762, after each owner message). Status unchanged.

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:730 (session `call-log-rejection-reason`): **The interrogative witness paused the first Edit or Write after every subagent hand-back and every owner message** (item 169's class), each cleared by re-running the identical call.
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:762 (session `corpus-prompt-field-issuer`): **The interrogative-witness pause re-arms on every subagent hand-back and on every question from the owner,** so most edits in an orchestrated session need a second identical call (item 169 covers the hand-back half).
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:930 (session `eval-keep-generated-text`): **Hook friction, no bypass:** one Bash call was blocked before it ran (`block-doubled-backslash` and `block-long-bash-command`, a heredoc append of the test class); the tests were written with Edit instead. The witness hook paused the first Edit or Write after each subagent hand-back (item 169's class), each cleared by re-running the identical call.
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:951 (session `specifics-check-nonbullet-lines`): **Hook friction, no bypass:** the `ruff-changed` hook refused the first red-test commit (RUF012, a mutable class attribute); fixed and re-committed. The witness hook paused the first Edit or Write after each subagent hand-back (item 169's class), each cleared by re-running the identical call.
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:1133 (session `earlier-sessions`): **The interrogative witness paused edits four times** on directive work (the plan stub, a wiki edit pair, a log entry), each cleared by re-running the identical call; a subagent hand-back re-arms it (item 169).

This unit (a3-3, a headless session) saw it too: the first Write after the prompt paused, as designed.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-guards` (round 1, "The owner's picks, 2026-12-18"): "Yes, all, test first" (rec.). The 2026-12-18 handoff (`docs/dev/handoffs/alpha-readiness-program.md`) says of item 169: "the fix is a guard edit, placed in run A2 by the owner's pick `a1-guards`."
- **Run:** A2, per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-21 -- traced; the hand-back fixed, the cron firing documented (run `a2-guards`, unit `witness169`)

The trace was re-enabled (`5f3e70ec`, `c4e352fd`: key names, metadata, the leading marker and the tag names at the prompt's head, never its text) and two non-human turns were made in session `8ac950d2`. **A subagent hand-back** reaches `UserPromptSubmit` with its prompt beginning `<agent-message from="...">` at character 0 (`head_tags: ["agent-message"]`, `chars_before_first_tag: 0`), the same eight payload keys as any prompt; it armed the pause, and the next Edit paused. **A cron firing** (`CronCreate`, one-shot) arrives as the bare scheduled text (206 characters, exactly the prompt), the same keys, no marker; it armed the pause too. Fixed for the shape with a marker: `_NON_HUMAN_PROMPT_RE` takes `<agent-message ...>` too (`cd7e9f20`; red `4 failed, 16 passed`, after `81 passed`); live, a third hand-back moved the counter and not the arm, and the next Edit did not pause. **Still arming, by the item's rule (no tag guessed):** a cron firing; not observed: a `ScheduleWakeup` firing (needs a `/loop`), a usage-limit resume. `docs/governance/enforcement.md:179-181` names `<task-notification>` as the hand-back's shape, which the trace contradicts; raised at close-out. Evidence: `docs/dev/diagnosis/run-a2-guards/witness169.md`. Status unchanged here; the close-out makes the call with the owner.

### 2026-12-23 -- stays `watching`, by the owner (run `a2-guards`, close-out)

the owner, question dialog, 2026-12-23: "Keep watching (Recommended)". Fixed in unit `witness169`: an agent hand-back (`<agent-message`) and a `<task-notification>` no longer arm the pause. Still open: a cron firing arrives as bare text and arms it; a scheduled wake-up and a usage-limit resume were not observed. The trace instrument stays in the code and records the next shape. `docs/governance/enforcement.md:179-181` still names the wrong hand-back marker; that edit is the owner's, listed in the run's handoff.
