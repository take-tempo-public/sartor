"""The A3 migration's verdict table covers every frozen declared-not-filed entry once.

Run `loop-2026-12-15` (units a3-1 to a3-3) gave each of the 398 entries in the 38
"Declared, not filed" blocks of `docs/dev/handoffs/run-queue-loop.md` at `0b449e16` one
verdict in `docs/dev/diagnosis/a3-migration/verdicts.tsv`. These tests pin that the table
is complete (398 rows, each source line once, exactly the entry lines of those blocks) and
that every row's home exists: an `ITEM n` / `NEW n` names an item file, an `OWNER` row is
carried in `owner-lines.md`. Brief: `docs/dev/diagnosis/run-loop-2026-12-15.md`, "Each phase".
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "docs" / "dev" / "diagnosis" / "a3-migration" / "verdicts.tsv"
OWNER_LINES = ROOT / "docs" / "dev" / "diagnosis" / "a3-migration" / "owner-lines.md"
ITEMS = ROOT / "docs" / "dev" / "work" / "items"
HEADER = ["src_line", "session", "class", "one_line_summary", "evidence", "refuter"]
SOURCE_REV = "0b449e16"
SOURCE_PATH = "docs/dev/handoffs/run-queue-loop.md"
ENTRIES = 398
CLASS_RE = re.compile(r"^(RECORD|ANSWERED|DUPLICATE|OWNER|ITEM \d+.*|NEW \d+.*)$")


def _rows() -> list[list[str]]:
    lines = TABLE.read_text(encoding="utf-8").splitlines()
    assert lines[0].split("\t") == HEADER
    return [line.split("\t") for line in lines[1:]]


def _entry_lines(source: str) -> list[int]:
    """Source line numbers of the top-level entries in every "Declared, not filed" block."""
    lines = source.split("\n")
    out: list[int] = []
    for start, heading in enumerate(lines, start=1):
        if not heading.startswith("### Declared, not filed"):
            continue
        for number in range(start + 1, len(lines) + 1):
            line = lines[number - 1]
            if line.startswith("#") or line.startswith("**"):
                break
            if re.match(r"^(- |\d+\. )", line):
                out.append(number)
    return out


def test_every_entry_has_exactly_one_well_formed_row() -> None:
    rows = _rows()
    assert len(rows) == ENTRIES
    lines = [int(row[0]) for row in rows]
    assert len(set(lines)) == ENTRIES, "a source line has more than one verdict"
    for row in rows:
        assert len(row) == len(HEADER), row[0]
        assert CLASS_RE.match(row[2]), (row[0], row[2])
        assert row[4].strip(), f"source line {row[0]} has no evidence"
        assert row[5].strip(), f"source line {row[0]} has no refuter verdict"


def test_rows_match_the_pinned_source_entries() -> None:
    try:
        source = subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
            ["git", "show", f"{SOURCE_REV}:{SOURCE_PATH}"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        ).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip(f"{SOURCE_REV} is not in this clone (a shallow checkout)")
    else:
        # In `else` so that `source` is visibly bound: CodeQL does not know `skip` raises.
        expected = _entry_lines(source)
        assert len(expected) == ENTRIES
        assert sorted(int(row[0]) for row in _rows()) == expected


def test_every_item_and_owner_home_exists() -> None:
    owner_text = OWNER_LINES.read_text(encoding="utf-8")
    for row in _rows():
        cls = row[2]
        if cls.startswith(("ITEM ", "NEW ")):
            for item_id in re.findall(r"\b(\d{1,4})\b", cls.split(" ", 1)[1]):
                assert list(ITEMS.glob(f"{int(item_id):04d}-*.md")), (row[0], cls)
        elif cls == "OWNER":
            assert f"**:{row[0]}**" in owner_text, f"owner line {row[0]} not carried"
