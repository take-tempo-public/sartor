# Blast radius — run-k1-install

> **Branch:** `chore/run-k1-install`
> **Status:** one dossier for the whole run; each unit adds its own section before its first edit. Unit `recall`:
> enumeration complete.

---

## Surface

Unit `recall` (item 145). No file in this section is on the gated registry; it is written because two things here are
shared contracts.

- `recall/sources/git_grep_source.py`: `GitGrepSource.__init__` gains one optional keyword, `shipped_files`; `search`
  and `refresh` use that list instead of git when the list exists and the root has no `.git`.
- `scripts/build_vector_index.py`: a new flag, `--from-tree`; a new file in the index folder, `shipped_files.txt`; a
  build that indexed nothing exits non-zero.
- `Dockerfile` (the index step) and `.dockerignore` (local files it let through).

---

## Enumeration

`rg "git_grep_source|GitGrep|build_vector_index|vector_index|_run_check|_tracked_files"` over the tree, records
excluded; `rg -l "Dockerfile|dockerignore"` over `tests scripts .github docs/wiki docs/user`;
`rg "\.sha\b" recall blueprints/assistant.py static/*.js`.

## Consumers

| Consumer | Decision |
|---|---|
| `blueprints/assistant.py` `_build_sources`, the one production caller of `GitGrepSource` | **update**: passes the list's path |
| `recall/__init__.py`, `recall/sources/__init__.py` | no change: they re-export the class |
| `tests/test_git_grep_source.py` | no change: every call omits the keyword, so today's path is what it still tests |
| `Unit.sha` readers | no change: no reader outside `recall/`, and `""` is already the value when git fails |
| `app.py` `_run_setup` (`sartor --setup`) | no change: it calls the build without the flag, in a checkout only |
| `preflight.py` `vector_index_capability` | no change: it reads the embeddings, chunks and model, whose names stay |
| `scripts/vector_index_probe.py`, `scripts/vector_before_after_eval.py` | no change: they read the index, not the list |
| `scripts/wheel_smoke.py` `_tracked_files` | no change: its own function with the same name |
| `scripts/enforcement/gitutil.py` | no change: it names the two files in a docstring only |
| `tests/test_data_root.py` `TestImageShipsItsFiles` | no change: its `.dockerignore` rules stay |
| `.github/workflows/docker.yml`, `release.yml` | no change (the plan forbids it): they build the `Dockerfile` as it is |
| `docs/user/install.md` | **update**: it says the index is not in the image |

## Deferred

- The architecture and wiki pages that name the index build: `closeout` runs the wiki pass for the branch.
- A wheel install has no list and no git, so its text-search tier still returns nothing. Unit `recall` covers the image.

---

# Unit `imagecheck` (item 145)

## Surface

A new job, `image-check`, in `.github/workflows/ci.yml`, and three new files under `tests/`. No gated surface is edited.
The workflow file is the shared thing here: it is edited because its jobs are read by tests and by `scripts/ci_wait.py`.

## Enumeration

`rg -l "ci\.yml|workflows"` over `tests scripts docs .github`, records excluded; `rg "wheel-smoke|Wheel build"` over
the tree, because that job is the pattern this one follows.

## Consumers

| Consumer | Decision |
|---|---|
| `tests/test_enforcement_coverage.py` (cuts the file between `quality:` and `wheel-smoke:`) | no change: the new job goes after `wheel-smoke` |
| `tests/test_ci_workflow_timeouts.py` | no change: it reads the `ux` job only |
| `scripts/ci_wait.py` and its drift test | no change: they read the trigger's base branch and branch protection, not the job list. The new job is advisory until the owner makes it required |
| `tests/test_egress_allowlist.py` | no change: the check speaks HTTP to the container on 127.0.0.1, and `tests/` is outside its scan. That is also the right home: the check is a test and must ship in neither the wheel nor the image |
| `tests/test_wheel_install.py`, `tests/test_release_workflows.py` | no change: they read other jobs |
| `blueprints/assistant.py` `_build_sources`, `recall` types, `parser.py` | no change: the probe calls them inside the image, so renaming one turns the job red |
| `Dockerfile`'s one build step, read by `docker.yml`, `tests/test_shipped_files_search.py` and `tests/test_data_root.py` | **update** (the job's first run was red): it installs `libatomic1` before Playwright runs. The readers are unchanged: none reads the lines before Chromium |

## Deferred

- The job's name in branch protection: the owner's step ("Image now, starters later").
- arm64: `docker.yml` builds it, this job does not.

---

# Unit `contract` (item 145)

## Surface

- `save_key.py`, a new root module: `python -m save_key` reads the API key from standard input. The function that writes
  the key file moves there from `app.py`, where `_write_api_key` stays as its name.
- `scripts/wiki_relevance.py` (gated): two new names in `KNOWN_RELEVANT_TOP_LEVEL`, `save_key.py` and
  `docs/dev/starters.md`. No rule changes.
- `docs/dev/starters.md`, a new page. Its tables are read by `tests/starters/`, so their shape is a contract too.

## Enumeration

