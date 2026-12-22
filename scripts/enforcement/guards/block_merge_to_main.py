"""block-merge-to-main guard.

Blocks `git merge`/`git push` targeting `main`/`master` unless the command (or
the caller's environment, for the git-native adapters) opts in with
`CLAUDE_CONFIRM_MERGE=1`. Ported from
`.claude-plugin/hooks/block-merge-to-main.sh` — and fixes the two defects
filed against it (`docs/dev/RELEASE_CHECKLIST.md`, "Portable-enforcement-core
migration" ledger row, Train-1 note, 2026-07-07):

(i) **merge-base/merge-tree false positive.** The original
    `\\bgit[[:space:]]+merge\\b` pattern's trailing `\\b` is satisfied at the
    `e`→`-` transition (both are non-word-adjacent), so a READ-ONLY
    `git merge-base main HEAD` (or `git merge-tree`) matched as if it were a
    real merge. Fixed with a negative lookahead: `merge` must NOT be
    immediately followed by `-` (a real `git merge` invocation is always
    followed by whitespace, an option, a ref, or end of string).

(ii) **cwd resolved in the hook's own process, not the caller's worktree.**
     The dominant "checkout main, then `git merge feature --no-ff`" direction
     resolved HEAD via a bare `git rev-parse --abbrev-ref HEAD`, which runs in
     the hook *process's* ambient cwd. Under W-1 (parallel worktree sessions)
     that cwd is not guaranteed to be the invoking agent's own worktree, so a
     session working in a feature-branch worktree could be judged against
     whatever branch the main checkout happens to sit on (or vice versa).
     Fixed by resolving against the invocation's own working directory, taken
     from the PreToolUse hook-input `cwd` field every hook receives alongside
     `tool_input` (see `plugin-dev:hook-development`) — never the hook
     process's own ambient cwd.

The git-native adapters (`git_operation_check` / `git_push_check`) don't need
either fix: git itself supplies the exact operation (a real merge/push, never
`merge-base`) and resolves HEAD in the invoking worktree by construction, so
there is no regex to tighten and no cwd to hand off.

**Wiki-freshness extension (`ci/doc-merge-gate`, merge=publish gate item 5).**
`docs/dev/documentation-architecture.md` ("Gates — merge = publish") names this
guard as the intended home for the freshness check: a merge to `main` is the
moment the (future) hosted site would republish a stale wiki. Once a command
would otherwise be ALLOWED (not targeting main, or targeting main with
`CLAUDE_CONFIRM_MERGE=1` already present), `_wiki_freshness_result()` runs
`scripts/wiki_freshness.check()` against the invoking worktree and blocks if
the drift is past `wiki_freshness.BLOCK_THRESHOLD`. Deliberately **not**
bypassed by `CLAUDE_CONFIRM_MERGE=1` — that token confirms the merge *target*,
not doc freshness; the only way through is lowering the un-inspected count
(item 98): a scoped `/wiki-self-update` pass that records its coverage, or a
full pass that advances the checkpoint (`wiki_freshness.CLEAR_HINT`), mirroring the
`DOC-STATUS` gate's no-escape-hatch design. Silent (allows) when there is no
real ingest baseline yet — same "sentinel = not an error" rule
the `wiki-freshness-reminder` hook already uses.

**Wiki-freshness re-scope to push-only (`chore/merge-channel-alignment`,
2026-07-19).** The arm above was wired to *both* merge and push. That made a
branch which had just refreshed the wiki unmergeable: standing on `main` to
merge it, `_wiki_freshness_result()` read **main's** still-stale checkpoint
against **main's** HEAD and blocked — the block was triggered by the state the
merge would fix. Observed on `refactor/css-cascade-collapse` (RELEASE_CHECKLIST
carry-forward item 18, filed then dissolved here rather than patched).

The fix is not a better drift computation; it is putting the check at the right
event. **A local merge publishes nothing** — so it carries no freshness arm now.
The publish moments are:
  * `git push origin main` — still gated here (see `git_push_check` / the push
    branch of `decide`), because that genuinely republishes.
  * the **PR merge** — gated in CI, not locally: `tests/test_wiki_freshness_gate.py`
    runs inside `python -m scripts.gate`, which is the required
    "Lint, type-check, test" status check on every PR to `main`. CI evaluates the
    PR's *merge ref*, i.e. the post-merge state — precisely the thing the local
    hook could not see and got wrong.
Since `main` is PR-only under branch protection, that PR-side CI check is the
enforcement point that actually matters; the local arms are the backstop for the
two paths CI cannot observe (a local merge, and a direct push).

**Judged by segment, not by raw text (items 136 + 149, `fix/hook-guard-false-blocks`).** The
three regexes used to run over the whole command string, which failed both ways: merge *text*
in an argument (`grep -E 'git merge --no-ff|main' ...`) blocked (136), and a real merge with a
git global option in front (`git -C . merge main`) was allowed, because the regexes needed
`merge` right after `git` (149). `targets_main` now splits the command at top-level operators
(`scripts/enforcement/shell_split.py`, shared with `verify-binary-on-path`) and judges each
segment by its command word:

  * `git` -- read past its global options to the subcommand. `merge`/`push` are judged on
    their arguments **and** by the raw regexes on that segment, so a git merge or push can
    only gain a block, never lose one. Any other subcommand is ignored unless a bare `merge`
    or `push` word appears in it (an unknown global option could have hidden the real
    subcommand); then the segment gets the raw regexes.
  * a text-only command (`grep`, `rg`, `echo`, `printf`, `cat`, ...) -- ignored: its
    arguments are text, and it cannot run them.
  * anything else -- interpreters (`bash -c`, `python`), `eval`, `xargs`, `sudo`, a brace
    group -- gets the raw regexes on that segment, widened to allow global options.

Heredoc bodies are cut out before splitting and get the raw regexes, since a body may be
executed by whatever reads it. The one exception (item 229, run `a2-guards`): in a line where
every segment is a text-only command or a `cd`/`pushd`/`popd` and no `$(` or backtick runs
(`_runs_nothing`), a body is only text and is not judged, unless its delimiter is unquoted and
it holds a `$(` or a backtick, which the shell runs whatever reads the body. It applies only when
every `<<` the cut took is one bash reads as a heredoc (`_cut_heredocs`'s `operators_plain`: no
quote, comment or backslash before it, and a delimiter that ends where the shell's word ends;
two security reviews found ways past without these). A shell differential in
`tests/test_merge_guard_heredoc_forms.py` runs every case the guard allows under real bash with
a logging fake `git`, and fails on a merge the guard let through. Before that, the
word `cd` anywhere in a body fed to `cat` made the place unknown and blocked a later merge line,
even in prose. A command the splitter cannot model (`$(...)`, backticks, subshells, an unclosed
heredoc) gets the raw regexes on the whole text, as before. So the parser can stop
over-blocking only where the text is provably an argument to, or the input of, a command that
cannot execute it; everywhere it is unsure, it fails closed. **Known limit (C-0):** a heredoc
body fed to something that can run it (a shell, Python) that merely *mentions* a merge to main
(Python source, prose) still blocks.

**Judged by where the merge lands, not by the word `main` (item 210, `fix/merge-guard-direction`).**
A parsed `git merge` used to block whenever an argument contained `main`, wherever it ran, and
was otherwise judged only by the branch at the payload's `cwd`. Both halves were wrong
(`docs/dev/diagnosis/merge-guard-direction.md`): bringing a feature branch up to date
(`git merge origin/main`) was refused, and `git checkout main && git merge x`,
`cd <main worktree> && git merge x` and `git -C <main worktree> merge x` were allowed from a
feature branch. The verdict now follows the one command line:

  * **Where.** It starts at the payload's `cwd` and follows `cd`/`pushd` to a literal path and
    `git -C <path>`. On Windows a Git Bash `/c/...` path is read as `c:/...`. A target it cannot
    read (`cd -`, `cd` alone, a variable, `popd`, `--git-dir`, `--work-tree`, `GIT_DIR=`) makes
    the place unknown.
  * **Which branch.** A `git checkout`/`git switch` earlier in the line to `main`/`master`, or
    to something it cannot read (`-`, a variable), marks the tree as possibly on `main` for the
    rest of the line. A switch to any other named branch changes nothing: a switch can fail and
    leave the merge where it started, so it never removes a block.
  * **The merge.** Lands on `main`, or somewhere unknown: block. Lands on another branch: allow,
    whatever it names. A parsed merge is no longer also run through the raw regexes.

Text the guard cannot parse into commands keeps the old rule, so `bash -c 'git merge main'` on
a feature branch still blocks; that text now also blocks when it holds a merge together with a
`checkout`, `switch`, `cd`, `pushd`, `popd`, `-C`, `--git-dir` or `--work-tree`. When the
payload's own `cwd` is not a repository the old word test still applies.

A segment holding a `$(` or a backtick that the shell would run (outside single quotes, not
backslash-escaped) also gets the raw regexes, whatever its command word: `echo "$(git merge
x)"` runs the merge, and the text-only rule used to let it through on `main`. **Known limits (C-0):**
`git symbolic-ref HEAD ...`, an `export GIT_DIR=...`, an `eval` that changes directory and a
switch made inside a script the command runs are not modelled; `&&`, `||`, `;` and `|` are all
read as "runs next", so a switch that did not run can still add a block.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from scripts.enforcement.gitutil import git_branch
from scripts.enforcement.guards.result import GuardResult
from scripts.enforcement.shell_split import split_top_level, tokenize
from scripts.wiki_freshness import BLOCK_THRESHOLD as _WIKI_BLOCK_THRESHOLD
from scripts.wiki_freshness import CLEAR_HINT as _WIKI_CLEAR_HINT
from scripts.wiki_freshness import check as _wiki_freshness_check

_CONFIRM_TOKEN = "CLAUDE_CONFIRM_MERGE=1"  # noqa: S105 - not a credential; the literal escape-hatch token this guard's command-string parser matches

# Defect (i): `(?!-)` refuses to match when `merge` is immediately followed by
# `-` (merge-base / merge-tree / any future `git merge-*` plumbing subcommand).
# Item 149: up to six words (global options and their values, `-C .`, `-c k=v`) may sit
# between `git` and the subcommand. Bounded so a long line cannot pair a far-off `git` with an
# unrelated `merge`.
_GIT_PREFIX = r"\bgit(?:\s+\S+){0,6}?\s+"
_MERGE_MAIN_RE = re.compile(_GIT_PREFIX + r"merge(?!-)\b.*\b(?:main|master)\b")
_MERGE_RE = re.compile(_GIT_PREFIX + r"merge(?!-)\b")
_PUSH_MAIN_RE = re.compile(_GIT_PREFIX + r"push\b.*\borigin\s+(?:main|master)\b")
_MAIN_WORD_RE = re.compile(r"\b(?:main|master)\b")
# Item 210, for text that is not parsed into commands: a branch switch, and anything that can
# move a merge to another directory. Deliberately loose; each only ever adds a block.
_SWITCH_RE = re.compile(_GIT_PREFIX + r"(?:checkout|switch)\b")
_MOVE_RE = re.compile(
    r"\b(?:cd|pushd|popd)\b|(?<![\w-])-C(?![\w-])|--git-dir|--work-tree|\bGIT_(?:DIR|WORK_TREE)="
)
# Any expansion at all. In text that is not parsed, one can supply the option or the
# subcommand (`git $OPTS merge x`), so a merge beside one cannot be placed.
_EXPANSION_RE = re.compile(r"[$`]")
# A backslash in front of any character but a newline: the shell drops it (`c\d` is `cd`).
_BACKSLASH_RE = re.compile(r"\\(.)")
# A line continuation: an unescaped backslash at the end of a line (an even run of backslashes
# before it is kept, those are literal). The shell joins the two lines (item 211).
_CONTINUATION_RE = re.compile(r"(?<!\\)((?:\\\\)*)\\\r?\n")

_MAIN_BRANCHES = frozenset({"main", "master"})
_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_GIT_PLACE_ENV = ("GIT_DIR=", "GIT_WORK_TREE=")
_GIT_PLACE_OPTIONS = frozenset({"--git-dir", "--work-tree"})
_DIRECTORY_COMMANDS = frozenset({"cd", "pushd", "popd"})
_SWITCH_SUBCOMMANDS = frozenset({"checkout", "switch"})
# `git checkout -b <new>`, `git switch -c <new>`: the branch landed on is the option's value.
_NEW_BRANCH_OPTIONS = frozenset({"-b", "-B", "-c", "-C", "--orphan"})
# A path or ref this guard cannot read from the text alone: expansion, a glob, `~`, `@{-1}`.
_UNREADABLE_RE = re.compile(r"[$`*?~]|@\{")
# A ref name never holds a backslash or a quote, so one left in the token means the shell
# would rewrite it (`ma\in` is `main` to bash): unreadable, not "another branch".
_UNREADABLE_REF_RE = re.compile(r"[$`*?~\\'\"]|@\{")
# `builtin cd`, `command git ...`: the word after the prefix is the command.
_COMMAND_PREFIXES = frozenset({"builtin", "command"})
_MSYS_DRIVE_RE = re.compile(r"^/([A-Za-z])(?=/|$)")

# Commands whose arguments are only ever text: they cannot run a merge they mention. Kept
# short on purpose. `sed` (GNU `e`), `awk` (`system()`), `find -exec` and `xargs` CAN execute,
# so they are absent and get the raw regexes.
_TEXT_ONLY_COMMANDS = frozenset(
    {"grep", "egrep", "fgrep", "rg", "echo", "printf", "cat", "head", "tail", "wc", "less", "tee"}
)
# What the shell runs inside an unquoted heredoc body (`<<EOF`, not `<<'EOF'`), whatever reads it.
_BODY_SUBSTITUTION_RE = re.compile(r"\$\(|`")
# Text before a `<<` that can put it inside a quote, a comment or an escape (item 229, the
# security review of aa6c6a2f): with one present, the cut cannot be trusted to have found a
# real heredoc, so no body is skipped.
_NOT_PLAIN_RE = re.compile(r"['\"`#\\]")
# Where a heredoc delimiter word may end: the line's end, a blank or a shell metacharacter.
_DELIMITER_END_RE = re.compile(r"$|[\s;&|<>()]")

# git global options that consume the NEXT word as their value (`git -C <path> merge`).
# Others (`--no-pager`, `-P`, `--git-dir=<x>`) are a single word.
_GIT_VALUE_OPTIONS = frozenset(
    {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix"}
)

# A heredoc operator: `<<EOF`, `<<-EOF`, `<<'EOF'`, `<<"EOF"`; never `<<<` (a here-string), and
# never `\<<` (item 229: bash reads an escaped `<` and a redirect, so the lines after it run as
# commands; the shell differential in tests/test_merge_guard_heredoc_forms.py observed a merge
# run that way). Not recognised, those lines are judged as commands: a miss fails closed.
_HEREDOC_RE = re.compile(r"(?<![<\\])<<(?!<)(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")

_MESSAGE_LINES = (
    "BLOCKED (block-merge-to-main): git merge/push targeting main or master.",
    "`main` is PR-only: branch protection requires a pull request + passing checks, so a "
    "local merge/push is rejected for a non-admin and silently bypasses those checks for an "
    "admin. Land work with: git push -u origin <branch> -> open the PR -> wait for required "
    "checks -> gh pr merge <n> --merge (never --squash/--rebase) -> git pull --ff-only.",
    "If you really intend this anyway, prefix the command with: CLAUDE_CONFIRM_MERGE=1",
    "Example: CLAUDE_CONFIRM_MERGE=1 git merge feature-branch --no-ff -m '...'",
)


def _wiki_freshness_result(invocation_cwd: str) -> GuardResult | None:
    """None = no objection; a block GuardResult when the wiki is stale past threshold.

    `invocation_cwd` must be the invoking worktree (never this file's own on-disk
    location) — see module docstring "defect (ii)" and `scripts/wiki_freshness.py`'s
    module docstring for why.
    """
    ok, drift = _wiki_freshness_check(Path(invocation_cwd or "."))
    if ok:
        return None
    return GuardResult.block(
        f"BLOCKED (block-merge-to-main): docs/wiki/ has {drift} un-inspected wiki-relevant "
        f"file(s) since the last full ingest (>= the {_WIKI_BLOCK_THRESHOLD}-file "
        "merge=publish threshold — see scripts/wiki_freshness.py).",
        _WIKI_CLEAR_HINT,
        "Not bypassed by CLAUDE_CONFIRM_MERGE=1 (that token confirms the merge target, "
        "not doc freshness); python scripts/wiki_freshness.py prints the relevant / covered "
        "/ un-inspected figures, /wiki-lint the drift report.",
    )


def _resolve(base: str | None, target: str | None) -> str | None:
    """The directory `target` names from `base`; `None` when the text alone cannot say."""
    if target is None or target == "-" or _UNREADABLE_RE.search(target):
        return None
    if os.name == "nt":
        target = _MSYS_DRIVE_RE.sub(lambda m: m.group(1) + ":", target)
    if os.path.isabs(target):
        return os.path.normpath(target)
    if base is None:
        return None
    return os.path.normpath(os.path.join(base, target))


def _directory_target(word: str, args: list[str]) -> str | None:
    """Where a `cd`/`pushd` goes; `None` for `popd`, a bare `cd`, `cd -` and option-only forms."""
    if word == "popd":
        return None
    for arg in args:
        if arg == "-" or not arg.startswith("-"):
            return arg
    return None


def _switch_target(args: list[str]) -> str | None:
    """The branch a `git checkout`/`git switch` lands on; `None` when it switches nothing
    (`git checkout -- <path>`). A new-branch option's value wins over the start point."""
    for i, arg in enumerate(args):
        if arg == "--":
            return None
        if arg in _NEW_BRANCH_OPTIONS:
            return args[i + 1] if i + 1 < len(args) else "-"
        if arg == "-" or not arg.startswith("-"):
            return arg
    return None


