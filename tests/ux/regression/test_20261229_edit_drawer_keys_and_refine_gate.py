"""Item 260, points 1 and 2: Refine asks about typed edits, and the Edit drawer takes the keyboard.

Point 1. On an application composed in Compose, Refine left for Compose without a word about
text typed in the Step 6 editor, though the drawer and the user docs say it asks. It now opens
the dialog Generate and the follow-up questions open: use the edits, discard them, or cancel.

Point 2. The drawer is marked `aria-modal`, but had no Escape, let Tab walk out into the page
behind it, and left focus nowhere when it closed.

Everything is driven as a person does it: a real run to Step 6 (the LLM entry points stubbed,
the routes not), the drawer opened with its own button, and the text typed with keys.
"""

from __future__ import annotations

import json
from types import ModuleType

import pytest
from playwright.sync_api import Page, expect

from tests.ux.seeding import seed_exp_with_bullets, seed_user
from tests.ux.stubs import install_llm_stubs
from ui_pages import (
    BasePage,
    UserPickerPage,
    WizardComposePage,
    WizardGeneratePage,
    WizardJobPage,
    WizardTemplatePage,
)
from ui_pages.base import DEFAULT_TIMEOUT_MS, LLM_TIMEOUT_MS
from ui_pages.selectors import EditGateModal, Help, Output, Wizard

_USER = "drawer_260"
_JD = "Senior Backend Engineer: Kubernetes latency at scale, Kafka, Postgres."
_NOTE = "Make the summary mention mentoring."
_TYPED = "ZEBRA-260 "

_DRAWER = "#editDrawer"
_OPENER = "#btnOpenEditDrawer"
_REFINE = "#btnRefinement"
_CLOSE = f"{_DRAWER} button[aria-label='Close editor']"
_ACTIVE_ID = "() => document.activeElement && document.activeElement.id"
_EDITOR_TEXT = "() => _readEditorText('resumePreview')"
_WATCHED = ("/api/save-edits", "/api/validate-refinement", "/draft-refinement")


