"""The prompt half of item 140: the no-ids rule on the personas, and the supplied letter date.

The runtime half (a validator that rejects a leaked handle) is `tests/test_handle_guard.py`. These
tests pin that the rule reaches every persona that is shown ids or analysis prose, that a persona
with nothing to leak is left alone, and that both cover-letter prompts carry today's date from one
clock seam instead of asking the model to invent it.
"""

from __future__ import annotations

import hashlib
import re
from datetime import date
from typing import Any

import pytest

import analyzer
from analyzer import (
    _BASE_SYSTEM_PROMPTS,
    _COVER_LETTER_RULES_BLOCK,
    _NO_HANDLES_IN_PROSE_RULE,
    PROPOSAL_CRITIQUE_SYSTEM_PROMPT,
    _build_generate_prompt,
    _letter_date_block,
    _stable_user_prefix,
    generate_cover_letter_against_resume,
)
from tests.test_corpus_mode_prompt import _make_legacy_context


def _ctx() -> Any:
    return _make_legacy_context()


# The personas that are shown id-bearing markup or analysis prose that quotes it.
RULE_PERSONAS = [
    "SYSTEM_PROMPT",
    "EXTRACTION_SYSTEM_PROMPT",
    "CLARIFY_SYSTEM_PROMPT",
    "CLARIFY_ITERATION_SYSTEM_PROMPT",
    "PROPOSAL_CRITIQUE_SYSTEM_PROMPT",
    "RECOMMEND_SYSTEM_PROMPT",
    "RECOMMEND_SUMMARIES_SYSTEM_PROMPT",
    "RECOMMEND_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT",
    "RECOMMEND_SKILLS_SYSTEM_PROMPT",
    "SUGGEST_SKILLS_SYSTEM_PROMPT",
    "SUGGEST_SKILLS_FROM_CORPUS_SYSTEM_PROMPT",
    "DRAFT_GAP_FILL_SYSTEM_PROMPT",
    "DRAFT_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT",
    "DRAFT_SURGICAL_REFINEMENT_SYSTEM_PROMPT",
]
# Registered personas that ship no id handles (see EXEMPT_CALL_KINDS in test_handle_guard.py).
UNTOUCHED_PERSONAS = [
    "DRAFT_SUMMARY_SYSTEM_PROMPT",
    "PROMOTE_CLARIFICATION_SYSTEM_PROMPT",
    "SCOPE_CHECK_SYSTEM_PROMPT",
]


class TestNoHandlesRule:
    @pytest.mark.parametrize("name", RULE_PERSONAS)
    def test_rule_is_on_the_persona_and_in_the_registry(self, name: str) -> None:
        assert getattr(analyzer, name).endswith(_NO_HANDLES_IN_PROSE_RULE)
        assert _BASE_SYSTEM_PROMPTS[name] is getattr(analyzer, name)

    @pytest.mark.parametrize("name", UNTOUCHED_PERSONAS)
    def test_personas_with_nothing_to_leak_are_unchanged(self, name: str) -> None:
        # Control for the parametrised test above: the rule is added deliberately, not to everything.
        assert _NO_HANDLES_IN_PROSE_RULE not in getattr(analyzer, name)

    def test_rule_names_the_failure_and_carries_a_worked_pair(self) -> None:
        rule = _NO_HANDLES_IN_PROSE_RULE
        assert "NEVER IN PROSE" in rule
        assert "NOT OK:" in rule
        assert "OK:" in rule.replace("NOT OK:", "")

    def test_registry_covers_every_persona_that_carries_the_rule(self) -> None:
        carrying = {
            n for n, text in _BASE_SYSTEM_PROMPTS.items() if _NO_HANDLES_IN_PROSE_RULE in text
        }
        assert carrying == set(RULE_PERSONAS)

    def test_critique_example_no_longer_teaches_an_id_in_prose(self) -> None:
        assert "b41" not in PROPOSAL_CRITIQUE_SYSTEM_PROMPT


