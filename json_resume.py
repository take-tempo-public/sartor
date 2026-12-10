"""JSON Resume v1.0 intermediate format — canonical structured shape.

Per docs/dev/PRODUCT_SHAPE.md §6.4, sartor. adopts JSON Resume v1.0
(jsonresume.org) as the canonical intermediate between the LLM's
markdown emit and the downstream renderers (.md, .docx, .pdf, HTML).

The LLM continues to emit markdown (preserves the existing prompt +
the no-near-duplicate rule + the markdown normalizer at
`generator._normalize_markdown`). This module lifts that markdown
into a structured JSON Resume document via deterministic parsing —
no LLM call.

Reference schema: https://jsonresume.org/schema/

Our corpus-specific fields (tags, scores, has_outcome, is_active,
variants) live under `meta.sartor.*` so the resulting document
still validates against the standard JSON Resume schema; themes that
don't know about sartor. extensions ignore them, our own renderers
read them.

Design constraints
------------------
- Best-effort and forgiving. Missing sections produce empty arrays
  rather than KeyErrors. Malformed lines fall through to
  `meta.sartor.unparsed` so nothing is silently dropped.
- Deterministic: same markdown in → same JSON out. No LLM, no
  network, no clock dependencies.
- Idempotent: re-parsing the markdown derived from emitting this
  document back produces an equivalent structure.
- Tolerant of the markdown normalizer's output (per
  `generator._normalize_markdown` — blank lines before headers,
  newlines before bullets, h2-title-on-its-own-line).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from typing import Any

# JSON Resume v1.0 schema URI — included on every document we emit so
# downstream validators / theme renderers can self-identify.
SCHEMA_URI = "https://raw.githubusercontent.com/jsonresume/resume-schema/v1.0.0/schema.json"

# Contact-line patterns
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
# Phone: tolerates "(555) 010-2200", "555-0142", "+1 555 010 2200"
_PHONE_RE = re.compile(r"\+?\d?[\s\-.]?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}")
# URL: full http(s), bare domain with a known TLD, or linkedin/github-style path
_URL_RE = re.compile(
    r"https?://[^\s|·]+"
    r"|(?:[a-z0-9\-]+\.)+(?:com|net|io|dev|me|app|org|co|ai)(?:/[^\s|·]*)?",
    re.IGNORECASE,
)

# Heading detectors
_H1_RE = re.compile(r"^#\s+(.+?)\s*$")
_H2_RE = re.compile(r"^##\s+(.+?)\s*$")
_H3_RE = re.compile(r"^###\s+(.+?)\s*$")
_BULLET_RE = re.compile(r"^-\s+(.+?)\s*$")

# Skills section item separator — sentence-case skill names, separated
# by ` · ` (sartor. brand), `, `, or one-per-line bullets.
_SKILLS_SPLIT_RE = re.compile(r"\s*[·•|,]\s+")

_BRACKET_OPEN = "(["
_BRACKET_CLOSE = ")]"

# ATS character scrub (owner-decided policy, fix/output-identity-and-dates):
# `[ ] { } " `` (backtick) are stripped outright — ATS parsers routinely choke
# on stray brackets/braces/quotes/backticks in résumé text. `<` / `>` are
# stripped ONLY when they form a tag-shaped pattern so a legitimate comparison
# like "<50ms" (no closing `>`) survives untouched while a copy-pasted HTML
# fragment ("<b>bold</b>") does not.
_ATS_UNSAFE_CHARS = '[]{}"`'
_ATS_TAG_SHAPED_RE = re.compile(r"<[^<>]{1,30}>")

# Presentation-boundary date formatting (owner-decided: numeric MM/YYYY —
# B2/ATS-conformance changed the separator from the 2026-05 MM-YYYY form).
# Storage stays ISO (YYYY-MM or YYYY) everywhere else — sorting depends on it;
# these patterns only recognize the ISO shape to reformat it for display.
_ISO_YEAR_MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")
_ISO_YEAR_ONLY_RE = re.compile(r"^\d{4}$")

# Map h2 title text → JSON Resume top-level key. Lowercased for matching.
#
# Aliases matter for FIDELITY, not just tidiness: any h2 title NOT in this map
# lands in `meta.sartor.unparsed` and is silently dropped from the HTML/PDF
# preview (the `.docx` writer now renders from this same parse, so an off-map
# heading would drop from BOTH — still consistent, but the user loses their
# Summary/Skills). A résumé that titles its sections "Professional Summary" or
# "Core Competencies" (very common) must map to the canonical keys so the
# content survives. Additions here are purely widening — they can only rescue a
# title that would otherwise be dropped, never re-route a canonical one.
_SECTION_MAP = {
    # — Summary —
    "summary": "_summary",
    "professional summary": "_summary",
    "summary of qualifications": "_summary",
    "career summary": "_summary",
    "executive summary": "_summary",
    "profile": "_summary",
    "professional profile": "_summary",
    "about": "_summary",
    "about me": "_summary",
    "objective": "_summary",
    # — Experience —
    "experience": "work",
    "work experience": "work",
    "professional experience": "work",
    "relevant experience": "work",
    "work history": "work",
    "employment": "work",
    "employment history": "work",
    "career history": "work",
    # — Skills —
    "skills": "skills",
    "technical skills": "skills",
    "core competencies": "skills",
    "core skills": "skills",
    "key skills": "skills",
    "areas of expertise": "skills",
    "competencies": "skills",
    "technical expertise": "skills",
    "technical proficiencies": "skills",
    "proficiencies": "skills",
    "skills & expertise": "skills",
    "skills and expertise": "skills",
    "expertise": "skills",
    # — Education —
    "education": "education",
    "education & training": "education",
    "education and training": "education",
    "academic background": "education",
    # — Certifications —
    "certifications": "certificates",
    "certificates": "certificates",
    "certification": "certificates",
    "licenses & certifications": "certificates",
    "licenses and certifications": "certificates",
    "credentials": "certificates",
    # — Projects —
    "projects": "projects",
    "key projects": "projects",
    "selected projects": "projects",
    "notable projects": "projects",
    # — Other standard sections —
    "publications": "publications",
    "selected publications": "publications",
    "awards": "awards",
    "awards & honors": "awards",
    "awards and honors": "awards",
    "honors & awards": "awards",
    "honors and awards": "awards",
    "languages": "languages",
    "interests": "interests",
    "volunteer": "volunteer",
    "volunteering": "volunteer",
    "volunteer experience": "volunteer",
    "community involvement": "volunteer",
    "references": "references",
}


def md_to_json_resume(markdown: str) -> dict[str, Any]:
    """Parse a normalized résumé markdown into a JSON Resume v1.0 dict.

    Best-effort: missing or malformed sections produce empty arrays;
    nothing is silently dropped (unparseable content lands under
    `meta.sartor.unparsed`).
    """
    doc: dict[str, Any] = {
        "$schema": SCHEMA_URI,
        "basics": {},
        "work": [],
        "education": [],
        "skills": [],
        "certificates": [],
        "projects": [],
        "meta": {
            "sartor": {
                "version": "1.0",
                "unparsed": [],
            },
        },
    }

    if not markdown or not markdown.strip():
        return doc

    lines = markdown.splitlines()
    # Step 1 — header block: everything before the first ##
    header_end = _find_first_h2_index(lines)
    _parse_header(lines[:header_end], doc)

    # Step 2 — walk sections by ##
    section_ranges = _section_ranges(lines, header_end)
    for title, start, end in section_ranges:
        section_body = lines[start + 1 : end]
        _parse_section(title, section_body, doc)

    return doc


# ---------------------------------------------------------------------
# Section detection
# ---------------------------------------------------------------------


def _find_first_h2_index(lines: list[str]) -> int:
    """Return the index of the first ``##`` heading line, or ``len(lines)`` if none."""
    for i, line in enumerate(lines):
        if _H2_RE.match(line):
            return i
    return len(lines)


