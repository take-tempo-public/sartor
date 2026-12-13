"""LLM-assisted experience + bullet extraction from a parsed resume.

One Haiku call per resume. Returns structured experiences ready for user
review and DB insertion. Used by `corpus_import.py --with-llm` and (later)
by the `/onboard` wizard.

Per the plan §Onboarding step 3:
- ONE candidate-inferred title per experience initially (alternates added
  lazily at first-use friction, not eagerly during onboarding).
- Bullets are extracted verbatim where possible; suggested tags are
  proposed with `confidence < 1.0` until user confirms.
- `has_outcome` flag set deterministically by METRIC_RE post-extraction;
  the LLM doesn't decide this.

Cost: ~$0.01-0.03 per import run (Haiku, no cached prefix since this is
one-shot). Reuses `analyzer._parse_or_retry` for telemetry parity and
retry-on-malformed-JSON behavior.
"""

from __future__ import annotations

import logging
import re
from typing import Any, NamedTuple, TypedDict

import anthropic
from pydantic import BaseModel, ConfigDict

from analyzer import HAIKU_MODEL, _parse_or_retry
from hardening import METRIC_RE

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result types
# ---------------------------------------------------------------------------


class ExtractedBullet(TypedDict, total=False):
    """One résumé bullet extracted by the LLM — verbatim text plus suggested tags."""

    text: str
    suggested_tags: list[str]
    has_outcome: bool


class ExtractedExperience(TypedDict, total=False):
    """One job/role extracted by the LLM — company, dates, title, summary, and bullets."""

    company: str
    location: str
    start_date: str  # YYYY-MM or YYYY
    end_date: str | None  # None = current
    candidate_inferred_title: str
    summary: str | None  # role-intro paragraph (distinct from bullets), if present
    suggested_role_tags: list[str]
    bullets: list[ExtractedBullet]


class ExtractedEducation(TypedDict):
    """One education entry extracted by the LLM, in the `Education` model's own column names."""

    institution: str
    degree: str | None
    field: str | None
    start_date: str | None  # YYYY-MM or YYYY
    end_date: str | None


class ExtractedResume(NamedTuple):
    """Everything one extraction call returns (item 105 added `education`)."""

    experiences: list[ExtractedExperience]
    skills: list[str]
    education: list[ExtractedEducation]


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------


EXTRACT_REQUIRED_KEYS = frozenset({"experiences"})


class ExtractResponse(BaseModel):
    """Permissive response schema for the experience-extraction LLM call (extra keys allowed)."""

    model_config = ConfigDict(extra="allow")
    experiences: Any
    skills: Any = None
    education: Any = None


