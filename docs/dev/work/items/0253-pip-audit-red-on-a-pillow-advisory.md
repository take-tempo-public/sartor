```toml
schema = 1
id = 253
kind = "item"
title = "The advisory pip-audit job is red on a pillow advisory that names no fix version"
status = "watching"
decision_owner = "agent"
branches = ["chore/run-k1-install"]
refs = [
  ".github/workflows/ci.yml",
  "docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md",
  "docs/dev/work/items/0200-ci-gaps-found-in-the-release-readiness-review.md",
]
summary = "pip-audit (advisory) fails on CVE-2026-137940 in pillow 13.0.0, no fix version listed. For run L."
```

Filed on the owner's answer of 2026-12-24: "K1's close-out files both (Recommended)".

## Observed

CI run 51819504084 (PR #303, `b5102936`, 2026-12-25), job 160202902494:

```text
Found 1 known vulnerability in 1 package
Name   Version ID              Fix Versions
pillow 13.0.0  CVE-2026-137940
```

- The job is `continue-on-error`, so it blocks nothing.
- Run A4 saw it red on `main` too, at #300 and #302. Those logs were not read again here.
- pillow comes in through `pdfplumber` (`Collecting Pillow>=13.0.0 (from pdfplumber...)`, the same log).

**Not looked up:** what the advisory is about, and whether Sartor's use of pillow can reach it. A résumé PDF is a file from
outside, and `pdfplumber` reads it, so the question matters.

**For run L** (security and dependencies): read the advisory, decide whether it is reachable, and update when a fixed
version exists. While it is red, a second advisory would not change the job's colour: read the log, not the mark.