`git grep -n "_write_api_key"`; `git grep -n "wiki_relevance"` over `*.py`, `*.yml`, `*.json`; `git grep -n "preflight"` in
`pyproject.toml`, `tests/`, `scripts/` and `docs/dev/architecture.md`, because a root module is registered where that one is.

## Consumers

| Consumer | Decision |
|---|---|
| `app.py` `_prompt_for_api_key` | no change: it calls `_write_api_key`, now imported |
| `tests/test_setup_api_key.py` (calls and replaces `app._write_api_key`) | no change: the name is still in `app` |
| `scripts/wiki_relevance.py` `KNOWN_RELEVANT_TOP_LEVEL` | **update**: the two names, counted as relevant like their neighbours |
| `scripts/wiki_freshness.py`, the reminder hook, `scripts/enforcement/blast_radius.py`, `tests/test_wiki_relevance_classification.py` | no change: they call `is_wiki_relevant` or compare the sets with the tree |
| `pyproject.toml` `py-modules` and the strict typing list | **update**: a module missing from the first is missing from a wheel |
| `docs/dev/architecture.md` module map | **update**: one row |
| `scripts/doc_registry.py` `PUBLISHED`, `docs/dev/README.md` | **update**: the page is listed beside `releasing.md` |
| `Dockerfile` | no change: `python -m save_key` runs from `/app`, where the source is |
| units `startwin`, `startunix`, `backup`, `startci` | they build to the page and test with `tests/starters/` |

## Deferred

- `sartor --setup` keeps its own prompt. It does more than save a key, and it serves the source install.

---

# Unit `startwin` (item 145)

## Surface

- `starters/sartor-windows.ps1`, a new file in a new root folder.
- `scripts/wiki_relevance.py` (gated): one new name in `KNOWN_RELEVANT_TOP_LEVEL`, `starters`. No rule changes.
- `.gitattributes`: a rule for `*.ps1`, the first such file.
- `docs/dev/starters.md`: two new messages (`menu-ask`, `icon-failed`) and five rules made exact. Its tables are read by
  tests.

## Enumeration

`git grep -nE "KNOWN_RELEVANT_TOP_LEVEL|gitattributes" -- '*.py' '*.yml'`; `git grep -n "starters"` over `*.py`, `*.toml`,
`*.yml`, `*.md`, records excluded.

## Consumers

| Consumer | Decision |
|---|---|
| `scripts/wiki_relevance.py` `KNOWN_RELEVANT_TOP_LEVEL` | **update**: `starters`, relevant like the other shipped code |
| `tests/test_wiki_relevance_classification.py`, `scripts/wiki_freshness.py`, the reminder hook | no change: they call the module or compare it with the tree |
| `tests/test_gitattributes_coverage.py` | no change: it asks git, and fails without the new rule |
| `tests/starters/contract.py`, `tests/test_starter_contract.py` | no change: they read whatever rows the page has |
| units `startunix` and `backup` | they build to the page as it now is |
| the wheel (`pyproject.toml` lists its modules) and the image (it copies the tree) | no change: the wheel leaves `starters/` out; the image gets two small unused files |

## Deferred

- `backup`, `restore`, `update` and the yes to an update: unit `backup`. Until then a yes stops with `backup-failed`.

---

# Unit `startunix` (item 145)

## Surface

No gated surface is edited. Three shared things are:

- `starters/sartor-unix.sh`, a new file. `*.sh` has its line-ending rule, and `starters` is already on the wiki list.
- `docs/dev/starters.md`: a section on the icon, and three rules made exact. No row of a table that tests read changes.
- `tests/starters/`: the tests both starters share move from `tests/test_starter_windows.py` to `scenarios.py`, and
  `harness.py` gains `posix_shell()`, which was `_sh()` in `tests/test_starter_contract.py`.

## Enumeration

`git grep -nE "starters|test_starter|LATER_COMMANDS|LATER_MESSAGES|StandIn"` over `*.py`, `*.toml`, `*.yml`, `*.md`,
records excluded.

## Consumers

| Consumer | Decision |
|---|---|
| `tests/test_starter_windows.py` | **update**: it runs the moved tests through `Shared`; the names are compared in the entry |
| `tests/test_starter_contract.py` | **update**: it takes `posix_shell()` from the harness, and so runs its calls under `dash` here |
| `tests/conftest.py` | **update**: one line, so that a failed assert in the moved tests shows its values |
| `tests/test_tree_walk_gate.py` | no change: no new recursive walk |
| `tests/starters/contract.py` | no change: it reads three tables by their headings, which stay |
| unit `backup` | empties `LATER_COMMANDS` and `LATER_MESSAGES`, now in `tests/starters/scenarios.py`, once for both starters |
| unit `startci` | runs `tests/test_starter_unix.py` on macOS and Linux, with `curl` and `wget` present on Linux |
| the wheel and the image | no change: as for the Windows starter |

## Deferred

- `backup`, `restore`, `update` and the yes to an update: unit `backup`. Until then a yes stops with `backup-failed`.

---

# Unit `backup` (item 145)

## Surface

No gated surface is edited. Shared things are:

