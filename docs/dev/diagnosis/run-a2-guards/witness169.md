# Run a2-guards, unit witness169

Branch `chore/run-a2-guards`. The run's brief is `docs/dev/diagnosis/run-a2-guards.md` (unit 5); its approved plan
(session `8ac950d2`) governs: instrument first (the trace from `d3e5296`); observe the payload of a scheduled
wake-up, a cron firing and, if one can be had, a usage-limit resume; **do not guess a tag**; fix only a shape the
trace shows with a marker. Item 169: injected turns other than `<task-notification>` arm the interrogative-witness
pause.

## The instrument

- `5f3e70ec`: the prompt half of `d3e5296`'s trace, re-enabled. One record per `UserPromptSubmit`, in
  `<OS temp>/sartor-interrogative-witness/<session>.trace.jsonl` (untracked): the payload's key names, small scalar
  metadata, the prompt's length and its leading marker (a `<tag>` or an all-caps `[BRACKET]`, else `(text)`), never
  its text. 9 tests, one that no owner text reaches the trace.
- `c4e352fd`: also the tag NAMES in the prompt's first 200 characters and the number of characters before the first
  one, after the first hand-back traced as `(text)` (below). 10 tests.

## Facts observed (2026-12-21, this session `8ac950d2`, written as found)

### A subagent hand-back: traced, and it armed the pause

A background `general-purpose` agent (Haiku) was started to send this session a message. Its `SendMessage` to this
session's name was refused ("No agent named 'run-a2-guards-plan' is reachable"; the main session is "main"), and its
final report came back as a `[Subagent hand-back]` turn anyway, which is the shape item 169 counts. The trace's one
record for it (the `at` is about 10 s before the read at `20:26:31 -0800`):

```
{"event": "prompt", "at": 1797913581.323, "keys": ["cwd", "hook_event_name", "permission_mode", "prompt",
 "prompt_id", "scratchpad_dir", "session_id", "transcript_path"], "prompt_head": "(text)", "prompt_len": 908,
 "non_human": false, "meta": {"scratchpad_dir": "...", "prompt_id": "ae4a3515-...", "permission_mode": "auto",
 "hook_event_name": "UserPromptSubmit"}}
```

- The witness state after it: `{'prompt_seq': 15, 'armed_seq': 8, 'interrogative': False, 'witnessed': False}`:
  `record_prompt` took it as a typed prompt (`non_human: false`) and armed the pause.
- **The next Edit paused:** `PAUSE (interrogative-witness): first Edit/Write since the last user prompt.` The owner's
  last prompt ("yes, start unit 5") had already spent its pause on this unit's first edits, so the hand-back alone
  re-armed it. Re-run, it landed.
- The two `<task-notification>` events that followed (the agent's completion) left **no** trace record: no
  `UserPromptSubmit` reached the hook for them in this session, or they arrived inside the same turn. Which one is
  not established.
- **Not yet seen:** what the hand-back's text begins with at the hook. `(text)` says only that no marker leads it.
  The session's own context shows the turn as `Another Claude session sent a message:` then `<agent-message ...>`;
  that is the harness's rendering to the model, not the hook payload, and no tag is taken from it (item 169's rule).
  `c4e352fd` records tag names for the next one.
- **No distinguishing key:** the hand-back's key set has no field a typed prompt would lack (`origin` and the like
  are absent). A typed prompt's record, for comparison, is still to come.

### A cron firing: traced, no marker, and it armed the pause

A one-shot `CronCreate` job (`28 20 21 12 *`, scheduled by this session) fired at 20:28. Its record (`at`
`1797913696.265`, 20:28:16 local):

```
{"event": "prompt", ..., "keys": [the same eight keys], "prompt_head": "(text)", "prompt_len": 206, "head_tags": [],
 "chars_before_first_tag": null, "non_human": false, ...}
```

`206` is the length of the scheduled prompt text exactly (computed from it), so the hook receives the bare scheduled
prompt: no tag, no marker, no extra key. State after it: `armed_seq` `8` to `9`, `witnessed: False`: it armed.
**Nothing at the hook tells a cron firing from a typed prompt**; per item 169's rule it is not fixed, and stays
documented.

### A second hand-back: traced with the widened instrument, and it has a marker

