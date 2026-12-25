"""CI builds the container image and checks it (item 145), and the check can fail.

`tests/image_check.py` needs a container engine, so only CI's `image-check` job runs it whole. These
tests need none. They pin the job, and they show the check refusing a bad image: a check that says
yes to everything would look the same in CI as one that works.
"""

from __future__ import annotations

import json
import re
import subprocess
import tomllib
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

import pytest
import yaml
from packaging.requirements import Requirement

from scripts import image_constraints
from scripts.image_constraints import ConstraintsError
from tests import image_check
from tests.image_check import CheckFailed

REPO_ROOT = Path(__file__).resolve().parent.parent

GOOD_FACTS: dict[str, Any] = {
    "uid": 10001,
    "index_files": ["chunks.json", "embeddings.npy", "manifest.json", "model", "shipped_files.txt"],
    "chunks": 10178,
    "listed": 1370,
    "hits": {"wiki": 21, "git": 20, "session": 0, "vector": 20},
    "leaked": [],
    "installed": {"Pillow": "13.0.0", "pip": "26.3.1", "sartor": "1.0.9"},
}
PINS = {"pillow": "13.0.0", "pip": "26.3.1"}


def _job() -> dict[str, Any]:
    text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    job = yaml.safe_load(text)["jobs"]["image-check"]
    assert isinstance(job, dict)
    return job


class TestTheJob:
    def test_it_has_the_name_branch_protection_will_use(self) -> None:
        """Renaming a required check blocks every pull request until the setting follows."""
        assert _job()["name"] == "Container image: build, start, PDF, data"

    def test_it_plants_then_builds_then_checks_the_same_image(self) -> None:
        runs = [str(step["run"]).strip() for step in _job()["steps"] if "run" in step]
        assert runs[:3] == [
            "python3 -m tests.image_check plant .",
            "docker build --platform linux/amd64 --tag sartor:ci .",
            "python3 -m tests.image_check check sartor:ci",
        ]

    def test_nothing_lets_a_failure_through(self) -> None:
        job = _job()
        assert "if" not in job
        assert "continue-on-error" not in job
        for step in job["steps"][:4]:
            assert "if" not in step, step
            assert "continue-on-error" not in step, step

    def test_it_has_a_time_limit_and_no_write_permission(self) -> None:
        job = _job()
        assert 20 <= job["timeout-minutes"] <= 60
        assert "permissions" not in job, "the workflow's read-only token is enough"

    def test_actions_are_pinned_by_commit(self) -> None:
        for step in _job()["steps"]:
            if "uses" in step:
                assert len(step["uses"].split("@", 1)[1]) == 40, step["uses"]


class TestTheImageBuild:
    def test_the_library_playwrights_node_needs_is_installed_before_it_runs(self) -> None:
        """The job's first run (51773069232): node would not start without libatomic.so.1."""
        text = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
        library = text.find("apt-get install -y --no-install-recommends libatomic1 ")
        assert library != -1, "the Dockerfile does not install libatomic1"
        assert library < text.index("python -m playwright install")

    def test_every_pip_install_reads_the_constraints_file(self) -> None:
        """Item 255: with ranges alone, a new release can stop an unchanged commit from building."""
        text = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
        code = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
        installs = [part for part in re.split(r"&&|\n(?=[A-Z])", code) if "pip install" in part]
        assert len(installs) == 2, installs
        for command in installs:
            assert f"--constraint {image_constraints.CONSTRAINTS.name}" in command, command

    def test_the_constraints_file_reaches_the_build(self) -> None:
        name = image_constraints.CONSTRAINTS.name
        text = (REPO_ROOT / ".dockerignore").read_text(encoding="utf-8")
        patterns = [ln.strip() for ln in text.splitlines() if ln.strip() and ln[0] not in "#!"]
        assert not [p for p in patterns if fnmatch(name, p.removeprefix("**/"))]

    def test_every_package_the_app_asks_for_is_pinned_inside_its_range(self) -> None:
        """The packages those bring in are judged in the image itself (`probe_failures`)."""
        project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8"))["project"]
        pins = image_constraints.read_pins()
        assert "pip" in pins
        wrong = []
        for line in project["dependencies"]:
            wanted = Requirement(line)
            pinned = pins.get(image_constraints.canonical(wanted.name))
            if pinned is None or pinned not in wanted.specifier:
                wrong.append(f"{line}: pinned {pinned}")
        assert wrong == []


