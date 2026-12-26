# Run k1-followups, unit floors

Branch `chore/run-k1-followups`. The run's brief is `docs/dev/diagnosis/run-k1-followups.md`.

## What was done

The owner's answer 4, "macOS 14, Win 10 22H2 (Recommended)":

- **The contract page** (`docs/dev/starters.md`) has a new section, "System floors": the owner's rule, and a table with the
  two numbers and the words the message uses. The tests read that table.
- **`starters/sartor-unix.sh`**, `check_floor`: refuses below macOS 14.
- **`starters/sartor-windows.ps1`**, `Assert-Floor`: refuses below 10.0.19045. It compared the major number only, which is 10
  for Windows 10 and 11 alike.
- **`engine-old` is unchanged.** Windows 10 22H2 and Intel Macs use an engine that is there and are offered none.
- **The install guide:** the needs table, the rule, how to see which system you have, the message example, and a line under
  "What has not been tried yet". A new test compares its numbers with the contract page.
- **Item 145** has a dated section that replaces the floors in its scope.

The guide's "macOS 13" for PDF output in the source install is another floor and was left alone.

## The tests, red first

With the page and the tests changed and the starters not:

```text
test_starter_windows.py::test_below_the_floor[command0-10.0.19044.0]
E   assert 'floor' in ['image-get', 'key-ask', 'demo', 'starting', 'port-moved', 'ready']
test_starter_windows.py::test_below_the_floor[command2-6.3.9600.0]
E   AssertionError: assert 'Sartor needs Windows 10 22H2 (build 19045) or newer. This computer has Windows version 6.3.9600.0.' in 'Sartor needs Windows 10 or newer. [...]'
test_starter_unix.py::test_below_the_floor[command0] and [command1]: FAILED
test_install_guide.py::test_the_floors_are_the_starters
E   AssertionError: assert ['macOS 14', ...build 19045)'] == []
```

So the old Windows starter installed Sartor on build 19044. Both starters are tested for the start and for `update`, and
that the floor itself is accepted.

## Is macOS 14 inside the owner's rule?

Yes, on Apple's list of security releases (`support.apple.com/en-us/100100`, read 2026-12-25): "macOS Sonoma 14.8.10", 21 Dec
2026, the same day as the updates for macOS 27, 26 and 15. The last macOS 13 entry is 13.7.8, 20 Aug 2025.

**It is close to the edge.** macOS 14 is absent from Apple's rounds of 14 and 28 Sep, 26 Oct, 9 Nov and 14 Dec 2026, which cover
27, 26 and 15. `endoflife.date` calls macOS 14 ended on 2026-09-14. A later look at the number may well make it 15. That is
the owner's.

## Refusals

- `verify-binary-on-path` refused a command naming `free`; run again without it.
- `block-doubled-backslash` refused a script in a heredoc; written with the Write tool and run by path, as its message says.
- The interrogative pause, once, on the first Write.

## Not seen

- **No real engine, and no real Windows 10, macOS or Intel Mac.** The stand-in engine and a made-up system version only. CI
  runs both test files on GitHub's Windows, macOS and Linux at the close-out.
- **Windows 10 LTSC 2021 is build 19044**, and Microsoft supports it longer than 22H2 (general knowledge, not looked up). The
  floor refuses it.
- **Why a failing run was slow.** The red runs of the Unix and guide tests took 156 s and 138 s, nearly all of it after the test
  had failed. The same tests take under 20 s when they pass. Not looked into.

## The gate

A fast gate; its result is in this unit's card, because nothing may be committed after it.