EXTRACT_EXPERIENCES_SYSTEM_PROMPT = """You are a resume parser converting unstructured resume text into a structured career corpus.

Your job: identify each distinct job/role the candidate has held and extract the company, dates, role title, and bullets EXACTLY as written. You also collect the flat list of skills the résumé names explicitly, and the education entries it lists. You preserve the candidate's voice and the literal text of each bullet — you do not rewrite, expand, or summarize.

OUTPUT SHAPE: JSON object with three keys:
- "experiences" — array of objects, each with these fields:
  - "company" (string, required) — the employer/organization name
  - "location" (string, optional) — city/state if shown
  - "start_date" (string, required) — "YYYY-MM"; include the month whenever the résumé shows one. Use bare "YYYY" ONLY when the résumé truly shows no month (the role still imports, but the product asks the candidate for a month before generating)
  - "end_date" (string or null) — "YYYY-MM", "YYYY", or null for current/ongoing
  - "candidate_inferred_title" (string, required) — ONE title that best describes the role as the candidate wrote it. If multiple titles appear (promotions within the same company over time), pick the most recent / highest. Alternate framings will be added later by the user.
  - "summary" (string or null, optional) — the role's INTRO / SCOPE paragraph if one appears under the title (a prose sentence or two describing the role, team, or mandate — NOT an achievement). This is distinct from bullets. If the role has no intro paragraph, use null. Do NOT put this text in "bullets".
  - "suggested_role_tags" (array of strings) — 1-3 short lowercase hyphenated tags from this controlled vocabulary when applicable: pm, ic-design, design-mgmt, eng-mgmt, sre, ai-product, ai-research, spatial, physical-compute, marketing, sales, ops, founder, generalist. Use what fits; don't invent.
  - "bullets" (array) — each bullet is an object:
      - "text" (string, required) — VERBATIM text from the resume. Strip leading bullet glyphs (•, -, *) and surrounding whitespace, but preserve every word, number, and punctuation mark inside.
      - "suggested_tags" (array of strings) — 0-3 short tags identifying domains/skills/tech mentioned (e.g. "kubernetes", "leadership", "user-research"). Lowercase, hyphenated.
- "skills" — array of strings. Every distinct skill, tool, technology, language, framework, or platform literally named in a Skills / Technical Skills / Technologies section of the résumé. Copy each name as written on the résumé — do not normalize casing, do not merge synonyms, do not invent anything not explicitly listed. Do NOT pull skills out of bullet prose or job descriptions — only from an explicit skills-style section. If the résumé has no such section, return an empty array.
- "education" — array of objects, one per school or program; described under EDUCATION below.

RULES:
- NEVER invent companies, schools, degrees, dates, titles, bullets, or skills. If the source is ambiguous, leave the field empty or null (or omit the skill or the education entry).
- NEVER rephrase bullets. Copy them as written — that's the candidate's voice and the grounding signal for the whole pipeline. If the bullet runs over multiple lines in the source, join them with a single space; otherwise preserve verbatim.
- A role INTRO / SCOPE paragraph (prose describing the role, not an achievement) goes in "summary", NEVER in "bullets". Achievement lines go in "bullets".
- Multiple roles at the same company become MULTIPLE experiences (one per distinct title + date range). Don't merge them.
- If a section is not experience, not a skills list and not education (Projects, Publications, Certifications) — IGNORE IT. This call returns experiences, a flat skills list and education only.
- If you cannot identify even a start YEAR for an experience, OMIT THE WHOLE EXPERIENCE rather than guessing. A bare year is enough to keep the role. Dates anchor the audit trail.

EDUCATION (the third key):
- "education" — array of objects, one per school or program listed in an Education section (or a section that plainly is one, such as "Education & Training" or "Academic Background"). Each has:
  - "institution" (string, required) — the school's name as written
  - "degree" (string or null) — the degree or credential as written (e.g. "B.S.", "Master of Arts", "Diploma"). Do not expand or abbreviate it. null if none is named.
  - "field" (string or null) — the field of study as written (e.g. "Biology"). null if none is named.
  - "start_date" (string or null) — "YYYY-MM" or "YYYY", only when the résumé shows a start
  - "end_date" (string or null) — "YYYY-MM" or "YYYY". A single year on the line is the end date. null if no year is shown.
  If the résumé has no education section, return an empty array.

EDUCATION EXAMPLES:
Résumé line: "B.S. Biology, Lakeview College, 2012"
OK: {"institution": "Lakeview College", "degree": "B.S.", "field": "Biology", "start_date": null, "end_date": "2012"}
NOT OK: {"institution": "Lakeview College", "degree": "Bachelor of Science", "field": "Biology", "start_date": "2008", "end_date": "2012"} — the degree was expanded and the start year was invented.
Résumé line, under "Education & Certifications": "Certified Scrum Master, 2021"
OK: leave it out of "education" — a certification, licence or course certificate is not an education entry.
NOT OK: {"institution": "Certified Scrum Master", "degree": null, "field": null, "start_date": null, "end_date": "2021"} — a certificate's name was returned as a school.

FINAL RULE:
- Output JSON only — no markdown fences, no preamble, no commentary."""


# ---------------------------------------------------------------------------
# Main extraction function
# ---------------------------------------------------------------------------


def extract_experiences(
    client: anthropic.Anthropic,
    resume_text: str,
    *,
    username: str = "",
    run_id: str = "",
) -> list[ExtractedExperience]:
    """Extract structured experiences from a parsed resume.

    Returns an empty list if the resume contains no recognizable
    experience section. Raises LLMResponseError if the model can't produce
    valid JSON after retries.

    The resume_text should be the full plaintext (from parser.parse_resume),
    not just one section — the LLM does its own section identification.

    Thin wrapper over `extract_experiences_and_skills()` (same Haiku call,
    skills discarded) kept for callers that only want experiences.
    """
    experiences, _skills = extract_experiences_and_skills(
        client, resume_text, username=username, run_id=run_id
    )
    return experiences


