"""`docs/user/install.md` says what the starters do, in their own words (item 145).

The guide holds a pasted line for each starter, their commands, and messages a person may see. Each
is checked against `docs/dev/starters.md` and `pyproject.toml`, so a change there that forgets the
guide fails here. The two lines are also run, with a server on this computer in place of GitHub.
That proves what the line does, not that a real download is let through by Windows or macOS.
"""

# ruff: noqa: S603 - the programs run here are the system's shells, on lines from this repo's guide
from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
from collections.abc import Iterator
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from scripts import release_version
from tests.starters import contract
from tests.starters.harness import posix_shell

GUIDE = contract.REPO_ROOT / "docs" / "user" / "install.md"
ADDRESS = re.compile(
    r"https://github\.com/take-tempo-public/sartor/releases/download/v([^/\s\"]+)/([\w.-]+)"
)
STARTERS = {"powershell": "sartor-windows.ps1", "bash": "sartor-unix.sh"}


def lines() -> dict[str, str]:
    """The pasted line for each kind of window: every fenced line that downloads a starter."""
    text = GUIDE.read_text(encoding="utf-8")
    fences = re.findall(r"(?m)^ *```(\w+)\n(.*?)^ *```", text, flags=re.DOTALL)
    found = [(kind, body.strip()) for kind, body in fences if ADDRESS.search(body)]
    assert len(found) == len(dict(found)), "one line for each kind of window"
    return dict(found)


def table(heading: str) -> list[list[str]]:
    """The body rows of the table under `### heading`."""
    _, found, rest = GUIDE.read_text(encoding="utf-8").partition(f"\n### {heading}\n")
    assert found, f"the guide has no section {heading!r}"
    rows = [row for row in re.split(r"\n#", rest)[0].splitlines() if row.startswith("|")]
    return [[cell.strip() for cell in row.strip("|").split("|")] for row in rows[2:]]


def address_in(line: str) -> tuple[str, str]:
    """The version and the file name that `line` downloads."""
    found = ADDRESS.search(line)
    assert found
    return found[1], found[2]


def test_there_is_one_line_for_each_starter():
    assert {kind: address_in(line)[1] for kind, line in lines().items()} == STARTERS
    for name in STARTERS.values():
        assert (contract.REPO_ROOT / "starters" / name).is_file()


@pytest.mark.parametrize("kind", STARTERS)
def test_a_line_names_the_packages_version(kind):
    version = address_in(lines()[kind])[0]
    assert release_version.tag_matches_package(f"v{version}", release_version.package_version())


def test_the_commands_are_the_starters():
    page = contract.PAGE.read_text(encoding="utf-8").partition("\n## Running a starter\n")[2]
    commands = re.findall(r"(?m)^\| `([a-z]+)(?: <file>)?` \|", page.partition("\n## ")[0])
    assert len(commands) > 1
    told = [re.sub(r"\W.*", "", row[0].strip("`")) for row in table("The commands")]
    assert sorted(told) == sorted(set(commands) - {"menu"})


def test_the_messages_are_the_starters():
    patterns = [message.pattern() for message in contract.messages().values()]
    quoted = [row[0].strip("`") for row in table("What the window may say")]
    assert quoted
    assert [words for words in quoted if not any(p.fullmatch(words) for p in patterns)] == []


def test_the_floors_are_the_starters():
    """In the needs table, and in the example of the message a person sees below one."""
    text = GUIDE.read_text(encoding="utf-8")
    needs = {
        name.lower(): words
        for name, words in re.findall(r"(?m)^\| \*\*(Windows|macOS)\*\* \| (.+) \|$", text)
    }
    floors = {system: words for system, (_, words) in contract.floors().items()}
    assert needs.keys() == floors.keys()
    assert [words for system, words in floors.items() if words not in needs[system]] == []
    told = re.findall(r"`Sartor needs (.+?) or newer\.", text)
    assert told
    assert set(told) <= set(floors.values())


