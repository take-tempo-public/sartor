"""verify-binary-on-path guard.

Blocks a `Bash` command whose leading binary is not found on `PATH`, with a
message naming exactly what was checked — instead of letting a multi-step
command die deep inside with a bare "command not found" once the missing
binary is finally reached. Owner-directed 2026-08-04 (see the
`project-verify-dont-assume-enforcement-gap` memory this branch inherited):
a session lost ~1h to two `Monitor` watches emitting nothing while a
required CI check was already red, because a `| jq` pipeline silently died
on a binary this machine does not have.

**Scope, stated plainly — do not overclaim (charter C-0).** This closes ONE
specific, deterministically-detectable slice of "verify, don't assume": a
missing binary on `PATH`. It does not, and cannot, verify that a *claim*
("I checked this") is actually true — that is not mechanizable (see
`scripts/enforcement/evidence.py`'s own "a ceremony check, not a truth
check" concession, and charter C-0 generally). Nothing in this module's
messages should say "never assume" or otherwise imply broader coverage than
a `PATH` lookup.

**Fail-open on uncertainty, by design.** A guard that misparses a
legitimate command and blocks it is worse than no guard — false BLOCKs cost
real work; false ALLOWs cost nothing this guard wasn't already failing to
catch. This module does not implement shell grammar. Whenever a construct
appears that this scanner does not model with confidence — unbalanced
quotes, `$(...)`/backtick command substitution, `(...)` subshells or
grouping, or a heredoc redirect (`<<`) — the ENTIRE command is treated as
unparseable and ALLOWED without any check (see `_split_top_level`). A `$(` or a
backtick inside quotes counts too (item 53, `_UNMODELED_ANYWHERE_RE`). Within
an otherwise-parseable command, a segment that resolves to a variable
expansion (`$FOO`) or that this guard cannot tokenize at all is skipped
(allowed) rather than guessed at.

**Deliberate exemptions (named, not silent):**
- Shell builtins/keywords (`cd`, `if`, `test`, `[`, ...) never resolve via
  `PATH` — checking them would either always miss or check the wrong thing.
- `command`, `which`, `type`, `hash` are themselves existence probes — the
  guard would be redundant with (and could shadow) the very check the
  command is already performing.
- A segment immediately followed by `||` is treated as an intentional,
  defensive probe (`foo --version || echo "no foo"`) and is not checked —
  the command's own author has already written a fallback path for exactly
  the failure this guard would otherwise flag. The segment on the OTHER
  side of the `||` (the fallback) is still checked normally.
- Wrapper binaries that take another program as an argument (`env`, `sudo`,
  `time`, `nice`, `nohup`, `xargs`, ...) are checked only for the wrapper
  itself, never the program they launch — recursing into wrapper semantics
  is out of scope for this pass; stated here rather than silently doing it
  halfway.
- A Git-Bash/MSYS-style absolute path (`/c/Users/...`) is skipped (allowed),
  never checked. **Hand-tested finding, not a hypothesis:** this hook runs
  under native Windows Python (see `reference-hook-manual-testing`'s Gotcha
  #3 — the same interpreter other guards' `pathlib`/`subprocess` calls hit),
  which does not understand `/c/...` notation the way Git Bash itself does.
  Probing this directly (see this branch's design note) showed a REAL,
  existing binary referenced via its `/c/...` form reads as missing —
  `shutil.which("/c/Users/.../python.EXE")` returns `None` even though the
  identical binary at the native `C:` path resolves fine and the
  command would run without issue under Git Bash. That is a false BLOCK, the
  mirror image of the false-ALLOW this exact path shape has historically
  produced in *other* guards' `cwd`/`file_path` resolution. Per this
  module's own fail-open rule, the fix is not a clever path translation
  (which risks getting a different case wrong in a different way) — it is
  refusing to guess: skip the check.
"""

from __future__ import annotations

import importlib.util
import re
import shutil
from typing import Any

from scripts.enforcement.guards.result import GuardResult
from scripts.enforcement.shell_split import split_top_level as _split_top_level
from scripts.enforcement.shell_split import tokenize

# Bash builtins/keywords that never resolve via PATH. Extend conservatively —
# an unrecognized leading word is treated as a real binary and checked, so
# omitting a builtin here risks a false BLOCK, not a false ALLOW.
_BUILTINS_AND_KEYWORDS = frozenset(
    {
        "cd",
        "echo",
        "pwd",
        "exit",
        "return",
        "break",
        "continue",
        "true",
        "false",
        ":",
        "export",
        "unset",
        "set",
        "shift",
        "read",
        "readonly",
        "local",
        "declare",
        "typeset",
        "let",
        "eval",
        "exec",
        "source",
        ".",
        "if",
        "then",
        "else",
        "elif",
        "fi",
        "for",
        "while",
        "until",
        "do",
        "done",
        "case",
        "esac",
        "function",
        "select",
        "in",
        "time",
        "[",
        "[[",
        "test",
        "trap",
        "wait",
        "jobs",
        "bg",
        "fg",
        "kill",
        "ulimit",
        "umask",
        "hash",
        "getopts",
        "alias",
        "unalias",
        "shopt",
        "pushd",
        "popd",
        "dirs",
        "history",
        "printf",
        # Brace-group reserved words (item 123). A leading `{` is dropped by
        # `_leading_binary_token` so the group's first command is still checked;
        # a lone `}` closes the group.
        "{",
        "}",
    }
)