class _Verdict:
    """Accumulates what the segments say, in order: where a merge would run and whether an
    earlier switch may have put the tree on `main`. Each directory's branch is read at most
    once, lazily, and only when a merge needs it."""

    def __init__(self, invocation_cwd: str) -> None:
        self._start = invocation_cwd or "."
        self._where: str | None = self._start  # None: the line moved somewhere unreadable
        self._moved = False
        self._switched = False  # an earlier checkout/switch may have landed on main
        self._branches: dict[str, str] = {}
        self.merge_main = False
        self.push_main = False

    def _branch(self, directory: str) -> str:
        if directory not in self._branches:
            self._branches[directory] = git_branch(directory)
        return self._branches[directory]

    def _on_main(self) -> bool:
        return self._branch(self._start) in _MAIN_BRANCHES

    def move(self, target: str | None) -> None:
        self._moved = True
        self._where = _resolve(self._where, target)

    def switch(self, target: str | None) -> None:
        """Only ever adds: `main`, or a target the text cannot name, marks the rest of the line."""
        if target is None:
            return
        unreadable = target == "-" or _UNREADABLE_REF_RE.search(target) is not None
        # Lower-cased: refs are case-insensitive on Windows and macOS file systems.
        if unreadable or target.rsplit("/", 1)[-1].lower() in _MAIN_BRANCHES:
            self._switched = True

    def _lands_on_main(self, directory: str | None, moved: bool, args: list[str]) -> bool:
        if self._switched or directory is None:
            return True
        branch = self._branch(directory)
        if branch.lower() in _MAIN_BRANCHES:
            return True
        if branch:
            return False
        # No branch could be read. After a move that is an unknown place: fail closed. At the
        # payload's own cwd it is "not a repository", where the old word test still stands.
        return moved or any(_MAIN_WORD_RE.search(arg) for arg in args)

    def raw(self, text: str, *, heredoc_body: bool = False) -> None:
        """The old whole-text judgment, applied to `text` (widened for global options), plus
        item 210's: text that switches or moves cannot be followed, so it marks the rest of
        the line; a merge beside an expansion cannot be placed, so it blocks. A heredoc body
        looks for the expansion only on a line that holds the merge: prose there is full of
        `$` signs. Its continued lines are joined first, as the shell would join them, so an
        expansion on the line before a continued merge is beside it (item 211). Read with
        backslashes dropped, as the shell would run it (`c\\d` is `cd`)."""
        if heredoc_body:
            text = _CONTINUATION_RE.sub(r"\1", text)
        text = _BACKSLASH_RE.sub(r"\1", text)
        if _MERGE_MAIN_RE.search(text):
            self.merge_main = True
        if _PUSH_MAIN_RE.search(text):
            self.push_main = True
        has_merge = _MERGE_RE.search(text) is not None
        if _SWITCH_RE.search(text):
            self._switched = True
        if _MOVE_RE.search(text):
            self._moved = True
            self._where = None
        if self.merge_main or not has_merge:
            return
        beside_merge = (
            "\n".join(line for line in text.split("\n") if _MERGE_RE.search(line))
            if heredoc_body
            else text
        )
        self.merge_main = (
            _EXPANSION_RE.search(beside_merge) is not None
            or self._on_main()
            or self._lands_on_main(self._where, self._moved, [])
        )

    def merge(self, args: list[str], directories: list[str], placed_elsewhere: bool) -> None:
        directory = None if placed_elsewhere else self._where
        for target in directories:
            directory = _resolve(directory, target)
        if self._lands_on_main(directory, self._moved or bool(directories), args):
            self.merge_main = True

    def push(self, args: list[str]) -> None:
        positional = [a for a in args if not a.startswith("-")]
        for refspec in positional[1:]:  # positional[0] is the remote
            dst = refspec.lstrip("+").rsplit(":", 1)[-1].removeprefix("refs/heads/")
            if dst in _MAIN_BRANCHES:
                self.push_main = True


