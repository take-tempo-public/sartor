# Run loop-2026-12-19, unit tools3

Branch `chore/run-loop-2026-12-19`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-19.md`.

## Facts observed (written as found, at `4a1475e6`)

### Item 47: the sibling audit (code read)

The item's "cheap version": grep `tests/` for every clear of a spy timeline and every count of
`_restoreScrollY-fired`. `window.__scrollSpy = []` appears at
`tests/ux/regression/test_20260708_busy_states_and_chip.py:84` (the spy's own install), `:1835` and `:1959` (the
helper `_settle_and_clear_spy_timeline`), and nowhere else in `tests/`. `_spy_events` (`:1791`) is called only by
the three tests below. The other timelines in `tests/ux/` (`__scrolledIds`, `__statusLog`, `__chipLabels`,
`__sivCalls`) are not the scroll spy and hold no `_restoreScrollY` record. Every test in the file that waits on
the spy, and what its gate opens on:

| Test | Line | Gate | Hole? |
|---|---|---|---|
| `test_scroll_spy_hooks_fire_for_known_perturbers` | `:1831-1835` | clears on `refreshCorpus-exit` only | **The gate shape, no effect on the verdict.** Its only `-fired` assertion reads `fired[-1]` (`:1864`). The leaked record's `requestAnimationFrame` was requested before the test's own `refreshCorpus()` ran, and rAF callbacks run in request order, so the leak can only land before the test's own record, never after it. If the test's own record has not fired in the 150 ms, the test fails with or without the leak. `enters`/`exits`/`captures`/`scheduled` are written inside the invocation, before `-exit` (`:175`, `:181`, `:189`, `:198`), so none of them can leak. |
| `test_restore_scroll_y_loses_to_post_restore_growth` | `:1364-1368` | `refreshCorpus-exit`, then a 150 ms wait | **The gate shape, no effect on the verdict.** It counts no spy records; what a late restore could do is move the page. The test's next act is `window.scrollTo(0, 300)` (`:1370`), which goes through the app's wrapper and bumps `_scrollInterruptGen` (`static/app.js:6435-6447`); every `tick` of a pending restore returns at once when `scrollGen !== _scrollInterruptGen` (`static/app.js:6484`). |
| `test_settle_gate_clears_the_timeline_without_leaking_a_pending_restore` | `:1995` | the helper | No: the helper gates on `-exit` and `-fired` (`:1951-1958`). |
| `test_scroll_spy_attributes_overlapping_refresh_corpus_calls` | `:2078` | the helper | No (item 44's own test). |

The other tests that read the spy (`:852`, `:971`, `:1114`, `:1242`, `:1697`) wait for a `scrollIntoView` record
to exist and count nothing; the dumps (`:370-407`) are diagnostics.

**Verdict:** no sibling has a hole that can change its result, so nothing is fixed (the item's own rule: do not
widen the gate for a test not shown to need it). No red test is possible for a hole that cannot change a verdict;
this is said, not worked around. The empirical half is the item's 2026-08-06 update (19 siblings, zero failures
over up to 30 CI runs).

### Item 49: what writes `tmp*.html` into `personas/bundled/`

- `grep -rnE 'NamedTemporaryFile|mkstemp|tempfile\.' --include=*.py .`: the only call that names a template's
  folder is `pdf_render.py:163-168`, `render_pdf`: `tempfile.NamedTemporaryFile(mode="w", suffix=".html",
  dir=str(html_path.parent), delete=False)`. `tempfile`'s default prefix is `tmp`, so the name is `tmp*.html`, the
  shape item 49 recorded. It is unlinked in a `finally` (`:186-191`); a process killed mid-render (a test timeout,
  an out-of-memory kill) never reaches it, and an `OSError` on unlink only logs. `render_cover_letter_pdf`
  (`:337-342`) writes to the system temp folder, not a template folder.
- `docx_to_persona_html.py:555-557` writes fixed names (`<stem>.css`, `<stem>.html`, a sidecar), not `tmp*`.
- **Red, before the fix:** `python -m pytest tests/test_pdf_render.py -k "LeavesTemplateFolderAlone or
  StillAppliesTheTemplatesCss" -q -p no:randomly`: `1 failed, 1 passed`. Failure line: `AssertionError: a file
  appeared in <repo>\personas\bundled at the browser's 'goto' step: ['tmp2_bjjgso.html']`. The real-Chromium
  CSS test passed on the old code, so its marker (`body::after { content: ... }`) does reach the PDF's text when the
  stylesheet loads.
