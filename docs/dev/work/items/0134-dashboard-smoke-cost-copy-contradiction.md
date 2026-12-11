```toml
schema = 1
id = 134
kind = "item"
title = "Diagnostics console: the Tuning smoke cost estimate contradicts the Quality smoke estimate"
status = "closed"
resolution = "The console's cost copy was fixed on fix/console-smoke-cost-copy (2026-12-09). The two doc lines that fix left for the owner, AGENTS.md:274 and docs/dev/architecture.md:980, were edited on fix/merge-guard-heredoc-continuation on 2026-12-11 under the owner's authorisation of that day. The bands are catalog estimates, not a measured full run."
verified_by = ["tests/test_dashboard_cost_copy.py"]
decision_owner = "agent"
branches = ["feat/dev-docs", "fix/console-smoke-cost-copy", "fix/merge-guard-heredoc-continuation"]
refs = [
  "dashboard/templates/dashboard.html:2346",
  "dashboard/templates/dashboard.html:2410",
  "dashboard/templates/dashboard.html:2434",
  "dashboard/templates/dashboard.html:1296",
]
summary = "Tuning smoke says ~$0.20 for TWO suite runs; Quality smoke says ~$0.35-0.40 for ONE. At most one is right."
```

**Observed in source (2026-09-30, `feat/dev-docs`):**
- Quality smoke hint and confirm: `≈ $0.35–0.40 — 3 fixtures × grounding` (`dashboard.html:2346`,
  `:2352`); the `dashQuality` help says the same (`:1296`).
- Tuning smoke hint and confirm: `≈ $0.20 — two runs (baseline + candidate) × 3 fixtures ×
  grounding` (`:2410`, `:2434`). A Tuning run is two Quality-sized runs
  (`blueprints/diagnostics.py:1159` docstring: "~2× a single run").
- The full-subset figures are consistent: Quality ≈ $0.30, Tuning ≈ $0.60.

**Not verified:** which figure is right. The smoke estimate being higher than full
(`$0.35–0.40` vs `$0.30`) also appears in `AGENTS.md` "Testing and validation" and the
runner's cost table. It may be a real effect of the smoke subset or a stale number. The fix
needs a measured run cost (`evals/TUNING_LOG.md` or `/sartor:bench` over a real smoke run),
not a doc edit.

Found while writing `docs/dev/diagnostics.md` (Epic D D3). That doc doesn't restate the
figures; it points at the console's own `confirm()` dialogs.

## Updates

### 2026-09-30 — filed on `feat/dev-docs` (Epic D D3)

### 2026-10-02 — re-parented out of epic 39 (`chore/release-v1.1.0`)

Epic 39 merged as PR #150 and closed. The owner directed its open children to stand on their own under Open, rather than hold the epic open.

### 2026-12-09 — fixed on `fix/console-smoke-cost-copy` (unattended run; status left open for the owner)

The Tuning smoke figure was the wrong one. Established with no model call: `python evals/runner.py --suite synthetic --subset smoke --estimate` prices one smoke run at $0.3431 (a floor) from `evals/catalog/costs.json`, so two runs cannot cost $0.20; the Quality smoke band $0.35-0.40 stands (recorded measurement ~$0.37, `evals/README.md:1164`). The full figures were wrong too: `--subset full --estimate` is $0.5406 (seven rubrics, not four), against the copy's $0.30 (the pre-upgrade figure, `CHANGELOG.md:8829`). Final state after fix round 1: every figure is in one table in the page (`window.SARTOR_EVAL_COST`), read by every site, worded "from about $A to $B". Suite run: smoke $0.35 to $0.40, full $0.55 to $0.60. Tuning A/B (two runs): $0.70 to $0.80, $1.10 to $1.20; with a fixture slug typed it is one fixture, $0.25 to $0.30 and $0.35 to $0.45. Annotate "Run this fixture" (one fixture, full): $0.20 to $0.25 (was `~$0.30`). A band is the floor rounded up to 5 cents to the floor plus 10% rounded up; the 10% is the measured smoke overhead (~8%) rounded up, a judgment. The first fix had dropped a space in the help text (`"groundingsignals"`); restored and tested. `tests/test_dashboard_cost_copy.py` derives the table from `estimate_spend`. `evals/README.md` cost lines corrected. Dossier: `docs/dev/diagnosis/console-smoke-cost-copy.md`.

Owed by the owner (not edited here): `AGENTS.md:274`, replace `# ~$0.30-0.40, all 4 rubrics × 3 fixtures (down from ~$1.50 ...` with `# from about $0.55 to $0.60, every rubric × 3 fixtures (down from ~$1.50 ...`; `docs/dev/architecture.md:980`, replace `~$0.30-0.40 per full run under Sonnet 5` with `from about $0.55 to $0.60 per full run under Sonnet 5`. Not verified: the full-run bands are estimates, no full run has been measured since the Sonnet 5 upgrade.

### 2026-12-10 -- caveat restored after the second review (orchestrator)

The one-fixture bands (Annotate "Run this fixture", Tuning with a fixture typed) are derived from the synthetic fixtures' catalog floors, worst case `sre-mid-level`. Those two console actions run on a real seeded fixture, whose corpus can be larger. **Not verified for a real fixture:** a run on a large corpus could cost more than the band shown. Also unread by any site: the table's `runOne.smoke` entry, whose two bounds are equal.

### 2026-12-11 -- the two owed doc lines edited; closed (on `fix/merge-guard-heredoc-continuation`)

The owner's scope pick of 2026-12-11 ("Small fixes: 211, 134, 203") authorised the two lines. `AGENTS.md:274` and `docs/dev/architecture.md:980` now read "from about $0.55 to $0.60", the text given in `docs/dev/diagnosis/console-smoke-cost-copy.md` under "Owed by the owner". A grep for `0.30-0.40` outside the work items, dossiers, handoffs, changelog and tuning log returns nothing else. `tests/test_dashboard_cost_copy.py`: 16 passed. Still not verified, and carried in the resolution: the full-run band is a catalog estimate, and the one-fixture caveat of 2026-12-10 above stands.
