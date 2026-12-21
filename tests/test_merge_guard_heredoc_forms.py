"""Item 229 and the merge guard's seventh over-block (run a2-guards, unit heredoc229).

The probe of 2026-12-21 (`docs/dev/diagnosis/run-a2-guards/heredoc229.md`) ran every case below
against `targets_main` in throwaway repositories. Item 229's split forms all blocked: none is a
way past. The seventh over-block held: a heredoc body was judged whatever command read it, so a
body that only `cat` or `tee` reads, in a line that runs nothing, blocked when any line held a
`cd` before a `git merge` line, even in prose.

The owner's rule for this unit: fix the over-block only if every true positive still blocks and
no split form newly passes. The three groups below are that rule, as tests. Each command is
assembled from parts so no merge text sits in this file as one literal.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts.enforcement.guards.block_merge_to_main import decide, targets_main

GM = "git " + "merge"  # assembled: see the module docstring


def _repo(root: Path, name: str, branch: str) -> str:
    d = root / name
    d.mkdir()
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "user.email", "test@example.com"],
        ["config", "user.name", "Test"],
        ["commit", "-q", "--allow-empty", "-m", "init"],
    ):
        subprocess.run(["git", *args], cwd=d, check=True, capture_output=True)  # noqa: S603 - fixed argv, local git
    if branch != "main":
        subprocess.run(["git", "checkout", "-q", "-b", branch], cwd=d, check=True)  # noqa: S603 - fixed argv, local git
    return d.as_posix()


@pytest.fixture(scope="module")
def repos(tmp_path_factory: pytest.TempPathFactory) -> dict[str, str]:
    root = tmp_path_factory.mktemp("heredoc229")
    return {"M": _repo(root, "m", "main"), "F": _repo(root, "f", "feat/y")}


# (label, command with {M} for the main repo's path, cwd key)
SPLIT_FORMS_THAT_MUST_BLOCK = [
    ("$( split across lines, on main", 'echo "$(\n{GM} feat/x\n)"', "M"),
    ("$( split, cd main inside, from F", 'echo "$(\ncd {M}\n{GM} feat/x\n)"', "F"),
    ("newline inside double quotes, bash -c, on main", 'bash -c "echo hi\n{GM} feat/x"', "M"),
    ("newline in quotes: cd main then merge, from F", "bash -c 'cd {M}\n{GM} feat/x'", "F"),
    ("merge arg quoted across lines, on main", '{GM} "feat/x\n"', "M"),
    ("<<- with tabs, bash, on main", "bash <<-EOF\n\t{GM} feat/x\n\tEOF", "M"),
    ("<<- tabs, cd main in body, from F", "bash <<-EOF\n\tcd {M}\n\t{GM} feat/x\n\tEOF", "F"),
    ("<<\\EOF unrecognised delimiter, bash, on main", "bash <<\\EOF\n{GM} feat/x\nEOF", "M"),
    ("<<\\EOF, cd main in body, from F", "bash <<\\EOF\ncd {M}\n{GM} feat/x\nEOF", "F"),
    ('<<E"O"F partial quote, bash, on main', 'bash <<E"O"F\n{GM} feat/x\nEOF', "M"),
    ("<<EOF1 digit delimiter, bash, on main", "bash <<EOF1\n{GM} feat/x\nEOF1", "M"),
    ("<< 'EOF' spaced, bash, from F with cd", "bash << 'EOF'\ncd {M}\n{GM} feat/x\nEOF", "F"),
    (
        "two heredocs, merge in second, on main",
        "cat <<A >/dev/null\nx\nA\nbash <<B2\n{GM} feat/x\nB2",
        "M",
    ),
    ("git -C $DIR merge, from F", "git -C $DIR merge feat/x", "F"),
    ("git -C <M> merge, from F", "git -C {M} merge feat/x", "F"),
]

HEREDOC_TRUE_POSITIVES = [
    ("bash heredoc, merge, on main", "bash <<'EOF'\n{GM} feat/x\nEOF", "M"),
    ("bash heredoc, cd main then merge, from F", "bash <<'EOF'\ncd {M}\n{GM} feat/x\nEOF", "F"),
    ("cat | bash, cd main then merge, from F", "cat <<'EOF' | bash\ncd {M}\n{GM} feat/x\nEOF", "F"),
    (
        "cat > x.sh then bash x.sh, cd main, from F",
        "cat > x.sh <<'EOF'\ncd {M}\n{GM} feat/x\nEOF\nbash x.sh",
        "F",
    ),
    ("cat > x.sh && sh x.sh, on main", "cat > x.sh <<'EOF' && sh x.sh\n{GM} feat/x\nEOF", "M"),
    (
        "cat unquoted body with $( merge, from F",
        "cat > n.md <<EOF\n$(cd {M} && {GM} feat/x)\nEOF",
        "F",
    ),
    ("cat unquoted body with backtick merge, on main", "cat > n.md <<EOF\n`{GM} feat/x`\nEOF", "M"),
    (
        "python heredoc, merge text, on main",
        "python - <<'EOF'\nimport subprocess; subprocess.run('{GM} feat/x', shell=True)\nEOF",
        "M",
    ),
    ("sh -s heredoc, cd then merge, from F", "sh -s <<EOF\ncd {M}\n{GM} feat/x\nEOF", "F"),
    ("cat > f; then merge on main, on main", "cat > n.md <<'EOF'\nhi\nEOF\n{GM} feat/x", "M"),
    # A pipe from the text command into something that runs it.
    ("tee into bash, on main", "tee x.sh <<'EOF' | bash\n{GM} feat/x\nEOF", "M"),
    # Process substitution runs what it holds, whatever command it is an argument to.
    ("cat > >(bash), on main", "cat <<'EOF' > >(bash)\n{GM} feat/x\nEOF", "M"),
    ("tee >(bash), on main", "tee >(bash) <<'EOF'\n{GM} feat/x\nEOF", "M"),
    # An assignment in front can make a text command run things (`LESSOPEN`, found by the
    # second probe of 2026-12-21): such a line is not inert.
    ("less with LESSOPEN, on main", "LESSOPEN='|bash %s' less <<'EOF'\n{GM} feat/x\nEOF", "M"),
    # A `$(` beside the cat runs, so the line is not inert.
    (
        "cat with a $( segment beside it, on main",
        'echo "$(date)"; cat <<EOF\n{GM} feat/x\nEOF',
        "M",
    ),
]

SEVENTH_OVER_BLOCK_MUST_ALLOW = [
    (
        "cat > file, prose cd, merge line, from F",
        "cat > notes.md <<'EOF'\nwe cd into it\n{GM} feat/x\nEOF",
        "F",
    ),
    (
        "cat >> file, cd ~ then merge, from F",
        "cat >> notes.md <<'EOF'\ncd ~/src && {GM} feat/x\nEOF",
        "F",
    ),
    ("cat to stdout, plain cd then merge, from F", "cat <<'EOF'\ncd {M}\n{GM} feat/x\nEOF", "F"),
    (
        "tee file, cd then merge, from F",
        "tee notes.md <<'EOF' >/dev/null\ncd {M}\n{GM} feat/x\nEOF",
        "F",
    ),
    (
        "cat > file unquoted, no expansion, from F",
        "cat > notes.md <<EOF\ncd {M}\n{GM} feat/x\nEOF",
        "F",
    ),
    ("cat merge line only, on main", "cat > notes.md <<'EOF'\n{GM} feat/x\nEOF", "M"),
    (
        "cd somewhere first, then cat, from F",
        "cd {M} && cat > n.md <<'EOF'\ncd x\n{GM} feat/x\nEOF",
        "F",
    ),
]


def _command(template: str, repos: dict[str, str]) -> str:
    return template.replace("{GM}", GM).replace("{M}", repos["M"])


@pytest.mark.parametrize(("label", "template", "cwd"), SPLIT_FORMS_THAT_MUST_BLOCK)
def test_item_229_split_forms_still_block(
    label: str, template: str, cwd: str, repos: dict[str, str]
) -> None:
    assert targets_main(_command(template, repos), repos[cwd]), label


@pytest.mark.parametrize(("label", "template", "cwd"), HEREDOC_TRUE_POSITIVES)
def test_heredoc_true_positives_still_block(
    label: str, template: str, cwd: str, repos: dict[str, str]
) -> None:
    assert targets_main(_command(template, repos), repos[cwd]), label


@pytest.mark.parametrize(("label", "template", "cwd"), SEVENTH_OVER_BLOCK_MUST_ALLOW)
def test_a_heredoc_only_text_commands_read_is_not_judged(
    label: str, template: str, cwd: str, repos: dict[str, str]
) -> None:
    """The seventh over-block: in a line where every command is a text-only command or a `cd`,
    and no `$(` or backtick runs, a heredoc body is text, not commands. An unquoted body is
    still judged when it holds a `$(` or a backtick, since the shell runs those."""
    command = _command(template, repos)
    assert not targets_main(command, repos[cwd]), label
    assert not decide(command, repos[cwd]).blocked, label