- `docs/dev/starters.md`: the rules for a backup, a restore and an update made exact; one call changed (`restore-create` exits
  3 when the file is no backup, so a starter can tell "nothing changed" from "stopped partway"); one new message,
  `restore-half`. Its tables are read by tests.
- `tests/starters/engine.py`: its restore gives the same exit code 3. `tests/starters/scenarios.py`: `LATER_COMMANDS` and
  `LATER_MESSAGES` go, and the shared tests of the three commands come.
- Both starters: the three commands, and a yes to an update.

## Enumeration

`git grep -nE "restore-create|restore-bad|LATER_(COMMANDS|MESSAGES)|update-ask|backup-(done|failed|start|nothing)|Backup-Data|back_up"`
over `*.py`, `*.toml`, `*.yml`, `*.md`, `*.ps1`, `*.sh`.

## Consumers

| Consumer | Decision |
|---|---|
| `tests/test_starter_contract.py` | **update**: a bad file must exit 3, with the real `tar` |
| `tests/starters/contract.py` | no change: it reads whatever rows the page has |
| `tests/test_starter_windows.py`, `tests/test_starter_unix.py` | the shared tests reach them through `Shared`; each gets what only its system has |
| `starters/sartor-windows.ps1`, `starters/sartor-unix.sh` | **update**: they carry the page's messages and calls |
| `tests/image_check.py`, `.github/workflows/ci.yml` | no change: they make no backup |
| units `startci`, `docs` | they run the tests and describe the commands as they now are |

## Deferred

- The backup and restore commands in a real container: no unit runs them. The attended install on the owner's computer is
  the first.

---

# Unit `startci` (item 216)

## Surface

No gated surface is edited. Shared things are:

- `.github/workflows/ci.yml`: a new job, `starters`, once for each of three systems.
- `tests/starters/harness.py`: a missing program fails a test instead of skipping it where CI says so; a port left waiting by
  an earlier test can be used again; the search for the test's key does not follow links.
- `tests/starters/app.py`: its server no longer looks up this computer's name.
- `docs/dev/starters.md` and both starters, in the fix round: a backup waits for a name that is not taken.

## Enumeration

`git grep -nE "port_block|posix_shell|secret_seen_in|HTTPServer|pytest.skip" -- tests/starters "tests/test_starter*"` and
`git grep -lE "ci.yml" -- tests scripts docs`, records excluded.

## Consumers

| Consumer | Decision |
|---|---|
| `tests/test_enforcement_coverage.py` (cuts the file between `quality:` and `wheel-smoke:`) | no change: the job goes after `image-check` |
| `tests/test_ci_workflow_timeouts.py`, `tests/test_image_check.py`, `tests/test_wheel_install.py` | no change: each reads its own job |
| `scripts/ci_wait.py` | no change: the jobs are advisory until the owner makes them required |
| `tests/test_starter_windows.py`, `tests/test_starter_unix.py`, `tests/test_starter_contract.py` | **update**: their "no such shell here" skips go through the harness |
| `tests/starters/scenarios.py` | **update**: the port a test takes itself is bound as the harness binds one |
| `tests/starters/engine.py` | no change: it starts `app.py` with the same arguments |
| every maker of a backup in the starters (`backup`, `update`, a yes to an update, `restore`) | **update**, in the one place that names the file: `copy_data_out`'s caller and `Copy-DataOut` |
| the readers of the name (`tests/starters/scenarios.py`; a person) | no change: the form of the name is the same |
| the `quality` job | no change: it also runs these files, on Linux, without the setting, so a skip stays a skip there |

## Deferred

- The jobs' names in branch protection: the owner's step, once they have been stable.

# Unit `docs` (item 145)

## Surface

No gated surface is edited. `docs/user/install.md` is rewritten, and other pages and code point at its headings.

## Enumeration

`git grep -nE "install\.md|releasing\.md|SECURITY\.md#"` over the tree, records excluded, and `rg "What gets"` in
`dashboard/`.

## Consumers

| Consumer | Decision |
|---|---|
| `docs/user/walkthrough.md` (`#troubleshooting`), `README.md` (`#local-development-headless--container--ci-runs-f-18`) | no change: both headings stay |
| `dashboard/templates/dashboard.html` (names the section "What gets downloaded & why") and the `what-gets-downloaded` anchor | no change: both stay |
| `docs/wiki/pages/troubleshooting.md` (names the section "API key: keep it out of your shell history") | no change: it stays |
| `app.py` (names the "Local development" section), `tests/test_preflight.py`, `tests/test_pdf_capability_ui.py` | no change: the source install stays in the guide |
| `tests/image_check.py` (starts the container "as `docs/user/install.md` does") | no change: the run by hand stays, shorter |
| `tests/test_release_workflows.py` (`TestReleasingRunbook`) | no change: the runbook keeps the tag pushed by name and still says what the TestPyPI job is |
| `scripts/doc_registry.py`, `scripts/wiki_relevance.py` | no change: no page is added, moved or removed |

## Deferred

- `README.md` still plans `pip install sartor` and shows a container command without a version. The plan gives this unit
  three pages; the card tells the close-out.
