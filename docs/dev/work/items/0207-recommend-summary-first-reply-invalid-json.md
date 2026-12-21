```toml
schema = 1
id = 207
kind = "item"
title = "recommend_summary returns invalid JSON on about a quarter of first replies"
status = "blocked"
decision_owner = "user"
blocked_on = "a paid probe, the owner's spend"
branches = ["chore/board-picks-2026-12"]
refs = [
  "docs/dev/diagnosis/eval-calibration-run.md",
  "docs/dev/diagnosis/owner-options-2026-12.md",
]
summary = "31 of 132 recommend_summary and 14 of 132 recommend first replies were invalid JSON; retries passed; replies unread."
```

Filed on 2026-12-11 at the owner's direction, from the golden-v1 calibration run of 2026-12-10
(`docs/dev/diagnosis/eval-calibration-run.md`, assemble mode, 132 fixtures, `PROMPT_VERSION` `2026-12-10.2`).

**Observed** (the `rejection` field item 203 added to the call log)

| Call | First replies | Not valid JSON |
|---|---|---|
| `recommend_summary` | 132 | 31 |
| `recommend` | 132 | 14 |
| `analyze_synthesis` | 132 | 3 |

- Every one of these retries was accepted, so no fixture failed. The cost is a second call on about a quarter of
  runs, and the wait for it.
- Both `recommend` calls run on the Haiku pin.

**Not known**

- **What the invalid replies look like.** The call log keeps no reply text, by design, so the cause is unread:
  a code fence, a trailing sentence, a cut-off reply and an unescaped quote are all possible and none was seen.
- Whether the rate is the same in product use. Only eval runs were measured.
- Whether this is new. The 2026-11-01 subset run's rows carried no rejection reason.