def _section_ranges(lines: list[str], start_after: int) -> list[tuple[str, int, int]]:
    """Yield (title, start_line_index, end_line_index_exclusive) per h2."""
    ranges: list[tuple[str, int, int]] = []
    current_start: int | None = None
    current_title: str | None = None
    for i in range(start_after, len(lines)):
        m = _H2_RE.match(lines[i])
        if m:
            if current_start is not None and current_title is not None:
                ranges.append((current_title, current_start, i))
            current_title = m.group(1).strip()
            current_start = i
    if current_start is not None and current_title is not None:
        ranges.append((current_title, current_start, len(lines)))
    return ranges


# ---------------------------------------------------------------------
# Header (basics)
# ---------------------------------------------------------------------


def _parse_header(lines: list[str], doc: dict[str, Any]) -> None:
    """Pull # Name + the 1-2 subtitle/contact lines into doc['basics']."""
    basics: dict[str, Any] = doc["basics"]
    profiles: list[dict[str, str]] = []
    label_set = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        h1 = _H1_RE.match(stripped)
        if h1:
            basics["name"] = h1.group(1).strip()
            continue
        # Subsequent lines are subtitle and/or contact
        email_match = _EMAIL_RE.search(stripped)
        phone_match = _PHONE_RE.search(stripped)
        url_matches = _URL_RE.findall(stripped)

        if email_match:
            basics["email"] = email_match.group(0)
        if phone_match:
            basics["phone"] = phone_match.group(0)
        for url in url_matches:
            normalized = url if url.startswith("http") else f"https://{url}"
            network = _network_from_url(url)
            if network == "Website":
                basics["url"] = normalized
            else:
                profiles.append(
                    {
                        "network": network,
                        "url": normalized,
                        "username": _username_from_url(url),
                    }
                )

        # Treat a line with NO email / phone / URL as the label
        # (subtitle). The 1-2 lines after # Name are the typical
        # subtitle + contact split per the prompt's example.
        if not label_set and not email_match and not phone_match and not url_matches:
            basics["label"] = stripped
            label_set = True

    if profiles:
        basics["profiles"] = profiles


