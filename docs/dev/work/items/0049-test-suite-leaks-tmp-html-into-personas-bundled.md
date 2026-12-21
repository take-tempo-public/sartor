```toml
schema = 1
id = 49
kind = "item"
status = "closed"
decision_owner = "agent"
title = "Test suite leaves tmp*.html litter in the tracked personas/bundled/ directory"
branches = ["chore/run-loop-2026-12-19"]
refs = [
  ".gitignore",
  "personas/bundled/",
  "pdf_render.py",
  "docs/dev/diagnosis/run-loop-2026-12-19/tools3.md",
]
summary = "FIXED: render_pdf wrote its rendered HTML as tmp*.html beside the template; it now writes no file."
verified_by = [
  "tests/test_pdf_render.py::TestRenderPdfLeavesTemplateFolderAlone::test_no_file_appears_in_the_bundled_folder_during_a_render",
  "tests/test_pdf_render.py::TestRenderPdfStillAppliesTheTemplatesCss::test_relative_stylesheet_is_applied",
]
resolution = "2026-12-20, run loop-2026-12-19 unit tools3: render_pdf (pdf_render.py) wrote a NamedTemporaryFile into the template's folder; a render that never reached its finally left it. It now opens the template's file:// URL and set_content()s the rendered HTML, so the CSS still resolves and no file is written. Same words, positions and fonts as before on all four bundled templates."
```

Observed 2026-08-05 on `feat/enforcement-first-governance`, directly:

```
$ git commit -a ...
 personas/bundled/tmptdw2spxv.html                  | 75 ++++
```

A 75-line HTML file with a `tempfile`-style random name was committed by a `git add -A`
during close-out. **Caught before push and removed** (`git rm --cached` + amend), so it never
reached `main`.

**Why it was stageable at all.** `.gitignore` ignores `personas/*` and then deliberately
un-ignores the shipped bundled set with `!personas/bundled/**` — that un-ignore is
indiscriminate, so anything a test drops in there becomes stageable. `personas/bundled/` is a
genuinely tracked directory (the bundled `.docx`/`.html`/`.css` templates ship with the
repo), which is what makes this worse than litter in a temp dir: it is litter in a directory
whose contents are *supposed* to be committed.

**Containment landed with this item (charter C-11).** `.gitignore` now carries
`personas/bundled/tmp*`, so git refuses to stage the file. That is a real mechanism, not a
note — but it is **containment, not a fix**: the tests still write there.

## Still open — the actual defect

**Which test writes it, and why into a tracked directory, is NOT diagnosed.** Not
investigated on this branch (governance scope, one branch one item). The obvious suspects are
the persona/template conversion paths (`docx_to_persona_html.py` and the bundled-template
build), but **that is a guess from filenames, not an observation** — do not treat it as a
finding.

Whoever picks this up: the first commit is the instrument, not the fix. `git status` after a
full `pytest -m ux` run will name the files; correlate against the tests that touch
`personas/bundled/`.

**Also worth checking:** whether any *other* tracked directory has the same
un-ignore-everything shape, since the same trap would apply.

## Updates

### 2026-08-05 — filed during feat/enforcement-first-governance (found by hitting it)

First known occurrence — `git log --all -- 'personas/bundled/tmp*'` returns nothing, so no
such file has ever been committed before. Filed `watching` rather than `open`: the
containment holds, and the underlying leak is cosmetic until someone proves otherwise.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-limits` (round 1, "The owner's picks, 2026-12-18"): "Show me each first". Each limit became its own card in round 2. This item is on the card's list ("Accept as documented limits").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Limits, one by one"): "Fix before the alpha".
- **Run:** A1 ("49's temp-file litter"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-20 -- found and fixed; closed (run `loop-2026-12-19`, unit `tools3`)

The owner's round 2 pick, recorded above: "Fix before the alpha". **The writer:** `pdf_render.py:163-168` at
`4a1475e6`, `render_pdf`'s `tempfile.NamedTemporaryFile(suffix=".html", dir=str(html_path.parent), delete=False)`,
the only call in the repo that names a template's folder; `tempfile`'s default prefix gives the `tmp*.html` shape
recorded above. It was unlinked in a `finally`, which a killed render never reaches. The suspect this item named,
`docx_to_persona_html.py`, writes fixed names, not `tmp*`. **Red first:**
`TestRenderPdfLeavesTemplateFolderAlone` failed with `a file appeared in <repo>\personas\bundled at the browser's
'goto' step: ['tmp2_bjjgso.html']`.

**The fix** writes no file rather than a file in a temporary folder: the template's `<link href="x.css">` is
relative, so a page elsewhere would need the CSS copied or a `<base>` added. `render_pdf` opens the template's own
`file://` URL and puts the rendered HTML in with `page.set_content`, which keeps the URL, so the CSS resolves as
before (`TestRenderPdfStillAppliesTheTemplatesCss`; a probe that opened `about:blank` instead lost the CSS). HEAD's
renderer and the new one gave the same words, positions and font names on `classic`, `modern`, `spacious` and `tech`.
What killed the 2026-08-05 render is inferred, not seen; this path no longer writes a file to leave. The
`.gitignore` containment stays. Not checked: whether another tracked folder has the same `!dir/**` shape.
Full record: `docs/dev/diagnosis/run-loop-2026-12-19/tools3.md`.
