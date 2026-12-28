"""Profiles made before the reserved names existed are flagged where profiles are listed.

Run d1-correctness, unit `profiles` (`docs/dev/diagnosis/run-d1-correctness/profiles.md`).
Creating `Example` or `Bundled`, in any letter case, has been refused since item 133. A
profile that already had such a name was listed like any other. It is now marked in the
picker and on its roster card, and a note under the picker says what the mark means.

The sample profile itself (`example`) carries no mark, and nothing is renamed: the option
keeps the stored name as its value, so selecting a marked profile works as before.
"""

from __future__ import annotations

from types import ModuleType

import pytest
from playwright.sync_api import Page, expect

from tests.ux.seeding import seed_user
from ui_pages import BasePage, UserPickerPage
from ui_pages.selectors import UserPicker

_MARK = "(reserved name)"


def _option_texts(page: Page) -> dict[str, str]:
    pairs = page.eval_on_selector_all(
        f"{UserPicker.SELECT} option", "els => els.map(e => [e.value, e.textContent])"
    )
    return {value: text for value, text in pairs if value}


@pytest.mark.ux
def test_an_old_profile_with_a_reserved_name_is_marked_and_still_works(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    # `TestUser` and `Bundled` differ from the reserved names only in letter case;
    # `example` is the sample itself; `Example2` only contains a reserved name.
    for user in ("Bundled", "TestUser", "example", "Example2"):
        seed_user(ux_app, user)
    configs = ux_app.app.config["CONFIGS_DIR"]
    before = {p.name: p.read_bytes() for p in configs.glob("*.config")}

    BasePage(page, live_server).load()
    note = page.locator(UserPicker.RESERVED_NOTE)
    expect(note).to_be_visible()
    expect(note).to_contain_text("Bundled, TestUser")

    texts = _option_texts(page)
    assert texts["Bundled"] == f"Bundled {_MARK}"
    assert texts["TestUser"] == f"TestUser {_MARK}"
    assert texts["example"] == "example"
    assert texts["Example2"] == "Example2"

    UserPickerPage(page, live_server).select("Bundled")
    expect(page.locator(UserPicker.SELECT)).to_have_value("Bundled")
    assert {p.name: p.read_bytes() for p in configs.glob("*.config")} == before


@pytest.mark.ux
def test_the_roster_card_carries_the_mark(page: Page, live_server: str, ux_app: ModuleType) -> None:
    # The roster shows from six profiles up.
    for user in ("Bundled", "ann", "ben", "cat", "dan", "eve"):
        seed_user(ux_app, user)
    BasePage(page, live_server).load()
    expect(page.locator(UserPicker.roster_card("Bundled"))).to_contain_text(_MARK)
    expect(page.locator(UserPicker.roster_card("ann"))).not_to_contain_text(_MARK)


@pytest.mark.ux
def test_no_note_without_such_a_profile(page: Page, live_server: str, ux_app: ModuleType) -> None:
    seed_user(ux_app, "ann")
    seed_user(ux_app, "example")
    BasePage(page, live_server).load()
    # The options arrive with the same call that decides on the note.
    page.wait_for_selector(f"{UserPicker.SELECT} option[value='ann']", state="attached")
    expect(page.locator(UserPicker.RESERVED_NOTE)).to_be_hidden()
    assert _option_texts(page) == {"ann": "ann", "example": "example"}
