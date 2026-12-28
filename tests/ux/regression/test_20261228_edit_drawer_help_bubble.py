"""Regression: the "Edit before downloading" drawer has a help bubble (item 241).

Item 138 gave the Settings drawer its (i); the Edit drawer has the same markup and had no
registry entry, so `_initHelp` skipped it. The four checks follow
`test_20261213_settings_help_bubble.py`. One differs: this drawer has no Tab trap of its own
and no Escape handler, so what is checked is that Tab goes from the help control to Close,
and that Escape in the help leaves the drawer open.

The drawer is opened by the call its two Step 6 buttons make. No run is needed for the header.
"""

from __future__ import annotations

from types import ModuleType

import pytest
from playwright.sync_api import Page

from ui_pages import BasePage
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import Help

_DRAWER = "#editDrawer"
_ICON = Help.icon("editDrawer")
_EXPECTED = "https://sartor-docs.taketempo.com/docs/user-walkthrough/#step-6--download"
_ACTIVE_ID = "() => document.activeElement && document.activeElement.id"


def _open_drawer(page: Page, live_server: str, target: str = "resume") -> None:
    BasePage(page, live_server).load()
    page.evaluate("(target) => openEditDrawer(target)", target)
    page.wait_for_selector(_DRAWER, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    # The drawer moves focus to the editor on a timer; a click before it would lose focus to it.
    editor = "resumePreview" if target == "resume" else "coverLetterPreview"
    page.wait_for_function(
        "(id) => document.activeElement && document.activeElement.id === id",
        arg=editor,
        timeout=DEFAULT_TIMEOUT_MS,
    )


@pytest.mark.ux
@pytest.mark.slow
@pytest.mark.parametrize("target", ["resume", "cover"])
def test_drawer_header_carries_the_help_control(
    page: Page, live_server: str, ux_app: ModuleType, target: str
) -> None:
    """One drawer serves both documents, so the control is there for each."""
    _open_drawer(page, live_server, target)
    icon = page.locator(f"{_DRAWER} .settings-drawer-header {_ICON}")
    icon.wait_for(state="visible", timeout=DEFAULT_TIMEOUT_MS)
    assert (icon.text_content() or "").strip() == "i"
    assert icon.get_attribute("aria-label") == "Help: Edit before downloading"
    assert icon.get_attribute("aria-haspopup") == "dialog"
    assert icon.get_attribute("aria-controls") == "helpModal"
    assert icon.get_attribute("aria-expanded") == "false"


@pytest.mark.ux
@pytest.mark.slow
def test_help_opens_above_the_drawer_and_closes_by_mouse(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    _open_drawer(page, live_server)
    page.click(_ICON)
    page.wait_for_selector(Help.MODAL, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    title = (page.locator(Help.MODAL_TITLE).text_content() or "").strip()
    assert title == "Edit before downloading"
    assert (page.locator(Help.MODAL_BODY).text_content() or "").strip()
    assert page.locator(Help.MODAL_LEARN_MORE).get_attribute("href") == _EXPECTED
    assert page.locator(_ICON).get_attribute("aria-expanded") == "true"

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
    assert page.locator(_DRAWER).is_visible(), "closing the help closed the drawer"
    assert page.locator(_ICON).get_attribute("aria-expanded") == "false"


@pytest.mark.ux
@pytest.mark.slow
def test_escape_closes_the_help_and_keeps_the_drawer(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    _open_drawer(page, live_server)
    page.click(_ICON)
    page.wait_for_selector(Help.MODAL, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    page.keyboard.press("Escape")
    page.wait_for_selector(Help.MODAL, state="hidden", timeout=DEFAULT_TIMEOUT_MS)
    assert page.locator(_DRAWER).is_visible(), "Escape in the help closed the drawer"
    assert page.evaluate(_ACTIVE_ID) == "help-icon-editDrawer"


@pytest.mark.ux
@pytest.mark.slow
def test_tab_goes_from_the_help_control_to_close(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    _open_drawer(page, live_server)
    page.focus(_ICON)
    page.keyboard.press("Tab")
    label = page.evaluate("() => document.activeElement.getAttribute('aria-label')")
    assert label == "Close editor"
    page.keyboard.press("Shift+Tab")
    assert page.evaluate(_ACTIVE_ID) == "help-icon-editDrawer"
