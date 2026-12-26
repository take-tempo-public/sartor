# Run brief — b-evalprep, run B of the alpha-readiness program: evaluation prep

> **Purpose:** the brief for run B: everything that must be built before run C pays for cell regeneration and
> calibration, plus the record of the owner's answers to the run `k1-followups` handoff. One run branch, one pull
> request, a close-out unit.
> **Audience:** `dev` — the units that run it, and the owner, who reads it after.
> **Authoritative for:** nothing. The run's approved plan holds the owner's answers, what the approval covers, the
> method, the design defaults and the stop rules. Each unit reads that plan, then its own section here. Each unit's
> log is its own entry file, `docs/dev/diagnosis/run-b-evalprep/<unit>.md`
> (`python scripts/run_queue.py entry <unit>`). Units never edit this brief.

Run id `b-evalprep`, branch `chore/run-b-evalprep`. Written by session `d11c43b9` on 2026-12-26, at the sitting. The
method is [`../unattended-runs.md`](../unattended-runs.md), second method.

## Where every decision comes from

- **Picks of 2026-12-18** (`a1-*` to `a4-*`): quoted in
  [`alpha-readiness-program-2026-12-17.md`](alpha-readiness-program-2026-12-17.md). A unit quotes a pick from there,
  by card id. A unit never reads the decisions page.
- **This sitting, 2026-12-26** (question dialogs): method "Headless loop (Recommended)"; prompts 105 and 41
  "Include both (Recommended)"; spend "Up to $3 on 105 (Recommended)"; memory stop "Wait and retry once
  (Recommended)"; stale golden cells "Yes, list them for run C (Recommended)"; item 41's score "Golden facts skills
  (Recommended)"; landing "Push and PR, you merge (Recommended)"; scope "All of B plus today's records
  (Recommended)".
- **Round 6 of the decisions page** (`a6-*`): no pick was saved when this was written (the store read on
  2026-12-26), so nothing changes and item 247's interim rule applies.

## Limits for every unit of this run

- **Paid calls only in `edu105`, at most $3.** No cell regeneration, calibration or freeze of `golden-v1`, and no
  retiring of the synthetic set.
- **Prompt changes only in `edu105` and `vocab41`,** each bumping `PROMPT_VERSION` in the same commit. No model-pin
  change.
- No tag, `release.yml` or `docker.yml` dispatch, version bump, Dependabot merge, schema migration, `preflight.py`
  change, or edit to the plan gate or a guard. No new code from a Round 6 card.
- Records are not rewritten; a correction goes in `docs/dev/record-errata.md`.
- `done` needs `python -m scripts.gate --fast`; the full gate is the close-out's. The entry is committed before the
  gate.
- A hook refusal stops the unit, except a way through named in the refusal's own message. Two failed attempts park
  it. A gate stopped for low memory: wait 10 minutes, confirm nothing of the run's is running, retry once, then park.
  Free memory is recorded at every gate start.
- A test is red first, its failure line quoted in the entry, before the edit it covers.
- A unit that parks commits only its entry and leaves the tree clean. Only `closeout` writes the CHANGELOG, pushes,
  opens the pull request and waits for green. **Never a merge.**
- A unit that changes the builder or the facts **lists in its entry every cell that
  `python -m evals.golden_set check` now reports**, and the count. The set stays inconsistent until run C.

## Units

### records — the owner's answers to the handoff

Lines are those of `docs/dev/handoffs/run-k1-followups.md`, part 1. Answered on 2026-12-25 in question dialogs.

| Line | Answer | Home |
|---|---|---|
| 2 | "Keep 14, recheck at cut (Recommended)": macOS 14 stays the floor | item 145 |
| 3 | "Accept refusal (Recommended)": Windows 10 LTSC 2021 is refused | item 145 |
| 4 | "Raise at next change (Recommended)": `preflight.py:MACOS_CONTAINER_FLOOR` goes to 14 with the next change to that file | item 145 |
| 5 | "Dependabot policy, item 171": it decides who keeps `image-constraints.lock` current | item 171 |
| 6 | "Yes, same branch (Recommended)": the `release.yml` branch also removes "Not published yet" and sorts the PyPI lines | item 145 |
| 7 | "Both stand (Recommended)" | item 255 |

Line 1 is done: #304 is merged. **Close item 255**, citing #304's `Container image: build, start, PDF, data` job.

