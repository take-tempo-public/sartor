# Blast radius — run-f1-followups

> **Branch:** `chore/run-f1-followups`
> **Status:** complete for units `pipeline72` and `guards`. Both units' sites are under `## Consumers`.

## Unit pipeline72 (item 72)

---

## Surface

- **`ui_pages/selectors.py`** (gated): one new constant, `Pipeline.ROW_PENDING = ".pipeline-row-pending"`. No existing
  constant is renamed, removed or given another value.
- Not gated, listed because it is a shared response: `GET /api/candidates/roster` (`blueprints/users.py`,
  `candidate_roster`). Each row of `applications[]` gains one key, `pending_proposals`. `candidates[]` is unchanged.
- Not gated: the row built by `_renderPipelineRow` (`static/app.js`) gains one badge, and only when the count is above 0.

---

## Enumeration

Run over the whole tree with `git grep` at `0f7dc092`, before the first product edit:

```text
git grep -lE 'ui_pages(\.selectors)?( |\.)?.*import|import ui_pages' -- '*.py'
    -> 3 scripts, 1 unit test, the browser tier (conftest, a11y, flows, regression), 12 files in ui_pages/ besides selectors.py
git grep -nE '\bPipeline\.[A-Z_]+|import .*\bPipeline\b' -- '*.py'
    -> 3 browser test files and ui_pages/pipeline.py; nothing in scripts/
git grep -nE 'pipeline-row' -- '*.py' '*.js' '*.css' '*.html'
    -> static/app.js (_renderPipelineRow only), static/style.css, ui_pages/selectors.py
git grep -n 'candidates/roster\|candidate_roster' -- '*.py' '*.js' '*.html' '*.mjs' '*.ts*' '*.json' '*.yml'
    -> blueprints/users.py, static/app.js (2 fetches), templates/index.html (2 comments), 5 test files
git grep -n 'pipeline-row-pending\|ROW_PENDING'
    -> item 72's own text only; the names are free
git grep -n 'pending_proposals' -- static
    -> 0 hits
```

The last line contradicts item 72, which says the count is "still visible once a candidate opens the detail modal". The
API returns it there (`blueprints/applications.py`, `get_application`), but nothing in the page has read it since
`3cfb98da`.

---

## Consumers

| # | Site | Decision | Rationale |
|---|---|---|---|
| 1 | `ui_pages/selectors.py` `Pipeline` | update | gains `ROW_PENDING` |
| 2 | `ui_pages/pipeline.py` | no change | reads `PANEL`, `BOARD`, `ROW`; finds a row by its title text, which the badge does not alter |
| 3 | `tests/ux/regression/test_20260707_first_run_flow.py` | no change | reads `ROW_COMPANY`; the badge is a separate element |
| 4 | `tests/ux/regression/test_20260707_recruiter_roster_pipeline.py` | no change | reads `ROW`, `BOARD`, `COUNT`; seeds no proposal, so no badge |
| 5 | `tests/ux/regression/test_20261208_pipeline_show_retired.py` | no change | reads `ROW`, `ROW_RETIRED`, `COUNT`, `SHOW_RETIRED`; seeds no proposal |
| 6 | `tests/ux/regression/test_20261228_pipeline_one_reload_per_action.py` | no change | pins one roster request for each action; the badge adds no request |
| 7 | Every other importer of `ui_pages` (the 3 scripts, `tests/test_wizard_compose_wait_cards.py`, the rest of the browser tier) | no change | none names the `Pipeline` class; an added constant can't reach them |
| 8 | `static/app.js` `refreshPipeline` | update (its row renderer) | reads `applications[]` |
| 9 | `static/app.js` `loadCandidateRoster` | no change | reads `candidates[]` only |
| 10 | `tests/test_users_routes.py` `TestCandidateRoster` | update | asserts selected keys, never a whole row; gains the count's tests; its ceiling of 6 queries still holds |
| 11 | `tests/test_profile_delete.py` | no change | compares the whole body with no profile left, which returns before any query |
| 12 | `web_infra/openapi.py` | no change | the roster route has no response model there |
| 13 | `static/style.css` | update | one rule for the badge |
| 14 | Text that says the route costs two queries: `blueprints/users.py` (module and function docstrings), `static/app.js`, the route test's docstring | update | it becomes three |
| 15 | `docs/user/iterating.md` ("Each card shows ...") | update | names what a card shows |
| 16 | `docs/wiki/pages/recruiter-pipeline-tab.md` | deferred | the close-out's wiki pass |

### Unit guards (item 251): `scripts/enforcement/gitutil.py`

