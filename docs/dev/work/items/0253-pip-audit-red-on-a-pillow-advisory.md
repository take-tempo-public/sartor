```toml
schema = 1
id = 253
kind = "item"
title = "The advisory pip-audit job is red on a pillow advisory that names no fix version"
status = "watching"
decision_owner = "agent"
branches = ["chore/run-k1-install", "chore/run-k1-followups"]
refs = [
  ".github/workflows/ci.yml",
  "docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md",
  "docs/dev/diagnosis/run-k1-followups/pillow253.md",
  "docs/dev/work/items/0200-ci-gaps-found-in-the-release-readiness-review.md",
]
summary = "CVE-2026-137940 in pillow 13.0.0: Sartor does not reach it. Raise pillow once 13.1.0 is on PyPI."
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

**Not looked up when this was filed** (answered below)**:** what the advisory is about, and whether Sartor's use of pillow can reach it. A résumé PDF is a file from
outside, and `pdfplumber` reads it, so the question matters.

**For run L** (security and dependencies): read the advisory, decide whether it is reachable, and update when a fixed
version exists. While it is red, a second advisory would not change the job's colour: read the log, not the mark.

## Read on 2026-12-25 (run k1-followups, unit pillow253)

**The flaw** (`gh api /advisories?cve_id=CVE-2026-137940`, GHSA-rr9w-vmjp-9cg9, medium, 5.7): pillow's `ImageMath` divide and
modulo do not guard against the smallest 32-bit integer divided by -1. That stops the whole process. It needs a program
that runs an `ImageMath` divide or modulo with a -1 operand on a 32-bit integer image, which a crafted TIFF can supply.
The advisory names a crash and nothing else.

**Sartor does not reach it.**

- An uploaded résumé goes from `blueprints/corpus/curation.py:495` to `onboarding/corpus_import.py:529`, then to `parser.py:109`,
  which opens the PDF with `pdfplumber` and calls only `page.extract_text()` (`parser.py:111`).
- No Python file in this repo names `PIL` or `ImageMath`.
- In the pinned versions (`image-constraints.lock`), no file of `pdfplumber`, `pdfminer.six` or `pypdfium2` names `ImageMath`, and
  inside pillow only `PIL/ImageMath.py` itself does.
- Run with those versions, `parser.parse_resume` read a PDF holding an image, and `PIL.ImageMath` was not loaded afterwards. The
  check's own control saw the module once it was imported on purpose.

**There is no release to move to yet.** GitHub's database lists no fixed version. Pillow's own copy of the advisory lists
13.1.0, and the fix is merged (python-pillow/Pillow#10641, `f1d7ae17`), but PyPI's newest is 13.0.0. Pillow's 13.1.0
milestone is due 2027-01-02. A lower bound of 13.1.0 today would make every install fail, so nothing was changed.

**What is left, once 13.1.0 is on PyPI:** add `pillow>=13.1` to `pyproject.toml`, change the one pillow line in
`image-constraints.lock`, and close this when the pip-audit job is green. Until then the job stays red.
