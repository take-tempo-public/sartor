"""Build a JSON Resume v1.0 document directly from the candidate's corpus.

Assembles from Candidate + Experience + Bullet + SummaryItem rows,
applying composition_overrides if a context file is in scope.

Why this exists
---------------
β.2–β.4 introduced JSON Resume as the canonical intermediate format
and wired the live preview to read it from a `resume_*.jsonresume.json`
sidecar written by `generator.generate_resume()`. That coupling meant
the preview only existed AFTER a user had run /api/generate at least
once, and it reflected whatever was last GENERATED rather than the
candidate's current curation state.

This module breaks that coupling. It reads the DB directly and emits
a JSON Resume document that reflects the candidate's live state:

  - The chosen SummaryItem variant (pin > recommendation > first active
    > Candidate.profile_text)
  - Active bullets per experience, respecting composition_overrides
    (pin/exclude/added) when a context_path is provided
  - All structured Candidate identity fields (no markdown parsing →
    no smushed name/subtitle/contact triad in the header)

Used by:
  - /api/applications/<id>/preview for in-app live preview
    (corpus-direct, no sidecar)
  - /api/users/<u>/preview for "show me what my résumé looks like with
    this template" BEFORE the user starts an application
  - /api/applications/<id>/preview-pdf for the PDF render path

The output validates against the standard JSON Resume v1.0 schema.
Our corpus-only fields (chosen variant id, summary source, etc.) live
under `meta.sartor.*` so themes that don't know about sartor.
extensions just ignore them.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from db.models import Experience


def build_json_resume_from_corpus(
    session: Session,
    candidate_id: int,
    *,
    application_id: int | None = None,
    context_path: str | Path | None = None,
    context_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a JSON Resume v1.0 dict assembled from the candidate's corpus.

    Applies composition_overrides (read from `context_path`) when supplied.
    SQLAlchemy session is the caller's responsibility — we don't open or close it.

    Args:
        session: An open SQLAlchemy session.
        candidate_id: The Candidate.id to render.
        application_id: Optional — written into meta.sartor.application_id
            so the rendered HTML knows which application it belongs to.
            Has no effect on resolution; that's `context_path`'s job.
        context_path: Optional path to a context_*.json file on disk
            (typically `output/{username}/context_*.json`). When present,
            composition_overrides (pinned / excluded / added / pinned_summary_id)
            and llm_summary_recommendation / llm_recommendations are read
            from it and applied. When absent, the function falls back to
            "all active bullets" and "first-active summary variant".
        context_data: Optional already-loaded context dict. When provided it is
            used instead of reading `context_path` off disk — the freeze path
            passes the in-memory context so it sees overrides not yet written
            back to the file.

    The output has the structure JSON Resume themes expect:
      {
        "$schema":      "...",
        "basics":       {name, label, email, phone, url, summary, profiles},
        "work":         [...],
        "skills":       [...],
        "education":    [...],  # fix/output-identity-and-dates: _collect_education
        "certificates": [...],  # fix/output-identity-and-dates: _collect_certificates
        "projects":     [],     # not modeled in the DB yet (v1.1+)
        "meta":         {"sartor": {...}, "language": "en-US"},
      }
    """
    from db.models import Candidate, Experience
    from json_resume import SCHEMA_URI

    candidate = session.query(Candidate).filter_by(id=candidate_id).first()
    if candidate is None:
        # Empty document so themes don't crash on missing keys
        return _empty_document()

    # `context_data` (an already-loaded context dict) short-circuits the disk
    # read — used by the freeze path so it sees in-memory overrides not yet
    # written back to the file. Absent → read from context_path as before.
    ctx = context_data if context_data is not None else _read_context_file(context_path)

    # ---- Resolve the chosen summary text ----
    # Generation-experience re-architecture: a Compose-drafted/edited summary
    # (composition_overrides.summary_text) is the highest-priority source — it is
    # the reviewed, frozen 2-sentence positioning paragraph. Absent → the legacy
    # variant chain (pin > recommendation > first-active > profile_text).
    pinned_summary_id, recommended_summary_id = _read_summary_choices(ctx)
    drafted_summary_text, drafted_summary_edited = _read_summary_text_override(ctx)
    if drafted_summary_text:
        chosen_summary_text = drafted_summary_text
        summary_source = "edited" if drafted_summary_edited else "drafted"
    else:
        chosen_summary_text, summary_source = _resolve_chosen_summary_text(
            session,
            candidate.id,
            pinned_id=pinned_summary_id,
            recommended_id=recommended_summary_id,
            fallback_text=candidate.profile_text or "",
        )

    # ---- Read bullet pin/exclude/added overrides ----
    pin_bullets, ex_bullets, add_bullets = _read_bullet_overrides(ctx)
    rec_by_exp = _read_recommendations_by_experience(ctx)
    # Generation-experience re-architecture: explicit per-role bullet order
    # (composition_overrides.bullet_order) + accepted gap-fill bullet ids
    # (composition_overrides.accepted_generated_bullet_ids). Both empty on the
    # default path → output byte-identical.
    bullet_order = _read_bullet_order_choices(ctx)
    accepted_generated_ids = _read_accepted_generated_bullet_ids(ctx)
    # feat/compose-add-title — per-experience title pin (experience_id → title_id)
    title_choices = _read_title_choices(ctx)
    # B.4 (Sprint 6.6) — per-role intro opt-in toggle + per-role picks
    # (experience_id → ExperienceSummaryItem id). Opt-in: a role's work[].summary
    # is emitted ONLY when the toggle is on AND the role has an explicit pick.
    use_experience_summaries, chosen_experience_summary_ids = _read_experience_summary_choices(ctx)
    # A3 close-out — pending-leak guard: ExperienceSummaryItem ids KEPT (and thus
    # explicitly accepted) for THIS application via /experience-summary-decide.
    # Mirrors accepted_generated_ids for Bullets; see
    # _resolve_chosen_experience_summary_text below.
    accepted_experience_summary_ids = _read_accepted_experience_summary_ids(ctx)
    # B.5 (Sprint 6.6) — per-JD skill curation: recommend_skills ordering +
    # pin/drop/reorder overrides. Pending/retired skills are excluded by
    # _collect_skills; with no recommendation + no overrides this is every
    # active, approved skill in display order.
    skill_pinned, skill_excluded, skill_order = _read_skill_overrides(ctx)
    skill_rec_ids = _read_skill_recommendations(ctx)

    # ---- Assemble basics ----
    basics: dict[str, Any] = {}
    if candidate.name:
        basics["name"] = candidate.name
    # No first-class candidate-label in the schema yet; the SummaryItem
    # label could fill in but is per-variant. v1.1+ may add a separate
    # Candidate.label column. For now, leave label empty.
    if candidate.email:
        basics["email"] = candidate.email
    if candidate.phone:
        basics["phone"] = candidate.phone
    if chosen_summary_text:
        basics["summary"] = chosen_summary_text

    profiles: list[dict[str, str]] = []
    if candidate.linkedin_url:
        profiles.append(
            {
                "network": "LinkedIn",
                "url": candidate.linkedin_url,
                "username": _username_from_linkedin(candidate.linkedin_url),
            }
        )
    if candidate.website_url:
        # Website goes on basics.url per JSON Resume convention
        basics["url"] = candidate.website_url
    if profiles:
        basics["profiles"] = profiles

    # ---- Assemble work[] ----
    # Soft-retired roles (is_active=0) never render. The filter belongs on THIS
    # query rather than inside the loop below: `work[]` and `work_provenance` are
    # built in lockstep from it, so filtering the source keeps them order-aligned
    # by construction — a second, separate filter is exactly how provenance would
    # silently drift out of alignment with the entries it describes.
    experiences = (
        session.query(Experience)
        .filter_by(candidate_id=candidate.id, is_active=1)
        .order_by(Experience.start_date.desc(), Experience.id.desc())
        .all()
    )
    work: list[dict[str, Any]] = []
    # Order-aligned provenance for the frozen composition (meta.sartor): for each
    # emitted work[] entry, the ids behind its resolved text.
    work_provenance: list[dict[str, Any]] = []
    for exp in experiences:
        entry: dict[str, Any] = {}
        if exp.company:
            entry["name"] = exp.company
        if exp.location:
            entry["location"] = exp.location
        # feat/compose-add-title — the user's per-JD pin wins (when still
        # eligible); otherwise official preferred, then first eligible.
        pinned_title_id = title_choices.get(exp.id)
        title_text = (
            _pinned_title_text(exp, pinned_title_id)
            or _official_title_text(exp)
            or _first_title_text(exp)
        )
        title_id = _resolve_title_id(exp, pinned_title_id)
        if title_text:
            entry["position"] = title_text
        if exp.start_date:
            entry["startDate"] = exp.start_date
        if exp.end_date:
            entry["endDate"] = exp.end_date
        # B.4 — opt-in per-role intro. Emit work[].summary ONLY when the user
        # turned on the "Add role intros" toggle AND chose a variant for THIS
        # role. No auto-fallback to the legacy exp.summary — it lives on as a
        # backfilled ExperienceSummaryItem variant, surfaced only when chosen.
        role_intro_id: int | None = None
        if use_experience_summaries:
            role_intro = _resolve_chosen_experience_summary_text(
                session,
                exp.id,
                chosen_experience_summary_ids.get(exp.id),
                accepted_experience_summary_ids,
            )
            if role_intro:
                entry["summary"] = role_intro
                role_intro_id = chosen_experience_summary_ids.get(exp.id)

        # Highlights: active bullets, with pin/exclude/added + accepted-generated
        # (gap-fill) applied. If a context file with llm_recommendations exists
        # for this experience, restrict to the effective set:
        #     (recommended ∪ added ∪ pinned ∪ accepted_generated) − excluded
        # Otherwise show all active bullets minus the excluded ones. Ordered by
        # the user's explicit composition_overrides.bullet_order when present
        # (listed ids first, then the rest by display_order) so the frozen doc
        # matches generate's ordering (analyzer._stable_user_prefix); absent →
        # display_order, byte-identical to the pre-reorder default.
        rec_ids = rec_by_exp.get(exp.id)
        order = bullet_order.get(exp.id)
        # Pending-leak guard (Phase 3): an accepted gap-fill bullet is is_active=1
        # AND is_pending_review=1. It must render in THIS application (its id is in
        # accepted_generated_ids) but must NOT leak into other apps' default
        # all-active render. Mirrors the skills guard in _collect_skills
        # (is_pending_review=0). Non-pending active bullets are unaffected, so the
        # default (no gap-fill) render stays byte-identical.
        active_bullets = [
            b
            for b in exp.bullets
            if b.is_active and (not b.is_pending_review or b.id in accepted_generated_ids)
        ]
        if order:
            rank = {bid: i for i, bid in enumerate(order)}
            active_bullets.sort(
                key=lambda b: (rank.get(b.id, len(rank)), b.display_order or 0, b.id)
            )
        else:
            active_bullets.sort(key=lambda b: (b.display_order or 0, b.id))
        highlights: list[str] = []
        highlight_ids: list[int] = []
        for b in active_bullets:
            if b.id in ex_bullets:
                continue
            include = (
                rec_ids is None  # no recommendations → all-active path
                or b.id in rec_ids
                or b.id in pin_bullets
                or b.id in add_bullets
                or b.id in accepted_generated_ids
            )
            if include and b.text:
                highlights.append(b.text)
                highlight_ids.append(b.id)
        if highlights:
            entry["highlights"] = highlights

        # Only emit experience if there's something meaningful in it.
        if entry.get("name") or entry.get("position") or highlights:
            work.append(entry)
            work_provenance.append(
                {
                    "experience_id": exp.id,
                    "title_id": title_id,
                    "role_intro_id": role_intro_id,
                    "highlight_ids": highlight_ids,
                }
            )

    # ---- Assemble skills[] ----
    skills, skill_ids = _collect_skills(
        session,
        candidate.id,
        pinned=skill_pinned,
        excluded=skill_excluded,
        skill_order=skill_order,
        rec_ids=skill_rec_ids,
    )

    # ---- Assemble education[] / certificates[] (F-04 preview-parity gap-close) ----
    education = _collect_education(session, candidate.id)
    certificates = _collect_certificates(session, candidate.id)

    # ---- Final document ----
    doc: dict[str, Any] = {
        "$schema": SCHEMA_URI,
        "basics": basics,
        "work": work,
        "education": education,
        "skills": skills,
        "certificates": certificates,
        "projects": [],
        "meta": {
            "sartor": {
                "version": "1.0",
                "candidate_id": candidate.id,
                "application_id": application_id,
                "chosen_summary_id": (
                    pinned_summary_id if pinned_summary_id is not None else recommended_summary_id
                ),
                "summary_source": summary_source,
                # B.4 — per-role intro opt-in state + the picks that were applied.
                "use_experience_summaries": use_experience_summaries,
                "chosen_experience_summary_ids": {
                    str(eid): iid for eid, iid in chosen_experience_summary_ids.items()
                }
                if use_experience_summaries
                else {},
                "bullet_overrides_active": bool(
                    pin_bullets or ex_bullets or add_bullets or accepted_generated_ids
                ),
                # B.5 — whether per-JD skill curation was applied + the
                # recommend_skills ordering it was seeded from.
                "skill_curation_active": bool(
                    skill_rec_ids is not None or skill_pinned or skill_excluded or skill_order
                ),
                "recommended_skill_ids": skill_rec_ids or [],
                # Generation-experience re-architecture — order-aligned provenance
                # for the frozen composition contract: which ids produced each
                # resolved text. Consumed by deterministic assemble + D6 corpus
                # enrichment; ignored by JSON Resume themes.
                "work_provenance": work_provenance,
                "skill_ids": skill_ids,
                "accepted_generated_bullet_ids": sorted(accepted_generated_ids),
                # A3 close-out — pending-leak guard provenance: ExperienceSummaryItem
                # ids KEPT for THIS application (mirrors accepted_generated_bullet_ids).
                "accepted_experience_summary_ids": sorted(accepted_experience_summary_ids),
            },
            "language": "en-US",
        },
    }
    from json_resume import scrub_ats_unsafe

    # Fix/output-identity-and-dates: the ATS char scrub's other finalization
    # choke point (generator.generate_resume() is the LLM-markdown one). This
    # single call covers freeze + live preview + frozen download, since every
    # one of them is built by this function.
    return scrub_ats_unsafe(doc)


