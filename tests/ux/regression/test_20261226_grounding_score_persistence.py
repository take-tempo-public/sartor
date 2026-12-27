"""UX regression: a restored browser draft drops the grounding scores (item 5, fault 2).

"Score grounding" writes the scores on the server and then reloads the fixture. If the user
has edited anything since the last Save, `loadFixture` in
`dashboard/templates/dashboard.html` restores the browser draft over the loaded doc. The
draft was taken before scoring, so its score fields are null, and the next Save writes the
nulls to `annotations.json`. Observed 2026-12-26
(`docs/dev/diagnosis/run-b-evalprep/repro5.md`); not fixed here.

The other fault of item 5 is pinned in `tests/test_annotation_routes.py`
(`test_fixture_still_loads_after_save_then_score`).
"""

from __future__ import annotations

import json
from types import ModuleType

import pytest
from playwright.sync_api import Page

from tests._controls import control
from tests.test_annotation_routes import _SEED, _fake_scorer
from tests.ux.flows.test_annotation_tab import _BOOTSTRAP
from ui_pages import DashboardConsolePage
from ui_pages.selectors import Dashboard


@pytest.mark.ux
@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="item 5: the restored draft's null scores are saved over the computed ones",
)
def test_scores_survive_a_save_after_unsaved_edits(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", _fake_scorer)
    config = ux_app.app.config
    fixture_dir = config["ANNOTATION_ROOT"] / "alice-bootstrap"
    fixture_dir.mkdir(parents=True)
    (fixture_dir / "bootstrap.json").write_text(json.dumps(_BOOTSTRAP), encoding="utf-8")
    (fixture_dir / "seed.json").write_text(json.dumps(_SEED), encoding="utf-8")
    (config["CONFIGS_DIR"] / "alice.config").write_text("{}", encoding="utf-8")

    # Waits here use wait_for_* (TimeoutError), never `expect` (AssertionError), so a
    # broken drive cannot read as the expected defect.
    dash = DashboardConsolePage(page, live_server).load()
    dash.activate_tab("annotate")
    page.wait_for_selector(
        f"{Dashboard.ANN_FIXTURE_SELECT} option[value='alice-bootstrap']", state="attached"
    )
    dash.select_fixture("alice-bootstrap")
    dash.bullet_items().first.wait_for(state="visible")
    for container in (Dashboard.ANN_BULLETS, Dashboard.ANN_SKILLS):
        for select in page.locator(f"{container} {Dashboard.ANN_ITEM} select").all():
            select.select_option("keep")
    # The draft is saved on a timer after the edit; score only once it exists.
    page.wait_for_function("localStorage.getItem('sartor_ann_draft:alice:alice-bootstrap')")

    fixture_url = "**/api/annotation/fixture/alice/alice-bootstrap"
    with page.expect_response(fixture_url) as reload_info:
        page.locator("#annScore").click()
    control(reload_info.value.ok, f"reload after scoring: HTTP {reload_info.value.status}")
    page.wait_for_function(
        "sel => document.querySelector(sel).textContent.includes('Restored an unsaved draft')",
        arg=Dashboard.ANN_STATUS,
    )
    scored = json.loads((fixture_dir / "bootstrap.json").read_text(encoding="utf-8"))
    control(scored["grounding_signals"] is not None, "scoring wrote nothing to the bootstrap")

    with page.expect_response(fixture_url) as save_info:
        dash.save()
    control(save_info.value.ok, f"save: HTTP {save_info.value.status}")

    saved = json.loads((fixture_dir / "annotations.json").read_text(encoding="utf-8"))
    assert [b["nli_entailment_score"] for b in saved["bullets"]] == [0.9, 0.9]
