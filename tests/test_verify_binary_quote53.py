"""Item 53: `verify-binary-on-path` and quotes inside a command substitution (run a2-guards, unit quote53).

Reproduced on 2026-12-21 (`docs/dev/diagnosis/run-a2-guards/quote53.md`) from the two commit
messages the item's observations were later committed with (`b8ab857a`, `6e177c5b`): a pair of
`"` in a `-m "$(cat <<'EOF' ... EOF)"` body that spans a line break blocked the commit, with the
next line's first word reported as a missing binary. Inside `"$(...)"` the shell starts a new
quoting context; the splitter does not model that, so the guard's contract ("when parsing is
uncertain, ALLOW") applies to the whole command.
"""

from __future__ import annotations

import pytest

from scripts.enforcement.guards.verify_binary_on_path import decide

GC = "git " + "commit"
MISSING = "definitely-not-a-binary-q53"

# The body lines of the two observed messages (b8ab857a with its quotes put back, as the
# 2026-08-06 command most likely held them; 6e177c5b as committed).
FIRST = 'x\n\nholds "HEAD is a\n  genuine 2+-parent merge commit" constant'
SECOND = (
    "x\n\nObserved while testing: the data-scientist persona's own resume names a \"senior data\n"
    'scientist" colleague while its forbidden_inventions trap forbids claiming the title.'
)

MUST_ALLOW = [
    ("observed 2026-08-06, heredoc", f"{GC} -m \"$(cat <<'EOF'\n{FIRST}\nEOF\n)\""),
    ("observed 2026-10-22, heredoc", f"{GC} -m \"$(cat <<'EOF'\n{SECOND}\nEOF\n)\""),
    ("unquoted EOF", f'{GC} -m "$(cat <<EOF\n{FIRST}\nEOF\n)"'),
    # The class, not only the heredoc: any quotes inside a substitution inside double quotes.
    ("printf in $(), no heredoc", f"{GC} -m \"$(printf '%s' 'a \"b\nc\" d')\""),
    ("backtick substitution", f"{GC} -m \"`printf '%s' 'a \"b\nc\" d'`\""),
    ("backtick, cat heredoc", f"{GC} -m \"`cat <<'EOF'\n{FIRST}\nEOF\n`\""),
    ("backtick, echo with quotes", f'{GC} -m "`echo "a\n  genuine b"`"'),
    ("then another command", f"{GC} -m \"$(cat <<'EOF'\n{FIRST}\nEOF\n)\" && git log -1"),
    # Item 249: two refusals found in past transcripts, blocked before c729ad86 (`'^from'`, and
    # two words of a grep pattern). The second is cut down, with a made-up name in the pattern.
    (
        "quoted grep pattern in a nested substitution",
        'for s in a b; do grep -nE "argparse|sys.argv" $s.py | head -4; sed -n '
        '"$(($(grep -nE "^from doc_|^from check_doc" $s.py | cut -d: -f1)-6)),+6p" $s.py; done',
    ),
    (
        "quoted grep pattern in a substitution inside echo",
        'echo "hits: $(grep -aciE "value=|\'someone\'|Users.{1,2}someone" "$S/red-one.log")"',
    ),
]

MUST_BLOCK = [
    ("plain missing binary", f"{MISSING} --help"),
    ("missing binary after a quoted argument", f'echo "a b" && {MISSING} --help'),
    ("missing binary after a quote spanning a line", f'echo "a\nb" && {MISSING} --help'),
    ("missing binary after a commit -F", f"{GC} -F msg.txt && {MISSING} x"),
]


@pytest.mark.parametrize(("label", "command"), MUST_ALLOW)
def test_quotes_inside_a_substitution_do_not_block(label: str, command: str) -> None:
    result = decide(command)
    assert not result.blocked, f"{label}: {result}"


@pytest.mark.parametrize(("label", "command"), MUST_BLOCK)
def test_a_missing_binary_still_blocks(label: str, command: str) -> None:
    assert decide(command).blocked, label
