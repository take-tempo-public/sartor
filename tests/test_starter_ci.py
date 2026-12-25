"""The CI jobs that run each starter's tests on the starter's own system (item 216).

The jobs themselves show that the starters work there. This pins what would let one stay green
without showing it: a system dropped, tests that all skip, a failure let through.
"""

from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

from tests.starters import harness

REPO_ROOT = Path(__file__).resolve().parent.parent


def _job() -> dict[str, Any]:
    text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    job = yaml.safe_load(text)["jobs"]["starters"]
    assert isinstance(job, dict)
    return job


def _runs() -> list[str]:
    return [str(step["run"]) for step in _job()["steps"] if "run" in step]


def test_each_starter_runs_on_its_own_systems():
    rows = _job()["strategy"]["matrix"]["include"]
    found = {(row["os"].partition("-")[0], row["tests"], row["script"]) for row in rows}
    assert found == {
        ("windows", "tests/test_starter_windows.py", "starters/sartor-windows.ps1"),
        ("macos", "tests/test_starter_unix.py", "starters/sartor-unix.sh"),
        ("ubuntu", "tests/test_starter_unix.py", "starters/sartor-unix.sh"),
    }
    assert all((REPO_ROOT / row[name]).is_file() for row in rows for name in ("tests", "script"))
    assert len({row["system"] for row in rows}) == 3  # the name each check has


def test_no_failure_is_let_through_and_none_hides_another():
    job = _job()
    assert job["strategy"]["fail-fast"] is False
    assert 15 <= job["timeout-minutes"] <= 60
    for part in (job, *job["steps"]):
        assert "if" not in part
        assert "continue-on-error" not in part
    assert "permissions" not in job, "the workflow's read-only token is enough"
    assert "--reruns" not in " ".join(_runs())


def test_a_missing_shell_fails_the_job(monkeypatch):
    assert _job()["env"]["SARTOR_TESTS_MUST_RUN"] == "1"
    monkeypatch.setenv("SARTOR_TESTS_MUST_RUN", "1")
    with pytest.raises(pytest.fail.Exception):
        harness.cannot_run("no shell")
    monkeypatch.delenv("SARTOR_TESTS_MUST_RUN")
    with pytest.raises(pytest.skip.Exception):
        harness.cannot_run("no shell")


def test_the_starter_is_broken_on_purpose_and_that_is_noticed():
    """The words the job changes must be in both starters, or it would break nothing."""
    whole, broken = _runs()[-2:]
    assert "matrix.tests" in whole and "tests/test_starter_contract.py" in whole
    old = re.findall(r"s/(.+?)/.+?/g", broken)
    assert len(old) == 1
    for script in ("sartor-windows.ps1", "sartor-unix.sh"):
        assert old[0] in (REPO_ROOT / "starters" / script).read_text("ascii")
    assert "test_the_whole_way_from_nothing" in broken
    assert '"$code" -ne 1' in broken


def test_what_it_installs_is_what_the_package_declares():
    """It installs a few packages, not the app, so nothing else keeps their ranges the same."""
    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8"))
    declared = set(data["project"]["optional-dependencies"]["dev"])
    wanted = re.findall(r'"([^"]+)"', _runs()[0])
    assert len(wanted) >= 3
    assert set(wanted) <= declared


def test_actions_are_pinned_by_commit():
    uses = [step["uses"] for step in _job()["steps"] if "uses" in step]
    assert uses
    assert all(len(use.split("@", 1)[1]) == 40 for use in uses)


@pytest.mark.skipif(os.name == "nt", reason="a link needs a right most Windows accounts lack")
def test_the_search_for_the_key_does_not_follow_links(tmp_path):
    outside = tmp_path / "outside"
    outside.write_text(harness.SECRET, "utf-8")
    (tmp_path / "test").mkdir()
    engine = harness.StandIn(tmp_path / "test")
    (engine.root / "link").symlink_to(outside)
    assert engine.secret_seen_in() == []
