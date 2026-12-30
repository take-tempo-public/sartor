"""UX regression — the console's tab and the Tuning draft survive a reload (UX-23), and the
candidate text always belongs to the constant it is shown under (UX-28).

Seen before the fix (`docs/dev/diagnosis/run-f1-followups/tuning113.md`): the reload that ends a
Quality eval opened Pipeline and emptied the candidate text; changing the constant left the old
constant's text in place, and Run A/B sent it under the new name.

No eval runs here: `/api/eval/run` and `/api/tune/run` are answered in the browser, and the
answers are asserted to have been the only ones asked for.
"""

from __future__ import annotations

import json
from types import ModuleType
from typing import Any

import pytest
from playwright.sync_api import Dialog, Page, Route, expect

import analyzer
from ui_pages import DashboardConsolePage

pytestmark = pytest.mark.ux

_FIRST, _SECOND = list(analyzer._BASE_SYSTEM_PROMPTS)[:2]
_EDIT = "MY EDIT. "


@pytest.fixture
def dash(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch, tmp_path
) -> DashboardConsolePage:
    """The console over an empty results folder, every explainer already seen."""
    from dashboard import routes as dash_routes

    (tmp_path / "results").mkdir()
    monkeypatch.setattr(dash_routes, "EVAL_RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(dash_routes, "LLM_LOG", tmp_path / "llm_calls.jsonl")
    return DashboardConsolePage(page, live_server).load()


def _answer_dialogs(page: Page, accept: bool) -> list[str]:
    """Answer every dialog the same way, and return the list their messages land in."""
    seen: list[str] = []

    def answer(dialog: Dialog) -> None:
        seen.append(dialog.message)
        if accept:
            dialog.accept()
        else:
            dialog.dismiss()

    page.on("dialog", answer)
    return seen


def _stub_sse(page: Page, path: str, event: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Answer a paid route in the browser; return the list its request bodies land in."""
    bodies: list[dict[str, Any]] = []

    def answer(route: Route) -> None:
        bodies.append(json.loads(route.request.post_data or "{}"))
        route.fulfill(
            status=200,
            content_type="text/event-stream",
            body=f"event: {event}\ndata: {json.dumps(payload)}\n\n",
        )

    page.route(f"**{path}", answer)
    return bodies


def _text(page: Page) -> str:
    return page.locator("#tuneCandidate").input_value()


def _load_and_edit(page: Page) -> str:
    """Load the selected constant's text, type in front of it, return the result."""
    page.locator("#tuneLoadBtn").click()
    page.locator("#tuneCandidate").press("Control+Home")
    page.keyboard.type(_EDIT)
    edited = _text(page)
    assert edited.startswith(_EDIT) and len(edited) > len(_EDIT)
    return edited


# --- UX-23: the reload ---------------------------------------------------------------


def test_finished_eval_reloads_onto_quality_and_keeps_the_tuning_draft(
    dash: DashboardConsolePage, page: Page
) -> None:
    dash.activate_tab("tuning")
    page.locator("#tuneConstant").select_option(_SECOND)
    edited = _load_and_edit(page)

    dash.activate_tab("quality")
    bodies = _stub_sse(
        page, "/api/eval/run", "done", {"n_pass": 1, "n_fail": 0, "out_file": "x.jsonl"}
    )
    _answer_dialogs(page, accept=True)
    with page.expect_navigation():
        page.locator("#evalRunBtn").click()

    expect(dash.active_pane("quality")).to_be_visible()
    expect(dash.tab("quality")).to_have_attribute("aria-selected", "true")
    assert len(bodies) == 1
    dash.activate_tab("tuning")
    expect(page.locator("#tuneConstant")).to_have_value(_SECOND)
    assert _text(page) == edited


def test_unedited_text_comes_back_under_its_constant(
    dash: DashboardConsolePage, page: Page
) -> None:
    dash.activate_tab("tuning")
    page.locator("#tuneConstant").select_option(_SECOND)
    page.locator("#tuneLoadBtn").click()
    loaded = _text(page)
    page.reload()

    expect(dash.active_pane("tuning")).to_be_visible()
    expect(page.locator("#tuneConstant")).to_have_value(_SECOND)
    assert _text(page) == loaded
    # Still counted as unedited: the next switch asks nothing.
    asked = _answer_dialogs(page, accept=False)
    page.locator("#tuneConstant").select_option(_FIRST)
    assert asked == []


def test_a_plain_visit_and_an_unknown_tab_open_pipeline(
    dash: DashboardConsolePage, page: Page, live_server: str
) -> None:
    expect(dash.active_pane("pipeline")).to_be_visible()
    dash.activate_tab("quality")
    page.goto("about:blank")
    page.goto(f"{live_server}/_dashboard/")
    expect(dash.active_pane("pipeline")).to_be_visible()
    page.goto("about:blank")
    page.goto(f"{live_server}/_dashboard/#no-such-tab")
    expect(dash.active_pane("pipeline")).to_be_visible()


# --- UX-28: the constant and its text ------------------------------------------------


def test_changing_the_constant_reloads_unedited_text(
    dash: DashboardConsolePage, page: Page
) -> None:
    dash.activate_tab("tuning")
    asked = _answer_dialogs(page, accept=False)
    page.locator("#tuneLoadBtn").click()
    first_text = _text(page)
    page.locator("#tuneConstant").select_option(_SECOND)
    second_text = _text(page)

    assert second_text != first_text
    assert second_text == analyzer._BASE_SYSTEM_PROMPTS[_SECOND]
    assert asked == []


def test_changing_the_constant_leaves_an_empty_box_empty(
    dash: DashboardConsolePage, page: Page
) -> None:
    dash.activate_tab("tuning")
    asked = _answer_dialogs(page, accept=False)
    page.locator("#tuneConstant").select_option(_SECOND)
    assert _text(page) == ""
    assert asked == []


def test_refusing_the_switch_keeps_the_edit_and_the_ab_sends_the_pair(
    dash: DashboardConsolePage, page: Page
) -> None:
    dash.activate_tab("tuning")
    edited = _load_and_edit(page)
    bodies = _stub_sse(page, "/api/tune/run", "delta", {"table": "stub"})

    def answer(dialog: Dialog) -> None:
        # Refuse the switch; accept the run's own paid-call question.
        if "A/B" in dialog.message:
            dialog.accept()
        else:
            dialog.dismiss()

    page.on("dialog", answer)
    page.locator("#tuneConstant").select_option(_SECOND)
    expect(page.locator("#tuneConstant")).to_have_value(_FIRST)
    assert _text(page) == edited

    page.locator("#tuneRunBtn").click()
    expect(page.locator("#tuneDelta")).to_have_text("stub")
    assert [b["prompt_overrides"] for b in bodies] == [{_FIRST: edited}]


def test_accepting_the_switch_replaces_the_edit(dash: DashboardConsolePage, page: Page) -> None:
    dash.activate_tab("tuning")
    _load_and_edit(page)
    asked = _answer_dialogs(page, accept=True)
    page.locator("#tuneConstant").select_option(_SECOND)

    assert _text(page) == analyzer._BASE_SYSTEM_PROMPTS[_SECOND]
    assert len(asked) == 1
    assert _FIRST in asked[0] and _SECOND in asked[0]


@pytest.mark.parametrize("accept", [False, True])
def test_load_asks_before_it_replaces_an_edit(
    dash: DashboardConsolePage, page: Page, accept: bool
) -> None:
    dash.activate_tab("tuning")
    edited = _load_and_edit(page)
    asked = _answer_dialogs(page, accept=accept)
    page.locator("#tuneLoadBtn").click()

    assert len(asked) == 1
    assert _text(page) == (analyzer._BASE_SYSTEM_PROMPTS[_FIRST] if accept else edited)
