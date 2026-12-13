"""The personal-detail check (item 213, `scripts/enforcement/personal_detail.py`).

Two halves. The unit tests pin which spellings the check finds and which placeholders it
leaves alone. `test_no_tracked_file_holds_personal_detail` is the gate: it runs the check
over every tracked file, so a capture, a traceback or a pasted command output that carries
a local account path fails here, in the gate and in CI.

Every sample path below is put together from pieces at run time. Written out whole, this
file would be a finding of the check it tests.
"""

from __future__ import annotations

import pytest

from scripts.enforcement import personal_detail

# A made-up account name that is on no allow-list.
_NAME = "qzmorgan"
_BS = chr(92)
_USERS = "Users"
_AT = "@"


def _kinds(text: str) -> list[str]:
    return [finding.kind for finding in personal_detail.find(text)]


class TestProfilePaths:
    """A user-profile path with a real account segment, in every spelling a log produces."""

    @pytest.mark.parametrize(
        "path",
        [
            pytest.param(f"C:{_BS}{_USERS}{_BS}{_NAME}{_BS}AppData", id="backslash"),
            pytest.param(
                f"C:{_BS}{_BS}{_USERS}{_BS}{_BS}{_NAME}{_BS}{_BS}x", id="doubled-backslash"
            ),
            pytest.param(
                f"C:{_BS * 4}{_USERS}{_BS * 4}{_NAME}{_BS * 4}x", id="escaped-twice-backslash"
            ),
            pytest.param(f"C:/{_USERS}/{_NAME}/AppData", id="forward-slash"),
            pytest.param(f"c:{_BS}users{_BS}{_NAME}", id="lower-case"),
            pytest.param(f"C%3A%5C{_USERS}%5C{_NAME}%5CAppData", id="url-encoded-backslash"),
            pytest.param(f"C%3A%2F{_USERS}%2F{_NAME}%2Fx", id="url-encoded-slash"),
            pytest.param(f"/c/{_USERS}/{_NAME}/proj", id="msys"),
            pytest.param(f"/mnt/c/{_USERS}/{_NAME}/proj", id="wsl"),
            pytest.param(f"/home/{_NAME}/proj", id="posix-home"),
            pytest.param(f"/{_USERS}/{_NAME}/proj", id="macos"),
            pytest.param(f"WindowsPath('C:/{_USERS}/{_NAME}/x')", id="inside-a-repr"),
        ],
    )
    def test_a_real_account_segment_is_found(self, path: str) -> None:
        findings = personal_detail.find(f"see {path} for the log")
        assert [f.kind for f in findings] == ["profile-path"], findings
        assert findings[0].value == _NAME

    @pytest.mark.parametrize(
        "path",
        [
            pytest.param(f"C:{_BS}{_USERS}{_BS}<you>{_BS}AppData", id="angle-placeholder"),
            pytest.param(f"C:{_BS}{_USERS}{_BS}<acct>", id="angle-acct"),
            pytest.param(f"/c/{_USERS}/x", id="single-letter-x"),
            pytest.param(f"C:/{_USERS}/x", id="drive-x"),
            pytest.param("/home/runner/work/sartor/sartor", id="ci-runner"),
            pytest.param("/home/user/project", id="generic-user"),
            pytest.param(f"C:{_BS}{_USERS}{_BS}Public{_BS}Documents", id="public"),
            pytest.param("/home/{username}/x", id="template-brace"),
        ],
    )
    def test_a_placeholder_is_left_alone(self, path: str) -> None:
        assert personal_detail.find(f"see {path} for the log") == []

    @pytest.mark.parametrize(
        "text",
        [
            pytest.param("GET /api/users/alice/config", id="api-route"),
            pytest.param("fetch(`/api/users/${currentUser}/config`)", id="js-template"),
            pytest.param("the /users/alice page", id="lower-case-route"),
            pytest.param("docs/home/alice.md", id="relative-path"),
            pytest.param("https://example.com/home/alice", id="url-path"),
        ],
    )
    def test_a_route_is_not_a_profile_path(self, text: str) -> None:
        """The check is anchored on a drive or a filesystem root (measured on this repo:
        an unanchored pattern matched route shapes several hundred times)."""
        assert personal_detail.find(text) == []


class TestPytestTempFolder:
    def test_a_real_name_is_found(self) -> None:
        findings = personal_detail.find(f"Temp/pytest-of-{_NAME}/pytest-7/x")
        assert [f.kind for f in findings] == ["pytest-temp"]
        assert findings[0].value == _NAME

    @pytest.mark.parametrize("name", ["<name>", "<acct>", "<n>", "runner"])
    def test_a_placeholder_is_left_alone(self, name: str) -> None:
        assert personal_detail.find(f"Temp/pytest-of-{name}/pytest-7/x") == []

    def test_the_bare_prefix_in_prose_is_left_alone(self) -> None:
        assert personal_detail.find("the `pytest-of-` folder name") == []


