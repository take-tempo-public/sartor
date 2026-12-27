"""Run-size flags of the eval runner: `--eval`, `--group`, `--affected-by`, `--full` (item 184, design 5.2).

LLM-free: every run is stubbed, and `_get_client` raises wherever a flag must not need one. The point under
test is that a selection never reads as more than it evaluated: a kind with no eval yet, or one the chosen
mode does not call, is named, and a run that leaves such a kind out does not exit 0.

Bodies are untyped like the rest of tests/.
"""

from __future__ import annotations

from collections import Counter
from unittest.mock import MagicMock

import pytest

from evals import eval_catalog as cat
from evals import runner
from tests.test_eval_spend import SRE_EDIT_TARGET, _boom, _Fired, _wire


def _calls(entries):
    return {e.call for e in entries}


# ---------- which kinds a flag names ------------------------------------------------------------


def test_eval_names_one_kind_and_parses_only_its_file(monkeypatch):
    parsed = []
    real = cat._read_toml
    monkeypatch.setattr(cat, "_read_toml", lambda p: (parsed.append(p.name), real(p))[1])
    assert _calls(cat.select(call="clarify")) == {"clarify"}
    assert parsed == ["clarify.toml"]


def test_group_names_every_kind_that_lists_it():
    assert _calls(cat.select(group="analyze-clarify")) == {
        "analyze_extraction",
        "analyze_synthesis",
        "clarify",
        "iterate_clarify",
    }


@pytest.mark.parametrize("name", ["SYSTEM_PROMPT", "analyzer.SYSTEM_PROMPT"])
def test_affected_by_names_the_kinds_that_send_that_prompt_and_no_look_alike(name):
    # CLARIFY_SYSTEM_PROMPT ends with the same words and must not match.
    assert _calls(cat.select(prompt=name)) == {
        "analyze_synthesis",
        "generate",
        "generate_cover_letter",
    }


def test_full_names_every_kind():
    assert _calls(cat.select(full=True)) == set(cat.names())


@pytest.mark.parametrize(
    ("kwargs", "fragment"),
    [
        ({"call": "no_such_kind"}, "no_such_kind"),
        ({"group": "no-such-group"}, "analyze-clarify"),  # the message lists the known groups
        ({"group": "sentinel"}, "sentinel"),  # a real group with no member yet
        ({"prompt": "NO_SUCH_PROMPT"}, "NO_SUCH_PROMPT"),
        ({}, "exactly one"),
        ({"call": "clarify", "full": True}, "exactly one"),
    ],
)
def test_a_selection_that_names_nothing_is_an_error_never_an_empty_list(kwargs, fragment):
    with pytest.raises(cat.CatalogError, match=fragment):
        cat.select(**kwargs)


# ---------- what of it can run ------------------------------------------------------------------


def _resolve(mode="generate", has_seed=False, **kwargs):
    return runner.resolve_selection(cat.select(**kwargs), mode=mode, has_seed=has_seed)


def test_a_covered_kind_resolves_to_its_own_cases_and_rubrics():
    sel = _resolve(call="clarify")
    entry = cat.load("clarify")
    assert [f"synthetic/{p.name}" for p in sel.cases] == sorted(entry.cases)
    assert [r.stem for r in sel.rubrics] == ["clarification_quality"]
    assert sel.suite == "synthetic"
    assert sel.runnable == ("clarify",) and not sel.missing and not sel.exempt


def test_a_group_runs_what_it_can_and_names_the_rest_with_the_work_item():
    sel = _resolve(group="analyze-clarify")
    assert sel.runnable == ("clarify", "iterate_clarify")
    assert set(sel.missing) == {"analyze_extraction", "analyze_synthesis"}
    assert all("184" in why for why in sel.missing.values())


def test_a_kind_the_mode_does_not_call_is_missing_not_covered():
    sel = _resolve(group="generate-letter")
    assert sel.runnable == ("generate",)
    assert "assemble" in sel.missing["generate_cover_letter"]
    other = _resolve(group="generate-letter", mode="assemble", has_seed=True)
    assert other.runnable == ("generate_cover_letter",)
    assert [r.stem for r in other.rubrics] == ["grounding", "tone"]
    assert "generate" in other.missing