def _cut_heredocs(command: str) -> tuple[str, list[tuple[str, bool]], bool] | None:
    """`(command_without_heredoc_bodies, [(body, delimiter_quoted), ...], operators_plain)`,
    or `None` if a heredoc never closes.

    Quote-unaware on purpose: a `<<WORD` inside quotes, a comment or after a backslash is taken
    for a heredoc too, which moves real command lines into a "body". While every body was
    judged that could only add a block. A body may now be skipped (item 229), so
    `operators_plain` says whether that is safe: it is True only when no text before any
    operator, on its line or an earlier kept line, holds a character that can open a quote, a
    comment or an escape (`_NOT_PLAIN_RE`). Then every `<<` the cut took is one the shell reads
    as a heredoc. Fail closed: a quoted file name before the `<<` costs the skip, not the block.
    """
    if "<<" not in command:
        return command, [], True
    kept: list[str] = []
    bodies: list[tuple[str, bool]] = []
    pending: list[tuple[bool, str, bool]] = []  # (strip_tabs, delimiter, quoted), in order
    body: list[str] = []
    plain = True
    for line in command.split("\n"):
        if pending:
            strip_tabs, delimiter, quoted = pending[0]
            if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                bodies.append(("\n".join(body), quoted))
                body = []
                pending.pop(0)
            else:
                body.append(line)
            continue
        for match in _HEREDOC_RE.finditer(line):
            pending.append((match.group(1) == "-", match.group(3), bool(match.group(2))))
            before = "\n".join([*kept, _HEREDOC_RE.sub("", line[: match.start()])])
            plain = plain and _NOT_PLAIN_RE.search(before) is None
            # The delimiter must end where the shell's word ends. `<<E"O"F` is `EOF` to bash, not
            # the `E` this regex took (the second security review).
            plain = plain and _DELIMITER_END_RE.match(line, match.end()) is not None
        kept.append(_HEREDOC_RE.sub("", line))
    if pending:
        return None
    return "\n".join(kept), bodies, plain


