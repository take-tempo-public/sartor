"""DB-backed equivalent of `hardening.build_context_set`.

Phase B.1 contract: produce a ContextSet whose SHAPE matches the file-based
output exactly, so existing prompts (analyze, generate, clarify) work
unchanged. Only the data sourcing differs. Phase B.2 will change the prompt
structure itself (`<career_corpus>` block).

Also creates the `application` + `application_run` rows that anchor the
new audit chain, so subsequent phases can grow into them.

Synthesized resume text is reconstructed from active experiences + bullets
grouped by source provenance. The result reads like a real resume to the
LLM but is a deterministic projection from DB state, not the user's
original file text. supplemental_resumes is empty in DB-backed mode — the
unified corpus carries every framing already.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from collections.abc import Iterable
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from analyzer import effective_prompt_version
from db.models import (
    Application,
    ApplicationRun,
    Bullet,
    Candidate,
    Certification,
    Clarification,
    Education,
    Experience,
    ExperienceSummaryItem,
    ExperienceTitle,
    Skill,
)
from hardening import (
    ContextSet,
    CorpusBullet,
    CorpusEligibleTitle,
    CorpusExperience,
    PriorClarification,
    compute_keyword_overlap,
    extract_company_terms,
    extract_keywords,
)
from json_resume import education_position_text

logger = logging.getLogger(__name__)


def build_context_set_from_db(
    session: Session,
    *,
    candidate_username: str,
    jd_text: str,
    run_id: str,
    jd_url: str | None = None,
    application_title: str | None = None,
) -> tuple[ContextSet, Application, ApplicationRun]:
    """Construct a ContextSet from DB rows + create the application/run anchor.

    Returns (context_set, application_row, application_run_row). The caller
    is responsible for committing the session. The application_run carries
    `corpus_snapshot_json` populated by `_select_corpus_snapshot()` so future
    iterations of this application reuse the same bullet/title ID set.

    Behavior matches `build_context_set` in shape: the returned ContextSet
    has the same TypedDict keys with equivalent semantics. Differences:
    - `resume.text` is synthesized from DB bullets, not file-parsed
    - `resume.format` is "md" (the synthesized text uses markdown)
    - `resume.path` is "" (no file backs the synthetic text)
    - `prior_clarifications` is populated (D5 — cross-JD reuse; absent from
      `hardening.build_context_set`'s legacy file-based output)
    - `experience_summary_items` is populated (A3 — per-role intro variants,
      grounding source material for `draft_experience_summaries` and for
      `hardening.assemble_source_union`; likewise absent from the file-based
      output)
    - `supplemental_resumes` is always [] in DB-backed mode
    """
    candidate = session.query(Candidate).filter_by(username=candidate_username).first()
    if candidate is None:
        raise ValueError(f"No candidate with username={candidate_username!r}")

    # Soft-retired roles (is_active=0) are hard-excluded here. This is one of the
    # two chokepoints that close the whole generation blast radius: everything
    # below — the synthesized résumé markdown, the corpus snapshot, and the
    # <career_corpus> prompt payload — reads this already-filtered list, so a
    # retired role can never reach the LLM or a generated document.
    experiences = list(
        session.execute(
            select(Experience)
            .where(Experience.candidate_id == candidate.id, Experience.is_active == 1)
            .order_by(Experience.start_date.desc(), Experience.id)
        ).scalars()
    )
    # Item 240: accepted skills only, the rule Compose and the rendered résumé use. One
    # waiting for review, or retired (also what a rejected one is), reaches no prompt.
    skills = [
        s.name
        for s in session.execute(
            select(Skill)
            .where(
                Skill.candidate_id == candidate.id,
                Skill.is_active == 1,
                Skill.is_pending_review == 0,
            )
            .order_by(Skill.name)
        ).scalars()
    ]
    cert_rows = list(
        session.execute(
            select(Certification)
            .where(Certification.candidate_id == candidate.id)
            .order_by(Certification.display_order, Certification.id)
        ).scalars()
    )
    # The context keeps its list-of-names shape; the rendering below reads the rows for the
    # issuer and date (item 196).
    certifications = [c.name for c in cert_rows]
    # Item 105: accepted rows only. A row an import left for review, and a retired row
    # (which is also what a rejected import row is), reach no prompt. Before this the
    # query took every row, so a retired entry stayed in the prompt's résumé text.
    educations = list(
        session.execute(
            select(Education)
            .where(
                Education.candidate_id == candidate.id,
                Education.is_active == 1,
                Education.is_pending_review == 0,
            )
            .order_by(Education.display_order, Education.id)
        ).scalars()
    )

    resume_text = _synthesize_resume_markdown(
        experiences=experiences,
        skills=skills,
        certifications=cert_rows,
        educations=educations,
        candidate=candidate,
    )

    jd_keywords = extract_keywords(jd_text)
    resume_keywords = extract_keywords(resume_text)
    overlap = compute_keyword_overlap(
        resume_keywords,
        jd_keywords,
        company_terms=extract_company_terms(jd_text),
    )
    # Walkthrough G1: no ATS-format warnings in corpus mode. `check_ats_format`
    # was designed for an UPLOADED résumé; here the "résumé" is a synthesized
    # projection of the whole corpus (structured by construction, and NOT the
    # final 1-2 page deliverable), so its "no standard headings" (sections were
    # always []) and "too long" advice were misleading legacy leftovers. ATS
    # formatting is judged on the rendered output (preview/download); the JD
    # keyword-overlap signal above is the meaningful pre-generation ATS cue.
    ats_warnings: list[str] = []

    jd_fingerprint = hashlib.sha256(jd_text.encode("utf-8")).hexdigest()[:16]
    application = Application(
        candidate_id=candidate.id,
        # Role-title ONLY (owner spec, fix/review-surface-and-flows) — no
        # company prefix in the title string. Company already renders
        # separately (its own `company=` column below, F-15) on the
        # application card / detail modal, so composing "Company — Role"
        # here would duplicate it. `_infer_role_title` fails open to the
        # cleaned first JD line; `_infer_application_title` is the final
        # fallback (empty JD -> "Untitled application") and also the exact
        # raw-first-line shape the backfill script's safety rule compares
        # existing titles against.
        title=application_title or _infer_role_title(jd_text) or _infer_application_title(jd_text),
        company=_infer_application_company(jd_text),
        jd_text=jd_text,
        jd_url=jd_url,
        jd_fingerprint=jd_fingerprint,
        status="draft",
    )
    session.add(application)
    session.flush()

    snapshot = _select_corpus_snapshot(
        experiences,
        set(jd_keywords.get("keywords", {}).keys()),
    )

    application_run = ApplicationRun(
        application_id=application.id,
        iteration=0,
        parent_run_id=None,
        run_id=run_id,
        prompt_version=effective_prompt_version(),
        persona_template_id=None,
        corpus_snapshot_json=snapshot,
    )
    session.add(application_run)
    session.flush()

    education_summary = _summarize_educations(educations)
    profile_text = candidate.profile_text or ""

    career_corpus = _build_career_corpus_payload(experiences)
    # D5 (feat/clarifications-to-corpus): the Application row above was just
    # created in THIS call, so every existing `clarification` row for this
    # candidate necessarily belongs to an earlier application — no origin
    # filter needed.
    prior_clarifications = _prior_clarifications_for_candidate(session, candidate.id)
    # A3 (feat/role-summary-drafting): the candidate's active per-role intro
    # variants, staged durably for the same reason prior_clarifications is —
    # they are real corpus text that `_synthesize_resume_markdown` does not
    # emit, so `hardening.assemble_source_union` cannot see them otherwise.
    experience_summary_items = _experience_summary_groups(session, experiences)

    context_set: ContextSet = {
        "timestamp": application_run.created_at,
        "candidate": {
            "name": candidate.name or "",
            "email": candidate.email or "",
            "phone": candidate.phone or "",
            "linkedin_url": candidate.linkedin_url or "",
            "website_url": candidate.website_url or "",
            "skills": skills,
            "certifications": certifications,
            "education_summary": education_summary,
            # Item 202: the same lines the résumé text prints (field of study, issuer and
            # issued date included), for the prompt's <candidate_profile>; the two keys
            # above keep their shapes for every other reader.
            "education_lines": [_education_line(ed) for ed in educations],
            "certification_lines": [_certification_line(c) for c in cert_rows],
            "notes": candidate.notes or "",
            "profile_text": profile_text,
            # PX-02: cached opt-in profile/website/portfolio scrape. Rides the
            # saved context_set and is NOT mutated by _apply_chosen_summary, so
            # the analyze↔generate prefix stays byte-identical within an iteration.
            "online_profile_text": candidate.online_profile_text or "",
        },
        "resume": {
            "format": "md",
            "sections": [],
            "text": resume_text,
            "filename": f"<corpus snapshot {run_id}>",
            "path": "",
        },
        "supplemental_resumes": [],
        "job_description": jd_text,
        "deterministic_analysis": {
            "jd_keywords": jd_keywords,
            "resume_keywords": resume_keywords,
            "keyword_overlap": overlap,
            "ats_warnings": ats_warnings,
        },
        "run_id": run_id,
        "career_corpus": career_corpus,
        "prior_clarifications": prior_clarifications,
        "experience_summary_items": experience_summary_items,
    }
    return context_set, application, application_run


def _experience_summary_groups(
    session: Session, experiences: list[Experience]
) -> list[dict[str, Any]]:
    """A3 — active, APPROVED per-role intro variants for `experiences`, grouped by role.

    Shape is byte-compatible with what `/recommend-experience-summaries` already
    stages transiently (`analyzer.recommend_experience_summaries` reads exactly
    this), so the durable key and the route's fresher in-memory copy are the same
    contract, not two.

    **One query, not one per role.** The obvious implementation
    (`for exp in experiences: exp.summary_items`) is an N+1 against a lazy
    relationship; this issues a single `WHERE experience_id IN (...)` and groups
    in Python, so cost is O(1) round-trips and O(variants) work regardless of
    corpus size. Roles with no active variants are omitted (matching the route),
    and `experiences` is the ALREADY-retired-filtered list, so a soft-retired
    role's intros never enter the union.

    Pending-leak guard (blast-radius D5 close-out): this staging runs at the
    START of a fresh `ApplicationRun` — before anything could have been
    accepted/kept FOR this run — so there is no "accepted for this run" set
    to consult yet, unlike the render-path guard in
    `corpus_to_json_resume._resolve_chosen_experience_summary_text`. A
    kept-but-unreviewed (`is_pending_review=1`) draft from ANY application
    (including one drafted earlier for this same application, if not yet
    reviewed) is therefore excluded here unconditionally — mirrors
    `_collect_skills`'s `is_pending_review=0` filter — so an unreviewed intro
    can never be laundered into the anti-fabrication grounding source for a
    run that never accepted it.
    """
    if not experiences:
        return []
    exp_ids = [e.id for e in experiences]
    rows = list(
        session.execute(
            select(ExperienceSummaryItem)
            .where(
                ExperienceSummaryItem.experience_id.in_(exp_ids),
                ExperienceSummaryItem.is_active == 1,
                ExperienceSummaryItem.is_pending_review == 0,
            )
            .order_by(
                ExperienceSummaryItem.display_order,
                ExperienceSummaryItem.id,
            )
        ).scalars()
    )
    by_exp: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        if not (row.text or "").strip():
            continue
        by_exp.setdefault(row.experience_id, []).append(
            {
                "id": row.id,
                "text": row.text,
                "label": row.label,
                "has_outcome": bool(row.has_outcome),
            }
        )
    # Preserve the caller's experience ordering (start_date desc) rather than
    # the id order the IN() query happens to return.
    return [
        {"experience_id": exp.id, "company": exp.company, "items": by_exp[exp.id]}
        for exp in experiences
        if exp.id in by_exp
    ]


def _prior_clarifications_for_candidate(
    session: Session, candidate_id: int, *, limit: int = 40
) -> list[PriorClarification]:
    """D5 — candidate-confirmed clarification Q&A facts from EARLIER applications.

    `clarification` rows are candidate-scoped by design (cross-application
    candidate memory — see `Clarification`'s docstring in db/models.py); this
    function's only caller (`build_context_set_from_db`, above) runs BEFORE the
    new `Application` row exists, so every row returned here necessarily
    belongs to a DIFFERENT (earlier) application — no origin filter is needed.
    Most-recent-first and capped so a long candidate history can't blow the
    token budget of the Compose drafting prompts that consume this list
    (draft_positioning_summary / draft_gap_fill_bullets / suggest_skills).
    """
    rows = (
        session.execute(
            select(Clarification)
            .where(Clarification.candidate_id == candidate_id)
            .order_by(Clarification.created_at.desc(), Clarification.id.desc())
            .limit(limit)
        )
        .scalars()
        .all()
    )
    return [
        {
            "question": row.question,
            "answer": row.answer,
            "kind": row.kind,
            "origin_application_id": row.origin_application_id,
        }
        for row in rows
    ]


def eligible_titles_for(exp: Experience) -> list[CorpusEligibleTitle]:
    """Eligible titles for one experience, in snapshot order.

    Eligible = ``is_active=1 AND (is_official=1 OR truthful_enough_to_use=1)`` (the
    same filter the Compose GET and the generate snapshot use). Ordered
    official-first then by id. The single source of truth for the corpus
    snapshot's title set: reused by the analyze-time payload build
    (`_build_career_corpus_payload`) and the composition-save re-sync in
    `app.py`, so the two can never drift. Retired titles (is_active=0) are hard-
    excluded so a retired title can never reach a generated résumé.
    """
    eligible: list[CorpusEligibleTitle] = [
        {"id": t.id, "title": t.title, "is_official": bool(t.is_official)}
        for t in exp.titles
        if t.is_active and (t.is_official or t.truthful_enough_to_use)
    ]
    eligible.sort(key=lambda t: (not t["is_official"], t["id"]))
    return eligible


def _build_career_corpus_payload(experiences: list[Experience]) -> list[CorpusExperience]:
    """Build the structured corpus the LLM consumes in the new prompt shape.

    Each experience carries:
    - id, company, location, dates
    - eligible_titles: every is_official=1 OR truthful_enough_to_use=1 title
      (so the LLM can pick the right framing per JD)
    - bullets: active bullets with id, text, tags, has_outcome, source

    Pending-review titles and bullets are INCLUDED so a freshly-imported user
    can use the pipeline before reviewing. Phase D's review UI will enforce
    review before "first real application" if needed.
    """
    payload: list[CorpusExperience] = []
    for exp in experiences:
        eligible_titles = eligible_titles_for(exp)

        bullets: list[CorpusBullet] = []
        for b in sorted(exp.bullets, key=lambda x: x.display_order):
            if not b.is_active:
                continue
            bullets.append(
                {
                    "id": b.id,
                    "text": b.text,
                    "tags": [],  # Phase B.2 doesn't surface tags yet; B.3 adds the join
                    "has_outcome": bool(b.has_outcome),
                    "source": b.source,
                }
            )

        payload.append(
            {
                "id": exp.id,
                "company": exp.company,
                "location": exp.location or "",
                "start_date": exp.start_date,
                "end_date": exp.end_date,
                "eligible_titles": eligible_titles,
                "bullets": bullets,
            }
        )
    return payload


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _synthesize_resume_markdown(
    *,
    experiences: list[Experience],
    skills: list[str],
    certifications: list[Certification],
    educations: list[Education],
    candidate: Candidate,
) -> str:
    """Reconstruct a markdown resume from DB rows.

    Layout mirrors what the prompt expects (#/##/### headings + `-` bullets):
    a single combined resume capturing every active experience + bullet.
    Pending-review bullets are INCLUDED so a freshly-imported user can run
    the pipeline immediately — review state is a UI concern, not a
    pipeline-gating one.

    Education lines carry the field of study and certification lines the
    issuer and issued date when the row holds them (item 196): this text is
    also the eval judge's `original_resume`, so a true detail it drops reads
    as invented. Degree and field are joined by
    `json_resume.education_position_text` with degree as `area` and field as
    `studyType`, the mapping `corpus_to_json_resume._collect_education` uses,
    so the text equals that rendering's for the same row; blank parts are
    dropped by that function. Neither line starts with `###`, so the claims report's role
    pattern (`hardening._CORPUS_ROLE_RE`) cannot read one as a role.
    """
    parts: list[str] = []
    if candidate.name:
        parts.append(f"# {candidate.name}")
    contact_bits = [
        candidate.email or "",
        candidate.phone or "",
        candidate.linkedin_url or "",
        candidate.website_url or "",
    ]
    contact = " · ".join(b for b in contact_bits if b)
    if contact:
        parts.append(contact)
    parts.append("")
    parts.append("## Experience")

    for exp in experiences:
        official = _pick_official_title(exp.titles)
        active_bullets = sorted(
            (b for b in exp.bullets if b.is_active),
            key=lambda b: b.display_order,
        )
        if not official and not active_bullets:
            continue

        date_range = f"{exp.start_date} — {exp.end_date or 'Present'}"
        location = exp.location or ""
        title_part = official or "(role)"
        header = f"### {exp.company}, {title_part}"
        if location:
            header += f" — {location}"
        header += f" {date_range}"
        parts.append("")
        parts.append(header)
        for b in active_bullets:
            parts.append(f"- {b.text}")

    if skills:
        parts.append("")
        parts.append("## Skills")
        parts.append(", ".join(skills))

    if educations:
        parts.append("")
        parts.append("## Education")
        parts.extend(f"- {_education_line(ed)}" for ed in educations)

    if certifications:
        parts.append("")
        parts.append("## Certifications")
        parts.extend(f"- {_certification_line(c)}" for c in certifications)

    return "\n".join(parts)


def _education_line(ed: Education) -> str:
    """One education row as text: `<degree — field>, <institution> (<dates>)`, blank parts dropped.

    The one formatter for this line: `_synthesize_resume_markdown` prints it after `- ` in the
    résumé text, and `build_context_set_from_db` stores it in `candidate["education_lines"]`
    for the prompt's `<candidate_profile>` (item 202), so the two cannot drift. Degree and
    field go through `json_resume.education_position_text`, with the mapping
    `corpus_to_json_resume._collect_education` uses (degree -> area, field -> studyType), so
    the text equals the product's rendering of the same row, including leaving out a field the
    degree already names.
    """
    line = ed.institution
    study = education_position_text({"area": ed.degree, "studyType": ed.field})
    if study:
        line = f"{study}, {line}"
    date_part = " — ".join(d for d in (ed.start_date, ed.end_date) if d)
    if date_part:
        line += f" ({date_part})"
    return line


def _certification_line(c: Certification) -> str:
    """One certification row as text: `<name> — <issuer>, <issued>`, blank parts dropped.

    The one formatter for this line, shared by the résumé text and
    `candidate["certification_lines"]` exactly as `_education_line` is. `expires` is not
    printed (it never was; see the deferred alignment item).
    """
    details = ", ".join(p for p in ((c.issuer or "").strip(), (c.issued or "").strip()) if p)
    return f"{c.name} — {details}" if details else c.name


def _pick_official_title(titles: Iterable[ExperienceTitle]) -> str:
    """Return the official title; failing that the first truthful-enough one; failing that ``""``."""
    for t in titles:
        if t.is_official:
            return t.title
    for t in titles:
        if t.truthful_enough_to_use:
            return t.title
    return ""


def _summarize_educations(educations: list[Education]) -> str:
    """Build a one-line summary matching the legacy `config.education_summary` shape so downstream code keeps working.

    Downstream code reads this as a single string.
    """
    if not educations:
        return ""
    return "; ".join(ed.institution for ed in educations)


_WORD_RE = re.compile(r"\b[a-zA-Z][a-zA-Z+#.-]{1,}\b")


def _tokenize(text: str) -> set[str]:
    """Lowercase word set for overlap scoring (same shape as extract_keywords)."""
    return {w for w in _WORD_RE.findall((text or "").lower()) if len(w) > 2}


def score_corpus_bullet(
    text: str,
    has_outcome: bool,
    tag_values: list[str],
    jd_kw: set[str],
    essential: set[str] | None = None,
) -> float:
    """Score one bullet's fit against a JD deterministically (P1 hardening — no LLM).

    Higher = better fit. Used by the iteration-0 pre-filter AND
    the Compose-step composition endpoint so ranking is consistent.

    - essential-skill word overlap is weighted highest (2.0)
    - JD-keyword word overlap (1.0)
    - tag overlap vs JD ∪ essential, splitting hyphenated tags (1.5/tag)
    - measurable-outcome bonus (1.5)
    """
    essential = essential or set()
    toks = _tokenize(text)
    jd_overlap = len(toks & jd_kw)
    ess_overlap = len(toks & essential)
    tag_target = jd_kw | essential
    tag_hits = 0
    for tv in tag_values:
        parts = {p for p in (tv or "").lower().split("-") if len(p) > 2}
        if parts & tag_target:
            tag_hits += 1
    return 2.0 * ess_overlap + 1.0 * jd_overlap + 1.5 * tag_hits + (1.5 if has_outcome else 0.0)


def _bullet_tag_values(bullet: Bullet) -> list[str]:
    """Normalized tag values linked to a bullet (empty if none)."""
    out: list[str] = []
    for link in getattr(bullet, "tag_links", []) or []:
        tag = getattr(link, "tag", None)
        if tag is not None and tag.value:
            out.append(tag.value)
    return out


def _select_corpus_snapshot(
    experiences: list[Experience],
    jd_kw: set[str] | None = None,
    top_n: int = 30,
) -> str:
    """Pick the bullet/title ID set this application iteration will see.

    Workstream B: deterministic JD-aware pre-filter. Per experience, keep
    the top-N active bullets by `score_corpus_bullet` (tie-break on
    display_order for stability so the snapshot — and thus the cached
    prompt prefix — is reproducible). All eligible titles are kept (small
    set; the official title must never be dropped). When `jd_kw` is None
    (no JD context) every active bullet is kept, preserving prior behavior.
    """
    bullet_ids: list[int] = []
    title_ids: list[int] = []
    for exp in experiences:
        active = [b for b in exp.bullets if b.is_active]
        if jd_kw is None:
            chosen = sorted(active, key=lambda b: b.display_order)
        else:
            scored = sorted(
                active,
                key=lambda b: (
                    -score_corpus_bullet(
                        b.text,
                        bool(b.has_outcome),
                        _bullet_tag_values(b),
                        jd_kw,
                    ),
                    b.display_order,
                ),
            )
            chosen = scored[:top_n]
        bullet_ids.extend(b.id for b in chosen)
        for t in exp.titles:
            if t.is_official or t.truthful_enough_to_use:
                title_ids.append(t.id)
    return json.dumps({"bullet_ids": bullet_ids, "experience_title_ids": title_ids})


def _infer_application_title(jd_text: str) -> str:
    """Best-effort short label for the application card.

    Picks the first non-empty line up to 80 chars. The user can rename via
    the Applications tab (Phase D).
    """
    for line in jd_text.splitlines():
        cleaned = line.strip()
        if cleaned:
            return cleaned[:80]
    return "Untitled application"


def _infer_application_company(jd_text: str) -> str | None:
    """Best-effort employer name for the application card (F-15).

    Delegates to `extract_company_terms` (hardening.py, landed with F-01) —
    the same conservative, fail-open detector already used to strip the
    hiring company from the keyword-overlap universe. That function returns
    a `frozenset` (no guaranteed iteration order across processes), so the
    "primary" term is picked deterministically: the longest term wins (more
    specific — fewer accidental single-word collisions), ties broken
    alphabetically. Title-cased for display; `None` on a miss (fail-open —
    the card just shows no company, exactly like before this fix). The user
    can edit the result via the Applications detail modal (#24,
    `PUT /api/applications/<id>/meta`).
    """
    terms = extract_company_terms(jd_text)
    if not terms:
        return None
    primary = sorted(terms, key=lambda t: (-len(t), t))[0]
    return primary.title()


_MD_HEADING_RE = re.compile(r"^#{1,6}\s*")
_MD_EMPHASIS_STRIP = "*_`~ \t"
# Boilerplate JD openers that precede the actual role title often enough that
# picking them as "the title" is worse than skipping ahead a few lines.
# Conservative — a prefix match against the CLEANED, lowercased line, not a
# blocklist of exact titles (so "About the Role: Senior Engineer" still
# skips, but "Solutions Engineer" never does).
_BOILERPLATE_PREFIXES = (
    "about ",
    "about:",
    "who we are",
    "who you are",
    "company overview",
    "job overview",
    "overview",
    "the role",
    "job description",
    "position summary",
    "summary",
    "introduction",
    "our company",
    "our mission",
    "at ",  # "At Acme, we believe..."
)
# Common résumé/JD role-title keywords — presence is the signal a line is
# ROLE-shaped rather than prose. Not exhaustive by design (conservative,
# fail-open to the cleaned first line covers everything this misses).
_ROLE_HINT_RE = re.compile(
    r"\b("
    r"engineer|manager|director|lead|analyst|scientist|designer|architect|"
    r"specialist|coordinator|consultant|administrator|developer|officer|"
    r"president|vp|vice president|head of|intern|associate|representative|"
    r"executive|strategist|producer|recruiter|programmer|technician|"
    r"researcher|writer|editor|counsel|attorney"
    r")\b",
    re.IGNORECASE,
)
# "About the <Role> at <Company>[:]" boilerplate — common enough that the plain
# _BOILERPLATE_PREFIXES skip (which drops the whole line) throws away a role
# segment sitting right there. Non-greedy up to the FIRST " at " so "<Role>"
# never swallows the company name. e.g. "About the Director, AI Enablement at
# Headspace:" -> "Director, AI Enablement".
_ABOUT_ROLE_AT_RE = re.compile(
    r"^about\s+(?:the\s+)?(?P<role>.+?)\s+at\s+.+$",
    re.IGNORECASE,
)
# "As the<Role>, you will ..." — real-world backfill evidence showed this
# pattern surviving with the article glued onto the role word (a mojibake/
# copy-paste artifact: "As theDirector of..." with no space). Matching the
# literal "the" as its own token and letting `\s*` (zero-or-more) follow it
# is what separates the glued word from the article without any string
# surgery: "the" + "" + "Director..." captures cleanly as "Director...".
_AS_THE_ROLE_RE = re.compile(
    r"^as\s+the\s*(?P<role>[A-Z][^,]*?)\s*,\s*you\s*(?:will|'ll)\b",
    re.IGNORECASE,
)
# Multi-word phrases that mark a line as a PROSE SENTENCE rather than a role
# title — pronoun+auxiliary combos and JD stock phrases that essentially never
# appear inside an actual title. Deliberately phrase-based, not single verbs
# like bare "lead"/"manage": those are common role-title words themselves
# ("Lead Engineer", "Engineering Manager") and would false-positive as prose.
_SENTENCE_MARKER_RE = re.compile(
    r"\b(you will|you'll|we are|we're|will lead|will manage|will drive|"
    r"is responsible|are responsible|responsible for|operates|is seeking|"
    r"are seeking|seeking a|looking for|join our|join us)\b",
    re.IGNORECASE,
)
# A role title is short. Glued/mojibake prose run-ons ("SanDisk'sProduct
# Innovation Teamoperates at the front end...") and ordinary JD sentences both
# read much longer than a real title — capping the word count is a cheap,
# reliable second signal alongside _SENTENCE_MARKER_RE.
_ROLE_MAX_WORDS = 8


def _extract_about_role_at(line: str) -> str | None:
    """Pull the role segment out of an "About the <Role> at <Company>[:]" line.

    Returns None (not this shape, or the extracted segment doesn't itself read
    as a role) rather than a bad guess — the caller falls through to the
    ordinary boilerplate-skip / role-hint scan.
    """
    m = _ABOUT_ROLE_AT_RE.match(line)
    if not m:
        return None
    role = m.group("role").strip(_MD_EMPHASIS_STRIP + ",")
    if role and _ROLE_HINT_RE.search(role):
        return role
    return None


def _extract_as_the_role(line: str) -> str | None:
    """Pull the role segment out of an "As the<Role>, you will ..." line."""
    m = _AS_THE_ROLE_RE.match(line)
    if not m:
        return None
    role = m.group("role").strip(_MD_EMPHASIS_STRIP + ",")
    if role and _ROLE_HINT_RE.search(role):
        return role
    return None


def _looks_role_shaped(line: str) -> bool:
    """True when `line` reads as a short title phrase, not a JD prose sentence.

    Both signals must hold: short (<= _ROLE_MAX_WORDS) AND no sentence-marker
    phrase. Guards the generic role-hint-keyword fallback scan in
    `_infer_role_title` — a keyword match alone isn't enough (a full sentence
    can easily contain "engineer" or "lead" without being a title).
    """
    words = line.split()
    if len(words) > _ROLE_MAX_WORDS:
        return False
    return not _SENTENCE_MARKER_RE.search(line)


def _clean_jd_line(line: str) -> str:
    """Strip markdown heading markers + mojibake artifacts, normalize whitespace.

    Conservative, deterministic cleanup only — no full mojibake-repair
    library (D-1 minimal deps): drops the U+FFFD replacement character (the
    unmistakable artifact of a failed-decode byte sequence) and any other
    stray control characters, strips leading `#`/`##`/... heading markers and
    residual markdown emphasis wrappers, then collapses whitespace runs.
    """
    cleaned = _MD_HEADING_RE.sub("", line)
    cleaned = cleaned.replace("�", "")
    cleaned = "".join(ch for ch in cleaned if ch == "\n" or ch >= " " or ch == "\t")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned.strip(_MD_EMPHASIS_STRIP)


def _looks_boilerplate(line: str) -> bool:
    """True when `line` (already cleaned) reads as a JD boilerplate opener, not a role title."""
    lowered = line.lower()
    return any(lowered.startswith(prefix) for prefix in _BOILERPLATE_PREFIXES)


def _infer_role_title(jd_text: str) -> str:
    """Best-effort ROLE-shaped label extracted from the JD text.

    Conservative heuristics, fail-open to the cleaned first non-empty line:
    1. Clean every line (`_clean_jd_line`): strip markdown heading markers,
       U+FFFD/mojibake artifacts, normalize whitespace.
    2. Scan the first 5 cleaned non-empty lines. For each:
       a. "About the <Role> at <Company>[:]" boilerplate — extract the role
          segment (`_extract_about_role_at`) instead of skipping the whole
          line wholesale.
       b. "As the<Role>, you will ..." — extract the role segment
          (`_extract_as_the_role`); handles the article gluing onto the role
          word (a real-world mojibake/copy-paste artifact).
       c. Otherwise: skip boilerplate-shaped lines (`_looks_boilerplate`);
          of the rest, take the first that BOTH contains a role-title
          keyword (`_ROLE_HINT_RE`) AND reads as a short title phrase, not a
          prose sentence (`_looks_role_shaped`) — a real role title is
          almost always near the top of a JD, right after (or instead of) a
          boilerplate opener like "About the Role" or "Who We Are".
    3. If nothing matches, fail open to the cleaned first non-empty line —
       NEVER a raw glued/mojibake prose fragment — (never emptier than
       `_infer_application_title`'s raw contract).

    Returns "" only when `jd_text` has no non-empty lines at all.
    """
    lines = [_clean_jd_line(raw) for raw in jd_text.splitlines()]
    lines = [line for line in lines if line]
    if not lines:
        return ""
    for line in lines[:5]:
        about_role = _extract_about_role_at(line)
        if about_role:
            return about_role[:80]
        as_the_role = _extract_as_the_role(line)
        if as_the_role:
            return as_the_role[:80]
        if _looks_boilerplate(line):
            continue
        if _ROLE_HINT_RE.search(line) and _looks_role_shaped(line):
            return line[:80]
    return lines[0][:80]


__all__ = [
    "build_context_set_from_db",
    "eligible_titles_for",
]