def test_an_exempt_kind_is_named_but_is_not_missing():
    sel = _resolve(full=True)
    assert sel.exempt == ("dataset_author",)
    assert "dataset_author" not in sel.missing
    assert set(sel.runnable) | set(sel.missing) | set(sel.exempt) == set(cat.names())


@pytest.mark.parametrize("kwargs", [{"call": "recommend"}, {"group": "compose"}])
def test_a_selection_with_nothing_to_run_is_refused(kwargs):
    with pytest.raises(ValueError, match="185"):
        _resolve(**kwargs)


def _entry(**changes):
    base = cat.load("clarify")
    return cat.CatalogEntry(**{**base.__dict__, **changes})


@pytest.mark.parametrize(
    "case",
    [
        "synthetic/no-such-fixture",
        "nowhere/pm-senior",
        "synthetic/../real",
        "pm-senior",
        "synthetic/",
    ],
)
def test_an_unknown_case_is_an_error_and_never_dropped(case):
    entry = _entry(cases=("synthetic/pm-senior", case))
    with pytest.raises(ValueError, match="case"):
        runner.resolve_selection([entry], mode="generate", has_seed=False)


def test_a_case_that_will_not_load_is_an_error():
    entry = _entry(cases=("synthetic/corpus",))  # has no jd.txt
    with pytest.raises(ValueError, match="synthetic/corpus"):
        runner.resolve_selection([entry], mode="generate", has_seed=False)


def test_an_unknown_rubric_is_an_error():
    with pytest.raises(ValueError, match="no_such_rubric"):
        runner.resolve_selection(
            [_entry(rubrics=("no_such_rubric",))], mode="generate", has_seed=False
        )


def test_cases_from_two_suites_are_refused_because_a_run_carries_one_suite_label():
    golden = f"golden-v1/{next(p for p in sorted(runner.GOLDEN_DIR.iterdir()) if p.is_dir()).name}"
    entry = _entry(cases=("synthetic/pm-senior", golden))
    with pytest.raises(ValueError, match="one suite"):
        runner.resolve_selection([entry], mode="assemble", has_seed=True)


# ---------- main(): flags, exit codes, no client ------------------------------------------------


@pytest.fixture
def no_run(monkeypatch):
    monkeypatch.setattr(runner, "_get_client", _boom)
    monkeypatch.setattr(runner, "run_suite", _boom)


@pytest.fixture
def fake_run(monkeypatch):
    """`run_suite` replaced by a recorder; set `.result` for the outcome."""

    class Fake:
        def __init__(self):
            self.kwargs = {}
            self.result = runner.EvalRunResult(0, None, 1, 0, [], [])

    fake = Fake()

    def run_suite(**kwargs):
        fake.kwargs = kwargs
        return fake.result

    monkeypatch.setattr(runner, "run_suite", run_suite)
    monkeypatch.setattr(runner, "_get_client", _boom)
    return fake


def test_a_complete_selection_exits_0_and_forwards_its_cases_and_rubrics(fake_run):
    assert runner.main(["--eval", "clarify"]) == 0
    assert [p.name for p in fake_run.kwargs["cases"]] == [
        "data-scientist-junior",
        "pm-senior",
        "sre-mid-level",
    ]
    assert [p.stem for p in fake_run.kwargs["rubrics"]] == ["clarification_quality"]
    assert fake_run.kwargs["suite"] == "synthetic"


@pytest.mark.parametrize(
    "argv", [["--group", "analyze-clarify"], ["--affected-by", "SYSTEM_PROMPT"], ["--full"]]
)
def test_a_passing_run_that_left_a_kind_out_does_not_exit_0(fake_run, argv, capsys):
    assert runner.main(argv) == runner.EXIT_INCOMPLETE == 5
    assert "Not evaluated" in capsys.readouterr().out


@pytest.mark.parametrize("code", [2, 4])
def test_a_failing_or_capped_run_keeps_its_own_exit_code(fake_run, code):
    fake_run.result = runner.EvalRunResult(code, None, 0, 1, [], [])
    assert runner.main(["--full"]) == code