def _has_substitution(segment: str) -> bool:
    """True if `segment` holds a `$(` or a backtick the shell would run: outside single quotes
    and not backslash-escaped. One left-to-right pass."""
    single = double = False
    i = 0
    while i < len(segment):
        ch = segment[i]
        if single:
            single = ch != "'"
        elif ch == "\\":
            i += 1  # the next character is escaped
        elif ch == '"':
            double = not double
        elif ch == "'" and not double:
            single = True
        elif ch == "`" or segment.startswith("$(", i):
            return True
        i += 1
    return False


def _git_subcommand(tokens: list[str]) -> tuple[str, list[str], list[str], bool]:
    """`(subcommand, its_args, -C directories in order, placed_elsewhere)` for a `git ...` token
    list, past git's global options. `placed_elsewhere` is a `--git-dir`/`--work-tree`."""
    i = 1
    directories: list[str] = []
    placed_elsewhere = False
    while i < len(tokens) and tokens[i].startswith("-"):
        option = tokens[i]
        if option == "-C" and i + 1 < len(tokens):
            directories.append(tokens[i + 1])
        if option.split("=", 1)[0] in _GIT_PLACE_OPTIONS:
            placed_elsewhere = True
        i += 2 if option in _GIT_VALUE_OPTIONS else 1
    if i >= len(tokens):
        return "", [], directories, placed_elsewhere
    return tokens[i], tokens[i + 1 :], directories, placed_elsewhere