def _network_from_url(url: str) -> str:
    """Map a profile URL to its JSON Resume network label (LinkedIn/GitHub/Twitter/Mastodon, else ``"Website"``)."""
    u = url.lower()
    if "linkedin.com" in u:
        return "LinkedIn"
    if "github.com" in u:
        return "GitHub"
    if "twitter.com" in u or "x.com" in u:
        return "Twitter"
    if "mastodon" in u:
        return "Mastodon"
    return "Website"


def _username_from_url(url: str) -> str:
    """Best-effort username extraction from a profile URL."""
    parts = url.rstrip("/").split("/")
    return parts[-1] if parts else ""


# ---------------------------------------------------------------------
# Section dispatch
# ---------------------------------------------------------------------


def _parse_section(title: str, body: list[str], doc: dict[str, Any]) -> None:
    """Dispatch one résumé section (``title`` + ``body`` lines) into the JSON Resume ``doc`` by its mapped key."""
    key = _SECTION_MAP.get(title.strip().lower())
    if key == "_summary":
        doc["basics"]["summary"] = _collapse_paragraph(body)
    elif key == "work":
        doc["work"] = _parse_h3_entries(body, kind="work")
    elif key == "education":
        doc["education"] = _parse_h3_entries(body, kind="education")
    elif key == "skills":
        doc["skills"] = _parse_skills(body)
    elif key == "certificates":
        doc["certificates"] = _parse_simple_list(body, name_key="name")
    elif key == "projects":
        doc["projects"] = _parse_h3_entries(body, kind="project")
    elif key in {"publications", "awards", "languages", "interests", "volunteer", "references"}:
        doc[key] = _parse_simple_list(body, name_key="name")
    else:
        # Unknown section — log under meta.sartor.unparsed so nothing
        # is silently dropped, but don't crash.
        doc["meta"]["sartor"]["unparsed"].append(
            {
                "section": title,
                "raw": "\n".join(body).strip(),
            }
        )


def _collapse_paragraph(body: list[str]) -> str:
    """Join body lines into a single paragraph, preserving blank-line splits."""
    chunks: list[list[str]] = [[]]
    for line in body:
        if not line.strip():
            if chunks[-1]:
                chunks.append([])
        else:
            chunks[-1].append(line.strip())
    paragraphs = [" ".join(c) for c in chunks if c]
    return "\n\n".join(paragraphs).strip()


# ---------------------------------------------------------------------
# Experience / Education / Project — h3-delimited entries
# ---------------------------------------------------------------------


def _parse_h3_entries(body: list[str], kind: str) -> list[dict[str, Any]]:
    """Split body on `### `; parse each entry into a JSON Resume work/education/project dict."""
    entries: list[dict[str, Any]] = []
    current: list[str] | None = None
    for line in body:
        if _H3_RE.match(line):
            if current is not None:
                entries.append(_entry_from_chunk(current, kind))
            current = [line]
        elif current is not None:
            current.append(line)
    if current is not None:
        entries.append(_entry_from_chunk(current, kind))
    return entries


def _entry_from_chunk(chunk: list[str], kind: str) -> dict[str, Any]:
    """Parse one h3-led chunk into a JSON Resume entry."""
    header_line = chunk[0] if chunk else ""
    h3 = _H3_RE.match(header_line)
    header_text = h3.group(1) if h3 else header_line.lstrip("# ").strip()

    entry: dict[str, Any] = {}
    name, position, start, end = _split_h3_header(header_text)

    if kind == "work":
        # name → company, position → role title
        if name:
            entry["name"] = name
        if position:
            entry["position"] = position
    elif kind == "education":
        # name → institution; position carries `area — studyType` (either half may
        # be absent). Splitting here rather than in `_split_h3_header` keeps the
        # education-only rule out of a helper that work/ and project/ entries share.
        if name:
            entry["institution"] = name
        if position:
            area, study_type = split_education_position(position)
            if area:
                entry["area"] = area
            if study_type:
                entry["studyType"] = study_type
    else:  # project
        if name:
            entry["name"] = name
        if position:
            entry["description"] = position

    if start:
        entry["startDate"] = start
    if end:
        entry["endDate"] = end

    # Body lines that follow until next h3:
    #   - bare paragraph lines = role summary
    #   - "- " lines = highlights / bullets
    summary_parts: list[str] = []
    highlights: list[str] = []
    for line in chunk[1:]:
        s = line.strip()
        if not s:
            continue
        bm = _BULLET_RE.match(s)
        if bm:
            highlights.append(bm.group(1).strip())
        else:
            summary_parts.append(s)
    if summary_parts and kind != "project":
        entry["summary"] = " ".join(summary_parts)
    if highlights:
        entry["highlights"] = highlights

    return entry