class TestEmailAddresses:
    @pytest.mark.parametrize(
        "address",
        [
            f"{_NAME}{_AT}gmail.com",
            f"{_NAME}{_AT}outlook.com",
            f"first.last+tag{_AT}{_NAME}.io",
        ],
    )
    def test_an_address_outside_the_allow_list_is_found(self, address: str) -> None:
        findings = personal_detail.find(f"contact {address} today")
        assert [f.kind for f in findings] == ["email"]
        assert findings[0].value == address.casefold()

    @pytest.mark.parametrize(
        "address",
        [
            "alice@example.com",
            "alice@mail.example.org",
            "t@example.invalid",
            "someone@not-real.example",
            "a@host.test",
            "noreply@anthropic.com",
            "12345+name@users.noreply.github.com",
        ],
    )
    def test_a_reserved_or_noreply_address_is_left_alone(self, address: str) -> None:
        assert personal_detail.find(f"contact {address} today") == []

    def test_a_domain_that_only_ends_like_a_noreply_host_is_found(self) -> None:
        """Found by CodeQL on the PR: a suffix test let any domain ending in the no-reply
        host's letters through. Only GitHub's own no-reply host is allowed."""
        address = f"{_NAME}{_AT}evilnoreply.github.com"
        assert _kinds(f"contact {address} today") == ["email"]
        assert _kinds(f"contact {_NAME}{_AT}example.com.evil.io today") == ["email"]

    @pytest.mark.parametrize(
        "text",
        [
            pytest.param("x = 1\n@pytest.mark.xfail(reason='y')", id="decorator"),
            pytest.param("@app.route('/x')", id="flask-route"),
            pytest.param("pip install pkg@1.2.3", id="version-pin"),
            pytest.param("uses: actions/checkout@v4.1.0", id="action-ref"),
            pytest.param(f"'x = 1{_BS}n{_AT}pytest.mark.xfail'", id="escaped-newline-decorator"),
            pytest.param("`app.py`+@app.route", id="plus-before-decorator"),
            pytest.param("app.py+@app.route", id="plus-before-decorator-bare"),
            pytest.param("git clone git@github.com:org/repo.git", id="ssh-remote"),
        ],
    )
    def test_code_that_holds_an_at_sign_is_not_an_address(self, text: str) -> None:
        assert _kinds(text) == []


class TestFindingsCarryNoMoreThanNeeded:
    def test_line_numbers_are_one_based(self) -> None:
        findings = personal_detail.find(f"one\ntwo /home/{_NAME}/x\nthree")
        assert [(f.line, f.kind) for f in findings] == [(2, "profile-path")]

    def test_the_report_does_not_repeat_the_value(self) -> None:
        """A failing gate prints into CI logs, which are public. The report names the file,
        the line and the kind, and never the account name or the address it found."""
        findings = personal_detail.find(f"/home/{_NAME}/x and {_NAME}{_AT}gmail.com")
        report = personal_detail.format_report({"docs/x.md": findings})
        assert _NAME not in report
        assert "docs/x.md:1" in report
        assert "profile-path" in report
        assert "email" in report

    def test_a_finding_does_not_show_its_value_when_printed(self) -> None:
        """pytest prints the repr of anything in a failed assertion."""
        (finding,) = personal_detail.find(f"/home/{_NAME}/x")
        assert finding.value == _NAME
        assert _NAME not in repr(finding)
        assert _NAME not in str([finding])


class TestAllowListsAreExplained:
    def test_every_allowed_entry_has_a_reason(self) -> None:
        for table in (
            personal_detail.PLACEHOLDER_SEGMENTS,
            personal_detail.ALLOWED_ADDRESSES,
            personal_detail.EXEMPT_PATHS,
        ):
            for key, reason in table.items():
                assert reason.strip(), f"{key!r} is allowed with no reason"

    def test_exempt_paths_exist(self) -> None:
        """An exemption for a file that is gone is a hole with nothing behind it."""
        tracked = set(personal_detail.tracked_files())
        for path in personal_detail.EXEMPT_PATHS:
            if path.endswith("/"):
                assert any(t.startswith(path) for t in tracked), path
            else:
                assert path in tracked, path


def test_no_tracked_file_holds_personal_detail() -> None:
    """The gate (item 213, charter C-11): one pass over the tracked text files."""
    found = personal_detail.scan_tracked()
    if found:
        # Not `assert not found`: pytest would print the mapping, values and all, into a
        # public CI log. `pytest.fail` prints the report and nothing else.
        pytest.fail("\n" + personal_detail.format_report(found), pytrace=False)
