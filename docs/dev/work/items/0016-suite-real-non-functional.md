```toml
schema = 1
id = 16
kind = "item"
title = "evals/runner.py --suite real is non-functional - no fixtures exist"
status = "closed"
decision_owner = "user"
branches = ["chore/run-d1-correctness"]
refs = ["evals/runner.py:163-196", "evals/fixtures/real/"]
summary = "No jd.txt/expected.json under evals/fixtures/real/ anywhere in this project - --suite real exits 1, zero LLM spend."
resolution = "Kept as bring-your-own: the run says what a fixture needs and names the guide, docs/dev/real-fixtures.md."
verified_by = [
  "tests/test_eval_runner.py::TestRealSuiteWithoutAFixture",
]
```

Found 2026-07-28 during PX-39 research. `_load_fixture` unconditionally
reads `jd.txt` and `expected.json` from every subdirectory of
`evals/fixtures/real/`; both `robert/` and `testuser/` currently have only
`seed.json`. Running `--suite real --seed ...` fails via the RH-2
zero-result-records guard. The documented workaround (`evals/README.md`)
pairs `--seed` with the synthetic suite instead. Needs a real JD + a
hand-authored `expected.json` (ground-truth `must_keywords`/
`forbidden_inventions`) to fix properly — owner-gated since it needs real
data the agent can't invent, not scheduled.

## Updates

### 2026-07-28 — filed during chore/work-item-tracking

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-16` (round 1, "The owner's picks, 2026-12-18"): no pick. Note: "need more information about this to make decision".
- `a2-16` (round 2, "Round 2 picks, 2026-12-18"): "Keep as bring-your-own, with the message and the guide".
- A later note on `a1-16` (18:42 UTC, after the `a2-16` pick): "need more information about this to make decision. is this included in the git? how do we get real fixtures without pii? should this be a local, end-user application only?" The doc: the answers go to the owner in chat; "the `a2-16` pick stands unless the owner changes it".
- **Run:** D1 ("the bring-your-own guide for the real suite (16)"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-28 -- closed on `chore/run-d1-correctness` (run `d1-correctness`, unit `tests`)

Owner's pick `a2-16`: "Keep as bring-your-own, with the message and the guide".

`--suite real` with no fixture it can run now ends with exit 1 before a key is read. It names each folder with what is
missing, and the guide. Seen first: an empty folder ended with exit 0, and a folder holding only a seed went as far as
asking for a client. No fixture is committed. `--estimate` still prints a plan of $0 for such a suite.
