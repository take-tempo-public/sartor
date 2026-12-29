"""Item 258, point 1: a refinement left undecided must not reach another application.

In corpus mode a Step 6 refinement comes back as one proposed change, shown at the top of
Compose with Accept and Retire. The page keeps it in two variables until it is decided. Only
a change of profile cleared them, so the next application's Compose offered the last one's
change, and Accept applies it to whichever application is on the page.

Each test makes the proposal the way a person does: analyze, compose, generate, refine. The
LLM entry points are stubbed; the routes are not. Three ways on to another run are driven
(Start new tailoring, analyzing again without it, resuming another application), and one way
back to the same application, which must keep the proposal.
"""

from __future__ import annotations

from datetime import datetime
from types import ModuleType
from typing import Any

import pytest
from playwright.sync_api import Page, expect

from tests.ux.seeding import seed_exp_with_bullets, seed_user
from tests.ux.stubs import install_llm_stubs
from ui_pages import (
    BasePage,
    PriorAppsPage,
    UserPickerPage,
    WizardComposePage,
    WizardGeneratePage,
    WizardJobPage,
    WizardTemplatePage,
)
from ui_pages.base import DEFAULT_TIMEOUT_MS
from ui_pages.selectors import Wizard

_USER = "refine_258"
_FIRST_JD = "Senior Backend Engineer: Kubernetes latency at scale, Kafka, Postgres."
_OTHER_JD = "Staff Data Engineer: Airflow pipelines, Snowflake, dbt, streaming ingestion."
_NOTE = "Make the summary mention mentoring."
_PROPOSED = "PROPOSED-258 backend engineer who mentors the team."

# The banner has no entry in ui_pages/selectors.py; this module is its only Python reader.
_PROPOSAL = "#composeList .compose-loopback-banner-proposal"
_LOOPBACK = "#composeList .compose-loopback-banner:not(.compose-answers-banner)"
_READ_APPLICATION = "() => _composeApplicationId"


def _fake_proposal(client: Any, ctx: Any, username: str = "", run_id: str = "") -> dict[str, Any]:
    return {
        "target_kind": "summary",
        "experience_id": None,
        "supersedes_bullet_id": None,
        "text": _PROPOSED,
        "pattern_kind": None,
        "rationale": "stub",
    }


@pytest.fixture
def ready(
    page: Page, live_server: str, ux_app: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The profile selected, with the refinement drafter returning one real proposal."""
    import analyzer

    seed_exp_with_bullets(seed_user(ux_app, _USER))
    install_llm_stubs(ux_app, monkeypatch)
    monkeypatch.setattr(analyzer, "draft_surgical_refinement", _fake_proposal)
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select(_USER)


def _analyze(page: Page, live_server: str, jd: str) -> int:
    """Run a real analysis and return the application it made."""
    previous = page.evaluate(_READ_APPLICATION)
    WizardJobPage(page, live_server).open().analyze(jd)
    page.wait_for_selector(Wizard.SKIP_TO_COMPOSE, state="visible", timeout=DEFAULT_TIMEOUT_MS)
    application_id = page.evaluate(_READ_APPLICATION)
    assert isinstance(application_id, int)
    assert application_id != previous
    return application_id


def _let_the_context_files_second_pass(page: Page) -> None:
    """Keep the next analysis from replacing this one's file.

    `hardening.save_context_set` names a context file by the second, so two analyses in one
    second share a file and the first application can no longer be resumed. That is a defect
    of the server, open as of 2026-12-29 (docs/dev/diagnosis/run-f1-followups/drawer260.md),
    not what this module tests; stubbed analyses are fast enough to meet it.
    """
    path = page.evaluate("() => lastContextPath")
    while datetime.now().strftime("%Y%m%d_%H%M%S") in path:
        page.wait_for_timeout(50)


def _run_and_refine(page: Page, live_server: str, jd: str) -> int:
    """Take one application to Step 6, refine it, and leave the proposal undecided."""
    application_id = _analyze(page, live_server, jd)
    WizardComposePage(page, live_server).open().continue_to_template()
    WizardTemplatePage(page, live_server).continue_to_generate()
    generate = WizardGeneratePage(page, live_server)
    generate.generate()
    assert generate.refine(_NOTE, delay=0)
    page.click("#btnRefinement")
    # The control: the proposal is real, and on this application's Compose.
    expect(page.locator(_PROPOSAL)).to_contain_text(_PROPOSED)
    assert page.evaluate(_READ_APPLICATION) == application_id
    return application_id


def _assert_compose_offers_nothing(page: Page, live_server: str) -> None:
    """Open Compose, let it settle, and find neither the proposal nor the note."""
    WizardComposePage(page, live_server).open()
    assert page.locator(_LOOPBACK).all_inner_texts() == []


@pytest.mark.ux
def test_a_new_run_does_not_offer_the_last_runs_refinement(
    page: Page, live_server: str, ready: None
) -> None:
    first = _run_and_refine(page, live_server, _FIRST_JD)
    page.click(Wizard.NEW_TAILORING_BUTTON)
    assert _analyze(page, live_server, _OTHER_JD) != first
    _assert_compose_offers_nothing(page, live_server)


@pytest.mark.ux
def test_analyzing_again_does_not_offer_the_last_runs_refinement(
    page: Page, live_server: str, ready: None
) -> None:
    """Step 1 stays open after a run, so a second posting needs no Start new tailoring."""
    first = _run_and_refine(page, live_server, _FIRST_JD)
    WizardJobPage(page, live_server).open().fill_jd(_OTHER_JD)
    page.click(Wizard.ANALYZE_BUTTON)
    page.wait_for_function(
        "(id) => _composeApplicationId !== id", arg=first, timeout=DEFAULT_TIMEOUT_MS
    )
    _assert_compose_offers_nothing(page, live_server)


@pytest.mark.ux
def test_resuming_another_application_does_not_offer_it(
    page: Page, live_server: str, ready: None
) -> None:
    other = _analyze(page, live_server, _OTHER_JD)
    _let_the_context_files_second_pass(page)
    page.click(Wizard.NEW_TAILORING_BUTTON)
    _run_and_refine(page, live_server, _FIRST_JD)

    PriorAppsPage(page, live_server).resume_application(other)
    assert page.evaluate(_READ_APPLICATION) == other
    _assert_compose_offers_nothing(page, live_server)


@pytest.mark.ux
def test_resuming_the_same_application_keeps_its_refinement(
    page: Page, live_server: str, ready: None
) -> None:
    """The proposal is nowhere but on the page, so clearing it here would lose it."""
    application_id = _run_and_refine(page, live_server, _FIRST_JD)

    PriorAppsPage(page, live_server).resume_application(application_id)
    WizardComposePage(page, live_server).reload()
    expect(page.locator(_PROPOSAL)).to_contain_text(_PROPOSED)
