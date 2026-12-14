```toml
schema = 1
id = 213
kind = "item"
title = "No check stops a local account path or other personal detail from being committed"
status = "closed"
resolution = "A check now fails the gate and CI on a local account path, a pytest-of-<name> folder or a non-allow-listed email address in a tracked file (feat/personal-detail-check, 2026-12-12). Ten tip files were scrubbed. Not covered by this close: four older handoffs still hold the path and are exempted by path; git history is unchanged; there is no commit-time or edit-time guard."
verified_by = [
  "tests/test_personal_detail_check.py::test_no_tracked_file_holds_personal_detail",
  "tests/test_personal_detail_check.py::TestProfilePaths::test_a_real_account_segment_is_found",
]
decision_owner = "agent"
branches = ["fix/reorder-stall-capture", "feat/personal-detail-check"]
refs = [
  "scripts/enforcement/guards/block_secrets.py",
  "docs/dev/diagnosis/reorder-stall-capture.md",
  "tests/test_gitattributes_coverage.py",
]
summary = "A gate test fails on a local account path in a tracked file; four older handoffs are exempt and still hold one."
```

Filed on 2026-12-12 at the owner's direction ("add a PII check that incudes that to our next
session list in the remote repo"; "that" is the local account path below).

## What happened

On `fix/reorder-stall-capture` the raw output of a UX test run was committed as evidence. Every
server log line that carries a `context_path`, and every instrument record, held the pytest
temp directory as a full absolute path, with the Windows account name in it twice (the user
profile folder and the `pytest-of-<name>` folder). Nothing stopped the commit. It was caught
because the session mentioned it to the owner before the push; the owner asked, and the files
were scrubbed and the unpushed commits rewritten. A capture, a traceback or a pasted command
output can carry the same path into any dossier.

## Seen on `origin/main`, 2026-12-12 (read-only counts, `git grep`)

- 14 tracked files hold the profile path of this machine's account (`Users`, a slash of either
  kind, then the account name). Among them `CHANGELOG.md`, `docs/dev/RELEASE_ARC.md`,
  `docs/dev/RELEASE_CHECKLIST.md`, several dossiers under `docs/dev/diagnosis/` and two handoffs.
- 1 tracked file holds the `pytest-of-<name>` folder with the real name.
- The account name is left out of this item on purpose.
- **Not counted:** git history (only the tip of `main` was searched); any other kind of personal
  detail (an email address, a home path on another OS, a machine name).

## What exists already

- `block-secrets` (`scripts/enforcement/guards/block_secrets.py`) refuses API keys and writes to
  key and env files. It does not look for personal detail.
- `AGENTS.md` "What NOT to do" forbids committing real personal data and names directories. That
  is prose, and it names places, not patterns.

## What to build (the shape is the next session's to plan)

A check that fails closed, in the gate and CI so it binds every agent (charter C-11), on a
tracked file that holds:

- a user-profile path with a real account name, in any spelling the logs produce: single or
  doubled backslashes, forward slashes, URL-encoded (`%5C`, `%3A`), and the POSIX forms
  (`/home/<name>`, `/Users/<name>`);
- a `pytest-of-<name>` temp folder;
- whatever else the plan decides counts as personal detail here (an email address that is not a
  `noreply` or an example address is the obvious candidate).

Decisions the plan has to bring to the owner:

- **The 14 files already on `main`:** scrub them at the tip, allow-list them, or both. Scrubbing
  the tip does not remove them from history; rewriting published history is a separate and much
  larger decision.
- **Placeholders that must stay legal:** `C:\Users\<you>`, `Users/x`, `/home/user` and the like
  appear in docs on purpose.
- **Where it runs:** a gate test over tracked files (catches everything, late), a commit-time
  guard next to `ruff-changed` (catches early, Claude Code and the git hooks only), or both.
- **The Edit and Write path:** whether `block-secrets` should also refuse the pattern when a file
  is written, so it is stopped before it is staged.

## Limits to state in the plan (C-0)

A pattern check finds the spellings it knows. It does not find a name written in prose, a
screenshot, or a path spelling nobody thought of.

## 2026-12-12, `feat/personal-detail-check`: built

The plan was approved by the owner through the plan gate on 2026-12-12; it answered the four
decisions above as follows.

- **The 14 files:** both. Ten were scrubbed at the tip (the account segment became `<acct>`
  in 13 paths and one `pytest-of-` name). Four handoffs were left as committed and exempted
  by path, because each has `generated` and `consumed` events with a fingerprint in
  `docs/dev/ledger/`: `chore-merge-channel-alignment.md`, `chore-scrub-local-eval-paths.md`,
  `feat-verify-dont-assume-guard.md`, `fix-ci-wait-required-from-protection.md`. I did not
  test whether a scrub would in fact break any check that reads those fingerprints.
- **Placeholders:** an explicit table in the module, each with its reason. A segment that
  does not start with a letter or digit (`<you>`, `{username}`) never matches.
- **Where it runs:** a gate test over tracked files only. No commit-time guard.
- **The Edit and Write path:** not built. `block-secrets` is unchanged.

Seen (local Windows, 2026-12-12):

- Before the scrub, `python -m pytest tests/test_personal_detail_check.py -q -n 0`:
  `1 failed, 52 passed`. The failing gate test listed 14 findings in the ten files (13
  `profile-path`, 1 `pytest-temp`).
- The first version of the gate test used a bare `assert`, and pytest printed the findings
  with the value in them. Changed to `pytest.fail` with the report, and `Finding` keeps its
  value out of its repr. With one file put back, the failing output named the file, line and
  kind and held no value.
