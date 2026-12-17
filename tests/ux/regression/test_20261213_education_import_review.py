"""Regression: education entries a résumé import stored wait for review in the Career
corpus tab (item 105, `feat/education-import-review`).

LLM-free: the rows are seeded as the import stores them (`is_pending_review=1`,
`source='imported'`); the real list, update and delete routes run. What the import itself
stores is covered without a browser by `tests/test_education_import_trace.py`.

- a pending entry is listed under the accepted ones with Accept and Reject, and without
  the reorder, Edit and Retire controls of an accepted row;
- Accept moves it into the accepted rows and it stays there after a reload;
- Reject removes it and it stays gone after a reload.
"""

from __future__ import annotations

import json
from types import ModuleType

import pytest
from playwright.sync_api import FilePayload, Page, Route, expect

from tests.ux.seeding import seed_user
from ui_pages import BasePage, CorpusPage, UserPickerPage
from ui_pages.selectors import Corpus

_ACCEPTED_ROW = f"{Corpus.EDUCATION_ROW}:not(.education-pending-row)"


def _seed_education(candidate_id: int) -> None:
    from db.models import Education
    from db.session import get_session

    session = get_session()
    try:
        session.add_all(
            [
                Education(
                    candidate_id=candidate_id,
                    institution="Typed University",
                    degree="B.S.",
                    display_order=0,
                ),
                Education(
                    candidate_id=candidate_id,
                    institution="Imported Institute",
                    degree="M.S.",
                    field="Statistics",
                    end_date="2019",
                    display_order=1,
                    is_pending_review=1,
                    source="imported",
                ),
                Education(
                    candidate_id=candidate_id,
                    institution="Second Import College",
                    display_order=2,
                    is_pending_review=1,
                    source="imported",
                ),
            ]
        )
        session.commit()
    finally:
        session.close()


def _open_corpus(page: Page, live_server: str) -> None:
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select("alice")
    CorpusPage(page, live_server).open()
    expect(page.locator(Corpus.EDUCATION_SECTION)).to_be_visible()


