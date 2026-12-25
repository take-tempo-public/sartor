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