def extract_experiences_and_skills(
    client: anthropic.Anthropic,
    resume_text: str,
    *,
    username: str = "",
    run_id: str = "",
) -> tuple[list[ExtractedExperience], list[str]]:
    """Extract structured experiences AND a flat skills list (F-02).

    A thin wrapper over `extract_resume()` (the same single Haiku call) for callers
    that do not want the education entries. Returns `(experiences, skill_names)`.
    """
    extracted = extract_resume(client, resume_text, username=username, run_id=run_id)
    return extracted.experiences, extracted.skills


def extract_resume(
    client: anthropic.Anthropic,
    resume_text: str,
    *,
    username: str = "",
    run_id: str = "",
) -> ExtractedResume:
    """Extract experiences, a flat skills list and education entries in ONE Haiku call.

    The résumé text is already in the model's context for experience
    extraction, so the skills list (F-02) and the education entries (item 105)
    ride along on the same request instead of paying for more round trips.

    `skills` are stripped and deduplicated case-insensitively (first-seen
    casing wins); `education` entries are cleaned by `_normalize_education_list`.
    Neither is checked against the candidate's existing corpus — the caller
    (`onboarding.corpus_import`) does that before inserting pending rows. An
    answer with no `education` key (an older reply) yields an empty list.
    """
    if not resume_text.strip():
        return ExtractedResume([], [], [])

    # The task line is deliberately the one it was before education was added, and the
    # system prompt keeps its education section AFTER the rules. Measured on the committed
    # pm-senior résumé (2026-12-13, evals/TUNING_LOG.md): with the task line naming
    # education and the section placed among the keys, the model moved a role's first
    # bulleted scope line into "summary" in 8 of 8 calls, against 1 of 8 for the prompt
    # before the change. This arrangement: 5 of 12. So asking for education still raises
    # how often that happens; the arrangement lowers it and does not remove it. Education
    # came back correct in every call of every arrangement.
    user_prompt = (
        "<task>Extract experiences AND a flat skills list from the resume below. "
        "Return JSON with 'experiences' and 'skills' arrays. "
        "Preserve bullet text verbatim.</task>\n\n"
        "<resume>\n"
        f"{resume_text}\n"
        "</resume>"
    )

    data = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot call; no prefix worth caching
        response_model=ExtractResponse,
        call_kind="extract_experiences",
        username=username,
        run_id=run_id,
        system_prompt=EXTRACT_EXPERIENCES_SYSTEM_PROMPT,
        model=HAIKU_MODEL,
    )

    raw_experiences = data.get("experiences") or []
    if not isinstance(raw_experiences, list):
        logger.warning(
            "extract_experiences: 'experiences' field is not a list, got %r", type(raw_experiences)
        )
        raw_experiences = []

    experiences = [_normalize_experience(exp) for exp in raw_experiences if isinstance(exp, dict)]
    skills = _normalize_skill_list(data.get("skills"))
    education = _normalize_education_list(data.get("education"))
    return ExtractedResume(experiences, skills, education)


# ---------------------------------------------------------------------------
# Post-extraction normalization (deterministic)
# ---------------------------------------------------------------------------


# Accept "YYYY-MM" or a bare "YYYY". DELIBERATELY PERMISSIVE — do not tighten
# to month-required (B2/ATS-conformance, blast-radius row 38): a year-only
# date failing this regex would drop `start_date`, sending the WHOLE role down
# the `experiences_dropped` path (`corpus_import._ingest_one_experience`) — the
# role vanishes instead of arriving flagged, the opposite of the import-
# surfacing intent. Year-only roles land, get counted in
# `experiences_needing_month`, and generation blocks until a month is added.
_DATE_RE = re.compile(r"^\d{4}(-\d{2})?$")