@pytest.mark.ux
@pytest.mark.slow
def test_pending_education_is_listed_for_review(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    _seed_education(seed_user(ux_app, "alice"))
    _open_corpus(page, live_server)

    expect(page.locator(_ACCEPTED_ROW)).to_have_count(1)
    pending = page.locator(Corpus.EDUCATION_PENDING_ROW)
    expect(pending).to_have_count(2)
    expect(page.locator(Corpus.EDUCATION_PENDING_LABEL)).to_contain_text("2 from your résumé")

    first = pending.nth(0)
    expect(first).to_contain_text("M.S., Imported Institute")
    expect(first).to_contain_text("Statistics")
    expect(first.locator(Corpus.EDUCATION_ACCEPT)).to_be_visible()
    expect(first.locator(Corpus.EDUCATION_REJECT)).to_be_visible()
    # A pending row has only the two review controls.
    expect(first.locator("button")).to_have_count(2)
    expect(first.locator(".reorder-btn")).to_have_count(0)


@pytest.mark.ux
@pytest.mark.slow
def test_accept_moves_the_entry_into_the_accepted_rows(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    _seed_education(seed_user(ux_app, "alice"))
    _open_corpus(page, live_server)

    page.locator(Corpus.EDUCATION_PENDING_ROW).nth(0).locator(Corpus.EDUCATION_ACCEPT).click()

    expect(page.locator(Corpus.EDUCATION_PENDING_ROW)).to_have_count(1)
    expect(page.locator(_ACCEPTED_ROW)).to_have_count(2)
    expect(page.locator(_ACCEPTED_ROW).nth(1)).to_contain_text("Imported Institute")
    expect(page.locator(Corpus.EDUCATION_PENDING_LABEL)).to_contain_text("1 from your résumé")

    _open_corpus(page, live_server)
    expect(page.locator(_ACCEPTED_ROW)).to_have_count(2)
    expect(page.locator(Corpus.EDUCATION_PENDING_ROW)).to_have_count(1)


@pytest.mark.ux
@pytest.mark.slow
def test_reorder_never_swaps_an_accepted_row_with_the_review_section(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    """Found by review: the down button's disabled state is set at render and not after a
    swap, so a second click on the row that has become last reached the "to review" label
    (a sibling in the same list) and swapped with it."""
    candidate_id = seed_user(ux_app, "alice")
    _seed_education(candidate_id)
    from db.models import Education
    from db.session import get_session

    session = get_session()
    try:
        session.add(
            Education(candidate_id=candidate_id, institution="Second Typed School", display_order=1)
        )
        session.commit()
    finally:
        session.close()
    _open_corpus(page, live_server)

    accepted = page.locator(_ACCEPTED_ROW)
    expect(accepted).to_have_count(2)
    first = accepted.nth(0)
    expect(first).to_contain_text("Typed University")
    with page.expect_response(lambda r: "/api/education/" in r.url and r.request.method == "PUT"):
        first.get_by_title("Move down").click()
    expect(accepted.nth(1)).to_contain_text("Typed University")

    # The same row again: it is last among the accepted rows now. Its button was rendered
    # enabled, so the click goes through to the handler, which must do nothing.
    bad: list[str] = []
    page.on("response", lambda r: bad.append(r.url) if r.status >= 400 else None)
    accepted.nth(1).get_by_title("Move down").click()
    page.wait_for_timeout(400)

    assert not bad, f"a reorder request failed: {bad}"
    order = page.evaluate(
        """() => Array.from(document.getElementById('educationEditorList').children).map(
             el => el.classList.contains('education-pending-label') ? 'label'
               : el.classList.contains('education-pending-row') ? 'pending' : 'accepted')"""
    )
    assert order == ["accepted", "accepted", "label", "pending", "pending"]


@pytest.mark.ux
@pytest.mark.slow
def test_an_upload_with_no_roles_still_shows_the_education_it_stored(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    """Found by review: when an upload finds no role the page returned early, before the
    corpus refresh, and said nothing about the education entries the same upload stored.
    The upload's answer is supplied here (no model call); the rows it reports are seeded."""
    candidate_id = seed_user(ux_app, "alice")
    _open_corpus(page, live_server)
    expect(page.locator(Corpus.EDUCATION_PENDING_ROW)).to_have_count(0)

    def _answer(route: Route) -> None:
        _seed_education(candidate_id)
        route.fulfill(
            status=201,
            content_type="application/json",
            body=json.dumps(
                {
                    "filename": "resume.md",
                    "experiences_created": 0,
                    "experiences_merged": 0,
                    "bullets_created": 0,
                    "alternate_titles_created": 0,
                    "skills_created": 0,
                    "education_created": 0,
                    "education_pending": 2,
                    "experiences_dropped": 0,
                    "dropped_experiences": [],
                    "experiences_needing_month": 0,
                    "month_needed_experiences": [],
                    "errors": [],
                }
            ),
        )

    page.route("**/corpus/ingest-resume", _answer)
    upload: FilePayload = {
        "name": "resume.md",
        "mimeType": "text/markdown",
        "buffer": b"# Someone\n",
    }
    page.set_input_files("#corpusIngestFile", files=[upload])

    expect(page.locator("#ingestResult")).to_contain_text("2 education entries to review")
    expect(page.locator(Corpus.EDUCATION_PENDING_ROW)).to_have_count(2)


@pytest.mark.ux
@pytest.mark.slow
def test_reject_removes_the_entry_for_good(
    page: Page, live_server: str, ux_app: ModuleType
) -> None:
    _seed_education(seed_user(ux_app, "alice"))
    _open_corpus(page, live_server)

    page.once("dialog", lambda dialog: dialog.accept())
    page.locator(Corpus.EDUCATION_PENDING_ROW).nth(0).locator(Corpus.EDUCATION_REJECT).click()

    expect(page.locator(Corpus.EDUCATION_PENDING_ROW)).to_have_count(1)
    expect(page.locator(Corpus.EDUCATION_LIST)).not_to_contain_text("Imported Institute")
    expect(page.locator(_ACCEPTED_ROW)).to_have_count(1)

    _open_corpus(page, live_server)
    expect(page.locator(Corpus.EDUCATION_LIST)).not_to_contain_text("Imported Institute")
    expect(page.locator(Corpus.EDUCATION_PENDING_ROW)).to_have_count(1)
