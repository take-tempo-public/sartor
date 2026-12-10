"""Regression: the Career Corpus count and the card list agree about retired roles.

Item 60 (`docs/dev/diagnosis/corpus-count-retired.md`). With "Show retired" ticked the
list also renders retired roles (each flagged RETIRED), while the count beside the box
deliberately counts LIVE roles only. When every role was retired the count read
"0 experiences" above a list full of cards. The count now names the retired cards the
list is showing; with the box unticked the list holds live roles only and the count is
unchanged.

LLM-free: the corpus is seeded straight into the temp DB (the `ux_app` fixture points
`db.session` at a temp file and the config/output dirs at `tmp_path`, so no real user
data is read or written).
"""

from __future__ import annotations

from types import ModuleType

import pytest
from playwright.sync_api import Page, expect

from tests.ux.seeding import seed_user
from ui_pages import BasePage, CorpusPage, UserPickerPage
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import Corpus

_COUNT = "#corpusCount"
_HINT = "#corpusEmptyHint"
_SHOW_RETIRED = "#corpusShowRetired"

_STATIC_HINT = "pool of experiences"
_EMPTY_HINT = "No experiences yet."
_LIST_HINT = "Click a card to expand"


def _seed_roles(candidate_id: int, live: int, retired: int) -> None:
    """`live` active roles and `retired` soft-retired roles, one official title each."""
    from db.models import Experience, ExperienceTitle
    from db.session import get_session

    s = get_session()
    try:
        flags = [1] * live + [0] * retired
        for order, active in enumerate(flags):
            e = Experience(
                candidate_id=candidate_id,
                company=f"{'Live' if active else 'Retired'}Co{order}",
                start_date=f"20{10 + order}-01",
                display_order=order,
                is_active=active,
            )
            s.add(e)
            s.flush()
            s.add(
                ExperienceTitle(
                    experience_id=e.id,
                    title="Engineer",
                    is_official=1,
                    truthful_enough_to_use=1,
                    is_pending_review=0,
                    is_active=1,
                    source="official",
                )
            )
        s.commit()
    finally:
        s.close()


@pytest.mark.ux
@pytest.mark.slow
@pytest.mark.parametrize(
    ("live", "retired", "ticked", "cards", "count_text", "hint"),
    [
        # Nothing at all: the empty-state hint and "0 experiences" (unchanged).
        pytest.param(0, 0, False, 0, "0 experiences", _EMPTY_HINT, id="no-roles"),
        # Retired-only, box unticked: the server hides them, so the list is empty.
        pytest.param(0, 2, False, 0, "0 experiences", _EMPTY_HINT, id="retired-only-unticked"),
        # THE DEFECT: retired-only, box ticked. Two cards render; the count must say so.
        pytest.param(
            0, 2, True, 2, "0 experiences · 2 retired", _LIST_HINT, id="retired-only-ticked"
        ),
        # A mix, box unticked: live roles only, count unchanged.
        pytest.param(1, 1, False, 1, "1 experience", _LIST_HINT, id="mix-unticked"),
        # A mix, box ticked: one live and one retired card.
        pytest.param(1, 1, True, 2, "1 experience · 1 retired", _LIST_HINT, id="mix-ticked"),
    ],
)
def test_corpus_count_names_the_retired_cards_the_list_shows(
    page: Page,
    live_server: str,
    ux_app: ModuleType,
    live: int,
    retired: int,
    ticked: bool,
    cards: int,
    count_text: str,
    hint: str,
) -> None:
    cid = seed_user(ux_app, "alice")
    _seed_roles(cid, live=live, retired=retired)

    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select("alice")
    CorpusPage(page, live_server).open()

    # The first render replaces the template's static hint; wait on that rather than on
    # cards, since the empty cases render none.
    expect(page.locator(_HINT)).not_to_contain_text(_STATIC_HINT, timeout=DEFAULT_TIMEOUT_MS)
    if ticked:
        page.check(_SHOW_RETIRED)

    expect(page.locator(Corpus.CARD)).to_have_count(cards, timeout=DEFAULT_TIMEOUT_MS)
    expect(page.locator(".corpus-card.retired")).to_have_count(
        retired if ticked else 0, timeout=DEFAULT_TIMEOUT_MS
    )
    expect(page.locator(_HINT)).to_contain_text(hint, timeout=DEFAULT_TIMEOUT_MS)
    expect(page.locator(_COUNT)).to_have_text(count_text, timeout=DEFAULT_TIMEOUT_MS)
