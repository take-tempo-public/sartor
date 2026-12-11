"""Item 133 in the browser: Settings -> Delete this profile.

The route's own rules are `tests/test_profile_delete.py`; this is what the page shows and
sends, against the real route and a real database.

What each test pins:

* **The control exists only for a selected profile.** With nobody selected the section is
  hidden; after a selection it names that profile.
* **The dialog will not confirm until the name is typed.** The confirm button is disabled,
  a wrong name keeps it disabled, Cancel sends nothing and removes nothing.
* **A typed-name dialog does not leak into the next dialog.** A plain `cbConfirm()` opened
  afterwards has no text field and an enabled confirm button. This is the case that would
  fail if the shared dialog kept its disabled state.
* **Deleting returns to the picker.** Exactly one `DELETE` is sent; the drawer closes; nobody
  is selected; the deleted name is gone from the picker and the other profile is still there;
  the files and the candidate row are gone and the other profile's are not.
* **The last profile can be deleted**, with Enter in the name field, and the page is left on
  the picker with the New user control.

The suite's `ux_app` leaves `PERSONAS_DIR` at the repo's real `personas/`. Every test here
points it at a temp directory first, so no run can remove a real template folder.
"""

from __future__ import annotations

from pathlib import Path
from types import ModuleType

import pytest
from playwright.sync_api import Page, expect

from tests.ux.seeding import seed_user
from ui_pages import BasePage, UserPickerPage
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import ConfirmModal, Settings, TopTabs, UserPicker

_GONER = "goner_133"
_KEEPER = "keeper_133"


@pytest.fixture
def two_profiles(ux_app: ModuleType, tmp_path: Path) -> dict[str, dict[str, Path]]:
    """Two onboarded profiles with a file in each on-disk location, all under tmp_path."""
    personas = tmp_path / "personas"
    personas.mkdir()
    ux_app.app.config["PERSONAS_DIR"] = personas
    out: dict[str, dict[str, Path]] = {}
    for user in (_GONER, _KEEPER):
        seed_user(ux_app, user)
        dirs = {
            "config": ux_app.app.config["CONFIGS_DIR"] / f"{user}.config",
            "resumes": ux_app.app.config["RESUMES_DIR"] / user,
            "output": ux_app.app.config["OUTPUT_DIR"] / user,
            "personas": personas / user,
        }
        for key in ("resumes", "output", "personas"):
            dirs[key].mkdir(parents=True, exist_ok=True)
            (dirs[key] / "file.txt").write_text(f"{user} {key}", encoding="utf-8")
        out[user] = dirs
    return out


def _candidate_usernames() -> list[str]:
    from db.models import Candidate
    from db.session import get_session

    s = get_session()
    try:
        return sorted(row[0] for row in s.query(Candidate.username).all())
    finally:
        s.close()


def _open_settings(page: Page) -> None:
    page.click(Settings.OPEN_PILL)
    page.wait_for_selector(Settings.DRAWER, state="visible", timeout=DEFAULT_TIMEOUT_MS)


def _close_settings(page: Page) -> None:
    page.click(f"{Settings.DRAWER} header [data-settings-dismiss]")
    expect(page.locator(Settings.DRAWER)).to_be_hidden()


def _watch_deletes(page: Page) -> list[str]:
    sent: list[str] = []
    page.on("request", lambda r: sent.append(r.url) if r.method == "DELETE" else None)
    return sent


@pytest.mark.ux
def test_delete_is_offered_only_for_a_selected_profile(
    page: Page, live_server: str, two_profiles: dict[str, dict[str, Path]]
) -> None:
    BasePage(page, live_server).load()
    _open_settings(page)
    expect(page.locator(Settings.DELETE_PROFILE_SECTION)).to_be_hidden()
    _close_settings(page)

    UserPickerPage(page, live_server).select(_GONER)
    _open_settings(page)
    expect(page.locator(Settings.DELETE_PROFILE_BTN)).to_be_visible()
    expect(page.locator(Settings.DELETE_PROFILE_SECTION)).to_contain_text(_GONER)


