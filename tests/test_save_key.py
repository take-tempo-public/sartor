"""`python -m save_key`: the starters' way to store the API key (item 145, `docs/dev/starters.md`).

No fixture is key-shaped, for the reason `test_setup_api_key.py` gives. Each case runs the real
command in its own process, because what is promised is about a process: its exit code, what it
prints, and which files it leaves.
"""

from __future__ import annotations

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

import preflight
import save_key

REPO_ROOT = Path(__file__).resolve().parents[1]
_FAKE_KEY = "placeholder-credential-value"


def _run(home: Path, stdin: bytes) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-m", "save_key"],
        input=stdin,
        capture_output=True,
        cwd=REPO_ROOT,
        env={**os.environ, "SARTOR_HOME": str(home)},
        timeout=60,
        check=False,
    )


@pytest.mark.parametrize(
    "stdin",
    [
        _FAKE_KEY.encode(),
        _FAKE_KEY.encode() + b"\n",
        # What Windows PowerShell can add when it pipes text to a program.
        b"\xef\xbb\xbf" + _FAKE_KEY.encode() + b"\r\n",
        b"  " + _FAKE_KEY.encode() + b" \n\n",
    ],
    ids=["bare", "newline", "bom-crlf", "spaces"],
)
def test_the_key_is_saved_where_the_app_reads_it_and_nothing_else_is_made(tmp_path, stdin):
    done = _run(tmp_path, stdin)
    assert done.returncode == save_key.SAVED, done.stderr
    assert preflight.api_key_path(tmp_path).read_text(encoding="utf-8") == _FAKE_KEY + "\n"
    # Importing `app` alone makes configs/, output/ and resumes/ in the data root.
    assert [p.name for p in tmp_path.iterdir()] == [".api_key"]
    assert _FAKE_KEY.encode() not in done.stdout + done.stderr


@pytest.mark.parametrize(
    "stdin",
    [
        b"",
        b" \r\n",
        b"two words",
        b"first-line\nsecond-line\n",
        _FAKE_KEY.encode("utf-16"),
        "placeholder\u2013dash".encode(),
        b"x" * (save_key.MAX_BYTES + 1),
    ],
    ids=["empty", "blank", "space-inside", "two-lines", "utf-16", "not-ascii", "too-long"],
)
def test_what_cannot_be_a_key_is_refused_and_the_saved_key_stays(tmp_path, stdin):
    saved = preflight.api_key_path(tmp_path)
    saved.write_text("earlier-value\n", encoding="utf-8")
    done = _run(tmp_path, stdin)
    assert done.returncode == save_key.NOT_A_KEY, done.stderr
    assert saved.read_text(encoding="utf-8") == "earlier-value\n"
    # The refusal never repeats what was typed: it may be most of a real key.
    for word in stdin.split():
        assert word not in done.stdout + done.stderr


def test_a_folder_that_cannot_be_written_is_reported_without_a_traceback(tmp_path):
    done = _run(tmp_path / "absent", _FAKE_KEY.encode())
    assert done.returncode == save_key.NOT_WRITTEN
    assert b"Traceback" not in done.stderr
    assert _FAKE_KEY.encode() not in done.stdout + done.stderr


def test_a_terminal_is_refused_because_typing_would_show_the_key(monkeypatch, capsys):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True, raising=False)
    assert save_key.main() == save_key.NOT_A_KEY
    assert "sartor --setup" in capsys.readouterr().err


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission bits; Windows uses ACLs")
def test_the_file_is_owner_only(tmp_path):
    assert _run(tmp_path, _FAKE_KEY.encode()).returncode == save_key.SAVED
    assert stat.S_IMODE(preflight.api_key_path(tmp_path).stat().st_mode) == 0o600