def _split_h3_header(text: str) -> tuple[str, str, str, str]:
    r"""Split `Company, Position\\tStart – End` (or variants) into 4 strings.

    Returns (name, position, start, end). Any field may be empty.
    Tolerates: TAB separator before date; ", " separator between
    name and position; " — " separator as a position/name fallback;
    en-dash / em-dash / hyphen between dates.
    """
    name = position = start = end = ""

    # Date suffix: split on TAB if present, else nothing
    if "\t" in text:
        left, date_part = text.split("\t", 1)
    else:
        left = text
        date_part = ""

    # name / position split: prefer ", " (the prompt's canonical form);
    # fall back to " — " or " - " if no comma.
    if ", " in left:
        name, position = left.split(", ", 1)
    elif " — " in left:
        name, position = left.split(" — ", 1)
    else:
        name = left

    name = name.strip()
    position = position.strip()

    if date_part:
        # Date-range separator: en/em dash with optional surrounding
        # whitespace, OR hyphen-minus with REQUIRED surrounding whitespace.
        # The stricter rule on `-` prevents splitting inside ISO dates
        # like `2022-09` (which contain a hyphen with no spaces).
        parts = re.split(r"\s*[–—]\s*|\s+-\s+", date_part.strip(), maxsplit=1)
        if parts:
            start = parts[0].strip()
        if len(parts) > 1:
            end = parts[1].strip()

    return name, position, start, end


# ---------------------------------------------------------------------
# Shared split primitive — public (also used by evals.bootstrap)
# ---------------------------------------------------------------------


def split_outside_brackets(text: str, delim_re: re.Pattern[str]) -> list[str]:
    """Split `text` on `delim_re`, ignoring delimiters nested inside `()` / `[]`.

    Used wherever a free-text list (skills, keywords) is comma/pipe/middot-
    split: a delimiter inside a parenthetical or bracketed group (e.g.
    "Eval Framework Design (LLM-as-judge, rubric-based)") must not fragment
    the entry it belongs to. `delim_re` must not contain capturing groups —
    its pattern is embedded into an internal alternation.

    A stray closing bracket with no matching opener is ignored rather than
    letting tracked depth go negative (which would otherwise mask every
    later delimiter). An unclosed opening bracket makes the remainder of
    `text` one trailing token — the same "give up gracefully" behavior a
    plain split has on malformed input, just scoped to the tail instead of
    the whole string.
    """
    scan = re.compile(r"(?P<_b>[()\[\]])|(?P<_d>" + delim_re.pattern + r")")
    parts: list[str] = []
    start = 0
    depth = 0
    for m in scan.finditer(text):
        bracket = m.group("_b")
        if bracket:
            depth = max(0, depth + (1 if bracket in _BRACKET_OPEN else -1))
        elif depth == 0:
            parts.append(text[start : m.start()])
            start = m.end()
    parts.append(text[start:])
    return parts


# ---------------------------------------------------------------------
# Skills
# ---------------------------------------------------------------------


def _parse_skills(body: list[str]) -> list[dict[str, Any]]:
    """Parse a Skills section into JSON Resume skills[].

    Accepts three shapes:
      1. Single paragraph with `·` / `,` / `|` separators
      2. Bullet list (`- Skill`)
      3. Bullet list with grouped skills (`- Group: a, b, c`)

    Output: list of {"name": "...", ...} dicts. For shape 3, the group
    becomes the skill name and the comma-list becomes `keywords`.
    """
    if not body:
        return []

    # Pre-detect bullet-list shape
    has_bullets = any(_BULLET_RE.match(line.strip()) for line in body)
    skills: list[dict[str, Any]] = []

    if has_bullets:
        for line in body:
            m = _BULLET_RE.match(line.strip())
            if not m:
                continue
            text = m.group(1).strip()
            if ":" in text:
                # Grouped form
                group, items = text.split(":", 1)
                keywords = [
                    k.strip()
                    for k in split_outside_brackets(items, re.compile(r"\s*,\s*"))
                    if k.strip()
                ]
                skills.append({"name": group.strip(), "keywords": keywords})
            else:
                skills.append({"name": text})
        return skills

    # Single-paragraph form
    text = " ".join(line.strip() for line in body if line.strip())
    if not text:
        return []
    items = [s.strip() for s in split_outside_brackets(text, _SKILLS_SPLIT_RE) if s.strip()]
    return [{"name": item} for item in items]


# ---------------------------------------------------------------------
# Generic single-line entries (certifications, awards, etc.)
# ---------------------------------------------------------------------


def _parse_simple_list(body: list[str], name_key: str) -> list[dict[str, Any]]:
    """One non-empty line = one entry, mapped under `name_key`."""
    entries: list[dict[str, Any]] = []
    for line in body:
        s = line.strip()
        if not s:
            continue
        # Drop bullet markers if present
        bm = _BULLET_RE.match(s)
        if bm:
            s = bm.group(1).strip()
        entries.append({name_key: s})
    return entries


# ---------------------------------------------------------------------
# Inverse: JSON Resume dict → normalized résumé markdown
# ---------------------------------------------------------------------


