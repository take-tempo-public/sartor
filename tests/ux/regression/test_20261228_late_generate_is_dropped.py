"""Item 258, point 2: a generate that answers after its run ended must not open on the page.

A generate takes up to a minute. If the person selects another profile, starts a new
tailoring run or goes home in that time, the answer used to land anyway: Step 6 opened with
the old run's document under whatever was selected by then.

The request is held in the browser, the run is ended, and only then is the request let go,
so the order is fixed and nothing races. The LLM entry points are stubbed; the routes are
not. The document itself is never lost: the server saved it with its application, and two
tests open it again from there. Two controls hold the other side: when the run did not
change, the answer still lands.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from types import ModuleType

import pytest
from playwright.sync_api import Page, Route, expect

from tests.ux.seeding import seed_exp_with_bullets, seed_user
from tests.ux.stubs import install_llm_stubs
from ui_pages import (
    BasePage,
    PriorAppsPage,
    UserPickerPage,
    WizardComposePage,
    WizardJobPage,
    WizardTemplatePage,
)
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import Header, UserPicker, Wizard

_ONE = "late_one_258"
_TWO = "late_two_258"
_JD = "Senior Backend Engineer: Kubernetes latency at scale, Kafka, Postgres."
_SELECT = "(name) => { document.getElementById('userSelect').value = name; return onUserSelect(); }"
# A bullet seed_exp_with_bullets writes: an approved composition is built from the corpus.
_IN_THE_DOCUMENT = "Reduced Kubernetes latency 40%"

_READ_RUN = """() => ({
  context: lastContextPath,
  application: _composeApplicationId,
  resume: lastResumePath,
  iteration: currentIteration,
  generated: lastGeneratedResume,
  step: _wizardStep,
})"""
_NO_RUN = {
    "context": "",
    "application": None,
    "resume": "",
    "iteration": 0,
    "generated": "",
    "step": 1,
}


@pytest.fixture
def held(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> tuple[int, Route]:
    """Profile one's application with its generate sent and held; returns both."""
    for user in (_ONE, _TWO):
        seed_exp_with_bullets(seed_user(ux_app, user))
    install_llm_stubs(ux_app, monkeypatch)
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select(_ONE)
    WizardJobPage(page, live_server).open().analyze(_JD)
    WizardComposePage(page, live_server).open().continue_to_template()
    WizardTemplatePage(page, live_server).continue_to_generate()
    application_id = page.evaluate("() => _composeApplicationId")
    assert isinstance(application_id, int)

    routes: list[Route] = []
    page.route("**/api/generate/stream", lambda route: routes.append(route))
    page.click(Wizard.GENERATE_BUTTON)
    deadline = time.monotonic() + DEFAULT_TIMEOUT_MS / 1000
    while not routes and time.monotonic() < deadline:
        page.wait_for_timeout(20)
    assert routes, "the generate was never sent"
    return application_id, routes[0]


def _let_go(page: Page, answer: Callable[[], None]) -> None:
    """Answer the held request and wait until the page has finished with it.

    The generate re-enables its own button last, whichever way it went.
    """
    expect(page.locator(Wizard.GENERATE_BUTTON)).to_be_disabled()
    answer()
    expect(page.locator(Wizard.GENERATE_BUTTON)).to_be_enabled(timeout=DEFAULT_TIMEOUT_MS)


def _select(page: Page, name: str) -> None:
    page.evaluate(_SELECT, name)
    page.wait_for_selector(UserPicker.SELECT_READY, state="attached")


def _assert_nothing_landed(page: Page, step: int = 1) -> None:
    assert page.evaluate(_READ_RUN) == {**_NO_RUN, "step": step}
    expect(page.locator(Wizard.OUTPUT_PREVIEW_BLOCK)).to_be_hidden()
    expect(page.locator("#statusPill .cb-status-text")).to_have_text("Ready")
    expect(page.locator("#_busyBanner.show")).to_have_count(0)


def _assert_document_open(page: Page) -> None:
    expect(page.locator(Wizard.OUTPUT_PREVIEW_BLOCK)).to_be_visible(timeout=DEFAULT_TIMEOUT_MS)
    state = page.evaluate(_READ_RUN)
    assert state["step"] == 6
    assert _IN_THE_DOCUMENT in state["generated"]


@pytest.mark.ux
def test_a_late_generate_does_not_open_under_another_profile(
    page: Page, live_server: str, held: tuple[int, Route]
) -> None:
    application_id, route = held
    _select(page, _TWO)
    _let_go(page, route.continue_)
    _assert_nothing_landed(page)

    # Dropped from the page, not lost: it is with the application it was made for.
    _select(page, _ONE)
    PriorAppsPage(page, live_server).resume_application(application_id)
    _assert_document_open(page)


@pytest.mark.ux
def test_a_late_generate_does_not_open_in_a_new_run(
    page: Page, live_server: str, held: tuple[int, Route]
) -> None:
    application_id, route = held
    page.click(Wizard.NEW_TAILORING_BUTTON)
    _let_go(page, route.continue_)
    _assert_nothing_landed(page)

    PriorAppsPage(page, live_server).resume_application(application_id)
    _assert_document_open(page)


@pytest.mark.ux
def test_a_late_generate_does_not_open_after_going_home(
    page: Page, held: tuple[int, Route]
) -> None:
    """No profile is selected, and nothing else writes the status, so the drop must."""
    _, route = held
    page.click(Header.WORDMARK)
    expect(page.locator(UserPicker.SELECT)).to_have_value("")
    _let_go(page, route.continue_)
    # Going home hides the wizard and leaves its step where it was; selecting a profile resets it.
    _assert_nothing_landed(page, step=5)


@pytest.mark.ux
def test_a_late_failure_is_not_shown_to_another_profile(
    page: Page, held: tuple[int, Route]
) -> None:
    _, route = held
    _select(page, _TWO)
    _let_go(page, lambda: route.fulfill(status=400, json={"error": "FAILED-258"}))
    expect(page.locator("#errorModal")).to_be_hidden()
    _assert_nothing_landed(page)


@pytest.mark.ux
def test_a_lost_connection_is_not_shown_to_another_profile(
    page: Page, held: tuple[int, Route]
) -> None:
    """The request throws instead of answering, which is a separate way out of the wait."""
    _, route = held
    _select(page, _TWO)
    _let_go(page, route.abort)
    expect(page.locator("#errorModal")).to_be_hidden()
    _assert_nothing_landed(page)


@pytest.mark.ux
def test_a_slow_generate_still_lands_when_the_person_waits(
    page: Page, held: tuple[int, Route]
) -> None:
    application_id, route = held
    _let_go(page, route.continue_)
    _assert_document_open(page)
    assert page.evaluate("() => _composeApplicationId") == application_id


@pytest.mark.ux
def test_a_slow_generate_still_lands_after_the_same_profile_is_selected_again(
    page: Page, held: tuple[int, Route]
) -> None:
    """What the profile's own Pipeline row does. The run is still on the page."""
    application_id, route = held
    _select(page, _ONE)
    _let_go(page, route.continue_)
    _assert_document_open(page)
    assert page.evaluate("() => _composeApplicationId") == application_id
