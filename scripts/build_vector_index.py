"""Build / refresh the S3 vector-index sidecar for the doc-grounded assistant.

Stage 2 (Sprint 7.6). The one explicit, offline step that powers the semantic retrieval
tier: it downloads the static-embedding model ONCE into a gitignored local sidecar
(`db/vector_index/model/`), enumerates the repo's tracked code + docs, chunks + embeds
them, and writes the index (`db/vector_index/embeddings.npy` + `chunks.json`). After this
runs, the assistant's S3 tier activates automatically and retrieval is fully local — no
network at request time. Re-running is incremental: only chunks whose CONTENT changed are
re-embedded (content-hash reuse in `VectorSource`), so a refresh after a few edits is ~$0.

This is the project-wiring layer for the vector tier: `model2vec` lives HERE (+ the
blueprint), never in `recall/`, so the substrate stays embedder-agnostic + extractable.

Added ahead of the formal v1.0.8 eval gate at owner direction (Stage-1 lexical retrieval
tested too literal); see `docs/dev/RELEASE_ARC.md` §Phase 4.7.

Usage:
    python -m scripts.build_vector_index               # incremental (re-embed changed only)
    python -m scripts.build_vector_index --full        # cold rebuild (clear the sidecar first)
    python -m scripts.build_vector_index --model minishlab/potion-base-2M
    python -m scripts.build_vector_index --check       # report staleness (index sha vs HEAD); no rebuild
    python -m scripts.build_vector_index --from-tree   # the image build: no git, list the folder's files
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
from collections.abc import Iterable, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast

import numpy as np

from recall import Audience, Document, VectorSource
from recall.sources.vector_source import Embedder

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL = "minishlab/potion-base-8M"
VECTOR_INDEX_DIR = REPO_ROOT / "db" / "vector_index"
VECTOR_MODEL_DIR = VECTOR_INDEX_DIR / "model"
# A small sidecar manifest recording the HEAD sha the index was built from, so
# staleness can be checked (`--check`) without re-embedding. The 8.3 blueprint
# split moved every route and silently staled the index's path:line cites with no
# rebuild trigger (window-8.5-findings S3-1); this is the freshness anchor.
MANIFEST_NAME = "manifest.json"
# Tracked files to index: code + docs (the vocabulary-bridge corpus the lexical tiers miss).
_INDEX_SUFFIXES = (".py", ".md")

# `--from-tree` (item 145): the container image has no git, so the build lists the files the
# image was given and saves the list beside the index. The assistant's text-search tier reads
# only the files on it (`blueprints/assistant.py` names the same file).
SHIPPED_FILES_NAME = "shipped_files.txt"
# `.dockerignore` keeps user data and local clutter out of the image. These are the second
# lock, because whatever is listed here can reach the assistant's prompt. Any name that starts
# with a dot is left out too (`.api_key`, `.env`).
_USER_DATA_DIRS = frozenset({"configs", "resumes", "output", "logs", "scratchpad"})
_SKIP_DIRS = frozenset({"__pycache__", "node_modules", "venv", "env", "build", "dist"})
_SKIP_SUFFIXES = (".pem", ".key", ".p12", ".crt", ".log", ".pyc")
_BINARY_PROBE_BYTES = 8000  # git's own rule: a NUL byte this early marks a file as binary


def _git(args: list[str]) -> str:
    """Run a local `git` subcommand from the repo root; exit on failure."""
    try:
        result = subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
            ["git", *args],  # noqa: S607 - `git` intentionally resolved from PATH
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        raise SystemExit(f"could not run git {' '.join(args)}: {exc}") from exc
    if result.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def _tracked_files() -> list[str]:
    """Repo-relative paths of tracked code + docs (POSIX separators, straight from git)."""
    return [
        line.strip()
        for line in _git(["ls-files"]).splitlines()
        if line.strip().endswith(_INDEX_SUFFIXES)
    ]


def _keep_dir(rel_dir: str, name: str) -> bool:
    """Whether the `--from-tree` walk enters `name`, a folder inside `rel_dir` ("" at the top)."""
    if name.startswith(".") or name in _SKIP_DIRS or name.endswith(".egg-info"):
        return False
    if rel_dir == "":
        return name not in _USER_DATA_DIRS
    # `personas/<user>/` holds uploaded templates; only the bundled ones ship.
    return (rel_dir != "personas" or name == "bundled") and (rel_dir, name) != (
        "db",
        VECTOR_INDEX_DIR.name,
    )


def _keep_file(path: Path) -> bool:
    """Whether the `--from-tree` walk lists `path`: a text file that is not data or a secret."""
    name = path.name
    if name.startswith((".", "sartor-instance.json")) or name.endswith(_SKIP_SUFFIXES):
        return False
    if ".sqlite" in name or path.is_symlink():
        return False
    with path.open("rb") as handle:
        return b"\0" not in handle.read(_BINARY_PROBE_BYTES)


def _files_from_tree() -> list[str]:
    """Repo-relative paths of the text files under the root, in `git ls-files` order."""
    found: list[str] = []
    for folder, dirs, names in os.walk(REPO_ROOT):
        base = Path(folder)
        rel_dir = "" if base == REPO_ROOT else base.relative_to(REPO_ROOT).as_posix()
        dirs[:] = [d for d in dirs if _keep_dir(rel_dir, d)]
        prefix = f"{rel_dir}/" if rel_dir else ""
        found += [prefix + name for name in names if _keep_file(base / name)]
    return sorted(found, key=str.encode)


def _write_shipped_files() -> list[str]:
    """List the folder's files for a build without git, save the list, and return it."""
    if (REPO_ROOT / ".git").exists():
        raise SystemExit(
            f"--from-tree is for a folder without git, and {REPO_ROOT} is a git checkout. "
            "Run without the flag."
        )
    files = _files_from_tree()
    VECTOR_INDEX_DIR.mkdir(parents=True, exist_ok=True)
    (VECTOR_INDEX_DIR / SHIPPED_FILES_NAME).write_text(
        "".join(f"{rel}\n" for rel in files), encoding="utf-8"
    )
    return files