def format_month_year(value: object) -> str:
    """Render a stored ISO date as the product's presentation format `MM/YYYY`.

    Accepts `YYYY-MM` or `YYYY` (owner-decided, fix/output-identity-and-dates;
    separator changed `-` → `/` in B2/ATS-conformance per RELEASE_ARC §Epic B).
    Storage stays ISO everywhere else — this is a presentation-boundary-only
    transform, never persisted. Best-effort: a value that isn't ISO-shaped
    (hand-typed, legacy, or already-formatted text) passes through unchanged
    rather than vanishing.
    """
    s = str(value).strip() if value else ""
    if not s:
        return ""
    m = _ISO_YEAR_MONTH_RE.match(s)
    if m:
        year, month = m.group(1), m.group(2)
        return f"{month}/{year}"
    return s


def format_date_range(start: object, end: object) -> str:
    """Render a presentation date range, tolerating either side missing.

    `MM/YYYY – MM/YYYY`, or `MM/YYYY – Present` when `start` is present and
    `end` is falsy — the DB's NULL-end-date-means-current convention (see
    `db.models.Experience.end_date`) applies uniformly to work AND education
    entries here. The single canonical presentation-boundary helper: used by
    `generator.py` (.docx), `json_resume_to_markdown` (.md), and the persona
    Jinja templates via `pdf_render.py`'s registered `date_range` global, so
    preview / download / PDF can never disagree on date formatting.
    """
    s = format_month_year(start)
    if not s:
        return format_month_year(end)
    e = format_month_year(end) if end else "Present"
    return f"{s} – {e}"


def is_month_precise(value: object) -> bool:
    """True when a stored ISO date string carries a month (`YYYY-MM`).

    The canonical month-precision predicate (B2/ATS-conformance). The corpus
    list's `needs_month` badge and the generate-time month block both resolve
    through this module so the two can never disagree. A value matching
    neither ISO shape is the date validators' jurisdiction
    (`blueprints/corpus/experiences.py`), not this predicate's.
    """
    s = str(value).strip() if value else ""
    return bool(_ISO_YEAR_MONTH_RE.match(s))


def needs_month_precision(start: object, end: object) -> bool:
    """True when either stored date is ISO year-only (`YYYY`) — the ATS-block rule.

    Year-only dates are the shape the B2 month hard block exists for
    (RELEASE_ARC §Epic B, B2): an ATS parsing `2022 – 2023` cannot place the
    role's duration, so generation refuses until a month is added. A falsy
    `end` is the NULL-means-current convention (`db.models.Experience.end_date`)
    and never blocks. Non-ISO text (legacy hand-typed values) is left to the
    create/edit validators rather than blocked here — the rule targets
    *imprecise* dates, not *malformed* ones.
    """

    def _year_only(v: object) -> bool:
        return bool(_ISO_YEAR_ONLY_RE.match(str(v).strip() if v else ""))

    return _year_only(start) or _year_only(end)


#: Separator between an education entry's `area` and `studyType` on the single
#: "position line" every renderer gives a degree. EM dash (U+2014), deliberately
#: NOT the EN dash (U+2013) `format_date_range` puts between dates: the two must
#: stay distinguishable. `_split_h3_header` prefers `", "` on the left (pre-TAB)
#: segment (`:453`), so WHEN AN INSTITUTION IS PRESENT this em dash is never
#: consumed as the name/position boundary. When the institution is ABSENT the
#: left segment is ambiguous and `_split_h3_header`'s `" — "` fallback (`:455-456`)
#: DOES collide with it: the whole `"Area — StudyType"` string re-parses into
#: `institution`, and `studyType` is lost on that cycle. This is pre-existing
#: behavior the emitter's `f"{a}, {b}" if (a and b) else (a or b)` idiom shares
#: with institution-less `work`/`project` entries, unchanged by this branch — see
#: `docs/dev/diagnosis/b1-education-render.md` F1.
EDUCATION_FIELD_SEPARATOR = " — "


def education_position_text(entry: Mapping[str, Any]) -> str:
    """Join an education entry's `area` and `studyType` into one position line.

    **Render both; never flip.** `corpus_to_json_resume._collect_education` maps
    `Education.degree -> area` and `Education.field -> studyType` — the reverse of
    the JSON Resume convention, where `studyType` is the degree. Which column really
    holds which is a question about stored data, not about renderers, so every
    surface shows both fields and none of them reorders the pair. Changing the
    mapping needs a data audit (owner constraint; see
    `docs/dev/diagnosis/b1-education-render.md` F-2).

    The single canonical helper for this join — used by `generator.py` (.docx) and
    `json_resume_to_markdown` (.md), and mirrored inline by the persona Jinja
    templates, which cannot import. That is the same "one presentation-boundary
    helper" arrangement `format_date_range` has, and for the same reason: Classic,
    Spacious, the `.docx` writer and the markdown round-trip had each silently
    dropped `studyType` before this helper existed — Modern and Tech had not.

    **A field the degree already names is printed once** (item 202): `studyType` is left
    out when `education_study_type` says it repeats `area`. Only `studyType` is ever
    dropped; `area` prints as stored.
    """
    area = str(entry.get("area") or "").strip()
    parts = [area, education_study_type(entry)]
    return EDUCATION_FIELD_SEPARATOR.join(p for p in parts if p)


