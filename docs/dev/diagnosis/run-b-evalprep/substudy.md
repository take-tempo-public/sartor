# Run b-evalprep, unit substudy

Branch `chore/run-b-evalprep`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`. The question (`a2-subscription`,
"Do the study in run B and report"): can the evaluation judge run on the owner's subscription in place of the API?

**Answer: by the documentation it can, and it is not recommended.** The judge could be sent through `claude -p`, signed
in with the Max plan. It would be a different request from today's judge, so it needs its own calibration, and it removes
only half of an evaluation's cost. **The Max plan now includes $100 a month of API credit, which can pay for the whole
evaluation, product calls included, with no code change.** That is the better answer to the owner's notes on
`a1-cap-calib` and `a1-cap-model`.

This is a report. No code, prompt or golden cell changed; no judge call was sent, by API or by subscription.

## Observed: what the judge costs

From `logs/llm_calls.jsonl` on this clone, successful `judge_*` rows, 2026-11-01 to 2026-12-10, all on
`claude-haiku-4-5-20251001`:

| Call | Rows | Input tokens, median / largest | Output, median | Time, median | Mean cost |
|---|---|---|---|---|---|
| `judge_grade` | 1,271 | 9,655 / 12,111 | 453 | 6.4 s | $0.0115 |
| `judge_distinctiveness` | 176 | 799 / 1,034 | 79 | 1.4 s | $0.0012 |

- Over the 176 cases that hold both generation and judge calls, generation cost $14.24 and the judge $14.31. The judge
  is 50%.
- The last full calibration (132 fixtures, assemble mode) was $21.34, of which `judge_grade` was $10.62 in 872 calls
  (`docs/dev/diagnosis/eval-calibration-run.md`, "Cost").
- So a free judge would save about $10.60 on a run like that one. The product's own calls would still be paid.

## Observed: what this machine has

- `claude --version`: 2.1.358. `claude auth status`: `authMethod` `claude.ai`, `planTier` `max_5x`, and no
  `ANTHROPIC_API_KEY` in the environment. **`loginExpiresAt` is 2027-01-02**, which also matters to any headless run
  after that date.
- `claude_agent_sdk` is not installed.
- `evals/runner.py:_judge_create` is the one place both judge calls are sent, so a switch would have one site.

## Sourced: is it allowed, and what does it draw on

Read on 2026-12-26 through page-reading agents, which returned the quotes.

- **Own use is not forbidden, and no page read says outright that it is allowed.** The legal page says plan limits
  "assume ordinary, individual usage of Claude Code and the Agent SDK". The bans are on offering claude.ai login in a
  product and on routing requests through plan credentials for other users [1]. So this could only ever be the owner's
  local option: never CI, never a contributor's path, never something Sartor ships.
- **It must go through Claude Code.** Sign-in is "designed to support ordinary use of Claude Code and other native
  Anthropic applications" [1]. No page read describes using the plan's token on the Messages API directly. Treat that as
  not available.
- **It draws on the shared plan limits**, five-hour and weekly, "shared across Claude and Claude Code" [2]. The June plan
  to move `claude -p` to a separate credit is paused: that usage "still draw[s] from your subscription limits" [3].
- **An API key wins.** With `ANTHROPIC_API_KEY` set, `-p` always uses it [4], and the bill is the API's. If usage credits
  are switched on, work past the limit is billed too [2].

## Sourced: how the request would differ

| Today | Through `claude -p` on the plan |
|---|---|
| One Messages request: our system text and our message | `--system-prompt` replaces the default prompt and `--tools ""` removes the built-in tools. Whether Claude Code adds anything else was not tested |
| Project files never reach the judge | `CLAUDE.md`, hooks and memory load by default. `--bare` skips them but does not use the plan's login [5]; `--safe-mode` or an empty folder would be needed |
| `max_tokens` 1,024 and 128, set per call | An environment variable, set per process |
| Thinking set per model by `THINKING_POLICY` | Environment variables whose effect differs by model; the right setting was not confirmed |
| Dated model id | `--model` takes a full name; whether the plan serves `claude-haiku-4-5-20251001` was not tested |
| A telemetry row with the API request id | JSON output with usage and an estimated cost; the join by `judge_request_id` would need checking |
| One HTTP call | One new process per call, 872 for that calibration, any of which can meet a plan limit |

The judge sets no temperature today and no such setting was found for `claude -p`, so that is no difference.

**What this means.** Scores from the two routes could not be compared until the same saved texts were judged both ways.
Mixing them would break the baseline that `golden-v1` is being frozen to give. A run that met the weekly limit would
also stop the owner's own Claude work, and the unattended loop when it signs in the same way.

## Cheaper ways to the same end

| Way | Saves | What it takes |
|---|---|---|
| **Claim the Max plan's API credit** | Up to $100 a month of API spend, judge and product calls alike | No code. The owner links a Console organization; the runner's key must come from it |
| **Judge on Haiku 5.5** (already an `a2-judge` candidate) | List price is a tenth of Haiku 4.5's [6]: about $1.06 in place of $10.62, if token counts hold | Already planned, item 189 |
| **Batch API for the judge** | Half [7]: about $5.30 of the $10.62 | The runner would grade after generating, in a second pass. Most batches finish within an hour; the limit is 24 |
| **Cache the graded material** (item 220) | Not estimated | Reorders the request, so it needs calibration; already in run C |

On the credit [3][8]: announced 2026-10-07, with Max listed at $100 a month. It covers the Claude API and the Agent SDK
with a key from the linked organization. It does not roll over and does not cover interactive Claude Code. Search results
disagreed about it; the help pages were taken as the authority. They say "That credit isn't available" only of the
earlier credit announced in June.

Set against the caps: run C's are $12, $60 and $5, or $77 together, so **one month's credit would cover run C at its
caps**. The model comparison (another $60) would need a second month.

Haiku 4.5's listed retirement is "Not sooner than October 15, 2026" [9]. That date has passed and the page announces no
retirement, which is one more reason not to build a new route around it.

## For the owner

1. **Claim the API credit before run C** (recommended). Link a Console organization from the claude.ai account, then
   check that the key in `.api_key` belongs to it. This session could not see whether the credit is already claimed.
2. **Leave the judge on the API** (recommended) and choose its model at step 9 as planned.
3. If the subscription judge is still wanted, the next step is a small trial: about 20 saved texts, each judged twice by
   both routes, so the gap between routes can be read against each route's own noise. It uses plan allowance, not money,
   and needs its own approval.

## Not seen

- No `claude -p` judge call was made. "No spend" was read to include plan allowance, which the loop itself needs. So the
  tokens Claude Code adds, the allowance a calibration would use, the scores and the model's availability are unknown.
- No page read gives the allowance in tokens. A user report says SDK use drains the five-hour window about 1.8 times
  faster than interactive use [10]; it is unconfirmed.
- Parts of the CLI and environment-variable pages reached the reader as a summary, not as text. The flags named here
  were checked against `claude --help`; the environment variables were not checked.
- Whether the owner's account shows the credit, and which organization `.api_key` belongs to.

## Sources

1. https://code.claude.com/docs/en/legal-and-compliance
2. https://support.claude.com/en/articles/11145838-using-claude-code-with-your-pro-or-max-plan
3. https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan (dated 2026-10-30)
4. https://code.claude.com/docs/en/authentication
5. https://code.claude.com/docs/en/headless
6. https://platform.claude.com/docs/en/about-claude/pricing (prompts up to 100,000 tokens)
7. https://platform.claude.com/docs/en/build-with-claude/batch-processing
8. https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans
9. https://platform.claude.com/docs/en/about-claude/model-deprecations
10. https://github.com/anthropics/claude-agent-sdk-python/issues/1470 (seen as a search summary only)

## Stops and refusals

- `verify-binary-on-path` refused a read-only command that called `free`, which is not on this machine's PATH; it was
  rerun without it. `block-long-bash-command` refused this entry as a shell heredoc; it was written with the Write tool,
  the way through the refusal names.
- No golden cell went stale. Free memory at the fast gate's start and its result are in the unit's card.
