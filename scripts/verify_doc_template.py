"""Generic doc/template validator (schema per `docs/dev/prov/SPEC.md`).

Checks that a doc instantiated from a template:

  1. contains every one of the template's structural headings (`##` or
     deeper — the template's own `#` title is exempt), in the same
     relative order. A placeholder span in a template heading's text
     (`<!-- like-this -->`) matches anything in the doc's heading.
  2. reproduces every "verbatim section" (a heading whose body's first
     non-blank line is the marker `<!-- verbatim -->`) byte-for-byte
     (trailing whitespace per line ignored) against the template's
     canonical text for that section.
  3. keeps every section whose template body carries `<!-- max-lines: N -->`
     (before any deeper heading) to at most N non-blank lines, deeper
     headings included. The handoff template uses it on the carried ledger
     (charter W-1.4). The limit is read from the same template text as the
     other two checks, so a doc consumed against its stamp-commit template
     meets the limit of its own day.
  4. carries each line a template asks to be generated, through a
     `<!-- generated-line: <kind> -->` line: `main()` (every mode, never
     `validate()`) runs that kind's checker from `GENERATED_LINE_CHECKERS`; an
     unknown kind is an error. The one kind, `wiki-freshness` (item 98), makes
     the doc state wiki drift only through the line
     `scripts/wiki_freshness.py --line` prints, recomputed at the commit it names.
     Read from the same template text as checks 1-3, so a doc consumed against a
     template older than its marker is not asked for the line. At `consumed`, a doc
     unchanged since its last `generated` event is not checked again: it passed then,
     and the checkers apply today's rules (item 232).

With `--event generated|consumed`, also appends a JSON-lines event to this
session's ledger shard (`docs/dev/ledger/<session>.jsonl`):

  - `--event generated`: validation pass -> `generated`, fail -> `failed`.
    It also checks the doc's provenance stamp: its `commit=` must resolve and
    be `HEAD` or an ancestor of it (`check_stamp_commit`).
  - `--event consumed`: runs the two checks against the template **as it
    was at the commit the doc's provenance stamp names** (`commit=`), read
    with `git show`, so a template edit made after the doc was written does
    not block it; `<template>` only names which file. It prints a note when
    that template differs from the working-tree one. It also compares the
    doc's current fingerprint against the most recent `generated` event on
    record for the same doc path (scanned across all ledger shards). A
    structural/verbatim/fingerprint failure logs `blocked`, and so does a
    doc with no usable stamp or a template git cannot produce at that
    commit (corrupted input is a blocked gate — surfaced, never silently
    reconstructed).

`--event generated` and the no-event mode read `<template>` from the
working tree: they check a doc being written now.

Usage:

    python scripts/verify_doc_template.py <doc> <template>
    python scripts/verify_doc_template.py <doc> <template> \\
        --event generated --agent anthropic/claude-sonnet-5
    python scripts/verify_doc_template.py <doc> <template> \\
        --event consumed --agent anthropic/claude-sonnet-5 \\
        --session <uuid> --branch <name> --actor <name>
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_VERBATIM_MARKER = "<!-- verbatim -->"
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_PLACEHOLDER_RE = re.compile(r"<!--.*?-->")
_FENCE_RE = re.compile(r"^(```|~~~)")
_STAMP_RE = re.compile(r"^<!--\s*provenance:\s(?P<fields>.*?)\s*-->$")
_HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
_MAX_LINES_RE = re.compile(r"^<!--\s*max-lines:\s*(\d+)\s*-->$")
_GENERATED_LINE_RE = re.compile(r"^<!--\s*generated-line:\s*([a-z0-9-]+)\s*-->$")


@dataclass(frozen=True)
class Heading:
    level: int
    text: str
    line: int  # 0-based index into the split-lines list


def parse_headings(content: str) -> list[Heading]:
    """Extract ATX headings, skipping fenced code blocks."""
    headings: list[Heading] = []
    fence: str | None = None  # the open fence's marker, "```" or "~~~"
    for i, raw_line in enumerate(content.splitlines()):
        opener = _FENCE_RE.match(raw_line.strip())
        if opener:
            if fence is None:
                fence = opener.group(1)
            elif opener.group(1) == fence:
                fence = None
            continue
        if fence is not None:
            continue
        match = _HEADING_RE.match(raw_line)
        if match:
            headings.append(Heading(level=len(match.group(1)), text=match.group(2), line=i))
    return headings


def heading_pattern(text: str) -> re.Pattern[str]:
    """Build a regex matching `text` with `<!-- ... -->` spans as wildcards."""
    parts: list[str] = []
    last = 0
    for m in _PLACEHOLDER_RE.finditer(text):
        parts.append(re.escape(text[last : m.start()]))
        parts.append(".*?")
        last = m.end()
    parts.append(re.escape(text[last:]))
    return re.compile("^" + "".join(parts) + "$")


def required_headings(template_headings: list[Heading]) -> list[Heading]:
    """Template headings a doc must contain — everything but the `#` title."""
    return [h for h in template_headings if h.level >= 2]


def match_headings(
    template_headings: list[Heading], doc_headings: list[Heading]
) -> tuple[list[int | None], list[str]]:
    """Match each required template heading to a doc heading, in order.

    Returns (matches, errors): `matches[i]` is the index into `doc_headings`
    matched for `template_headings[i]`, or `None` if not found.
    """
    matches: list[int | None] = []
    errors: list[str] = []
    cursor = 0
    for heading in template_headings:
        pattern = heading_pattern(heading.text)
        found: int | None = None
        for j in range(cursor, len(doc_headings)):
            candidate = doc_headings[j]
            if candidate.level == heading.level and pattern.match(candidate.text):
                found = j
                break
        matches.append(found)
        if found is None:
            errors.append(
                f"required heading not found (or out of order): "
                f"{'#' * heading.level} {heading.text}"
            )
        else:
            cursor = found + 1
    return matches, errors


def _section_bounds(headings: list[Heading], index: int, total_lines: int) -> tuple[int, int]:
    """Line range `[start, end)` of the body directly under `headings[index]`."""
    level = headings[index].level
    start = headings[index].line + 1
    end = total_lines
    for later in headings[index + 1 :]:
        if later.level <= level:
            end = later.line
            break
    return start, end


def _normalize(lines: list[str]) -> str:
    trimmed = [line.rstrip() for line in lines]
    while trimmed and trimmed[0] == "":
        trimmed.pop(0)
    while trimmed and trimmed[-1] == "":
        trimmed.pop()
    return "\n".join(trimmed)


def _split_off_marker(lines: list[str]) -> tuple[bool, list[str]]:
    """Drop a leading `<!-- verbatim -->` marker line (after leading blank
    lines), if present. Returns whether one was found."""
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and lines[i].strip() == _VERBATIM_MARKER:
        return True, lines[i + 1 :]
    return False, lines


def verbatim_sections(content: str, headings: list[Heading]) -> dict[int, str]:
    """Map template heading index -> canonical verbatim body text, for
    headings whose body opens with the `<!-- verbatim -->` marker."""
    lines = content.splitlines()
    sections: dict[int, str] = {}
    for i in range(len(headings)):
        start, end = _section_bounds(headings, i, len(lines))
        has_marker, body = _split_off_marker(lines[start:end])
        if not has_marker:
            continue
        sections[i] = _normalize(body)
    return sections


def check_verbatim(
    doc_content: str,
    template_content: str,
    template_headings: list[Heading],
    doc_headings: list[Heading],
    matches: list[int | None],
) -> list[str]:
    errors: list[str] = []
    canonical = verbatim_sections(template_content, template_headings)
    doc_lines = doc_content.splitlines()
    for i, canonical_text in canonical.items():
        doc_index = matches[i]
        if doc_index is None:
            continue  # already reported as a structural error
        start, end = _section_bounds(doc_headings, doc_index, len(doc_lines))
        _has_marker, doc_body = _split_off_marker(doc_lines[start:end])
        doc_text = _normalize(doc_body)
        if doc_text != canonical_text:
            heading = template_headings[i]
            errors.append(
                f"verbatim section does not match template: "
                f"{'#' * heading.level} {heading.text} "
                f"(template sha256={_sha256(canonical_text)[:12]}, "
                f"doc sha256={_sha256(doc_text)[:12]})"
            )
    return errors


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fingerprint(path: Path) -> str:
    """Content fingerprint, newline-normalized so it is stable across a
    platform's line-ending checkout behavior (e.g. Windows `core.autocrlf`)
    and matches the LF-normalized bytes git stores in the object database."""
    return fingerprint_bytes(path.read_bytes())


def fingerprint_bytes(data: bytes) -> str:
    """`fingerprint` of content that is not a file, such as a staged version git handed over."""
    text = io.TextIOWrapper(io.BytesIO(data), encoding="utf-8").read()  # folds CRLF and CR
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def section_line_limits(content: str, headings: list[Heading]) -> dict[int, int]:
    """Map template heading index -> line limit, for headings whose own body
    (before any deeper heading) carries a `<!-- max-lines: N -->` marker."""
    lines = content.splitlines()
    limits: dict[int, int] = {}
    for i in range(len(headings)):
        start, end = _section_bounds(headings, i, len(lines))
        for line in lines[start:end]:
            if _HEADING_RE.match(line):
                break  # a deeper heading: the marker belongs to the section itself
            match = _MAX_LINES_RE.match(line.strip())
            if match:
                limits[i] = int(match.group(1))
                break
    return limits


def check_line_limits(
    doc_content: str,
    template_content: str,
    template_headings: list[Heading],
    doc_headings: list[Heading],
    matches: list[int | None],
) -> list[str]:
    """Refuse a doc section longer than its template's `max-lines` marker.

    Counts the non-blank lines from the matched heading up to the doc heading
    matched by the NEXT required template heading (or the end of the doc), so
    any heading the doc puts inside the section, at whatever level, is counted
    with it rather than closing it early. The limit comes from the template
    text passed in, so on
    `--event consumed` it is the limit in force at the doc's stamp commit
    (charter W-1.4, the carried ledger, amended 2026-12-15). A check on size:
    it cannot tell whether the right lines were kept.
    """
    errors: list[str] = []
    limits = section_line_limits(template_content, template_headings)
    doc_lines = doc_content.splitlines()
    for i, limit in limits.items():
        doc_index = matches[i]
        if doc_index is None:
            continue  # already reported as a structural error
        start = doc_headings[doc_index].line + 1
        later = [m for m in matches[i + 1 :] if m is not None]
        end = doc_headings[later[0]].line if later else len(doc_lines)
        count = sum(1 for line in doc_lines[start:end] if line.strip())
        if count > limit:
            heading = template_headings[i]
            errors.append(
                f"section too long: {'#' * heading.level} {heading.text} has {count} lines "
                f"(non-blank), over the template's limit {limit}"
            )
    return errors


def validate(doc_content: str, template_content: str) -> list[str]:
    """Run the structural, verbatim and line-limit checks; return all error strings."""
    template_headings = required_headings(parse_headings(template_content))
    doc_headings = parse_headings(doc_content)
    matches, errors = match_headings(template_headings, doc_headings)
    errors.extend(
        check_verbatim(doc_content, template_content, template_headings, doc_headings, matches)
    )
    errors.extend(
        check_line_limits(doc_content, template_content, template_headings, doc_headings, matches)
    )
    return errors


def generated_line_kinds(template_content: str) -> list[str]:
    """The kinds named by `<!-- generated-line: <kind> -->` lines in the template, outside
    fenced code, in order, each once."""
    kinds: list[str] = []
    fence: str | None = None
    for raw_line in template_content.splitlines():
        line = raw_line.strip()
        opener = _FENCE_RE.match(line)
        if opener:
            if fence is None:
                fence = opener.group(1)
            elif opener.group(1) == fence:
                fence = None
            continue
        match = _GENERATED_LINE_RE.match(line) if fence is None else None
        if match and match.group(1) not in kinds:
            kinds.append(match.group(1))
    return kinds


def _wiki_freshness_line(doc: str, stamp: str | None, repo_root: Path) -> list[str]:
    # Imported here, not at the top: only a template carrying the marker needs it, so the
    # validator stays usable on any other template without the wiki tooling (SPEC: "each
    # part usable independently").
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))
    from scripts.wiki_freshness import check_doc_line

    return check_doc_line(doc, stamp, repo_root)


#: kind -> checker(doc text, the doc's stamp commit or None, repo root) -> errors.
#: `wiki-freshness`: item 98 option 2, the drift figure only `wiki_freshness.py --line`
#: may write (`scripts/wiki_freshness.py` `check_doc_line`).
GENERATED_LINE_CHECKERS: dict[str, Callable[[str, str | None, Path], list[str]]] = {
    "wiki-freshness": _wiki_freshness_line,
}


def check_generated_lines(doc_content: str, template_content: str, repo_root: Path) -> list[str]:
    """Run each generated-line checker the template asks for. A kind this validator has no
    checker for is an error, never skipped."""
    errors: list[str] = []
    stamp = stamp_commit(doc_content)
    for kind in generated_line_kinds(template_content):
        checker = GENERATED_LINE_CHECKERS.get(kind)
        if checker is None:
            errors.append(
                f"the template asks for a generated line of unknown kind {kind!r}; "
                "this validator cannot check it"
            )
            continue
        errors.extend(checker(doc_content, stamp, repo_root))
    return errors


def stamp_commit(doc_content: str) -> str | None:
    """The `commit=` value of the doc's provenance stamp, or `None`.

    The stamp is the doc's first non-blank line (`docs/dev/prov/SPEC.md`
    section 1); a stamp line quoted further down does not count. Only a hex
    sha of 7 to 40 characters is returned: the value becomes a git argument,
    so an option or a ref name (which could move after the doc was written)
    is treated as no commit at all.
    """
    first = next((line for line in doc_content.splitlines() if line.strip()), "")
    match = _STAMP_RE.match(first.strip())
    if match is None:
        return None
    for field in match.group("fields").split():
        key, _, value = field.partition("=")
        if key == "commit":
            return value if _HEX_SHA_RE.match(value) else None
    return None


def check_stamp_commit(doc_content: str, repo_root: Path) -> list[str]:
    """Errors when the stamp's `commit=` cannot be the commit the doc was written against.

    SPEC section 1: that is "usually `HEAD` at generation time", so it must resolve and
    be `HEAD` or an ancestor of it (a doc validated again after a later commit names an
    ancestor). A doc naming no usable commit is refused too: `consumed` blocks it. One
    git call. It cannot tell an older ancestor from the commit really written against.
    """
    commit = stamp_commit(doc_content)
    if commit is None:
        return [
            "no provenance stamp with a hex commit= on the doc's first non-blank line; "
            "stamp it with `git rev-parse --short HEAD`"
        ]
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell; commit is hex-only
        ["git", "merge-base", "--is-ancestor", commit, "HEAD"],  # noqa: S607 -- git on PATH
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        cwd=repo_root,
    )
    if result.returncode == 0:
        return []
    if result.returncode == 1:
        return [
            f"the stamp's commit {commit} is not HEAD or an ancestor of it, so the doc "
            "was not written against it on this branch"
        ]
    reason = (result.stderr.strip().splitlines() or ["git merge-base failed"])[0]
    return [f"the stamp's commit {commit} cannot be resolved ({reason})"]


class TemplateUnavailableError(Exception):
    """The template a consumed doc was written under could not be read.

    Raised, never worked around: a consume that cannot name the template the
    doc was written against is a blocked gate, not a reason to fall back to
    the working-tree template (charter C-9).
    """


def template_at_stamp_commit(
    doc_content: str, template_path: Path, repo_root: Path
) -> tuple[str, str]:
    """Return `(commit, template text)`: the template as it was at the commit
    the doc's provenance stamp names.

    A doc is checked on consumption against the template it was written
    under, so an edit to a verbatim section made after the doc was written
    does not block it. Costs one `git show` per consume.

    Raises `TemplateUnavailableError` when the doc has no usable stamp, the
    template is outside the repo, or git cannot produce the template at that
    commit (an unknown or ambiguous commit, or no such file in it).
    """
    commit = stamp_commit(doc_content)
    if commit is None:
        raise TemplateUnavailableError(
            "no provenance stamp with a hex commit= on the doc's first non-blank line, "
            "so the template it was written under cannot be identified"
        )
    try:
        template_rel = template_path.relative_to(repo_root).as_posix()
    except ValueError:
        raise TemplateUnavailableError(
            f"template is not inside the repo root ({repo_root}), so it has no "
            f"version at commit {commit}: {template_path}"
        ) from None
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell; commit is hex-only
        ["git", "show", f"{commit}^{{commit}}:{template_rel}"],  # noqa: S607 -- git on PATH
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        cwd=repo_root,
    )
    if result.returncode != 0:
        reason = (result.stderr.strip().splitlines() or ["git show failed"])[0]
        raise TemplateUnavailableError(
            f"could not read {template_rel} at the doc's own commit {commit} ({reason})"
        )
    return commit, result.stdout


def read_ledger(ledger_dir: Path) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    if not ledger_dir.is_dir():
        return records
    for shard in sorted(ledger_dir.glob("*.jsonl")):
        for line in shard.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def latest_generated_fingerprint(records: list[dict[str, str]], doc_rel_path: str) -> str | None:
    generated = [
        r for r in records if r.get("doc") == doc_rel_path and r.get("event") == "generated"
    ]
    if not generated:
        return None
    return max(generated, key=lambda r: r["ts"])["fingerprint"]


def append_ledger_event(ledger_dir: Path, session: str, record: dict[str, str]) -> None:
    ledger_dir.mkdir(parents=True, exist_ok=True)
    shard = ledger_dir / f"{session}.jsonl"
    # newline="\n": text-mode append otherwise translates \n to the platform ending,
    # putting CR bytes in the working tree that .gitattributes (checkout-time only)
    # cannot prevent — the class tests/test_verify_doc_template.py::
    # TestLedgerWorkingTreeBytes now fails closed on.
    with shard.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(record) + "\n")


def _git(*args: str, cwd: Path = _REPO_ROOT) -> str | None:
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell, no untrusted input
        ["git", *args],  # noqa: S607 -- git on PATH, not attacker-controlled
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        cwd=cwd,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def main(argv: Sequence[str] | None = None, *, repo_root: Path = _REPO_ROOT) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("doc", type=Path)
    parser.add_argument("template", type=Path)
    parser.add_argument("--event", choices=["generated", "consumed"], default=None)
    parser.add_argument(
        "--agent", default=None, help="vendor/model-or-human, e.g. anthropic/claude-sonnet-5"
    )
    parser.add_argument("--session", default=os.environ.get("CLAUDE_CODE_SESSION_ID"))
    parser.add_argument("--branch", default=None)
    parser.add_argument("--actor", default=None)
    parser.add_argument("--commit", default=None)
    parser.add_argument("--ledger-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    repo_root = repo_root.resolve()
    ledger_dir: Path = args.ledger_dir or repo_root / "docs" / "dev" / "ledger"

    doc_path: Path = args.doc.resolve()
    template_path: Path = args.template.resolve()
    if not doc_path.is_file():
        print(f"verify_doc_template: doc not found: {doc_path}", file=sys.stderr)
        return 2
    if not template_path.is_file():
        print(f"verify_doc_template: template not found: {template_path}", file=sys.stderr)
        return 2

    if repo_root not in doc_path.parents:
        print(
            f"verify_doc_template: doc is not inside the repo root ({repo_root}): {doc_path}",
            file=sys.stderr,
        )
        return 2

    doc_content = doc_path.read_text(encoding="utf-8")
    template_content = template_path.read_text(encoding="utf-8")
    doc_fingerprint = fingerprint(doc_path)
    doc_rel_path = doc_path.relative_to(repo_root).as_posix()
    prior: str | None = None  # the last `generated` fingerprint; read only at `consumed`
    if args.event == "consumed":
        prior = latest_generated_fingerprint(read_ledger(ledger_dir), doc_rel_path)
        # A doc being consumed is checked against the template it was written
        # under, not today's. `generated` and the no-event mode check a doc
        # being written now, so they read the working tree.
        try:
            own_commit, own_template = template_at_stamp_commit(
                doc_content, template_path, repo_root
            )
        except TemplateUnavailableError as exc:
            errors = [str(exc)]
        else:
            if own_template != template_content:
                print(
                    f"verify_doc_template: note: checked against the template at the doc's "
                    f"own commit {own_commit}, which differs from the working-tree template "
                    f"— rules added to the template since then are not in this doc",
                    file=sys.stderr,
                )
            errors = validate(doc_content, own_template)
            # An unchanged doc passed these checks when it was generated, and they apply
            # today's rules, not that day's: rerunning them can refuse it (item 232).
            if prior != doc_fingerprint:
                errors.extend(check_generated_lines(doc_content, own_template, repo_root))
    else:
        errors = validate(doc_content, template_content)
        errors.extend(check_generated_lines(doc_content, template_content, repo_root))
        if args.event == "generated":
            errors.extend(check_stamp_commit(doc_content, repo_root))

    if args.event is None:
        if errors:
            print("verify_doc_template: FAILED", file=sys.stderr)
            for error in errors:
                print(f"  {error}", file=sys.stderr)
            return 1
        print(f"verify_doc_template: OK (fingerprint {doc_fingerprint})")
        return 0

    if args.agent is None:
        parser.error("--agent is required with --event")
    session = args.session
    if not session:
        parser.error("--session is required with --event (or set CLAUDE_CODE_SESSION_ID)")
    branch = args.branch or _git("rev-parse", "--abbrev-ref", "HEAD", cwd=repo_root) or "unknown"
    actor = args.actor or _git("config", "user.name", cwd=repo_root) or "unknown"
    commit = args.commit or _git("rev-parse", "--short", "HEAD", cwd=repo_root) or "unknown"

    if args.event == "consumed":
        if prior is None:
            print(
                f"verify_doc_template: no prior 'generated' ledger record found for "
                f"{doc_rel_path} — skipping fingerprint corroboration",
                file=sys.stderr,
            )
        elif prior != doc_fingerprint:
            errors.append(
                f"fingerprint mismatch: doc is {doc_fingerprint}, last 'generated' "
                f"ledger record was {prior} — content changed since generation"
            )

    passed = not errors
    if args.event == "generated":
        event = "generated" if passed else "failed"
    else:
        event = "consumed" if passed else "blocked"

    record = {
        "event": event,
        "doc": doc_rel_path,
        "session": session,
        "branch": branch,
        "commit": commit,
        "actor": actor,
        "agent": args.agent,
        "ts": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fingerprint": doc_fingerprint,
    }
    append_ledger_event(ledger_dir, session, record)

    if not passed:
        print(f"verify_doc_template: {event.upper()}", file=sys.stderr)
        for error in errors:
            print(f"  {error}", file=sys.stderr)
        return 1

    print(f"verify_doc_template: {event} (fingerprint {doc_fingerprint})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
