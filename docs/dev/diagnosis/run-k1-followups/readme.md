# Run k1-followups, unit readme

Branch `chore/run-k1-followups`. The run's brief is `docs/dev/diagnosis/run-k1-followups.md`.

## What was done

- **`README.md`, Install section.** It opens with "Not published yet", says Sartor will install with one pasted line, and
  points at `docs/user/install.md` for that and for the systems it supports; no floor number is repeated. The source
  install stays, with its needs beside it. Gone: the planned `pip install sartor` / `uvx sartor`, and the `docker run`
  command with no version. The guide has the by-hand command, with a version.
- **`tests/test_install_guide.py`.** One test fails while `README.md` installs `sartor` from the package index (`pip`, `pipx`,
  `uvx`, `uv`) or names the image without a version. A second shows that the search finds four such commands and does not
  mistake the source install for one.

This settles line 7 of the K1 handoff's part 1, and gives `README.md` the mechanism that handoff declared missing.

## The test, red first

On the old `README.md`:

```text
E   AssertionError: assert ['pip install... 'uvx sartor'] == []
E     Left contains 2 more items, first extra item: 'pip install sartor'
E   AssertionError: assert ['ghcr.io/tak...ublic/sartor'] == []
E     Left contains one more item: 'ghcr.io/take-tempo-public/sartor'
2 failed, 4 passed, 10 deselected
```

## Refusals

The interrogative pause, once, on the first Edit. No other.

## Not seen, and limits

- The test reads commands. A sentence that promises PyPI without one ("a package is planned") passes it: unenforced.
- **Nothing checks that "Not published yet" is removed at the first release**, here or in the install guide.
- The page was not looked at as GitHub or the docs site renders it. Its links were checked by `scripts/check_doc_links.py`.
- `docs/dev/RELEASE_ARC.md` and `docs/dev/RELEASE_CHECKLIST.md` also name the old path. The unit's scope is `README.md`; not
  changed.

## The gate

A fast gate; its result is in this unit's card, because nothing may be committed after it.
