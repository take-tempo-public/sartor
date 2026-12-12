```toml
schema = 1
id = 213
kind = "item"
title = "No check stops a local account path or other personal detail from being committed"
status = "open"
decision_owner = "agent"
branches = ["fix/reorder-stall-capture"]
refs = [
  "scripts/enforcement/guards/block_secrets.py",
  "docs/dev/diagnosis/reorder-stall-capture.md",
  "tests/test_gitattributes_coverage.py",
]
summary = "Build a fail-closed personal-detail check, local account paths included; 14 files on main already hold one."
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
