"""Item 135: the handoff template's close-out block must not drift from the maintainer lane.

`docs/dev/maintainer-lane.md` is the canonical close-out checklist. The handoff template
(`docs/dev/AGENT_HANDOFF_TEMPLATE.md`) carries a condensed copy in a verbatim block, which
every handoff reproduces. The copy once told agents to run `ruff check .` + `mypy .` +
`pytest` for step 1 while the lane said `python -m scripts.gate`; nothing but a hand edit
kept the two in step.

What this checks, and no more:

* both documents number the same steps, 0 to 5;
* every COMMAND the template's step N gives (a code span that starts with a tool name) is
  also given by the lane's step N.

It does not compare prose, and it runs one way: the lane may give a command the condensed
copy leaves out (`python -m scripts.gate --result` is one). A template step that words a
rule differently from the lane, with no command changed, passes.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "docs" / "dev" / "maintainer-lane.md"
TEMPLATE = ROOT / "docs" / "dev" / "AGENT_HANDOFF_TEMPLATE.md"

_HEADING = "## Branch close-out checklist"
_STEP = re.compile(r"^(\d)\. ", re.MULTILINE)
_CODE_SPAN = re.compile(r"`([^`]+)`")
#: A code span is a command when its first word is one of these.
_TOOLS = frozenset({"python", "git", "gh", "ruff", "mypy", "pytest", "pip", "npm"})
EXPECTED_STEPS = ["0", "1", "2", "3", "4", "5"]


def close_out_steps(text: str) -> dict[str, str]:
    """The numbered steps under the close-out heading, keyed by their number."""
    start = text.index(_HEADING)
    following = text.find("\n## ", start + len(_HEADING))
    section = text[start : following if following != -1 else len(text)]
    marks = list(_STEP.finditer(section))
    return {
        mark.group(1): section[mark.start() : nxt.start() if nxt else len(section)]
        for mark, nxt in zip(marks, [*marks[1:], None], strict=True)
    }


def commands(step: str) -> set[str]:
    """Code spans that are commands, with runs of whitespace (a wrapped line) made one space."""
    spans = (" ".join(span.split()) for span in _CODE_SPAN.findall(step))
    return {span for span in spans if span.split(" ", 1)[0] in _TOOLS}


@pytest.fixture(scope="module")
def lane() -> dict[str, str]:
    return close_out_steps(LANE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def template() -> dict[str, str]:
    return close_out_steps(TEMPLATE.read_text(encoding="utf-8"))


def test_both_documents_number_the_same_steps(
    lane: dict[str, str], template: dict[str, str]
) -> None:
    assert list(lane) == EXPECTED_STEPS
    assert list(template) == EXPECTED_STEPS


@pytest.mark.parametrize("number", EXPECTED_STEPS)
def test_every_command_in_a_template_step_is_in_the_same_lane_step(
    number: str, lane: dict[str, str], template: dict[str, str]
) -> None:
    missing = commands(template[number]) - commands(lane[number])
    assert not missing, (
        f"close-out step {number}: the handoff template gives {sorted(missing)}, and "
        "docs/dev/maintainer-lane.md's step does not. The lane is canonical: change the "
        "lane first if the command is right, or correct the template."
    )


def test_the_check_reads_real_commands(template: dict[str, str]) -> None:
    """A parser that found nothing would pass every step; pin what it must find."""
    assert "python -m scripts.gate" in commands(template["1"])
    assert "gh pr merge <n> --merge" in commands(template["4"])
    assert "git branch -d <branch>" in commands(template["5"])


class TestTheParser:
    """The two helpers, on text built here, so a drift of the kind item 135 found fails."""

    _LANE = (
        "## Branch close-out checklist\n\n"
        "0. Sweep.\n"
        "1. Gate: `python -m scripts.gate`. Cite `python -m scripts.gate --result`.\n"
        "2. Handoff.\n3. Commit.\n4. Land: `gh pr merge <n> --merge`.\n5. Prune.\n"
    )

    def test_the_old_drift_is_caught(self) -> None:
        drifted = self._LANE.replace(
            "1. Gate: `python -m scripts.gate`. Cite `python -m scripts.gate --result`.",
            "1. Gate: `ruff check .` + `mypy .` + `pytest`",
        )
        missing = commands(close_out_steps(drifted)["1"]) - commands(
            close_out_steps(self._LANE)["1"]
        )
        assert missing == {"ruff check .", "mypy .", "pytest"}

    def test_a_command_moved_to_another_step_is_caught(self) -> None:
        moved = self._LANE.replace("5. Prune.", "5. Prune: `gh pr merge <n> --merge`.")
        assert commands(close_out_steps(moved)["5"]) - commands(
            close_out_steps(self._LANE)["5"]
        ) == {"gh pr merge <n> --merge"}

    def test_a_command_wrapped_over_two_lines_is_one_command(self) -> None:
        wrapped = "1. Run `python scripts/verify_doc_template.py a.md\n   b.md --event generated`."
        assert commands(wrapped) == {
            "python scripts/verify_doc_template.py a.md b.md --event generated"
        }

    def test_a_path_or_a_name_in_a_code_span_is_not_a_command(self) -> None:
        assert commands("See `docs/dev/prov/SPEC.md` and `main` and `consumed`.") == set()

    def test_the_section_ends_at_the_next_heading(self) -> None:
        text = self._LANE + "\n## Another section\n\n1. `git push --force`\n"
        assert "git push --force" not in commands(close_out_steps(text)["5"])
        assert list(close_out_steps(text)) == EXPECTED_STEPS