def _judge_segment(segment: str, verdict: _Verdict) -> None:
    tokens = tokenize(segment)
    if tokens is None:
        verdict.raw(segment)
        return
    if _has_substitution(segment):
        # A substitution runs what it holds whatever the command word is, so `echo "$(git merge
        # x)"` is a merge. The splitter lets one through inside double quotes (item 210, O-7).
        verdict.raw(segment)
    env_places = False
    while tokens and _ENV_ASSIGN_RE.match(tokens[0]):
        env_places = env_places or tokens[0].startswith(_GIT_PLACE_ENV)
        tokens.pop(0)
    while tokens and tokens[0].lstrip("\\") in _COMMAND_PREFIXES:
        tokens.pop(0)
    if not tokens:
        return
    tokens[0] = tokens[0].lstrip("\\")  # `\cd` is `cd` with alias lookup off
    word = tokens[0]
    if "\\" in word or (word == "git" and "\\" in segment):
        # The shell drops the backslash, so `c\d` moves and `git mer\ge` merges. The tokens
        # cannot be trusted; the raw regexes read the text with backslashes dropped.
        verdict.raw(segment)
        return
    if word in _DIRECTORY_COMMANDS:
        verdict.move(_directory_target(word, tokens[1:]))
        return
    if word in _TEXT_ONLY_COMMANDS:
        return
    if word != "git":
        verdict.raw(segment)
        return
    subcommand, args, directories, placed_elsewhere = _git_subcommand(tokens)
    if subcommand == "merge":
        verdict.merge(args, directories, placed_elsewhere or env_places)
    elif subcommand == "push":
        verdict.push(args)
        verdict.raw(segment)
    elif subcommand in _SWITCH_SUBCOMMANDS:
        verdict.switch(_switch_target(args))
    elif not _SWITCH_SUBCOMMANDS.isdisjoint(tokens) or "merge" in tokens or "push" in tokens:
        verdict.raw(segment)  # an unknown global option may have hidden the subcommand


