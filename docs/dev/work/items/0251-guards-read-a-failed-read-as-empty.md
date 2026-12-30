```toml
schema = 1
id = 251
kind = "item"
title = "Some guards still read a failed git or file read as nothing to check"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-a4-leftovers", "chore/run-f1-followups"]
refs = [
  "scripts/enforcement/ci_backstop.py",
  "scripts/enforcement/gitutil.py",
  "docs/dev/diagnosis/run-a4-leftovers/ci250.md",
  "docs/dev/diagnosis/run-a4-leftovers/gaps3.md",
  "docs/dev/diagnosis/run-f1-followups/guards.md",
]
summary = "staged_files, staged_content and the CI secrets scan turn a failed read into an empty one. Read, not seen."
resolution = "Each failed read named here is now a refusal that names the guard and says nothing was checked; a file name outside ASCII is read instead of skipped."
verified_by = [
  "tests/test_guards_failed_reads.py::TestAFailedListingIsARefusal",
  "tests/test_guards_failed_reads.py::TestAFailedReadOfOneFileIsARefusal",
  "tests/test_guards_failed_reads.py::TestTheCiSecretsScan",
  "tests/test_guards_failed_reads.py::TestATemplateThatIsNotUtf8",
]
```

**Found** by reading, in units `ci250` and `gaps3` of run `a4-leftovers` (2026-12-24), while they fixed the same fault
elsewhere (item 250, and `gitutil.staged_blob_ids`). None of these was seen happening.

- **`scripts/enforcement/gitutil.py`, `staged_files` and `staged_content`** give an empty list and an empty string when
  git fails. `block-secrets`, `route-security-lint`, `ruff-changed` and `validate-context` use them. At `pre-commit`,
  `block-personal-detail` refuses a failed listing for the whole commit. Not covered by it: the Bash-hook half of
  `ruff-changed`, and a failed read of one file.
- **`scripts/enforcement/ci_backstop.py`, `check_secrets`** skips a listed file it cannot read and still counts it as
  scanned. git quotes a non-ASCII name in that listing, so such a file would be skipped that way. No tracked name is
  quoted today.
- **Both dossier guards** would still raise a traceback if their `TEMPLATE.md` were not UTF-8. It is a tracked file in
  this repository, so this is the least likely of the three.

**What would close it:** each failed read is a refusal that says so, with a test that fails without the change.
`gitutil.py` is a gated surface: list the callers of both functions first.

## Updates

### 2026-12-25 -- the secrets scan's count (run `k1-install`, unit `closeout`)

Filed on the owner's answer of 2026-12-24, "K1's close-out files both (Recommended)". The second bullet above is the
sighting run A4 left: `check_secrets` counts a listed file that it could not read as scanned, so its "N files, clean" line
can be higher than the number of files it read. Still read from the code, not seen. No status change.

### 2026-12-29 -- all three closed, and seen (run `f1-followups`, unit `guards`)

Each was reproduced first, by a test that failed before the change: a broken index passed all four guards, a staged file
whose object was gone passed the three that read content, the CI scan passed over a file that was not there, and a
`TEMPLATE.md` in UTF-16 raised in both dossier guards.

**Worse than filed:** this needed no failure of git. git quotes a file name outside ASCII, the guard then asked for the
quoted name, got nothing, and passed. A key in a staged `café.txt` went through `block-secrets` at commit time, and
through the CI scan. Both now list names with `-z`. No tracked name is outside ASCII today.

Callers were listed first, in `docs/dev/blast-radius/run-f1-followups.md`. **Left, stated:** a `TEMPLATE.md` that is
missing or locked still reads as empty, which turns off one check only (an untouched copy of the template is refused).