- **The fix, and why not a temporary folder.** The brief said "make it write to a temporary directory". The
  template's `<link href="x.css">` is relative, so a page in another folder would need the stylesheet copied or a
  `<base>` written into the HTML. `render_pdf` now opens the template's own `file://` URL and puts the rendered HTML
  in with `page.set_content`, which keeps the document's URL: no file is written at all. Probe (scratch script,
  real Chromium): after `goto(template)` then `set_content`, `url= file:///.../d/x.html marker True`; after
  `goto("about:blank")` then `set_content`, `url= about:blank marker False`. So the URL is what resolves the CSS,
  and the CSS test can tell the two apart.
- **Same output, old against new.** HEAD's `pdf_render.py` and the new one, each rendering one document through
  `classic`, `modern`, `spacious` and `tech` (scratch script, pdfplumber words with position and font name):
  `identical words/positions/fonts: True` for all four, one page each.
- **Inferred, not seen:** what killed the render that left the 2026-08-05 file. The fix does not depend on it: this
  path no longer writes a file to leave.
- **Not checked:** the item's side question, whether another tracked folder has the same `!dir/**` un-ignore shape.

### Handoff line 49: `threaded=True` in `app.py`

- **The installed defaults, read from source** (`inspect`, Flask 3.1.3, Werkzeug 3.1.8): `Flask.run` does
  `options.setdefault("threaded", True)`; `werkzeug.serving.run_simple`'s signature has `threaded: 'bool' = False`.
  The brief calls `threaded=True` "Werkzeug's default today"; that is not so. Werkzeug's default is `False`, and
  Flask's is `True`. `app.py` calls `app.run(...)` (`Flask.run`), so the default that applies at the call is
  Flask's, `True`, and naming it changes nothing. The plan's stop rule ("if the installed default is not `True`, the
  unit parks (behaviour would change)") names a harm, behaviour change, that cannot happen at this call, so the unit
  did not park on it (`run-unit-orientation.md` §3).
- The behaviour was already observed, not just read: `tests/test_production_server_concurrency.py`
  (`docs/dev/diagnosis/threaded-server-claim.md`).
- **Red, before the edit:** `python -m pytest tests/test_production_server_concurrency.py -q -p no:randomly -k
  "names_threaded or defaults_threaded"`: `1 failed, 1 passed`. Failure line: `AssertionError: app.py's app.run(...)
  does not name `threaded``. The second test pins Flask's default, so a Flask release that drops it fails there.
- **Consumers of the fact "app.run passes no `threaded`":** `grep -rn threaded` over live docs, the wiki and tests.
  The one live claim was `hardening.py:2642-2644` (the `context_transaction` docstring); it now says `app.py` names
  it. `docs/wiki/pages/diagnostics-console.md:319-321` says Flask's `run()` defaults it, still true. The CHANGELOG
  and the diagnosis records that say otherwise are records and are not rewritten.

### The card history (`scripts/run_queue.py`)

- **Consumers of `card`** (`grep '"card"|set_card|Card from|.get("card'` over `scripts/` and `tests/`):
  `scripts/run_queue.py` only (`new_queue`, `set_card`, `render`, the `card` command), and
  `tests/test_run_queue.py`, `tests/test_run_replay_hook.py`. The hook reaches it through
  `run_queue.render(run_queue.load(...))` with one argument
  (`scripts/enforcement/adapters/claude_context_hook.py:456`), so `render`'s default is the hook's view.
- **Red, before the change:** `python -m pytest tests/test_run_queue.py tests/test_run_replay_hook.py -q -p
  no:randomly -k "CardHistory or newest_card"`: `4 failed, 2 passed`. Failure lines: `KeyError: 'cards'`,
  `TypeError: render() got an unexpected keyword argument 'all_cards'` (twice), `ValueError: substring not found`
  (`show` printed one card). The two that passed are the newest-only views, which were already the behaviour.
- **What changed:** `set_card` appends to `cards` and keeps `card` as the newest one. `card` stays because the queue
  is shared by every worktree of the clone, and one may run older code (the monitor's worktree): an older reader
  still finds the newest card where it looked. `cards(queue)` reads an old queue (one `card`, no `cards`) as a
  history of that card (test). `render(queue)` prints the queue and the newest card, as the hook replays it;
  `render(queue, all_cards=True)`, what `show` prints, adds every card, oldest first. `claude_context_hook.py` is
  not edited. The schema number is unchanged: the change only adds a key.
- `docs/dev/run-unit-orientation.md` §1 step 1 said "the **card** is the note the unit before you left"; it now
  says the hook prints the newest card and `show` prints every card, oldest first.
- **This run's own queue** was written before the change, so its earlier cards were overwritten by design then;
  from this unit on, cards accumulate.

## What was done

- Item 47: audited (table above); nothing fixed; `tests/test_scroll_spy_clear_sites.py` pins the audited clears
  (a mutation with one new clear failed it, quoted on the item). Item 47 closed.
- Item 49: `render_pdf` writes no file (`pdf_render.py`); two tests in `tests/test_pdf_render.py`. Item 49 closed.
- `app.py`: `app.run(..., threaded=True)`, with the comment saying it is Flask's default; two tests in
  `tests/test_production_server_concurrency.py`; `hardening.py`'s `context_transaction` docstring brought in line.
- Card history: `scripts/run_queue.py`; five tests in `tests/test_run_queue.py`, one in
  `tests/test_run_replay_hook.py`.
- `docs/dev/work/BOARD.md` regenerated (`Open 9 / 10 ceiling`; `work_items: OK (244 files)`).
- Checks before the commit: `python -m ruff check` and `ruff format --check` on every touched Python file: clean.
  `python -m mypy .`: `Success: no issues found in 507 source files`. `tests/test_pdf_render.py`,
  `tests/test_pdf_render_missing_chromium.py`, `tests/test_pdf_capability_ui.py`: `65 passed`.
  `tests/test_run_queue.py`, `tests/test_run_replay_hook.py`, `tests/test_run_loop.py`: `165 passed`.
  `tests/test_production_server_concurrency.py`: `5 passed, 1 skipped` (the opt-in reloader case).

## Stops and refusals

- `block-doubled-backslash` refused two of my Bash commands (a `sed` with an escaped Windows path; a heredoc'd Python
  edit holding a newline escape). Both were my command's form, not the run's machinery; I made each change with the
  Edit tool, the hook's own named way through. Nothing was bypassed.
- The `interrogative-witness` paused the first Edit once; re-run as designed.
- **Fast gate, attempt 1, FAILED** at `3689dc69` (2.54 GB free at its start): `1 failed, 5358 passed, 12 skipped,
  1 xfailed in 546.03s`, `gate: FAILED at `pytest -m "not ux" -n auto` (exit 1)`. The one failure was my new test:
  `tests/test_tree_walk_gate.py::test_every_walk_in_tests_and_scripts_is_listed_with_its_exact_count`,
  `unlisted or wrong count: {'tests/test_scroll_spy_clear_sites.py': 1}` (it walked `tests/` with `rglob`).
  Fixed: it takes its files from `tests._repo_files.repo_files(".py")`, which also lists untracked files, so the
  mutation check still fails it (re-run, same `AssertionError` as above); `tests/test_tree_walk_gate.py` passes.
  Second attempt below, in the card.

## Not seen, not done

- What killed the render that left the 2026-08-05 file (item 49): inferred, not seen.
- Item 49's side question (another tracked folder with a `!dir/**` un-ignore) was not checked.
- `render_cover_letter_pdf` still writes a temporary `.html`, to the system temp folder, not a tracked one; not
  changed.
- The UX tier was not run (the fast gate skips it). No UX test was changed; the item 47 pin is a fast-tier test.
- `tests/test_scroll_spy_clear_sites.py` pins clears only; a new baseline that waits on `-exit` without clearing
  (the second row of the table) would not be caught.
- FOR CLOSEOUT: `pdf_render.py`, `app.py` and `scripts/run_queue.py` may be wiki-relevant
  (`scripts/wiki_relevance.py` lists `app.py` and `pdf_render.py`); the wiki pass is closeout's.
