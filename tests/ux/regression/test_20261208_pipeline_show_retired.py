"""Regression: item 131 — a retired application can be found again and restored.

The Retire dialog says the application "is hidden unless you tick "Show retired"". Pipeline had
no such checkbox, so once the detail window closed nothing listed the application. This drives
the checkbox the dialog names: off by default, it reveals retired applications marked as such,
and opening one offers Restore.

Route coverage (the parameter, the `is_active` flag, the query count) lives in
tests/test_users_routes.py::TestCandidateRoster.
"""

from __future__ import annotations

from types import ModuleType

import pytest
from playwright.sync_api import Page, expect

from tests.ux.seeding import seed_application, seed_user
from ui_pages import BasePage, PipelinePage
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import Pipeline, PriorApps


@pytest.mark.ux
@pytest.mark.slow
def test_show_retired_reveals_a_retired_application_and_it_can_be_restored(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    alice_id = seed_user(ux_app, "alice")
    seed_application(alice_id, title="Staff Eng @ Acme", company="Acme", status="draft")
    gone_id = seed_application(
        alice_id, title="Senior SRE @ Globex", company="Globex", status="rejected"
    )

    BasePage(page, live_server).load()
    # Retire through the real route, as the dialog's Retire button does.
    retire = page.request.delete(f"{live_server}/api/applications/{gone_id}")
    assert retire.ok

    PipelinePage(page, live_server).open()
    rows = page.locator(Pipeline.ROW)
    retired = page.locator(Pipeline.ROW_RETIRED)

    # Default: the retired application is not listed, and the box is unticked.
    expect(rows).to_have_count(1, timeout=DEFAULT_TIMEOUT_MS)
    assert not page.locator(Pipeline.SHOW_RETIRED).is_checked()
    expect(page.locator(Pipeline.COUNT)).to_have_text("1 application")

    # Ticking "Show retired" lists it, marked, and the count says so.
    page.locator(Pipeline.SHOW_RETIRED).check()
    expect(rows).to_have_count(2, timeout=DEFAULT_TIMEOUT_MS)
    expect(retired).to_have_count(1)
    expect(retired).to_contain_text("Senior SRE @ Globex")
    expect(retired).to_contain_text("Retired")
    expect(page.locator(Pipeline.COUNT)).to_have_text("1 application, 1 retired")

    # Opening it offers Restore; restoring brings it back as a live application.
    retired.click()
    page.wait_for_selector(PriorApps.MODAL, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    page.locator(f"{PriorApps.MODAL} button", has_text="Restore").click()
    expect(retired).to_have_count(0, timeout=DEFAULT_TIMEOUT_MS)
    expect(rows).to_have_count(2)
    expect(page.locator(Pipeline.COUNT)).to_have_text("2 applications")