@pytest.fixture
def step6(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One composed application, generated once, on Step 6."""
    import analyzer

    seed_exp_with_bullets(seed_user(ux_app, _USER))
    install_llm_stubs(ux_app, monkeypatch)
    # `install_llm_stubs` leaves this one out; the route looks it up at the call.
    monkeypatch.setattr(
        analyzer,
        "generate_cover_letter_against_resume",
        lambda *a, **k: {"cover_letter_content": "Dear team, a stubbed letter."},
    )
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select(_USER)
    WizardJobPage(page, live_server).open().analyze(_JD)
    WizardComposePage(page, live_server).open().continue_to_template()
    WizardTemplatePage(page, live_server).continue_to_generate()
    WizardGeneratePage(page, live_server).generate()


def _wait_focus(page: Page, element_id: str) -> None:
    page.wait_for_function(
        "(id) => document.activeElement && document.activeElement.id === id",
        arg=element_id,
        timeout=DEFAULT_TIMEOUT_MS,
    )


def _open_drawer(page: Page, opener: str = _OPENER, editor: str = "resumePreview") -> None:
    page.click(opener)
    expect(page.locator(_DRAWER)).to_be_visible(timeout=DEFAULT_TIMEOUT_MS)
    # The drawer moves focus to the editor on a timer; keys before that go elsewhere.
    _wait_focus(page, editor)


def _type_an_edit(page: Page) -> None:
    _open_drawer(page)
    page.keyboard.type(_TYPED)
    page.click(_CLOSE)
    expect(page.locator(_DRAWER)).to_be_hidden(timeout=DEFAULT_TIMEOUT_MS)
    assert _TYPED.strip() in page.evaluate(_EDITOR_TEXT)


def _watch(page: Page) -> list[tuple[str, str]]:
    sent: list[tuple[str, str]] = []
    page.on(
        "request",
        lambda r: sent.append((r.url, r.post_data or "")) if r.url.endswith(_WATCHED) else None,
    )
    return sent


def _paths(sent: list[tuple[str, str]]) -> list[str]:
    return [next(w for w in _WATCHED if url.endswith(w)) for url, _ in sent]


def _click_refine(page: Page, live_server: str) -> None:
    assert WizardGeneratePage(page, live_server).refine(_NOTE, delay=0)
    page.click(_REFINE)


# ---- Point 1: Refine on a composed application ------------------------------------------


@pytest.mark.ux
def test_refine_asks_about_typed_edits_and_cancel_sends_nothing(
    page: Page, live_server: str, step6: None
) -> None:
    assert page.evaluate("() => _composeApplicationId") is not None
    _type_an_edit(page)
    sent = _watch(page)
    _click_refine(page, live_server)
    expect(page.locator(EditGateModal.OPEN)).to_be_visible(timeout=DEFAULT_TIMEOUT_MS)

    page.click(EditGateModal.CANCEL)
    expect(page.locator(EditGateModal.MODAL)).to_be_hidden(timeout=DEFAULT_TIMEOUT_MS)
    assert page.evaluate(_ACTIVE_ID) == "btnRefinement"
    # Still on Step 6, with the note and the edit where they were.
    expect(page.locator(Wizard.REFINEMENT_INPUT)).to_have_value(_NOTE)
    expect(page.locator(_REFINE)).to_be_enabled()
    assert _TYPED.strip() in page.evaluate(_EDITOR_TEXT)
    assert _paths(sent) == []


@pytest.mark.ux
def test_refine_saves_the_typed_edits_when_told_to_use_them(
    page: Page, live_server: str, step6: None
) -> None:
    _type_an_edit(page)
    sent = _watch(page)
    _click_refine(page, live_server)
    page.click(EditGateModal.USE)
    page.wait_for_function(
        "(note) => _composeLoopbackNote === note", arg=_NOTE, timeout=LLM_TIMEOUT_MS
    )
    assert _paths(sent) == list(_WATCHED)
    assert _TYPED.strip() in json.loads(sent[0][1])["edited_resume"]


@pytest.mark.ux
def test_refine_drops_the_typed_edits_when_told_to_discard_them(
    page: Page, live_server: str, step6: None
) -> None:
    _type_an_edit(page)
    sent = _watch(page)
    _click_refine(page, live_server)
    page.click(EditGateModal.DISCARD)
    page.wait_for_function(
        "(note) => _composeLoopbackNote === note", arg=_NOTE, timeout=LLM_TIMEOUT_MS
    )
    assert _paths(sent) == list(_WATCHED[1:])
    assert _TYPED.strip() not in page.evaluate(_EDITOR_TEXT)


# ---- Point 2: the drawer and the keyboard ------------------------------------------------


@pytest.mark.ux
def test_escape_closes_the_drawer_keeps_the_text_and_returns_focus(
    page: Page, live_server: str, step6: None
) -> None:
    _open_drawer(page)
    page.keyboard.type(_TYPED)
    page.keyboard.press("Escape")
    expect(page.locator(_DRAWER)).to_be_hidden(timeout=DEFAULT_TIMEOUT_MS)
    assert page.evaluate(_ACTIVE_ID) == "btnOpenEditDrawer"
    assert _TYPED.strip() in page.evaluate(_EDITOR_TEXT)


@pytest.mark.ux
def test_escape_works_after_a_click_on_the_drawers_own_text(
    page: Page, live_server: str, step6: None
) -> None:
    """A click on the hint puts focus on the page body, outside the drawer."""
    _open_drawer(page)
    page.click("#editDrawerHint")
    page.keyboard.press("Escape")
    expect(page.locator(_DRAWER)).to_be_hidden(timeout=DEFAULT_TIMEOUT_MS)
    assert page.evaluate(_ACTIVE_ID) == "btnOpenEditDrawer"


@pytest.mark.ux
def test_escape_in_the_help_leaves_the_drawer_and_a_second_closes_it(
    page: Page, live_server: str, step6: None
) -> None:
    _open_drawer(page)
    page.click(Help.icon("editDrawer"))
    expect(page.locator(Help.MODAL)).to_be_visible(timeout=DEFAULT_TIMEOUT_MS)
    page.keyboard.press("Escape")
    expect(page.locator(Help.MODAL)).to_be_hidden(timeout=DEFAULT_TIMEOUT_MS)
    assert page.locator(_DRAWER).is_visible()
    page.keyboard.press("Escape")
    expect(page.locator(_DRAWER)).to_be_hidden(timeout=DEFAULT_TIMEOUT_MS)


@pytest.mark.ux
def test_tab_stays_inside_the_drawer_both_ways(page: Page, live_server: str, step6: None) -> None:
    _open_drawer(page)
    page.keyboard.press("Tab")
    assert page.evaluate(_ACTIVE_ID) == "help-icon-editDrawer"
    page.keyboard.press("Shift+Tab")
    assert page.evaluate(_ACTIVE_ID) == "resumePreview"
    # From the page body too, where a click on the hint leaves it.
    page.click("#editDrawerHint")
    page.keyboard.press("Tab")
    assert page.evaluate(
        "() => document.getElementById('editDrawer').contains(document.activeElement)"
    )


@pytest.mark.ux
def test_close_returns_focus_for_the_cover_letter_too(
    page: Page, live_server: str, step6: None
) -> None:
    page.click(Output.GENERATE_COVER)
    expect(page.locator(Output.OPEN_COVER_EDIT_DRAWER)).to_be_visible(timeout=LLM_TIMEOUT_MS)
    _open_drawer(page, Output.OPEN_COVER_EDIT_DRAWER, "coverLetterPreview")
    page.click(_CLOSE)
    expect(page.locator(_DRAWER)).to_be_hidden(timeout=DEFAULT_TIMEOUT_MS)
    assert page.evaluate(_ACTIVE_ID) == "btnOpenCoverEditDrawer"