def freeze_approved_composition(
    session: Session,
    candidate_id: int,
    *,
    application_id: int | None = None,
    context_path: str | Path | None = None,
    context_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return the FROZEN approved-composition document for an application.

    Generation-experience re-architecture: the single content contract. It IS the
    resolved JSON-Resume document build_json_resume_from_corpus already produces
    (resolved bullet / summary / skills text in final order + a meta.sartor
    provenance block) — captured as a value snapshot so a later edit to a corpus
    row can't retroactively change an approved application, and so every
    downstream surface (template preview, deterministic assemble, preview,
    download) renders THIS without re-resolving. Written by the Compose "Save and
    continue" (freeze) path into context["approved_composition"].

    Thin, deterministic wrapper: stamps `meta.sartor.frozen = True` so consumers
    can distinguish a frozen snapshot from a live corpus-direct render. Pure (no
    time / randomness) — the enclosing context file already carries the timestamp.

    Also stamps `meta.sartor.inputs_digest` (fix/frozen-composition-staleness): the
    digest of the context inputs this snapshot was resolved from, so
    `hardening.composition_is_stale` can tell when a later Compose edit has moved
    them. The context is read once here and handed down, so the builder and the
    digest see the same dict.
    """
    from hardening import composition_inputs_digest

    ctx = context_data if context_data is not None else _read_context_file(context_path)
    doc = build_json_resume_from_corpus(
        session,
        candidate_id,
        application_id=application_id,
        context_data=ctx,
    )
    meta = doc.setdefault("meta", {})
    if not isinstance(meta, dict):  # defensive; build_* always emits a dict
        meta = {}
        doc["meta"] = meta
    sartor_meta = meta.setdefault("sartor", {})
    if isinstance(sartor_meta, dict):
        sartor_meta["frozen"] = True
        sartor_meta["inputs_digest"] = composition_inputs_digest(ctx)
    return doc


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------


def _empty_document() -> dict[str, Any]:
    """Return an empty JSON Resume document skeleton (``$schema`` plus empty top-level sections)."""
    from json_resume import SCHEMA_URI

    return {
        "$schema": SCHEMA_URI,
        "basics": {},
        "work": [],
        "education": [],
        "skills": [],
        "certificates": [],
        "projects": [],
        "meta": {"sartor": {"version": "1.0"}, "language": "en-US"},
    }


def _read_context_file(context_path: str | Path | None) -> dict[str, Any]:
    """Load a context_*.json file off disk.

    Returns {} on any failure (missing path, bad JSON, IO error) — callers
    fall through to the "no overrides" path.
    """
    if not context_path:
        return {}
    cp = Path(context_path)
    if not cp.exists():
        return {}
    try:
        data = json.loads(cp.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def _read_summary_choices(ctx: dict[str, Any]) -> tuple[int | None, int | None]:
    """Return (pinned_summary_id, recommended_summary_id) from a loaded context dict.

    Either or both can be None.
    """
    overrides = ctx.get("composition_overrides") or {}
    rec_block = ctx.get("llm_summary_recommendation") or {}
    rec = rec_block.get("recommendation") if isinstance(rec_block, dict) else None

    def _coerce(val: str | int | float | None) -> int | None:
        """Coerce ``val`` to ``int``, or ``None`` if it is None or non-numeric."""
        try:
            return int(val) if val is not None else None
        except (TypeError, ValueError):
            return None

    pinned = _coerce(
        overrides.get("pinned_summary_id") if isinstance(overrides, dict) else None,
    )
    recommended = _coerce(
        rec.get("summary_item_id") if isinstance(rec, dict) else None,
    )
    return pinned, recommended


def _read_title_choices(ctx: dict[str, Any]) -> dict[int, int]:
    """Return {experience_id: pinned_title_id} from the context dict (feat/compose-add-title).

    Reads `composition_overrides.pinned_title_ids`. Empty when absent/invalid;
    keys and ids coerced to int (JSON persists keys as strings).
    """
    overrides = ctx.get("composition_overrides") or {}
    raw = overrides.get("pinned_title_ids") if isinstance(overrides, dict) else None
    out: dict[int, int] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            try:
                out[int(k)] = int(v)
            except (TypeError, ValueError):
                continue
    return out


def _resolve_chosen_summary_text(
    session: Session,
    candidate_id: int,
    *,
    pinned_id: int | None,
    recommended_id: int | None,
    fallback_text: str,
) -> tuple[str, str]:
    """Walk the priority chain (pin > recommendation > first-active > fallback).

    Returns (text, source) where source is one of
    "pinned" | "recommended" | "first_active" | "candidate_default" | "none".
    """
    from db.models import SummaryItem

    def _lookup(sid: int | None) -> str | None:
        """Return the active ``SummaryItem`` text for ``sid`` (scoped to this candidate), or ``None``."""
        if sid is None:
            return None
        row = (
            session.query(SummaryItem)
            .filter_by(id=sid, candidate_id=candidate_id, is_active=1)
            .first()
        )
        if row and (row.text or "").strip():
            return row.text
        return None

    text = _lookup(pinned_id)
    if text:
        return text, "pinned"
    text = _lookup(recommended_id)
    if text:
        return text, "recommended"

    # No application-scoped choice — fall back to the candidate's first
    # active variant if any, then to the legacy profile_text. Order:
    # display_order, then id.
    first_variant = (
        session.query(SummaryItem)
        .filter_by(candidate_id=candidate_id, is_active=1)
        .order_by(SummaryItem.display_order, SummaryItem.id)
        .first()
    )
    if first_variant and (first_variant.text or "").strip():
        return first_variant.text, "first_active"
    fallback = fallback_text.strip()
    if fallback:
        return fallback, "candidate_default"
    return "", "none"


def _read_experience_summary_choices(ctx: dict[str, Any]) -> tuple[bool, dict[int, int]]:
    """Return (use_experience_summaries, {experience_id: item_id}) from the context dict (B.4).

    Reads `composition_overrides`. The toggle gates whether the per-role picks
    are applied; keys/ids are coerced to int (JSON persists keys as strings).
    Absent / invalid → (False, {}).
    """
    overrides = ctx.get("composition_overrides") or {}
    if not isinstance(overrides, dict):
        return False, {}
    use_flag = bool(overrides.get("use_experience_summaries"))
    raw = overrides.get("chosen_experience_summary_ids") or {}
    out: dict[int, int] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            try:
                out[int(k)] = int(v)
            except (TypeError, ValueError):
                continue
    return use_flag, out


def _resolve_chosen_experience_summary_text(
    session: Session,
    experience_id: int,
    item_id: int | None,
    accepted_experience_summary_ids: set[int] | None = None,
) -> str:
    """Return the chosen ExperienceSummaryItem's text for a role, or "" (B.4).

    Returns "" when none is chosen / the variant is missing / inactive / belongs
    to a different role. OPT-IN: NO fallback to the legacy Experience.summary (it
    lives on as a backfilled variant, surfaced only when explicitly chosen).

    Pending-leak guard (blast-radius D5 close-out, mirrors the Bullet guard a few
    lines above in `build_json_resume_from_corpus`): a kept-but-unreviewed
    (`is_pending_review=1`) variant renders ONLY when its id is in
    `accepted_experience_summary_ids` — the set of ids KEPT for THIS application
    via `/experience-summary-decide` (`composition_overrides.
    accepted_experience_summary_ids`). Without this, a role intro drafted and
    kept for application A would render for application B too, since both share
    the same candidate-scoped `ExperienceSummaryItem` row and B's picker/render
    path previously filtered on `is_active` alone.
    """
    if item_id is None:
        return ""
    from db.models import ExperienceSummaryItem

    accepted = accepted_experience_summary_ids or set()
    row = (
        session.query(ExperienceSummaryItem)
        .filter_by(id=item_id, experience_id=experience_id, is_active=1)
        .first()
    )
    if row is None:
        return ""
    if row.is_pending_review and row.id not in accepted:
        return ""
    if (row.text or "").strip():
        return row.text
    return ""


def _read_bullet_overrides(
    ctx: dict[str, Any],
) -> tuple[set[int], set[int], set[int]]:
    """Return (pinned, excluded, added) bullet-id sets from composition_overrides.

    Empty sets when absent.
    """
    ov = ctx.get("composition_overrides") or {}
    if not isinstance(ov, dict):
        return set(), set(), set()
    return (
        {int(x) for x in (ov.get("pinned") or [])},
        {int(x) for x in (ov.get("excluded") or [])},
        {int(x) for x in (ov.get("added") or [])},
    )


def _read_bullet_order_choices(ctx: dict[str, Any]) -> dict[int, list[int]]:
    """Return {experience_id: [bullet_id, ...]} explicit order from composition_overrides.bullet_order.

    Empty when absent/invalid; keys and ids coerced to int (JSON persists keys as
    strings). Mirrors analyzer._stable_user_prefix so the corpus-direct render and
    generate agree on per-role bullet order.
    """
    ov = ctx.get("composition_overrides") or {}
    raw = ov.get("bullet_order") if isinstance(ov, dict) else None
    out: dict[int, list[int]] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            try:
                out[int(k)] = [int(x) for x in (v or [])]
            except (TypeError, ValueError):
                continue
    return out


def _read_summary_text_override(ctx: dict[str, Any]) -> tuple[str, bool]:
    """Return (summary_text, summary_text_edited) from composition_overrides.

    The Compose-drafted/edited 2-sentence positioning summary. ("", False) when
    absent/blank so the caller falls through to the SummaryItem variant chain.
    """
    ov = ctx.get("composition_overrides") or {}
    if not isinstance(ov, dict):
        return "", False
    text = ov.get("summary_text")
    if not isinstance(text, str) or not text.strip():
        return "", False
    return text.strip(), bool(ov.get("summary_text_edited"))


def _read_accepted_generated_bullet_ids(ctx: dict[str, Any]) -> set[int]:
    """Return the set of ACCEPTED gap-fill bullet ids from composition_overrides.

    Empty when absent. These are Bullet rows (source='llm_proposed:<hash>') the
    user accepted at Compose; the resolver folds them into the per-role effective
    set like corpus bullets.
    """
    ov = ctx.get("composition_overrides") or {}
    if not isinstance(ov, dict):
        return set()
    out: set[int] = set()
    for x in ov.get("accepted_generated_bullet_ids") or []:
        try:
            out.add(int(x))
        except (TypeError, ValueError):
            continue
    return out


def _read_accepted_experience_summary_ids(ctx: dict[str, Any]) -> set[int]:
    """Return the set of KEPT (accepted) ExperienceSummaryItem ids from composition_overrides.

    Empty when absent. These are `ExperienceSummaryItem` rows the user KEPT at
    Compose via `/experience-summary-decide` (source='llm_proposed',
    is_pending_review=1) — the pending-leak guard's per-application acceptance
    ledger, mirroring `_read_accepted_generated_bullet_ids` for Bullets. Written
    directly by the KEEP route (not resent by the client on every composition
    save, unlike the Bullet equivalent) — see
    `blueprints/applications.py:experience_summary_decide` and the composition
    save route's carry-forward of this key.
    """
    ov = ctx.get("composition_overrides") or {}
    if not isinstance(ov, dict):
        return set()
    out: set[int] = set()
    for x in ov.get("accepted_experience_summary_ids") or []:
        try:
            out.add(int(x))
        except (TypeError, ValueError):
            continue
    return out


def _read_recommendations_by_experience(
    ctx: dict[str, Any],
) -> dict[int, set[int]]:
    """Return {experience_id: {bullet_ids}} from ctx["llm_recommendations"].

    Empty when no recommendations exist (caller falls back to all-active).
    """
    rec_map = ctx.get("llm_recommendations") or {}
    if not isinstance(rec_map, dict):
        return {}
    out: dict[int, set[int]] = {}
    for k, v in rec_map.items():
        try:
            eid = int(k)
        except (TypeError, ValueError):
            continue
        if not isinstance(v, dict):
            continue
        out[eid] = {int(b) for b in (v.get("bullet_ids") or [])}
    return out


def _official_title_text(exp: Experience) -> str | None:
    """Return this experience's official title text, or ``None`` if it has none."""
    for t in exp.titles or []:
        if t.is_official:
            return t.title
    return None


def _first_title_text(exp: Experience) -> str | None:
    """Return this experience's first non-empty title text, or ``None``."""
    for t in exp.titles or []:
        if t.title:
            return t.title
    return None


def _pinned_title_text(exp: Experience, pinned_id: int | None) -> str | None:
    """Return the user's per-JD title pick for this experience (feat/compose-add-title).

    Only returned when the pick is still an eligible (is_official OR
    truthful_enough_to_use) title of this experience. Returns None when unset /
    stale / ineligible so the caller falls through to the official-or-first
    default (non-pinned output unchanged).
    """
    if pinned_id is None:
        return None
    for t in exp.titles or []:
        if t.id == pinned_id and (t.is_official or t.truthful_enough_to_use):
            return t.title
    return None


def _resolve_title_id(exp: Experience, pinned_id: int | None) -> int | None:
    """Return the ExperienceTitle id whose text the resolver emits (pin > official > first).

    Mirrors _pinned_title_text / _official_title_text / _first_title_text so the
    frozen composition's provenance title_id names the SAME title the resolved
    `position` came from. None when the experience has no usable title.
    """
    if pinned_id is not None:
        for t in exp.titles or []:
            if t.id == pinned_id and (t.is_official or t.truthful_enough_to_use):
                return t.id
    for t in exp.titles or []:
        if t.is_official:
            return t.id
    for t in exp.titles or []:
        if t.title:
            return t.id
    return None


def _read_skill_overrides(
    ctx: dict[str, Any],
) -> tuple[set[int], set[int], list[int]]:
    """Return (pinned, excluded, skill_order) skill-id curation from composition_overrides (B.5).

    Empty sets / list when absent.
    """
    ov = ctx.get("composition_overrides") or {}
    if not isinstance(ov, dict):
        return set(), set(), []

    def _id_set(key: str) -> set[int]:
        """Coerce the int-like values under ``key`` in the overrides into a ``set[int]`` (skipping non-numeric)."""
        out: set[int] = set()
        for x in ov.get(key) or []:
            try:
                out.add(int(x))
            except (TypeError, ValueError):
                continue
        return out

    order: list[int] = []
    for x in ov.get("skill_order") or []:
        try:
            order.append(int(x))
        except (TypeError, ValueError):
            continue
    return _id_set("pinned_skill_ids"), _id_set("excluded_skill_ids"), order


def _read_skill_recommendations(ctx: dict[str, Any]) -> list[int] | None:
    """Return ordered recommended skill ids from ctx["llm_skill_recommendations"] (B.5).

    Reads .recommendation.skill_ids. None when no recommendation has been run
    (caller falls back to all active+approved skills); an empty recommendation
    also maps to None so a degenerate run never blanks the skills section.
    """
    block = ctx.get("llm_skill_recommendations")
    if not isinstance(block, dict):
        return None
    rec = block.get("recommendation")
    if not isinstance(rec, dict):
        return None
    raw = rec.get("skill_ids")
    if not isinstance(raw, list):
        return None
    out: list[int] = []
    for x in raw:
        try:
            out.append(int(x))
        except (TypeError, ValueError):
            continue
    return out or None


def resolve_skill_selection(
    *,
    all_active_ids: list[int],
    rec_ids: list[int] | None,
    pinned: set[int],
    excluded: set[int],
    skill_order: list[int],
) -> list[int]:
    """B.5 — the effective ordered skill-id list for one application.

    Pure curation logic shared by the preview (_collect_skills) and the
    generate prompt (app._apply_recommended_skills) so both agree exactly.

    - No recommendation (rec_ids is None): start from all active+approved
      skills in display order.
    - With a recommendation: start from the recommended ids (in their order),
      then append any pinned id not already present (display order).

    Then drop excluded ids, and apply the user's explicit skill_order as a
    stable ranking (listed ids first, in that order; the rest keep their
    relative order). Mirrors the bullet reorder in analyzer._stable_user_prefix.
    """
    universe = set(all_active_ids)
    if rec_ids is None:
        base = list(all_active_ids)
    else:
        base = [sid for sid in rec_ids if sid in universe]
        seen = set(base)
        for sid in all_active_ids:
            if sid in pinned and sid in universe and sid not in seen:
                base.append(sid)
                seen.add(sid)
    base = [sid for sid in base if sid not in excluded]
    if skill_order:
        rank = {sid: i for i, sid in enumerate(skill_order)}
        base = sorted(base, key=lambda s: rank.get(s, len(rank)))
    return base


def _collect_skills(
    session: Session,
    candidate_id: int,
    *,
    pinned: set[int] | None = None,
    excluded: set[int] | None = None,
    skill_order: list[int] | tuple[int, ...] | None = None,
    rec_ids: list[int] | None = None,
) -> tuple[list[dict[str, Any]], list[int]]:
    """Return (JSON Resume skills[], ordered skill ids) for the candidate, curated for this application (B.5).

    The universe is the candidate's active, approved Skill rows in
    display_order; pending (is_pending_review=1) and retired (is_active=0)
    skills never appear. recommend_skills ordering + pin/drop/reorder overrides
    are applied via resolve_skill_selection. With no recommendation and no
    overrides this is simply every active, approved skill in display order. The
    second element is the same ids in the same order (provenance for the frozen
    composition's meta.sartor.skill_ids).
    """
    from db.models import Skill

    rows = (
        session.query(Skill)
        .filter_by(candidate_id=candidate_id, is_active=1, is_pending_review=0)
        .order_by(Skill.display_order, Skill.id)
        .all()
    )
    name_by_id = {r.id: r.name for r in rows if (r.name or "").strip()}
    all_active_ids = [r.id for r in rows if r.id in name_by_id]
    ordered = resolve_skill_selection(
        all_active_ids=all_active_ids,
        rec_ids=rec_ids,
        pinned=set(pinned or ()),
        excluded=set(excluded or ()),
        skill_order=list(skill_order or ()),
    )
    valid_ids = [sid for sid in ordered if sid in name_by_id]
    return [{"name": name_by_id[sid]} for sid in valid_ids], valid_ids


def _collect_education(session: Session, candidate_id: int) -> list[dict[str, Any]]:
    """Return JSON Resume education[] for the candidate (F-04 preview-parity gap-close).

    Mirrors `_collect_skills`'s shape: active, accepted rows only, in display_order.
    A row a résumé import left for review (`is_pending_review=1`, item 105) does not
    render until the person accepts it. There is no per-application pin/exclude layer
    for education, so every active accepted row renders.
    Field mapping (`blueprints/corpus/_shared.py._education_to_dict`):
    institution -> institution, degree -> area, field -> studyType,
    start_date/end_date -> startDate/endDate (ISO; formatted at the presentation
    boundary by json_resume.format_date_range).

    **This mapping is the reverse of the JSON Resume convention** (where
    `studyType` is the degree and `area` the field of study), and it is
    deliberately NOT flipped: which column really holds which is a question about
    stored `Education` rows, not about renderers, and answering it needs a data
    audit (owner constraint). Instead every renderer shows BOTH fields, joined by
    `json_resume.education_position_text` — `.docx` via `generator.py`, `.md` via
    `json_resume_to_markdown`, and all four bundled personas inline. Before
    `fix/b1-education-render` (2026-08-13), Classic, Spacious, the `.docx` writer and
    the markdown round-trip dropped `studyType` entirely; Modern and Tech rendered it.
    See `docs/dev/diagnosis/b1-education-render.md`.
    """
    from db.models import Education

    rows = (
        session.query(Education)
        .filter_by(candidate_id=candidate_id, is_active=1, is_pending_review=0)
        .order_by(Education.display_order, Education.id)
        .all()
    )
    out: list[dict[str, Any]] = []
    for ed in rows:
        entry: dict[str, Any] = {}
        if ed.institution:
            entry["institution"] = ed.institution
        if ed.degree:
            entry["area"] = ed.degree
        if ed.field:
            entry["studyType"] = ed.field
        if ed.start_date:
            entry["startDate"] = ed.start_date
        if ed.end_date:
            entry["endDate"] = ed.end_date
        if entry:
            out.append(entry)
    return out


def _collect_certificates(session: Session, candidate_id: int) -> list[dict[str, Any]]:
    """Return JSON Resume certificates[] for the candidate (F-04 preview-parity gap-close). See `_collect_education`.

    Field mapping (`blueprints/corpus/_shared.py._certification_to_dict`):
    name -> name, issuer -> issuer, issued -> date (JSON Resume's single
    certificate date field). `expires` has no standard JSON Resume slot and no
    renderer surfaces it today, so it is intentionally not projected here.
    """
    from db.models import Certification

    rows = (
        session.query(Certification)
        .filter_by(candidate_id=candidate_id, is_active=1)
        .order_by(Certification.display_order, Certification.id)
        .all()
    )
    out: list[dict[str, Any]] = []
    for c in rows:
        entry: dict[str, Any] = {}
        if c.name:
            entry["name"] = c.name
        if c.issuer:
            entry["issuer"] = c.issuer
        if c.issued:
            entry["date"] = c.issued
        if entry:
            out.append(entry)
    return out


def _username_from_linkedin(url: str) -> str:
    """Pull the LinkedIn handle from a profile URL.

    Best-effort; falls back to the empty string on unexpected formats.
    """
    if not url:
        return ""
    if "/in/" in url:
        tail = url.rsplit("/in/", 1)[-1]
        return tail.split("/")[0].split("?")[0]
    return ""
