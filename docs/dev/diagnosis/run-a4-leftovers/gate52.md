# Run a4-leftovers, unit gate52

Branch `chore/run-a4-leftovers`. The run's brief is `docs/dev/diagnosis/run-a4-leftovers.md`.

## What was done

Item 52's narrow fix, in `scripts/gate.py`. One commit.

1. **The gate refuses untracked files.** Before any step, and before the memory check, it lists what git neither tracks
   nor ignores, from the repository root. Any such file is a refusal that names it (the first 20, then a count) and
   says to `git add` or ignore it. A failed listing is a refusal too. It also runs in CI and with `--fast`. A ledger
   shard has no exemption, as the brief says.
2. **The gate type-checks for Linux.** A new step, `mypy --platform linux .`, follows `mypy .`. It is skipped, and the
   log says so, on a Linux host. Its cache is `.mypy_cache/linux`, already covered by `.gitignore` and `.dockerignore`.

Item 52 has an Updates entry and stays `watching`. `CONTRIBUTING.md` tells a contributor to `git add` new files first.
`scripts/gate.py` is not a gated surface, so the branch dossier is unchanged.

## Red first

The new tests, and the old ones that now stub the new check, before the change: `8 failed, 31 passed, 3 skipped,
17 errors`. The errors are the shared fixture, which could not replace a function that did not exist yet.

```text
E   AttributeError: module 'scripts.gate' has no attribute '_check_untracked'
E   KeyError: 'mypy --platform linux .'
```

After it, with the doc lints: `83 passed, 3 skipped`. The untracked tests use a real throwaway repository.

The check was then run on this checkout, with this entry file still untracked:

```text
gate: REFUSED -- 1 file(s) neither tracked nor ignored:
gate:   docs/dev/diagnosis/run-a4-leftovers/gate52.md
```

## The Linux pass, timed here

`python -m mypy --platform linux --cache-dir .mypy_cache/linux .`: 230 s the first time, with the cache empty, and 9 s
warm, both `Success: no issues found`. Run A3 measured 256 s and 9 s. A fresh clone pays the slow run once.

## Refusals

One command, refused before it ran, by `block-doubled-backslash` and `block-long-bash-command`: a heredoc script that
would have added the tests. Both messages name the Write tool, and it was used. The interrogative pause fired once, as
expected, and the same call was run again. No escape hatch was used.

## Read, not acted on

- Item 52 points at `docs/dev/gate-window-class-study.md`, which now lives in `docs/dev/archive/`.
- `docs/wiki/pages/code-module-map.md` says the gate has "Two preflights first" and lists its steps. Both are now out
  of date; the wiki pass is `closeout`'s.

## Not seen

- The new check in GitHub's CI. A checkout there should hold no untracked file, because what `pip install -e` leaves is
  ignored; that was read from `.gitignore` and the setup action, not run.
- The Linux step catching a real `sys.platform` error: the tests check the command, not mypy's own behaviour.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