def _runs_nothing(segments: list[str]) -> bool:
    """True if no segment can run a command: each is a text-only command or a `cd`/`pushd`/
    `popd`, read as `_judge_segment` reads it, with no `$(` or backtick the shell would run and
    no variable assignment in front (one can make a text command run things).

    Item 229's seventh over-block: in such a line a heredoc body is only text, so it is not
    judged. One segment that can run anything (`bash`, `sh x.sh`, `python`, `git`, a pipe into
    one of them, an unparsed segment) and every body is judged as before.
    """
    for segment in segments:
        tokens = tokenize(segment)
        if tokens is None or _has_substitution(segment):
            return False
        # Assignments in front are NOT skipped, unlike `_judge_segment`: one can make a text
        # command run things (`LESSOPEN='|bash %s' less`), and left in place it is the command
        # word, which is never a text command, so the line is not inert.
        while tokens and tokens[0].lstrip("\\") in _COMMAND_PREFIXES:
            tokens.pop(0)
        if not tokens:
            continue
        word = tokens[0].lstrip("\\")
        if "\\" in word or word not in _TEXT_ONLY_COMMANDS | _DIRECTORY_COMMANDS:
            return False
    return True


def _judge(command: str, invocation_cwd: str) -> _Verdict:
    verdict = _Verdict(invocation_cwd)
    cut = _cut_heredocs(command)
    split = split_top_level(cut[0]) if cut is not None else None
    if cut is None or split is None:
        verdict.raw(command)
        return verdict
    inert = cut[2] and _runs_nothing(split[0])
    for body, quoted in cut[1]:
        # Item 229: a body read only by text commands, in a line that runs nothing, is text. An
        # unquoted body still runs its `$(` and backticks whatever reads it, so it stays judged.
        if inert and (quoted or _BODY_SUBSTITUTION_RE.search(body) is None):
            continue
        verdict.raw(body, heredoc_body=True)
    for segment in split[0]:
        _judge_segment(segment, verdict)
    return verdict


