# Tooling roster — hooks, guards, commands, subagents, skills

> **Purpose:** one list of the development tooling this repo ships for Claude Code and for
> plain git: every wired hook, every enforcement guard and where it runs, every slash
> command, subagent and skill. It shows what exists and where it lives. How each one
> behaves is in its own file.
> **Audience:** `dev` — contributors and agents who need to know what will block them, what
> only warns, and which workflows already exist before building a new one.
> **Authoritative for:** the roster (what is wired, and where). The binding rules the guards
> enforce live in [`../governance/charter.md`](../governance/charter.md); what each guard
> catches, and what it can't, is in [`../governance/enforcement.md`](../governance/enforcement.md);
> the agent-facing behavior notes live in [`CLAUDE.md`](../../CLAUDE.md) "Plugin commands +
> agents + hooks".

The roster is derived, not remembered. It reflects `fix/bash-tool-transport` (2026-10-08), re-derived
from:
- `.claude/settings.json` (`hooks`) and [`hook.py`](../../scripts/enforcement/adapters/hook.py)'s `HOOKS`;
- the two dispatchers' `_GUARD_ORDER`
  ([`bash_dispatcher.py`](../../scripts/enforcement/adapters/bash_dispatcher.py),
  [`claude_dispatcher.py`](../../scripts/enforcement/adapters/claude_dispatcher.py));
- [`git_hook.py`](../../scripts/enforcement/adapters/git_hook.py);
- `commands/`, `agents/` and `skills/`.

When you add or remove one, change this page in the same commit.
Two tests already check part of it:
- [`tests/test_governance_hooks_gate.py`](../../tests/test_governance_hooks_gate.py) checks
  that every hook is classified and that the wiring matches settings;
- [`tests/test_enforcement_coverage.py`](../../tests/test_enforcement_coverage.py) checks
  that every guard on disk is classified.

[`tests/test_doc_lints.py`](../../tests/test_doc_lints.py) checks this page against the
tree, section by section and in both directions (`doc_lints.lint_tooling_roster`): a name
missing from a table, or a row whose file is gone, fails the gate.

## Claude Code hooks

All nine are wired in `.claude/settings.json`, not in the plugin manifest. Each is exactly
`python3 "${CLAUDE_PROJECT_DIR}/scripts/enforcement/adapters/hook.py" <name>`, with no
shell wrapper in between. [`hook.py`](../../scripts/enforcement/adapters/hook.py) maps the
name to its handler module and imports only that one
([`tests/test_settings_hooks_python_direct.py`](../../tests/test_settings_hooks_python_direct.py)
fails on any other shape). The hook's name is the last word of its command.

| Hook | Event (matcher) | Kind | What it does | Escape hatch |
|---|---|---|---|---|
| `edit-write-dispatcher` | PreToolUse (`Edit\|Write`) | **blocks** | Runs the plan gate (`check-plan-approved`) and then the eight Edit/Write guards below, in one process. The plan gate blocks edits outside `~/.claude/plans/` without an approved plan, or after a newer unapproved plan, and retires an approval once its branch has merged or is gone ([`plan_gate.py`](../../scripts/enforcement/plan_gate.py)) | per guard; the plan gate has none, only `ExitPlanMode` creates its marker |
| `bash-dispatcher` | PreToolUse (`Bash`) | **blocks** | Runs the eight Bash guards below in one process | per guard |
| `plan-write-landed` | PreToolUse (`ExitPlanMode`) | **blocks** | Refuses approval while the plan file's last Write/Edit has not landed, so the dialog would show the old text (item 143) | none; re-run the Write |
| `mark-plan-approved` | PostToolUse (`ExitPlanMode`) | lifecycle | Writes the per-project approval marker for the plan just approved | — |
| `wiki-freshness-reminder` | PostToolUse (`Bash`) | witness | After a commit, says when `docs/wiki/` may be stale. Always exits 0 | — |
| `interrogative-prompt-witness` | UserPromptSubmit | witness | Reminds that a question's deliverable is the answer. Always exits 0 | — |
| `restore-evidence` | SessionStart (`startup\|resume\|compact\|clear`) | context | Replays a `fix/*` branch's `## Observed` + `## Falsified` into the new context (charter C-8). After a compaction or a `/clear` it also copies back the approved plan's decision sections, found by heading; a plan with other headings gets a pointer to its file. While a long run is active (`scripts/run_queue.py`) it prints the run's queue view on every start | — |
| `shell-probe` | SessionStart (`startup\|resume`) | context | Says which of this machine's shells cannot find `python3`, `sleep` or `grep` (item 152). Silent when all can. Always exits 0 | — |
| `capture-before-compact` | PreCompact (`auto\|manual`) | witness (to the user) | Warns before compaction when a `fix/*` branch has no captured evidence | — |

