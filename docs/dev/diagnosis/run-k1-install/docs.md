# Run k1-install, unit docs

Branch `chore/run-k1-install`. The run's brief is `docs/dev/diagnosis/run-k1-install.md`.

## What was done

- **`docs/user/install.md` now leads with the pasted line**, one for Windows and one for macOS and Linux. Around it: what a
  computer needs, getting Podman, the API key, the icon, the commands, backup and restore, updating, and what each message
  asks for. It is marked not yet published at the top and at each place that needs a release. PyPI is gone from it, and it
  says that no memory minimum has been measured.
- **A list, "What has not been tried yet"**: the line against a real download, Podman through the starter, any starter with a
  real engine, backup and restore in a real container, the ARM image. It also says there is no uninstall command.
- **The source install stays**, because it is what works today. The container by hand stays too, shorter, with a name and a
  volume that are not the starter's, and an exact version: the old command had none, and an alpha gets no `latest` tag.
- **`docs/dev/releasing.md`** says that no tag may be pushed until `release.yml` is changed, what to change, and the steps of
  a release: the version stands in four files. The PyPI and TestPyPI setup is gone.
- **`SECURITY.md`** has one sentence: what the starter gets, from where, and that it sends none of the person's data. Read
  from both scripts: their own requests go to `127.0.0.1` only; the rest is Podman, the package manager or the browser.

## One file more than the plan names

`tests/test_install_guide.py`. The brief asks for every quoted label to be checked against the starters; a test does that
now and after the next change. It compares the guide's lines, version, commands and messages with the starters' page and
`pyproject.toml`, and runs both lines against a server on this computer.

Red first, on the old guide: 9 failed.

```text
E   KeyError: 'powershell'
E   AssertionError: the guide has no section 'The commands'
```

- **The version in the lines is the package's, 1.0.9**, so a version bump that forgets the guide fails.
- **The PowerShell line without its `if ($?)` is caught**: after a failed download it ran the starter an earlier paste had
  left (`assert 'got' not in 'got typed\n'`). The other line, broken the same way, passes: it always uses a new, empty file.

## Seen, once, by hand

Both lines fetched the real starters from a server here and ran them against the stand-in engine: exit 0, the key read from
the input and seen nowhere but in its file, the starter's copy and the icon made.

## For the owner

- **`README.md` still says that `pip install sartor` is planned**, and shows a container command with no version. It was not in this
  unit's three files, so it is not changed.
- **The guide says what the starters do on Windows 10 and Intel Macs:** they work only with an engine already there. If the
  answer to unit `contract`'s question differs, the table under "What you need" changes.
- **There is no way to uninstall** in the starters. The guide says so.

## Refusals

- `block-doubled-backslash` refused two commands. The Grep, Write and Edit tools were used, as it says.
- The one-time pause on the first Write (item 87) fired; the call was re-run.

## Not seen

- The guide on the docs site: only its source checks ran.
- Everything on the guide's own list of what has not been tried.
- A person reading it. Whether someone who is not technical gets through is run K2's test.