# These commands ARE existence probes (or report on it) — never block them;
# see module docstring "Deliberate exemptions".
_PROBE_COMMANDS = frozenset({"command", "which", "type", "hash"})

_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")

# A Git-Bash/MSYS-style absolute path (`/c/...`, `/d/...`): a single letter
# directly under root. Native Windows Python does not resolve these (see
# module docstring, "Deliberate exemptions" — hand-tested, not assumed) —
# skip rather than risk a false BLOCK on a binary that is actually present.
_MSYS_ABS_PATH_RE = re.compile(r"^/[A-Za-z](?:/|$)")

# A name `importlib.util.find_spec` may be asked about without importing anything: one
# top-level identifier. A dotted name would import its parent package to resolve it.
_MODULE_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

_MESSAGE_HEADER = "BLOCKED (verify-binary-on-path): {names} not found on PATH."
_MESSAGE_FOOTER = (
    "This is a PATH lookup only — it does not verify what the command does or "
    "any claim you made about it (verifying a claim is not mechanizable; see "
    "charter C-0). If this is a false positive (a shell function, alias, or "
    "builtin this guard does not know about), that is exactly the fail-open "
    "case this guard is designed to also get wrong safely in the other "
    "direction — say so and proceed. Otherwise install/expose the binary on "
    "PATH, or fix the typo, before re-running."
)


def _leading_binary_token(segment: str) -> str | None:
    """The candidate binary token to check for `segment`, or `None` if there
    is nothing to check — a blank segment, a pure env-assignment, a shell
    builtin/keyword, an unresolvable variable/command substitution, or a
    dedicated existence-probe command. `None` always means "nothing checked
    here", never "blocked".
    """
    segment = segment.strip()
    if not segment:
        return None
    tokens = tokenize(segment)
    if tokens is None:
        return None  # unbalanced quote inside this segment -- fail open
    if tokens and tokens[0] == "{":
        tokens.pop(0)  # brace group (item 123): check the group's first command
    while tokens and _ENV_ASSIGN_RE.match(tokens[0]):
        tokens.pop(0)
    if not tokens:
        return None
    token = tokens[0]
    if token.startswith("$") or "$(" in token or "`" in token:
        return None  # variable/command substitution -- cannot resolve
    if len(token) >= 2 and token[0] == token[-1] and token[0] in "'\"":
        token = token[1:-1]
    if not token:
        return None
    if token in _BUILTINS_AND_KEYWORDS or token in _PROBE_COMMANDS:
        return None
    if _MSYS_ABS_PATH_RE.match(token):
        return None  # e.g. /c/Users/... -- native Windows Python can't resolve this; fail open
    return token


# Item 53: `$(` or a backtick ANYWHERE in the text, not only at the top level. The shared
# splitter fails open on these outside quotes, but inside `"$(...)"` the shell starts a new
# quoting context, so a `"` in a commit-message heredoc closed the splitter's outer quote and the
# next body line was checked as a binary (`'genuine' not found on PATH`, reproduced from
# b8ab857a's and 6e177c5b's messages; docs/dev/diagnosis/run-a2-guards/quote53.md). This guard
# alone fails open on the whole command; the splitter, shared with block-merge-to-main, is
# unchanged. `<<` is not here: a heredoc outside quotes already stops the splitter, and no `<<`
# without a substitution was seen to block. Cost, stated: a missing binary in such a command is
# not caught.
_UNMODELED_ANYWHERE_RE = re.compile(r"\$\(|`")


def decide(command: str) -> GuardResult:
    """Pure decision over a raw Bash command string."""
    if not command or not command.strip():
        return GuardResult.allow()
    if _UNMODELED_ANYWHERE_RE.search(command):
        return GuardResult.allow()  # item 53: a substitution or heredoc, even inside quotes

    split = _split_top_level(command)
    if split is None:
        return GuardResult.allow()  # uncertain parse -- fail open

    segments, operators = split
    missing: list[str] = []
    seen: set[str] = set()
    for index, segment in enumerate(segments):
        guarded_by_or = index < len(operators) and operators[index] == "||"
        if guarded_by_or:
            continue  # defensive probe -- author already handles absence
        token = _leading_binary_token(segment)
        if token is None:
            continue
        if shutil.which(token) is not None:
            continue
        if token not in seen:
            seen.add(token)
            missing.append(token)

    if not missing:
        return GuardResult.allow()

    names = ", ".join(f"'{name}'" for name in missing)
    return GuardResult.block(
        _MESSAGE_HEADER.format(names=names), *_python_dash_m_hints(missing), _MESSAGE_FOOTER
    )


def _python_dash_m_hints(missing: list[str]) -> list[str]:
    """Item 124: name the exact replacement for a missing tool this interpreter can import.

    Checked, not listed: a hint is given only when `importlib.util.find_spec` resolves the
    name here, so a missing tool with no importable module gets none. Only runs on the
    block path, so an allowed command pays nothing for it.
    """
    hints: list[str] = []
    for name in missing:
        if not _MODULE_NAME_RE.match(name):
            continue
        try:
            found = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError):
            found = False
        if found:
            hints.append(
                f"'{name}' is importable as a module by the Python running this hook: "
                f"run `python -m {name}` instead."
            )
    return hints


def claude_check(payload: dict[str, Any]) -> GuardResult:
    """Claude PreToolUse adapter: extract `tool_input.command`."""
    tool_input = payload.get("tool_input") or {}
    command = tool_input.get("command", "") or ""
    return decide(command)
