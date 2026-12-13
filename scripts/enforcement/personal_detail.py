"""The personal-detail check (item 213): a tracked file must not hold a local account path.

What it finds, in the text of a tracked file:

- ``profile-path``: a user-profile path with an account segment that is not a known
  placeholder, in the spellings logs and tracebacks produce (single and doubled backslashes,
  forward slashes, URL-encoded separators, and the MSYS, WSL, Linux and macOS forms);
- ``pytest-temp``: a ``pytest-of-<name>`` temp folder with such a name;
- ``email``: an address that is not on a reserved example domain, not a no-reply address,
  and not on the short exact-address list below.

It matches the *shape*, never one machine's name, so no account name is written here.

Where it binds: ``tests/test_personal_detail_check.py`` runs `scan_tracked` in the non-UX
tier, which is part of ``python -m scripts.gate`` and of CI. So a finding is caught before a
merge. The ``block-personal-detail`` guard (``guards/block_personal_detail.py``) runs the same
search over the staged files of a commit; its own docstring says which commits it sees. There
is no Edit-time guard.

Limits (charter C-0): a pattern check finds the spellings it knows. It does not find a name
written in prose, a name inside an image, a path spelling nobody thought of, or an account
that happens to be called one of the placeholders. A profile path is anchored on a drive or
a filesystem root, because unanchored it matched this repo's ``/api/users/<name>`` routes
several hundred times; a bare ``/Users/<name>`` or ``/home/<name>`` that follows a letter, a
digit or another path character is therefore not found.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping

_REPO_ROOT = Path(__file__).resolve().parents[2]

# Account segments that are placeholders, compared without regard to letter case. A segment
# that does not start with a letter or digit (``<you>``, ``{username}``, ``$USER``, ``...``)
# never matches the pattern at all and needs no entry.
PLACEHOLDER_SEGMENTS: dict[str, str] = {
    "x": "the one-letter stand-in used in path-conversion docs and tests",
    "u": "the one-letter stand-in used in the plan-gate project-key test",
    "user": "generic stand-in",
    "username": "generic stand-in",
    "name": "generic stand-in",
    "you": "generic stand-in",
    "runner": "the GitHub-hosted CI runner's account, the same for every repository",
    "public": "the Windows shared profile, not a person",
    "default": "the Windows default profile, not a person",
    "sartor": "the service account inside the product's own container image",
}

# Exact addresses, lower case, that are not on a reserved domain and are still not a
# person's. All but the first were in the tree when the check was written (2026-12-12): made-up
# addresses in tests and one docstring, on short domains that are not reserved. New fixtures
# should use example.com and need no entry here.
ALLOWED_ADDRESSES: dict[str, str] = {
    "git@github.com": "the SSH remote form of a GitHub URL, not a mailbox",
    "engineerjane@ex.com": "made-up sample in a generator.py comment about a glued header",
    "a@x.com": "made-up fixture address in tests/test_corpus_import.py",
    "na@b.com": "made-up fixture address in tests/test_golden_set.py",
    "t@e.com": "made-up committer identity in tests/test_hook_witnesses.py",
    "a@b.co": "made-up fixture address in tests/test_profile_delete.py",
    "a@b.com": "made-up fixture address in tests/test_render_parity.py",
    "new@bie.dev": "made-up fixture address in the first-run UX regression test",
}

_HANDOFF_REASON = (
    "a handoff written before this check; its text is fingerprinted in the provenance "
    "ledger, so it is left as committed. It holds the local account path (item 213)"
)

# Tracked paths the scan does not read. A key that ends in ``/`` is a directory prefix.
EXEMPT_PATHS: dict[str, str] = {
    "static/vendor/": (
        "third-party code shipped as published; it carries its authors' own contact details"
    ),
    "docs/dev/handoffs/chore-merge-channel-alignment.md": _HANDOFF_REASON,
    "docs/dev/handoffs/chore-scrub-local-eval-paths.md": _HANDOFF_REASON,
    "docs/dev/handoffs/feat-verify-dont-assume-guard.md": _HANDOFF_REASON,
    "docs/dev/handoffs/fix-ci-wait-required-from-protection.md": _HANDOFF_REASON,
}

# One or more backslashes: a path escaped once has two, and escaped twice (JSON inside JSON)
# has four.
_SEP = r"(?:\\+|/|%5[Cc]|%2[Ff])"
_SEGMENT = r"([A-Za-z0-9][A-Za-z0-9._-]*)"
# Three anchors: a Windows drive (plain or URL-encoded colon); an MSYS or WSL drive mount;
# a POSIX home root. The POSIX and mount forms must start a path, which is what keeps a
# route such as /api/users/<name> out.
_PROFILE = re.compile(
    r"(?:"
    r"(?<![A-Za-z0-9])[A-Za-z](?::|%3[Aa])" + _SEP + r"[Uu][Ss][Ee][Rr][Ss]" + _SEP + r"|"
    r"(?<![\w.~:/-])(?:/mnt)?/[A-Za-z]/[Uu]sers/"
    r"|"
    r"(?<![\w.~:/-])/(?:Users|home)/"
    r")" + _SEGMENT
)
_PYTEST_TEMP = re.compile(r"pytest-of-" + _SEGMENT)
_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
# The local part starts and ends on a letter or digit and does not follow a backslash, so
# an escaped newline before a decorator in a string (backslash, n, at-sign, a dotted name)
# and "app.py+@app.route" are not read as addresses.
_EMAIL = re.compile(
    r"(?<![A-Za-z0-9._%+/\\-])([A-Za-z0-9](?:[A-Za-z0-9._%+-]*[A-Za-z0-9])?)@"
    r"((?:" + _LABEL + r"\.)+[A-Za-z]{2,})(?![A-Za-z0-9_-])"
)

# RFC 2606 and RFC 6761 reserve these for documentation and testing.
_RESERVED_DOMAINS = ("example.com", "example.org", "example.net")
_RESERVED_TLDS = (".example", ".invalid", ".test", ".localhost")
_NOREPLY_LOCALS = frozenset({"noreply", "no-reply"})
_GITHUB_NOREPLY_HOST = "users.noreply.github.com"


@dataclass(frozen=True)
class Finding:
    """One hit: the 1-based line, the kind, and the value.

    The value is kept out of the repr, so a finding that ends up in a failed assertion or a
    log line does not print the name it found.
    """

    line: int
    kind: str
    value: str = field(repr=False)


def _address_is_allowed(local: str, domain: str) -> bool:
    if domain in _RESERVED_DOMAINS or domain.endswith(_RESERVED_TLDS):
        return True
    if any(domain.endswith("." + reserved) for reserved in _RESERVED_DOMAINS):
        return True
    # An exact host, not a suffix: "evilnoreply.github.com" is somebody's own domain.
    if local in _NOREPLY_LOCALS or domain == _GITHUB_NOREPLY_HOST:
        return True
    return f"{local}@{domain}" in ALLOWED_ADDRESSES


def _hits(text: str) -> Iterator[tuple[int, str, str]]:
    """Yield (offset, kind, value) for each finding. Allowed matches cost no line count."""
    if "sers" in text or "SERS" in text or "/home/" in text:
        for match in _PROFILE.finditer(text):
            segment = match.group(1).rstrip(".").casefold()
            if segment not in PLACEHOLDER_SEGMENTS:
                yield match.start(), "profile-path", segment
    if "pytest-of-" in text:
        for match in _PYTEST_TEMP.finditer(text):
            name = match.group(1).rstrip(".").casefold()
            if name not in PLACEHOLDER_SEGMENTS:
                yield match.start(), "pytest-temp", name
    if "@" in text:
        for match in _EMAIL.finditer(text):
            local, domain = match.group(1).casefold(), match.group(2).casefold()
            if not _address_is_allowed(local, domain):
                yield match.start(), "email", f"{local}@{domain}"


def find(text: str) -> list[Finding]:
    """Every finding in ``text``, in order of position."""
    return [
        Finding(line=text.count("\n", 0, offset) + 1, kind=kind, value=value)
        for offset, kind, value in sorted(_hits(text))
    ]


def tracked_files() -> list[str]:
    """The tracked paths, from one ``git ls-files -z``."""
    out = subprocess.run(
        ["git", "ls-files", "-z"],  # noqa: S607 - `git` intentionally resolved from PATH
        cwd=_REPO_ROOT,
        capture_output=True,
        check=True,
    ).stdout
    return [path for path in out.decode("utf-8").split("\0") if path]


def is_exempt(path: str) -> bool:
    """True for a repo-relative path the scan does not read (`EXEMPT_PATHS`)."""
    return path in EXEMPT_PATHS or path.startswith(
        tuple(prefix for prefix in EXEMPT_PATHS if prefix.endswith("/"))
    )


def scan_blobs(blobs: Iterable[tuple[str, bytes]]) -> dict[str, list[Finding]]:
    """Findings per path over `(path, bytes)` pairs, read one at a time.

    The one decision shared by the gate's whole-tree scan and the commit-time guard's
    staged scan: an exempt path and a binary blob are skipped, the rest is decoded and
    searched.
    """
    found: dict[str, list[Finding]] = {}
    for path, raw in blobs:
        if is_exempt(path) or b"\0" in raw[:8192]:
            continue
        findings = find(raw.decode("utf-8", errors="replace"))
        if findings:
            found[path] = findings
    return found


def _tracked_blobs() -> Iterator[tuple[str, bytes]]:
    for path in tracked_files():
        if is_exempt(path):
            continue  # before the read, so an exempt file costs no I/O
        try:
            yield path, (_REPO_ROOT / path).read_bytes()
        except OSError:
            continue  # tracked but absent from the working tree (deleted, not yet committed)


def scan_tracked() -> dict[str, list[Finding]]:
    """Findings per tracked path. Each file is read once; binary files are skipped."""
    return scan_blobs(_tracked_blobs())


def format_report(found: Mapping[str, list[Finding]]) -> str:
    """File, line and kind for each finding. The value is left out: CI logs are public."""
    lines = [
        f"{path}:{finding.line}: {finding.kind}"
        for path in sorted(found)
        for finding in found[path]
    ]
    lines.append(
        f"{len(lines)} finding(s). Replace the account name or address with a placeholder "
        "such as <acct>, or see scripts/enforcement/personal_detail.py for the allow-lists."
    )
    return "\n".join(lines)
