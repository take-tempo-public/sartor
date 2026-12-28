"""Item 74: each action that changes an application reloads the Pipeline board once.

``refreshPipeline()`` asks for the whole roster (``GET /api/candidates/roster``), every
candidate's applications, on seven triggers. The owner accepted that reload as it is. What was
accepted is one request for each action, so that is what is pinned here: an action that stops
reloading the board leaves it stale, and one that reloads it twice doubles a cost that grows with
the roster.

The seven triggers: an analysis that finishes, a generate that finishes, Step 6's "Mark
submitted", and in the application's detail window a status button, Retire, Restore and a saved
title or company. All are driven through the page; only the LLM entry points are stubbed.

**Limit.** "Not more" is read ``_SETTLE_MS`` after the reload's answer. A second request sent
later than that would be missed.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from types import ModuleType

import pytest
from playwright.sync_api import Page, Request, Response

from tests.ux.seeding import seed_application, seed_exp_with_bullets, seed_user
from tests.ux.stubs import install_llm_stubs
from ui_pages import (
    BasePage,
    PipelinePage,
    UserPickerPage,
    WizardComposePage,
    WizardGeneratePage,
    WizardJobPage,
    WizardOutputPage,
    WizardTemplatePage,
)
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import ConfirmModal, PriorApps

_JD = "Senior Backend Engineer: Kubernetes latency at scale, Kafka, Postgres."
_ROSTER = "/api/candidates/roster"
_SETTLE_MS = 400


@contextmanager
def _reloads_the_roster_once(page: Page, action: str) -> Iterator[None]:
    """Run the block, wait for the roster's answer, and require exactly one request for it."""
    asked: list[str] = []

    def _on_request(request: Request) -> None:
        if _ROSTER in request.url:
            asked.append(request.url.split("/api/")[1])

    def _is_roster(response: Response) -> bool:
        return _ROSTER in response.url

    page.on("request", _on_request)
    try:
        with page.expect_response(_is_roster, timeout=DEFAULT_TIMEOUT_MS * 2):
            yield
        page.wait_for_timeout(_SETTLE_MS)
    finally:
        page.remove_listener("request", _on_request)
    assert asked == ["candidates/roster"], f"{action}: {len(asked)} roster requests"


@pytest.mark.ux
@pytest.mark.slow
def test_each_wizard_step_that_changes_the_application_reloads_the_roster_once(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    seed_exp_with_bullets(seed_user(ux_app, "alice"))
    install_llm_stubs(ux_app, monkeypatch)
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select("alice")
    job = WizardJobPage(page, live_server).open()

    with _reloads_the_roster_once(page, "analyze"):
        job.analyze(_JD)

    WizardComposePage(page, live_server).open().continue_to_template()
    template = WizardTemplatePage(page, live_server)
    template.wait_live_preview()
    template.continue_to_generate()
    with _reloads_the_roster_once(page, "generate"):
        WizardGeneratePage(page, live_server).generate()

    # A download is what shows "Mark submitted".
    output = WizardOutputPage(page, live_server).wait_loaded()
    with page.expect_download(timeout=DEFAULT_TIMEOUT_MS * 4):
        output.download_resume_button().click()
    with _reloads_the_roster_once(page, "Mark submitted in Step 6"):
        page.click("#btnMarkSubmitted")


@pytest.mark.ux
@pytest.mark.slow
def test_each_change_in_the_detail_window_reloads_the_roster_once(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    alice_id = seed_user(ux_app, "alice")
    seed_application(alice_id, title="Staff Eng @ Acme", company="Acme", status="draft")
    BasePage(page, live_server).load()
    PipelinePage(page, live_server).open().click_row("Staff Eng @ Acme")
    page.wait_for_selector(PriorApps.MODAL, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    # Opening the row also selects its candidate; let that finish before counting.
    page.wait_for_load_state("networkidle")
    modal = page.locator(PriorApps.MODAL)

    def _button(label: str) -> None:
        modal.get_by_role("button", name=label, exact=True).click(timeout=DEFAULT_TIMEOUT_MS)

    title = page.locator(PriorApps.TITLE_INPUT)
    with _reloads_the_roster_once(page, "title saved"):
        title.fill("Principal Eng @ Acme")
        title.blur()

    company = page.locator(PriorApps.COMPANY_INPUT)
    with _reloads_the_roster_once(page, "company saved"):
        company.fill("Acme Logistics")
        company.blur()

    with _reloads_the_roster_once(page, "status button"):
        _button("Mark submitted")

    with _reloads_the_roster_once(page, "Retire"):
        _button("Retire")
        page.wait_for_selector(ConfirmModal.OPEN, state="visible", timeout=DEFAULT_TIMEOUT_MS)
        page.click(ConfirmModal.OK)

    with _reloads_the_roster_once(page, "Restore"):
        _button("Restore")