Also record on item 145, seen on 2026-12-26 by session `d11c43b9`: the owner's Windows machine already has Podman
5.8.3 and a running Podman machine, so the attended install there cannot test the starter getting Podman installed.
On the same day the image was built there from a clean export of `main` (`9cdf7689`), tagged
`localhost/sartor:walkthrough`, and passed `tests.image_check check` run with `podman` in place of `docker`.

Item 105's `summary` line still says an open PR awaits the owner. PR #264 is merged and `a1-105` was picked: correct
the summary.

### i209 — the two trap cells and the résumé-only search

`a1-209`: "(a) Change the degree field in the facts file". Change it in `facts/ux-design.json`. The banned-phrase
search reads the résumé only, and the sentence in `evals/rubrics/grounding.md` that says the hits cover "the output"
changes in the same commit. Read `run-loop-2026-12-16/i209.md` first: the change moves all four ux-design cells and
the pair fixtures.

### faults-a — item 194's fault classes 1 to 3

Item 194, "2026-12-16 -- the 73 cells read whole", classes 1, 2 and 3 are `a1-c1`, `a1-c2`, `a1-c3`. Fix the builder,
tests first. `a1-c2` is "Measure, fix and regenerate": measure over all 96 before the fix.

### faults-b — item 194's fault classes 4 to 6

Classes 4, 5 and 6 are `a1-c4`, `a1-c5`, `a1-c6`. `a1-c6` is "Fix the ones not already redone": fix only what comes
from the builder or the facts and is not redone by classes 1 to 5; list the single-cell faults that only regeneration
can change, for run C.

### freeze — the freeze code

Item 194 scope 6: the code that freezes `golden-v1`, and a check against git history so a frozen cell cannot be
rewritten in place. **The manifest stays `draft`.** Read `scripts/enforcement/blast_radius.py` before editing.

### consumers — the synthetic set's consumers

Re-derive item 194 scope 5's list (starting point: `docs/dev/blast-radius/eval-dataset-v1.md`, Deferred) by search,
every name the set goes by. Change no consumer.

### tiers — the membership proposal

Sizes are agreed: 12 / 36 / 132 (item 194, 2026-12-13). Propose which fixtures make each tier (`a1-tiers`: "Agent
proposes, I confirm here"); **the owner confirms, so nothing depends on it in this run.** Also: item 184's scope gains
the `generate` and `generate_cover_letter` single-call evals; item 137's `depends_on` and `blocked_on` are made to
agree.

### flags — step 4's run-size flags

`a1-52`: "Yes, code first, paid runs after the freeze". `--eval`, `--group`, `--affected-by`, `--full`. Code and
tests only.

### edu105 — the second education call (paid, at most $3)

`a1-105`: "A second short call for education"; `a2-105`: "Run B and C, $3 cap". Design default (the plan): a second
Haiku call returns education only, and the first call's prompt goes back to its pre-education text. If the second call
fails, the import still succeeds and says education was not read. It needs a `PROMPT_VERSION` bump and a catalog
entry. Measure before and after on the committed `pm-senior` résumé: role lines moved into intros, and education
errors. Park if education is wrong or the shift remains. Read item 105 and `evals/TUNING_LOG.md` first. Record the
spend.

### vocab41 — the field-vocabulary instruction and its score

`a4-41`: "(a) and (c) together". One instruction in `draft_positioning_summary`, `draft_gap_fill_bullets` and
`suggest_skills`: use the field's standard terms for work the candidate's evidence already shows, and add no claim.
The score is deterministic and eval-only: which of the profession's skill names in the golden facts appear in the
draft. It gates nothing. No paid call. Item 41 is `deferred` with a `blocked_on` the pick overrides: update it.

### repro5 — item 5's reproduction

Reproduce the grounding-score persistence gap and record it. **No fix.**

### substudy — the subscription judge

`a2-subscription`: "Do the study in run B and report". Can the evaluation judge run on the owner's subscription in
place of the API? A report with sources under `docs/dev/diagnosis/run-b-evalprep/`. No spend, and no code.

### closeout — the handoff, the full gate, the pull request

CHANGELOG, wiki pass, run record, queue export, handoff. The run record **lists every stale cell** (from the units'
entries, checked against `python -m evals.golden_set check`) and **what would make run C's paid results stale** (the
paid-run rule, `unattended-runs.md`). The handoff's owner list carries: the tier proposal to confirm; lines 8 to 39 of
the previous handoff that are still open; any unit that parked. Then the full gate, push, pull request and `ci_wait`.
Never a merge.

## The monitor

Optional. The setup and prompt are in [`../unattended-runs.md`](../unattended-runs.md), "The monitor: a read-only
status report every 30 minutes", with `<run>` replaced by `b-evalprep`.