def _documents(files: Iterable[str], head_sha: str) -> Iterable[Document]:
    """Yield one `Document` per file (text decoded permissively)."""
    for rel in files:
        try:
            text = (REPO_ROOT / rel).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            logger.warning("skip %s: %s", rel, exc)
            continue
        yield Document(path=rel, text=text, sha=head_sha)


def _load_model(model_id: str, model_dir: Path) -> Any:
    """Load the static model from the local sidecar dir, downloading it ONCE if absent.

    The download (HuggingFace) is the single deliberate network step — like
    `playwright install chromium`. Once saved locally, every build AND every runtime
    query loads from disk with no network.
    """
    from model2vec import StaticModel

    if model_dir.exists():
        logger.info("loading model from local sidecar %s", model_dir)
        return StaticModel.from_pretrained(str(model_dir))
    logger.info("downloading model %s (one-time, ~30MB) ...", model_id)
    model = StaticModel.from_pretrained(model_id)
    model_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(model_dir))
    logger.info("saved model to %s -- runtime retrieval is now fully local", model_dir)
    return model


def _embedder_from(model: Any) -> Embedder:
    """Wrap a loaded model in an L2-normalizing batch embedder (so dot == cosine)."""

    def _embed(texts: Sequence[str]) -> np.ndarray:
        matrix = np.asarray(model.encode(list(texts)), dtype=np.float32)
        if matrix.ndim == 1:
            matrix = matrix.reshape(1, -1)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0  # never divide an all-zero embedding by zero
        return cast("np.ndarray", matrix / norms)

    return _embed


