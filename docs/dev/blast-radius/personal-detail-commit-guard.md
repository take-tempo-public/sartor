# Blast radius — personal-detail-commit-guard

> **Branch:** `feat/personal-detail-commit-guard`
> **Status:** enumeration complete, written before the first edit to the surface. The first
> attempt to edit `scripts/enforcement/gitutil.py` was refused by
> `require-consumer-enumeration`; nothing in that file had changed when this was written.

---

## Surface

`scripts/enforcement/gitutil.py`. The change **adds two functions and changes no existing
one**:

- `staged_blob_ids(cwd=None) -> list[tuple[str, str]]`: the path and the staged blob id of
  each file this commit adds or changes, from one NUL-separated
  `git diff --cached --raw -z --no-renames --no-abbrev --diff-filter=ACM`.
- `staged_blobs(entries, cwd=None, max_bytes=...) -> Iterator[tuple[str, bytes]]`: the staged
  bytes of each entry, from one `git cat-file --batch` asked by blob id.
- `StagedReadError`: raised by `staged_blobs` when git's answer cannot be read.

Two imports are added at module level: `tempfile`, and `Iterator` and `Sequence` next to the
existing `Mapping`.

**Revised 2026-12-12, after the first commit of this branch (`71b35ea0`) and before the
second.** The first version added `staged_paths` and a `staged_blobs` that asked git for
`:<path>`. An automated review of that commit pointed out three things, each checked against
the code and found right: a path that is not valid UTF-8 was decoded with replacement and
then asked for under the wrong name, so git answered `missing` and the file was skipped
without a word; a blob was read whole whatever its size; and a malformed answer raised inside
the Bash dispatcher, which runs every Bash guard in one process. So the helpers now ask by
blob id, read at most `max_bytes` of each blob, and raise one named error that the guard turns
into a refusal. `staged_paths` is gone; it had one caller, on this branch only, and was never
on `main`. The enumeration below was re-run for the new names (`staged_blob_ids`,
`StagedReadError`: no hit outside this file before the edit).

Not changed: `repo_root`, `_run`, `git_branch`, `staged_files`, `staged_content`, their
signatures, their return values, and what they do on failure.

Why new functions instead of the existing two: `staged_content` runs one `git show` per path
and returns text; the new guard reads every staged file as bytes and runs inside a hook with
a timeout, so it needs one process for the whole list. `staged_files` returns git's quoted
form for a path outside ASCII and drops a file renamed and edited in one commit (filter `ACM`
with rename detection on). Changing either in place would change four existing guards, which
this branch is not about.

---

## Enumeration

Run on `feat/personal-detail-commit-guard` at `0e3c2db1` plus the untracked test file, before
any edit to the surface.

```
git grep -n "gitutil" -- ':!docs' ':!CHANGELOG.md'
```

23 lines in 14 files: 12 under `scripts/enforcement/`, plus `tests/test_evidence_gate.py`
(2 lines, both the path as a string). The non-test importers, by what they import:

| Importer | Imports |
|---|---|
| `adapters/claude_context_hook.py:55` | `git_branch`, `repo_root` |
| `adapters/git_hook.py:26` | the module; calls `git_branch` |
| `adapters/wiki_reminder_hook.py:33` | `repo_root` |
| `guards/block_merge_to_main.py:137` | `git_branch` |
| `guards/block_secrets.py:15` | the module; calls `staged_files`, `staged_content` |
| `guards/require_consumer_enumeration.py:56` | `git_branch`, `repo_root` |
| `guards/require_evidence_before_fix.py:47` | `git_branch`, `repo_root` |
| `guards/require_feature_branch.py:23` | `git_branch` |
| `guards/route_security_lint.py:22` | the module; calls `staged_files`, `staged_content` |
| `guards/ruff_changed.py:18` | the module; calls `staged_files` |
| `guards/validate_context.py:19` | the module; calls `staged_files`, `staged_content` |

`scripts/enforcement/blast_radius.py:155` names the path in the registry;
`scripts/enforcement/plan_gate.py:36` names the module in a comment.

```
git grep -n "staged_files\|staged_content\|staged_paths\|staged_blobs" -- '*.py'
```

12 lines. `staged_blobs`: 0 hits, the name is free. `staged_paths`: 0 hits as a module
attribute; `guards/block_secrets.py:88` and `:90` use it as a **local variable** name, which a
new module-level function in another module does not touch.

