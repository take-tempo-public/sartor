"""Diagnostics blueprint — annotation / bootstrap / eval / tune (Sprint 8.3h).

The dev-diagnostics write/SSE backend: the seventh and last domain seam extracted
from ``app.py`` (after it this module owns every former ``app.py`` route and the
monolith is the thin factory + WSGI handle + ``main()`` only).

Localhost-only, keyed by a real candidate username + a fixture slug, writing ONLY
under ``current_app.config["ANNOTATION_ROOT"]`` (``evals/fixtures/real/``). The
annotation contract + bootstrap collation are reused verbatim from
``evals.annotation`` / ``evals.bootstrap`` (deterministic, LLM-free) — these routes
are the thin Flask seam. The read-only UI lives in the ``/_dashboard`` "Annotate"
tab; the dashboard blueprint itself stays separate + read-only.

Security pattern per CLAUDE.md "Key Patterns — Security": ``_safe_username()`` +
``secure_filename()`` + ``_within()``. The 5 SSE routes follow the established
blueprint pattern (analysis/generation): every config value is captured as a local
**before** the ``stream()`` generator (which runs lazily, after the view returns),
so the generator never touches ``current_app``.

LLM-free at this layer: the paid work is delegated to ``evals.runner`` /
``evals.bootstrap`` / ``evals.grounding_signals`` and the ``web_infra`` client
factory, so this module imports no ``anthropic`` and is NOT on the egress allowlist.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from flask import Blueprint, Response, current_app, jsonify, request
from flask.typing import ResponseReturnValue
from werkzeug.utils import secure_filename

from analyzer import prompt_overrides
from web_infra import _get_client, _is_localhost_request, _safe_username, _sse, _within

logger = logging.getLogger(__name__)

diagnostics_bp = Blueprint("diagnostics", __name__)

# feat/diagnostics-run-cancel: how often the 4 SSE routes below poll their
# result queue with a timeout instead of blocking forever. A queue.Empty
# timeout yields a plain SSE comment line (heartbeat) — this gives Werkzeug a
# periodic write to fail on when the client has disconnected, which is what
# delivers GeneratorExit into the generator. Without periodic yields, a
# closed tab is invisible until the blocking worker call finally returns.
_HEARTBEAT_INTERVAL_S = 5.0

# Item 117: the console's run lock was client-only (one per browser tab), so a second
# tab, a reload, or a direct POST could start a second paid run while one was live.
# This process-wide single-flight slot is the server half: the 4 SSE run routes take
# it after their eager validation and answer 409 while it is held. The slot lives as
# long as the WORK, not the connection — a disconnect only asks the worker to stop at
# its next checkpoint, so the worker frees it in its own `finally`.
_RUN_SLOT = threading.Lock()
_RUN_IN_PROGRESS_ERROR = "A diagnostics run is already in progress."


def _take_run_slot() -> Callable[[], None] | None:
    """Take the run slot; return an idempotent ``free`` callable, or None when held."""
    if not _RUN_SLOT.acquire(blocking=False):
        return None
    freed = threading.Lock()

    def free() -> None:
        if freed.acquire(blocking=False):
            _RUN_SLOT.release()

    return free


def _single_flight_sse(
    stream: Callable[[Callable[[], None]], Iterator[str]],
) -> ResponseReturnValue:
    """Wrap a run route's SSE generator in the run slot (409 when another run holds it).

    ``stream(free_slot)`` must start its worker before its first yield and call
    ``free_slot()`` in the worker's ``finally``. A response closed before its body ever
    ran started no worker, so ``call_on_close`` frees the slot in that case only.
    """
    free_slot = _take_run_slot()
    if free_slot is None:
        return jsonify({"error": _RUN_IN_PROGRESS_ERROR}), 409
    started = False

    def body() -> Iterator[str]:
        nonlocal started
        started = True
        yield from stream(free_slot)

    def free_if_never_started() -> None:
        if not started:
            free_slot()

    response = Response(
        body(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
    response.call_on_close(free_if_never_started)
    return response


# ---------------------------------------------------------------------------
# Annotation + bootstrap write surface (the console's READ-WRITE routes).
#
# The domain helpers below are pure: each takes its containing directory (or the
# annotation root) explicitly rather than reading a module global, so they are
# testable without a request context (design §3.2 — non-request helpers take an
# explicit path arg). The routes read the root from `current_app.config` and pass
# it down.
# ---------------------------------------------------------------------------


def _annotation_fixture_path(slug: str, annotation_root: Path) -> Path | None:
    """Sanitize a fixture slug into a dir path under ``annotation_root``.

    Returns None when the slug sanitizes to empty. Does NOT check containment —
    every caller MUST still apply ``_within(path, annotation_root)`` (the gate is
    kept visible in each route per the security pattern).
    """
    safe = secure_filename(slug or "")
    if not safe:
        return None
    return annotation_root / safe


def _jd_filename(name: str) -> str:
    """Sanitize a pasted-JD display name into its ``jds/`` filename.

    Single source of truth shared by the bootstrap wrapper's writer (persists
    each pasted JD under ``jds/<name>``) and ``annotation_collate``'s reader
    (resolves the anchor JD's ``jds/<name>`` back to copy into ``jd.txt``) — the
    two MUST agree bit-for-bit or the anchor lookup silently misses
    (diagnostics-round2 #15). ``secure_filename`` alone is not idempotent
    against a trailing ``.txt``, so both sides force the suffix the same way.
    """
    safe_name = secure_filename(name) or "jd"
    if not safe_name.endswith(".txt"):
        safe_name = f"{safe_name}.txt"
    return safe_name


def _read_json_doc(path: Path) -> dict[str, Any] | None:
    """Read a JSON object from path. None if absent or malformed."""
    if not path.exists():
        return None
    try:
        return cast("dict[str, Any]", json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return None


def _new_bootstrap_path(fixture_dir: Path) -> Path:
    """Allocate a fresh, never-colliding ``bootstrap-<timestamp>.json`` path.

    Item 11: every bootstrap run gets its OWN file — a later run must never
    destroy an earlier one an in-progress ``annotations.json`` still points
    at. Collision-disambiguated (rare: two runs inside the same UTC second).
    """
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    candidate = fixture_dir / f"bootstrap-{stamp}.json"
    n = 1
    while candidate.exists():
        candidate = fixture_dir / f"bootstrap-{stamp}-{n}.json"
        n += 1
    return candidate


def _resolve_bootstrap_pin(fixture_dir: Path) -> tuple[Path | None, str | None]:
    """Resolve which bootstrap doc this fixture's routes should read.

    Returns ``(path, stale_reason)``. Pinned to whatever ``annotations.json``'s own
    ``bootstrap_source`` names, when that file still exists — that is what its
    ``cluster_index`` values actually key into, so a later bootstrap run (which
    always gets its own ``bootstrap-<timestamp>.json``; see ``_new_bootstrap_path``)
    can never silently misalign an in-progress annotation (item 11). Falls back to
    the newest ``bootstrap-*.json``, then the legacy ``bootstrap.json`` mirror, when
    there's no annotation yet or its pin no longer exists.

    Item 11's fix only ever checked that the pinned PATH exists — never that its
    CONTENT still matches what the annotation was built from. A later run
    overwriting that same path in place (the pre-item-11 collision shape) still
    resolved silently, which is what produced item 13's real Zoox/Faros fixture
    mismatch. When the annotation carries a ``bootstrap_fingerprint``, this now
    verifies the resolved file's current content against it and fails CLOSED on a
    mismatch — ``stale_reason`` is set and ``path`` is ``None``, rather than falling
    through to the newest ``bootstrap-*.json``, since silently substituting a
    different bootstrap is exactly the failure this guards against. Annotations
    predating this field (no ``bootstrap_fingerprint`` recorded) are unaffected.
    """
    ann_path = fixture_dir / "annotations.json"
    if ann_path.exists():
        ann_doc = _read_json_doc(ann_path)
        source = (ann_doc or {}).get("bootstrap_source")
        if source:
            pinned = Path(source)
            if pinned.exists() and _within(pinned, fixture_dir):
                expected_fp = (ann_doc or {}).get("bootstrap_fingerprint")
                if expected_fp:
                    from evals.annotation import fingerprint as _bootstrap_fingerprint

                    if _bootstrap_fingerprint(pinned) != expected_fp:
                        return None, (
                            f"annotations.json's bootstrap_source ({pinned.name}) still "
                            "exists but its content no longer matches the fingerprint "
                            "recorded when the annotation was built"
                        )
                return pinned, None
    candidates = sorted(fixture_dir.glob("bootstrap-*.json"))
    if candidates:
        return candidates[-1], None
    legacy = fixture_dir / "bootstrap.json"
    return (legacy, None) if legacy.exists() else (None, None)


def _resolve_bootstrap_path(fixture_dir: Path) -> Path | None:
    """Plain-path convenience wrapper — see ``_resolve_bootstrap_pin``."""
    path, _stale_reason = _resolve_bootstrap_pin(fixture_dir)
    return path


def _load_bootstrap_doc(fixture_dir: Path) -> dict[str, Any] | None:
    """Read the fixture's current bootstrap doc — see `_resolve_bootstrap_path`."""
    bootstrap_path = _resolve_bootstrap_path(fixture_dir)
    if bootstrap_path is None:
        return None
    try:
        return cast("dict[str, Any]", json.loads(bootstrap_path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return None


def _write_seed_json(fixture_dir: Path, seed: dict[str, Any]) -> Path:
    """Canonical writer for a fixture's seed.json corpus snapshot.

    The single source of the dump format, shared by the paid bootstrap route (which
    captures the seed as a side effect of the run) and the standalone export route.
    The caller owns the `_within` containment check + `fixture_dir.mkdir`.
    """
    seed_path = fixture_dir / "seed.json"
    seed_path.write_text(
        json.dumps(seed, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return seed_path


def _stale_pin_response(reason: str) -> ResponseReturnValue:
    """The 409 every annotation route answers when the pinned bootstrap no longer matches."""
    return jsonify({"error": "Stale bootstrap pin", "detail": reason}), 409


def _stale_fixture_summary(fixture_dir: Path) -> dict[str, Any] | None:
    """List-row source for a fixture whose pin is stale; None when it isn't stale.

    Built from annotations.json alone, in the bootstrap doc's shape: the bootstrap on
    disk is no longer the one that was annotated, so nothing is read from it.
    """
    _path, stale_reason = _resolve_bootstrap_pin(fixture_dir)
    doc = _read_json_doc(fixture_dir / "annotations.json") if stale_reason else None
    if doc is None:
        return None
    return {
        **doc,
        "jd_count": len(doc.get("jd_labels") or []),
        "dedup": {
            kind: {"cluster_count": len(doc.get(kind) or [])} for kind in ("bullets", "skills")
        },
    }


_SCORE_FIELDS = ("nli_entailment_score", "nli_contradiction_flag", "minicheck_grounding_score")


def _bootstrap_identity(doc: dict[str, Any]) -> list[Any]:
    """What an annotations doc carries over from its bootstrap, leaving out the scores.

    Scoring rewrites a bootstrap without touching any of this, so two docs of one
    bootstrap agree here whether they were taken before or after scoring.
    """

    def rows(collection: str, *fields: str) -> list[Any]:
        return [
            [item.get(field) for field in fields] if isinstance(item, dict) else item
            for item in doc.get(collection) or []
        ]

    return [
        rows("bullets", "cluster_index", "representative", "jd_files"),
        rows("skills", "cluster_index", "representative", "jd_files"),
        rows("clarification_ratings", "jd_file", "question_id", "question_text"),
    ]


def _adopt_server_fields(
    doc: dict[str, Any], template: dict[str, Any], saved: dict[str, Any] | None
) -> None:
    """Overwrite, in a doc the browser sent, the fields the server owns.

    The browser may hold a draft taken before scoring (item 5): its scores are null and
    its fingerprint is the pre-scoring one. ``template`` is a fresh one of the pinned
    bootstrap, already checked to be the bootstrap ``doc`` was built from. Where it has
    no score, the saved file's is kept, because an eval run writes scores there only
    (``evals.annotation.patch_grounding_scores_by_text``).
    """
    doc["bootstrap_source"] = template["bootstrap_source"]
    doc["bootstrap_fingerprint"] = template["bootstrap_fingerprint"]
    saved_bullets = {
        (item.get("cluster_index"), item.get("representative")): item
        for item in (saved or {}).get("bullets") or []
        if isinstance(item, dict)
    }
    for item, fresh in zip(doc["bullets"], template["bullets"], strict=True):
        prior = saved_bullets.get((fresh["cluster_index"], fresh["representative"]), {})
        for field in _SCORE_FIELDS:
            item[field] = fresh[field] if fresh[field] is not None else prior.get(field)


def _patch_annotation_scores(
    ann_path: Path,
    grounding_signals: dict[str, Any],
    *,
    old_fingerprint: str,
    new_fingerprint: str,
) -> int:
    """Patch ONLY the inline grounding score fields onto an existing annotations.json.

    Joins the freshly-computed nli/minicheck lists to each bullet by cluster_index
    (the same index alignment ``build_annotation_template`` uses) and overwrites the
    three score fields, leaving every human-entered verdict / note / rewrite intact.
    Writing the scores into the bootstrap changed its content, so a doc that carried the
    bootstrap's ``old_fingerprint`` gets the new one with them; any other value (or none)
    was not vouched for before and is left as it is.
    Returns the number of bullet items patched. Best-effort: a malformed file is left
    untouched (returns 0). Does NOT re-validate — an in-progress annotations.json is
    intentionally incomplete and must not be rejected by a score backfill.
    """
    try:
        doc = json.loads(ann_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 0
    if not isinstance(doc, dict):
        return 0
    nli_list = grounding_signals.get("nli", []) or []
    mc_list = grounding_signals.get("minicheck", []) or []
    patched = 0
    for item in doc.get("bullets", []) or []:
        if not isinstance(item, dict):
            continue
        idx = item.get("cluster_index")
        if not isinstance(idx, int):
            continue
        changed = False
        if 0 <= idx < len(nli_list):
            item["nli_entailment_score"] = nli_list[idx].get("nli_entailment_score")
            item["nli_contradiction_flag"] = nli_list[idx].get("nli_contradiction_flag")
            changed = True
        if 0 <= idx < len(mc_list):
            item["minicheck_grounding_score"] = mc_list[idx].get("minicheck_grounding_score")
            changed = True
        if changed:
            patched += 1
    refresh = doc.get("bootstrap_fingerprint") == old_fingerprint
    if refresh:
        doc["bootstrap_fingerprint"] = new_fingerprint
    if patched or refresh:
        ann_path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return patched


@diagnostics_bp.route("/api/annotation/fixtures", methods=["GET"])
def annotation_fixtures() -> ResponseReturnValue:
    """List bootstrap fixtures under ANNOTATION_ROOT (localhost-only, read-only).

    Reads only the fixed ANNOTATION_ROOT tree (no user-supplied path), so there is
    no traversal vector here; the localhost guard is the access control.
    """
    if not _is_localhost_request():
        return jsonify({"error": "localhost only"}), 403
    annotation_root = current_app.config["ANNOTATION_ROOT"]
    fixtures = []
    if annotation_root.exists():
        for entry in sorted(annotation_root.iterdir()):
            if not entry.is_dir():
                continue
            doc = _load_bootstrap_doc(entry)
            stale = doc is None
            if doc is None:
                # Listed, not dropped: opening it is how the user learns why it is refused.
                doc = _stale_fixture_summary(entry)
            if doc is None:
                continue
            dedup = doc.get("dedup", {}) or {}
            fixtures.append(
                {
                    "slug": entry.name,
                    "candidate_username": doc.get("candidate_username", ""),
                    "prompt_version": doc.get("prompt_version", ""),
                    "jd_count": doc.get("jd_count", 0),
                    "jd_labels": doc.get("jd_labels", []),
                    "bullet_clusters": (dedup.get("bullets", {}) or {}).get("cluster_count", 0),
                    "skill_clusters": (dedup.get("skills", {}) or {}).get("cluster_count", 0),
                    "has_annotations": (entry / "annotations.json").exists(),
                    "has_expected": (entry / "expected.json").exists(),
                    "stale": stale,
                }
            )
    return jsonify({"fixtures": fixtures})


@diagnostics_bp.route("/api/annotation/fixture/<username>/<slug>", methods=["GET"])
def annotation_load(username: str, slug: str) -> ResponseReturnValue:
    """Return the working annotations doc for a fixture (localhost-only, read).

    Existing annotations.json if present, else a blank template built from the
    bootstrap (`build_annotation_template`). Also returns the verdict +
    failed_rules vocabulary so the UI can render constrained controls.
    """
    if not _is_localhost_request():
        return jsonify({"error": "localhost only"}), 403
    annotation_root = current_app.config["ANNOTATION_ROOT"]
    safe_user = _safe_username(username, configs_dir=current_app.config["CONFIGS_DIR"])
    if not safe_user:
        return jsonify({"error": "Invalid or unknown user"}), 400
    fixture_dir = _annotation_fixture_path(slug, annotation_root)
    if fixture_dir is None or not _within(fixture_dir, annotation_root):
        return jsonify({"error": "Invalid fixture slug"}), 400
    bootstrap_path, stale_reason = _resolve_bootstrap_pin(fixture_dir)
    if stale_reason:
        return _stale_pin_response(stale_reason)
    bootstrap = _read_json_doc(bootstrap_path) if bootstrap_path else None
    if bootstrap is None or bootstrap_path is None:
        return jsonify({"error": "No bootstrap.json for this fixture"}), 404

    from evals.annotation import (
        ALLOWED_FAILED_RULES,
        VERDICTS,
        build_annotation_template,
    )

    ann_path = fixture_dir / "annotations.json"
    if ann_path.exists():
        doc = json.loads(ann_path.read_text(encoding="utf-8"))
    else:
        doc = build_annotation_template(
            bootstrap,
            bootstrap_source=str(bootstrap_path),
        )
    return jsonify(
        {
            "annotations": doc,
            "has_annotations": ann_path.exists(),
            "vocab": {
                "verdicts": sorted(VERDICTS),
                "failed_rules": sorted(ALLOWED_FAILED_RULES),
            },
        }
    )


@diagnostics_bp.route("/api/annotation/fixture/<username>/<slug>", methods=["POST"])
def annotation_save(username: str, slug: str) -> ResponseReturnValue:
    """Write a completed annotations.json (localhost-only, fail-closed).

    Validation is `evals.annotation.validate_annotations` — the SAME fail-closed
    contract the CLI uses, so the on-disk file is always collation-ready (every
    bullet/skill has a verdict; fix→honest_rewrite; fabricated→compilable
    forbidden_pattern). An incomplete doc is rejected with the validator message.

    The scores and the bootstrap pin are the server's, never the browser's (item 5; see
    `_adopt_server_fields`). Since that writes the current fingerprint, a doc that was
    not built from the pinned bootstrap is refused first (409), as item 13's guard would.
    """
    if not _is_localhost_request():
        return jsonify({"error": "localhost only"}), 403
    annotation_root = current_app.config["ANNOTATION_ROOT"]
    safe_user = _safe_username(username, configs_dir=current_app.config["CONFIGS_DIR"])
    if not safe_user:
        return jsonify({"error": "Invalid or unknown user"}), 400
    fixture_dir = _annotation_fixture_path(slug, annotation_root)
    if fixture_dir is None or not _within(fixture_dir, annotation_root):
        return jsonify({"error": "Invalid fixture slug"}), 400
    bootstrap_path, stale_reason = _resolve_bootstrap_pin(fixture_dir)
    if stale_reason:
        return _stale_pin_response(stale_reason)
    if bootstrap_path is None:
        return jsonify({"error": "No bootstrap.json for this fixture"}), 404
    doc = request.get_json(silent=True)
    if not isinstance(doc, dict):
        return jsonify({"error": "Request body must be a JSON annotations object"}), 400

    from evals.annotation import build_annotation_template, validate_annotations

    try:
        validate_annotations(doc)
    except ValueError as exc:
        return jsonify({"error": "Annotations failed validation", "detail": str(exc)}), 400

    out_path = fixture_dir / "annotations.json"
    if not out_path.exists():
        # A first Save pins the bootstrap the page opened, even if a newer one has
        # arrived since. Matched against the files present, so no path is taken from the
        # request body.
        for candidate in fixture_dir.glob("bootstrap*.json"):
            if str(candidate) == doc.get("bootstrap_source"):
                bootstrap_path = candidate
    bootstrap = _read_json_doc(bootstrap_path)
    if bootstrap is None:
        return jsonify({"error": "No bootstrap.json for this fixture"}), 404
    template = build_annotation_template(bootstrap, bootstrap_source=str(bootstrap_path))
    if _bootstrap_identity(doc) != _bootstrap_identity(template):
        return _stale_pin_response(
            f"these annotations were not built from this fixture's bootstrap "
            f"({bootstrap_path.name}): their bullets, skills or questions differ from it"
        )
    _adopt_server_fields(doc, template, _read_json_doc(out_path))

    out_path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    logger.info(
        "Saved annotations for fixture %s (%d bullets, %d skills)",
        slug,
        len(doc.get("bullets", [])),
        len(doc.get("skills", [])),
    )
    return jsonify(
        {
            "ok": True,
            "path": str(out_path),
            "bullets": len(doc.get("bullets", [])),
            "skills": len(doc.get("skills", [])),
        }
    )


@diagnostics_bp.route("/api/annotation/fixture/<username>/<slug>/collate", methods=["POST"])
def annotation_collate(username: str, slug: str) -> ResponseReturnValue:
    """Collate a saved annotations.json → expected.json + improvement_brief.md.

    Deterministic, LLM-free: reuses `collate_expected` + `build_improvement_brief`
    + `pick_anchor_jd`. Writes the fixture artifacts beside the bootstrap, plus a
    `jd.txt` copied from the saved `jds/<anchor>` (the wrapper stores pasted JDs
    there) so the produced fixture is runnable by `runner.py --suite real`.
    """
    if not _is_localhost_request():
        return jsonify({"error": "localhost only"}), 403
    annotation_root = current_app.config["ANNOTATION_ROOT"]
    safe_user = _safe_username(username, configs_dir=current_app.config["CONFIGS_DIR"])
    if not safe_user:
        return jsonify({"error": "Invalid or unknown user"}), 400
    fixture_dir = _annotation_fixture_path(slug, annotation_root)
    if fixture_dir is None or not _within(fixture_dir, annotation_root):
        return jsonify({"error": "Invalid fixture slug"}), 400
    bootstrap_path, stale_reason = _resolve_bootstrap_pin(fixture_dir)
    if stale_reason:
        return _stale_pin_response(stale_reason)
    bootstrap = _read_json_doc(bootstrap_path) if bootstrap_path else None
    if bootstrap is None:
        return jsonify({"error": "No bootstrap.json for this fixture"}), 404
    ann_path = fixture_dir / "annotations.json"
    if not ann_path.exists():
        return jsonify({"error": "Save annotations before collating"}), 400

    from evals.annotation import (
        build_improvement_brief,
        collate_expected,
        ensure_anchor_covered_by_annotations,
        pick_anchor_jd,
        validate_annotations,
    )

    annotations = json.loads(ann_path.read_text(encoding="utf-8"))
    try:
        validate_annotations(annotations)
    except ValueError as exc:
        return jsonify({"error": "Annotations failed validation", "detail": str(exc)}), 400

    # Anchor JD text → jd.txt (best-effort; the wrapper saves pasted JDs in jds/,
    # normalized via _jd_filename — resolve the anchor name the SAME way so the
    # lookup can't miss when the raw name didn't already end in .txt).
    anchor_name = pick_anchor_jd(bootstrap)
    if anchor_name:
        try:
            ensure_anchor_covered_by_annotations(anchor_name, annotations)
        except ValueError as exc:
            return (
                jsonify({"error": "Anchor JD not represented in annotations", "detail": str(exc)}),
                409,
            )

    expected = collate_expected(annotations, bootstrap, anchor_name=anchor_name)
    brief = build_improvement_brief(annotations, bootstrap)

    anchor_src = (fixture_dir / "jds" / _jd_filename(anchor_name)) if anchor_name else None
    jd_written = False
    if anchor_src is not None and _within(anchor_src, annotation_root) and anchor_src.exists():
        (fixture_dir / "jd.txt").write_text(
            anchor_src.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        jd_written = True

    expected_path = fixture_dir / "expected.json"
    brief_path = fixture_dir / "improvement_brief.md"
    expected_path.write_text(
        json.dumps(expected, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    brief_path.write_text(brief, encoding="utf-8")
    # F-14: this is the exact moment item 13's Zoox/Faros mismatch became
    # durable — surfacing the anchor's human-readable label here, next to its
    # filename, puts a JD's identity in front of a person right at collate
    # time. Descriptive only, never a substitute for the guard above.
    logger.info(
        "Collated fixture %s: %d must_keywords, %d forbidden_inventions (anchor JD %s, %r)",
        slug,
        len(expected.get("must_keywords", [])),
        len(expected.get("forbidden_inventions", [])),
        anchor_name,
        expected.get("jd_label"),
    )
    return jsonify(
        {
            "ok": True,
            "expected_path": str(expected_path),
            "brief_path": str(brief_path),
            "jd_written": jd_written,
            "anchor_jd": anchor_name,
            "anchor_jd_label": expected.get("jd_label"),
            "must_keywords": len(expected.get("must_keywords", [])),
            "forbidden_inventions": len(expected.get("forbidden_inventions", [])),
            "run_command": (
                f"python evals/runner.py --fixture {secure_filename(slug)} --seed "
                f"evals/fixtures/real/{secure_filename(slug)}/seed.json"
            ),
        }
    )


@diagnostics_bp.route("/api/annotation/fixture/<username>/<slug>/score", methods=["POST"])
def annotation_score_grounding(username: str, slug: str) -> ResponseReturnValue:
    """Backfill grounding pre-scores onto an existing bootstrap.json (localhost, SSE).

    Runs the offline grounding scorers (DeBERTa NLI + MiniCheck-FT5) over the deduped
    bullet-cluster representatives, scoring against the corpus the bootstrap was built
    from — recovered by importing the fixture's `seed.json` into a throwaway in-memory
    SQLite (no live-DB writes) and synthesizing the same résumé text the pipeline saw.
    Writes the result back under `grounding_signals` and patches any existing
    annotations.json score fields. NO paid LLM calls — pure CPU work on already-generated
    bullets — so a user who bootstrapped *before* installing the `[eval-grounding]` extras
    can light up the annotation editor without re-running the (paid) pipeline. Streams
    `start` / `scoring` / `done` / `error`.
    """
    if not _is_localhost_request():
        return jsonify({"error": "localhost only"}), 403
    annotation_root = current_app.config["ANNOTATION_ROOT"]
    safe_user = _safe_username(username, configs_dir=current_app.config["CONFIGS_DIR"])
    if not safe_user:
        return jsonify({"error": "Invalid or unknown user"}), 400
    fixture_dir = _annotation_fixture_path(slug, annotation_root)
    if fixture_dir is None or not _within(fixture_dir, annotation_root):
        return jsonify({"error": "Invalid fixture slug"}), 400
    bootstrap_path, stale_reason = _resolve_bootstrap_pin(fixture_dir)
    if stale_reason:
        return _stale_pin_response(stale_reason)
    bootstrap = _read_json_doc(bootstrap_path) if bootstrap_path else None
    if bootstrap is None or bootstrap_path is None:
        return jsonify({"error": "No bootstrap.json for this fixture"}), 404

    from evals.annotation import fingerprint

    scored_fingerprint = fingerprint(bootstrap_path)

    seed_path = fixture_dir / "seed.json"
    if not seed_path.exists():
        return jsonify(
            {
                "error": "No seed.json for this fixture — re-run the bootstrap to capture the "
                "corpus snapshot, then score.",
            }
        ), 409

    clusters = ((bootstrap.get("dedup", {}) or {}).get("bullets", {}) or {}).get(
        "clusters", []
    ) or []
    if not clusters:
        return jsonify({"error": "Bootstrap has no bullet clusters to score"}), 400

    # grounding_signals is pure-Python (heavy deps import lazily inside the scorer),
    # so this import always succeeds; a missing `[eval-grounding]` extra surfaces as
    # an ImportError when the scorer runs (handled in the worker below).
    from evals.grounding_signals import run_grounding_signals

    # Score against the corpus this bootstrap was built from: import its seed.json
    # into a throwaway in-memory SQLite (no live-DB writes, no Application anchor on
    # the real DB) and synthesize the same résumé text the pipeline saw. This stays
    # faithful even if the live corpus was edited since the bootstrap ran.
    try:
        from db.build_context import build_context_set_from_db
        from evals.seed_import import seeded_session

        with seeded_session(seed_path) as (seed_session, seed_user):
            ctx, _app, _run = build_context_set_from_db(
                seed_session,
                candidate_username=seed_user,
                jd_text="(grounding backfill)",
                run_id="grounding-backfill",
            )
            corpus_source = (ctx["resume"]["text"] or "").strip()
    except Exception as exc:
        logger.warning("Grounding backfill: could not read corpus from seed for %s: %s", slug, exc)
        return jsonify({"error": "Could not read corpus from seed.json", "detail": str(exc)}), 500
    if not corpus_source:
        return jsonify({"error": "Corpus snapshot is empty — nothing to score against"}), 400

    # Render representatives exactly as build_bootstrap_document does, so the
    # returned nli/minicheck lists stay index-aligned with dedup.bullets.clusters.
    reps_md = "\n".join(f"- {c.get('representative', '')}" for c in clusters)
    ann_path = fixture_dir / "annotations.json"

    def stream(free_slot: Callable[[], None]) -> Iterator[str]:
        """SSE generator: stream grounding-signal scoring progress, then the terminal result/error event."""
        import queue as _queue
        import threading

        events: _queue.Queue[Any] = _queue.Queue()
        sentinel = object()
        result: dict[str, Any] = {}
        cancel_event = threading.Event()

        def worker() -> None:
            """Thread target: run grounding signals over the corpus; stash the result/error and signal done."""
            try:
                result["gs"] = run_grounding_signals(
                    reps_md, [corpus_source], cancel_check=cancel_event.is_set
                )
            except ImportError as exc:
                result["import_error"] = exc
            except Exception as exc:
                result["error"] = exc
            finally:
                free_slot()  # before the sentinel: the slot outlives no work (item 117)
                events.put(sentinel)

        threading.Thread(target=worker, daemon=True).start()
        try:
            yield _sse("start", {"slug": slug, "bullet_clusters": len(clusters)})
            yield _sse(
                "scoring",
                {
                    "message": f"Scoring {len(clusters)} bullet clusters (DeBERTa NLI + MiniCheck, "
                    "~2-4s each)…",
                },
            )

            # Single scorer call (no incremental progress) — poll with a timeout
            # so a client disconnect is noticed within _HEARTBEAT_INTERVAL_S
            # instead of only after the worker finishes.
            while True:
                try:
                    events.get(timeout=_HEARTBEAT_INTERVAL_S)
                except _queue.Empty:
                    yield ": heartbeat\n\n"
                    continue
                break

            if "import_error" in result:
                logger.warning(
                    "Grounding backfill: extras not installed for %s: %s",
                    slug,
                    result["import_error"],
                )
                yield _sse(
                    "error",
                    {
                        "error": "Grounding extras not installed.",
                        "detail": "Install with: pip install -e '.[eval-grounding]' -r evals/requirements-minicheck.txt (see CONTRIBUTING.md).",
                        "http_status": 400,
                    },
                )
                return
            if "error" in result:
                logger.error(
                    "Grounding backfill failed for %s: %s",
                    slug,
                    result["error"],
                    exc_info=result["error"],
                )
                yield _sse(
                    "error",
                    {
                        "error": "Grounding scoring failed.",
                        "detail": str(result["error"]),
                        "http_status": 500,
                    },
                )
                return

            # Scoring takes minutes. If the pin or the bootstrap's content moved meanwhile,
            # writing would overwrite another bootstrap, or vouch for one never annotated.
            if (
                _resolve_bootstrap_pin(fixture_dir) != (bootstrap_path, None)
                or fingerprint(bootstrap_path) != scored_fingerprint
            ):
                yield _sse(
                    "error",
                    {
                        "error": "Stale bootstrap pin",
                        "detail": f"{bootstrap_path.name} changed while it was being scored; "
                        "no scores were written",
                        "http_status": 409,
                    },
                )
                return

            gs = result["gs"]
            bootstrap["grounding_signals"] = gs
            bootstrap_path.write_text(
                json.dumps(bootstrap, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            patched = 0
            if ann_path.exists():
                patched = _patch_annotation_scores(
                    ann_path,
                    gs,
                    old_fingerprint=scored_fingerprint,
                    new_fingerprint=fingerprint(bootstrap_path),
                )
            bullet_count = gs.get("bullet_count", 0)
            logger.info(
                "Grounding backfill wrote %s (%d bullets scored, %d annotations patched)",
                slug,
                bullet_count,
                patched,
            )
            yield _sse(
                "done",
                {
                    "slug": slug,
                    "bullet_count": bullet_count,
                    "mean_entailment": (gs.get("nli_summary", {}) or {}).get(
                        "mean_entailment", 0.0
                    ),
                    "mean_minicheck": (gs.get("minicheck_summary", {}) or {}).get(
                        "mean_score", 0.0
                    ),
                    "annotations_patched": patched,
                },
            )
        except GeneratorExit:
            cancel_event.set()
            logger.warning(
                "Diagnostics run cancelled (client disconnected): "
                "route=annotation_score_grounding slug=%r",
                slug,
            )
            raise

    return _single_flight_sse(stream)


@diagnostics_bp.route("/api/annotation/seed/export", methods=["POST"])
def annotation_seed_export() -> ResponseReturnValue:
    """Export one candidate's corpus to seed.json — deterministic, LLM-free (localhost).

    The no-cost counterpart to the paid bootstrap's seed snapshot: reads the LIVE DB
    via `scripts.export_corpus_seed.export_seed` (read-only, no model calls) and writes
    `<ANNOTATION_ROOT>/<slug>/seed.json` through the shared `_write_seed_json` helper.
    Lets a user capture a corpus seed for the eval runner (`--seed`) / grounding backfill
    without paying for a bootstrap. Fast + synchronous, so a plain JSON response (no SSE).
    Security per CLAUDE.md "Key Patterns — Security": _safe_username() + secure_filename()
    + _within(seed_path, ANNOTATION_ROOT).
    """
    if not _is_localhost_request():
        return jsonify({"error": "localhost only"}), 403
    annotation_root = current_app.config["ANNOTATION_ROOT"]
    data = request.get_json(silent=True) or {}
    safe_user = _safe_username(
        data.get("username", ""), configs_dir=current_app.config["CONFIGS_DIR"]
    )
    if not safe_user:
        return jsonify({"error": "Invalid or unknown user"}), 400
    slug = secure_filename(data.get("slug") or f"{safe_user}-bootstrap")
    if not slug:
        return jsonify({"error": "Invalid fixture slug"}), 400
    fixture_dir = _annotation_fixture_path(slug, annotation_root)
    if fixture_dir is None or not _within(fixture_dir, annotation_root):
        return jsonify({"error": "Invalid fixture slug"}), 400
    seed_path = fixture_dir / "seed.json"
    if not _within(seed_path, annotation_root):
        return jsonify({"error": "Invalid fixture slug"}), 400

    from db.session import get_session, init_db
    from scripts.export_corpus_seed import export_seed

    init_db()
    session = get_session()
    try:
        seed = export_seed(session, candidate_username=safe_user)
    except ValueError as exc:
        # Config exists (passed _safe_username) but no Candidate corpus row yet —
        # same needs-onboarding shape as /api/analyze. Distinct from the 400 above.
        return jsonify(
            {
                "error": "No corpus for this user yet — import a résumé / build the corpus first.",
                "detail": str(exc),
            }
        ), 409
    finally:
        session.close()

    fixture_dir.mkdir(parents=True, exist_ok=True)
    _write_seed_json(fixture_dir, seed)

    n_bullets = sum(len(e["bullets"]) for e in seed["experiences"])
    logger.info(
        "Seed export wrote %s/seed.json (%d experiences, %d bullets)",
        slug,
        len(seed["experiences"]),
        n_bullets,
    )
    return jsonify(
        {
            "ok": True,
            "slug": slug,
            "candidate": safe_user,
            "experiences": len(seed["experiences"]),
            "bullets": n_bullets,
            "summary_items": len(seed["summary_items"]),
            "skills": len(seed["skills"]),
            "path": f"evals/fixtures/real/{slug}/seed.json",
        }
    )


@diagnostics_bp.route("/api/annotation/bootstrap", methods=["POST"])
def annotation_bootstrap_stream() -> ResponseReturnValue:
    """Browser bootstrap wrapper — run the live pipeline over N pasted JDs (SSE).

    Reuses the streaming pattern of /api/analyze/stream and the analyzer
    primitives (via evals.bootstrap.run_pipeline_over_jd_texts — analyze → clarify
    → generate per JD against the LIVE corpus), then the deterministic
    `build_bootstrap_document` dedup, writing bootstrap.json + a seed.json corpus
    snapshot + the pasted JDs under ANNOTATION_ROOT/<slug>/. PAID (Sonnet/Haiku) +
    slow (~70s/JD). With `grounding_signals: true` it also runs the offline grounding
    scorers over the deduped bullets (eval-only models; degrades to an un-scored
    bootstrap + `warning` if the `[eval-grounding]` extras are missing). Progress
    streams as `start` / per-JD `jd_start`/`analyzing`/`clarifying`/`generating`/
    `jd_done` / optional `scoring` / optional `warning` / `done` / `error` events.
    """
    if not _is_localhost_request():
        return jsonify({"error": "localhost only"}), 403
    annotation_root = current_app.config["ANNOTATION_ROOT"]
    data = request.get_json(silent=True) or {}
    username = data.get("username", "")
    safe_user = _safe_username(username, configs_dir=current_app.config["CONFIGS_DIR"])
    if not safe_user:
        return jsonify({"error": "Invalid or unknown user"}), 400

    # Opt-in: run the offline grounding scorers (DeBERTa NLI + MiniCheck-FT5) over
    # the deduped bullet representatives. Eval-only models (~3.2 GB, ~2-4 s/bullet),
    # gated by the same `[eval-grounding]` extras the CLI `--grounding-signals` uses.
    # Missing extras or a runtime scoring failure degrades to an un-scored bootstrap
    # with a warning event — never a 500 (the paid pipeline output is preserved).
    grounding_requested = bool(data.get("grounding_signals"))

    raw_jds = data.get("jds", [])
    jds: list[tuple[str, str]] = []
    for item in raw_jds if isinstance(raw_jds, list) else []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        text = str(item.get("text", "")).strip()
        if name and text:
            jds.append((name, text))
    if not jds:
        return jsonify({"error": "Provide at least one JD as {name, text}"}), 400

    slug = secure_filename(data.get("slug") or f"{safe_user}-bootstrap")
    if not slug:
        return jsonify({"error": "Invalid fixture slug"}), 400
    fixture_dir = annotation_root / slug
    if not _within(fixture_dir, annotation_root):
        return jsonify({"error": "Invalid fixture slug"}), 400

    from evals.bootstrap import (
        DEFAULT_JACCARD,
        build_bootstrap_document,
        run_pipeline_over_jd_texts,
    )
    from scripts.export_corpus_seed import export_seed

    client = _get_client()

    def stream(free_slot: Callable[[], None]) -> Iterator[str]:
        """SSE generator: stream the annotation-bootstrap pipeline's progress, then the terminal event."""
        import queue as _queue
        import threading

        from db.session import get_session, init_db

        events: _queue.Queue[Any] = _queue.Queue()
        sentinel = object()
        result: dict[str, Any] = {}
        cancel_event = threading.Event()

        def worker() -> None:
            """Thread target: run the bootstrap pipeline in a fresh DB session; stash result/error and signal done."""
            try:
                init_db()
                session = get_session()
                try:
                    per_jd, corpus = run_pipeline_over_jd_texts(
                        client,
                        session,
                        safe_user,
                        jds,
                        progress=lambda ev, payload: events.put(("progress", ev, payload)),
                        cancel_check=cancel_event.is_set,
                    )
                    result["per_jd"] = per_jd
                    result["corpus"] = corpus
                    # Snapshot the entire approved corpus to a seed.json (read-only,
                    # LLM-free) while the live session is open. This is the durable
                    # source of truth the downstream eval (`runner.py --seed`) and the
                    # grounding backfill score against — and the file collate's
                    # `--seed` run-command already references. Non-fatal: a snapshot
                    # failure must never discard the (paid) pipeline output.
                    try:
                        result["seed"] = export_seed(session, candidate_username=safe_user)
                    except Exception as exc:
                        logger.warning("Could not export seed.json for %s: %s", safe_user, exc)
                        result["seed"] = None
                finally:
                    session.close()
            except Exception as exc:
                result["error"] = exc
            finally:
                free_slot()  # before the sentinel: the slot outlives no work (item 117)
                events.put(sentinel)

        threading.Thread(target=worker, daemon=True).start()
        try:
            yield _sse("start", {"total": len(jds), "slug": slug, "candidate": safe_user})

            while True:
                try:
                    item = events.get(timeout=_HEARTBEAT_INTERVAL_S)
                except _queue.Empty:
                    yield ": heartbeat\n\n"
                    continue
                if item is sentinel:
                    break
                _, event_kind, payload = item
                yield _sse(event_kind, payload)

            if "error" in result:
                logger.error(
                    "Bootstrap wrapper failed: %s", result["error"], exc_info=result["error"]
                )
                yield _sse(
                    "error",
                    {
                        "error": "Bootstrap pipeline failed.",
                        "detail": str(result["error"]),
                        "http_status": 500,
                    },
                )
                return

            # Optional grounding scorers (eval-only models), resolved AFTER the paid
            # pipeline so a missing dep never wastes the LLM spend. The grounding_signals
            # module is pure-Python (the heavy deps import lazily inside the scorer), so
            # the import here always succeeds; any scorer failure (a missing
            # `[eval-grounding]` extra, a drifted dep, a failed model download) is now
            # absorbed *inside* build_bootstrap_document, which degrades to an un-scored
            # doc rather than raising (window-8.5-findings EV-2) — so the paid pipeline
            # output is never lost and this route never 500s on a grounding hiccup.
            grounding_fn = None
            grounding_note = None
            if grounding_requested:
                from evals.grounding_signals import run_grounding_signals

                grounding_fn = run_grounding_signals
                yield _sse(
                    "scoring",
                    {
                        "message": "Running grounding scorers (DeBERTa NLI + MiniCheck) over "
                        "deduped bullets — this is CPU-bound (~2-4s/bullet)…",
                    },
                )

            # Deterministic collation + write (LLM-free apart from the optional scorers).
            # build_bootstrap_document fails soft on grounding, so this never raises for
            # a scoring failure; we surface a note below from the outcome.
            doc = build_bootstrap_document(
                result["per_jd"],
                username=safe_user,
                seed_path="(browser bootstrap wrapper)",
                threshold=DEFAULT_JACCARD,
                corpus_source=result.get("corpus", ""),
                grounding_fn=grounding_fn,
            )
            if grounding_requested and doc.get("grounding_signals") is None:
                grounding_note = (
                    "Grounding unavailable — bootstrap saved without scores (see the server "
                    "log for detail; if the extras are missing, install with "
                    "pip install -e '.[eval-grounding]' -r evals/requirements-minicheck.txt — see CONTRIBUTING.md)."
                )
            fixture_dir.mkdir(parents=True, exist_ok=True)
            # Item 11: never overwrite a prior run's clusters — every run gets its
            # own versioned file, never destroying one an in-progress
            # annotations.json still points at (see _resolve_bootstrap_path). The
            # bootstrap.json mirror is kept only for backward compatibility with
            # tooling that reads the legacy fixed name; it is disposable.
            payload = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
            new_bootstrap_path = _new_bootstrap_path(fixture_dir)
            new_bootstrap_path.write_text(payload, encoding="utf-8")
            (fixture_dir / "bootstrap.json").write_text(payload, encoding="utf-8")
            # Persist the corpus snapshot so the fixture is runnable by
            # `runner.py --suite real --seed …/seed.json` and so the grounding backfill
            # can score against the exact corpus this bootstrap was built from.
            seed = result.get("seed")
            if seed is not None:
                _write_seed_json(fixture_dir, seed)
            # Persist the pasted JDs so collate can later produce the fixture jd.txt.
            jds_dir = fixture_dir / "jds"
            jds_dir.mkdir(parents=True, exist_ok=True)
            for name, text in jds:
                jd_file = jds_dir / _jd_filename(name)
                if _within(jd_file, annotation_root):
                    jd_file.write_text(text, encoding="utf-8")
            grounded = doc.get("grounding_signals") is not None
            # F-14: a human-readable summary alongside the run stats, so a
            # server-log reader knows which JDs this run covered without
            # opening the bootstrap file — company preferred, title as
            # fallback, "?" only when extract_jd_label found neither.
            jd_label_summary = ", ".join(
                (entry.get("company") or entry.get("title") or "?")
                for entry in doc.get("jd_labels", [])
            )
            logger.info(
                "Bootstrap wrapper wrote %s (%d JDs [%s], %d bullet clusters, grounded=%s)",
                new_bootstrap_path.name,
                doc["jd_count"],
                jd_label_summary,
                doc["dedup"]["bullets"]["cluster_count"],
                grounded,
            )
            if grounding_note:
                yield _sse("warning", {"message": grounding_note})
            yield _sse(
                "done",
                {
                    "slug": slug,
                    "candidate": safe_user,
                    "jd_count": doc["jd_count"],
                    "bullet_clusters": doc["dedup"]["bullets"]["cluster_count"],
                    "skill_clusters": doc["dedup"]["skills"]["cluster_count"],
                    "grounded": grounded,
                    "bootstrap_file": new_bootstrap_path.name,
                    "jd_labels": doc.get("jd_labels", []),
                },
            )
        except GeneratorExit:
            cancel_event.set()
            logger.warning(
                "Diagnostics run cancelled (client disconnected): "
                "route=annotation_bootstrap_stream slug=%s",
                slug,
            )
            raise

    return _single_flight_sse(stream)


@diagnostics_bp.route("/api/eval/run", methods=["POST"])
def eval_run_stream() -> ResponseReturnValue:
    """Run an eval suite from the console (localhost-only, SSE).

    The browser counterpart to `python evals/runner.py …`: drives the extracted
    `evals.runner.run_suite` in a worker thread and streams coarse progress so the
    paid wait reads as alive. Two modes:
      • Quality "Run eval": {suite, subset, grounding_signals} → the committed
        synthetic/anchor fixtures (no corpus seed).
      • Annotate "Run this fixture": {suite:"real", fixture:<slug>, slug:<slug>,
        username:<candidate>} → resolve evals/fixtures/real/<slug>/seed.json and run
        that one fixture against its corpus — the collate `--seed` command, in-browser.

    PAID (Sonnet + Haiku): from about $0.35-0.40 smoke / $0.55-0.60 full (the runner's
    `--estimate`, priced from evals/catalog/costs.json; the console's one table of these bands is
    `window.SARTOR_EVAL_COST` in dashboard.html, pinned by tests/test_dashboard_cost_copy.py);
    the UI shows a cost-band confirm() before POSTing. Streams `start` /
    `fixture_start` / `analyzing` / `clarifying` / `generating` / `rubric_done` /
    `fixture_done` / `done` / `error`. All eager validation (bad suite / unknown
    user / missing seed) returns a JSON 4xx BEFORE the worker spends anything.
    """
    if not _is_localhost_request():
        return jsonify({"error": "localhost only"}), 403
    data = request.get_json(silent=True) or {}

    suite = str(data.get("suite", "synthetic"))
    if suite not in {"synthetic", "real", "all", "anchor", "exploration"}:
        return jsonify({"error": f"Invalid suite: {suite}"}), 400
    subset = "smoke" if str(data.get("subset", "full")) == "smoke" else "full"
    grounding_signals = bool(data.get("grounding_signals"))

    # Optional single-fixture scope (e.g. the collated <slug>). Sanitize with
    # secure_filename: it feeds FIXTURES_DIR/<suite>/<fixture> in run_suite, a
    # traversal-sensitive path join.
    raw_fixture = str(data.get("fixture", "")).strip()
    fixture_name = secure_filename(raw_fixture) if raw_fixture else None

    # Optional corpus-seed mode (the Annotate "Run this fixture" button). The seed
    # lives under ANNOTATION_ROOT/<slug>/seed.json (gitignored, PII-bearing). Resolve
    # + contain it and confirm the candidate user exists, all before any paid call.
    seed_data: dict[str, Any] | None = None
    raw_slug = str(data.get("slug", "")).strip()
    if raw_slug:
        annotation_root = current_app.config["ANNOTATION_ROOT"]
        safe_user = _safe_username(
            str(data.get("username", "")), configs_dir=current_app.config["CONFIGS_DIR"]
        )
        if not safe_user:
            return jsonify({"error": "Invalid or unknown user"}), 400
        fixture_dir = _annotation_fixture_path(raw_slug, annotation_root)
        if fixture_dir is None or not _within(fixture_dir, annotation_root):
            return jsonify({"error": "Invalid fixture slug"}), 400
        seed_path = fixture_dir / "seed.json"
        if not _within(seed_path, annotation_root) or not seed_path.exists():
            return jsonify(
                {
                    "error": "No seed.json for this fixture — re-run the bootstrap to "
                    "capture the corpus snapshot, then run the eval.",
                }
            ), 409
        from evals.seed_import import load_seed

        try:
            seed_data = load_seed(str(seed_path))
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            return jsonify({"error": "Could not load seed.json", "detail": str(exc)}), 400

    from evals.runner import run_suite

    def stream(free_slot: Callable[[], None]) -> Iterator[str]:
        """SSE generator: stream the eval-suite run's progress, then the terminal result/error event."""
        import queue as _queue
        import threading

        events: _queue.Queue[Any] = _queue.Queue()
        sentinel = object()
        result: dict[str, Any] = {}
        cancel_event = threading.Event()

        def worker() -> None:
            """Thread target: run the eval suite; stash the result/error and signal done."""
            try:
                result["res"] = run_suite(
                    suite=suite,
                    subset=subset,
                    fixture_name=fixture_name,
                    seed_data=seed_data,
                    grounding_signals=grounding_signals,
                    progress=lambda ev, payload: events.put(("progress", ev, payload)),
                    cancel_check=cancel_event.is_set,
                )
            except Exception as exc:
                result["error"] = exc
            finally:
                free_slot()  # before the sentinel: the slot outlives no work (item 117)
                events.put(sentinel)

        threading.Thread(target=worker, daemon=True).start()
        try:
            yield _sse(
                "start",
                {
                    "suite": suite,
                    "subset": subset,
                    "fixture": fixture_name,
                    "grounding": grounding_signals,
                    "seeded": seed_data is not None,
                },
            )

            while True:
                try:
                    item = events.get(timeout=_HEARTBEAT_INTERVAL_S)
                except _queue.Empty:
                    yield ": heartbeat\n\n"
                    continue
                if item is sentinel:
                    break
                _, event_kind, payload = item
                yield _sse(event_kind, payload)

            if "error" in result:
                logger.error(
                    "Console eval run failed: %s", result["error"], exc_info=result["error"]
                )
                yield _sse(
                    "error",
                    {
                        "error": "Eval run failed.",
                        "detail": str(result["error"]),
                        "http_status": 500,
                    },
                )
                return

            res = result["res"]
            logger.info(
                "Console eval run %s: %d pass, %d fail → %s",
                "cancelled" if res.cancelled else "complete",
                res.n_pass,
                res.n_fail,
                res.out_path,
            )
            yield _sse(
                "done",
                {
                    "suite": suite,
                    "subset": subset,
                    "out_file": res.out_path.name if res.out_path else None,
                    "n_pass": res.n_pass,
                    "n_fail": res.n_fail,
                    "regressions": len(res.regressions),
                    "exit_code": res.exit_code,
                    "cancelled": res.cancelled,
                },
            )
        except GeneratorExit:
            cancel_event.set()
            logger.warning(
                "Diagnostics run cancelled (client disconnected): "
                "route=eval_run_stream suite=%r subset=%r",
                suite,
                subset,
            )
            raise

    return _single_flight_sse(stream)


@diagnostics_bp.route("/api/tune/run", methods=["POST"])
def tune_run_stream() -> ResponseReturnValue:
    """Run a candidate-vs-baseline prompt A/B from the console (localhost-only, SSE).

    The browser face of the prompt-override tuning loop: drives `run_suite` TWICE in
    one worker — baseline (no overrides) then candidate (the pasted override map) — and
    streams a per-(fixture, rubric) delta computed by the LLM-free `evals.tune` helpers.
    The candidate run self-stamps `prompt_version=candidate:<hash>` via the override
    primitive, so the regression baseline and the dashboard's baseline views leave it out.
    **Promote stays manual** — this route never edits `analyzer.py`; it only surfaces the
    delta + candidate text.

    Input JSON: `prompt_overrides` ({CONSTANT_NAME: candidate_text}, required, one of
    the registered `analyzer._BASE_SYSTEM_PROMPTS` keys) + the same `suite`/`subset`/
    `grounding_signals` (and optional `slug`+`username` seed mode) as `/api/eval/run`.

    PAID (Sonnet + Haiku) — ~2× a single run (the UI confirm() surfaces the band). All
    eager validation (bad suite / empty or unknown override / unknown user / missing
    seed) returns a JSON 4xx BEFORE the worker spends anything — load-bearing because
    the baseline runs first, so a doomed candidate key must be caught here. Streams
    `start` / phased progress (`phase`=baseline|candidate) / `delta` / `error`.
    """
    if not _is_localhost_request():
        return jsonify({"error": "localhost only"}), 403
    data = request.get_json(silent=True) or {}

    suite = str(data.get("suite", "synthetic"))
    if suite not in {"synthetic", "real", "all", "anchor", "exploration"}:
        return jsonify({"error": f"Invalid suite: {suite}"}), 400
    subset = "smoke" if str(data.get("subset", "full")) == "smoke" else "full"
    grounding_signals = bool(data.get("grounding_signals"))

    # Candidate override map: {CONSTANT_NAME: text}. Required + shape-checked here, then
    # the prompt-NAMES validated via analyzer's canonical validator (raises ValueError on
    # an unknown key) — all before any paid call, so a typo never spends the baseline run.
    raw_overrides = data.get("prompt_overrides")
    if not isinstance(raw_overrides, dict) or not raw_overrides:
        return jsonify(
            {"error": "prompt_overrides must be a non-empty object {CONSTANT_NAME: candidate_text}"}
        ), 400
    overrides: dict[str, str] = {}
    for key, value in raw_overrides.items():
        if not isinstance(value, str) or not value.strip():
            return jsonify({"error": f"Candidate text for {key} is empty"}), 400
        overrides[str(key)] = value
    try:
        with prompt_overrides(overrides):
            pass
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    # Optional single-fixture scope (e.g. the collated <slug>). Sanitized like eval/run.
    raw_fixture = str(data.get("fixture", "")).strip()
    fixture_name = secure_filename(raw_fixture) if raw_fixture else None

    # Optional corpus-seed mode — identical contract to /api/eval/run. The seed lives
    # under ANNOTATION_ROOT/<slug>/seed.json (gitignored, PII-bearing); resolve + contain
    # it and confirm the candidate user exists, all before any paid call.
    seed_data: dict[str, Any] | None = None
    raw_slug = str(data.get("slug", "")).strip()
    if raw_slug:
        annotation_root = current_app.config["ANNOTATION_ROOT"]
        safe_user = _safe_username(
            str(data.get("username", "")), configs_dir=current_app.config["CONFIGS_DIR"]
        )
        if not safe_user:
            return jsonify({"error": "Invalid or unknown user"}), 400
        fixture_dir = _annotation_fixture_path(raw_slug, annotation_root)
        if fixture_dir is None or not _within(fixture_dir, annotation_root):
            return jsonify({"error": "Invalid fixture slug"}), 400
        seed_path = fixture_dir / "seed.json"
        if not _within(seed_path, annotation_root) or not seed_path.exists():
            return jsonify(
                {
                    "error": "No seed.json for this fixture — re-run the bootstrap to "
                    "capture the corpus snapshot, then run the A/B.",
                }
            ), 409
        from evals.seed_import import load_seed

        try:
            seed_data = load_seed(str(seed_path))
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            return jsonify({"error": "Could not load seed.json", "detail": str(exc)}), 400

    from evals.runner import EvalRunResult, run_suite
    from evals.tune import build_delta_table, format_delta_table, load_scores

    def stream(free_slot: Callable[[], None]) -> Iterator[str]:
        """SSE generator: stream the baseline-then-candidate tuning run's progress, then the terminal event."""
        import queue as _queue
        import threading
        from dataclasses import asdict

        events: _queue.Queue[Any] = _queue.Queue()
        sentinel = object()
        result: dict[str, Any] = {}
        cancel_event = threading.Event()

        def _run(phase: str, overrides_map: dict[str, str] | None) -> EvalRunResult:
            """Run the suite for one ``phase`` (with optional ``overrides_map``), emitting phase-tagged progress."""
            return run_suite(
                suite=suite,
                subset=subset,
                fixture_name=fixture_name,
                seed_data=seed_data,
                grounding_signals=grounding_signals,
                prompt_overrides_map=overrides_map,
                progress=lambda ev, payload: events.put(
                    ("progress", ev, {**payload, "phase": phase})
                ),
                cancel_check=cancel_event.is_set,
            )

        def worker() -> None:
            """Thread target: run baseline then candidate; stash results/error and signal done."""
            try:
                result["baseline"] = _run("baseline", None)
                # A disconnect during the baseline pass must skip the candidate
                # pass entirely — otherwise it starts a second full paid run the
                # client already gave up on.
                if not cancel_event.is_set():
                    result["candidate"] = _run("candidate", overrides)
            except Exception as exc:
                result["error"] = exc
            finally:
                free_slot()  # before the sentinel: the slot outlives no work (item 117)
                events.put(sentinel)

        threading.Thread(target=worker, daemon=True).start()
        try:
            yield _sse(
                "start",
                {
                    "mode": "tune",
                    "runs": 2,
                    "suite": suite,
                    "subset": subset,
                    "fixture": fixture_name,
                    "grounding": grounding_signals,
                    "seeded": seed_data is not None,
                    "overrides": sorted(overrides),
                },
            )

            while True:
                try:
                    item = events.get(timeout=_HEARTBEAT_INTERVAL_S)
                except _queue.Empty:
                    yield ": heartbeat\n\n"
                    continue
                if item is sentinel:
                    break
                _, event_kind, payload = item
                yield _sse(event_kind, payload)

            if "error" in result:
                logger.error(
                    "Console tune A/B failed: %s", result["error"], exc_info=result["error"]
                )
                yield _sse(
                    "error",
                    {
                        "error": "Tune A/B failed.",
                        "detail": str(result["error"]),
                        "http_status": 500,
                    },
                )
                return

            base = result["baseline"]
            cand = result["candidate"]
            if base.out_path is None or cand.out_path is None:
                yield _sse("error", {"error": "No fixtures matched — nothing to compare."})
                return

            rows = build_delta_table(load_scores(base.out_path), load_scores(cand.out_path))
            logger.info(
                "Console tune A/B complete: baseline %d/%d, candidate %d/%d (%s) → %d row(s)",
                base.n_pass,
                base.n_fail,
                cand.n_pass,
                cand.n_fail,
                cand.candidate_version,
                len(rows),
            )
            yield _sse(
                "delta",
                {
                    "table": format_delta_table(rows),
                    "rows": [asdict(r) for r in rows],
                    "candidate_version": cand.candidate_version,
                    "baseline_file": base.out_path.name,
                    "candidate_file": cand.out_path.name,
                    "regressed": sum(1 for r in rows if r.regressed),
                    "baseline": {"n_pass": base.n_pass, "n_fail": base.n_fail},
                    "candidate": {"n_pass": cand.n_pass, "n_fail": cand.n_fail},
                },
            )
        except GeneratorExit:
            cancel_event.set()
            logger.warning(
                "Diagnostics run cancelled (client disconnected): "
                "route=tune_run_stream suite=%r subset=%r",
                suite,
                subset,
            )
            raise

    return _single_flight_sse(stream)