def _write_manifest(index_dir: Path, *, head_sha: str, model_id: str, meta: dict[str, Any]) -> None:
    """Record the HEAD sha + index stats this build was produced from.

    Lets `--check` (and a future CI/load-time probe) detect a stale index — one
    built before code moved — without re-embedding (S3-1)."""
    (index_dir / MANIFEST_NAME).write_text(
        json.dumps(
            {
                "built_at_sha": head_sha,
                "built_at": datetime.now(timezone.utc).isoformat(),
                "model": model_id,
                "chunk_count": meta.get("count"),
                "dim": meta.get("dim"),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def index_freshness(current_sha: str, *, index_dir: Path = VECTOR_INDEX_DIR) -> dict[str, Any]:
    """Compare the index manifest's build sha to ``current_sha`` — pure, no git/model.

    Returns ``{"state": "fresh" | "stale" | "missing", "built_at_sha", "current_sha"}``.
    ``missing`` covers both never-built and a pre-S3-1 index with no manifest. ``stale``
    is conservative — ANY HEAD movement flags it (it does not diff indexed-file content),
    which is the intended "consider rebuilding" nudge, not a precise change detector."""
    manifest_path = index_dir / MANIFEST_NAME
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"state": "missing", "built_at_sha": None, "current_sha": current_sha}
    built = manifest.get("built_at_sha")
    state = "fresh" if built == current_sha else "stale"
    return {"state": state, "built_at_sha": built, "current_sha": current_sha}


def _run_check() -> int:
    """`--check`: report whether the local index is fresh at HEAD. No model load."""
    head_sha = _git(["rev-parse", "HEAD"]).strip()
    status = index_freshness(head_sha)
    if status["state"] == "missing":
        logger.warning(
            "vector index: no manifest at %s -- never built or pre-S3-1. "
            "Build with `python -m scripts.build_vector_index --full`.",
            VECTOR_INDEX_DIR,
        )
        return 1
    if status["state"] == "stale":
        logger.warning(
            "vector index STALE: built at %s but HEAD is %s -- citations may point at "
            "moved lines. Rebuild with `python -m scripts.build_vector_index --full`.",
            str(status["built_at_sha"])[:10],
            head_sha[:10],
        )
        return 1
    logger.info("vector index fresh: built at HEAD (%s).", head_sha[:10])
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build/refresh the S3 vector index sidecar.")
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help="model2vec model id (first build only; thereafter loaded from the local sidecar)",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="cold rebuild: clear the sidecar index and re-embed everything (model is kept)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="report index staleness (manifest sha vs HEAD) and exit; no model load, no rebuild",
    )
    parser.add_argument(
        "--from-tree",
        action="store_true",
        help="list the files by walking the folder, not with git (the container image build)",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    if args.check:
        return _run_check()

    if args.full:
        for name in ("embeddings.npy", "chunks.json", MANIFEST_NAME):
            (VECTOR_INDEX_DIR / name).unlink(missing_ok=True)
        logger.info("--full: cleared the existing sidecar index (model kept)")

    # The file list comes first, so a missing git fails before the model download.
    if args.from_tree:
        head_sha = ""  # the image does not know its commit; citations carry none
        files = [rel for rel in _write_shipped_files() if rel.endswith(_INDEX_SUFFIXES)]
    else:
        head_sha = _git(["rev-parse", "HEAD"]).strip()
        files = _tracked_files()
    embedder = _embedder_from(_load_model(args.model, VECTOR_MODEL_DIR))

    source = VectorSource(
        VECTOR_INDEX_DIR,
        embedder,
        lambda _path: Audience.DEV,  # unused at build — search applies the live SCHEMA resolver
        document_provider=lambda: _documents(files, head_sha),
    )
    source.refresh(None)

    meta = json.loads((VECTOR_INDEX_DIR / "chunks.json").read_text(encoding="utf-8"))
    if not meta["count"]:
        raise SystemExit(f"indexed nothing: no .py or .md text found under {REPO_ROOT}")
    _write_manifest(VECTOR_INDEX_DIR, head_sha=head_sha, model_id=args.model, meta=meta)
    logger.info(
        "vector index built: %d chunks (dim %d) at %s (manifest @ %s)",
        meta["count"],
        meta["dim"],
        VECTOR_INDEX_DIR,
        head_sha[:10] or "no commit",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
