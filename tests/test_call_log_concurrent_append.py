"""Item 208: concurrent appends to the call log keep every row and tear none.

`analyzer._emit_call_log` is the log's only writer. Spend is read from this file, so a lost row
is spend that looks unbilled and a torn row is one no reader can parse. Before the lock, three
processes appending as fast as they could lost about a tenth of their rows on Windows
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
                c.wait(timeout=30)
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


def _hold_the_lock(log: Path) -> int:
    """Open the log on a second handle and take the append lock on it; returns the handle."""
    log.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0))
    assert analyzer._lock_call_log(fd)
    return fd


def test_a_reader_is_not_blocked_while_a_writer_holds_the_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The dashboard and the spend readers open this file while the app writes it."""
    log = tmp_path / "logs" / "llm_calls.jsonl"
    monkeypatch.setattr(analyzer, "LOG_DIR", log.parent)
    monkeypatch.setattr(analyzer, "LOG_PATH", log)
    analyzer._emit_call_log({"k": "v"})
    before = log.read_bytes()
    fd = _hold_the_lock(log)
    try:
        assert log.read_bytes() == before
        assert log.read_text(encoding="utf-8").splitlines() == ['{"k": "v"}']
    finally:
        analyzer._unlock_call_log(fd)
        os.close(fd)


@pytest.fixture
def lock_log(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A temp log, and the lock's skip-until state put back to zero after the test.

    The skip is process-wide by design. A test that trips it must not leave it tripped for the
    next test in the same worker, which would then run its appends unlocked.
    """
    log = tmp_path / "logs" / "llm_calls.jsonl"
    monkeypatch.setattr(analyzer, "LOG_DIR", log.parent)
    monkeypatch.setattr(analyzer, "LOG_PATH", log)
    monkeypatch.setattr(analyzer, "_log_lock_skip_until", 0.0)
    return log


def _count_sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Record every backoff sleep the lock makes, and still sleep."""
    slept: list[float] = []
    real_sleep = time.sleep

    def sleep(seconds: float) -> None:
        slept.append(seconds)
        real_sleep(seconds)

    monkeypatch.setattr(time, "sleep", sleep)
    return slept


def test_a_stuck_lock_holder_delays_one_row_and_loses_none(
    lock_log: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(analyzer, "_LOG_LOCK_WAIT_S", 0.2)
    slept = _count_sleeps(monkeypatch)
    fd = _hold_the_lock(lock_log)
    try:
        started = time.monotonic()
        analyzer._emit_call_log({"k": "first"})
        assert time.monotonic() - started >= 0.2, "the first row did not wait for the holder"
        waits = len(slept)
        assert waits > 0
        # The holder is still stuck. The rows after the first do not wait again.
        analyzer._emit_call_log({"k": "second"})
        analyzer._emit_call_log({"k": "third"})
        assert len(slept) == waits
    finally:
        analyzer._unlock_call_log(fd)
        os.close(fd)
    assert lock_log.read_text(encoding="utf-8").splitlines() == [
        '{"k": "first"}',
        '{"k": "second"}',
        '{"k": "third"}',
    ]


def test_the_lock_is_tried_again_once_the_skip_has_run_out(
    lock_log: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(analyzer, "_LOG_LOCK_WAIT_S", 0.05)
    fd = _hold_the_lock(lock_log)
    try:
        analyzer._emit_call_log({"k": "first"})
        assert analyzer._log_lock_skip_until > time.monotonic()
    finally:
        analyzer._unlock_call_log(fd)
        os.close(fd)
    monkeypatch.setattr(analyzer, "_log_lock_skip_until", time.monotonic() - 1)
    taken: list[bool] = []
    real_lock = analyzer._lock_call_log

    def lock(handle: int) -> bool:
        taken.append(real_lock(handle))
        return taken[-1]

    monkeypatch.setattr(analyzer, "_lock_call_log", lock)
    analyzer._emit_call_log({"k": "second"})
    assert taken == [True]


def test_a_lock_that_cannot_work_costs_no_wait_and_no_row(
    lock_log: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A filesystem that cannot lock at all must not add the full wait to every LLM call."""
    import errno

    slept = _count_sleeps(monkeypatch)

    def broken(*_args: object) -> None:
        raise OSError(errno.EINVAL, "locking is not supported here")

    if sys.platform == "win32":
        import msvcrt

        monkeypatch.setattr(msvcrt, "locking", broken)
    else:
        import fcntl

        monkeypatch.setattr(fcntl, "flock", broken)
    analyzer._emit_call_log({"k": "first"})
    analyzer._emit_call_log({"k": "second"})
    assert slept == []
    assert lock_log.read_text(encoding="utf-8").splitlines() == [
        '{"k": "first"}',
        '{"k": "second"}',
    ]


def test_a_short_write_is_finished_and_not_left_as_a_cut_row(
    lock_log: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_write = os.write
    calls: list[int] = []

    def short_write(fd: int, data: bytes) -> int:
        calls.append(len(data))
        return real_write(fd, bytes(data[:7]))

    monkeypatch.setattr(os, "write", short_write)
    analyzer._emit_call_log({"k": "a row longer than seven bytes"})
    monkeypatch.setattr(os, "write", real_write)
    assert len(calls) > 1
    assert lock_log.read_text(encoding="utf-8").splitlines() == [
        '{"k": "a row longer than seven bytes"}'
    ]


def test_an_append_that_cannot_open_the_log_never_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The log path is a folder: the open itself fails, after the folder check passes."""
    folder = tmp_path / "logs" / "llm_calls.jsonl"
    folder.mkdir(parents=True)
    monkeypatch.setattr(analyzer, "LOG_DIR", folder.parent)
    monkeypatch.setattr(analyzer, "LOG_PATH", folder)
    analyzer._emit_call_log({"k": "v"})
    assert list(folder.iterdir()) == []


def test_a_record_that_cannot_be_encoded_makes_no_file(lock_log: Path) -> None:
    analyzer._emit_call_log({"k": object()})
    assert not lock_log.exists()


def test_an_append_that_cannot_write_never_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Telemetry is best-effort: a log path that cannot be opened is a warning, not a failure."""
    blocker = tmp_path / "not-a-dir"
    blocker.write_text("a file where the log folder should be", encoding="utf-8")
    monkeypatch.setattr(analyzer, "LOG_DIR", blocker / "logs")
    monkeypatch.setattr(analyzer, "LOG_PATH", blocker / "logs" / "llm_calls.jsonl")
    analyzer._emit_call_log({"k": "v"})