**What changes in `gitutil.py`.** `staged_files` raises `StagedReadError` when git fails or cannot be started, where it
gave `[]`; it lists with `-z`, so a name outside ASCII comes back as it is and not quoted. `staged_content` raises where
it gave `""`. New: `in_a_repository(cwd)`, moved from `block_personal_detail._in_a_repository`. Unchanged: `_run`,
`git_branch`, `repo_root`, `staged_changes`, `staged_blob_ids`, `staged_blobs`, `StagedReadError`, `GIT_COMMIT_RE`.

**Why `-z` belongs to it.** Tried in a throwaway repository: a staged `café.txt` is listed as `"caf\303\251.txt"`, and
`git show` on that name exits 128. Today that reads as empty content. With the raise alone, every commit holding such a
name would be refused.

Run over the whole tree at `74f03f91`, before the first edit:

```text
git grep -nE "staged_files|staged_content" -- . ':!docs/dev/diagnosis' ':!docs/dev/handoffs'
    -> code: gitutil.py, 4 guards (rows 17 to 20), tests/test_commit_guards_item226.py; the rest is prose in records
git grep -nE "getattr\(gitutil|import gitutil|from scripts.enforcement.gitutil"
    -> 16 importers under scripts/, 4 test files; no alias, no re-export, no string lookup
git grep -nE "template_text|check_secrets|_tracked_files"
    -> two template_text functions and their readers (rows 24, 25); ci_backstop.py and its test (row 23);
       build_vector_index.py and wheel_smoke.py each have their own _tracked_files
git ls-files, names with a byte outside ASCII; git ls-files -s, modes but 100644 and 100755
    -> 0 and 0: no quoted name, submodule or symlink is tracked here today
```

| # | Site | Decision | Rationale |
|---|---|---|---|
| 17 | `guards/block_secrets.py` `git_precommit_check` | update | reads through `staged_blob_ids` and `staged_blobs`: a failed read is a refusal, a submodule entry is left out, and one process reads all files where each cost one `git show`. No size cap, as before |
| 18 | `guards/route_security_lint.py` `git_precommit_check` | update | catches `StagedReadError`, refuses by name |
| 19 | `guards/validate_context.py` `git_precommit_check` | update | the same |
| 20 | `guards/ruff_changed.py` `claude_check` and `git_precommit_check` | update | the same. `claude_check` still allows a folder in no repository, where there is nothing to commit |
| 21 | `guards/block_personal_detail.py` | update | `_in_a_repository` moves to `gitutil`; its behaviour does not change |
| 22 | `path_rules.py`, `block_failing_work_items.py`, `block_stale_handoff_stamp.py` | no change to what they read | they use `staged_changes`, `_run`, `staged_blob_ids`; `path_rules` gains the shared refusal text |
| 23 | `ci_backstop.py` `_tracked_files`, `check_secrets` (own git call, not `gitutil`) | update | lists with `-z`; a listed file it cannot read is a refusal that names it |
| 24 | `require_consumer_enumeration.template_text` and `evidence.template_text`, read by the two dossier guards' `decide` | update the two `decide` functions only | a `TEMPLATE.md` that is not UTF-8 is a refusal. `evidence.py` is gated and is not edited |
| 25 | `claude_context_hook.capture_before_compact` reads `evidence.template_text` | no change | a warning to the person, not a guard; it cannot refuse |
| 26 | The other importers: `claude_context_hook.py`, `git_hook.py`, `wiki_reminder_hook.py`, `block_merge_to_main.py`, `block_record_rewrite.py`, `require_feature_branch.py`, the two dossier guards | no change | they use `git_branch`, `repo_root` or `GIT_COMMIT_RE` |
| 27 | `tests/test_commit_guards_item226.py` | no change | its fakes keep the signature; its real-git cases use plain names |
| 28 | `tests/test_shared_commit_pattern.py`, `test_commit_time_dossier_rules.py`, `test_personal_detail_commit_guard.py`, `test_ci_backstop_*.py` | no change | must pass as they are |
| 29 | `docs/wiki/` | deferred | no page names either function; the close-out's pass decides |

---

## Deferred

- Row 16, to `closeout`, which owns the run's one wiki pass.
- Row 29, to the same pass.
- A `TEMPLATE.md` that is missing or locked still reads as `""`, so the check it feeds (an untouched copy is refused) is
  off then. Repositories without the file rely on it. Named in the unit's entry.
- The detail window still shows no count. Item 72 asks for the row; the wrong sentence in the item is corrected there.

---

## Verification

- A missed reader of the row or the response would fail in rows 3 to 6, 10 or 11; all are run with the change in place.
- `test_avoids_n_plus_1_query_growth` compares the query count for 2 and for 6 candidates, so a count per row fails it.
- Unit guards: `tests/test_guards_failed_reads.py`, one test for each failed read, plus the positives (a name outside
  ASCII, a submodule, a folder in no repository) that a raise alone would have broken.
