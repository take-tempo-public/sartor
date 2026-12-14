"""Item 205: internal handles are removed from clarify reasoning and recommend rationales before they ship.

The sentences below are taken from the leak report of the golden-v1 calibration run of 2026-12-10
(`docs/dev/diagnosis/handle-strip.md`, "Observed"), which runs on synthetic fixtures. Each class the
measurement found has a case: a parenthesis of handles only, a handle beside a label, a bare
question id in the sentence, and question ids that lead a parenthesis as its subject.
"""

from __future__ import annotations

from typing import Any

import pytest

import analyzer
from hardening import HandleSet, strip_prose_handles

Q5: HandleSet = {"prefixed": frozenset({"q1", "q2", "q3", "q4", "q5"}), "bare": frozenset()}
ORDER = ["q1", "q2", "q3", "q4", "q5"]


def _strip(text: str, handles: HandleSet = Q5, order: list[str] | None = None) -> str:
    return strip_prose_handles(text, handles, question_ids=ORDER if order is None else order)


class TestParenthesisOfHandles:
    @pytest.mark.parametrize(
        ("before", "after"),
        [
            (
                "Two additional scope probes (q4, q5) clarify the degree of stakeholder ownership.",
                "Two additional scope probes clarify the degree of stakeholder ownership.",
            ),
            (
                "Four of five questions (q1, q2, q3, q5) are EXPERIENCE_PROBE, targeting gaps.",
                "Four of five questions are EXPERIENCE_PROBE, targeting gaps.",
            ),
            (
                "Four of five questions (q1–q4) are experience or context probes.",
                "Four of five questions are experience or context probes.",
            ),
            ("One CONTEXT_PROBE (q4) surfaces the depth.", "One CONTEXT_PROBE surfaces the depth."),
            ("Probes (q1 and q2) cover it.", "Probes cover it."),
        ],
    )
    def test_the_whole_parenthesis_goes(self, before: str, after: str) -> None:
        assert _strip(before) == after

    def test_bullet_handles_in_a_rationale(self) -> None:
        bullets: HandleSet = {
            "prefixed": frozenset({"b301", "b302", "b303", "b304"}),
            "bare": frozenset(),
        }
        before = (
            "Matches JD requirements: design reviews and debugging (b301), firmware scripting in "
            "Python (b302), component selection with suppliers (b303), and validation test "
            "planning (b304)."
        )
        assert strip_prose_handles(before, bullets) == (
            "Matches JD requirements: design reviews and debugging, firmware scripting in "
            "Python, component selection with suppliers, and validation test planning."
        )

    def test_a_parenthesis_at_the_end_of_a_sentence(self) -> None:
        assert _strip("Two probes cover scope (q4, q5).") == "Two probes cover scope."


class TestHandleBesideOneWord:
    @pytest.mark.parametrize(
        ("before", "after"),
        [
            (
                "missing from skills despite the 'Advanced' requirement (q1 experience_probe); next",
                "missing from skills despite the 'Advanced' requirement (experience_probe); next",
            ),
            (
                "residential-remodeling language (context_probe, q1); (2) whether",
                "residential-remodeling language (context_probe); (2) whether",
            ),
        ],
    )
    def test_the_word_stays(self, before: str, after: str) -> None:
        assert _strip(before) == after


class TestBareQuestionIds:
    @pytest.mark.parametrize(
        ("before", "after"),
        [
            (
                "All portable. q4 and q5 directly probe the two most severe gaps.",
                "All portable. The fourth and fifth questions directly probe the two most severe gaps.",
            ),
            (
                "The résumé does not name it. Question q5 clarifies the degree of informal leadership.",
                "The résumé does not name it. The fifth question clarifies the degree of informal leadership.",
            ),
            (
                "Context via adjacent-tech escape hatches, while q3 and q5 translate the JD's wording.",
                "Context via adjacent-tech escape hatches, while the third and fifth questions translate the JD's wording.",
            ),
            ("q2 asks about scope.", "The second question asks about scope."),
            (
                "q1, q2 and q4 probe tools.",
                "The first, second and fourth questions probe tools.",
            ),
        ],
    )
    def test_they_become_ordinals(self, before: str, after: str) -> None:
        assert _strip(before) == after

    def test_ids_that_lead_a_parenthesis(self) -> None:
        before = (
            "experience not yet written down (q1, q2, q4 probe Terraform, Prometheus tuning, "
            "and scripting)."
        )
        assert _strip(before) == (
            "experience not yet written down (the first, second and fourth questions probe "
            "Terraform, Prometheus tuning, and scripting)."
        )

    def test_the_ordinal_is_the_position_not_the_number(self) -> None:
        """The page lists the questions in reply order; an id's number need not match it."""
        handles: HandleSet = {"prefixed": frozenset({"q3", "q7"}), "bare": frozenset()}
        assert (
            _strip("q7 asks about scope.", handles, order=["q3", "q7"])
            == "The second question asks about scope."
        )

    def test_a_bare_id_that_is_not_a_question_stays(self) -> None:
        """No such case was seen; the owner's choice leaves it as it is."""
        bullets: HandleSet = {"prefixed": frozenset({"b301"}), "bare": frozenset()}
        assert strip_prose_handles("b301 shows the debugging work.", bullets) == (
            "b301 shows the debugging work."
        )

    def test_a_question_id_with_no_position_stays(self) -> None:
        assert _strip("q9 asks about scope.", order=ORDER) == "q9 asks about scope."


