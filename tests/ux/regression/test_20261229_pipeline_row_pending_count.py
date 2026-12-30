"""Regression: item 72 — a Pipeline row says how many AI proposals still wait for review.

The Applications panel had an "N to review" badge on each card. Pipeline replaced the panel
without one, and nothing else in the page read the count. The badge is back on the row, only when
something waits, and it follows the review: accepting the proposals in the corpus clears it.

Route coverage (every run counted, decided proposals left out, the query count) lives in
tests/test_users_routes.py::TestCandidateRoster.
"""

from __future__ import annotations

from types import ModuleType

import pytest
from playwright.sync_api import Page, expect

from tests.ux.seeding import seed_application, seed_exp_with_bullets, seed_run, seed_user
from ui_pages import BasePage, PipelinePage
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import Pipeline


def _seed_pending_bullets(run_id: int, experience_id: int, count: int) -> list[int]:
    """Add `count` AI-proposed bullets to the corpus, each waiting for review on `run_id`."""
    from db.models import Bullet, ProposalReview
    from db.session import get_session

    s = get_session()
    try:
        ids = []
        for i in range(count):
            text = f"Proposed bullet {i}"
            bullet = Bullet(
                experience_id=experience_id,
                text=text,
                display_order=10 + i,
                is_active=1,
                is_pending_review=1,
                source="llm_proposed",
                has_outcome=0,
            )
            s.add(bullet)
            s.flush()
            s.add(
                ProposalReview(application_run_id=run_id, bullet_id=bullet.id, original_text=text)
            )
            ids.append(bullet.id)
        s.commit()
        return ids
    finally:
        s.close()


@pytest.mark.ux
@pytest.mark.slow
def test_a_row_shows_its_pending_count_until_the_proposals_are_reviewed(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    alice_id = seed_user(ux_app, "alice")
    experience_id = seed_exp_with_bullets(alice_id)
    waiting = seed_application(alice_id, title="Staff Eng @ Acme", company="Acme")
    seed_application(alice_id, title="Senior SRE @ Globex", company="Globex", jd_text="Other JD.")
    first, second = _seed_pending_bullets(seed_run(waiting), experience_id, 2)

    BasePage(page, live_server).load()
    PipelinePage(page, live_server).open()
    rows = page.locator(Pipeline.ROW)
    badges = page.locator(Pipeline.ROW_PENDING)
    expect(rows).to_have_count(2, timeout=DEFAULT_TIMEOUT_MS)

    # One badge, on the application that has something waiting; none on the other.
    expect(badges).to_have_count(1)
    expect(rows.filter(has_text="Staff Eng @ Acme").locator(Pipeline.ROW_PENDING)).to_have_text(
        "2 to review"
    )

    # Accept through the corpus's own route, as its Accept button does, then Refresh.
    refresh = page.locator(Pipeline.PANEL).get_by_role("button", name="Refresh", exact=True)
    assert page.request.post(f"{live_server}/api/bullets/{first}/accept").ok
    refresh.click()
    expect(badges).to_have_text("1 to review", timeout=DEFAULT_TIMEOUT_MS)

    assert page.request.post(f"{live_server}/api/bullets/{second}/accept").ok
    refresh.click()
    expect(badges).to_have_count(0, timeout=DEFAULT_TIMEOUT_MS)
    expect(rows).to_have_count(2, timeout=DEFAULT_TIMEOUT_MS)
