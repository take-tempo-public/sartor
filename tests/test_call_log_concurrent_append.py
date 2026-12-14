"""Item 208: concurrent appends to the call log keep every row and tear none.

`analyzer._emit_call_log` is the log's only writer. Spend is read from this file, so a lost row
is spend that looks unbilled and a torn row is one no reader can parse. Before the lock, three
processes appending as fast as they could lost about a fifth of their rows on Windows
(`docs/dev/diagnosis/call-log-append-lock.md`).

The children write to a log under `tmp_path` and run with `SARTOR_HOME` there too, so nothing
they do can land in the checkout's own `logs/`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path

import pytest

import analyzer

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# The child waits for the go-file so the writers overlap; without it each child's import time
# staggers them and a broken writer could pass by never meeting another.
_CHILD = """
import sys, time
from pathlib import Path
import analyzer

log, go, tag, count = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
analyzer.LOG_DIR = log.parent
analyzer.LOG_PATH = log
Path(str(go) + "." + tag + ".ready").write_text("ready", encoding="utf-8")
deadline = time.monotonic() + 60
while not go.exists():
    if time.monotonic() > deadline:
        sys.exit(3)
    time.sleep(0.005)
for i in range(count):
    analyzer._emit_call_log({"writer": tag, "i": i, "pad": "x" * 400})
"""


def _read_rows(log: Path) -> tuple[list[dict[str, object]], int]:
    """Every parseable row, and the number of non-empty lines that are not one."""
    rows: list[dict[str, object]] = []
    torn = 0
    for line in log.read_bytes().split(b"\n"):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            torn += 1
            continue
        if isinstance(row, dict) and {"writer", "i"} <= row.keys():
            rows.append(row)
        else:
            torn += 1
    return rows, torn


def _assert_complete(log: Path, writers: list[str], count: int) -> None:
    rows, torn = _read_rows(log)
    seen = Counter((str(r["writer"]), int(str(r["i"]))) for r in rows)
    expected = len(writers) * count
    missing = expected - len(seen)
    doubled = sum(1 for n in seen.values() if n > 1)
    assert (len(rows), torn, missing, doubled) == (expected, 0, 0, 0), (
        f"{len(writers)} writers x {count} rows: kept {len(rows)} of {expected}, "
        f"{torn} torn line(s), {missing} missing, {doubled} written twice"
    )


def test_three_processes_appending_at_once_keep_every_row(tmp_path: Path) -> None:
    log = tmp_path / "logs" / "llm_calls.jsonl"
    go = tmp_path / "go"
    writers = ["a", "b", "c"]
    count = 400
    env = {
        **os.environ,
        "SARTOR_HOME": str(tmp_path / "home"),
        "PYTHONPATH": str(PROJECT_ROOT),
        "PYTHONUTF8": "1",
    }
    children = [
        subprocess.Popen(  # noqa: S603 -- this interpreter, a fixed script, test-made arguments
            [sys.executable, "-c", _CHILD, str(log), str(go), tag, str(count)],
            env=env,
            cwd=tmp_path,
        )
        for tag in writers
    ]
    try:
        deadline = time.monotonic() + 60
        while not all(Path(f"{go}.{tag}.ready").exists() for tag in writers):
            assert time.monotonic() < deadline, "a child never became ready"
            assert all(c.poll() is None for c in children), "a child exited before the start"
            time.sleep(0.01)
        go.write_text("go", encoding="utf-8")
        codes = [c.wait(timeout=120) for c in children]
    finally:
        for c in children:
            if c.poll() is None:
                c.kill()
    assert codes == [0, 0, 0]
    _assert_complete(log, writers, count)


def test_threads_in_one_process_appending_at_once_keep_every_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The app server is threaded, and each append opens its own handle."""
    log = tmp_path / "logs" / "llm_calls.jsonl"
    monkeypatch.setattr(analyzer, "LOG_DIR", log.parent)
    monkeypatch.setattr(analyzer, "LOG_PATH", log)
    writers = [f"t{n}" for n in range(8)]
    count = 150
    start = threading.Barrier(len(writers))

    def work(tag: str) -> None:
        start.wait()
        for i in range(count):
            analyzer._emit_call_log({"writer": tag, "i": i, "pad": "x" * 400})

    threads = [threading.Thread(target=work, args=(tag,)) for tag in writers]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=120)
    assert not any(t.is_alive() for t in threads)
    _assert_complete(log, writers, count)


def test_a_row_is_one_line_ending_in_the_platform_newline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The bytes a single append writes are what they were before the lock."""
    log = tmp_path / "logs" / "llm_calls.jsonl"
    monkeypatch.setattr(analyzer, "LOG_DIR", log.parent)
    monkeypatch.setattr(analyzer, "LOG_PATH", log)
    analyzer._emit_call_log({"k": "v", "n": 1})
    analyzer._emit_call_log({"k": "é"})
    expected = (json.dumps({"k": "v", "n": 1}) + "\n" + json.dumps({"k": "é"}) + "\n").replace(
        "\n", os.linesep
    )
    assert log.read_bytes() == expected.encode("utf-8")


def test_an_append_that_cannot_write_never_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Telemetry is best-effort: a log path that cannot be opened is a warning, not a failure."""
    blocker = tmp_path / "not-a-dir"
    blocker.write_text("a file where the log folder should be", encoding="utf-8")
    monkeypatch.setattr(analyzer, "LOG_DIR", blocker / "logs")
    monkeypatch.setattr(analyzer, "LOG_PATH", blocker / "logs" / "llm_calls.jsonl")
    analyzer._emit_call_log({"k": "v"})
