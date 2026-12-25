"""The doc-grounded assistant — the project-wiring + SSE route layer (Sprint 7.5).

This is the **Operation surface** of sartor's Memory function: a Flask SSE chat route
that turns a question into a cited answer. It is the thin glue between three layers,
owning none of their logic:

  * the deterministic `recall/` substrate (retrieval + RRF fusion + scope filter +
    token-budget pack — `recall.assemble`), and
  * the single Haiku LLM call (`analyzer.avatar_answer_streaming` — charter C-6 keeps
    every model call in `analyzer.py`).

What lives *here* is the **sartor-specific wiring** the substrate is too generic to
hold: the source roots (`docs/wiki`, the repo HEAD), the SCHEMA `**Audience:**` /
path→audience rules that classify each `Unit` (`docs/wiki/SCHEMA.md` blanket rules), and
the request/SSE plumbing. The generic source tiers are injected from `recall.sources`
with these bindings.

Like `dashboard/routes.py`, this module **does not import `app.py`** — it re-derives its
paths and imports the shared cross-cutting helpers (`_safe_username` / `_get_client` /
`_sse`) from the `web_infra/` package (Sprint 8.3a; they used to be duplicated here). That
keeps the blueprint independently importable, so the v1.0.8 split is a move, not a rewrite.
"""

from __future__ import annotations

import importlib
import logging
import re
import uuid
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any, cast

import anthropic
from flask import Blueprint, Response, current_app, jsonify, request
from flask.typing import ResponseReturnValue

import analyzer
from recall import (
    Audience,
    GitGrepSource,
    Scope,
    SessionSource,
    Tier,
    VectorSource,
    WikiSource,
    assemble,
)
from recall.sources.vector_source import Embedder
from web_infra import _get_client, _safe_username, _sse

logger = logging.getLogger(__name__)

assistant_bp = Blueprint("assistant", __name__)

# Re-derived locally (the dashboard-blueprint precedent) — never imported from app.py.
# PROJECT_ROOT is used ONLY for the S2 text-search tier and the S3 index below. S2 runs
# `git grep` in a checkout. The container image has no git, so there it reads the files
# named in `_SHIPPED_FILES_NAME` (item 145). An installed wheel has neither, and S2 finds nothing.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# `docs/wiki/` ships as a tiny data-only Python package (`docs/wiki/__init__.py`
# + `[tool.setuptools.package-data]` in `pyproject.toml`), so this import-based
# lookup resolves correctly under BOTH `pip install -e .` (byte-identical to the
# old `PROJECT_ROOT`-relative computation) AND a real non-editable wheel install
# (`site-packages/docs/wiki/`), where the old computation 404'd (PyPI-wheel
# ledger item, `docs/dev/RELEASE_CHECKLIST.md`). Duplicated locally rather than
# imported from `config.py` per this module's own "re-derived locally" precedent
# above (it deliberately never depends on `app.py`/`config.py`).
_docs_wiki_file = importlib.import_module("docs.wiki").__file__
if _docs_wiki_file is None:  # pragma: no cover — real __init__.py-backed package, never hit
    raise RuntimeError("docs.wiki has no __file__ (not a filesystem package)")
_WIKI_DIR = Path(_docs_wiki_file).resolve().parent
_INGEST_SHA_PATH = _WIKI_DIR / ".last_ingest_sha"

# Retrieval feed size for one avatar turn (the recall token-budget pack ~4 chars/token).
_TOKEN_BUDGET = 4000

# S3 vector tier (Sprint 7.6). The static-embedding model + its rebuildable index live
# in a gitignored local sidecar built once by `scripts/build_vector_index.py`; runtime
# retrieval is fully local (no network). The tier activates automatically when BOTH the
# model and the index are present (owner: "on when available", no user-facing toggle) —
# otherwise the assistant runs on the wiki/git/session tiers alone.
_VECTOR_INDEX_DIR = PROJECT_ROOT / "db" / "vector_index"
_VECTOR_MODEL_DIR = _VECTOR_INDEX_DIR / "model"
# Written beside the index by the image build (`scripts/build_vector_index.py --from-tree`,
# `SHIPPED_FILES_NAME`): the only files S2 may read where there is no git.
_SHIPPED_FILES_NAME = "shipped_files.txt"