class TestWhatIsLeftAlone:
    def test_text_with_no_handle_is_returned_unchanged(self) -> None:
        text = "Five probes (experience, context) cover the gaps; Q1 2024 revenue is named."
        assert _strip(text) is text

    def test_a_handle_that_occurs_in_real_text_is_kept(self) -> None:
        """'t3 instances' in a bullet is not a leak (the guard's own rule), even beside a real leak."""
        handles: HandleSet = {"prefixed": frozenset({"t3", "b301"}), "bare": frozenset()}
        assert (
            strip_prose_handles(
                "Ran t3 instances (t3) for staging (b301).",
                handles,
                source_tokens=frozenset({"t3"}),
            )
            == "Ran t3 instances (t3) for staging."
        )

    @pytest.mark.parametrize(
        "text",
        ["Q1 2024 grew 40%", "S3 and EC2 (b2b) work", "t2.micro (q1-2024) runs", "(q1.5) and faq1"],
    )
    def test_lookalikes_are_not_handles(self, text: str) -> None:
        """Each sits beside a real leak, so the strip runs and must still leave the lookalike."""
        assert _strip(f"{text}; probes (q4) apply.") == f"{text}; probes apply."

    def test_empty_text(self) -> None:
        assert _strip("") == ""

    def test_handles_not_shipped_are_kept(self) -> None:
        assert _strip("Probes (q8) cover (q4) it.") == "Probes (q8) cover it."


class TestShapesFoundInReview:
    """Shapes the 2026-12-14 review found by reading the code; none was among the measured snippets."""

    @pytest.mark.parametrize(
        ("before", "after"),
        [
            ("The q1 probe covers tools.", "The first question probe covers tools."),
            (
                "Then the question q4 asks about scope.",
                "Then the fourth question asks about scope.",
            ),
            (
                "And our questions q4 and q5 probe it.",
                "And the fourth and fifth questions probe it.",
            ),
            ("Both q4 and q5 probe it.", "The fourth and fifth questions probe it."),
            ("It adds a q2 probe.", "It adds the second question probe."),
        ],
    )
    def test_a_word_before_the_ids_is_not_doubled(self, before: str, after: str) -> None:
        assert _strip(before) == after

    @pytest.mark.parametrize(
        ("before", "after"),
        [
            ("Four of five questions (q1-q4) are probes.", "Four of five questions are probes."),
            ("Two probes (q1/q2) cover it.", "Two probes cover it."),
            ("Probes (q1, q2-q3) cover it.", "Probes cover it."),
        ],
    )
    def test_ascii_ranges_in_a_parenthesis(self, before: str, after: str) -> None:
        assert _strip(before) == after

    @pytest.mark.parametrize(
        ("before", "after"),
        [
            ("Scope gaps (see q4) remain.", "Scope gaps remain."),
            ("Scope gaps (e.g., q4) remain.", "Scope gaps remain."),
            ("Probes (q1 and q2 probe) cover it.", "Probes cover it."),
            ("Probes (q1 context probe) cover it.", "Probes (context probe) cover it."),
            ("Probes (CONTEXT_PROBE, q2) cover it.", "Probes (CONTEXT_PROBE) cover it."),
        ],
    )
    def test_a_parenthesis_keeps_only_a_kind_label(self, before: str, after: str) -> None:
        assert _strip(before) == after

    @pytest.mark.parametrize(
        ("before", "after"),
        [
            ("(q4, q5) probe scope.", "The fourth and fifth questions probe scope."),
            ("Done. (q4, q5) are probes.", "Done. The fourth and fifth questions are probes."),
            ("Line one\n(q1) asks it.", "Line one\nThe first question asks it."),
            ("word(q1)word", "word word"),
            ("A probe(q1), then more.", "A probe, then more."),
        ],
    )
    def test_spacing_and_subjects_around_a_parenthesis(self, before: str, after: str) -> None:
        assert _strip(before) == after

    def test_a_bullet_parenthesis_on_its_own_line(self) -> None:
        bullets: HandleSet = {"prefixed": frozenset({"b301"}), "bare": frozenset()}
        assert strip_prose_handles("Line one\n(b301) text", bullets) == "Line one\ntext"

    @pytest.mark.parametrize(
        ("before", "after"),
        [
            ("Scope, e.g. q4 probes it.", "Scope, e.g. the fourth question probes it."),
            ("Tools vs. q2 here.", "Tools vs. the second question here."),
            (
                'He wrote: "q1 asks it."',
                'He wrote: "q1 asks it."'.replace("q1", "the first question"),
            ),
            ('Done. "q1 asks it."', 'Done. "The first question asks it."'),
        ],
    )
    def test_capitals_only_at_a_real_sentence_start(self, before: str, after: str) -> None:
        assert _strip(before) == after

    def test_a_question_with_no_id_keeps_its_place(self) -> None:
        assert _strip("q3 asks it.", order=["q1", "", "q3"]) == "The third question asks it."

    def test_a_duplicated_id_takes_its_first_place(self) -> None:
        assert _strip("q2 asks it.", order=["q1", "q2", "q2"]) == "The second question asks it."


