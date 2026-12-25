"""The assistant's index build and text search without git (item 145).

The container image has neither the `git` program nor a `.git` folder. These tests run the
index build and the text-search tier the same way: a plain folder, and a `git` that cannot start.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from blueprints import assistant
from recall.models import Audience, Scope, Tier
from recall.sources import GitGrepSource
from scripts import build_vector_index as build

REPO_ROOT = Path(__file__).resolve().parent.parent
SCOPE = Scope(allow_dev=True)


class _FakeModel:
    """Stands in for the static model: one small vector per text."""

    def encode(self, texts: list[str]) -> np.ndarray:
        return np.array([[len(t) % 7 + 1, 1.0] for t in texts], dtype=np.float32)


def _dev(_path: str) -> Audience:
    return Audience.DEV


def _write(root: Path, files: dict[str, bytes]) -> None:
    for rel, data in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


@pytest.fixture
def image_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder shaped like the image's /app: no git, and the build script pointed at it."""

    def _missing(*_a: object, **_k: object) -> None:
        raise FileNotFoundError(2, "No such file or directory: 'git'")

    monkeypatch.setattr(subprocess, "run", _missing)
    root = tmp_path / "app"
    _write(
        root,
        {
            "analyzer.py": b"def analyze():\n    return 'Zebrafish'\n",
            "docs/user/guide.md": b"# Guide\n\nThe zebrafish button.\n",
            "static/app.js": b"const zebrafish = 1;\n",
        },
    )
    index_dir = root / "db" / "vector_index"
    monkeypatch.setattr(build, "REPO_ROOT", root)
    monkeypatch.setattr(build, "VECTOR_INDEX_DIR", index_dir)
    monkeypatch.setattr(build, "VECTOR_MODEL_DIR", index_dir / "model")
    monkeypatch.setattr(build, "_load_model", lambda *_a: _FakeModel())
    return root


def _listed(root: Path) -> list[str]:
    return (root / "db/vector_index/shipped_files.txt").read_text(encoding="utf-8").splitlines()


def _list_source(root: Path) -> GitGrepSource:
    source = GitGrepSource(root, _dev, shipped_files=root / "db/vector_index/shipped_files.txt")
    source.refresh(None)
    return source


# --- the build ---------------------------------------------------------------------


def test_the_index_builds_without_git(image_root: Path) -> None:
    assert build.main(["--from-tree"]) == 0

    index_dir = image_root / "db" / "vector_index"
    chunks = json.loads((index_dir / "chunks.json").read_text(encoding="utf-8"))
    assert {c["path"] for c in chunks["chunks"]} == {"analyzer.py", "docs/user/guide.md"}
    assert (index_dir / "embeddings.npy").is_file()
    assert _listed(image_root) == ["analyzer.py", "docs/user/guide.md", "static/app.js"]


def test_the_list_leaves_out_user_data_secrets_and_build_output(image_root: Path) -> None:
    before = {"analyzer.py", "docs/user/guide.md", "static/app.js"}
    shipped = {
        "personas/bundled/classic/template.html": b"<p>shipped</p>",
        "personas/cover_letter.html": b"<p>shipped</p>",
        "onboarding/output/notes.md": b"shipped, and not the top-level output folder",
    }
    _write(image_root, shipped)
    _write(
        image_root,
        {
            "configs/casey.config": b"{}",
            "resumes/casey/cv.md": b"private",
            "output/casey/context.json": b"{}",
            "logs/llm_calls.jsonl": b"{}",
            "personas/casey/letter.html": b"private",
            ".api_key": b"secret",
            ".claude/worktrees/other/analyzer.py": b"another checkout",
            ".env": b"KEY=secret",
            "server.pem": b"secret",
            "db/resume.sqlite": b"private",
            "db/resume.sqlite-wal": b"private",
            "db/vector_index/model/config.json": b"{}",
            "sartor-instance.json": b"{}",
            "sartor.egg-info/SOURCES.txt": b"analyzer.py",
            "docs-site/node_modules/pkg/readme.md": b"third party",
            "static/__pycache__/x.txt": b"cache",
            "static/logo.png": b"\x89PNG\x00\x00",
        },
    )
    build.main(["--from-tree"])
    assert set(_listed(image_root)) == before | set(shipped)


def test_a_build_that_finds_nothing_fails(image_root: Path) -> None:
    for name in ("analyzer.py", "docs/user/guide.md"):
        (image_root / name).unlink()
    with pytest.raises(SystemExit, match="indexed nothing"):
        build.main(["--from-tree"])


def test_from_tree_refuses_a_git_checkout(image_root: Path) -> None:
    (image_root / ".git").mkdir()
    with pytest.raises(SystemExit, match="git checkout"):
        build.main(["--from-tree"])
    assert not (image_root / "db/vector_index/shipped_files.txt").exists()


