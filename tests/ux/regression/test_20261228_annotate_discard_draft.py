"""UX regression: a restored draft on the Annotate tab can be discarded (item 257).

The restore message in `dashboard/templates/dashboard.html` said "Reload to discard it", but
Reload only refreshes the picker's list, so nothing on the page could bring the saved labels
back. "Discard draft" does: it drops the stored draft and loads what was last saved.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import ModuleType

import pytest
from playwright.sync_api import Locator, Page, expect

from evals.annotation import build_annotation_template
from tests.ux.flows.test_annotation_tab import _BOOTSTRAP
from ui_pages import DashboardConsolePage
from ui_pages.selectors import Dashboard

_FIXTURE_URL = "**/api/annotation/fixture/alice/alice-bootstrap"
_STORED = "localStorage.getItem('sartor_ann_draft:alice:alice-bootstrap')"


@pytest.fixture
def fixture_dir(ux_app: ModuleType) -> Path:
    """A bootstrap with no saved labels."""
    config = ux_app.app.config
    path: Path = config["ANNOTATION_ROOT"] / "alice-bootstrap"
    path.mkdir(parents=True)
    (path / "bootstrap.json").write_text(json.dumps(_BOOTSTRAP), encoding="utf-8")
    (config["CONFIGS_DIR"] / "alice.config").write_text("{}", encoding="utf-8")
    return path


@pytest.fixture
def saved_labels(fixture_dir: Path) -> Path:
    """Labels already saved for that bootstrap: every verdict is `keep`."""
    doc = build_annotation_template(
        _BOOTSTRAP, bootstrap_source=str(fixture_dir / "bootstrap.json")
    )
    for item in [*doc["bullets"], *doc["skills"]]:
        item["verdict"] = "keep"
    path = fixture_dir / "annotations.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def _open(page: Page, live_server: str) -> DashboardConsolePage:
    dash = DashboardConsolePage(page, live_server).load()
    dash.activate_tab("annotate")
    page.wait_for_selector(
        f"{Dashboard.ANN_FIXTURE_SELECT} option[value='alice-bootstrap']", state="attached"
    )
    dash.select_fixture("alice-bootstrap")
    dash.bullet_items().first.wait_for(state="visible")
    return dash


def _discard(page: Page) -> Locator:
    return page.get_by_role("button", name="Discard draft", exact=True)


def _open_with_restored_draft(page: Page, live_server: str) -> DashboardConsolePage:
    """Label the first bullet `omit` without saving, then come back to the page."""
    dash = _open(page, live_server)
    expect(_discard(page)).to_be_hidden()
    dash.set_first_bullet_verdict("omit")
    page.wait_for_function(_STORED)
    dash = _open(page, live_server)
    expect(dash.status()).to_contain_text("Restored an unsaved draft")
    expect(dash.first_bullet_verdict()).to_have_value("omit")
    return dash


@pytest.mark.ux
def test_discard_brings_back_the_saved_labels(
    page: Page, live_server: str, saved_labels: Path
) -> None:
    on_disk = saved_labels.read_bytes()
    dash = _open_with_restored_draft(page, live_server)
    expect(dash.status()).to_contain_text("Discard draft")
    expect(dash.status()).not_to_contain_text("Reload")

    page.once("dialog", lambda d: d.accept())
    _discard(page).click()

    expect(dash.status()).to_contain_text("Draft discarded")
    expect(dash.first_bullet_verdict()).to_have_value("keep")
    expect(_discard(page)).to_be_hidden()
    expect(page.locator(Dashboard.ANN_SAVE)).to_be_focused()
    assert page.evaluate(_STORED) is None
    assert saved_labels.read_bytes() == on_disk

    # A reload of the browser page finds no draft either.
    dash = _open(page, live_server)
    expect(dash.status()).to_have_text("Loaded existing annotations.")
    expect(dash.first_bullet_verdict()).to_have_value("keep")


@pytest.mark.ux
def test_discard_with_nothing_saved_gives_the_blank_set(
    page: Page, live_server: str, fixture_dir: Path
) -> None:
    dash = _open_with_restored_draft(page, live_server)

    page.once("dialog", lambda d: d.accept())
    _discard(page).click()

    expect(dash.status()).to_contain_text("Draft discarded")
    expect(dash.first_bullet_verdict()).to_have_value("")
    assert page.evaluate(_STORED) is None


@pytest.mark.ux
def test_saying_no_keeps_the_draft(page: Page, live_server: str, saved_labels: Path) -> None:
    dash = _open_with_restored_draft(page, live_server)

    page.once("dialog", lambda d: d.dismiss())
    _discard(page).click()

    expect(dash.first_bullet_verdict()).to_have_value("omit")
    expect(_discard(page)).to_be_visible()
    assert page.evaluate(_STORED) is not None


@pytest.mark.ux
def test_a_failed_load_keeps_the_draft(page: Page, live_server: str, saved_labels: Path) -> None:
    """The draft goes only once the saved labels have arrived, or both would be lost."""
    dash = _open_with_restored_draft(page, live_server)
    page.route(_FIXTURE_URL, lambda route: route.abort())

    page.once("dialog", lambda d: d.accept())
    _discard(page).click()

    expect(dash.status()).to_have_text("Load failed")
    expect(dash.first_bullet_verdict()).to_have_value("omit")
    expect(_discard(page)).to_be_visible()
    assert page.evaluate(_STORED) is not None


@pytest.mark.ux
def test_an_edit_just_before_discard_does_not_store_the_draft_again(
    page: Page, live_server: str, saved_labels: Path
) -> None:
    """An edit is stored on a 400 ms timer, which must not fire after the discard."""
    dash = _open_with_restored_draft(page, live_server)
    # Stretch that timer, so the discard always lands before it.
    page.evaluate(
        "() => { const real = window.setTimeout.bind(window);"
        " window.setTimeout = (fn, ms, ...rest) => real(fn, ms === 400 ? 1500 : ms, ...rest); }"
    )
    dash.set_first_bullet_verdict("fix")

    page.once("dialog", lambda d: d.accept())
    _discard(page).click()
    expect(dash.status()).to_contain_text("Draft discarded")

    page.wait_for_timeout(2000)
    assert page.evaluate(_STORED) is None


@pytest.mark.ux
def test_a_saved_draft_can_no_longer_be_discarded(
    page: Page, live_server: str, saved_labels: Path
) -> None:
    dash = _open_with_restored_draft(page, live_server)
    expect(_discard(page)).to_be_visible()

    dash.save()

    expect(dash.status()).to_contain_text("Saved annotations.json")
    expect(_discard(page)).to_be_hidden()
    assert json.loads(saved_labels.read_text(encoding="utf-8"))["bullets"][0]["verdict"] == "omit"
