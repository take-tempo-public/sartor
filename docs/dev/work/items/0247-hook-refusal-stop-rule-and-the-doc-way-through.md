```toml
schema = 1
id = 247
kind = "item"
title = "\"A hook refusal stops the unit\" disagrees with how units meet guards whose way through is a doc write or a different tool"
status = "open"
decision_owner = "user"
branches = ["docs/run-a2-brief"]
refs = [
  "docs/dev/unattended-runs.md:364",
  "docs/dev/run-unit-orientation.md",
  "AGENTS.md:206",
  "docs/dev/diagnosis/run-loop-2026-12-19/tools1.md",
  "docs/dev/diagnosis/run-loop-2026-12-16/xpath.md",
]
summary = "A hook refusal stops the unit, but units take a hook's named way through; an interim rule stands until a sitting."
```

Filed on 2026-12-21 on `docs/run-a2-brief`, on the owner's words: "state the rule and collect the related issues and
insights on the situation for hook refusal stops unit, and track as an open to have a sitting on later; does not block
release gate unless owner decides that later." It came from the close-out handoff of run `loop-2026-12-19`, part 1,
line 4 (`docs/dev/handoffs/run-loop-2026-12-19.md`).

**Release status:** this item does not block the release gate. It does only if the owner decides so at the sitting.
**Board:** it takes Open from 8 to 9 of 10, one short of the ceiling (`docs/dev/work/SCHEMA.md`, the open-count rule).

## The interim rule (unenforced, in force until the sitting)

> A hook refusal stops the unit, unless the refusal's own message names the way through and that way is (a) a file
> write the hook itself accepts (the evidence note, the consumer dossier), (b) a re-run of the same call (the item-87
> pause), or (c) a different tool the message names (Edit or Write for a refused Bash write). Then the unit takes
> that way, and its entry records the hook, its message and what it did. Any other refusal stops the unit: that
> includes any escape-hatch variable, any hand-made marker file, and any edit to a guard or the plan gate.

**Unenforced.** Nothing checks that an entry names each refusal it took a way through, or that the way taken was the
one the message named. Charter C-11 asks for a mechanism that fails closed on a recurrence; none is known that is cheap,
and this item says so rather than leave the gap undeclared (see "What would enforce it").

## What the rule says today

- `docs/dev/unattended-runs.md:364`, under "Stop rules": "**A hook refusal:** name the hook and its message, and stop
  that branch."