A second background agent (Haiku, no tools, a one-sentence report) finished at 20:28; its report arrived mid-turn.
Its record (`at` `1797913704.861`, 20:28:24 local):

```
{"event": "prompt", ..., "keys": [the same eight keys], "prompt_head": "(text)", "prompt_len": 594,
 "head_tags": ["agent-message"], "chars_before_first_tag": 0, "non_human": false, ...}
```

**At the hook, a hand-back's prompt begins with an `<agent-message` tag at character 0.** The leading-marker check
read it as `(text)` only because the tag carries an attribute (`from="..."`), which `_LEADING_MARKER_RE` does not
allow. This is one observation of the widened instrument; the first hand-back's opening was not recorded (it predates
`c4e352fd`), and is not assumed.

The first Edit after the cron firing and this hand-back paused (`PAUSE (interrogative-witness): first Edit/Write
since the last user prompt.`), the owner having typed nothing since "yes, start unit 5"; re-run, it landed.

## Red first, the fix, and a live check

- **Red:** `tests/test_witness_trace_item169.py` against `c4e352fd`: `4 failed, 16 passed`, the failures the three
  `<agent-message` shapes of `test_which_prompts_are_not_the_owners` and `test_a_handback_does_not_arm_the_pause`.
  Passing before and after: `<task-notification>` (item 164), a typed prompt that mentions the tag later,
  `<agent-messages`, `<agent-message-x`, the cron text, a question.
- **The fix** (`cd7e9f20`): `_NON_HUMAN_PROMPT_RE` is `\s*<(?:task-notification>|agent-message[\s>])`; the docstrings
  name the new exemption and the limits (a cron firing still arms; an owner paste that begins with either tag is
  not paused). After: `81 passed` with the witness's own tests. `ruff`, `mypy` clean.
- **Live, in this session, after the commit:** a third probe agent's hand-back was traced
  `"head_tags": ["agent-message"], "chars_before_first_tag": 0, "non_human": true` (`prompt_len` 596), and the state
  went from `{'prompt_seq': 17, 'armed_seq': 10, ..., 'witnessed': True}` to `{'prompt_seq': 18, 'armed_seq': 10,
  ..., 'witnessed': True}`: the counter moved, the arm did not. The first Edit after it (this paragraph) did not
  pause.

### A defect in this unit's own test, found and fixed

The enforcement suites after `8b0fb1b1` gave `1 failed, 411 passed, 2 skipped`:
`FAILED tests/test_witness_trace_item169.py::test_a_handback_does_not_arm_the_pause` with `assert 8 == (5 + 1)`.
`test_a_handback_does_not_arm_the_pause` and `test_trace_never_raises` passed `TMPDIR` in the mapping they handed the
witness, but `_state_dir` reads only `SARTOR_WITNESS_STATE_DIR` from it and otherwise `tempfile.gettempdir()`, which
reads the real environment. Both wrote into the real shared state dir (`s169.json` and `s1.trace.jsonl`, both
`Dec 21 20:34`, were there), and the first failed on its own leftover state from the earlier run. Both now use
`SARTOR_WITNESS_STATE_DIR` with `tmp_path`, one asserting the file's parent is `tmp_path`; the two stray files were
removed; run twice in a row: `20 passed`, `20 passed`, no stray file. The fix in `cd7e9f20` is not affected: it
passed on clean state, and the live check above is independent of the test.

## Not fixed, and why

- **A cron firing:** traced; no marker (above). Item 169's rule: no tag is guessed.
- **`docs/governance/enforcement.md:179-181`** says a subagent hand-back "reaches the hook as a `UserPromptSubmit`
  whose `prompt` begins `<task-notification>`"; this trace shows a hand-back begins `<agent-message`. A governance
  doc, outside this plan's approved edits: not changed here, raised with the owner at close-out.
- **The trace stays in the code** for now, as the instrument for the shapes not seen; whether to remove it (as
  `960dcd9` did) is the close-out's call.

### Not observed in this unit

- A `ScheduleWakeup` firing: the tool works only inside a `/loop` the owner starts; none ran.
- A usage-limit resume: none can be made on demand.
- The two `<task-notification>` completions left no record (above); item 164's exemption is not re-tested here.
