"""Item 169's instrument: the witness trace of each UserPromptSubmit payload (run a2-guards, unit witness169).

The trace records key names, small metadata and the prompt's leading marker. What it must never
hold is the prompt text: these tests pin that, and that the trace never disturbs a prompt.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.enforcement.guards import interrogative_witness as iw

SECRET = "zq-owner-typed-words-9431"  # stands for anything the owner typed


@pytest.mark.parametrize(
    ("prompt", "head"),
    [
        (f"please fix {SECRET}", "(text)"),
        (f"<task-notification>\n<task-id>{SECRET}</task-id>", "<task-notification>"),
        (
            f"[SYSTEM NOTIFICATION - NOT USER INPUT] {SECRET}",
            "[SYSTEM NOTIFICATION - NOT USER INPUT]",
        ),
        (f"[lower case bracket] {SECRET}", "(text)"),
        (f"  <cron-fire> {SECRET}", "<cron-fire>"),
        ("", "(text)"),
    ],
)
def test_the_trace_keeps_the_marker_and_never_the_text(prompt: str, head: str) -> None:
    fields = iw.payload_trace_fields(
        {
            "prompt": prompt,
            "session_id": SECRET,
            "cwd": SECRET,
            "hook_event_name": "UserPromptSubmit",
        }
    )
    assert fields["prompt_head"] == head
    assert fields["prompt_len"] == len(prompt)
    assert SECRET not in json.dumps(fields)
    assert fields["keys"] == ["cwd", "hook_event_name", "prompt", "session_id"]
    assert fields["meta"] == {"hook_event_name": "UserPromptSubmit"}


def test_head_tags_are_names_only() -> None:
    prompt = (
        f'Some sentence {SECRET}:\n<agent-message from="{SECRET}">\n[X] {SECRET}</agent-message>'
    )
    fields = iw.payload_trace_fields({"prompt": prompt})
    assert fields["head_tags"] == ["agent-message"]
    assert fields["chars_before_first_tag"] == prompt.index("<agent-message")
    assert SECRET not in json.dumps(fields)
    plain = iw.payload_trace_fields({"prompt": f"no tags {SECRET} a < b"})
    assert plain["head_tags"] == []
    assert plain["chars_before_first_tag"] is None


# The fix the trace allows: a hand-back's prompt begins `<agent-message` at character 0 (observed
# 2026-12-21, witness169.md). A cron firing is the bare scheduled text, with no marker: it still arms.
HANDBACK = (
    '<agent-message from="af2fdd6d">\n[Subagent hand-back] The text below is the final report.'
)


@pytest.mark.parametrize(
    ("prompt", "non_human"),
    [
        (HANDBACK, True),
        ("\n  " + HANDBACK, True),
        ("<agent-message>\nbody", True),
        ("<task-notification>\n<task-id>x</task-id>", True),  # item 164, unchanged
        (f"look at this: {HANDBACK}", False),  # mentioned later, typed by someone
        ('<agent-messages from="x">', False),
        ('<agent-message-x from="x">', False),
        ("witness169 probe: this is a one-shot cron firing", False),  # no marker: not exempt
        ("why does this fail?", False),
    ],
)
def test_which_prompts_are_not_the_owners(prompt: str, non_human: bool) -> None:
    assert iw.is_non_human_prompt(prompt) is non_human


def test_a_handback_does_not_arm_the_pause(tmp_path: Path) -> None:
    # The state dir is the module's own override: `_state_dir` reads only that key from the
    # mapping, and otherwise `tempfile.gettempdir()`, which reads the real environment. This
    # test's first version passed TMPDIR in the mapping, wrote into the real shared dir, and
    # failed on its own leftover state on the second run (witness169.md).
    env = {iw.STATE_DIR_ENV: str(tmp_path)}
    iw.record_prompt("s169", "do the thing", env)
    path = iw.state_path("s169", env)
    assert path.parent == tmp_path
    before = json.loads(path.read_text(encoding="utf-8"))
    assert iw.record_prompt("s169", HANDBACK, env) is False
    after = json.loads(path.read_text(encoding="utf-8"))
    assert after["armed_seq"] == before["armed_seq"]
    assert after["prompt_seq"] == before["prompt_seq"] + 1


def test_a_long_metadata_value_is_left_out() -> None:
    fields = iw.payload_trace_fields({"prompt": "x", "blob": "y" * 500})
    assert "blob" in fields["keys"]
    assert "blob" not in fields["meta"]


def test_trace_never_raises(tmp_path: Path) -> None:
    blocker = tmp_path / "file-not-dir"
    blocker.write_text("x")
    iw.trace("s1", "prompt", {"a": 1}, {iw.STATE_DIR_ENV: str(blocker)})  # a file, not a dir
    assert blocker.read_text() == "x"
    assert not list(tmp_path.rglob("*.trace.jsonl"))


def test_the_hook_writes_one_record_per_prompt(tmp_path: Path) -> None:
    env = {**os.environ, "TMPDIR": str(tmp_path), "TEMP": str(tmp_path), "TMP": str(tmp_path)}
    hook = (
        Path(__file__).resolve().parents[1] / "scripts/enforcement/adapters/prompt_witness_hook.py"
    )
    for prompt in (f"why {SECRET}?", f"<task-notification>{SECRET}"):
        payload = {
            "session_id": "trace169",
            "prompt": prompt,
            "hook_event_name": "UserPromptSubmit",
        }
        done = subprocess.run(  # noqa: S603 - fixed argv: this interpreter and the repo's hook
            [sys.executable, str(hook)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )
        assert done.returncode == 0
    traces = list(tmp_path.rglob("*.trace.jsonl"))
    assert len(traces) == 1, traces
    text = traces[0].read_text(encoding="utf-8")
    assert SECRET not in text
    heads = [json.loads(line)["prompt_head"] for line in text.splitlines()]
    assert heads == ["(text)", "<task-notification>"]
