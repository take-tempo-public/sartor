# Run a4-leftovers, unit k1draft

Branch `chore/run-a4-leftovers`. The run's brief is `docs/dev/diagnosis/run-a4-leftovers.md`.

Docs only. The draft for the owner is [`../run-k1-draft.md`](../run-k1-draft.md).

## What was done

- **`run-k1-draft.md`:** nine units in order, what each needs from the owner, what cannot be tested without the owner or
  before a publish, nine open questions with a recommendation each, and which of run B's work depends on K1 (none).
- **Items 145 and 216:** a dated section on each states the current scope, around the starter. No text was removed and
  no status changed. Both titles and summaries were replaced, because the program doc says K1's scope supersedes them;
  the old ones are quoted in the new sections.
- **`BOARD.md`** regenerated; `work_items check` passes over 250 files.

## Found while reading

- **The assistant loses two of its search tiers in the image, not one.** Item 145 records the missing recall index. The
  text-search tier also needs git (`recall/sources/git_grep_source.py:135`), which the image does not have. Read from
  the code, not seen in a container.
- **GitHub's "latest release" address skips pre-releases** (its REST documentation, read 2026-12-24), so an alpha's
  pasted line must name a version.
- **CI would see K1's image only at the close-out** under this run's method, because only the last unit pushes. The
  draft's question 1 asks for an early push.
- **Item 216 is `blocked` on a question the owner has answered.** The brief forbids a status change here, so the item
  says so and leaves it to K1's sitting.

## Refusals

The one-time pause on the first Write (item 87) fired once. The identical call was re-run, as its message says. No other
hook refused anything.

## Not seen

- No image was built, started or pulled. The container facts are from the build of 2026-10-16, or read from the files.
- Whether GitHub's registry already holds an image: the token may not list packages.
- Linux was not run here, and CI has not seen this branch.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
