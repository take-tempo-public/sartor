# Run k1-install, unit recall

Branch `chore/run-k1-install`. The run's brief is `docs/dev/diagnosis/run-k1-install.md`.

## What was done

- **`scripts/build_vector_index.py --from-tree`** (new flag, for the image build): lists the folder's text files by
  walking it, saves the list as `db/vector_index/shipped_files.txt`, and builds the index from it. It refuses a git
  checkout. It leaves out user-data folders, secrets, databases, caches and any name that starts with a dot. In both
  modes, a build that indexed nothing now exits non-zero, and a missing git is named instead of a traceback.
- **`recall/sources/git_grep_source.py`**: with no `.git` and a list present, the search reads the listed files and
  gives the answer `git grep` gives. It never opens a file that is not listed. A checkout still uses git.
- **`blueprints/assistant.py`** passes the list's path.
- **`Dockerfile`**: the index step uses the flag and has no fallback, so a failure stops the image build.
- **`.dockerignore`**: now also excludes `.env*` files, the database's side files, the instance file, root log files, local
  tool folders and the docs site's build output. An image built from a working clone, which the attended test will use,
  would have picked these up.
- `docs/user/install.md` (two passages that said the index is not in the image), `docs/dev/memory-architecture.md`,
  item 145, and the branch's dossier `docs/dev/blast-radius/run-k1-install.md`.

## Red first

`tests/test_shipped_files_search.py`, before the change: 23 failed, 1 passed. The one pass was empty (argparse also
exits 2), so that test now matches the message `indexed nothing`. Failure lines:

```text
E   FileNotFoundError: [Errno 2] No such file or directory: 'git'
E   TypeError: GitGrepSource.__init__() got an unexpected keyword argument 'shipped_files'
E   AssertionError: assert '&& python -m scripts.build_vector_index --from-tree ' in 'RUN python -m pip install ...
```

After: these tests and the neighbouring files, 66 passed.

## Seen in a plain folder with no git on the path

The branch's files minus most of what `.dockerignore` drops, copied to a temporary folder, with the real model:

```text
git visible: None
build rc 0 48.1 s
vector index built: 10178 chunks (dim 256)
shipped 1394 listed 1370 listed but not shipped 0
_safe_username 20 AGENTS.md:12 0.01 s
zzqqxxnomatch 0 None 0.55 s
```

The 24 files left out are images, Word files, logs and dot files. A word found nowhere is the slow case for the text
search, because it reads every listed file; `git grep` took 0.95 s for one in the clone.

## Costs and limits

- The image build now needs Hugging Face to answer: a network failure there fails the build (the plan's choice).
- Citations in the image carry no commit, because the image does not know its own.
- `tests/` and `evals/` are not in the image, so the assistant there cannot quote them. A clone can.
- A wheel install has neither git nor the list, so its text search still finds nothing. Not in this unit.

## Refusals

- `block-doubled-backslash` and `block-long-bash-command` refused one long shell command. Their messages name the Write
  tool as the way through, and it was used.
- The one-time pause on the first Write (item 87) fired once; the call was re-run.

## The first fast gate failed

On `aab2d689`: 1 failed, 5755 passed, in 14:46. `tests/test_tree_walk_gate.py` refuses a recursive walk that is not on its
reviewed list, and the new one was not:

```text
E       unlisted or wrong count: {'scripts/build_vector_index.py': 1}
```

The gate exists to keep walks out of `.claude/worktrees`. The usual way, asking git for the files, is what the image
cannot do. The walk is now listed with its reason: it refuses a git checkout and enters no folder whose name starts
with a dot. The test for what the list leaves out now has a `.claude/worktrees` file in it.

## Not seen

- A container: no image was built. The model download inside the image, the index under the image's own user, and
  whether the `.dockerignore` rules match as written are for `imagecheck`.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
