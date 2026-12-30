# Audit: every context-file read outside the lock

> **Purpose:** the list item 177, point 12 asks for: each place the product reads a `context_*.json` file, whether that
> read is inside `hardening.context_transaction`, what is done with the value, and what a person would see if the read
> failed or was out of date.
> **Audience:** `dev` — run E, which fixes on a `fix/*` branch, and the owner.
> **Authoritative for:** the read sites at `07644d78`. Line numbers drift; re-derive with the patterns in
> "How the list was made". Nothing here is fixed.

Written by run `f1-followups`, unit `audit177`, on 2026-12-29. The owner's pick: "177 point 12: audit only".

**Read** below means seen in the code. **Seen** means a request was made and its answer looked at. Nothing here was seen
in production.

## The answer

- There are **28 reads** of a context file in product code. One is inside the lock, `hardening.py:2674`, the lock's own
  fresh read. **27 are outside it.**
- A torn read (half a file) is not the risk: every writer replaces the file whole (`write_context_atomic`). The risk is
  a **refused** read. On Windows a plain read can raise `PermissionError` while another thread replaces the file
  ([`test-reliability.md`](test-reliability.md), O1: 12 of 856 reads in a tight loop; no torn JSON).
- What a refused read does depends on the site: **6 say nothing and answer with wrong or missing content**, 14 answer
  400 "Context file unreadable", 6 answer a bare 500, and 1 command-line import lists the file as an error.
- **The six silent ones matter most.** Four were made to fail on purpose and seen. The worst: Compose opens without the saved
  choices, the résumé preview includes a bullet the person left out, and Resume opens an older iteration.
- A second risk needs no refused read: a few routes **decide something from the early read** and act on it after the file
  has changed. They are listed under "Decisions made on an old copy". All were read, none seen.

## Seen: what a refused read does

A scratch test, not committed, made one chosen `Path.read_text` of the context file raise `PermissionError`, through the
real routes on a temporary database (Windows 11, `07644d78`). The saved state had one chosen bullet of two, and a
summary the person had written.

```text
PREVIEW failed_reads=()   reads=2 status=200 chosen=True  left_out=False own_summary=True
PREVIEW failed_reads=(1,) reads=1 status=200 chosen=False left_out=False own_summary=False
PREVIEW failed_reads=(2,) reads=2 status=200 chosen=True  left_out=True  own_summary=False
COMPOSITION failed_reads=()   status=200 has_draft=True  drafted_text='MY OWN SUMMARY'
COMPOSITION failed_reads=(1,) status=200 has_draft=False drafted_text=''
UNGUARDED /api/clarify          status=500 type=text/html; charset=utf-8
UNGUARDED /api/generate         status=500 type=text/html; charset=utf-8
UNGUARDED /api/generate/stream  status=500 type=text/html; charset=utf-8
GUARDED recommend status=400 body={'error': 'Context file unreadable'}
RESUME failed=none   status=200 resumable=True  file=context_b_iter1.json
RESUME failed=newest status=200 resumable=True  file=context_a.json
RESUME failed=only   status=200 resumable=False file=None
```

(The two `COMPOSITION` lines are shortened to the fields that matter.)

**The real race was tried and did not happen.** With no injected failure, one thread wrote through
`context_transaction` about every 30 ms while another requested `GET /composition` for 20 seconds:

```text
RACE writers=0 gets_ok=1587 gets_that_lost_the_saved_state=0 other=0 writes=0   write_errors=0
RACE writers=1 gets_ok=683  gets_that_lost_the_saved_state=0 other=0 writes=661 write_errors=0
```

Zero in 683 fits a true rate of up to about 0.4 percent a request under that load. So the refusal is known from the
tight-loop probe, its effects are known from the injected one, and a route hitting it by itself has **not** been seen.

The injection, for run E to repeat (`which` numbers the reads to refuse, from 1):

```python
def _fail_reads(monkeypatch, target, which):
    real, seen = Path.read_text, []

    def read_text(self, *a, **k):
        if self.name == Path(target).name:
            seen.append(1)
            if len(seen) in which:
                raise PermissionError(13, "Permission denied", str(self))
        return real(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", read_text)
```

The fixtures were `preview_app` and its seed helpers in `tests/test_live_preview_route.py`.

## The six silent reads

Each catches the error and carries on as if the file held nothing.

| Read | Used by | What the value decides | What a person would see on a refused read |
|---|---|---|---|
| `blueprints/applications.py:760` `_load_compose_context` | `GET …/composition` | All of Compose: pins, exclusions, order, the summary, recommendations, the approved state | **Seen** (server half): 200 with no saved choices. See the note below |
| `blueprints/templates.py:1106` `preview_application_html` | `GET …/preview`, first read | Which document to show: approved, last generated, or built from the corpus | **Seen**: the "waiting on curation" placeholder instead of the résumé |
| `corpus_to_json_resume.py:445` `_read_context_file` | the same `GET …/preview`, second read of the same file | Which bullets and which summary | **Seen**: the full corpus, with the left-out bullet, and not the person's summary. The route's own comment says it must never do this |
| `blueprints/templates.py:1233` `preview_cover_letter_html` | `GET …/cover-letter-preview` | The letter's text | Read: the "no cover letter yet" placeholder, though a letter exists |
| `blueprints/applications.py:510` `_find_context_path_for_run` | `GET /api/applications/<id>` | Which file is the newest iteration | **Seen**: the older iteration is picked, or Resume is not offered. Later work then goes into the older file |
| `blueprints/applications.py:425` `_build_resume_state` | the same request, second read of the chosen file | The step to resume at and its content | Read: earlier steps blank, or an older run, or not resumable |

