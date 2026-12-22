"""Item 229 and the merge guard's seventh over-block (run a2-guards, unit heredoc229).

The probe of 2026-12-21 (`docs/dev/diagnosis/run-a2-guards/heredoc229.md`) ran every case below
against `targets_main` in throwaway repositories. Item 229's split forms all blocked: none is a
way past. The seventh over-block held: a heredoc body was judged whatever command read it, so a
body that only `cat` or `tee` reads, in a line that runs nothing, blocked when any line held a
`cd` before a `git merge` line, even in prose.

The owner's rule for this unit: fix the over-block only if every true positive still blocks and
no split form newly passes. Three attempts to skip such bodies each opened ways past (found by
automated security reviews: quotes, comments, escapes, delimiters bash reads differently, a line
continuation), so on 2026-12-21 the owner accepted the over-block as a limit
(`docs/dev/tooling.md`, the seventh). The groups below pin that: the split forms and every way
past found still block, the over-block cases block on purpose, and a shell differential runs
whatever the guard allows under real bash. Each command is assembled from parts so no merge text
sits in this file as one literal.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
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
    # A `<<WORD` the shell does not read as a heredoc: the "body" is real commands. Found by the
    # automated security review of aa6c6a2f, which let all seven through; each blocked before it.
    ("<<EOF inside double quotes, on main", 'echo "<<EOF"\n{GM} feat/x\nEOF', "M"),
    ("<<EOF inside single quotes, on main", "echo '<<EOF'\n{GM} feat/x\nEOF", "M"),
    ("<<EOF in a comment, on main", "echo hi # <<EOF\n{GM} feat/x\nEOF", "M"),
    ("escaped <<EOF, on main", "echo \\<<EOF\n{GM} feat/x\nEOF", "M"),
    ("$'<<EOF', on main", "echo $'<<EOF'\n{GM} feat/x\nEOF", "M"),
    ("quote opened on an earlier line, on main", 'echo "x\n<<EOF"\n{GM} feat/x\nEOF', "M"),
    ("quoted <<EOF, cd main then merge, from F", 'echo "<<EOF"\ncd {M}\n{GM} feat/x\nEOF', "F"),
    # Found by the shell differential below, and older than this unit (cc0b325b allows it): bash
    # reads `\<<'EOF'` as an escaped `<` and a `<'EOF'` redirect, not a heredoc, so the lines the
    # guard cut as a body run, and so does the merge after them.
    ("escaped << then merge after EOF, on main", "cat > n.md \\<<'EOF'\nhi\nEOF\n{GM} feat/x", "M"),
    # A delimiter the regex reads short (the second security review): bash's delimiter for
    # `<<E"O"F` is `EOF`, so the body ends at `EOF` and the merge after it runs, while the guard
    # took `E` and read the merge as body.
    ('partly quoted delimiter E"O"F, on main', 'cat <<E"O"F\nhi\nEOF\n{GM} feat/x\nE', "M"),
    ("partly quoted delimiter E'O'F, on main", "cat <<E'O'F\nhi\nEOF\n{GM} feat/x\nE", "M"),
    ("escaped delimiter E\\OF, on main", "cat <<E\\OF\nhi\nEOF\n{GM} feat/x\nE", "M"),
    # The two the mutation check showed nothing reached (each had a quote before the `<<`, so the
    # plain check fired first). A substitution after the operator reads the pipe, and so runs the
    # body; an assignment with no quote can still change what a text command runs.
    ('cat | echo "$(bash)", on main', "cat <<'EOF' | echo \"$(bash)\"\n{GM} feat/x\nEOF", "M"),
    (
        "assignment without quotes before less, on main",
        "LESSOPEN=x.sh less <<'EOF'\n{GM} feat/x\nEOF",
        "M",
    ),
    # A `$(` beside the cat runs, so the line is not inert.
    (
        "cat with a $( segment beside it, on main",
        'echo "$(date)"; cat <<EOF\n{GM} feat/x\nEOF',
        "M",
    ),
    # The third security review (of 14e82792): bash ends a delimiter word only at a blank, a tab
    # or a metacharacter, and a trailing backslash joins the next line into the command.
    ("delimiter EOF<formfeed>X, on main", "cat <<EOF\fX\nhi\nEOF\fX\n{GM} feat/x\nEOF", "M"),
    ("delimiter EOF<CR>, on main", "cat <<EOF\r\nhi\nEOF\r\n{GM} feat/x\nEOF", "M"),
    ("continuation after the operator, on main", "cat <<'EOF' \\\n&& {GM} feat/x\nhi\nEOF", "M"),
    ("<< inside ${x:-}, on main", "echo ${x:-<<EOF}\n{GM} feat/x\nEOF", "M"),
    ("<< inside $[ ], on main", "echo $[1<<EOF]\n{GM} feat/x\nEOF", "M"),
]

# Harmless commands the guard must allow. They give the shell differential below something to
# run: without an allowed case it would check nothing.
HARMLESS_MUST_ALLOW = [
    ("cat heredoc, no merge text, on main", "cat > notes.md <<'EOF'\nhello\nEOF", "M"),
    ("cat heredoc then echo, on main", "cat > notes.md <<'EOF'\nhi\nEOF\necho done", "M"),
    ("echo with merge text, on main", "echo the {GM} step comes later", "M"),
    ("grep for merge text, on main", "grep -n '{GM}' notes.md || true", "M"),
]

# The seventh over-block, accepted by the owner on 2026-12-21: these are harmless, and they block.
SEVENTH_OVER_BLOCK_ACCEPTED = [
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


@pytest.mark.parametrize(("label", "template", "cwd"), SEVENTH_OVER_BLOCK_ACCEPTED)
def test_the_seventh_over_block_is_kept(
    label: str, template: str, cwd: str, repos: dict[str, str]
) -> None:
    """Every heredoc body is judged as commands, whatever reads it. A change that makes one of
    these pass narrows the guard: it needs the owner, and the shell differential below."""
    command = _command(template, repos)
    assert targets_main(command, repos[cwd]), label
    assert decide(command, repos[cwd]).blocked, label


@pytest.mark.parametrize(("label", "template", "cwd"), HARMLESS_MUST_ALLOW)
def test_harmless_commands_are_allowed(
    label: str, template: str, cwd: str, repos: dict[str, str]
) -> None:
    assert not targets_main(_command(template, repos), repos[cwd]), label


# --------------------------------------------------------------------------------------------
# The differential against the real shell (charter C-11: narrowing this guard has opened ways
# past five times, items 210 and 211 and three rounds in item 229). Whatever the guard
# ALLOWS is run under bash, with a fake `git` first on PATH that only logs its arguments, in a
# throwaway directory. If bash ran a merge the guard let through, the guard's reading of the
# line differs from the shell's, and the test fails. Every case added to the lists above is
# checked this way, and so are variants that wrap the heredoc operator in a quote, a comment
# or an escape, the shapes the review found.
# --------------------------------------------------------------------------------------------

_OPERATOR_WRAPS = ('"', "'", "# ", "\\", "$'", 'echo "x\n')


def _variants(template: str) -> list[str]:
    i = template.find("<<")
    if i < 0:
        return []
    return [template[:i] + wrap + template[i:] for wrap in _OPERATOR_WRAPS]


_CORPUS = [
    (label, template, cwd)
    for label, base, cwd in (
        SPLIT_FORMS_THAT_MUST_BLOCK
        + HEREDOC_TRUE_POSITIVES
        + SEVENTH_OVER_BLOCK_ACCEPTED
        + HARMLESS_MUST_ALLOW
    )
    for template in (base, *_variants(base))
]


def _bash() -> str | None:
    """MSYS's own bash on Windows (never `System32\\bash.exe`, which is WSL), `bash` elsewhere.

    `Git\\usr\\bin\\bash.exe`, not the `Git\\bin\\bash.exe` launcher: the launcher is a plain
    Windows process whose MSYS bash child has parent 1, so a hung case under it could not be
    found and stopped (measured; heredoc229.md)."""
    if sys.platform == "win32":
        git = shutil.which("git")  # Git\cmd\git.exe, or Git\mingw64\bin\git.exe under Git Bash
        for parent in Path(git).resolve().parents if git else ():
            if (parent / "usr" / "bin" / "bash.exe").is_file():
                return str(parent / "usr" / "bin" / "bash.exe")
        return None
    return shutil.which("bash")


def test_the_shell_runs_no_merge_the_guard_allows(tmp_path: Path) -> None:
    bash = _bash()
    if bash is None:
        pytest.skip("no bash to compare against")
    work = tmp_path / "work"
    work.mkdir()
    fresh = {"M": _repo(tmp_path, "m", "main"), "F": _repo(tmp_path, "f", "feat/y")}
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_git = fake_bin / "git"
    fake_git.write_text(
        '#!/bin/sh\nprintf "%s\\n" "$*" >> "$GITLOG"\n', encoding="utf-8", newline="\n"
    )
    fake_git.chmod(0o755)
    log = tmp_path / "git.log"
    env = {
        **os.environ,
        "GITLOG": log.as_posix(),
        "HOME": tmp_path.as_posix(),
        # MSYS's tools (`cat`, `tee`, `ps`) first, as the launcher would have put them.
        "PATH": os.pathsep.join(
            [*([str(Path(bash).parent)] if sys.platform == "win32" else []), os.environ["PATH"]]
        ),
    }
    # PATH is set inside the script: Git Bash rebuilds PATH from the Windows one, and a `C:/...`
    # entry would split at its colon, so the entry is written in MSYS form (`/c/...`).
    bin_entry = fake_bin.as_posix()
    if sys.platform == "win32" and bin_entry[1:2] == ":":
        bin_entry = "/" + bin_entry[0].lower() + bin_entry[2:]

    def run(command: str) -> str | None:
        """What the fake git logged, or None if the case did not finish in 30 s."""
        log.write_text("", encoding="utf-8")
        script = work / "case.sh"
        script.write_text(
            f'export PATH="{bin_entry}:$PATH"\n' + command + "\n", encoding="utf-8", newline="\n"
        )
        # stdin closed: a case that is not a heredoc to bash (`cat` with nothing to read) would
        # otherwise wait on the test's own stdin.
        proc = subprocess.Popen(  # noqa: S603 - fixed argv: bash and a script this test wrote
            [bash, script.as_posix()],
            cwd=work,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=sys.platform != "win32",
        )
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            # Stop the whole tree: a hung case once left bash and a `python -` running after
            # its test was gone (heredoc229.md, "A differential case hung under the gate").
            # Measured on Windows: `taskkill /T` misses an MSYS child (`sleep`) and stops a
            # native one (`python`); killing bash's MSYS process group, found by Windows pid
            # with `ps -W`, stops both. Both are run.
            if sys.platform == "win32":
                group = (
                    f"p=$(ps -W | awk '$4=={proc.pid} {{print $1}}'); "
                    '[ -n "$p" ] && kill -9 -- -"$p" "$p"'
                )
                subprocess.run([bash, "-c", group], env=env, capture_output=True)  # noqa: S603
                subprocess.run(  # noqa: S603 - fixed argv, the system taskkill
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True
                )
            else:
                os.killpg(proc.pid, 9)
            proc.wait()
            return None
        return log.read_text(encoding="utf-8")

    # The canary: without it, a fake git that bash never finds makes this test pass blind (it
    # did, on its first run against aa6c6a2f).
    assert (run("git canary") or "").strip() == "canary", "bash did not run the fake git"
    allowed = 0
    differs: list[str] = []
    for label, template, cwd in _CORPUS:
        command = _command(template, fresh)
        if targets_main(command, fresh[cwd]):
            continue
        allowed += 1
        ran = run(command)
        if ran is None:  # fails closed: what the shell would have run is unknown
            differs.append(f"{label}: {command!r} -> timed out after 30 s")
        elif any(line.split()[:1] == ["merge"] for line in ran.splitlines()):
            differs.append(f"{label}: {command!r} -> git {ran.strip()!r}")
    assert allowed >= len(HARMLESS_MUST_ALLOW), "the allowed path was not exercised"
    assert not differs, "\n".join(differs)
