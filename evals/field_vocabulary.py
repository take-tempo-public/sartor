"""How much of a field's standard vocabulary a drafted text uses (item 41). Eval-only, deterministic.

The vocabulary is the list of skill names in a profession's golden facts file
(`evals/golden/golden-v1/facts/<profession>.json`). The score is which of those names appear in the draft.
It gates nothing, no product code imports it, and it makes no LLM call.

Read it as a comparison between two drafts of the SAME input, never as a grade:

* It cannot tell a renamed real task from an invented one. A draft that names a skill the candidate never
  showed scores higher, so read it beside the grounding checks.
* Few of a field's names belong in one short draft, so a rate of 1.0 is not a target.
* It matches a name as written, or with a plural ending, ignoring case, hyphens and spacing. "Bent conduit"
  does not count as "Conduit bending".

    python -m evals.field_vocabulary --profession electrician draft.txt
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

from evals.golden_set import SUITE_DIR


class VocabularyScore(TypedDict):
    found: list[str]
    missing: list[str]
    rate: float


def skill_names(profession: str) -> tuple[str, ...]:
    """The skill names of one profession, in file order. Parses that one facts file only."""
    path = SUITE_DIR / "facts" / f"{profession}.json"
    if Path(profession).name != profession or not path.is_file():
        raise ValueError(f"unknown profession {profession!r}: no such file in {path.parent.name}/")
    facts = json.loads(path.read_text(encoding="utf-8"))
    return tuple(skill["name"] for skill in facts["skills"])


def _appears(name: str, text: str) -> bool:
    words = r"[\s-]+".join(re.escape(word) for word in re.split(r"[\s-]+", name))
    return re.search(rf"(?<![A-Za-z0-9]){words}(?:e?s)?(?![A-Za-z0-9])", text, re.I) is not None


def score(text: str, names: Sequence[str]) -> VocabularyScore:
    """Which of ``names`` appear in ``text``, which do not, and the share that do (0.0 for no names)."""
    found = [name for name in names if _appears(name, text)]
    return {
        "found": found,
        "missing": [name for name in names if name not in found],
        "rate": round(len(found) / len(names), 4) if names else 0.0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--profession", required=True, help="a facts file name, e.g. electrician")
    parser.add_argument("draft", type=Path, help="a text file holding the drafted text")
    args = parser.parse_args(argv)
    try:
        names = skill_names(args.profession)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(score(args.draft.read_text(encoding="utf-8"), names), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