def _normalize_experience(raw: dict[str, Any]) -> ExtractedExperience:
    """Clean up an LLM-extracted experience, dropping fields that don't validate.

    Outcome-detection (has_outcome) is computed deterministically here rather
    than trusting the LLM — METRIC_RE in hardening.py is the project's
    canonical "does this bullet contain a verbatim quantity" check.
    """
    exp: ExtractedExperience = {
        "company": _clean_str(raw.get("company")),
        "start_date": _clean_str(raw.get("start_date")),
        "candidate_inferred_title": _clean_str(raw.get("candidate_inferred_title")),
        "bullets": [],
        "suggested_role_tags": _clean_tag_list(raw.get("suggested_role_tags")),
    }

    location = _clean_str(raw.get("location"))
    if location:
        exp["location"] = location

    summary = _clean_str(raw.get("summary"))
    exp["summary"] = summary or None

    end_date = raw.get("end_date")
    exp["end_date"] = None if end_date is None else _clean_str(end_date) or None

    raw_bullets = raw.get("bullets") or []
    if isinstance(raw_bullets, list):
        exp["bullets"] = [_normalize_bullet(b) for b in raw_bullets if isinstance(b, dict)]
        # Drop any bullet with empty text after normalization.
        exp["bullets"] = [b for b in exp["bullets"] if b.get("text")]

    # Drop experiences whose start date isn't a year (optionally with a month)
    # — but RETAIN what was extracted (company/title/bullets/etc.) instead of
    # collapsing to a blank sentinel. `start_date` stays "" — the signal
    # `onboarding.corpus_import._insert_or_merge_experience` reads to skip DB
    # insertion — but the caller now surfaces the raw payload to the user
    # ("N roles could not be parsed... review and add manually") instead of
    # the row vanishing with no trace (dropped-role telemetry,
    # fix/output-identity-and-dates).
    if not exp["start_date"] or not _DATE_RE.match(exp["start_date"]):
        exp["start_date"] = ""
        return exp

    return exp


def _normalize_bullet(raw: dict[str, Any]) -> ExtractedBullet:
    """Normalize a raw bullet dict into an ``ExtractedBullet`` (clean text, tags, derived outcome flag)."""
    text = _clean_str(raw.get("text"))
    return {
        "text": text,
        "suggested_tags": _clean_tag_list(raw.get("suggested_tags")),
        "has_outcome": bool(METRIC_RE.search(text)) if text else False,
    }


def _clean_str(value: object) -> str:
    """Return ``value`` stripped if it is a ``str``, else ``""``."""
    return value.strip() if isinstance(value, str) else ""


def _clean_tag_list(value: object) -> list[str]:
    """Lowercase, hyphenate-spaces, dedupe; drop non-string entries."""
    if not isinstance(value, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for raw in value:
        if not isinstance(raw, str):
            continue
        normalized = re.sub(r"\s+", "-", raw.strip().lower())
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        out.append(normalized)
    return out


def _normalize_skill_list(raw: object) -> list[str]:
    """Clean + case-insensitively dedup a raw LLM skills list (F-02).

    Preserves first-seen casing (verbatim from the résumé); drops
    non-strings and blanks. Downstream corpus dedup (against existing Skill
    rows) happens in `onboarding.corpus_import`, not here.
    """
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            continue
        name = item.strip()
        key = name.lower()
        if not name or key in seen:
            continue
        seen.add(key)
        out.append(name)
    return out


def _clean_date(value: object) -> str:
    """Return a date field as a stripped string.

    A model can send a bare year as a number (`2012`); that is kept as "2012". A bool
    is an int in Python and is not a year.
    """
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return _clean_str(value)


def _normalize_education_list(raw: object) -> list[ExtractedEducation]:
    """Clean a raw LLM education list (item 105).

    An entry without an institution is dropped: that column is the row's one
    required field. A date that is not "YYYY" or "YYYY-MM" becomes None and the
    entry is kept (unlike a role, an education row needs no date). An entry that
    repeats an earlier one (same institution, degree and field, case ignored) is
    dropped. Dedup against the candidate's stored rows happens in
    `onboarding.corpus_import`, not here.
    """
    if not isinstance(raw, list):
        return []
    out: list[ExtractedEducation] = []
    seen: set[tuple[str, str, str]] = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        institution = _clean_str(item.get("institution"))
        if not institution:
            continue
        degree = _clean_str(item.get("degree")) or None
        field = _clean_str(item.get("field")) or None
        key = (institution.lower(), (degree or "").lower(), (field or "").lower())
        if key in seen:
            continue
        seen.add(key)
        start_date = _clean_date(item.get("start_date"))
        end_date = _clean_date(item.get("end_date"))
        out.append(
            {
                "institution": institution,
                "degree": degree,
                "field": field,
                "start_date": start_date if _DATE_RE.match(start_date) else None,
                "end_date": end_date if _DATE_RE.match(end_date) else None,
            }
        )
    return out


__all__ = [
    "EXTRACT_EXPERIENCES_SYSTEM_PROMPT",
    "EXTRACT_REQUIRED_KEYS",
    "ExtractedBullet",
    "ExtractedEducation",
    "ExtractedExperience",
    "ExtractedResume",
    "extract_experiences",
    "extract_experiences_and_skills",
    "extract_resume",
]
