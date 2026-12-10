"""Item 134: the console's eval cost copy agrees with the cost the eval catalog prices.

The console tells the user what an eval run costs in several places: the `dashQuality` help body, the
Quality tab's caption and confirm, the Tuning tab's caption and confirm (a suite A/B, or an A/B on one
fixture when a slug is typed), and the Annotate tab's "Run this fixture" confirm. They disagreed (Tuning
smoke said about $0.20 for TWO runs, Quality smoke about $0.35-0.40 for one), and the full figures were left
from before the Sonnet 5 upgrade.

Every figure now lives in ONE table in the template (`window.SARTOR_EVAL_COST`) and every site reads it
through `window.sartorEvalCost(kind, subset)`. This test derives the expected table from
`evals.runner.estimate_spend` (priced from `evals/catalog/costs.json`; no key, no client, no call), never
from a pinned string, and checks that no site states a figure of its own.

How a band is derived (the rule is in the dossier, `docs/dev/diagnosis/console-smoke-cost-copy.md`): the
estimate is a FLOOR (retries and cache misses are not in it), so the band runs from the floor rounded UP to
5 cents to the floor plus 10% rounded UP to 5 cents. Re-measuring `costs.json` moves a floor and may fail
this test; that is the point, the copy follows.
"""

from __future__ import annotations

import json
import math
import re
from itertools import pairwise
from pathlib import Path

import pytest

from evals import runner

ROOT = Path(__file__).resolve().parent.parent
DASHBOARD_HTML = (ROOT / "dashboard" / "templates" / "dashboard.html").read_text(encoding="utf-8")
DIAGNOSTICS_PY = (ROOT / "blueprints" / "diagnostics.py").read_text(encoding="utf-8")

HEADROOM = 1.10  # measured smoke overhead on the floor is about 8% (evals/README.md); rounded up
STEP = 0.05
WORDING = "from about"  # the one phrase every cost string carries, built in one helper

KINDS = ("run", "tune", "runOne", "tuneOne")
SUBSETS = ("smoke", "full")


def _ceil_step(x: float) -> float:
    return round(math.ceil(round(x / STEP, 9)) * STEP, 2)


def _band(low_floor: float, high_floor: float) -> list[float]:
    return [_ceil_step(low_floor), _ceil_step(high_floor * HEADROOM)]


def _floor(subset: str, fixtures) -> float:
    est = runner.estimate_spend(
        fixtures, runner._select_rubrics(subset), mode="generate", seed_mode=False
    )
    assert not est.unmeasured, f"unmeasured kinds would understate the floor: {est.unmeasured}"
    assert not est.skipped_fixtures, f"a fixture the run would skip: {est.skipped_fixtures}"
    return est.total_usd


def _loadable(suite: str):
    return [
        f
        for f in runner._select_fixtures(suite, None)
        if runner._fixture_iterates(f, seed_mode=False) is not None
    ]


def _expected() -> dict[str, dict[str, list[float]]]:
    """The table the console must carry, derived from the catalog's prices and the suites' call plans."""
    fixtures = _loadable("synthetic")
    out: dict[str, dict[str, list[float]]] = {k: {} for k in KINDS}
    for subset in SUBSETS:
        suite = _floor(subset, fixtures)
        # One fixture: which one only matters at "full" (iteration_quality grades a fixture that has a scenario).
        ones = [_floor(subset, [f]) for f in fixtures]
        out["run"][subset] = _band(suite, suite)
        out["tune"][subset] = _band(2 * suite, 2 * suite)  # baseline run + candidate run
        out["runOne"][subset] = _band(min(ones), max(ones))
        out["tuneOne"][subset] = _band(2 * min(ones), 2 * max(ones))
    return out


_TABLE = re.compile(r"window\.SARTOR_EVAL_COST\s*=\s*(\{.*?\});", re.DOTALL)


def _table() -> dict[str, dict[str, list[float]]]:
    m = _TABLE.search(DASHBOARD_HTML)
    assert m, "dashboard.html no longer defines window.SARTOR_EVAL_COST"
    return json.loads(m.group(1))


def test_the_anchor_suite_costs_what_the_synthetic_suite_costs():
    # The console's Suite picker offers synthetic and anchor; one table serves both only while this holds.
    for subset in SUBSETS:
        assert _floor(subset, _loadable("anchor")) == _floor(subset, _loadable("synthetic"))


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("subset", SUBSETS)
def test_the_console_table_matches_the_catalog_derivation(kind, subset):
    assert _table()[kind][subset] == _expected()[kind][subset], (
        f"{kind}/{subset}: the console says {_table()[kind][subset]}, the catalog says "
        f"{_expected()[kind][subset]}"
    )


