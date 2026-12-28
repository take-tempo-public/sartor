"""UX regression: the Annotate tab keeps its grounding scores (item 5, fault 2).

"Score grounding" writes the scores on the server and then reloads the fixture. If the user
has edited anything since the last Save, `loadFixture` in
`dashboard/templates/dashboard.html` restores the browser draft over the loaded doc. The
draft was taken before scoring, so its score fields are null, and the next Save used to
write the nulls to `annotations.json`. Observed 2026-12-26
(`docs/dev/diagnosis/run-b-evalprep/repro5.md`); fixed in
`docs/dev/diagnosis/run-item5-fix/fix5.md`.

The other fault of item 5 is pinned in `tests/test_annotation_routes.py`
(`test_fixture_still_loads_after_save_then_score`).
"""

from __future__ import annotations

import json
from pathlib import Path
from types import ModuleType

import pytest
from playwright.sync_api import Page, expect

from evals.annotation import build_annotation_template
from tests._controls import control
from tests.test_annotation_routes import _SEED, _fake_scorer
from tests.ux.flows.test_annotation_tab import _BOOTSTRAP
from ui_pages import DashboardConsolePage
from ui_pages.selectors import Dashboard


def _seed(ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", _fake_scorer)
    config = ux_app.app.config
    fixture_dir: Path = config["ANNOTATION_ROOT"] / "alice-bootstrap"
    fixture_dir.mkdir(parents=True)
    (fixture_dir / "bootstrap.json").write_text(json.dumps(_BOOTSTRAP), encoding="utf-8")
    (fixture_dir / "seed.json").write_text(json.dumps(_SEED), encoding="utf-8")
    (config["CONFIGS_DIR"] / "alice.config").write_text("{}", encoding="utf-8")
    return fixture_dir


def _open_fixture(page: Page, live_server: str) -> DashboardConsolePage:
    dash = DashboardConsolePage(page, live_server).load()
    dash.activate_tab("annotate")
    page.wait_for_selector(
        f"{Dashboard.ANN_FIXTURE_SELECT} option[value='alice-bootstrap']", state="attached"
    )
    dash.select_fixture("alice-bootstrap")
    return dash


@pytest.mark.ux
def test_scores_survive_a_save_after_unsaved_edits(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    fixture_dir = _seed(ux_app, monkeypatch)

    # Waits here use wait_for_* (TimeoutError), never `expect` (AssertionError), so a
    # broken drive cannot read as the expected defect.
    dash = _open_fixture(page, live_server)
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

    shown = dash.bullet_items().first.locator(".meta").inner_text()

    with page.expect_response(fixture_url) as save_info:
        dash.save()
    control(save_info.value.ok, f"save: HTTP {save_info.value.status}")

    saved = json.loads((fixture_dir / "annotations.json").read_text(encoding="utf-8"))
    assert [b["nli_entailment_score"] for b in saved["bullets"]] == [0.9, 0.9]
    # The editor shows the scores too: the restored draft must not hide them.
    assert "NLI 0.9" in shown
    assert "MiniCheck 0.8" in shown


@pytest.mark.ux
def test_a_stale_fixture_can_be_picked_and_says_why_it_will_not_open(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The bootstrap was overwritten in place after a Save (item 13's guard refuses it)."""
    fixture_dir = _seed(ux_app, monkeypatch)
    bootstrap = fixture_dir / "bootstrap.json"
    doc = build_annotation_template(_BOOTSTRAP, bootstrap_source=str(bootstrap))
    (fixture_dir / "annotations.json").write_text(json.dumps(doc), encoding="utf-8")
    bootstrap.write_text(
        json.dumps(_BOOTSTRAP).replace("jd1.txt", "other-jd.txt"), encoding="utf-8"
    )

    dash = _open_fixture(page, live_server)

    expect(dash.status()).to_have_text("Stale bootstrap pin")
    expect(page.locator(Dashboard.ANN_ERROR)).to_contain_text("no longer matches")
    expect(dash.editor()).to_be_hidden()


@pytest.mark.ux
def test_a_draft_of_another_bootstrap_is_not_restored(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Save refuses such a draft, so restoring it would leave no way to save the fixture."""
    fixture_dir = _seed(ux_app, monkeypatch)
    draft = build_annotation_template(
        json.loads(json.dumps(_BOOTSTRAP).replace("jd1.txt", "other-jd.txt")),
        bootstrap_source=str(fixture_dir / "bootstrap.json"),
    )
    page.add_init_script(
        "localStorage.setItem('sartor_ann_draft:alice:alice-bootstrap', "
        f"{json.dumps(json.dumps(draft))})"
    )

    dash = _open_fixture(page, live_server)

    expect(dash.status()).to_contain_text("New template")