def targets_main(command: str, invocation_cwd: str) -> bool:
    """True if `command` is a merge/push that lands on `main`/`master`.

    `invocation_cwd` is where the command line starts (defect ii) — it must be the
    invoking agent's own working directory (the PreToolUse `cwd` field), never the
    hook process's ambient cwd. A merge is placed from there (item 210) and segments
    are judged as the module docstring describes.
    """
    verdict = _judge(command, invocation_cwd)
    return verdict.merge_main or verdict.push_main


def decide(command: str, invocation_cwd: str) -> GuardResult:
    """Pure decision for the Claude Bash-command-string path.

    The wiki-freshness arm is scoped to **push** only (see module docstring
    "Wiki-freshness re-scope"): a local merge publishes nothing, so gating it on
    doc freshness blocked the one branch that had just refreshed the wiki.
    """
    verdict = _judge(command, invocation_cwd)
    if not (verdict.merge_main or verdict.push_main):
        return GuardResult.allow()
    if _CONFIRM_TOKEN not in command:
        return GuardResult.block(*_MESSAGE_LINES)
    if verdict.push_main:
        return _wiki_freshness_result(invocation_cwd) or GuardResult.allow()
    return GuardResult.allow()


def claude_check(payload: dict[str, Any]) -> GuardResult:
    """Claude PreToolUse adapter: extract `tool_input.command` + top-level `cwd`."""
    tool_input = payload.get("tool_input") or {}
    command = tool_input.get("command", "") or ""
    invocation_cwd = payload.get("cwd", "") or ""
    return decide(command, invocation_cwd)


