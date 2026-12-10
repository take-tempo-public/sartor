```toml
schema = 1
id = 134
kind = "item"
title = "Diagnostics console: the Tuning smoke cost estimate contradicts the Quality smoke estimate"
status = "open"
decision_owner = "agent"
branches = ["feat/dev-docs", "fix/console-smoke-cost-copy"]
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

The Tuning smoke figure was the wrong one. Established with no model call: `python evals/runner.py --suite synthetic --subset smoke --estimate` prices one smoke run at $0.3431 (a floor) from `evals/catalog/costs.json`, so two runs cannot cost $0.20; the Quality smoke band $0.35-0.40 stands (recorded measurement ~$0.37, `evals/README.md:1164`). The full figures were wrong too: `--subset full --estimate` is $0.5406 (seven rubrics, not four), against the copy's $0.30 (the pre-upgrade figure, `CHANGELOG.md:8829`). Copy now: Quality smoke $0.35-0.40 (unchanged), Quality full about $0.55, Tuning smoke $0.70-0.80, Tuning full about $1.10, in the Quality help body, both `updateCost()` captions, both `confirm()` strings and the `/api/eval/run` docstring. `tests/test_dashboard_cost_copy.py` derives the floors from `estimate_spend` and fails on any stated figure below its floor. Dossier: `docs/dev/diagnosis/console-smoke-cost-copy.md`.

Still open for the owner: the full-run figures are estimate floors, not a measured run (not verified; no full run has been measured since the Sonnet 5 upgrade). The same stale full figure, "about $0.30 ... all 4 rubrics", remains in `AGENTS.md:274`, `docs/dev/architecture.md:980` and `evals/README.md:1160`; none was edited here. `dashboard.html` (Annotate "Run this fixture" confirm) still says `~$0.30` for one real fixture at full; the same estimate for a synthetic fixture is $0.1711, not verified for a real one.