class TestLetterDate:
    @pytest.fixture(autouse=True)
    def _pin_clock(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(analyzer, "_clock_today", lambda: date(2033, 7, 9))

    def test_block_format_has_no_zero_padded_day(self) -> None:
        assert _letter_date_block() == "<letter_date>July 9, 2033</letter_date>\n"

    def test_the_format_rule_points_at_the_block_and_has_a_worked_pair(self) -> None:
        assert "<letter_date>" in _COVER_LETTER_RULES_BLOCK
        assert "Never invent" in _COVER_LETTER_RULES_BLOCK
        assert "DATE —" in _COVER_LETTER_RULES_BLOCK

    def test_generate_prompt_carries_the_date_only_with_a_letter(self) -> None:
        with_cl, _ = _build_generate_prompt(_ctx(), {}, with_cover_letter=True)
        without_cl, _ = _build_generate_prompt(_ctx(), {}, with_cover_letter=False)
        assert "<letter_date>July 9, 2033</letter_date>" in with_cl
        assert "<letter_date>" not in without_cl

    def test_the_date_never_enters_the_cached_prefix(self, monkeypatch: pytest.MonkeyPatch) -> None:
        ctx = _ctx()
        before = _stable_user_prefix(ctx)
        monkeypatch.setattr(analyzer, "_clock_today", lambda: date(2032, 4, 4))
        assert _stable_user_prefix(ctx) == before
        assert "2031" not in before and "letter_date" not in before

    def test_the_date_changes_with_the_clock_and_the_prompt_follows(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Control: the date in the prompt tracks the seam, so the assertions above are not constants.
        monkeypatch.setattr(analyzer, "_clock_today", lambda: date(2032, 12, 25))
        prompt, _ = _build_generate_prompt(_ctx(), {}, with_cover_letter=True)
        assert "<letter_date>December 25, 2032</letter_date>" in prompt
        assert "July 9, 2033" not in prompt

    def test_the_dedicated_cover_letter_call_carries_the_date(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        seen: dict[str, Any] = {}

        def fake_parse(client: Any, prompt: str, **kwargs: Any) -> dict[str, Any]:
            seen["prompt"] = prompt
            return {"cover_letter_content": "x", "proofread_notes": []}

        monkeypatch.setattr(analyzer, "_parse_or_retry", fake_parse)
        generate_cover_letter_against_resume(None, _ctx(), {}, "resume text")  # type: ignore[arg-type]
        assert "<letter_date>July 9, 2033</letter_date>" in seen["prompt"]


# Just the deterministic_analysis the two analyze prompt builders read (as in test_analyze_split.py).
_ANALYZE_CTX: Any = {
    "deterministic_analysis": {
        "keyword_overlap": {
            "match_score": 0.5,
            "matched": ["docker"],
            "missing_from_resume": ["kubernetes"],
        },
        "ats_warnings": [],
    },
}
# The same, in corpus mode: `_stable_user_prefix` emits `<career_corpus>` (and its ids) when this is truthy.
_ANALYZE_CORPUS_CTX: Any = {
    **_ANALYZE_CTX,
    "career_corpus": [{"id": 1, "company": "Acme", "bullets": [{"id": 2, "text": "Ran docker"}]}],
}
# The 2026-10-17.2 / 2026-12-10.1 schema lines, which legacy contexts still get byte for byte.
_OLD_LOCATION_LINE = (
    '"suggested_location": "Where in the résumé to add it: the section, or the company and role '
    'of the bullet area. Never a bullet or experience id",'
)
_OLD_HOW_LINE = (
    '"how": "How to incorporate naturally without keyword-stuffing. Name a bullet by its company '
    'and role or a short quote, never by id"'
)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class TestAnalyzeSchemasDoNotInviteIds:
    """2026-10-17.2: the schemas asked for a bullet area while the only name a bullet had was its id."""

    def test_extraction_schema_names_company_and_role_not_a_bullet_area(self) -> None:
        prompt = analyzer._analyze_extraction_prompt(_ANALYZE_CTX)
        assert "section / bullet area" not in prompt

    def test_extraction_placement_gives_a_locator_recipe_not_a_bare_prohibition(self) -> None:
        """2026-12-10.2: 27 of 56 first replies still leaked an id, most often as a parenthetical
        after a description or as the bullet's name; the schema now says what to write instead.
        Corpus mode only: that is where ids are shipped and where the change was measured."""
        prompt = analyzer._analyze_extraction_prompt(_ANALYZE_CORPUS_CTX)
        # The negative-only clause of 2026-10-17.2 is gone from the schema.
        assert "Never a bullet or experience id" not in prompt
        assert "never by id" not in prompt
        # Both fields are prose, ids are for machine fields, and the parenthetical case is named.
        assert '"suggested_location" and "how" are sentences the candidate reads' in prompt
        assert "even in parentheses after a description" in prompt
        assert (
            "company, the role title and three to six of the bullet's own words in quotes" in prompt
        )
        assert '"suggested_location": "Sentence: ' in prompt
        assert '"how": "Sentence: ' in prompt
        # One worked pair: the NOT OK side carries the id, the OK side carries none.
        not_ok = next(line for line in prompt.splitlines() if line.strip().startswith("NOT OK:"))
        ok = next(line for line in prompt.splitlines() if line.strip().startswith("OK:"))
        assert "(b12)" in not_ok
        assert not re.search(r"\b[bet]\d+\b", ok)

    def test_legacy_extraction_prompt_is_byte_identical_to_before_the_change(self) -> None:
        """A legacy context (no `career_corpus`, so no ids shipped) gets the 2026-12-10.1 text exactly.

        The hash is of `_analyze_extraction_prompt(_ANALYZE_CTX)` as built by
        `feat/call-log-rejection-reason` (`2026-12-10.1`), before this branch.
        """
        prompt = analyzer._analyze_extraction_prompt(_ANALYZE_CTX)
        assert _sha256(prompt) == (
            "68aca9b44ab65e93dd56c245e54f2aebc731c08bf5b691497164ebefe4633381"
        )
        assert _OLD_LOCATION_LINE in prompt
        assert _OLD_HOW_LINE in prompt
        assert "sentences the candidate reads" not in prompt

    def test_corpus_extraction_prompt_is_byte_identical_to_the_measured_one(self) -> None:
        """The corpus-mode text is the one the 2026-12-10.2 "after" probe measured (1 of 56 rejected)."""
        prompt = analyzer._analyze_extraction_prompt(_ANALYZE_CORPUS_CTX)
        assert _sha256(prompt) == (
            "1d53d88fa23feb32d0714abd1d6293f0201e24eaa926a5f32f9927338cee4a3f"
        )
        assert _OLD_LOCATION_LINE not in prompt
        assert _OLD_HOW_LINE not in prompt

    def test_synthesis_schema_says_never_an_id(self) -> None:
        prompt = analyzer._analyze_synthesis_prompt(_ANALYZE_CTX, {})
        assert prompt.count("never an id") + prompt.count("never by id") >= 3
