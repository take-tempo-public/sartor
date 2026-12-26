"""`docs/dev/starters.md` as data, so that page stays the only place its tables are written."""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PAGE = REPO_ROOT / "docs" / "dev" / "starters.md"

#: A field as `re.escape` writes it.
_CALL_FIELD = re.compile(r"\\\{(image|port|file)\\\}")
_ANY_FIELD = re.compile(r"\\\{\w+\\\}")


@dataclass(frozen=True)
class Message:
    """One row of the messages table. `exit_code` is None when the starter goes on."""

    exit_code: int | None
    words: str

    def pattern(self) -> re.Pattern[str]:
        """The words, with anything in place of each `{field}`."""
        return re.compile(_ANY_FIELD.sub(".+", re.escape(self.words)))


def _rows(heading: str) -> list[list[str]]:
    """The body rows of the one table under `## heading`, each cell without its backticks."""
    _, found, rest = PAGE.read_text(encoding="utf-8").partition(f"\n## {heading}\n")
    if not found:
        raise AssertionError(f"{PAGE.name} has no section {heading!r}")
    section = rest.partition("\n## ")[0]
    table = [line for line in section.splitlines() if line.startswith("|")]
    return [[cell.strip().strip("`") for cell in line.strip("|").split("|")] for line in table[2:]]


@lru_cache(maxsize=1)
def calls() -> dict[str, tuple[str, ...]]:
    """Every engine call a starter may make: step name to argument list, fields unfilled."""
    rows = _rows("Engine calls")
    found = {step: tuple(shlex.split(args)) for step, args in rows}
    if len(found) != len(rows):
        raise AssertionError("a step is listed twice")
    return found


@lru_cache(maxsize=1)
def messages() -> dict[str, Message]:
    """Every message: id to exit code and words."""
    rows = _rows("Messages and exit codes")
    found = {name: Message(None if code == "-" else int(code), words) for name, code, words in rows}
    if len(found) != len(rows):
        raise AssertionError("a message is listed twice")
    return found


@lru_cache(maxsize=1)
def floors() -> dict[str, tuple[str, str]]:
    """Each system that has a floor: its oldest version, and that version in words."""
    return {system.lower(): (oldest, words) for system, oldest, words in _rows("System floors")}


def fill(step: str, **fields: str) -> list[str]:
    """The arguments of `step` with its fields filled in."""
    filled = []
    for arg in calls()[step]:
        for name, value in fields.items():
            arg = arg.replace("{" + name + "}", value)
        filled.append(arg)
    return filled


def match(argv: list[str]) -> tuple[str, dict[str, str]] | None:
    """The step that `argv` is, and its fields; None when the page does not list such a call."""
    for step, args in calls().items():
        if len(args) != len(argv):
            continue
        fields: dict[str, str] = {}
        for want, got in zip(args, argv, strict=True):
            hit = re.fullmatch(_CALL_FIELD.sub(r"(?P<\1>.+)", re.escape(want)), got)
            if hit is None:
                break
            fields |= hit.groupdict()
        else:
            return step, fields
    return None