class _Client:
    """Stands in for the API: `_parse_or_retry` is patched, so nothing is sent."""


@pytest.fixture
def corpus_context() -> dict[str, Any]:
    return {
        "career_corpus": [
            {
                "id": 3,
                "company": "Acme",
                "eligible_titles": [{"id": 4, "title": "Engineer"}],
                "bullets": [{"id": 301, "text": "Ran design reviews."}],
            }
        ],
        "job_description": "Hardware engineer.",
        "jd_text": "Hardware engineer.",
        "llm_analysis": {"essential_skills": ["design reviews"]},
        "resume_text": "Ran design reviews.",
    }


class TestTheCallsReturnCleanText:
    """The strip runs inside the analyzer calls, so every caller (routes, eval runner) gets it."""

    def test_clarify_reasoning(
        self, monkeypatch: pytest.MonkeyPatch, corpus_context: dict[str, Any]
    ) -> None:
        reply = {
            "questions": [
                {"id": f"q{i}", "text": "?", "target_gap": "g", "kind": "experience_probe"}
                for i in range(1, 6)
            ],
            "reasoning": "Two scope probes (q4, q5) clarify ownership; q1 and q2 probe tools.",
        }
        monkeypatch.setattr(analyzer, "_parse_or_retry", lambda *a, **k: dict(reply))
        out = analyzer.clarify(_Client(), corpus_context, {"comparison": {}})  # type: ignore[arg-type]
        assert out["reasoning"] == (
            "Two scope probes clarify ownership; the first and second questions probe tools."
        )

    def test_clarify_iteration_reasoning(
        self, monkeypatch: pytest.MonkeyPatch, corpus_context: dict[str, Any]
    ) -> None:
        reply = {
            "questions": [{"id": "q1", "text": "?", "target_gap": "g", "kind": "iteration_probe"}],
            "reasoning": "One probe (q1) checks the new claim.",
        }
        monkeypatch.setattr(analyzer, "_parse_or_retry", lambda *a, **k: dict(reply))
        corpus_context["iteration"] = 1
        out = analyzer.clarify_iteration(
            _Client(),  # type: ignore[arg-type]
            corpus_context,  # type: ignore[arg-type]
            analysis={},
            current_resume_text="draft",
            current_cover_letter_text="",
            recent_edits_summary="",
            deterministic_signals={},
            prior_clarifications=[],
        )
        assert out["reasoning"] == "One probe checks the new claim."

    def test_recommend_rationale(
        self, monkeypatch: pytest.MonkeyPatch, corpus_context: dict[str, Any]
    ) -> None:
        reply = {
            "recommendations": [
                {"experience_id": 3, "bullet_ids": [301], "rationale": "Design reviews (b301) fit."}
            ]
        }
        monkeypatch.setattr(analyzer, "_parse_or_retry", lambda *a, **k: dict(reply))
        out = analyzer.recommend_bullets(_Client(), corpus_context)  # type: ignore[arg-type]
        assert out["recommendations"][0]["rationale"] == "Design reviews fit."
        assert out["recommendations"][0]["bullet_ids"] == [301]
