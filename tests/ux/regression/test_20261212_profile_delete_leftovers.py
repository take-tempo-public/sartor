"""Item 133's leftovers in the browser (`docs/dev/diagnosis/profile-delete-leftovers.md`).

What each test pins:

* **A refused delete is shown and changes nothing.** The route refuses the sample profile
  `example`; the page shows the route's own message in the error modal, keeps the profile
  selected and listed, and leaves its files and row alone.
* **Another profile's application does not stay bound to the page.** The two handles every
  Compose and preview request is built from, `lastContextPath` and `_composeApplicationId`,
  are cleared when a different profile is selected and when the selected one is deleted.
  They are set here by hand, to values that name no real application: the test is about
  what a user switch does to them, not about how an analysis fills them.
* **Two clicks on Create make one request** (item 228).
* **Selecting the same profile again keeps them.** A Pipeline row re-selects its candidate,
  who may be the one already at work.

Like `test_20261211_profile_delete.py`, every test points `PERSONAS_DIR` at a temp directory
first, so no run can remove a real template folder.
"""

from __future__ import annotations

import re
from pathlib import Path
from types import ModuleType

import pytest
from playwright.sync_api import Dialog, Page, Route, expect

from tests.ux.seeding import seed_user
from ui_pages import BasePage, UserPickerPage
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import ConfirmModal, ErrorModal, Settings, UserPicker

_ONE = "leftover_one_133"
_TWO = "leftover_two_133"
_SAMPLE = "example"
_NEW = "leftover_new_228"

_SET_HANDLES = "() => { lastContextPath = 'stale/context.json'; _composeApplicationId = 987654; }"
_READ_HANDLES = "() => [lastContextPath, _composeApplicationId]"
_SELECT = "(name) => { document.getElementById('userSelect').value = name; return onUserSelect(); }"


@pytest.fixture
def profiles(ux_app: ModuleType, tmp_path: Path) -> None:
    personas = tmp_path / "personas"
    personas.mkdir()
    ux_app.app.config["PERSONAS_DIR"] = personas
    for user in (_ONE, _TWO, _SAMPLE):
        seed_user(ux_app, user)


def _candidate_usernames() -> list[str]:
    from db.models import Candidate
    from db.session import get_session

    s = get_session()
    try:
        return sorted(row[0] for row in s.query(Candidate.username).all())
    finally:
        s.close()