## Enforcement guards

One implementation per rule in
[`scripts/enforcement/guards/`](../../scripts/enforcement/guards/). The same guard can run
under several adapters: the Claude dispatchers above, the opt-in git hooks in
[`.githooks/`](../../.githooks/) (`git config core.hooksPath .githooks`), and the CI backstop.

| Guard | Claude adapter | `.githooks/` | CI | What it blocks | Escape hatch |
|---|---|---|---|---|---|
| `require-feature-branch` | Edit/Write | yes | — | edits while on `main`/`master` | `CLAUDE_ALLOW_MAIN_EDITS=1`, user-directed only |
| `require-evidence-before-fix` | Edit/Write | yes | yes (`ci_backstop.py`, a pull request's changed files) | production edits on `fix/*`, and a commit or pull request holding one, before the diagnosis dossier has `## Observed` (C-7) | none |
| `require-consumer-enumeration` | Edit/Write | yes | yes (`ci_backstop.py`, a pull request's changed files) | edits to a gated surface, and a commit or pull request holding one, before the blast-radius dossier names it (C-10) | none |
| `block-secrets` | Edit/Write and Bash | yes | yes ([`ci_backstop.py`](../../scripts/enforcement/ci_backstop.py), repo-wide) | API keys, and writes to `.api_key` / `.env*` / `*.pem` / `*.key` | none |
| `validate-context` | Edit/Write | yes | — | malformed `output/**/context_*.json` | none |
| `route-security-lint` | Edit/Write | yes | — | a new route without `_safe_username` + `_within` (C-1) | none |
| `block-record-rewrite` | Edit/Write | yes | the gate's branch check ([`record_rules.py`](../../scripts/enforcement/record_rules.py), run by `tests/test_record_rules.py`) | a rewrite of a frozen record: a handoff once it is on `main`, a ledger file except by adding rows, a changelog's released section (item 206) | none; the owner's row in [`record-errata.md`](record-errata.md) lifts it for one record on one branch |
| `block-stale-handoff-stamp` | — | yes | — | a commit whose staged handoff is not the text its newest `generated` row in the staged ledger records, or has no such row; a handoff already on `main` is `block-record-rewrite`'s (item 58) | none; run the command the message names, then stage the handoff and the ledger together |
| `block-failing-work-items` | — | yes | the gate's `work_items check` step | a commit, a clean merge's included, that adds, changes or deletes a file under `docs/dev/work/` while [`work_items.py`](../../scripts/work_items.py) `check` fails; it judges the working tree, not the index | none; fix the items, regenerate the board, stage both |
| `interrogative-witness` | Edit/Write | — | — | nothing: a one-time, self-clearing pause on the first edit after each prompt (item 87) | re-run the same call |
| `block-merge-to-main` | Bash | yes | — | a local `git merge` or `git push` targeting `main`/`master`, and a push to `main` while the wiki is stale | `CLAUDE_CONFIRM_MERGE=1`, user-directed only (not for the wiki arm) |
| `ruff-changed` | Bash | yes | — | a commit with ruff errors in staged Python | none |
| `verify-binary-on-path` | Bash | — | — | a command whose leading binary isn't on `PATH` | none (fail-open on anything it can't parse) |
| `block-subagent-git-stash` | Bash | — | — | a state-changing `git stash` from a subagent | none |
| `block-doubled-backslash` | Bash | — | — | on Windows, a command containing two consecutive backslashes, which the Bash tool halves before bash parses (item 142) | none; write the script with the Write tool and run it by path, or use the PowerShell tool |
| `block-long-bash-command` | Bash | — | — | on Windows, a command too long to reach bash whole: Git Bash cuts the Bash tool's command line at 8,186 characters (item 158) | none; write the script with the Write tool and run it by path, or split the command |

| `block-personal-detail` | Bash | yes | — (the gate test below runs the same search) | a `git commit` whose staged files hold a local account path, a `pytest-of-<name>` folder or an address on no allow-list; the report gives file, line and kind, never the value | none; fix the file and re-stage it |

**The personal-detail check has two halves** (item 213).
[`scripts/enforcement/personal_detail.py`](../../scripts/enforcement/personal_detail.py)
holds the patterns, the allow-lists and their limits: a local account path (a user-profile
path or a `pytest-of-<name>` folder with a real account segment) and an email address outside
the allow-lists.

- **Whole tree, at the gate and in CI.**
  [`tests/test_personal_detail_check.py`](../../tests/test_personal_detail_check.py) reads
  every tracked text file, so a finding stops a merge.
- **Staged files, at commit time.** `block-personal-detail` reads the staged version of each
  staged file, in two git processes whatever the file count. The Claude Code check runs
  before the command does, so `git commit -a`, `git commit <path>` and `git add … && git
  commit` in one command are judged on what was staged beforehand; the `.githooks`
  `pre-commit` hook runs inside git and sees all three. `--no-verify` skips the git hook.
  The rest of its limits are in the guard's docstring.

### What `block-merge-to-main` refuses that is harmless

The guard blocks when it cannot tell where a merge lands. On a feature branch that refuses eight
spellings that would have been safe. The owner accepted the first five on 2026-12-11, the sixth
on 2026-12-18 and the seventh on 2026-12-21: each has a one-step way round, and narrowing the
guard is how items 210 and 211 opened, and how three rounds of ways past opened in item 229. The
eighth is listed on the same reasoning (item 249); it was not put to the owner by itself.

- **A merge after something that can move**, such as `tar -C out -xf a.tar && git merge origin/main`
  (also `cd`, `--git-dir`, `GIT_DIR=`). Anything that can move makes the place unknown for the
  rest of the line. Way round: run the merge as its own command.
- **A merge inside a quoted shell with a variable**, such as `bash -c "git merge $BRANCH"`. A merge
  beside a `$` or a backtick in text the guard does not parse is refused. Way round: run the merge
  as its own command.
- **A `git` command holding a backslash**, such as a Windows path after `-C`. The backslash sends
  the command to the older word rule. Way round: use forward slashes.
- **In a heredoc fed to a shell, `git merge` continued onto a next line that holds `$BRANCH`.**
  Continued lines are joined (item 211), so it reads as its one-line form. Way round: run the
  merge as its own command.
- **In a heredoc fed to a shell, a prose line that ends in a backslash and holds a `$`, before a
  `git merge` line.** The same joining. Way round: don't end a prose line with a backslash.
- **A merge after a `cd` or `git -C` to a path holding `~`, `*`, `?` or `$`**, such as
  `cd ~/src` or a Windows short name like `C:/PROGRA~1`. The guard cannot read such a path from
  the text, so it treats the place as `main`. A plain path is followed and allowed. Way round:
  spell the path out in full, or run the merge as its own command.
- **A heredoc that only `cat` or `tee` reads, whose text holds a `git merge` line**, such as notes
  written with `cat > notes.md <<'EOF'` that mention a `cd` and a merge. Every heredoc body is
  judged as commands, whatever reads it (on `main` too). Way round: write the file with the Write
  tool.
- **A read-only `git` command in `$(…)`, with the separate word "merge" soon after it**, such as
  `base=$(git merge-base a b); echo "== merge x"`. A `$(` outside quotes stops the guard from
  splitting the line, and the word rule then takes "merge", up to six words after `git`, for its
  subcommand. Way round: run the `git` command by itself, or leave the word out of the `echo`.

Measured in [`diagnosis/merge-guard-direction.md`](diagnosis/merge-guard-direction.md) and
[`diagnosis/merge-guard-heredoc-continuation.md`](diagnosis/merge-guard-heredoc-continuation.md);
the sixth in [`diagnosis/run-loop-2026-12-19/limits.md`](diagnosis/run-loop-2026-12-19/limits.md);
the seventh in [`diagnosis/run-a2-guards/heredoc229.md`](diagnosis/run-a2-guards/heredoc229.md);
the eighth in [`diagnosis/run-f1-followups/guards.md`](diagnosis/run-f1-followups/guards.md).

Plan approval (`check-plan-approved`) runs inside the Edit/Write dispatcher, but it is not a
`guards/` module ([`plan_gate.py`](../../scripts/enforcement/plan_gate.py) is Claude-only:
plan mode has no git-hook or CI equivalent), so it has no row here.

## Slash commands

These load as the `sartor` plugin (`/sartor:<name>`). Each is defined in
[`commands/`](../../commands/).

| Command | For |
|---|---|
| `eval` | run the eval harness on synthetic or real fixtures |
| `replay` | re-run `generate()` against a saved context file |
| `prompt-tune` | A/B a system-prompt edit through the prompt-override primitive |
| `tune-from-annotations` | the annotations-driven tuning loop, from brief to promoted edit |
| `bench` | cache-hit rate, latency and cost from the LLM call log |
| `inspect-context` | pretty-print and validate a saved `context_set` |
| `wiki-ingest` | compile changed sources into `docs/wiki/` |
| `wiki-self-update` | the bounded, cost-aware wiki repair loop |
| `wiki-query` | answer a question from the wiki, with citations |
| `wiki-lint` | the read-only wiki drift and coverage report |
| `wiki-audit` | fact-check one wiki page against its sources |
| `compliance-witness` | the read-only governance drift report |

## Subagents

These load as `sartor:<name>`. Each is defined in [`agents/`](../../agents/), and its
`model:` field is the pin.

| Subagent | Model | Used by |
|---|---|---|
| `eval-judge` | `claude-haiku-4-5-20251001` | the eval harness; interactive rubric grading |
| `wiki-scribe` | `claude-haiku-4-5-20251001` | `/wiki-self-update` (writes one page) |
| `wiki-grounding-auditor` | `claude-sonnet-5` | `/wiki-self-update` (audits one page; never its own) |
| `prompt-archaeologist` | `claude-sonnet-5` | eval regressions: proposes a prompt diff, never applies it |
| `tune-drafter` | `claude-sonnet-5` | `/tune-from-annotations` (drafts a candidate constant) |
| `headhunter` | `claude-sonnet-5` | recruiting-domain review of questions, bullets and rubric outcomes |
| `git-flow` | `claude-sonnet-5` | branch, commit and PR tasks under the project's rules |
| `ux-onboarding-designer` | `claude-sonnet-5` | onboarding audits of the user docs |
| `compliance-witness` | `claude-sonnet-5` | `/compliance-witness` |
| `n1-refuter` | `claude-sonnet-5` | the N=1 baseline pipeline ([`n1-baseline-pipeline.md`](n1-baseline-pipeline.md)) |
| `n1-judge` | `claude-opus-5` | the N=1 baseline pipeline |

Why some pins are dated snapshots and others undated aliases: `CLAUDE.md`, "Model-pin
convention".

## Skills

| Skill | Where | For |
|---|---|---|
| `doc-writing` | [`skills/doc-writing/`](../../skills/doc-writing/) | writing or revising a doc in the order the docs IA requires, ending with the doc lints |
| `context-structure-review` | [`skills/context-structure-review/`](../../skills/context-structure-review/) | auditing a repository's markdown and agent-instruction files against context-engineering practice (see [`skills/README.md`](../../skills/README.md)) |
