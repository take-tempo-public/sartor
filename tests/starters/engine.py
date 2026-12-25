"""A stand-in for `podman` and `docker`, for the starters' tests (item 145).

    python -m tests.starters.engine <state folder> <engine arguments>

It starts no container. It accepts exactly the calls `docs/dev/starters.md` lists, records every one,
and keeps just enough state (images, one volume, the containers, the virtual machine) that a wrong
order of steps fails. `harness.py` sets the state and reads the record.

Three things are real, because a pretended one would hide a starter's mistake: the volume is a
folder, the key is written by the real `save_key.py`, and a started app answers `/healthz` on the
published port, from a second process (`app.py` beside this file).

What it cannot show is what a real engine does with these calls.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tarfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tests.starters import contract

#: What a real engine exits with when it, and not the program in the container, failed.
ENGINE_ERROR = 125
DB = "db/resume.sqlite"
LEFT_OUT = (".api_key", "sartor-instance.json")
#: GNU tar's last line after an error, which says nothing about the error.
TAR_ENDS = "tar: Exiting with failure status due to previous errors"
MACHINE_STEPS = ("info", "machine-list", "machine-init", "machine-start")


class Refused(Exception):
    """The engine says no. Carries the exit code and the words for standard error."""

    def __init__(self, words: str, code: int = ENGINE_ERROR) -> None:
        super().__init__(words)
        self.code = code


def port_taken(port: int) -> bool:
    """Does anything accept a connection there?"""
    with socket.socket() as sock:
        sock.settimeout(0.25)  # Windows takes 2 s to say that nothing listens
        return sock.connect_ex(("127.0.0.1", port)) == 0


def wait_until(check: Callable[[], bool], what: str) -> None:
    """Poll `check` for up to 10 s."""
    until = time.monotonic() + 10
    while not check():
        if time.monotonic() > until:
            raise Refused(f"stand-in: {what} did not happen in 10 s")
        time.sleep(0.05)


class Engine:
    """The state folder, and one method per step (`machine-list` is `machine_list`)."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.data = folder / "volume"
        self.state: dict[str, Any] = json.loads((folder / "state.json").read_text("utf-8"))

    def save(self) -> None:
        (self.folder / "state.json").write_text(json.dumps(self.state, indent=1), "utf-8")

    def record(self, step: str, argv: list[str]) -> None:
        """One line per call. Says which environment settings hold the test's secret, if any."""
        secret = self.state["secret_sha256"]
        exposed = [
            name
            for name, value in os.environ.items()
            if hashlib.sha256(value.encode("utf-8", "replace")).hexdigest() == secret
        ]
        with (self.folder / "calls.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps({"step": step, "argv": argv, "secret_in_env": exposed}) + "\n")

    def told_to_fail(self, step: str) -> dict[str, Any] | None:
        """The failure set for `step`, used up by one."""
        told: dict[str, Any] | None = self.state["fail"].get(step)
        if not told or told["times"] == 0:
            return None
        told["times"] -= 1
        self.save()
        return told

    def container(self, name: str) -> dict[str, Any]:
        found: dict[str, Any] | None = self.state["containers"].get(name)
        if found is None:
            raise Refused(f'Error: no such container "{name}"')
        return found

    def add_container(self, name: str, **facts: Any) -> None:
        if name in self.state["containers"]:
            raise Refused(f'Error: the container name "{name}" is already in use')
        self.state["containers"][name] = facts
        self.save()

    def need(self, image: str) -> None:
        """A container needs its image here, and its volume made: a starter does both first."""
        if image not in self.state["images"]:
            raise Refused(f"Error: {image}: image not known")
        if not self.data.is_dir():
            raise Refused("stand-in: a container was asked for before the volume was made")

    def need_app_stopped(self) -> None:
        app = self.state["containers"].get("sartor")
        if app and app["status"] == "running":
            raise Refused("stand-in: the data was touched while the app was running")

    # --- the engine and its virtual machine

    def info(self) -> None:
        if self.state["machine"] != "running":
            raise Refused("Error: unable to connect to Podman socket")

    def machine_list(self) -> None:
        if self.state["machine"] != "none":
            print("podman-machine-default*")

    def machine_init(self) -> None:
        if self.state["machine"] != "none":
            raise Refused("Error: machine already exists")
        self.state["machine"] = "stopped"

    def machine_start(self) -> None:
        if self.state["machine"] != "stopped":
            raise Refused(f"Error: cannot start a machine that is {self.state['machine']}")
        self.state["machine"] = "running"

    # --- the image and the volume

    def image_inspect(self, image: str) -> None:
        if image not in self.state["images"]:
            raise Refused(f"Error: {image}: image not known")
        print("[{}]")

    def pull(self, image: str) -> None:
        self.state["images"].append(image)

    def volume_inspect(self) -> None:
        if not self.data.is_dir():
            raise Refused("Error: no such volume sartor-data")
        print("[{}]")

    def volume_create(self) -> None:
        if self.data.is_dir():
            raise Refused("Error: volume with name sartor-data already exists")
        self.data.mkdir()

    # --- the key

    def key_check(self, image: str) -> None:
        self.need(image)
        key = self.data / ".api_key"
        if not key.is_file() or key.stat().st_size == 0:
            raise Refused("", 1)

    def save_key(self, image: str) -> None:
        self.need(image)
        done = subprocess.run(
            [sys.executable, "-m", "save_key"],
            cwd=contract.REPO_ROOT,
            env={**os.environ, "SARTOR_HOME": str(self.data)},
            check=False,
        )
        if done.returncode:
            raise Refused("", done.returncode)

    # --- the app

    def container_inspect(self) -> None:
        found = self.container("sartor")
        labels = " ".join(f"{name}:{value}" for name, value in found["labels"].items())
        print(f"{found['status']}/map[{labels}]")

    def run(self, image: str, port: str, demo: bool = False) -> None:
        self.need(image)
        if port_taken(int(port)):
            raise Refused(f"Error: address already in use: 127.0.0.1:{port}", 126)
        exits = self.told_to_fail("app-exits") is not None
        self.add_container(
            "sartor",
            status="exited" if exits else "running",
            labels={"app.sartor.starter": "1", "org.opencontainers.image.title": "sartor"},
            port=int(port),
            demo=demo,
            image=image,
        )
        # What the app itself leaves in the volume, so that a backup has something to hold.
        (self.data / "db").mkdir(exist_ok=True)
        if not (self.data / DB).exists():
            (self.data / DB).write_bytes(b"stand-in database\n")
        (self.data / "sartor-instance.json").write_text("{}", "utf-8")
        if not exits:
            self.start_server(int(port), silent=self.told_to_fail("healthz") is not None)
        print("c0ffee")

    def run_demo(self, image: str, port: str) -> None:
        self.run(image, port, demo=True)

    def start_server(self, port: int, *, silent: bool) -> None:
        detached: dict[str, Any]
        if sys.platform == "win32":
            detached = {
                "creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
            }
        else:
            detached = {"start_new_session": True}
        (self.folder / "serving").write_text(str(port), "utf-8")
        subprocess.Popen(  # noqa: S603 - this file's neighbour, no shell
            [sys.executable, "-S", "-m", "tests.starters.app", str(self.folder), str(port)]
            + (["silent"] if silent else []),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            # Not the starter's folder: Windows cannot delete a folder a process stands in.
            cwd=contract.REPO_ROOT,
            **detached,
        )
        wait_until(lambda: port_taken(port), "the server's start")

    def stop(self) -> None:
        found = self.container("sartor")
        (self.folder / "serving").unlink(missing_ok=True)
        if found["status"] == "running":
            wait_until(lambda: not port_taken(found["port"]), "the server's stop")
        found["status"] = "exited"

    def rm(self) -> None:
        if self.container("sartor")["status"] == "running":
            raise Refused("Error: cannot remove a running container")
        del self.state["containers"]["sartor"]

    def logs(self) -> None:
        self.container("sartor")
        print("stand-in log line")

    # --- backup and restore

    def helper_rm(self) -> None:
        had = [self.state["containers"].pop(f"sartor-{n}", None) for n in ("backup", "restore")]
        for name in ("backup", "restore"):
            (self.folder / f"{name}.tar").unlink(missing_ok=True)
        self.save()
        if had == [None, None]:
            raise Refused("Error: no such container", 1)

    def backup(self, image: str) -> None:
        self.need(image)
        self.need_app_stopped()
        self.add_container("sartor-backup", status="exited", labels={})
        with tarfile.open(self.folder / "backup.tar", "w") as tar:
            tar.add(
                self.data,
                arcname=".",
                filter=lambda item: None if item.name.removeprefix("./") in LEFT_OUT else item,
            )

    def copy_out(self, file: str) -> None:
        self.container("sartor-backup")
        shutil.copyfile(self.folder / "backup.tar", file)
        if self.told_to_fail("empty-copy"):
            Path(file).write_bytes(b"")

    def restore_create(self, image: str) -> None:
        self.need(image)
        self.add_container("sartor-restore", status="created", labels={})

    def copy_in(self, file: str) -> None:
        self.container("sartor-restore")
        if not Path(file).is_file():
            raise Refused(f'Error: "{file}" could not be found on the host')
        shutil.copyfile(file, self.folder / "restore.tar")

    def restore(self) -> None:
        self.need_app_stopped()
        self.container("sartor-restore")
        try:
            with tarfile.open(self.folder / "restore.tar") as tar:
                if f"./{DB}" not in tar.getnames():
                    raise Refused(f"tar: ./{DB}: Not found in archive\n{TAR_ENDS}", 3)
                shutil.rmtree(self.data)
                self.data.mkdir()
                tar.extractall(self.data, filter="data")
            for name in LEFT_OUT:
                (self.data / name).unlink(missing_ok=True)
        except (OSError, tarfile.TarError) as exc:
            raise Refused(f"tar: {exc}\n{TAR_ENDS}", 3) from exc


def main(argv: list[str]) -> int:
    folder = Path(argv[0])
    engine = Engine(folder)
    found = contract.match(argv[1:])
    engine.record(found[0] if found else "REFUSED", argv[1:])
    if found is None:
        print("stand-in: docs/dev/starters.md does not list this call", file=sys.stderr)
        return ENGINE_ERROR
    step, fields = found
    if engine.state["only_record"]:
        return 0
    told = engine.told_to_fail(step)
    if told:
        print(told["words"], file=sys.stderr)
        return int(told["exit"])
    try:
        if step not in MACHINE_STEPS:
            engine.info()
        getattr(engine, step.replace("-", "_"))(**fields)
    except Refused as no:
        if str(no):
            print(no, file=sys.stderr)
        return no.code
    engine.save()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
