"""Item 41: the field-vocabulary rule in the three drafting prompts, and its eval-only score."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import analyzer
from evals import field_vocabulary
from evals.golden_set import SUITE_DIR
from tests._repo_files import REPO_ROOT, repo_files

RULE_PROMPTS = {
    "DRAFT_SUMMARY_SYSTEM_PROMPT",
    "DRAFT_GAP_FILL_SYSTEM_PROMPT",
    "SUGGEST_SKILLS_SYSTEM_PROMPT",
}
PROFESSIONS = sorted(p.stem for p in (SUITE_DIR / "facts").glob("*.json"))


class TestRule:
    def test_exactly_the_three_drafting_prompts_carry_it_once(self) -> None:
        counts = {
            name: text.count(analyzer._FIELD_VOCABULARY_RULE)
            for name, text in analyzer._BASE_SYSTEM_PROMPTS.items()
        }
        assert {n for n, c in counts.items() if c} == RULE_PROMPTS
        assert {counts[n] for n in RULE_PROMPTS} == {1}

    def test_it_adds_no_claim_and_carries_a_worked_pair(self) -> None:
        rule = analyzer._FIELD_VOCABULARY_RULE
        assert "ADD NO CLAIM" in rule
        assert "NOT OK" in rule
        assert re.search(r"^\s*OK", rule, re.MULTILINE)

    def test_its_examples_hold_no_golden_skill_name(self) -> None:
        # A golden name in the prompt could be echoed into a draft and counted by the score below.
        for profession in PROFESSIONS:
            names = field_vocabulary.skill_names(profession)
            assert field_vocabulary.score(analyzer._FIELD_VOCABULARY_RULE, names)["found"] == []


class TestScore:
    NAMES = ("Account reconciliation", "Work orders", "SQL", "Go-to-market planning", "Triage")

    def score(self, text: str) -> list[str]:
        return field_vocabulary.score(text, self.NAMES)["found"]

    def test_found_missing_and_rate(self) -> None:
        result = field_vocabulary.score("Owned account reconciliation in SQL.", self.NAMES)
        assert result == {
            "found": ["Account reconciliation", "SQL"],
            "missing": ["Work orders", "Go-to-market planning", "Triage"],
            "rate": 0.4,
        }

    @pytest.mark.parametrize(
        "text",
        ["Led go to market planning", "Led Go-To-Market  planning", "Led go-to-market\nplanning"],
    )
    def test_case_hyphens_and_spacing_do_not_matter(self, text: str) -> None:
        assert self.score(text) == ["Go-to-market planning"]

    def test_a_plural_counts(self) -> None:
        assert self.score("Closed account reconciliations") == ["Account reconciliation"]

    @pytest.mark.parametrize("text", ["MySQL", "SQLite", "triaged tickets", "a work order"])
    def test_a_name_inside_another_word_does_not_count(self, text: str) -> None:
        # "work order" is the declared limit: the match is the name as written, or its plural.
        assert self.score(text) == []

    def test_no_text_and_no_names_are_zero_not_an_error(self) -> None:
        assert field_vocabulary.score("", self.NAMES)["rate"] == 0.0
        assert field_vocabulary.score("SQL", ())["rate"] == 0.0

    def test_names_come_from_the_facts_file_of_that_profession(self) -> None:
        facts = json.loads((SUITE_DIR / "facts" / "electrician.json").read_text(encoding="utf-8"))
        assert list(field_vocabulary.skill_names("electrician")) == [
            s["name"] for s in facts["skills"]
        ]

    @pytest.mark.parametrize("name", ["no-such-field", "../facts/electrician"])
    def test_an_unknown_profession_is_an_error(self, name: str) -> None:
        with pytest.raises(ValueError, match="unknown profession"):
            field_vocabulary.skill_names(name)

    @pytest.mark.parametrize("profession", PROFESSIONS)
    def test_every_name_is_found_in_a_text_that_lists_them(self, profession: str) -> None:
        names = field_vocabulary.skill_names(profession)
        assert field_vocabulary.score(", ".join(names), names)["missing"] == []


def test_the_command_scores_a_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    draft = tmp_path / "draft.txt"
    draft.write_text("Conduit bending and load calculations.", encoding="utf-8")
    assert field_vocabulary.main(["--profession", "electrician", str(draft)]) == 0
    assert json.loads(capsys.readouterr().out)["found"] == ["Conduit bending", "Load calculations"]


def test_the_command_refuses_an_unknown_profession(tmp_path: Path) -> None:
    draft = tmp_path / "draft.txt"
    draft.write_text("x", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        field_vocabulary.main(["--profession", "nope", str(draft)])
    assert exc.value.code == 2


def test_the_product_never_imports_the_score() -> None:
    """Eval-only: it ships to no user (the owner's design default)."""
    tooling = {"tests", "scripts", "evals"}
    sources = [
        path for path in repo_files(".py") if path.relative_to(REPO_ROOT).parts[0] not in tooling
    ]
    assert len(sources) > 20
    imports = re.compile(r"^\s*(?:from|import)\b.*\bfield_vocabulary\b", re.MULTILINE)
    assert imports.search("    from evals import field_vocabulary")  # control: it can match
    assert [p.name for p in sources if imports.search(p.read_text(encoding="utf-8"))] == []