**Proposed first step (needs the owner's spend approval):** a first-reply probe that keeps the raw replies, as the
item 140 probe did. That probe cost about $0.25 a pass. Read the replies before proposing any prompt change; a
change needs its own branch and a `PROMPT_VERSION` bump.

## Updates

### 2026-12-11 -- filed on `chore/board-picks-2026-12`

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:16 UTC: "Read the replies in a later run, then report". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded only. Nothing was read in this session.

### 2026-12-16 -- free metadata read of the first replies (run `loop-2026-12-16`, unit `r207`, `docs/item-207-read-replies`)

Owner, scope sitting 2026-12-15: "Free metadata read (Recommended)". No paid call was made, and no reply text
was read: the call log keeps none. Source: `logs/llm_calls.jsonl` (4,605 rows, none torn, last written
2026-12-13), first replies (`attempt == 1`) of `recommend_summary` and `recommend`. The tabulating script was a
scratch file and is not committed; its output is quoted below. Status unchanged.

**Observed.** Calibration run, `prompt_version` `2026-12-10.2`, 132 first replies per call:

| | `recommend_summary` accepted | `recommend_summary` JSONDecodeError | `recommend` accepted | `recommend` JSONDecodeError | `recommend` ValidationError (handle leak) |
|---|---|---|---|---|---|
| Rows | 101 | 31 | 103 | 14 | 15 |
| `stop_reason` | `end_turn` all | `end_turn` all | `end_turn` all | `end_turn` all | `end_turn` all |
| `output_tokens` median (min to max) | 103 (74 to 197) | 156 (98 to 293) | 228 (93 to 311) | 293 (141 to 389) | 198 (108 to 304) |
| Largest `output_tokens / max_tokens` (8192) | 0.024 | 0.036 | 0.038 | 0.047 | 0.037 |
| `model` = `answered_model` | Haiku 4.5 snapshot, all | same | same | same | same |
| Distinct `prompt_sha256` | 1 | 1 | 1 | 1 | 1 |
| `input_tokens` median | 1117 | 1115 | 1784 | 1613 | 1602 |

`thinking_tokens` is null and `service_tier` is `standard` on every row. Every rejected first reply was
paired with its retry (same `run_id` and `trace_id`, 31 of 31 and 29 of 29); every retry was accepted (one
`recommend` retry as `accepted_soft_leak`). Retry `output_tokens`: `recommend_summary_retry` median 25
(25 to 166), `recommend_retry` median 167 (17 to 265).

**The rejections sit almost entirely in the `pair--` fixtures** (the career-move pairs: a résumé for one
role, a JD for another):

| Call, `prompt_version` | `pair--` fixtures rejected | other fixtures rejected |
|---|---|---|
| `recommend_summary`, `2026-12-10.2` (JSONDecodeError) | 29 of 36 | 2 of 96 |
| `recommend`, `2026-12-10.2` (JSONDecodeError) | 13 of 36 | 1 of 96 |
| `recommend`, `2026-12-10.2` (ValidationError, handle leak) | 2 of 36 | 13 of 96 |
| `recommend_summary`, `2026-10-17.2` (2026-11-01 subset; reason not recorded) | 3 of 4 | 0 of 32 |
| `recommend`, `2026-10-17.2` (reason not recorded) | 2 of 4 | 3 of 32 |

Pair and other fixtures both seed two top-level `summary_items` (read from every `seed.json` under
`evals/golden/golden-v1/fixtures/`), so the number of variants offered is not what differs. The
`recommend_summary` pair rejections include same-field step-ups (for example `pair--hr-senior-to-hr-lead`),
not only field changes.

**Ruled out by the metadata**

- Truncation: no rejected reply stopped on `max_tokens`; the longest used 4.7% of it.
- A different model answering: `answered_model` equals the pin on every row.
- A different prompt per row: one `prompt_sha256` per call across accepted and rejected replies.
- Thinking or a non-standard service tier.
- "Is this new?": no. The 2026-11-01 subset run, at an earlier prompt version, shows the same concentration
  in pair fixtures (3 of 4 against 0 of 32), though its rows carry no rejection reason.

**Inferred from the code alone, not shown to be the cause.** `analyzer.py:_parse_or_retry` runs
`json.loads(_strip_fences(raw), strict=False)`. `_strip_fences` (`analyzer.py:2467`) strips only a reply that
is a single fenced block from start to end (`_FENCE_RE`, `analyzer.py:2464`, anchored `^…$`), and
`strict=False` already tolerates raw control characters in strings. So a JSONDecodeError means the stripped
reply was not exactly one JSON document: text before or after the JSON (including text outside a fence), two
JSON objects, or malformed JSON such as an unescaped quote. A bare fence and raw newlines in strings are
already tolerated, so neither alone would produce this error. The rejected `recommend_summary` replies are
about 50 tokens longer than accepted ones at the median (156 against 103), which fits added prose but does not
show it; the retry prompt asks for "no markdown fences, no commentary" and its replies are shorter still
(median 25), so the retry is a different reply shape, not a clean control.

**Still needs a paid probe.** What the rejected replies contain. The cheapest probe the data points to:
first replies kept raw for the 36 `pair--` fixtures only, on `recommend_summary` (and `recommend`), at the
current prompt. The item 140 probe cost "about $0.25 a pass" (above); this probe's cost was not estimated
here. It needs the owner's spend approval. Still not known either: whether product use sees the same rate, or how often
product use pairs a résumé with a JD for a different role.

### 2026-12-17 -- blocked on the owner (run `loop-2026-12-18`, unit reclass)

Status `open` to `blocked`, `blocked_on = "a paid probe, the owner's spend"`, from the report's row (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:62`). The owner's answer 8 in the sitting of 2026-12-17 (plan of run `loop-2026-12-18`): "The report's list (Rec.)". The report made this conditional on PR #285 merging; `gh pr view 285 --json state,mergedAt` gives `MERGED`, `2026-12-16T19:31:13Z`, so its row applies.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-order-prompt` (round 1, "The owner's picks, 2026-12-18"): "All three before calibration" (rec.). The doc's handoff-line table routes lines 5, 13, 19 and 42 to this card; line 5 names this item.
- **Run:** C ("207 and 235 checks and prompt changes; 220"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