#: Three lines as CI run 51840452833 printed them, the last one shortened.
LOG = """\
image\tUNKNOWN STEP\t2026-12-25T20:02:35Z #12 0.950 Requirement already satisfied: pip in \
/usr/local/lib/python3.13/site-packages (26.1.2)
image\tUNKNOWN STEP\t2026-12-25T20:02:36Z #12 1.797 Successfully installed pip-26.3.1
image\tUNKNOWN STEP\t2026-12-25T20:02:51Z #12 16.48 Successfully installed Pillow-13.0.0 \
pdfminer.six-20260107 pydantic_core-2.50.5 sartor-1.0.9 typing-extensions-4.16.0
"""


class TestTheConstraintsAreRebuilt:
    def test_the_log_gives_every_version_but_the_apps_own(self) -> None:
        assert image_constraints.pins_from_log(LOG) == {
            "pip": "26.3.1",
            "pillow": "13.0.0",
            "pdfminer-six": "20260107",
            "pydantic-core": "2.50.5",
            "typing-extensions": "4.16.0",
        }

    def test_a_pip_that_was_already_the_pinned_one_is_kept(self) -> None:
        log = LOG.replace("Successfully installed pip-26.3.1", "").replace("(26.1.2)", "(26.3.1)")
        assert image_constraints.pins_from_log(log)["pip"] == "26.3.1"

    def test_a_build_that_never_installed_the_app_is_refused(self) -> None:
        with pytest.raises(ConstraintsError, match="did the build get there"):
            image_constraints.pins_from_log(LOG.replace("sartor-1.0.9", ""))

    def test_what_is_written_reads_back(self, tmp_path: Path) -> None:
        path = tmp_path / "x.lock"
        path.write_text(image_constraints.render(PINS, "CI run 1, job 2"), "utf-8")
        assert image_constraints.read_pins(path) == PINS

    @pytest.mark.parametrize("line", ["pillow>=13", "pillow", "pillow==13.*", "-r other.txt"])
    def test_a_line_that_is_not_an_exact_version_is_refused(
        self, tmp_path: Path, line: str
    ) -> None:
        path = tmp_path / "x.lock"
        path.write_text(line + "\n", "utf-8")
        with pytest.raises(ConstraintsError, match="not an exact version"):
            image_constraints.read_pins(path)

    def test_an_unusable_log_leaves_the_file_alone(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        path = tmp_path / "x.lock"
        path.write_text("mine", "utf-8")
        monkeypatch.setattr(image_constraints, "CONSTRAINTS", path)
        monkeypatch.setattr(image_constraints, "fetch_log", lambda _run: ("nothing here", "a run"))
        assert image_constraints.main(["1"]) == 1
        assert path.read_text("utf-8") == "mine"

    def test_it_looks_for_the_job_by_its_real_name(self) -> None:
        assert _job()["name"] == image_constraints.IMAGE_JOB


class TestPlant:
    def test_every_planted_file_is_one_git_ignores(self) -> None:
        """A tracked name would be a file the image may well need."""
        done = subprocess.run(  # noqa: S603 - fixed argv, no shell
            ["git", "check-ignore", "--no-index", *image_check.PLANTED],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert set(done.stdout.split()) == set(image_check.PLANTED)

    def test_it_never_writes_over_a_file(self, tmp_path: Path) -> None:
        (tmp_path / ".env").write_text("mine", "utf-8")
        assert image_check.main(["plant", str(tmp_path)]) == 1
        assert (tmp_path / ".env").read_text("utf-8") == "mine"
        assert [p.name for p in tmp_path.iterdir()] == [".env"]

    def test_it_writes_them_all(self, tmp_path: Path) -> None:
        assert image_check.main(["plant", str(tmp_path)]) == 0
        assert all((tmp_path / rel).is_file() for rel in image_check.PLANTED)


class TestTheContentsAreJudged:
    def test_a_good_image_passes(self) -> None:
        assert image_check.probe_failures(GOOD_FACTS, PINS) == []

    @pytest.mark.parametrize(
        ("change", "says"),
        [
            ({"index_files": ["model"]}, "chunks.json, embeddings.npy, shipped_files.txt"),
            ({"chunks": 0}, "holds no text"),
            ({"listed": 0}, "list of shipped files is empty"),
            ({"hits": {"wiki": 21, "git": 0, "vector": 20}}, "git search finds nothing"),
            ({"hits": {"wiki": 21, "git": 20}}, "vector search finds nothing"),
            ({"leaked": [".env"]}, "must not ship are in the image: .env"),
            ({"uid": 0}, "uid 0"),
            (
                {"installed": {**GOOD_FACTS["installed"], "new_one": "2.0"}},
                "does not pin what the image installed: new-one 2.0",
            ),
            (
                {"installed": {**GOOD_FACTS["installed"], "Pillow": "13.0.1"}},
                "does not pin what the image installed: pillow 13.0.1",
            ),
            ({"installed": {}}, "names no installed package"),
        ],
    )
    def test_each_fault_is_named(self, change: dict[str, Any], says: str) -> None:
        failures = image_check.probe_failures({**GOOD_FACTS, **change}, PINS)
        assert len(failures) == 1
        assert says in failures[0]


class TestTheDataIsCompared:
    BEFORE: dict[str, Any] = {  # noqa: RUF012 - never changed
        "profiles": ["image-check"],
        "roles": [{"company": image_check.COMPANY}],
        "pdf sha256": "aa",
    }

    def test_the_same_data_passes(self) -> None:
        assert image_check.data_failures(self.BEFORE, dict(self.BEFORE)) == []

    @pytest.mark.parametrize("lost", ["profiles", "roles", "pdf sha256"])
    def test_each_loss_is_named(self, lost: str) -> None:
        failures = image_check.data_failures(self.BEFORE, {**self.BEFORE, lost: []})
        assert len(failures) == 1
        assert failures[0].startswith(f"{lost} changed")

    def test_two_empty_answers_are_not_survival(self) -> None:
        empty = {"profiles": [], "roles": [], "pdf sha256": "aa"}
        assert len(image_check.data_failures(empty, dict(empty))) == 2


class FakeDocker:
    """Answers `image_check.engine`'s commands and keeps them."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, ...]] = []
        self.state = "running healthy"
        self.exit_code = "0"
        self.volumes = ""

    def __call__(self, *args: str, stdin: bytes | None = None) -> str:
        self.calls.append(args)
        if args[0] == "run" and "--rm" in args:
            return "IMAGE_PROBE=" + json.dumps(GOOD_FACTS) + "\n"
        if args[0] == "inspect":
            return self.exit_code if "ExitCode" in args[2] else self.state
        if args[0] == "volume":
            return self.volumes
        if args[0] == "exec":
            return image_check.PDF_WORD
        return ""


@pytest.fixture
def docker(monkeypatch: pytest.MonkeyPatch) -> FakeDocker:
    fake = FakeDocker()

    def http(method: str, path: str, body: dict[str, Any] | None = None) -> bytes:
        if path == "/api/users":
            return json.dumps([image_check.USER]).encode()
        if path.endswith("/experiences"):
            return json.dumps([{"company": image_check.COMPANY}]).encode()
        if path == "/api/download-edited":
            return b'{"download_url": "/api/download/image-check/resume.pdf"}'
        return b"%PDF-1.4"

    monkeypatch.setattr(image_check, "engine", fake)
    monkeypatch.setattr(image_check, "http", http)
    monkeypatch.setattr(image_check, "read_pins", lambda: PINS)
    return fake


class TestTheOrder:
    def test_a_new_container_gets_the_same_volume(self, docker: FakeDocker) -> None:
        assert image_check.main(["check", "sartor:ci"]) == 0
        steps = [c for c in docker.calls if c[0] in ("run", "stop", "rm") and "--rm" not in c]
        assert [c[0] for c in steps] == ["run", "stop", "rm", "run"]
        assert steps[0] == steps[3]
        assert "sartor-image-check-data:/data" in steps[0]
        assert "127.0.0.1:5000:5000" in steps[0], "the port must stay on this machine"

    def test_the_contents_are_read_with_no_network(self, docker: FakeDocker) -> None:
        image_check.main(["check", "sartor:ci"])
        assert docker.calls[0][:5] == ("run", "--rm", "-i", "--network", "none")

    def test_a_container_that_dies_is_not_waited_for(self, docker: FakeDocker) -> None:
        docker.state = "exited unhealthy"
        with pytest.raises(CheckFailed, match="exited unhealthy"):
            image_check.run_check("sartor:ci")

    def test_an_app_that_has_to_be_killed_fails(self, docker: FakeDocker) -> None:
        docker.exit_code = "137"
        with pytest.raises(CheckFailed, match="exit code 137"):
            image_check.run_check("sartor:ci")

    def test_a_used_volume_is_refused(self, docker: FakeDocker) -> None:
        docker.volumes = image_check.VOLUME
        with pytest.raises(CheckFailed, match="already exists"):
            image_check.run_check("sartor:ci")

    def test_a_blank_pdf_fails(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(image_check, "engine", lambda *_args, **_kwargs: "")
        with pytest.raises(CheckFailed, match="does not contain"):
            image_check.check_pdf(b"%PDF-1.4")