def _delete_selected(page: Page, name: str) -> None:
    page.click(Settings.OPEN_PILL)
    page.wait_for_selector(Settings.DRAWER, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    page.click(Settings.DELETE_PROFILE_BTN)
    page.wait_for_selector(ConfirmModal.OPEN, timeout=DEFAULT_TIMEOUT_MS)
    page.fill(ConfirmModal.REQUIRE_INPUT, name)
    page.click(ConfirmModal.OK)


@pytest.mark.ux
def test_settings_offers_the_delete_control_for_an_ordinary_profile(
    page: Page, live_server: str, profiles: None
) -> None:
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select(_ONE)
    page.click(Settings.OPEN_PILL)
    page.wait_for_selector(Settings.DRAWER, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    expect(page.locator(Settings.DELETE_PROFILE_SECTION)).to_be_visible()


@pytest.mark.ux
@pytest.mark.parametrize(
    ("name", "says"),
    [("Example", "reserved name"), ("bundled", "reserved name"), (_ONE, "already exists")],
)
def test_a_refused_new_profile_is_shown_and_creates_nothing(
    page: Page, live_server: str, ux_app: ModuleType, profiles: None, name: str, says: str
) -> None:
    """Creating a reserved name, or a name that is taken, shows the route's message and
    leaves the roster and the existing profile's config as they were."""
    configs = ux_app.app.config["CONFIGS_DIR"]
    before = {p.name: p.read_bytes() for p in configs.glob("*.config")}
    BasePage(page, live_server).load()
    picker = UserPickerPage(page, live_server)
    listed = sorted(picker.options())
    messages: list[str] = []

    def _on_dialog(dialog: Dialog) -> None:
        messages.append(dialog.message)
        dialog.accept()

    page.on("dialog", _on_dialog)
    page.click(UserPicker.NEW_USER_LINK)
    page.wait_for_selector(UserPicker.NEW_USERNAME, state="visible")
    page.fill(UserPicker.NEW_USERNAME, name)
    page.fill(UserPicker.NEW_NAME, "Someone New")
    # The page reports a refusal with an alert, which is the event to wait for.
    with page.expect_event("dialog", timeout=DEFAULT_TIMEOUT_MS):
        page.click(UserPicker.CREATE_BUTTON)
    expect(page.locator(UserPicker.NEW_USER_FORM)).to_be_visible()

    assert len(messages) == 1, messages
    assert says in messages[0]
    assert sorted(picker.options()) == listed
    assert {p.name: p.read_bytes() for p in configs.glob("*.config")} == before


@pytest.mark.ux
def test_two_clicks_on_create_send_one_request(
    page: Page, live_server: str, profiles: None
) -> None:
    """Item 228: the second click lands while the first request is still unanswered. Sent, it
    would be refused as "already exists" for the profile the first click has just made."""
    BasePage(page, live_server).load()
    messages: list[str] = []

    def _on_dialog(dialog: Dialog) -> None:
        messages.append(dialog.message)
        dialog.accept()

    page.on("dialog", _on_dialog)
    held: list[Route] = []

    def _hold_create(route: Route) -> None:
        if route.request.method == "POST":
            held.append(route)
        else:
            route.continue_()

    page.route("**/api/users", _hold_create)
    page.click(UserPicker.NEW_USER_LINK)
    page.wait_for_selector(UserPicker.NEW_USERNAME, state="visible")
    page.fill(UserPicker.NEW_USERNAME, _NEW)
    page.fill(UserPicker.NEW_NAME, "Someone New")
    with page.expect_request(lambda r: r.method == "POST" and r.url.endswith("/api/users")):
        page.click(UserPicker.CREATE_BUTTON)
    page.click(UserPicker.CREATE_BUTTON)
    # A round trip through the page, started after the second click: a request that click had
    # sent would have reached the handler before this one is answered.
    page.evaluate("() => fetch('/api/users').then((r) => r.status)")
    assert len(held) == 1

    held[0].continue_()
    expect(page.locator(UserPicker.SELECT)).to_have_value(_NEW)
    page.wait_for_selector(UserPicker.SELECT_READY, state="attached", timeout=DEFAULT_TIMEOUT_MS)
    assert messages == []


@pytest.mark.ux
def test_a_refused_delete_is_shown_and_changes_nothing(
    page: Page, live_server: str, ux_app: ModuleType, profiles: None
) -> None:
    BasePage(page, live_server).load()
    picker = UserPickerPage(page, live_server)
    picker.select(_SAMPLE)

    # Settings does not offer the control for a sample profile at all.
    page.click(Settings.OPEN_PILL)
    page.wait_for_selector(Settings.DRAWER, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    expect(page.locator(Settings.DELETE_PROFILE_SECTION)).to_be_hidden()

    # The route is the floor under the hidden control. Show the control by hand and use it.
    page.evaluate(
        "() => document.getElementById('deleteProfileSection').classList.remove('hidden')"
    )
    page.click(Settings.DELETE_PROFILE_BTN)
    page.wait_for_selector(ConfirmModal.OPEN, timeout=DEFAULT_TIMEOUT_MS)
    page.fill(ConfirmModal.REQUIRE_INPUT, _SAMPLE)
    page.click(ConfirmModal.OK)

    expect(page.locator(ErrorModal.MODAL)).to_be_visible()
    # The dialog's detail is a read-only text box, so the message is its value.
    shown = page.locator(ErrorModal.TEXT)
    expect(shown).to_have_value(re.compile(f"{_SAMPLE} is a sample profile"))
    expect(shown).to_have_value(re.compile("HTTP 403"))
    expect(page.locator(UserPicker.SELECT)).to_have_value(_SAMPLE)
    assert _SAMPLE in picker.options()
    assert (ux_app.app.config["CONFIGS_DIR"] / f"{_SAMPLE}.config").exists()
    assert _SAMPLE in _candidate_usernames()


@pytest.mark.ux
def test_switching_profile_drops_the_other_profiles_application_handles(
    page: Page, live_server: str, profiles: None
) -> None:
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select(_ONE)
    page.evaluate(_SET_HANDLES)

    # The same profile again (what a Pipeline row does): still that profile's work.
    page.evaluate(_SELECT, _ONE)
    assert page.evaluate(_READ_HANDLES) == ["stale/context.json", 987654]

    # Another profile, the way a roster card or a Pipeline row selects one (the picker
    # itself is folded away once a profile is selected).
    page.evaluate(_SELECT, _TWO)
    expect(page.locator(UserPicker.SELECT)).to_have_value(_TWO)
    assert page.evaluate(_READ_HANDLES) == ["", None]


@pytest.mark.ux
def test_deleting_the_profile_drops_its_application_handles(
    page: Page, live_server: str, profiles: None
) -> None:
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select(_ONE)
    page.evaluate(_SET_HANDLES)
    # The selection above left the settle mark set. Take it off, so that the wait below can
    # only be met by the selection the delete itself makes (item 228).
    page.evaluate(
        "() => document.getElementById('userSelect').removeAttribute('data-user-select-ready')"
    )
    _delete_selected(page, _ONE)

    expect(page.locator(Settings.DRAWER)).to_be_hidden()
    page.wait_for_selector(UserPicker.SELECT_READY, state="attached", timeout=DEFAULT_TIMEOUT_MS)
    expect(page.locator(UserPicker.SELECT)).to_have_value("")
    assert page.evaluate(_READ_HANDLES) == ["", None]
