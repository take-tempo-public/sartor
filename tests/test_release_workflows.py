"""The two publish workflows cannot publish by accident (release-readiness review, 2026-12-08).

Neither `release.yml` nor `docker.yml` has ever run, and no pull-request check executes them, so
nothing would notice a guard going missing. These tests read the workflow files and pin the
guards that keep a rehearsal from becoming a release:

* `release.yml`'s PyPI job runs only for a pushed `v*` tag. Before this, a manual dispatch would
  have published to the real index with the version check skipped.
* TestPyPI is reachable only by an explicit dispatch input.
* `docker.yml` pushes only for a tag, and tags `latest` only for a final release.
* `docs/dev/releasing.md` never tells the maintainer to push every tag at once: GitHub creates no
  workflow event when more than three tags are pushed together, and the clone holds older tags.

They pin text and structure. They do not prove the workflows run: the first real execution is
still unverified (`docs/dev/releasing.md`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = REPO_ROOT / ".github" / "workflows"


def _workflow(name: str) -> dict[Any, Any]:
    data = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _triggers(wf: dict[Any, Any]) -> dict[str, Any]:
    # YAML 1.1 reads the bare key `on` as the boolean True.
    on = wf.get("on", wf.get(True))
    assert isinstance(on, dict)
    return on


def _steps_text(job: dict[str, Any]) -> str:
    return "\n".join(str(step.get("run", "")) for step in job["steps"])


class TestReleaseWorkflow:
    def test_pypi_publish_runs_only_for_a_pushed_version_tag(self) -> None:
        job = _workflow("release.yml")["jobs"]["publish"]
        cond = str(job.get("if", ""))
        assert "github.event_name == 'push'" in cond, cond
        assert "startsWith(github.ref, 'refs/tags/v')" in cond, cond
        assert job["environment"] == "pypi"

    def test_testpypi_publish_needs_an_explicit_dispatch_choice(self) -> None:
        wf = _workflow("release.yml")
        target = _triggers(wf)["workflow_dispatch"]["inputs"]["target"]
        assert target["type"] == "choice"
        assert target["default"] == "none"
        assert set(target["options"]) == {"none", "testpypi"}

        job = wf["jobs"]["publish-testpypi"]
        cond = str(job.get("if", ""))
        assert "github.event_name == 'workflow_dispatch'" in cond, cond
        assert "inputs.target == 'testpypi'" in cond, cond
        assert job["environment"] == "testpypi"
        publish_step = job["steps"][-1]
        assert publish_step["with"]["repository-url"] == "https://test.pypi.org/legacy/"

    def test_both_publish_jobs_use_the_same_pinned_action(self) -> None:
        jobs = _workflow("release.yml")["jobs"]
        pins = {jobs[name]["steps"][-1]["uses"] for name in ("publish", "publish-testpypi")}
        assert len(pins) == 1, pins
        (pin,) = pins
        assert pin.startswith("pypa/gh-action-pypi-publish@")
        assert len(pin.split("@", 1)[1]) == 40, "pin the action to a full commit SHA"

    def test_the_version_policy_check_runs_on_every_trigger(self) -> None:
        steps = _workflow("release.yml")["jobs"]["build"]["steps"]
        unconditional = [
            s for s in steps if "scripts.release_version" in str(s.get("run", "")) and "if" not in s
        ]
        assert unconditional, "the D-7 version check must not be skipped on a manual dispatch"

    def test_the_build_runs_the_install_smoke(self) -> None:
        build = _workflow("release.yml")["jobs"]["build"]
        assert "scripts.wheel_smoke --installed" in _steps_text(build)


class TestContainerWorkflow:
    def test_the_image_is_pushed_only_for_a_tag(self) -> None:
        steps = _workflow("docker.yml")["jobs"]["image"]["steps"]
        build_push = next(s for s in steps if "build-push-action" in str(s.get("uses", "")))
        assert "github.event_name == 'push'" in str(build_push["with"]["push"])

    def test_latest_is_only_for_a_final_release(self) -> None:
        steps = _workflow("docker.yml")["jobs"]["image"]["steps"]
        meta = next(s for s in steps if "metadata-action" in str(s.get("uses", "")))
        latest = [ln for ln in str(meta["with"]["tags"]).splitlines() if "value=latest" in ln]
        assert len(latest) == 1, latest
        assert "enable=" in latest[0], latest[0]
        assert "contains(github.ref_name, '-')" in latest[0], latest[0]


class TestReleasingRunbook:
    def test_it_never_says_to_push_every_tag(self) -> None:
        text = (REPO_ROOT / "docs" / "dev" / "releasing.md").read_text(encoding="utf-8")
        # The flag must not appear anywhere, command or prose: the runbook describes the
        # hazard in words ("never push every tag at once") so no reader copies the spelling.
        # (`git ls-remote --tags` is a read and is fine.)
        assert "push --tags" not in text
        assert "push origin --tags" not in text
        assert "git push origin v" in text, "the runbook must show pushing one tag by name"

    def test_it_no_longer_describes_the_removed_gate_step(self) -> None:
        text = (REPO_ROOT / "docs" / "dev" / "releasing.md").read_text(encoding="utf-8")
        assert "delete the `GATE`" not in text
        assert "TestPyPI" in text
