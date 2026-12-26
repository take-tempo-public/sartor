"""Does the container image start, make a PDF, search, and keep the user's data? (item 145)

CI's `image-check` job runs this against the image it has just built:

    python -m tests.image_check plant .          before the build: files that must not ship
    python -m tests.image_check check <image>    after it

`check` does what an install does, in this order:

1. In a container with no network, the image reports its search index, one search per source,
   any planted file that got in, and its packages (`image_probe.py`). A package that
   `image-constraints.lock` does not pin at that version fails the check (item 255).
2. It starts on a fresh named volume, published on 127.0.0.1 only, and becomes healthy.
3. A profile and a role are created, and a PDF is made and read back.
4. The container is stopped, removed and replaced on the same volume. The profile, the role and the
   PDF must still be there, unchanged.

`plant` exists because a CI checkout holds no user data, so "no user data in the image" would pass
with an empty `.dockerignore`. It never overwrites a file. `check` leaves its container and volume
behind: a CI runner is thrown away, and a second run on one machine is refused.

It needs a container engine and it is not a pytest module: `test_image_check.py` tests the judging
without one. It lives in `tests/` so that it ships in neither the wheel nor the image. Stdlib only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from scripts.image_constraints import APP, CONSTRAINTS, canonical, read_pins

PROBE = Path(__file__).with_name("image_probe.py")

CONTAINER = "sartor-image-check"
VOLUME = "sartor-image-check-data"
PORT = 5000
BASE_URL = f"http://127.0.0.1:{PORT}"
USER = "image-check"
COMPANY = "Image Check Company"
#: A word the PDF must contain. A blank page is a valid PDF too.
PDF_WORD = "Containerized"

HEALTHY_WITHIN_S = 120
APP_UID = 10001

#: One file per kind of thing `.dockerignore` must keep out. All are gitignored names.
PLANTED = (
    ".api_key",
    ".env",
    "docs-site/.env.local",
    "docs-site/content/docs/image-check.mdx",
    "configs/image-check.config",
    "resumes/image-check/resume.txt",
    "output/image-check/context.json",
    "logs/image-check.jsonl",
    "personas/image-check/persona.html",
    "db/image-check.sqlite",
    "db/image-check.sqlite-wal",
    "image-check.pem",
)

INDEX_FILES = frozenset({"chunks.json", "embeddings.npy", "model", "shipped_files.txt"})
#: The sources that must each find something. The fourth, `session`, has nothing to search here.
SEARCHES = ("wiki", "git", "vector")

RESUME = f"""# Casey Example
casey@example.com

## Experience

### Engineer, {COMPANY}
2020-01 to 2024-06

- {PDF_WORD} three services and cut their start time by half.
"""

#: Run in the container with the PDF on standard input, so the runner needs no PDF library.
READ_PDF = """
import io, sys, pdfplumber
with pdfplumber.open(io.BytesIO(sys.stdin.buffer.read())) as doc:
    for page in doc.pages:
        print(page.extract_text() or "")
"""


class CheckFailed(Exception):
    """The image did something a user would notice."""


def plant(root: Path) -> None:
    """Write the files that must not ship. Refuse, before writing any, if one already exists."""
    present = [rel for rel in PLANTED if (root / rel).exists()]
    if present:
        raise CheckFailed(f"not planting over existing files: {', '.join(present)}")
    for rel in PLANTED:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("planted by tests/image_check.py; must not reach the image\n", "utf-8")


def engine(*args: str, stdin: bytes | None = None) -> str:
    """Run one `docker` command and return its output; a failure carries the engine's message."""
    done = subprocess.run(  # noqa: S603 - fixed program, no shell
        ["docker", *args], input=stdin, capture_output=True, check=False
    )
    if done.returncode != 0:
        said = done.stderr.decode("utf-8", "replace").strip()
        raise CheckFailed(f"docker {args[0]} exited {done.returncode}: {said[-2000:]}")
    return done.stdout.decode("utf-8", "replace")