- After the scrub: `54 passed`. One full scan of the tracked tree took about 3 s.
- Email addresses: eight exact addresses are on the allow-list (seven made-up fixture
  addresses on short real domains, and the SSH remote form of a GitHub URL). The vendored
  `static/vendor/` directory is exempt: `paged.polyfill.js` carries a package author's
  address.

Left for the owner, not decided here:

- The four exempted handoffs still hold the account path at the tip.
- `docs/dev/perf/data/large-corpus-curve.json` records three API URLs for a profile named
  `robert`. That is a route, not a path, and the check does not report it.
- History still holds everything the tip held.

### 2026-12-13 -- three picks from the decisions page (`feat/first-run-account-name`)

Read from the page's store on 2026-12-13, at session start and again before each branch of the run; unchanged each time.

- **Whether this item stays closed.** Owner, saved 2026-12-13 04:13 UTC: "Leave closed". It stays closed. The
  commit-time guard was filed and closed as item 214 (`feat/personal-detail-commit-guard`).
- **The seven allow-listed fixture addresses.** Owner, saved 2026-12-13 04:15 UTC: "Move them to example.com in a small
  branch". Not done in this run: the owner had already said, in chat on 2026-12-12, that this stays a proposal for the
  run after. It is in this run's closing report as that proposal.
- **The `robert` profile name in `docs/dev/perf/data/large-corpus-curve.json`.** No option picked. The owner's note on
  the card, saved 2026-12-13 04:15 UTC, quoted as stored: "this might be my private data. we want to make sure it isn't.
  this name should not be taken and should be cleaned up (with an exception if necessary)  to get us to release
  readiness". Not acted on. The note arrived through a tool, so it is to be read back to the owner and confirmed
  before anything is changed. Also a proposal for the run after.

### 2026-12-13 -- the `robert` name in the perf data: the owner's decision is to leave it (`chore/board-picks-sweep`)

The carried question about `docs/dev/perf/data/large-corpus-curve.json`. The decisions page card held the pick "Leave it" (saved 2026-12-13 11:30 UTC) beside an earlier note asking for a clean-up, so the owner was asked which was meant. The owner first asked what the entry is. Answered from the file: it is the one entry marked `"size": "real"`, `"seeded": {"source": "existing database"}`, a run of `scripts/bench_corpus_scale.py` against the owner's own database on 2026-07-24. It holds the profile name in three recorded URLs (lines 316, 330, 344), three counts (8 experiences, 87 bullets, 20 applications) and request timings, query counts and byte sizes. No résumé, employer or bullet text was seen in lines 300 to 352 or in the key structure; the entry's fourth block was not read line by line. It is the evidence for the 6.9-second merge-suggestions finding (`docs/dev/perf/LARGE_CORPUS_BENCHMARK_2026-07-24.md`, O-4).

Offered: replace the name only, remove the whole entry, or leave it. **The owner, question dialog, 2026-12-13: "Leave it as it is".** Nothing was changed. The name is not reserved (owner, 2026-12-12: "robert should not be reserved"). This closes the carried question; the item stays closed.

### 2026-12-13 -- the seven fixture addresses moved to example.com (`chore/fixture-addresses-example-com`)

Owner, decisions page, saved 2026-12-13 04:15 UTC: "Move them to example.com in a small branch"; in this session's scope by the owner's choice "Sweep of the work picks". The seven made-up addresses on short real domains are now on `example.com`: one docstring example in `generator.py` and fixtures in six test files. Their seven entries are gone from `ALLOWED_ADDRESSES` in `scripts/enforcement/personal_detail.py`, which now holds only the SSH remote form of a GitHub URL. With the entries gone, the tracked-file check passes: the seven edited test files and both personal-detail test files, `443 passed, 2 skipped in 103.68s`; the first-run browser test, `4 passed in 14.15s`. Had one address been missed, `tests/test_personal_detail_check.py::test_no_tracked_file_holds_personal_detail` would fail on it. Shown without touching the tree: `personal_detail.find` on a line holding one of the old addresses now returns one `email` finding, and on the same line with the `example.com` address returns none. Git history still holds the old addresses. The item stays closed.

### 2026-12-14 -- the `robert` card, checked only (`chore/run-picks-2026-12-14`)

Owner, question dialog, 2026-12-14: "Check only, report back". Read only; nothing was edited.

- `docs/dev/perf/data/large-corpus-curve.json` (618 lines, a list of run objects): the name occurs 3 times, each as a
  URL path segment (`:316`, `:330`, `:344`, e.g. `"/api/users/robert/experiences"`). No address, email or phone
  field (a search for `@`, `email`, `phone` finds none). The second run object is labelled `"profile": "real"` and
  seeded from "existing database", so its timings come from a real profile; no résumé text is in the file.
- `configs/robert.config` is not tracked (`git ls-files configs/`: `example.config`, `testuser.config`).
- 74 tracked files contain the word, case-insensitive. Most are handoffs and items repeating the `robert-bootstrap`
  fixture sentence, or tests and comments naming the gitignored per-user directories.
- **Worth the owner's look, not changed:** a full personal name (first and last) is in 3 tracked files:
  `docs/dev/reviews/2026-06-product-excellence/00-interview/interview-record.md` (1),
  `docs/dev/reviews/2026-06-product-excellence/00-interview/product-charter.md` (2, one a signature line), and
  `tests/test_render_parity.py` (1, a résumé heading in a test fixture). The item 213 check does not look for names.