def test_the_estimate_prices_the_selection_and_builds_nothing(no_run, capsys):
    assert runner.main(["--eval", "clarify", "--estimate"]) == 0
    out = capsys.readouterr().out
    assert "finished document" in out  # the whole pipeline runs: said, not implied
    grade = next(line for line in out.splitlines() if line.startswith("judge_grade "))
    assert grade.split()[1] == "3"  # one rubric on three cases, not all seven


def test_the_cap_applies_to_a_selection(no_run):
    assert runner.main(["--eval", "clarify", "--max-spend", "0.0001"]) == runner.EXIT_OVER_BUDGET


@pytest.mark.parametrize(
    "argv",
    [
        ["--eval", "no_such_kind"],
        ["--eval", "recommend"],
        ["--group", "sentinel"],
        ["--affected-by", "NO_SUCH_PROMPT"],
        ["--eval", "generate_cover_letter"],  # generate mode never calls it
        ["--eval", "generate_cover_letter", "--mode", "assemble"],  # and assemble needs a seed
    ],
)
@pytest.mark.parametrize("extra", [[], ["--estimate"]])
def test_a_selection_that_cannot_run_exits_1_before_a_client(no_run, argv, extra):
    assert runner.main([*argv, *extra]) == 1


@pytest.mark.parametrize(
    "argv",
    [
        ["--eval", "clarify", "--full"],
        ["--eval", "clarify", "--group", "compose"],
        ["--full", "--suite", "synthetic"],  # given explicitly, even at its default value
        ["--full", "--subset", "full"],
        ["--eval", "clarify", "--fixture", "pm-senior"],
    ],
)
def test_flags_that_select_two_different_things_are_refused(no_run, argv, capsys):
    with pytest.raises(SystemExit) as exc:
        runner.main(argv)
    assert exc.value.code == 2
    err = capsys.readouterr().err  # an unknown flag also exits 2, so the message is what counts
    assert "not allowed with" in err or "cannot be combined" in err


def test_list_narrows_to_the_selection_including_kinds_that_cannot_run(no_run, capsys):
    assert runner.main(["--affected-by", "SYSTEM_PROMPT", "--list"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert {line.split()[0] for line in lines[1:]} == {
        "analyze_synthesis",
        "generate",
        "generate_cover_letter",
    }


def test_without_the_flags_run_suite_gets_no_selection(fake_run):
    assert runner.main([]) == 0
    assert "cases" not in fake_run.kwargs and "rubrics" not in fake_run.kwargs
    assert fake_run.kwargs["suite"] == "synthetic" and fake_run.kwargs["subset"] == "full"


# ---------- run_suite honours it ----------------------------------------------------------------


def test_a_stubbed_run_makes_exactly_the_calls_the_selection_plans(monkeypatch, tmp_path):
    fired = _Fired()
    _wire(monkeypatch, tmp_path, fired, generate_resume=f"- Reduced {SRE_EDIT_TARGET}\n")
    sel = _resolve(call="iterate_clarify")
    runner.run_suite(
        suite=sel.suite,
        cases=sel.cases,
        rubrics=sel.rubrics,
        out_dir=tmp_path,
        client=MagicMock(),
    )
    planned, _, _ = runner._call_plan(sel.cases, sel.rubrics, mode="generate", seed_mode=False)
    assert fired.counts == Counter(planned)
    assert planned["iterate_clarify"] == 1 and planned["analyze_synthesis"] == 1


@pytest.mark.parametrize("empty", ["cases", "rubrics"])
def test_run_suite_refuses_an_empty_explicit_selection(empty, tmp_path):
    kwargs = {"cases": _synthetic_cases(), "rubrics": runner._select_rubrics("smoke"), empty: []}
    with pytest.raises(ValueError, match="empty"):
        runner.run_suite(**kwargs, out_dir=tmp_path, client=MagicMock())


def _synthetic_cases():
    return [runner.FIXTURES_DIR / "synthetic" / "pm-senior"]