def git_operation_check(
    current_branch: str, env: Mapping[str, str] | None = None, repo_root: str = "."
) -> GuardResult:
    """Native git `pre-merge-commit` adapter.

    Git already knows this IS a real merge (plumbing commands like
    `merge-base`/`merge-tree` never invoke this hook) and already resolves
    HEAD correctly in the invoking worktree — no regex, no cwd handoff.

    `repo_root` is **currently unread** and retained deliberately: it is part of
    this adapter's published signature (the git `pre-merge-commit` wiring and the
    enforcement-core tests both pass it), and it was the wiki-freshness arm's
    argument before that arm was scoped to push-only. Keeping it costs nothing and
    avoids a signature break; re-adding a repo-scoped check here would use it.
    """
    if env is None:
        env = os.environ
    if current_branch not in ("main", "master"):
        return GuardResult.allow()
    if env.get("CLAUDE_CONFIRM_MERGE") != "1":
        return GuardResult.block(*_MESSAGE_LINES)
    # No wiki-freshness arm here: a local merge publishes nothing. The publish
    # moment is the push (below) or the PR merge (gated in CI by the required
    # `tests/test_wiki_freshness_gate.py` check). See module docstring.
    return GuardResult.allow()


def git_push_check(
    remote_ref: str, env: Mapping[str, str] | None = None, repo_root: str = "."
) -> GuardResult:
    """Native git `pre-push` adapter.

    Git supplies the exact remote ref being updated (e.g. `refs/heads/main`)
    on stdin — no shell-string regex parsing needed at all. `repo_root` defaults
    to "." for the same reason as `git_operation_check`.
    """
    if env is None:
        env = os.environ
    branch = remote_ref.removeprefix("refs/heads/")
    if branch not in ("main", "master"):
        return GuardResult.allow()
    if env.get("CLAUDE_CONFIRM_MERGE") != "1":
        return GuardResult.block(*_MESSAGE_LINES)
    return _wiki_freshness_result(repo_root) or GuardResult.allow()