```
git grep -n "gitutil\b" -- tests
```

1 line (`tests/test_evidence_gate.py:325`). No test replaces an attribute of `gitutil`, so no
test double has to learn the new names. (The tests reach the staged helpers through the
guards, for example `tests/test_enforcement_core.py:780`.)

```
git grep -c "gitutil" -- docs CHANGELOG.md
```

14 files under `docs/`, 0 in `CHANGELOG.md`: dossiers, handoffs, one item and the board. All
are records or prose about earlier changes; none lists the module's functions as a contract.

Not searched, and why it does not matter here: JS, templates and CSS (the module is
Python-only tooling and is not imported by the app).

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `scripts/enforcement/gitutil.py` (`repo_root`, `_run`, `git_branch`, `staged_files`, `staged_content`) | no change | The branch adds beside them. |
| 2 | `scripts/enforcement/adapters/claude_context_hook.py:55` | no change | Uses `git_branch`, `repo_root` only. |
| 3 | `scripts/enforcement/adapters/git_hook.py:26` | update | Gains the new guard in `_pre_commit`; its use of `gitutil.git_branch` is untouched. |
| 4 | `scripts/enforcement/adapters/wiki_reminder_hook.py:33` | no change | Uses `repo_root` only. |
| 5 | `scripts/enforcement/guards/block_merge_to_main.py:137` | no change | Uses `git_branch` only. |
| 6 | `scripts/enforcement/guards/block_secrets.py:15,88,95` | no change | Keeps `staged_files` and `staged_content`. Its local `staged_paths` is unaffected. See Deferred. |
| 7 | `scripts/enforcement/guards/require_consumer_enumeration.py:56` | no change | Uses `git_branch`, `repo_root` only. |
| 8 | `scripts/enforcement/guards/require_evidence_before_fix.py:47` | no change | Uses `git_branch`, `repo_root` only. |
| 9 | `scripts/enforcement/guards/require_feature_branch.py:23` | no change | Uses `git_branch` only. |
| 10 | `scripts/enforcement/guards/route_security_lint.py:22,89,93` | no change | Keeps the existing helpers. See Deferred. |
| 11 | `scripts/enforcement/guards/ruff_changed.py:18,84,93` | no change | Keeps `staged_files`; ruff needs paths, not content. See Deferred. |
| 12 | `scripts/enforcement/guards/validate_context.py:19,75,79` | no change | Keeps the existing helpers. See Deferred. |
| 13 | `scripts/enforcement/guards/block_personal_detail.py` (new) | new consumer | The only caller of `staged_blob_ids` and `staged_blobs`, and the only handler of `StagedReadError`. |
| 14 | `tests/test_evidence_gate.py:315-325` | no change | Asserts that only `gitutil` reads `CLAUDE_PROJECT_DIR` as a root. The new functions read no environment variable. |
| 15 | `scripts/enforcement/blast_radius.py:155`, `scripts/enforcement/plan_gate.py:36` | no change | The registry entry and a comment. |

---

## Deferred

- **The three guards that read staged content one `git show` at a time** (`block_secrets`,
  `route_security_lint`, `validate_context`) could use `staged_blobs` and cost one process
  instead of one per file. Not done: it changes what three existing guards read (bytes in
  place of decoded text) and is outside "a commit-time guard for the item 213 check".
- **`staged_files` and a file renamed and edited in one commit.** Read from the code, not
  reproduced: with rename detection on, such a file has status `R`, which the default filter
  `ACM` leaves out, so `ruff_changed`, `block_secrets`, `route_security_lint` and
  `validate_context` may not see it. Whether git's default settings produce `R` in
  `--name-only` output here was not tested. Not changed on this branch; it goes into the
  handoff as an observation.

---

## Verification

- The new functions have one caller. `tests/test_personal_detail_commit_guard.py` drives it
  against a throwaway repository: staged against working content, a deletion, a rename with an
  edit, a binary blob, a path with a space, a path outside ASCII, and a count of the git
  processes started.
- That the existing functions are untouched: `git diff` on the surface shows additions only,
  and `tests/test_enforcement_core.py` (the per-guard matrix through the real adapters) and
  `tests/test_evidence_gate.py` pass unchanged.
- `mypy` in the gate checks the new signatures against the one caller.
