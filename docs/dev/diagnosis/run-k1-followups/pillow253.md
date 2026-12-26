# Run k1-followups, unit pillow253

Branch `chore/run-k1-followups`. The run's brief is `docs/dev/diagnosis/run-k1-followups.md`.

## Result

Sartor does not reach the pillow flaw, and no fixed release exists yet. No code, `pyproject.toml` or constraints change.
The finding, with its `path:line` trail, is in `docs/dev/work/items/0253-pip-audit-red-on-a-pillow-advisory.md`, which stays
`watching`.

## Where the sources disagree

The plan changes a version "only when the advisory itself names a fixed one". The two copies of the advisory differ:

- GitHub's advisory database: `"first_patched_version": null`, range `<= 13.0.0`.
- Pillow's repository advisory: `"patched_versions": "13.1.0"`.

PyPI settles it for now: its newest pillow is 13.0.0 (2026-10-16), and the repository has no 13.1.0 tag. A bound of
13.1.0 could not be installed.

## Seen

The pinned versions (pillow 13.0.0, pdfplumber 0.11.11, pdfminer.six 20260107, pypdfium2 5.16.0), installed as Windows wheels
in a temporary folder, with this repo's `parser.py`:

```text
images on page 1: 1
parse_resume format: .pdf
ImageMath modules loaded after parse: []
control, after importing it: ['PIL.ImageMath', 'PIL._imagingmath']
```

The search for `ImageMath` in the packages' files was made on the Linux wheels, which the image uses.

## Refusals

- `verify-binary-on-path` refused a command that named `free`, which this machine does not have. The command was re-run without
  it.

## Not seen

- The crash was not reproduced, and the pip-audit job was not run again.
- One PDF was run, not many. The claim rests on the search of the files; the run agrees with it.
- `python-pptx` also asks for pillow on this machine. Sartor does not depend on it.

## The gate

A fast gate; its result is in this unit's card, because nothing may be committed after it.
