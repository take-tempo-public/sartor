"""Regression: the Settings drawer has a help bubble (item 138).

`_initHelp` (`static/app.js`) used to attach an (i) control only to a `.cb-panel`
block, and Settings is a drawer, so it had no help and no "Read more in the docs"
link. The drawer is itself a modal dialog, which is what these tests are about:

- the control is in the drawer's header and carries the same aria wiring as a
  panel's;
- the help opens ON TOP of the drawer and can be closed with the mouse (the
  shared `.cb-modal` sits below the drawer in stacking order; item 147 found
  the same for the confirm dialog, whose Cancel button could not be clicked);
- Escape closes the help and leaves the drawer open, and focus goes back to
  the control;
- the control is inside the drawer's Tab cycle;
- the link points at the Settings section of the user walkthrough.

That the link's slug and anchor exist is checked without a browser by
`tests/test_help_learn_more.py`.
"""

from __future__ import annotations

from types import ModuleType

import pytest
from playwright.sync_api import Page

from ui_pages import BasePage
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import Help, Settings

_ICON = Help.icon("settingsDrawer")
_EXPECTED = "https://sartor-docs.taketempo.com/docs/user-walkthrough/#settings"


def _open_settings(page: Page, live_server: str) -> None:
    BasePage(page, live_server).load()
    page.click(Settings.OPEN_PILL)
    page.wait_for_selector(Settings.DRAWER, state="visible", timeout=DEFAULT_TIMEOUT_MS)


@pytest.mark.ux
@pytest.mark.slow
def test_drawer_header_carries_the_help_control(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    _open_settings(page, live_server)
    icon = page.locator(f"{Settings.DRAWER} .settings-drawer-header {_ICON}")
    icon.wait_for(state="visible", timeout=DEFAULT_TIMEOUT_MS)
    assert (icon.text_content() or "").strip() == "i"
    assert icon.get_attribute("aria-label") == "Help: Settings"
    assert icon.get_attribute("aria-haspopup") == "dialog"
    assert icon.get_attribute("aria-controls") == "helpModal"
    assert icon.get_attribute("aria-expanded") == "false"


@pytest.mark.ux
@pytest.mark.slow
def test_help_opens_above_the_drawer_and_closes_by_mouse(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    _open_settings(page, live_server)
    page.click(_ICON)
    page.wait_for_selector(Help.MODAL, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    assert (page.locator(Help.MODAL_TITLE).text_content() or "").strip() == "Settings"
    assert (page.locator(Help.MODAL_BODY).text_content() or "").strip()
    assert page.locator(Help.MODAL_LEARN_MORE).get_attribute("href") == _EXPECTED
    assert page.locator(_ICON).get_attribute("aria-expanded") == "true"

    # What is under the pointer at the middle of "Got it"? Not a forced click and not
    # an actionability wait: the question is whether the drawer's backdrop covers it.
    hit = page.evaluate(
        """() => {
          const b = document.getElementById('btnCloseHelp').getBoundingClientRect();
          const el = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
          return el ? (el.id || el.className) : null;
        }"""
    )
    assert hit == "btnCloseHelp", f"the help's close button is covered by: {hit!r}"

    page.click(Help.CLOSE)
    page.wait_for_selector(Help.MODAL, state="hidden", timeout=DEFAULT_TIMEOUT_MS)
    assert page.locator(Settings.DRAWER).is_visible(), "closing the help closed the drawer"
    assert page.locator(_ICON).get_attribute("aria-expanded") == "false"


@pytest.mark.ux
@pytest.mark.slow
def test_escape_closes_the_help_and_keeps_the_drawer(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    _open_settings(page, live_server)
    page.click(_ICON)
    page.wait_for_selector(Help.MODAL, state="visible", timeout=DEFAULT_TIMEOUT_MS)

    page.keyboard.press("Escape")
    page.wait_for_selector(Help.MODAL, state="hidden", timeout=DEFAULT_TIMEOUT_MS)
    assert page.locator(Settings.DRAWER).is_visible(), "Escape in the help closed the drawer"
    active = page.evaluate("() => document.activeElement && document.activeElement.id")
    assert active == "help-icon-settingsDrawer"

    # The drawer's own Escape still works once the help is gone.
    page.keyboard.press("Escape")
    page.wait_for_selector(Settings.DRAWER, state="hidden", timeout=DEFAULT_TIMEOUT_MS)


@pytest.mark.ux
@pytest.mark.slow
def test_help_control_is_in_the_drawer_tab_cycle(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    """The drawer traps Tab between its first and last control. The help control comes
    first in the header, so Shift+Tab from it wraps to the drawer's last control and
    Tab from that one wraps back: the control is inside the trap, not outside it."""
    _open_settings(page, live_server)
    page.focus(_ICON)
    page.keyboard.press("Shift+Tab")
    after_back = page.evaluate(
        "() => !!document.activeElement.closest('#settingsDrawer')"
        " && document.activeElement.id !== 'help-icon-settingsDrawer'"
    )
    assert after_back, "Shift+Tab from the help control left the drawer or did not move"
    page.keyboard.press("Tab")
    active = page.evaluate("() => document.activeElement && document.activeElement.id")
    assert active == "help-icon-settingsDrawer"