def test_without_the_flag_a_missing_git_is_named(image_root: Path) -> None:
    with pytest.raises(SystemExit, match="could not run git"):
        build.main([])


# --- the text search ---------------------------------------------------------------


def test_text_search_reads_the_shipped_files_without_git(image_root: Path) -> None:
    build.main(["--from-tree"])
    source = _list_source(image_root)
    units = source.search("where is the zebrafish?", SCOPE)
    assert [(u.citation, u.text) for u in units] == [
        ("analyzer.py:2", "return 'Zebrafish'"),
        ("docs/user/guide.md:3", "The zebrafish button."),
        ("static/app.js:1", "const zebrafish = 1;"),
    ]
    assert all(u.tier is Tier.GIT for u in units)
    assert list(source.search("coelacanth", SCOPE)) == []


def test_text_search_never_reads_a_file_that_is_not_listed(image_root: Path) -> None:
    build.main(["--from-tree"])
    _write(image_root, {"configs/casey.config": b"zebrafish", "added_later.md": b"zebrafish"})
    units = _list_source(image_root).search("zebrafish", SCOPE)
    paths = {u.citation.rsplit(":", 1)[0] for u in units}
    assert paths == {"analyzer.py", "docs/user/guide.md", "static/app.js"}


def test_a_listed_file_that_is_gone_is_skipped(image_root: Path) -> None:
    build.main(["--from-tree"])
    (image_root / "analyzer.py").unlink()
    assert len(_list_source(image_root).search("zebrafish", SCOPE)) == 2


@pytest.mark.parametrize("cap", [3, 20])
def test_both_ways_of_searching_give_the_same_answer(tmp_path: Path, cap: int) -> None:
    """The same files, read once through `git grep` and once from the list."""
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    root = tmp_path / "repo"
    files = {
        "a-b.md": b"heron\r\nno\r\nHERON twice heron\r\n",
        "a/z.py": b"x = 1\n\n    heron = 'caf\xe9: 1:2'\n",
        "a.py": b"heron" + b"\nheron" * 30,
        "b/tail.txt": b"last line without a newline, heron",
    }
    _write(root, files)
    for args in (["init", "-q"], ["add", "."]):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)  # noqa: S603 - fixed argv
    listing = tmp_path / "shipped_files.txt"
    listing.write_text("\n".join(sorted(files)) + "\n", encoding="utf-8")

    source = GitGrepSource(root, _dev, max_results=cap, shipped_files=listing)
    with_git = list(source.search("heron", SCOPE))
    (root / ".git").rename(tmp_path / "moved.git")
    from_list = list(source.search("heron", SCOPE))

    assert len(with_git) == cap
    assert from_list == with_git


def test_a_checkout_keeps_using_git(tmp_path: Path) -> None:
    """A list left in a checkout is ignored: git knows the current files there."""
    if not (REPO_ROOT / ".git").exists() or shutil.which("git") is None:
        pytest.skip("not in a git checkout")
    listing = tmp_path / "shipped_files.txt"
    listing.write_text("no/such/file.md\n", encoding="utf-8")
    source = GitGrepSource(REPO_ROOT, _dev, shipped_files=listing)
    assert source.search("_safe_username", SCOPE)


def test_the_assistant_searches_the_list_in_the_image(
    image_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    build.main(["--from-tree"])
    monkeypatch.setattr(assistant, "PROJECT_ROOT", image_root)
    monkeypatch.setattr(assistant, "_VECTOR_INDEX_DIR", image_root / "db" / "vector_index")
    monkeypatch.setattr(assistant, "_make_embedder", lambda: None)
    git_tier = next(s for s in assistant._build_sources([]) if isinstance(s, GitGrepSource))
    assert git_tier.search("zebrafish", SCOPE)


# --- the image's own files ---------------------------------------------------------


def test_the_image_build_stops_when_the_index_is_not_built() -> None:
    text = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    code = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
    run_steps = [s for s in code.replace("\\\n", " ").splitlines() if s.startswith("RUN ")]
    index_steps = [s for s in run_steps if "scripts.build_vector_index" in s]
    assert len(index_steps) == 1
    assert "&& python -m scripts.build_vector_index --from-tree " in index_steps[0]
    assert "||" not in index_steps[0] and ";" not in index_steps[0]


@pytest.mark.parametrize(
    "rule",
    [
        "**/.env*",
        "sartor-instance.json*",
        "db/*.sqlite-*",
        "scratchpad",
        "*.log",
        ".agents",
        ".isidium",
        "docs-site/node_modules",
        "docs-site/.next",
        "docs-site/out",
        "docs-site/content/docs",
    ],
)
def test_local_only_files_stay_out_of_an_image_built_from_a_clone(rule: str) -> None:
    lines = (REPO_ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
    assert rule in lines