# The embedder loads the ~30MB model once per process; cache the attempt (the success OR
# the None "not available" result) so we never re-probe the filesystem/import per request.
_EMBEDDER: Embedder | None = None
_EMBEDDER_LOADED = False


# --- sartor-specific audience bindings (the wiring the substrate can't hold) ------
#
# These encode the wiki SCHEMA's audience boundary (docs/wiki/SCHEMA.md "Audience tag")
# and are injected into the generic recall.sources tiers. They live HERE, not in
# recall/ — keeping them out of the substrate is exactly what the recall/sources/
# no-hardcoded-roots guard enforces.

_AUDIENCE_TAG_RE = re.compile(r"\*\*Audience:\*\*\s*`(user|dev)`", re.IGNORECASE)
# The user-tier docs outside `docs/user/`. `tests/test_assistant_path_audience.py` checks
# every `scripts/doc_registry.py` entry against this rule, so a doc added to the user tier
# without a matching name here fails the gate instead of silently dropping out of user turns.
_USER_DOC_NAMES = frozenset({"README.md", "vision.md", "ACCESSIBILITY.md"})
_DEV_PATH_PREFIXES = (
    "docs/dev/",
    "evals/",
    "dashboard/",
    "static/",
    "templates/",
    "tests/",
    "scripts/",
)


def _wiki_audience(stem: str, raw_text: str) -> Audience:
    """Return a wiki page's audience from its `**Audience:**` SCHEMA tag, defaulting to `dev` when absent.

    The `dev` default is safe — it never over-discloses to a user-scoped turn.
    """
    match = _AUDIENCE_TAG_RE.search(raw_text[:1000])
    if match:
        return Audience.USER if match.group(1).lower() == "user" else Audience.DEV
    return Audience.DEV


def _path_audience(path: str) -> Audience:
    """Return a code/doc path's audience using the SCHEMA blanket path→audience rules.

    Code + dev docs → `dev`; a few named user docs → `user`; everything else → `dev` (safe default).
    """
    p = path.replace("\\", "/")
    if p.endswith(".py") or any(p.startswith(prefix) for prefix in _DEV_PATH_PREFIXES):
        return Audience.DEV
    if p in _USER_DOC_NAMES or p.startswith("docs/user/"):
        return Audience.USER
    return Audience.DEV


def _make_embedder() -> Embedder | None:
    """Load the model2vec static model and return an L2-normalizing batch embedder, or None if absent.

    model2vec is imported lazily here — the heavy, HuggingFace-coupled embedder is confined to
    this wiring layer + the build script so `recall/` stays embedder-agnostic and extractable.
    Cached per process: the model load is the cost; the per-query encode is a cheap static lookup.
    """
    global _EMBEDDER, _EMBEDDER_LOADED
    if _EMBEDDER_LOADED:
        return _EMBEDDER
    _EMBEDDER_LOADED = True
    if not _VECTOR_MODEL_DIR.exists():
        return None
    try:
        import numpy as np
        from model2vec import StaticModel
    except ImportError as exc:  # pragma: no cover - both are hard deps; defensive only
        logger.warning("model2vec/numpy unavailable; S3 vector tier disabled: %s", exc)
        return None
    try:
        model = StaticModel.from_pretrained(str(_VECTOR_MODEL_DIR))
    except Exception as exc:
        logger.warning(
            "could not load vector model from %s; S3 tier disabled: %s", _VECTOR_MODEL_DIR, exc
        )
        return None

    def _embed(texts: Sequence[str]) -> np.ndarray:
        """Encode ``texts`` into an L2-normalized float32 embedding matrix."""
        matrix = np.asarray(model.encode(list(texts)), dtype=np.float32)
        if matrix.ndim == 1:
            matrix = matrix.reshape(1, -1)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0  # never divide an all-zero embedding by zero
        return cast("np.ndarray", matrix / norms)

    _EMBEDDER = _embed
    logger.info("S3 vector tier active (model loaded from %s)", _VECTOR_MODEL_DIR)
    return _EMBEDDER


def _enabled_tiers(sources: Sequence[object]) -> frozenset[Tier]:
    """Return the tiers a turn may surface: the free Stage-1 set, plus S3 when the vector source is active.

    S3 is added only when both the model and index are present.
    """
    tiers = {Tier.WIKI, Tier.GIT, Tier.SESSION}
    if any(isinstance(s, VectorSource) for s in sources):
        tiers.add(Tier.VECTOR)
    return frozenset(tiers)


