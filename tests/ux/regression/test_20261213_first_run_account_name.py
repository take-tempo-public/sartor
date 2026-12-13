"""Item 107: how a first-run profile can come to be named after an email address.

A TRACE, not a specification. The item records that the owner's account was named after the
email address on a first-run install and that the mechanism was never located. Reading the
code found one place a profile's name comes from: the new-profile form's username field, as
it stands when Create is clicked. These tests pin what that form does today:

* typed in order, the form names the profile from the full name (`test_20260707_first_run_flow`
  already pins this; one assertion here keeps the pair together);
* if the username field already holds an email address when the name is typed, which is what
  a browser's autofill does to a field marked `autocomplete="username"`, the name no longer
  reaches it, and the profile is created under the address with its `@` dropped.
  The page then selects that stored name (`fix/created-profile-selection`; before it,
  the page selected the name as typed and so selected nothing).

**What this does not show:** that an autofill is what happened on the owner's machine. Nothing
here can observe that. It shows the form allows it, with no keystroke in the username field.

When a naming step is built, the second test is the one to turn around.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import ModuleType

import pytest
from playwright.sync_api import Page

from ui_pages import BasePage, UserPickerPage
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import UserPicker

_NAME = "Pat Morgan"
_ADDRESS = "pat.morgan@example.com"
# What `secure_filename` leaves of the address: the `@` is dropped.
_NAMED_AFTER_ADDRESS = "pat.morganexample.com"

# An autofill sets the value and fires `input`, with no key pressed.
_AUTOFILL = """([id, value]) => {
  const el = document.getElementById(id);
  el.value = value;
  el.dispatchEvent(new Event('input', { bubbles: true }));
}"""


@pytest.fixture
def fresh(ux_app: ModuleType, tmp_path: Path) -> ModuleType:
    """No profile yet, and the templates folder pointed at a temp directory."""
    personas = tmp_path / "personas"
    personas.mkdir()
    ux_app.app.config["PERSONAS_DIR"] = personas
    return ux_app


def _open_form(page: Page, live_server: str) -> None:
    BasePage(page, live_server).load()
    page.click(UserPicker.NEW_USER_LINK)
    page.wait_for_selector(UserPicker.NEW_NAME, state="visible", timeout=DEFAULT_TIMEOUT_MS)


def _create_and_read_name(page: Page, live_server: str, expected: str) -> list[str]:
    page.click(UserPicker.CREATE_BUTTON)
    page.wait_for_function(
        "(name) => document.getElementById('userSelect').value === name",
        arg=expected,
        timeout=DEFAULT_TIMEOUT_MS,
    )
    return UserPickerPage(page, live_server).options()


@pytest.mark.ux
def test_the_form_marks_the_storage_key_as_a_login_username(
    page: Page, live_server: str, fresh: ModuleType
) -> None:
    _open_form(page, live_server)
    assert page.get_attribute(UserPicker.NEW_USERNAME, "autocomplete") == "username"
    assert page.get_attribute(UserPicker.NEW_NAME, "autocomplete") == "name"
    assert page.get_attribute(UserPicker.NEW_EMAIL, "autocomplete") == "email"


@pytest.mark.ux
def test_typed_in_order_the_profile_is_named_from_the_full_name(
    page: Page, live_server: str, fresh: ModuleType
) -> None:
    _open_form(page, live_server)
    page.fill(UserPicker.NEW_NAME, _NAME)
    page.fill(UserPicker.NEW_EMAIL, _ADDRESS)
    assert page.input_value(UserPicker.NEW_USERNAME) == "pat-morgan"

    assert "pat-morgan" in _create_and_read_name(page, live_server, "pat-morgan")
    assert (fresh.app.config["CONFIGS_DIR"] / "pat-morgan.config").exists()


@pytest.mark.ux
def test_an_autofilled_address_in_the_username_field_becomes_the_profile_name(
    page: Page, live_server: str, fresh: ModuleType
) -> None:
    """The gap. No key is pressed in the username field."""
    _open_form(page, live_server)
    # The browser fills every field it recognises, in one go.
    page.evaluate(_AUTOFILL, ["newUsername", _ADDRESS])
    page.evaluate(_AUTOFILL, ["newName", _NAME])
    page.evaluate(_AUTOFILL, ["newEmail", _ADDRESS])
    # The name did not reach the username field: the address is still there.
    assert page.input_value(UserPicker.NEW_USERNAME) == _ADDRESS
    # Typing the name by hand afterwards does not reach it either.
    page.fill(UserPicker.NEW_NAME, _NAME)
    assert page.input_value(UserPicker.NEW_USERNAME) == _ADDRESS

    page.click(UserPicker.CREATE_BUTTON)
    # The form closes, which is what the page does after a create that succeeded.
    page.wait_for_selector(UserPicker.NEW_USER_FORM, state="hidden", timeout=DEFAULT_TIMEOUT_MS)
    page.wait_for_function(
        "(name) => [...document.getElementById('userSelect').options].some(o => o.value === name)",
        arg=_NAMED_AFTER_ADDRESS,
        timeout=DEFAULT_TIMEOUT_MS,
    )

    # The profile exists under the address, and the real name is in its settings all the
    # same, as the owner reported.
    options = UserPickerPage(page, live_server).options()
    assert _NAMED_AFTER_ADDRESS in options
    assert "pat-morgan" not in options
    config = fresh.app.config["CONFIGS_DIR"] / f"{_NAMED_AFTER_ADDRESS}.config"
    assert json.loads(config.read_text(encoding="utf-8"))["name"] == _NAME

    # The page selects the name the server stored, not the name as typed. Before
    # `fix/created-profile-selection` it selected the typed address, which matched no
    # option, so nothing was selected (`createUser`, `static/app.js`).
    page.wait_for_function(
        "(name) => document.getElementById('userSelect').value === name",
        arg=_NAMED_AFTER_ADDRESS,
        timeout=DEFAULT_TIMEOUT_MS,
    )
    assert page.input_value(UserPicker.SELECT) == _NAMED_AFTER_ADDRESS
    assert page.evaluate("() => currentUser") == _NAMED_AFTER_ADDRESS
