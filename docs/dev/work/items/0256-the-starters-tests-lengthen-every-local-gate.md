```toml
schema = 1
id = 256
kind = "item"
title = "The starters' tests make every local gate minutes longer, whatever the branch changes"
status = "watching"
decision_owner = "agent"
branches = ["chore/run-k1-install"]
refs = [
  "tests/starters/scenarios.py",
  "tests/starters/engine.py",
  "scripts/gate.py",
  "docs/dev/diagnosis/run-k1-install/startci.md",
]
summary = "The gate's test step went from about 12 to 14 minutes to about 20 on the owner's machine during run K1."
```

## Observed

The test step of the full gate on this machine, 2026-12-25, from the units' entries:

| Commit | Tests passed | Time | Free memory at the start |
|---|---|---|---|
| `87486fd2`, before the starters | 5783 | 12:11 | 2.85 GB |
| `17fef32f`, before the starters | 5784 | 14:10 | 1.37 GB |
| `35918f09`, with both starters | 5940 | 20:26 | 2.66 GB |
| `051cefe2`, with both starters | 5942 | 19:28 | 2.35 GB |

About 160 tests more and about 6 to 8 minutes more. Each call of the stand-in engine costs about 0.4 s here, most of it
starting Python and a shell (`docs/dev/diagnosis/run-k1-install/contract.md`). How much of the difference is the starters' tests
was not measured apart from the rest of the branch.

CI runs the same tests in jobs of their own as well, on each starter's system, in 30 to 71 seconds a job.

**Ways to shorten it, none tried:** a stand-in that stays running and does not start Python at every call; leaving these
files out of a local gate when the branch touches neither `starters/` nor their tests, with CI still running them.