def test_a_full_run_is_never_stated_cheaper_than_a_smoke_run():
    for kind, by_subset in _table().items():
        assert by_subset["full"][0] >= by_subset["smoke"][0], kind


def test_a_band_runs_up_not_down():
    for kind, by_subset in _table().items():
        for subset, (low, high) in by_subset.items():
            assert low <= high, f"{kind}/{subset}"


def test_no_site_states_a_figure_of_its_own():
    # Everything outside the table reads it through sartorEvalCost(): a literal "$0.30" would be a second
    # source of truth, which is how the Tuning figure drifted from the Quality one.
    outside = _TABLE.sub("", DASHBOARD_HTML)
    assert re.findall(r"\$\d+\.\d\d", outside) == []
    assert re.findall(r"[≈~]\s*\$\d", outside) == []


def test_every_cost_string_carries_the_floor_wording_from_one_helper():
    assert "window.sartorEvalCost = function" in DASHBOARD_HTML
    helper = DASHBOARD_HTML.split("window.sartorEvalCost = function", 1)[1].split("};", 1)[0]
    assert f"'{WORDING} $'" in helper, "the helper no longer builds the 'from about' wording"
    # And no site writes its own figure phrase around it.
    assert not re.search(r"≈\s*\$|~\$", DASHBOARD_HTML)


def _slice(source: str, start: str, end: str) -> str:
    assert start in source and end in source, (start, end)
    return source.split(start, 1)[1].split(end, 1)[0]


def _kinds_in(text: str) -> set[str]:
    return set(re.findall(r"sartorEvalCost\('(\w+)'", text))


def test_each_site_reads_the_kind_that_matches_what_it_runs():
    quality = _slice(
        DASHBOARD_HTML, "getElementById('evalCost')", "run({ suite: suite, subset: subset"
    )
    assert _kinds_in(quality) == {"run"}
    # The Quality caption and confirm each read it (two sites, so two calls at least).
    assert len(re.findall(r"sartorEvalCost\('run'", quality)) >= 2

    tuning = _slice(
        DASHBOARD_HTML, "getElementById('tuneCost')", "window.sartorEval.setBtnPending(btn)"
    )
    assert _kinds_in(tuning) == {"tune", "tuneOne"}, (
        "the Tuning tab runs one fixture when a slug is typed: its caption and confirm must say so"
    )
    assert "slugEl" in tuning.split("function updateCost", 1)[1].split("}", 1)[0], (
        "the Tuning caption must follow the slug field"
    )

    annotate = _slice(DASHBOARD_HTML, "Run the eval for fixture", "window.sartorEval.run(")
    assert _kinds_in(annotate) == {"runOne"}

    calls = " ".join(text for kind, text in _quality_help_expression() if kind == "call")
    assert _kinds_in(calls) == {"run"}
    assert calls.count("'smoke'") == 1 and calls.count("'full'") == 1


def test_the_route_docstring_states_the_run_band():
    m = re.search(r"\$([\d.]+)-([\d.]+) smoke / \$([\d.]+)-([\d.]+) full", DIAGNOSTICS_PY)
    assert m, "the /api/eval/run docstring no longer states the smoke and full cost"
    want = _expected()["run"]
    assert [float(m[1]), float(m[2])] == want["smoke"]
    assert [float(m[3]), float(m[4])] == want["full"]


# ---- the rendered help text: the string is built from `'...' + '...'` pieces, joined with no separator ----

_PIECE = re.compile(r"'((?:[^'\\]|\\.)*)'|(window\.sartorEvalCost\([^)]*\))")


def _quality_help_expression() -> list[tuple[str, str]]:
    """The dashQuality help body as a list of ('lit', text) / ('call', expr) pieces, in order."""
    start = DASHBOARD_HTML.index("dashQuality: {")
    body_at = DASHBOARD_HTML.index("body:", start)
    end = DASHBOARD_HTML.index("\n    },", body_at)
    expr = DASHBOARD_HTML[body_at + len("body:") : end].rstrip().rstrip(",")
    return [("lit", m[1]) if m[1] is not None else ("call", m[2]) for m in _PIECE.finditer(expr)]


def _joined(pieces: list[tuple[str, str]]) -> str:
    return "".join(text if kind == "lit" else "$" for kind, text in pieces)


def test_the_quality_help_text_has_no_words_run_together_at_a_join():
    pieces = _quality_help_expression()
    assert len(pieces) > 5
    for (k1, left), (k2, right) in pairwise(pieces):
        if k1 == "lit" and k2 == "lit":
            assert not (re.search(r"[A-Za-z0-9]$", left) and re.match(r"[A-Za-z0-9]", right)), (
                f"two words run together where the pieces join: ...{left[-20:]!r} + {right[:20]!r}..."
            )
    assert 'The "grounding signals" checkbox' in _joined(pieces)
