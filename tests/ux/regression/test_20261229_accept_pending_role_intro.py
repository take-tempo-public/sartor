"""Regression: a role intro waiting for review can be accepted on its role card
(item 259 point 1, run f1-followups).

A résumé import stores a role intro as `is_pending_review=1, source='imported'`, and
Compose offers only reviewed ones. The role card drew a pending intro like any other,
with Rename and Retire and no Accept, so it could never be used.

LLM-free: the rows are seeded as the import stores them; the real routes run.
"""

from __future__ import annotations

from types import ModuleType

import pytest
from playwright.sync_api import Locator, Page, Route, expect

from tests.ux.seeding import seed_application, seed_exp_with_bullets, seed_user
from ui_pages import BasePage, CorpusPage, UserPickerPage
from ui_pages.selectors import Corpus

_REVIEWED = "Reviewed framing."
_IMPORTED = "Imported framing."


def _seed_intros(experience_id: int) -> None:
    from db.models import ExperienceSummaryItem
    from db.session import get_session

    session = get_session()
    try:
        session.add_all(
            [
                ExperienceSummaryItem(
                    experience_id=experience_id,
                    text=_REVIEWED,
                    display_order=0,
                    is_active=1,
                    source="manual",
                ),
                ExperienceSummaryItem(
                    experience_id=experience_id,
                    text=_IMPORTED,
                    display_order=1,
                    is_active=1,
                    is_pending_review=1,
                    source="imported",
                ),
            ]
        )
        session.commit()
    finally:
        session.close()


def _intro_rows(experience_id: int) -> list[tuple[str, int]]:
    """What the database holds: (text, is_pending_review), in display order."""
    from db.models import ExperienceSummaryItem
    from db.session import get_session

    session = get_session()
    try:
        rows = (
            session.query(ExperienceSummaryItem)
            .filter_by(experience_id=experience_id)
            .order_by(ExperienceSummaryItem.display_order)
        )
        return [(row.text, row.is_pending_review) for row in rows]
    finally:
        session.close()


def _open_role_card(page: Page, live_server: str) -> Locator:
    """Open the first role card and return its intro rows, once both are drawn."""
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select("alice")
    CorpusPage(page, live_server).open().wait_for_cards().expand_card(0)
    rows = page.locator(f"{Corpus.EXP_SUMMARY_SECTION} .summary-variant-row")
    expect(rows).to_have_count(2)
    return rows


def _accept(row: Locator) -> Locator:
    return row.get_by_role("button", name="Accept", exact=True)


@pytest.mark.ux
@pytest.mark.slow
def test_accepting_an_imported_intro_makes_compose_offer_it(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    candidate_id = seed_user(ux_app, "alice")
    experience_id = seed_exp_with_bullets(candidate_id)
    _seed_intros(experience_id)
    application_id = seed_application(candidate_id)

    def offered() -> str:
        answer = page.request.get(f"{live_server}/api/applications/{application_id}/composition")
        assert answer.ok
        return answer.text()

    rows = _open_role_card(page, live_server)
    assert _REVIEWED in offered()
    assert _IMPORTED not in offered()

    # Only the pending intro is marked, and only it has the control.
    expect(rows.nth(1).locator(".corpus-row-flag.pending")).to_be_visible()
    expect(rows.nth(0).locator(".corpus-row-flag.pending")).to_have_count(0)
    expect(_accept(rows.nth(0))).to_have_count(0)

    _accept(rows.nth(1)).click()

    expect(rows.nth(1).locator(".corpus-row-flag.pending")).to_have_count(0)
    expect(_accept(rows.nth(1))).to_have_count(0)
    expect(rows.nth(1).locator("textarea")).to_have_value(_IMPORTED)
    assert _intro_rows(experience_id) == [(_REVIEWED, 0), (_IMPORTED, 0)]
    assert _IMPORTED in offered()

    rows = _open_role_card(page, live_server)
    expect(rows.locator(".corpus-row-flag.pending")).to_have_count(0)


@pytest.mark.ux
@pytest.mark.slow
def test_accept_takes_the_words_in_the_box(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    """Leaving the box saves its text in a request of its own. That one is held here, so
    Accept is seen to take the typed words itself and not whatever was stored."""
    experience_id = seed_exp_with_bullets(seed_user(ux_app, "alice"))
    _seed_intros(experience_id)
    rows = _open_role_card(page, live_server)

    held: list[Route] = []

    def _hold_text_only(route: Route) -> None:
        if "is_pending_review" in (route.request.post_data or ""):
            route.continue_()
        else:
            held.append(route)

    page.route("**/api/experience-summaries/*", _hold_text_only)
    rows.nth(1).locator("textarea").fill("Imported framing, corrected.")
    _accept(rows.nth(1)).click()

    expect(rows.nth(1).locator(".corpus-row-flag.pending")).to_have_count(0)
    expect(rows.nth(1).locator("textarea")).to_have_value("Imported framing, corrected.")
    assert len(held) == 1
    assert _intro_rows(experience_id)[1] == ("Imported framing, corrected.", 0)
    held[0].continue_()


@pytest.mark.ux
@pytest.mark.slow
def test_an_emptied_intro_is_not_accepted(page: Page, live_server: str, ux_app: ModuleType) -> None:
    experience_id = seed_exp_with_bullets(seed_user(ux_app, "alice"))
    _seed_intros(experience_id)
    rows = _open_role_card(page, live_server)

    rows.nth(1).locator("textarea").fill("")
    with page.expect_response(lambda r: r.request.method == "PUT") as answer:
        _accept(rows.nth(1)).dispatch_event("click")

    assert answer.value.status == 400
    expect(rows.nth(1).locator(".corpus-row-flag.pending")).to_be_visible()
    assert _intro_rows(experience_id)[1] == (_IMPORTED, 1)