- `AGENTS.md:206`: "If a hook blocks you, surface the hook's name and its message, and stop." The handoff template's
  hard constraints and binding rules say the same (`docs/dev/AGENT_HANDOFF_TEMPLATE.md:255` and `:302`: "surface the
  hook name + error, do not bypass, wait for authorization").
- Run A1's brief put it in every unit's limits: "A hook refusal stops the unit"
  (`docs/dev/diagnosis/run-loop-2026-12-19.md`, "Limits for every unit of this run").
- `docs/dev/run-unit-orientation.md`: "a hook refusal named and not bypassed" in what a unit does, and `stopped` for "a
  hook refusal on something the run depends on".

## What units did (each read in its own entry, as written there)

| Unit | Refusal | What it did | Where |
|---|---|---|---|
| `xpath`, run `loop-2026-12-16` | `require-evidence-before-fix` on the first production edit | wrote the diagnosis note, committed, then edited; "No bypass" | `run-loop-2026-12-16/xpath.md:28-31` |
| `tools1`, run `loop-2026-12-19` | `require-consumer-enumeration` on `docs/dev/work/SCHEMA.md` | wrote the dossier the guard asks for, then edited; read the stop rule "as this guard's own design, not as a stop; the owner may read it otherwise" | `run-loop-2026-12-19/tools1.md:72-83` |
| `tools2` | `block-long-bash-command` on a heredoc | used the Edit tool, "the hook's own way through" | `run-loop-2026-12-19/tools2.md:74-77` |
| `tools3` | `block-doubled-backslash`, twice | used the Edit tool, "the hook's own named way through" | `run-loop-2026-12-19/tools3.md:117-120` |
| `limits` | `block-merge-to-main` on a heredoc fed to `cat` | wrote the file with the Edit tool; recorded as an over-block, not accepted | `run-loop-2026-12-19/limits.md:39-60`, `:137-141` |
| every unit | the item-87 witness pause on the first Edit or Write | re-ran the call, "as designed" | e.g. `closes.md:146-148`, `tools3.md:122` |

None stopped. Read literally, the stop rule would have stopped all of them, the witness pause included, which fires once
for every unit. So the rule as written is not the rule in use. I did not check whether `limits`'s refusal message named
the Edit tool (the `tools2` and `tools3` entries say theirs did).

## Insights

- **The distinction in use is "has the hook a sanctioned way through", not "was there a refusal".** The evidence and
  consumer guards state it in their own docs ("There is no escape hatch... the way through is always to write down what
  you saw", `AGENTS.md`, "Evidence before mechanism" and "Enumerate consumers before changing a contract"). The stop
  rule never mentions it.
- **The way through can be satisfied thinly.** `require-consumer-enumeration` checks that the dossier has a `## Consumers`
  section naming the surface; `require-evidence-before-fix` checks that `## Observed` is filled in with a citation
  (`AGENTS.md`, charter C-12). Neither can tell a careful dossier from a perfunctory one (the stated C-0 limit), and a
  unit running with nobody present is exactly where a perfunctory one would pass. `tools1` also wrote its dossier
  after its `work_items.py` edit and said so; the guard gates `SCHEMA.md`, not `work_items.py`.
- **A brief's paraphrase was wrong here too.** Run A1's plan said nothing in `blast_radius.py` names work items; it
  names `SCHEMA.md` (`tools1.md:75-78`). The unit caught it from the guard's refusal, which is the guard working.
- **A stop rule should name the harm it prevents** (`docs/dev/unattended-runs.md`, "The sitting", question 4). The harm
  behind this one is an agent working round a guard with nobody present. A refusal that names a doc write as its way
  through cannot be worked round by writing the doc; one that has no named way through can.
- **This is a recurrence** (`xpath`, then `tools1`, plus the tool-switch cases above), so charter C-11 applies.

## What would enforce it (candidates for the sitting, none built)

- The hook-receipts spool (`reference-hook-receipts-spool-on-trunk`) records each refusal. A run record could list every
  refusal in a unit's window and check that the unit's entry names it. This checks that the refusal was *named*, not that
  the way through was honest.
- `scripts/run_queue.py` could refuse `done` on an entry whose "Stops and refusals" section is missing, as it already
  refuses a status its evidence does not back.
- Neither stops a perfunctory dossier. Declared here: no mechanism in view does.

## For the sitting

1. Adopt, amend or replace the interim rule, and where it lives (`unattended-runs.md` "Stop rules", the orientation, the
   brief template).
2. Whether any of the two enforcement candidates is worth building, and in which run.
3. Whether this ever gates the release. The owner's words are that it does not, unless the owner decides that later.

## Updates

### 2026-12-21 -- filed, with the interim rule (branch `docs/run-a2-brief`)

Filed with the evidence above, all re-read from the entries named, at `main` `5a94ce36`. No status change. Run `a2-guards`
(attended) applies the interim rule: its brief states it under "Limits", and its handoff says each time a refusal was met
and which way through was taken.

### 2026-12-23 -- two more cases, from run `a3-commit-gate` (unattended)

- **A stop.** Unit `pr50` parked its finished work because `block-merge-to-main` refused a proof command, a merge in a
  throwaway clone. The message names the pull-request flow and the owner's hatch, neither of which a unit may use.
  `docs/dev/tooling.md` lists ways round this guard's known over-blocks; the message does not. Whether a unit may take a
  way that is documented but not in the message is a question for the sitting. Evidence:
  `docs/dev/diagnosis/run-a3-commit-gate/pr50.md`.
- **Ways through taken**, each named by the refusal's own message: the dossier write, the Write and Edit tools, the re-run
  of a paused call. They are in the "Refusals" sections of the unit entries. No status change.

### 2026-12-24 -- the owner answered the question `pr50` raised (sitting for run `a4-leftovers`)

Asked whether a unit may take a way round that the docs list and the refusal's message does not, the owner picked "No,
keep the current rule": only a way named in the refusal's own message. Run A4 ran under the interim rule on that
answer. Still open for a sitting: where the rule lives, and whether to build either enforcement candidate. No status
change.