def _fold_collapsed(text: str) -> str:
    """NFKC-normalize, casefold, and collapse every whitespace run to one space.

    NFKC first, so a decomposed accent (text pasted from macOS) or a full-width letter
    compares equal to its usual form; again after the casefold, which can decompose.
    """
    folded = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(unicodedata.normalize("NFKC", folded).split())


def education_study_type(entry: Mapping[str, Any]) -> str:
    """The `studyType` to show beside `area`, or `""` when `area` already names it.

    The rule (item 202): `studyType` is dropped when its NFKC-normalized, casefolded,
    whitespace-collapsed text occurs in `area`'s (folded the same way) as a whole run — the
    characters on each side of the match are neither a word character nor a dot. So
    `"B.S. in Computer Science"` with `"computer  science"` drops it, while `"B.S. Physics"`
    with `"CS"` and `"B.A."` with `"A"` keep it. An empty `area` drops nothing. The returned
    value is `studyType` stripped, never re-cased.

    The one definition of the rule: `education_position_text` (`.docx`, `.md`, the corpus
    résumé text) calls it, and the persona templates call it as the `education_study_type`
    Jinja global (`pdf_render._register_date_range_global`), so every surface agrees.
    """
    study = str(entry.get("studyType") or "").strip()
    area = _fold_collapsed(str(entry.get("area") or ""))
    folded = _fold_collapsed(study)
    if study and area and re.search(rf"(?<![\w.]){re.escape(folded)}(?![\w.])", area):
        return ""
    return study


def split_education_position(position: str) -> tuple[str, str]:
    """Inverse of `education_position_text`: `"Area — StudyType"` → `(area, studyType)`.

    A position carrying no separator is all `area` — which is both the pre-2026-08-13
    on-disk form and what a hand-written résumé produces, so the common case parses
    exactly as it always did.
    """
    if EDUCATION_FIELD_SEPARATOR in position:
        area, study_type = position.split(EDUCATION_FIELD_SEPARATOR, 1)
        return area.strip(), study_type.strip()
    return position.strip(), ""


def json_resume_to_markdown(doc: dict[str, Any]) -> str:
    """Serialize a JSON Resume v1.0 dict back to normalized résumé markdown.

    The deterministic inverse of `md_to_json_resume` for the fields sartor.
    populates (basics, work, skills, education, certificates). Generation-
    experience re-architecture Phase 4: the corpus-mode deterministic assemble
    uses this to derive an editable markdown representation of the frozen
    ``approved_composition`` (for the edit surface, the ``generated_resume_md``
    audit column, and the cover-letter résumé context) WITHOUT an LLM — the
    styled preview + download render the ``approved_composition`` dict directly,
    so this text is a secondary, editable view. Round-trips: re-parsing this
    output through ``md_to_json_resume`` reproduces the same core fields.
    ``meta.sartor.*`` provenance is intentionally NOT emitted (it is not part of
    the rendered résumé). Deterministic: no LLM, no clock, no randomness.
    """
    basics = doc.get("basics") or {}
    lines: list[str] = []
    name = str(basics.get("name") or "").strip()
    lines.append(f"# {name}".rstrip())
    label = str(basics.get("label") or "").strip()
    if label:
        lines.append(label)
    contact_bits: list[str] = []
    for key in ("email", "phone", "url"):
        if basics.get(key):
            contact_bits.append(str(basics[key]).strip())
    for p in basics.get("profiles") or []:
        if isinstance(p, dict) and p.get("url"):
            contact_bits.append(str(p["url"]).strip())
    if contact_bits:
        lines.append(" · ".join(contact_bits))

    summary = str(basics.get("summary") or "").strip()
    if summary:
        lines.extend(["", "## Summary", "", summary])

    work = doc.get("work") or []
    if work:
        lines.extend(["", "## Experience"])
        for w in work:
            if not isinstance(w, dict):
                continue
            lines.append("")
            company = str(w.get("name") or "").strip()
            position = str(w.get("position") or "").strip()
            header = f"{company}, {position}" if (company and position) else (company or position)
            dates = format_date_range(w.get("startDate"), w.get("endDate"))
            if dates:
                header = f"{header}\t{dates}" if header else dates
            lines.append(f"### {header}")
            role_summary = str(w.get("summary") or "").strip()
            if role_summary:
                lines.extend(["", role_summary])
            for h in w.get("highlights") or []:
                if str(h).strip():
                    lines.append(f"- {str(h).strip()}")

    skill_names = [
        str(s["name"]).strip()
        for s in (doc.get("skills") or [])
        if isinstance(s, dict) and str(s.get("name") or "").strip()
    ]
    if skill_names:
        lines.extend(["", "## Skills", "", " · ".join(skill_names)])

    education = doc.get("education") or []
    if education:
        lines.extend(["", "## Education"])
        for e in education:
            if not isinstance(e, dict):
                continue
            lines.append("")
            inst = str(e.get("institution") or "").strip()
            # `area — studyType`, so the field of study survives the round-trip
            # (`_entry_from_chunk` splits it back apart). An entry with no
            # `studyType` serializes byte-identically to the pre-2026-08-13 form.
            area = education_position_text(e)
            header = f"{inst}, {area}" if (inst and area) else (inst or area)
            dates = format_date_range(e.get("startDate"), e.get("endDate"))
            if dates:
                header = f"{header}\t{dates}" if header else dates
            lines.append(f"### {header}")
            for h in e.get("highlights") or []:
                if str(h).strip():
                    lines.append(f"- {str(h).strip()}")

    cert_names = [
        str(c["name"]).strip()
        for c in (doc.get("certificates") or [])
        if isinstance(c, dict) and str(c.get("name") or "").strip()
    ]
    if cert_names:
        lines.extend(["", "## Certifications"])
        lines.extend(f"- {n}" for n in cert_names)

    return "\n".join(lines).strip() + "\n"