README = contract.REPO_ROOT / "README.md"
PACKAGE_INDEX = re.compile(
    r"\b(?:pip3? install|pipx (?:install|run)|uvx|uv (?:tool install|tool run|pip install|add))"
    r"(?: -\S+)* [\"']?sartor\b"
)
IMAGE_WITHOUT_VERSION = re.compile(r"ghcr\.io/take-tempo-public/sartor(?!:v?\d|@sha256:)")


@pytest.mark.parametrize(
    "unwanted", [PACKAGE_INDEX, IMAGE_WITHOUT_VERSION], ids=["package-index", "no-version"]
)
def test_the_readme_offers_no_other_install(unwanted):
    """Sartor is one container image with a version (owner, 2026-12-18), and is not on PyPI."""
    text = " ".join(README.read_text(encoding="utf-8").split())
    assert unwanted.findall(text) == []


@pytest.mark.parametrize(
    "words", ["pip install sartor", "pip3 install -U sartor", "uvx sartor", "pipx run 'sartor'"]
)
def test_an_install_from_the_package_index_is_recognised(words):
    assert PACKAGE_INDEX.search(words)
    assert not PACKAGE_INDEX.search("git clone the-address/sartor cd sartor pip install -e .")


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture
def server(tmp_path: Path) -> Iterator[Path]:
    """The folder that a server on this computer hands out; its address is in `address`."""
    folder = tmp_path / "server"
    folder.mkdir()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(folder)))
    (tmp_path / "address").write_text(f"http://127.0.0.1:{httpd.server_port}", "utf-8")
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield folder
    httpd.shutdown()
    httpd.server_close()
    thread.join()


def paste(kind: str, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    """Run the guide's line in its shell, with one line of input waiting for the starter."""
    shell = shutil.which("powershell") if kind == "powershell" else posix_shell()
    if shell is None:
        pytest.skip(f"needs {kind}")
    address = (tmp_path / "address").read_text("utf-8")
    line = ADDRESS.sub(lambda found: f"{address}/{found[2]}", lines()[kind])
    temp = tmp_path / "temp"
    temp.mkdir(exist_ok=True)
    env = {**os.environ, "TEMP": str(temp), "TMP": str(temp), "TMPDIR": temp.as_posix()}
    # Beside Git's `sh` are the tools it needs; they go before Windows' own of the same name.
    env["PATH"] = os.pathsep.join([str(Path(shell).parent), env.get("PATH", "")])
    script = tmp_path / ("line.ps1" if kind == "powershell" else "line.sh")
    script.write_text(line + "\n", "utf-8", newline="\n")
    before = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File"] if kind == "powershell" else []
    return subprocess.run(
        [shell, *before, str(script)],
        input="typed\n",
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=False,
    )


SAYS_WHAT_IT_READ = {
    "powershell": "Write-Output ('got ' + [Console]::In.ReadLine())\n",
    "bash": 'read -r answer\nprintf "got %s\\n" "$answer"\n',
}


@pytest.mark.parametrize("kind", STARTERS)
def test_a_line_runs_what_it_fetched_and_leaves_the_answers_alone(kind, server, tmp_path):
    (server / STARTERS[kind]).write_text(SAYS_WHAT_IT_READ[kind], "utf-8", newline="\n")
    done = paste(kind, tmp_path)
    assert "got typed" in done.stdout, done.stderr


@pytest.mark.parametrize("kind", STARTERS)
def test_a_line_runs_nothing_when_the_download_fails(kind, server, tmp_path):
    """Also not a starter that an earlier paste left behind."""
    script = server / STARTERS[kind]
    script.write_text(SAYS_WHAT_IT_READ[kind], "utf-8", newline="\n")
    assert "got typed" in paste(kind, tmp_path).stdout
    script.unlink()
    done = paste(kind, tmp_path)
    assert "got" not in done.stdout
    assert "404" in done.stderr