def http(method: str, path: str, body: dict[str, Any] | None = None) -> bytes:
    """One request to the published port."""
    request = urllib.request.Request(  # noqa: S310 - BASE_URL is http://127.0.0.1
        BASE_URL + path,
        data=None if body is None else json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310
            data: bytes = response.read()
            return data
    except urllib.error.HTTPError as exc:
        said = exc.read().decode("utf-8", "replace")[:500]
        raise CheckFailed(f"{method} {path} answered {exc.code}: {said}") from exc
    except OSError as exc:
        raise CheckFailed(f"{method} {path} failed: {exc}") from exc


def probe_failures(facts: dict[str, Any], pins: dict[str, str]) -> list[str]:
    """What is wrong with the image, from what `image_probe.py` printed and the pinned versions."""
    failures = []
    missing = sorted(INDEX_FILES - set(facts["index_files"]))
    if missing:
        failures.append(f"the search index lacks {', '.join(missing)}")
    if facts["chunks"] <= 0:
        failures.append("the search index holds no text")
    if facts["listed"] <= 0:
        failures.append("the list of shipped files is empty")
    failures += [
        f"the assistant's {name} search finds nothing"
        for name in SEARCHES
        if facts["hits"].get(name, 0) <= 0
    ]
    if facts["leaked"]:
        failures.append(f"files that must not ship are in the image: {', '.join(facts['leaked'])}")
    if facts["uid"] != APP_UID:
        failures.append(f"the image runs as uid {facts['uid']}, not {APP_UID}")
    installed = {canonical(name): version for name, version in facts["installed"].items()}
    if not installed:
        failures.append("the image names no installed package")
    unpinned = sorted(
        f"{name} {version}"
        for name, version in installed.items()
        if name != APP and pins.get(name) != version
    )
    if unpinned:
        failures.append(
            f"{CONSTRAINTS.name} does not pin what the image installed: {', '.join(unpinned)}"
        )
    return failures


def check_contents(image: str) -> None:
    """Step 1. No network: a model fetched at run time would hide one missing from the image."""
    out = engine(
        *("run", "--rm", "-i", "--network", "none", image, "python", "-", *PLANTED),
        stdin=PROBE.read_bytes(),
    )
    lines = [ln for ln in out.splitlines() if ln.startswith("IMAGE_PROBE=")]
    if len(lines) != 1:
        raise CheckFailed(f"the probe printed no result: {out[-500:]}")
    facts = json.loads(lines[0].removeprefix("IMAGE_PROBE="))
    print(f"image_check: contents {facts}", flush=True)
    failures = probe_failures(facts, read_pins())
    if failures:
        raise CheckFailed("; ".join(failures))


def start(image: str) -> None:
    """Start the container as `docs/user/install.md` does, and wait for its own health check."""
    began = time.monotonic()
    engine(
        *("run", "-d", "--name", CONTAINER, "-p", f"127.0.0.1:{PORT}:5000"),
        *("-v", f"{VOLUME}:/data", image),
    )
    state = ""
    while time.monotonic() - began < HEALTHY_WITHIN_S:
        state = engine("inspect", "-f", "{{.State.Status}} {{.State.Health.Status}}", CONTAINER)
        state = state.strip()
        if state == "running healthy":
            print(f"image_check: healthy after {time.monotonic() - began:.0f} s", flush=True)
            return
        if not state.startswith(("created", "running")):
            break
        time.sleep(2)
    raise CheckFailed(f"not healthy after {time.monotonic() - began:.0f} s; last state: {state}")


def stop_and_remove() -> None:
    """Stop the app as a user would, then remove the container and keep the volume."""
    began = time.monotonic()
    engine("stop", CONTAINER)
    code = engine("inspect", "-f", "{{.State.ExitCode}}", CONTAINER).strip()
    print(f"image_check: stopped in {time.monotonic() - began:.0f} s, exit {code}", flush=True)
    if code != "0":
        raise CheckFailed(f"the app did not stop cleanly: exit code {code}")
    engine("rm", CONTAINER)


def write_data() -> str:
    """Step 3: a profile (a file), a role (a database row) and a PDF. Returns the PDF's address."""
    http("POST", "/api/users", {"username": USER})
    role = {"company": COMPANY, "start_date": "2020-01", "end_date": "2024-06"}
    http("POST", f"/api/users/{USER}/experiences", role)
    wanted = {"username": USER, "content": RESUME, "type": "resume", "original_format": ".pdf"}
    return str(json.loads(http("POST", "/api/download-edited", wanted))["download_url"])


def check_pdf(pdf: bytes) -> None:
    """The bytes are a PDF, and its text has the word."""
    if not pdf.startswith(b"%PDF-"):
        raise CheckFailed(f"the download is not a PDF; it starts {pdf[:20]!r}")
    text = engine("exec", "-i", CONTAINER, "python", "-c", READ_PDF, stdin=pdf)
    if PDF_WORD not in text:
        raise CheckFailed(f"the PDF does not contain {PDF_WORD!r}; its text: {text[:300]!r}")


def read_data(pdf_url: str) -> dict[str, Any]:
    """What the user has, as the app reports it."""
    return {
        "profiles": json.loads(http("GET", "/api/users")),
        "roles": json.loads(http("GET", f"/api/users/{USER}/experiences")),
        "pdf sha256": hashlib.sha256(http("GET", pdf_url)).hexdigest(),
    }


def data_failures(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """What did not survive. `before` must hold the data, or two empty answers would agree."""
    failures = []
    if USER not in before["profiles"]:
        failures.append("the profile was not there before the container was replaced")
    if COMPANY not in json.dumps(before["roles"]):
        failures.append("the role was not there before the container was replaced")
    failures += [
        f"{name} changed when the container was replaced: {before[name]!r} became {after[name]!r}"
        for name in before
        if before[name] != after[name]
    ]
    return failures


def run_check(image: str) -> None:
    """All four steps. Raises `CheckFailed` at the first that fails."""
    check_contents(image)
    if engine("volume", "ls", "-q", "--filter", f"name={VOLUME}").strip():
        raise CheckFailed(f"the volume {VOLUME} already exists, so this would not be a fresh start")
    start(image)
    pdf_url = write_data()
    pdf = http("GET", pdf_url)
    check_pdf(pdf)
    print(f"image_check: made a PDF of {len(pdf)} bytes", flush=True)
    before = read_data(pdf_url)
    stop_and_remove()
    start(image)
    failures = data_failures(before, read_data(pdf_url))
    if failures:
        raise CheckFailed("; ".join(failures))
    print("image_check: the data survived a new container", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the container image (item 145).")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plant", help="write files that must not ship").add_argument("root")
    commands.add_parser("check", help="check a built image").add_argument("image")
    args = parser.parse_args(argv)
    try:
        if args.command == "plant":
            plant(Path(args.root))
        else:
            run_check(args.image)
    except CheckFailed as exc:
        print(f"image_check: FAIL: {exc}", file=sys.stderr, flush=True)
        return 1
    print(f"image_check: {args.command} OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