# ---------------------------------------------------------------------
# Identity-field override (fix/output-identity-and-dates)
# ---------------------------------------------------------------------


def apply_identity_override(
    doc: dict[str, Any], identity: Mapping[str, Any] | None
) -> dict[str, Any]:
    """Overwrite `basics` identity fields from a live Candidate DB projection.

    Highest-severity fix in fix/output-identity-and-dates: a replayed context
    or an LLM's own markdown can carry stale or hallucinated identity fields
    (e.g. `candidate.online_profile_text` scraped content leaking a stray
    website into the header, or a pre-corpus context frozen from an old flat
    config) — this unconditionally re-resolves name/email/phone/linkedin/
    website from the CURRENT Candidate row (the same fields
    `corpus_to_json_resume.build_json_resume_from_corpus` reads for the live
    preview), overriding whatever the parsed markdown carried, so a download
    can never disagree with the corpus or the live preview on identity.

    `identity` keys: `name` / `email` / `phone` / `linkedin_url` /
    `website_url` — presence-conditional, mirroring
    `build_json_resume_from_corpus`'s `if candidate.X:` sets exactly: an
    absent/falsy key CLEARS the corresponding basics field rather than
    leaving whatever the markdown parsed (the DB is the single source of
    truth, not just a supplement). `profiles` is REPLACED wholesale (not
    merged) with LinkedIn-only-if-present — Candidate has no other profile
    columns, so a GitHub/Twitter/etc. URL the LLM wrote is exactly the kind
    of ungoverned content this override exists to strip.

    A `None` `identity` (no resolvable Candidate row — legacy/file-based
    generation with nothing to override from) is a no-op: `doc` is returned
    unchanged. Deterministic: no LLM, no network, no clock.
    """
    if identity is None:
        return doc
    basics = doc.get("basics")
    if not isinstance(basics, dict):
        basics = {}
        doc["basics"] = basics

    name = str(identity.get("name") or "").strip()
    if name:
        basics["name"] = name
    else:
        basics.pop("name", None)

    email = str(identity.get("email") or "").strip()
    if email:
        basics["email"] = email
    else:
        basics.pop("email", None)

    phone = str(identity.get("phone") or "").strip()
    if phone:
        basics["phone"] = phone
    else:
        basics.pop("phone", None)

    website = str(identity.get("website_url") or "").strip()
    if website:
        basics["url"] = website
    else:
        basics.pop("url", None)

    linkedin = str(identity.get("linkedin_url") or "").strip()
    if linkedin:
        basics["profiles"] = [
            {"network": "LinkedIn", "url": linkedin, "username": _linkedin_username(linkedin)}
        ]
    else:
        basics.pop("profiles", None)

    return doc


def _linkedin_username(url: str) -> str:
    """Pull the LinkedIn handle from a profile URL; best-effort, "" on unexpected formats."""
    if "/in/" in url:
        tail = url.rsplit("/in/", 1)[-1]
        return tail.split("/")[0].split("?")[0]
    return ""


# ---------------------------------------------------------------------
# ATS character scrub (owner-decided policy)
# ---------------------------------------------------------------------


