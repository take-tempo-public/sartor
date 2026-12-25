"""Save the Anthropic API key read from standard input, and do nothing else (item 145).

    python -m save_key        the key on standard input, one line

The starters (`docs/dev/starters.md`) run this in the container and pipe the key to it, so the key is
never a command argument or an environment setting, where it could be read back.

It is a module of its own because `import app` creates the data folders and takes about two seconds
(measured 2026-12-25: 2.2 s, and `configs/`, `output/` and `resumes/` appeared), while this must run
before the app's first start and touch only the key file. `sartor --setup` asks at a terminal instead.

It does not ask Anthropic whether the key works. It refuses only text that no key could be: nothing,
several words or lines, or characters that cannot be sent in a request header.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Final

import preflight

#: Exit codes. 2 is left out: Python uses it for a usage error of its own.
SAVED: Final = 0
NOT_WRITTEN: Final = 1
NOT_A_KEY: Final = 3

#: Far above any real key. A wrong file piped in is refused without being read whole.
MAX_BYTES: Final = 4096


def write_api_key(key: str, base_dir: Path | None = None) -> Path:
    """Write `key` to the `.api_key` file with owner-only permissions. Returns the path.

    Created via `os.open` with mode 0o600 rather than `Path.write_text` so the file is
    never, even briefly, world-readable: `write_text` creates at 0o666-minus-umask and a
    follow-up `chmod` leaves a window in between. On Windows the POSIX mode is largely
    inert — stated, not papered over (C-0); the ACL is the real control there, and this
    does not attempt to set one.
    """
    path = preflight.api_key_path(base_dir)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(key.strip() + "\n")
    return path


def parse_key(raw: bytes) -> str | None:
    """The key in `raw`, or None. A byte-order mark and the blanks around the key are dropped."""
    if len(raw) > MAX_BYTES:
        return None
    try:
        text = raw.decode("utf-8-sig").strip()
    except UnicodeDecodeError:
        return None
    return text if text and all("!" <= char <= "~" for char in text) else None


def main() -> int:
    """Read, check, write. Nothing printed here ever contains any part of the input."""
    if sys.stdin.isatty():
        print("Typing here would show the key. Run `sartor --setup` instead.", file=sys.stderr)
        return NOT_A_KEY
    key = parse_key(sys.stdin.buffer.read(MAX_BYTES + 1))
    if key is None:
        print("That is not an API key: expected one line with no spaces.", file=sys.stderr)
        return NOT_A_KEY
    try:
        write_api_key(key)
    except OSError as exc:
        print(f"Could not write the key file: {exc}", file=sys.stderr)
        return NOT_WRITTEN
    print("The API key is saved.")
    return SAVED


if __name__ == "__main__":
    sys.exit(main())
