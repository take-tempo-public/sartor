"""Item 133: what the page keeps from one profile's run when another profile is selected
(`docs/dev/diagnosis/profile-delete-uncovered.md`, point 4).

The state is set by hand, to values that name no real document or application, the way
`test_20261212_profile_delete_leftovers.py` sets the two handles: the test is about what a
profile switch does to the state, not about how a run fills it.

Like that file, every test points `PERSONAS_DIR` at a temp directory first, so no run can
touch a real template folder.
"""

from __future__ import annotations

from pathlib import Path
from types import ModuleType

import pytest
from playwright.sync_api import Page, expect

from tests.ux.seeding import seed_user
from ui_pages import BasePage, UserPickerPage
from ui_pages.selectors import UserPicker

_ONE = "switch_one_133"
_TWO = "switch_two_133"

# Everything a tailoring run leaves on the page, beyond the two handles the earlier branch
# clears. Grouped as the page groups it: what is shown, the documents the run produced, the
# Compose flags, and the three once-per-application latches.
_SET_RUN_STATE = """() => {
  document.getElementById('jdText').value = 'posting pasted for profile one';
  document.getElementById('analysisContent').textContent = 'analysis of profile one';
  document.getElementById('clarifyQuestions').textContent = 'question put to profile one';
  document.getElementById('resumePreview').innerText = 'document written for profile one';
  lastClarifyQuestions = [{ id: 'q1', question: 'question put to profile one' }];
  lastResumePath = 'output/one/resume.docx';
  lastCoverLetterPath = 'output/one/cover_letter.docx';
  lastTemplatePath = 'resumes/one/template.docx';
  _compositionFrozen = true;
  _compositionStale = true;
  _compositionLockReason = 'empty_corpus';
  _composeAnswersLoopback = true;
  _composeLoopbackNote = 'note about profile one';
  _composeRefinementProposal = { text: 'proposal for profile one' };
  _retiredGapFillKeys = ['key-of-profile-one'];
  _draftSummaryFiredForApp = 987654;
  _gapFillFiredForApp = 987654;
  _roleIntroDraftFiredForApp = 987654;
}"""

_READ_RUN_STATE = """() => ({
  jdText: document.getElementById('jdText').value,
  analysisContent: document.getElementById('analysisContent').textContent,
  clarifyQuestions: document.getElementById('clarifyQuestions').textContent,
  resumePreview: document.getElementById('resumePreview').innerText,
  lastClarifyQuestions: lastClarifyQuestions.length,
  lastResumePath,
  lastCoverLetterPath,
  lastTemplatePath,
  _compositionFrozen,
  _compositionStale,
  _compositionLockReason,
  _composeAnswersLoopback,
  _composeLoopbackNote,
  _composeRefinementProposal,
  _retiredGapFillKeys: _retiredGapFillKeys.length,
  _draftSummaryFiredForApp,
  _gapFillFiredForApp,
  _roleIntroDraftFiredForApp,
})"""

_SELECT = "(name) => { document.getElementById('userSelect').value = name; return onUserSelect(); }"

_CLEAN = {
    "jdText": "",
    "analysisContent": "",
    "clarifyQuestions": "",
    "resumePreview": "",
    "lastClarifyQuestions": 0,
    "lastResumePath": "",
    "lastCoverLetterPath": "",
    "lastTemplatePath": "",
    "_compositionFrozen": False,
    "_compositionStale": False,
    "_compositionLockReason": None,
    "_composeAnswersLoopback": False,
    "_composeLoopbackNote": None,
    "_composeRefinementProposal": None,
    "_retiredGapFillKeys": 0,
    "_draftSummaryFiredForApp": None,
    "_gapFillFiredForApp": None,
    "_roleIntroDraftFiredForApp": None,
}


@pytest.fixture
def profiles(ux_app: ModuleType, tmp_path: Path) -> None:
    personas = tmp_path / "personas"
    personas.mkdir()
    ux_app.app.config["PERSONAS_DIR"] = personas
    for user in (_ONE, _TWO):
        seed_user(ux_app, user)


def _survivors(state: dict[str, object]) -> list[str]:
    """Names of the entries that still hold what was set for the first profile."""
    return sorted(name for name, clean in _CLEAN.items() if state[name] != clean)


@pytest.mark.ux
def test_selecting_another_profile_clears_the_previous_profiles_run(
    page: Page, live_server: str, profiles: None
) -> None:
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select(_ONE)
    page.evaluate(_SET_RUN_STATE)

    # The same profile again (what a Pipeline row does): still that profile's run.
    page.evaluate(_SELECT, _ONE)
    assert _survivors(page.evaluate(_READ_RUN_STATE)) == sorted(_CLEAN)

    page.evaluate(_SELECT, _TWO)
    expect(page.locator(UserPicker.SELECT)).to_have_value(_TWO)
    page.wait_for_selector(UserPicker.SELECT_READY, state="attached")
    assert _survivors(page.evaluate(_READ_RUN_STATE)) == []


@pytest.mark.ux
def test_selecting_no_profile_clears_the_previous_profiles_run(
    page: Page, live_server: str, profiles: None
) -> None:
    """The wordmark's way home, and where a profile delete ends: nothing selected."""
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select(_ONE)
    page.evaluate(_SET_RUN_STATE)

    page.evaluate(_SELECT, "")
    expect(page.locator(UserPicker.SELECT)).to_have_value("")
    assert _survivors(page.evaluate(_READ_RUN_STATE)) == []
