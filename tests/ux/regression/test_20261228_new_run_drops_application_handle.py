"""Item 228: a new tailoring run must not ask about the application the last run made.

``startNewTailoring()`` cleared ``lastContextPath`` and kept ``_composeApplicationId``. Every
step past the first is locked until the next analysis, so the rail cannot use the stale id.
Two paths outside the rail could, and each is driven here after a real analysis (the LLM entry
points are stubbed, the routes are not):

* **Selecting the same profile again**, as its roster card does, reloads the template picker,
  whose preview was requested for the old application.
* **A hand-off to Compose already in flight.** "Skip to Compose" saves its answers first and
  then asks for recommendations. A new run started in between left the old id for that second
  request.
"""

from __future__ import annotations

import re
import time
from types import ModuleType

import pytest
from playwright.sync_api import Page, Request, Route

from tests.ux.seeding import seed_exp_with_bullets, seed_user
from tests.ux.stubs import install_llm_stubs
from ui_pages import BasePage, UserPickerPage, WizardJobPage
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import Wizard

_USER = "newrun_228"
_JD = "Senior Backend Engineer: Kubernetes latency at scale, Kafka, Postgres."
_READ_HANDLES = "() => [lastContextPath, _composeApplicationId]"
_SELECT = "(name) => { document.getElementById('userSelect').value = name; return onUserSelect(); }"


def _analyzed(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> int:
    """Select the profile, run a real analysis, and return the application it made."""
    seed_exp_with_bullets(seed_user(ux_app, _USER))
    install_llm_stubs(ux_app, monkeypatch)
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select(_USER)
    WizardJobPage(page, live_server).open().analyze(_JD)
    page.wait_for_selector(Wizard.SKIP_TO_COMPOSE, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    context_path, application_id = page.evaluate(_READ_HANDLES)
    assert context_path
    assert isinstance(application_id, int)
    return application_id


@pytest.mark.ux
def test_selecting_the_profile_again_previews_no_previous_application(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    application_id = _analyzed(page, live_server, ux_app, monkeypatch)
    page.click(Wizard.NEW_TAILORING_BUTTON)

    with page.expect_request(re.compile(r"/preview(\?|$)"), timeout=DEFAULT_TIMEOUT_MS) as asked:
        page.evaluate(_SELECT, _USER)

    assert f"/api/applications/{application_id}/" not in asked.value.url
    assert f"/api/users/{_USER}/preview" in asked.value.url
    assert page.evaluate(_READ_HANDLES) == ["", None]


@pytest.mark.ux
def test_a_hand_off_in_flight_asks_nothing_of_the_previous_application(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    application_id = _analyzed(page, live_server, ux_app, monkeypatch)
    held: list[Route] = []
    page.route("**/api/answer-clarifications", lambda route: held.append(route))
    page.click(Wizard.SKIP_TO_COMPOSE)
    deadline = time.monotonic() + DEFAULT_TIMEOUT_MS / 1000
    while not held and time.monotonic() < deadline:
        page.wait_for_timeout(20)
    assert held, "the hand-off never sent its answers"

    page.click(Wizard.NEW_TAILORING_BUTTON)
    asked: list[str] = []

    def _on_request(request: Request) -> None:
        if f"/api/applications/{application_id}/" in request.url:
            asked.append(f"{request.method} {request.url.split('/api/')[1]}")

    page.on("request", _on_request)
    held[0].continue_()
    # The hand-off clears its own busy banner last, whichever way it went.
    page.wait_for_selector("#_busyBanner:not(.show)", state="attached", timeout=DEFAULT_TIMEOUT_MS)

    assert asked == []
    page.wait_for_selector(
        f"{Wizard.step_button(1)}.active", state="attached", timeout=DEFAULT_TIMEOUT_MS
    )