@pytest.mark.ux
def test_typed_name_gates_the_delete_and_the_page_returns_to_the_picker(
    page: Page, live_server: str, two_profiles: dict[str, dict[str, Path]]
) -> None:
    sent = _watch_deletes(page)
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select(_GONER)
    _open_settings(page)

    # The dialog: confirm disabled, focus in the field, a wrong name changes nothing.
    page.click(Settings.DELETE_PROFILE_BTN)
    page.wait_for_selector(ConfirmModal.OPEN, timeout=DEFAULT_TIMEOUT_MS)
    expect(page.locator(ConfirmModal.TITLE)).to_have_text("Delete this profile?")
    expect(page.locator(ConfirmModal.REQUIRE_LABEL)).to_have_text(f"Type {_GONER} to confirm")
    expect(page.locator(ConfirmModal.REQUIRE_INPUT)).to_be_focused()
    expect(page.locator(ConfirmModal.OK)).to_be_disabled()
    page.fill(ConfirmModal.REQUIRE_INPUT, _GONER.upper())
    expect(page.locator(ConfirmModal.OK)).to_be_disabled()
    page.keyboard.press("Enter")  # Enter on a wrong name must not confirm
    expect(page.locator(ConfirmModal.OPEN)).to_be_visible()

    # Cancel: nothing sent, nothing removed.
    page.click(ConfirmModal.CANCEL)
    expect(page.locator(ConfirmModal.MODAL)).to_be_hidden()
    assert sent == []
    assert two_profiles[_GONER]["config"].exists()

    # A plain confirm afterwards is untouched by the typed one.
    page.evaluate("() => { window.__plainConfirm = cbConfirm('Plain question?'); }")
    page.wait_for_selector(ConfirmModal.OPEN, timeout=DEFAULT_TIMEOUT_MS)
    expect(page.locator(ConfirmModal.REQUIRE_INPUT)).to_have_count(0)
    expect(page.locator(ConfirmModal.OK)).to_be_enabled()
    page.click(ConfirmModal.OK)
    assert page.evaluate("() => window.__plainConfirm") is True

    # The real thing.
    page.click(Settings.DELETE_PROFILE_BTN)
    page.wait_for_selector(ConfirmModal.OPEN, timeout=DEFAULT_TIMEOUT_MS)
    page.fill(ConfirmModal.REQUIRE_INPUT, _GONER)
    expect(page.locator(ConfirmModal.OK)).to_be_enabled()
    page.click(ConfirmModal.OK)

    expect(page.locator(Settings.DRAWER)).to_be_hidden()
    page.wait_for_selector(UserPicker.SELECT_READY, state="attached", timeout=DEFAULT_TIMEOUT_MS)
    expect(page.locator(UserPicker.SELECT)).to_have_value("")
    expect(page.locator(UserPicker.PANEL)).to_be_visible()
    # The picker lives on the Tailor tab, and the tab strip must say so: exactly one tab
    # is selected, and it is Tailor.
    expect(page.locator(TopTabs.TAILOR)).to_have_attribute("aria-selected", "true")
    expect(page.locator(".top-tab-btn[aria-selected='true']")).to_have_count(1)
    assert UserPickerPage(page, live_server).options() == ["", _KEEPER]

    assert len(sent) == 1 and sent[0].endswith(f"/api/users/{_GONER}")
    for path in two_profiles[_GONER].values():
        assert not path.exists(), path
    for path in two_profiles[_KEEPER].values():
        assert path.exists(), path
    assert _candidate_usernames() == [_KEEPER]

    # With nobody selected the control is gone again.
    _open_settings(page)
    expect(page.locator(Settings.DELETE_PROFILE_SECTION)).to_be_hidden()


@pytest.mark.ux
def test_the_last_profile_can_be_deleted_with_enter(
    page: Page, live_server: str, two_profiles: dict[str, dict[str, Path]]
) -> None:
    sent = _watch_deletes(page)
    BasePage(page, live_server).load()
    picker = UserPickerPage(page, live_server)
    for user in (_GONER, _KEEPER):
        picker.select(user)
        _open_settings(page)
        page.click(Settings.DELETE_PROFILE_BTN)
        page.wait_for_selector(ConfirmModal.OPEN, timeout=DEFAULT_TIMEOUT_MS)
        page.fill(ConfirmModal.REQUIRE_INPUT, user)
        page.keyboard.press("Enter")
        expect(page.locator(Settings.DRAWER)).to_be_hidden()
        page.wait_for_selector(
            UserPicker.SELECT_READY, state="attached", timeout=DEFAULT_TIMEOUT_MS
        )
        expect(page.locator(UserPicker.SELECT)).to_have_value("")

    assert len(sent) == 2
    assert picker.options() == [""]
    assert _candidate_usernames() == []
    expect(page.locator(UserPicker.PANEL)).to_be_visible()
    expect(page.locator(UserPicker.NEW_USER_LINK)).to_be_visible()
