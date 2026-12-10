"""Item 134: the console's eval cost copy agrees with the cost the eval catalog prices.

The Quality tab and the Tuning tab each tell the user what a run costs, in five places: the `dashQuality`
help body, each tab's `updateCost()` caption, and each tab's `confirm()` string. They disagreed (Tuning
smoke said about $0.20 for TWO runs, Quality smoke about $0.35-0.40 for one), and the full figures were
left from before the Sonnet 5 upgrade.

The expected value is derived, never hard-coded: `evals.runner.estimate_spend` prices the plan a run is set
to make from `evals/catalog/costs.json` (no key, no client, no call). That estimate is a FLOOR (retries and
cache misses are not in it), so a stated figure must not be below it, and must not be far above it. A
Tuning run is two runs of the same plan (`blueprints/diagnostics.py`, `/api/tune/run`).

Re-measuring `costs.json` moves the floor and may fail this test; that is the point, the copy follows.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from evals import runner

ROOT = Path(__file__).resolve().parent.parent
DASHBOARD_HTML = (ROOT / "dashboard" / "templates" / "dashboard.html").read_text(encoding="utf-8")
DIAGNOSTICS_PY = (ROOT / "blueprints" / "diagnostics.py").read_text(encoding="utf-8")

# A figure may sit above the floor by retries and cache misses; past this it is not an estimate of the plan.
CEILING_RATIO = 1.25

# "$0.35-0.40" (either dash), "$0.30" -> (low, high); a single figure has high == low.
_FIGURE = re.compile(r"\$\s*(\d+(?:\.\d+)?)(?:\s*[–-]\s*(\d+(?:\.\d+)?))?")
_TERNARY = re.compile(
    r"(?P<lead>[^\n]*?)subset(?:Sel\.value)?\s*===\s*'smoke'\s*\?\s*'(?P<smoke>[^']*)'\s*:\s*'(?P<full>[^']*)'"
)


def _figure(text: str) -> tuple[float, float]:
    m = _FIGURE.search(text)
    assert m, f"no dollar figure in {text!r}"
    low = float(m.group(1))
    return low, float(m.group(2) or low)


def _floor(subset: str) -> float:
    """What one run of the console's default suite (synthetic) is set to cost, priced from the catalog."""
    est = runner.estimate_spend(
        runner._select_fixtures("synthetic", None),
        runner._select_rubrics(subset),
        mode="generate",
        seed_mode=False,
    )
    assert not est.unmeasured, f"unmeasured kinds would understate the floor: {est.unmeasured}"
    return est.total_usd


def _copy_sites() -> dict[str, dict[str, tuple[float, float]]]:
    """Every (tab, place) -> {"smoke": (low, high), "full": (low, high)} stated in the console copy."""
    sites: dict[str, dict[str, tuple[float, float]]] = {}

    # The four ternaries: Quality updateCost, Quality confirm, Tuning updateCost, Tuning confirm.
    found = [m for m in _TERNARY.finditer(DASHBOARD_HTML) if "$" in m["smoke"]]
    assert len(found) == 4, (
        f"expected 4 smoke/full cost ternaries in dashboard.html, found {len(found)}"
    )
    for m in found:
        tuning = "two runs" in m["smoke"] or re.search(r"var est\s*=", m["lead"]) is not None
        place = "caption" if "≈" in m["smoke"] else "confirm"
        tab = "tuning" if tuning else "quality"
        sites[f"{tab} {place}"] = {"smoke": _figure(m["smoke"]), "full": _figure(m["full"])}

    # The dashQuality help body (a string split across `'...' + '...'` lines).
    smoke = re.search(
        r'"smoke" runs the grounding rubric only[^≈]*≈\s*\$([\d.]+)(?:[–-]([\d.]+))?',
        DASHBOARD_HTML,
    )
    full = re.search(
        r'"full" runs every rubric[^≈]*≈\s*\$([\d.]+)(?:[–-]([\d.]+))?', DASHBOARD_HTML
    )
    assert smoke and full, "dashQuality help body no longer states the smoke and full cost"
    sites["quality help"] = {
        "smoke": (float(smoke[1]), float(smoke[2] or smoke[1])),
        "full": (float(full[1]), float(full[2] or full[1])),
    }

    # The /api/eval/run route docstring: "~$0.35-0.40 smoke / ~$0.30 full".
    doc = re.search(
        r"~\$([\d.]+)(?:-([\d.]+))? smoke / ~\$([\d.]+)(?:-([\d.]+))? full", DIAGNOSTICS_PY
    )
    assert doc, "the /api/eval/run docstring no longer states the smoke and full cost"
    sites["quality docstring"] = {
        "smoke": (float(doc[1]), float(doc[2] or doc[1])),
        "full": (float(doc[3]), float(doc[4] or doc[3])),
    }
    return sites


def test_the_copy_is_found_in_every_place_it_is_stated():
    assert set(_copy_sites()) == {
        "quality caption",
        "quality confirm",
        "quality help",
        "quality docstring",
        "tuning caption",
        "tuning confirm",
    }


@pytest.mark.parametrize("subset", ["smoke", "full"])
def test_every_stated_figure_is_at_or_above_the_catalog_floor_and_near_it(subset):
    floor = _floor(subset)
    for place, figures in _copy_sites().items():
        scale = 2 if place.startswith("tuning") else 1  # a Tuning run is two runs of the same plan
        low, high = figures[subset]
        # Figures are stated to the cent, so allow the rounding of a floor to the cent.
        assert low >= scale * floor - 0.005, (
            f"{place} states {subset} as ${low:.2f}-{high:.2f}, below the catalog floor "
            f"${scale * floor:.4f} ({scale} x {floor:.4f})"
        )
        assert high <= scale * floor * CEILING_RATIO, (
            f"{place} states {subset} as ${low:.2f}-{high:.2f}, more than {CEILING_RATIO}x the floor "
            f"${scale * floor:.4f}"
        )


def test_a_full_run_is_never_stated_cheaper_than_a_smoke_run():
    for place, figures in _copy_sites().items():
        assert figures["full"][0] >= figures["smoke"][0], (
            f"{place}: full ${figures['full'][0]:.2f} is below smoke ${figures['smoke'][0]:.2f}, "
            "yet full runs a superset of smoke's rubrics"
        )


def test_the_quality_places_agree_with_each_other_and_tuning_places_with_each_other():
    sites = _copy_sites()
    for tab, places in (
        ("quality", ["quality caption", "quality confirm", "quality help", "quality docstring"]),
        ("tuning", ["tuning caption", "tuning confirm"]),
    ):
        for subset in ("smoke", "full"):
            seen = {p: sites[p][subset] for p in places}
            assert len(set(seen.values())) == 1, f"{tab} {subset} is stated differently: {seen}"