**Compose is the one to fix first.** Read in `static/app.js`, not driven in a browser: with an empty answer the page
believes nothing is approved and no summary exists. Its once-per-visit summary draft can then fire (`:8390` to `:8396`), a
paid call that replaces the person's own summary (`blueprints/applications.py:2315`). A save also sends the whole page
state (`_collectCompositionState`), so the next click could store the empty state over the saved one. The page skips the
draft when it already ran one for that application since it was loaded, so a reload or a resume is the exposed case.

`_find_context_path_for_run` reads **every** context file of the profile on each request, so it has more chances
than the others to meet a write. `freeze_approved_composition` can also reach `_read_context_file`, but both its callers
(`blueprints/applications.py:1847`, inside the lock, and `evals/runner.py:1924`) pass the data in.

## The six bare 500s

`json.loads(cp.read_text(...))` with nothing around it. The answer is Flask's HTML error page, so the page has no
message to show from it. Read, not driven: `res.json()` fails, and the page reports a failed request with a parsing
error. The streaming generate falls back to "Generation failed". Nothing is lost; the person can press again. All are
before the paid call.

| Read | Route | Used for |
|---|---|---|
| `blueprints/analysis.py:464` | `POST /api/clarify` | The prompt; the run id |
| `blueprints/analysis.py:650` | `POST /api/answer-clarifications` | The known question ids, and the mirror into candidate memory |
| `blueprints/analysis.py:748` | `POST /api/iterate-clarify` | The prompt; the iteration number |
| `blueprints/generation.py:1161` | `POST /api/generate` | Everything; the child file is a copy of it |
| `blueprints/generation.py:1523` | `POST /api/generate/stream` | The same |
| `blueprints/generation.py:1909` | `POST /api/generate-cover-letter` | The prompt; whether a typed letter edit must be asked about |

One exception to "nothing is lost": Skip on the clarify step posts an empty answer set and ignores a bad status
(`static/app.js:1761`), so the earlier answers would stay and still be used. Read.

## The fourteen 400s

All in `blueprints/applications.py`, all with the same shape: read, answer 400 "Context file unreadable" on an error,
check `application_id`, work, then write through the lock (two never write).

| Read | Route (under `/api/applications/<id>/`) | Used after the check for | On a refused read the page (read in `static/app.js`) |
|---|---|---|---|
| `:1626` | `composition` (save) | Which kept role intros are allowed | Shows the save error; a summary pin or unpin says nothing |
| `:1942` | `composition/touch` | Whether anything is approved | Stops the corpus edit with the error |
| `:2001` | `recommend` | The prompt | "Recommend failed … using top-5 fallback" |
| `:2126` | `recommend-summary` | The prompt | Nothing |
| `:2266` | `draft-summary` | The prompt; the source summary | "Could not draft your summary" |
| `:2403` | `draft-gap-fill` | The prompt; the retired suggestions | Nothing on the automatic call; a message on Regenerate |
| `:2583` | `gap-fill-decide` | The suggestion's text; the run id | "Could not update the suggested bullet" |
| `:2956` | `draft-experience-summaries` | The prompt; which bullets sit under each role | Nothing on the automatic call; a message on the button |
| `:3097` | `experience-summary-decide` | The draft's text; the run id | "Could not update the suggested role intro" |
| `:3281` | `draft-refinement` (never writes) | The prompt; whether the approval is out of date | Nothing: Compose opens with no proposal |
| `:3432` | `accept-refinement` | The run id | "Could not apply the change" |
| `:3601` | `recommend-experience-summaries` | The prompt; the kept intros | Nothing |
| `:3735` | `recommend-skills` | The prompt | Nothing on the automatic call; a message on Tailor |
| `:3838` | `suggest-skills` (never writes) | The prompt | "Could not suggest skills" |

All fourteen refuse before the paid call.

## The command-line import

`onboarding/corpus_import.py:364` reads every context file of a profile, for its clarifications. A refused read is
added to the report's errors and the file is skipped. It runs in its own process, which the lock does not cover.

## Decisions made on an old copy

These need no refused read, only a change to the file between the early read and the write. Several of these windows last
as long as a model call. **All read, none seen.**

1. **Generate copies the early read into the child file** (`blueprints/generation.py:1161`, `:1523`, through
   `save_iteration_context`). Anything saved to the parent while the model runs, such as a typed edit or a cover letter,
   stays in the parent; the page then moves to the child without it. The lock cannot help: they are two files.
