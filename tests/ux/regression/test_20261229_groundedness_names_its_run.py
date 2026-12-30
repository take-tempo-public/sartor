"""UX regression — the Groundedness tab says which fixture and run its headline is about (UX-29),
and shows the check's findings on lines outside the bullets (item 197).

Seen before the fix (`docs/dev/diagnosis/run-f1-followups/ground113.md`): the tile and its detail
panel gave a score for "one fixture" from "the latest eval run" and named neither.

The prose figures come from `hardening.compute_fabricated_specifics` itself, not from typed
numbers, so these tests check that the page shows what the check returned. They say nothing on
whether the check's rule is right; that question is item 197's.
"""

from __future__ import annotations

import json
from types import ModuleType
from typing import Any

import pytest
from playwright.sync_api import Locator, Page, expect

from hardening import compute_fabricated_specifics
from ui_pages import DashboardConsolePage

pytestmark = pytest.mark.ux

_SOURCE = "Clinic nurse. Cut patient wait times by 30% across 4 clinics. Trained 12 nurses."
_GENERATED = """# Ada Example

Nurse who cut wait times by 75% across 9 clinics.

## Experience

Led training for 12 nurses.

- Cut patient wait times by 30% across 4 clinics.
"""


def _record(fixture: str, run_id: str, timestamp: str, score: float) -> dict[str, Any]:
    fab = compute_fabricated_specifics(_GENERATED, [_SOURCE])
    return {
        "schema_version": 3,
        "source": "eval",
        "fixture": fixture,
        "rubric": "grounding",
        "score": 4.0,
        "status": "ok",
        "prompt_version": "v1",
        "run_id": run_id,
        "timestamp": timestamp,
        "failed_rules": [],
        "deterministic_metrics": {
            "groundedness": {
                "layers": ["L0"],
                "fabricated_specifics_rate": fab["fabricated_specifics_rate"],
                "flagged_count": fab["flagged"],
                "score": score,
            },
            "fabricated_specifics": fab,
        },
    }


@pytest.fixture
def dash(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch, tmp_path
) -> DashboardConsolePage:
    """The Groundedness tab over two fixtures of one suite; `sre-mid` finished last."""
    from dashboard import routes as dash_routes

    results = tmp_path / "results"
    results.mkdir()
    records = [
        _record("sre-mid", "runlast", "2026-06-06T12:05:09.123456+00:00", 5.0),
        _record("pm-senior", "runfirst", "2026-06-06T12:00:00.123456+00:00", 2.0),
    ]
    (results / "seed.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8"
    )
    monkeypatch.setattr(dash_routes, "EVAL_RESULTS_DIR", results)
    monkeypatch.setattr(dash_routes, "LLM_LOG", tmp_path / "llm_calls.jsonl")
    console = DashboardConsolePage(page, live_server).load()
    console.activate_tab("groundedness")
    expect(console.active_pane("groundedness")).to_be_visible()
    return console


def _names_the_run(where: Locator) -> None:
    expect(where).to_contain_text("sre-mid")
    expect(where).to_contain_text("runlast")
    expect(where).to_contain_text("2026-06-06 12:05 UTC")
    expect(where).not_to_contain_text("pm-senior")


def test_the_score_tile_names_its_fixture_and_run(dash: DashboardConsolePage) -> None:
    expect(dash.tile("groundedness")).to_contain_text("5.00 / 5")
    _names_the_run(dash.tile("groundedness"))


def test_the_detail_panel_names_its_fixture_and_run(dash: DashboardConsolePage) -> None:
    dash.open_tile("groundedness")
    _names_the_run(dash.detail_body())
    # The run is a way into its calls, as run ids are elsewhere on the page.
    expect(dash.detail_body().locator('.run-link[data-run-id="runlast"]')).to_be_visible()


def test_the_other_lines_table_shows_what_the_check_returned(dash: DashboardConsolePage) -> None:
    fab = compute_fabricated_specifics(_GENERATED, [_SOURCE])
    lines = fab["per_prose_line"]
    # The data must hold the case: flags outside the bullets, none in them.
    assert fab["flagged"] == 0 and fab["prose_flagged"] >= 1 and len(lines) >= 2

    flagged_tile = dash.active_pane("groundedness").locator(".tile").nth(1)
    expect(flagged_tile.locator(".v")).to_have_text("0")
    expect(flagged_tile).to_contain_text(
        f"{fab['prose_flagged']} more flagged of {fab['prose_total_specifics']} specifics in "
        f"{fab['total_prose_lines']} other lines (not in the score)"
    )

    dash.open_tile("groundedness")
    fold = dash.detail_body().locator("details.fold").filter(has_text="Other lines")
    rows = fold.locator("tbody tr")
    expect(rows.first).to_be_hidden()
    fold.locator("summary").click()
    expect(rows.first).to_be_visible()
    shown = [tuple(row.locator("td").all_inner_texts()) for row in rows.all()]
    assert shown == [
        (line["line"], str(line["n_specifics"]), ", ".join(line["flagged"]) or "—")
        for line in lines
    ]