def scrub_ats_unsafe(doc: dict[str, Any]) -> dict[str, Any]:
    """Recursively strip ATS-unsafe characters from every string leaf of a JSON Resume doc.

    `[ ] { } " `` (backtick) are stripped outright — common ATS parsers choke on
    stray brackets/braces/quotes/backticks in résumé text. `< >` are stripped
    ONLY as tag-shaped pairs (`_ATS_TAG_SHAPED_RE`, e.g. a copy-pasted HTML
    fragment) so a legitimate comparison like "<50ms" (no closing `>`) survives
    untouched, as does "C++" / "C#" (neither character is in the strip set).

    Every string actually changed is recorded into `meta.sartor.ats_scrubbed`
    (`[{"path": ..., "before": ..., "after": ...}, ...]`) so the UI can surface
    "N items adjusted"; the key is omitted entirely when nothing changed.

    Walks only the rendered-content keys (basics/work/education/skills/
    certificates/projects) — `$schema` and the rest of `meta` are bookkeeping,
    never rendered into the document, and are left untouched.

    Mutates `doc` in place and returns it. Deterministic: no LLM, no network,
    no clock. Called at the two finalization choke points —
    `generator.generate_resume()` (right after its `md_to_json_resume` parse)
    and `corpus_to_json_resume.build_json_resume_from_corpus` (right before it
    returns) — so freeze, preview, and every download share one scrub pass.
    """
    scrubbed: list[dict[str, str]] = []

    def _scrub_string(path: str, value: str) -> str:
        cleaned = _ATS_TAG_SHAPED_RE.sub("", value)
        cleaned = "".join(ch for ch in cleaned if ch not in _ATS_UNSAFE_CHARS)
        if cleaned != value:
            scrubbed.append({"path": path, "before": value, "after": cleaned})
        return cleaned

    def _walk(node: object, path: str) -> object:
        if isinstance(node, str):
            return _scrub_string(path, node)
        if isinstance(node, list):
            return [_walk(item, f"{path}[{i}]") for i, item in enumerate(node)]
        if isinstance(node, dict):
            return {k: _walk(v, f"{path}.{k}" if path else k) for k, v in node.items()}
        return node

    for key in ("basics", "work", "education", "skills", "certificates", "projects"):
        if key in doc:
            doc[key] = _walk(doc[key], key)

    if scrubbed:
        meta = doc.get("meta")
        if not isinstance(meta, dict):
            meta = {}
            doc["meta"] = meta
        sartor_meta = meta.get("sartor")
        if not isinstance(sartor_meta, dict):
            sartor_meta = {}
            meta["sartor"] = sartor_meta
        sartor_meta["ats_scrubbed"] = scrubbed

    return doc


# ---------------------------------------------------------------------
# ATS approved-font policy (B2/ATS-conformance — owner-decided)
# ---------------------------------------------------------------------

#: The ATS-approved output-font allow-list (RELEASE_ARC §Epic B, B2). Every
#: font NAME the product writes into generated output — `.docx` run/Normal
#: fonts, the cover-letter body, persona-companion CSS primaries — must be a
#: member; `map_to_approved_font` is the single mapping policy. This module is
#: the ATS *output-policy* home (beside `scrub_ats_unsafe`), which is why the
#: list lives here and not in `generator.py`. Expanding the list is item 43
#: (deferred, owner-gated).
APPROVED_FONTS = ("Arial", "Calibri", "Georgia")

# Best-effort family classification for off-list fonts: exact names first,
# then a serif/sans heuristic, then Arial. Deterministic and total — every
# input maps to a member of APPROVED_FONTS.
_FONT_MAP = {
    # humanist / modern-UI sans → Calibri
    "calibri": "Calibri",
    "candara": "Calibri",
    "carlito": "Calibri",
    "corbel": "Calibri",
    "lato": "Calibri",
    "open sans": "Calibri",
    "optima": "Calibri",
    "segoe ui": "Calibri",
    "trebuchet ms": "Calibri",
    # serif → Georgia
    "baskerville": "Georgia",
    "book antiqua": "Georgia",
    "cambria": "Georgia",
    "garamond": "Georgia",
    "georgia": "Georgia",
    "liberation serif": "Georgia",
    "merriweather": "Georgia",
    "palatino": "Georgia",
    "palatino linotype": "Georgia",
    "pt serif": "Georgia",
    "times": "Georgia",
    "times new roman": "Georgia",
    # grotesque / neo-grotesque / other sans → Arial
    "arial": "Arial",
    "arial narrow": "Arial",
    "franklin gothic": "Arial",
    "futura": "Arial",
    "gill sans": "Arial",
    "helvetica": "Arial",
    "helvetica neue": "Arial",
    "inter": "Arial",
    "liberation sans": "Arial",
    "roboto": "Arial",
    "tahoma": "Arial",
    "verdana": "Arial",
}


def map_to_approved_font(name: object) -> str:
    """Map any font name onto the ATS-approved allow-list (`APPROVED_FONTS`).

    Deterministic and total: a member passes through (canonical casing); a
    known off-list family maps to its nearest approved neighbor; an unknown
    serif-looking name goes to Georgia; anything else goes to Arial. An
    ABSENT name maps to Calibri — the `.docx` writer's historical no-template
    default, kept so absence keeps meaning what it always meant there.
    Callers own the decision of when absence should instead keep a surface's
    own neutral (`docx_to_persona_html._css_font_stack` does).
    """
    s = str(name).strip() if name else ""
    if not s:
        return "Calibri"
    key = s.lower()
    if key in _FONT_MAP:
        return _FONT_MAP[key]
    if "serif" in key and "sans" not in key:
        return "Georgia"
    return "Arial"