2. **`composition/touch` decides "nothing is approved" before the lock** (`:1947`). If Save and continue approves in
   that gap, the edit that follows is not marked, and the approved résumé does not say it is out of date.
3. **`draft-gap-fill` takes the retired list from before the model call** (`:2444`). A suggestion retired meanwhile
   can come back if the model writes the same text again.
4. **`answer-clarifications` drops answers to questions it did not see in the early read**
   (`blueprints/analysis.py:651`). It answers 200, with a lower count.
5. **`composition` (save) checks kept intros against the early read** (`:1638`). An intro kept in that gap is refused
   with a 400.
6. **`gap-fill-decide` and `experience-summary-decide` look their suggestion up in the early read** (`:2590`,
   `:3112`). A suggestion replaced meanwhile is still accepted, with the text the person saw. That looks right as it is.

The other routes use the early read only to build a prompt. An out-of-date prompt there means a slightly old suggestion.

## Related, and not a read

- **An unlocked read can also make a write fail.** `os.replace` is refused while a reader has the file open, and gives up
  after 12 tries (`_REPLACE_ATTEMPTS`). O1 saw 4 of 15 writes fail with seven readers in a tight loop; the run above saw
  none in 661. The write comes after the paid call, so its result would be lost with a 500.
- **`save_context_set` names a new file by the second** (`hardening.py:2681`), so two analyses of one profile in one
  second share a file. The run's `drawer260` unit saw it with a pinned clock. `save_iteration_context` (`:3092`) has the
  same form, with the iteration number added; that one was only read.
- **Existence checks** (`cp.exists()`) before each read, and the `stat` at `blueprints/applications.py:518`, are also
  outside the lock. Whether they can answer "missing" during a replace was not tested.
- **`GET /api/download/<path>`** (`blueprints/generation.py:2034`) sends any file under the output folder, so it could
  send a context file. The page never asks it for one, as far as was read.
- **Two agent commands**, `commands/replay.md` and `commands/inspect-context.md`, read a context file from another
  process.

## Which reads can meet a write in normal use

Read in `static/app.js`: on arrival, Compose can start a summary call and a skills call together (`:8396`, `:8410`). Each
one writes when it finishes and then reloads Compose, so one call's reload can meet the other's write. That
is the silent read at `:760`. Its own comment says gap-fill waits so that two routes never write at once; the summary and
skills calls do not wait for each other. The previews load after a save, so they meet a write only if a background call is still
running. A second browser tab makes any pair possible.

On Linux, where the container runs, replacing an open file is allowed, so the refused read is not expected there. The old
copies above do not depend on the system.

## For run E, a suggestion

Not decided. In order of what a person would lose:

1. One shared read helper beside `context_transaction` that waits out a short refusal, as the writer already does,
   and that says "unreadable" and "absent" differently. All 27 sites could use it.
2. In the four routes with a silent read, treat "unreadable" as an error the page can show, never as an empty file.
3. The résumé preview reads the file once and passes the data on (`context_data` exists for this).
4. The old copies one by one. `composition/touch` is the smallest: decide inside the lock.

Taking the lock for reads would also stop the refusals inside one process, but a read would then wait for a save that
approves a composition, which holds the lock while it reads the database. That wait was not measured.

## How the list was made

`git grep -n` over the product's Python (`blueprints`, `dashboard`, `db`, `web_infra`, `onboarding`, `recall`, `evals`,
`scripts` and the root modules), at `07644d78`; tests left out. Each hit was opened.

| Pattern | Lines | Of which context reads |
|---|---|---|
| `json\.loads(cp\.` | 25 | 25 |
| `read_text(` and `read_bytes(` | many | the same 25, `applications.py:425`, and the lock's own at `hardening.py:2674` |
| `json\.load(` | 4 | 1, `corpus_import.py:365` |
| `context_\*` (globs and docstrings) | 23 | 2 globs, at `applications.py:506` and `corpus_import.py:304` |
| `_read_context_file(`, `_load_compose_context(`, `_find_context_path_for_run(`, `_iter_context_files(` | 9 | the helpers' definitions and callers |
| `with context_transaction(` in `blueprints/` | 21 | 21 lock uses: 16, 3 and 2 in `applications`, `analysis` and `generation` |
| `parent_context_path` | 8 | 0: it is written and never followed |
| `os\.open(`, `os\.fdopen(` | 3 | 0: a log and the key file |
| `copyfile`, `copy2`, `copytree` | 5 | 0: templates, fixtures and screenshots |
| `io\.open(`, `codecs\.open(`, `linecache`, `fileinput`, `mmap` | 0 | nothing found |

`context_path` and `context_*` were also searched in `blueprints/assistant.py`, `blueprints/diagnostics.py`,
`blueprints/users.py`, `dashboard/`, `recall/` and `web_infra/`: no read. Deleting a profile removes the whole output
folder without the lock (`blueprints/users.py:498`).

`POST /api/save-edits` has no early read; it only uses the lock.

**Not covered:** no browser was driven, so every "the page shows" above is from the code. The scratch test refused reads
in seven of the routes, not all of them.
