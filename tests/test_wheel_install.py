"""The built wheel must work once installed (item 198).

`tests/test_packaging.py` checks the packaging configuration from inside the checkout. This file
builds the real wheel and checks it from outside: a wheel from `main` at `14b3352` shipped without
the Alembic configuration (`init_db` failed with "No 'script_location' key found"), without the
cover-letter shell, and with a `minicheck @ git+https` requirement that PyPI's upload server
rejects. Evidence: `docs/dev/diagnosis/wheel-install.md`.

One build, shared by every test here. It runs with `--no-build-isolation`, so it needs no network
and skips when `setuptools` is not importable. CI also installs the wheel into a fresh
environment and runs the same smoke (`ci.yml`, "Wheel build + install smoke").
"""

from __future__ import annotations

import importlib.util
import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest

from scripts import wheel_smoke

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[Path, Path]]:
    """`(wheel, work_dir)` for one wheel built from the tracked files of this checkout."""
    if importlib.util.find_spec("setuptools") is None:
        pytest.skip("setuptools is not importable; the no-network wheel build needs it")
    if shutil.which("git") is None:
        pytest.skip("git is not on PATH; the build copies the tracked files")
    work = tmp_path_factory.mktemp("wheel-smoke")
    yield wheel_smoke.build_wheel(work), work


def test_the_installed_wheel_sets_up_its_database_and_serves(built: tuple[Path, Path]) -> None:
    wheel, work = built
    assert wheel_smoke.check_unpacked(wheel, work) == []


def test_no_requirement_carries_a_direct_url(built: tuple[Path, Path]) -> None:
    wheel, _ = built
    assert wheel_smoke.url_requirements(wheel_smoke.wheel_requires(wheel)) == []


def test_nothing_but_the_bundled_personas_and_the_letter_shell_ships(
    built: tuple[Path, Path],
) -> None:
    wheel, _ = built
    assert wheel_smoke.stray_personas(wheel) == []


class TestUrlRequirementDetection:
    """The detector itself, with no build."""

    def test_a_url_requirement_is_found_even_behind_an_extra_marker(self) -> None:
        reqs = [
            "flask>=3.0",
            'minicheck @ git+https://example.invalid/x.git@abc ; extra == "eval-grounding"',
        ]
        assert wheel_smoke.url_requirements(reqs) == [reqs[1]]

    def test_an_at_sign_inside_a_marker_is_not_a_url_requirement(self) -> None:
        assert (
            wheel_smoke.url_requirements(['x>=1 ; python_version >= "3.11" and extra == "a @ b"'])
            == []
        )