def _build_sources(session_turns: list[Any]) -> list[Any]:
    """Construct the retrieval tiers bound to sartor's roots + audience rules.

    Built per request (cheap: ~30 small wiki files + one `git rev-parse`; the vector
    tier loads its prebuilt sidecar once, process-cached) so live wiki edits are picked
    up without a restart. The session buffer is wired but typically empty in Stage 1
    (S5-P1); it ingests `session_turns` when the client sends them. The S3 vector tier
    is appended only when its model + index are present (`_make_embedder`); otherwise the
    list is the three Stage-1 tiers.
    """
    wiki = WikiSource(_WIKI_DIR, _INGEST_SHA_PATH, _wiki_audience)
    git = GitGrepSource(
        PROJECT_ROOT, _path_audience, shipped_files=_VECTOR_INDEX_DIR / _SHIPPED_FILES_NAME
    )
    git.refresh(None)
    session = SessionSource()
    for turn in session_turns or []:
        if isinstance(turn, str):
            session.observe(turn)
        elif isinstance(turn, dict):
            session.observe(str(turn.get("text", "")), turn.get("citation"))
    sources: list[Any] = [wiki, git, session]
    embedder = _make_embedder()
    if embedder is not None and VectorSource.index_exists(_VECTOR_INDEX_DIR):
        sources.append(VectorSource(_VECTOR_INDEX_DIR, embedder, _path_audience))
    return sources


@assistant_bp.route("/ask", methods=["POST"])
def ask() -> ResponseReturnValue:
    """Answer one question over the committed wiki + code at HEAD, streamed + cited.

    Security: `username` is sanitized via `_safe_username` (the only user-supplied value
    that reaches the filesystem — to confirm the user exists). `_within`/`secure_filename`
    path-containment is N/A here: no user-supplied string is ever resolved into a
    filesystem path — the wiki root globs `pages/*.md`, and the query reaches `git grep`
    as a `-e` operand, never a path. (The route-security-lint hook is app.py-scoped and
    does not fire on this blueprint; the gate is applied here by discipline.)
    """
    data = request.get_json(silent=True) or {}
    username = data.get("username", "")
    question = (data.get("question") or "").strip()
    allow_dev = bool(data.get("allow_dev", False))
    session_turns = data.get("session_turns") or []

    if not question:
        return jsonify({"error": "question required"}), 400
    # `username` is optional (7.8c): the answer is project-global and never reaches the
    # filesystem here, so a missing user → anonymous telemetry (""). Validate by
    # discipline only when one is supplied (a provided-but-unknown user is still a 400).
    safe_user = ""
    if username:
        resolved = _safe_username(username, configs_dir=current_app.config["CONFIGS_DIR"])
        if not resolved:
            return jsonify({"error": "Invalid or unknown user"}), 400
        safe_user = resolved

    sources = _build_sources(session_turns)
    scope = Scope(
        allow_dev=allow_dev,
        enabled_tiers=_enabled_tiers(sources),
        token_budget=_TOKEN_BUDGET,
    )
    # Deterministic retrieval runs fully before streaming begins (retrieve, then phrase).
    context = assemble(question, scope, sources)
    client = _get_client()
    run_id = uuid.uuid4().hex[:12]

    def stream() -> Iterator[str]:
        """SSE generator: stream the assistant's avatar answer events to the client."""
        try:
            for kind, payload in analyzer.avatar_answer_streaming(
                client,
                question,
                context,
                allow_dev=allow_dev,
                username=safe_user,
                run_id=run_id,
            ):
                if kind == "chunk":
                    yield _sse("chunk", {"text": payload})
                elif kind == "done" and isinstance(payload, dict):
                    yield _sse("done", payload)
        except anthropic.APIConnectionError as exc:
            logger.warning("avatar LLM connection failed: %s", exc)
            yield _sse(
                "error", {"error": f"Assistant connection failed: {exc}", "http_status": 502}
            )
        except Exception as exc:
            logger.exception("avatar stream failed")
            yield _sse("error", {"error": str(exc), "http_status": 500})

    return Response(
        stream(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
