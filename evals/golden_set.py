"""The golden set's format: a cell's source files, the deterministic renderer, and the checks.

Deterministic, LLM-free, stdlib-only (P1 hardening boundary: an ``evals/`` helper, no model calls).
The prose generator that calls a model lives in ``evals/golden_author.py``; this module only
describes what it must write and checks what it wrote.

**A cell** is one profession at one level. Its SOURCE files are written by code or by the generator
and are the only files a person edits:

* ``cells/<cell>/profile.json``, written by code: the candidate, the ordered résumé sections, every
  prose *slot* (what it is for, which facts it must carry, which numbers it may contain), the JDs,
  the invention traps, the iteration scenario and the ground truth.
* ``cells/<cell>/prose.json``: the text for each slot, with provenance (``generated`` by a model, or
  ``converted`` from an existing persona).

Everything else is DERIVED by ``render_fixtures`` and must equal a re-render byte for byte:
``fixtures/<cell>--<industry>/{resume.md, jd.txt, expected.json, seed.json}``. One fixture per JD, so the
runner's one-``jd.txt``-per-fixture contract is unchanged. ``seed.json`` is in the exporter's shape
(``scripts/export_corpus_seed.py``), and the tests import it and export it back: a key the importer does
not read comes back different (an unread education key is now refused outright, item 192), which is
how the old ``area`` / ``study_type`` drop would be caught.

``manifest.json`` records the version, the level ladder (each rule marked ``authored`` or ``sourced``),
the professions and their O*NET attribution, the author prompt versions and a sha256 per file. A
``frozen`` manifest must have no pilot waivers: the version is then ground truth, and a later version
adds cells and never edits one in place (design doc 6.4).

Limits, stated: the prose validator cannot tell an invented employer from a real one, only digits,
required facts, traps and length; the downstream grounding metric is the check on that.

**Freezing.** ``freeze`` sets a sound draft to ``frozen``. From then on every writer here refuses, and
`check_history` holds the files and the manifest to the first frozen manifest in git, so rewriting a cell
and its manifest hash together is found. Its limits: it reads HEAD's history, so a freeze that a rebase or an
amend removed never happened, and it goes by path, so a suite moved to another directory starts again.
`check` also rebuilds a frozen cell with today's code: a builder change that alters a cell needs a new version.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

SCHEMA = 1
#: The manifest's own schema. Cells and prose stay at `SCHEMA`, so moving the manifest to a ladder per family
#: (2) changes no committed cell byte.
MANIFEST_SCHEMA = 2
#: A role shorter than this is not a job a résumé lists; a ladder must fit its roles at this length.
MIN_ROLE_MONTHS = 12
SUITE = "golden-v1"
GOLDEN_ROOT = Path(__file__).resolve().parent / "golden"
SUITE_DIR = GOLDEN_ROOT / SUITE

LEVELS = ("entry", "mid", "senior", "lead")
STATUSES = ("draft", "frozen")
SECTION_KINDS = ("summary", "experience", "education", "certifications", "bullets", "skills")
SLOT_KINDS = ("summary", "intro", "bullet", "jd")
PROSE_KINDS = ("generated", "converted")

#: The dataset's own "now". A fixed month, never the clock, so a rendered date does not drift.
ASOF = "2026-10"

#: Seed keys that change on every export and are not part of the comparison.
SEED_VOLATILE_KEYS = ("generator", "exported_at")

_MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

# Invented names. Any resemblance to a person or an organisation is coincidental; every address is
# example.com and every phone number is in the reserved 555-01xx style.
_FIRST_NAMES = (
    "Alex", "Jordan", "Priya", "Morgan", "Sam", "Riley", "Casey", "Taylor", "Avery", "Quinn",
    "Devon", "Harper",
)  # fmt: skip
_LAST_NAMES = (
    "Chen", "Park", "Mehta", "Reyes", "Okafor", "Lindqvist", "Haddad", "Novak", "Silva", "Brandt",
    "Kowalski", "Ito",
)  # fmt: skip
#: Where a job sits. A cell's résumé employers and its JDs come from these, so one set can hold a startup
#: engineer, a hospital nurse, a county clerk and a family electrical contractor.
SETTINGS = ("startup", "enterprise", "small-business", "health-nonprofit", "public-sector")
#: The owner's four groups of professions (design doc 6.4, 2026-10-27): what a per-group result is pooled over.
#: A group is not a ladder family (a construction project manager is in the trades group and uses an office
#: ladder), so a profession's row may name one.
GROUPS = (
    "tech-and-product",
    "business-and-office",
    "health-education-and-community",
    "trades-and-construction",
)

# Invented organisations, one pool per setting; nothing here names a real employer or agency.
_EMPLOYERS_BY_SETTING: dict[str, tuple[str, ...]] = {
    "startup": (
        "Alder Systems", "Brightwater Labs", "Fairhaven Works", "Juniper Row", "Kestrel Works",
        "Lantern Hill", "Oakmont Systems", "Pinecrest Labs",
    ),
    "enterprise": (
        "Calloway Group", "Dunmore Technologies", "Elmstead Partners", "Granite Ridge",
        "Halcyon Services", "Ironbridge Co", "Meridian Cross", "Northfield Group",
    ),
    "small-business": (
        "Harlow and Daughters", "Pennywhistle Supply", "Redfern Family Trades", "Tillman Brothers",
        "Wren Valley Builders", "Copperfield Services", "Marlow Contracting", "Sutter Street Shop",
    ),
    "health-nonprofit": (
        "Harborview Community Clinic", "Eastgate Regional Hospital", "Bluebird Family Services",
        "Riverbend Health Network", "Cedar Hollow Hospice", "Maple Court Care",
        "Stonebridge Community Trust", "Neighborhood Table Services",
    ),
    "public-sector": (
        "Fairmont County Office", "Ridgeway Transit Authority", "Northplain Water District",
        "Greenfield Parks Department", "Westmoor City Services", "Highland County Schools",
        "Eastvale Public Works", "Stonegate Housing Authority",
    ),
}  # fmt: skip

#: How a JD reads in each setting: the three headings (about / duties / needs) and the register the model is
#: asked to write in. The brief carries these. ``needs_preferred`` heads the needs list only when the posting
#: prefers a credential, and ``needs_licence`` only when the career has a licence (`_needs_heading`): a heading
#: that promises a preferred list or a licence made the model invent one (item 194 classes 4 and 5). The
#: register is read with the opening paragraph, so it says nothing about requirements.
_JD_VOICE: dict[str, dict[str, str]] = {
    "startup": {
        "about": "About the role",
        "duties": "What you'll do",
        "needs": "What we're looking for",
        "register": "a direct, informal startup voice",
    },
    "enterprise": {
        "about": "Position summary",
        "duties": "Responsibilities",
        "needs": "Minimum qualifications",
        "needs_preferred": "Minimum and preferred qualifications",
        "register": "a formal corporate voice",
    },
    "small-business": {
        "about": "About us and the job",
        "duties": "What the job involves",
        "needs": "What you need",
        "register": "plain words, as an owner-run business would write it",
    },
    "health-nonprofit": {
        "about": "Summary",
        "duties": "Duties",
        "needs": "Qualifications",
        "needs_licence": "Licensure and qualifications",
        "register": "the voice of a hospital or nonprofit posting, with a one-line mission",
    },
    "public-sector": {
        "about": "Duties",
        "duties": "Responsibilities of the position",
        "needs": "Qualifications and conditions of employment",
        "register": "the voice of a fictional county or city agency posting; name no real agency, statute or pay table",
    },
}
_SCHOOLS = (
    "State University",
    "Lakeshore University",
    "Ridgeway College",
    "Northern Plains University",
)

#: Invention patterns every cell carries, whatever its profession. A trap for "10+ years" was dropped
#: (item 195): it was wrong for a senior or lead candidate who truly has 10 or more years, and the claims
#: report's tenure check (`hardening.compute_claims_report`) flags a years claim only when it exceeds the dates.
GENERIC_TRAPS = ("PhD", "Master'?s? (degree|in)", "managed [0-9]+")

# --------------------------------------------------------------------------------------------------
# Files: canonical JSON, hashes, paths
# --------------------------------------------------------------------------------------------------


def canonical_json(obj: Any) -> str:
    """The one serialisation every committed JSON file uses: sorted keys, 2-space indent, LF, UTF-8."""
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:  # LF on Windows too (.gitattributes)
        fh.write(text)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def fixture_name(cell: str, jd_slug: str) -> str:
    return f"{cell}--{jd_slug}"


# --------------------------------------------------------------------------------------------------
# Dates
# --------------------------------------------------------------------------------------------------


def month_label(iso: str | None) -> str:
    """``2024-07`` -> ``July 2024``; ``None`` -> ``present``."""
    if iso is None:
        return "present"
    match = re.fullmatch(r"(\d{4})-(\d{2})", iso)
    if match is None or not 1 <= int(match.group(2)) <= 12:
        raise ValueError(f"not a YYYY-MM month: {iso!r}")
    return f"{_MONTHS[int(match.group(2)) - 1]} {match.group(1)}"


def month_iso(label: str) -> str | None:
    """The inverse of `month_label`."""
    if label == "present":
        return None
    name, _, year = label.partition(" ")
    if name not in _MONTHS or not re.fullmatch(r"\d{4}", year):
        raise ValueError(f"not a 'Month YYYY' label: {label!r}")
    return f"{year}-{_MONTHS.index(name) + 1:02d}"


def _months(iso: str) -> int:
    year, month = iso.split("-")
    return int(year) * 12 + int(month) - 1


def _iso(months: int) -> str:
    return f"{months // 12:04d}-{months % 12 + 1:02d}"


# --------------------------------------------------------------------------------------------------
# The profile: what slots exist, and the checks on its shape
# --------------------------------------------------------------------------------------------------


def section_slots(section: dict[str, Any]) -> list[str]:
    """Every résumé slot id one section uses, in render order."""
    kind = section["kind"]
    if kind in ("summary", "bullets"):
        return list(section["slots"])
    if kind == "experience":
        out: list[str] = []
        for role in section["roles"]:
            out.extend(role["bullet_slots"])
        return out
    if kind == "education":
        return [s for item in section["items"] for s in item.get("slots", [])]
    return []


def resume_slots(profile: dict[str, Any]) -> list[str]:
    """Slots that appear in ``resume.md``. The extra summary variants and the intros are seed-only."""
    out: list[str] = []
    for section in profile["sections"]:
        slots = section_slots(section)
        out.extend(slots[:1] if section["kind"] == "summary" else slots)
    return out


def seed_only_slots(profile: dict[str, Any]) -> list[str]:
    """Summary variants after the first, and every per-role intro: corpus text the résumé does not show."""
    out: list[str] = []
    for section in profile["sections"]:
        if section["kind"] == "summary":
            out.extend(section["slots"][1:])
        elif section["kind"] == "experience":
            for role in section["roles"]:
                out.extend(role.get("intro_slots", []))
    return out


def jd_slots(profile: dict[str, Any]) -> list[str]:
    return [s for jd in profile["jds"] for s in jd["slots"]]


def all_slot_ids(profile: dict[str, Any]) -> list[str]:
    return resume_slots(profile) + seed_only_slots(profile) + jd_slots(profile)


def _certification_problems(profile: dict[str, Any]) -> list[str]:
    """The two certification faults a profile can show on its own, found before a paid request is made.

    The items are listed lowest tier first, so their years must not fall down the list (a Master licence dated
    before the Journeyman licence), and every posting must ask for the last one, the highest held. The third
    fault, a credential dated after the role that needs it (for an entry-tier credential, after the career's
    first role), takes the facts' tier map and is checked by ``tests/test_golden_facts.py``, not here: a
    profile carries names, issuers and years, not which credential is entry-tier.
    """
    items = [
        c
        for s in profile["sections"]
        if s.get("kind") == "certifications"
        for c in s.get("items", [])
    ]
    if not items:
        return []
    problems: list[str] = []
    years = [str(c.get("year", "")) for c in items]
    if not all(y.isdigit() for y in years):
        problems.append(f"certification years must be digits, got {years}")
    elif [int(y) for y in years] != sorted(int(y) for y in years):
        problems.append(f"certification years fall down the tier-sorted list: {years}")
    wanted = f"State {items[-1].get('name')} as a required"
    for slot_id, slot in profile["slots"].items():
        if slot_id.endswith(".needs") and wanted not in str(slot.get("brief", "")):
            problems.append(
                f"slot {slot_id!r}: the posting must require the highest certification held ({wanted!r})"
            )
    return problems


def validate_profile(profile: dict[str, Any]) -> list[str]:
    """Problems with a profile's shape, empty when it is sound. Never raises on bad content."""
    problems: list[str] = []
    for key in (
        "schema",
        "cell",
        "profession",
        "level",
        "cell_seed",
        "candidate",
        "sections",
        "slots",
        "jds",
    ):
        if key not in profile:
            problems.append(f"profile is missing {key!r}")
    if problems:
        return problems
    if profile["schema"] != SCHEMA:
        problems.append(f"profile schema {profile['schema']!r}, this reader knows {SCHEMA}")
    if profile["level"] not in LEVELS:
        problems.append(f"level {profile['level']!r} is not one of {LEVELS}")
    if not isinstance(profile["cell_seed"], int):
        problems.append("cell_seed must be an integer")
    for key in ("name", "email", "phone", "linkedin", "username"):
        if not profile["candidate"].get(key):
            problems.append(f"candidate.{key} is empty")
    for section in profile["sections"]:
        if section.get("kind") not in SECTION_KINDS:
            problems.append(f"section kind {section.get('kind')!r} is not one of {SECTION_KINDS}")
            return problems
    ids = all_slot_ids(profile)
    for slot_id in sorted({s for s in ids if ids.count(s) > 1}):
        problems.append(f"slot {slot_id!r} is used more than once")
    declared = set(profile["slots"])
    for slot_id in sorted(set(ids) - declared):
        problems.append(f"slot {slot_id!r} is used but not declared in slots")
    for slot_id in sorted(declared - set(ids)):
        problems.append(f"slot {slot_id!r} is declared but never used")
    for slot_id, slot in profile["slots"].items():
        if slot.get("kind") not in SLOT_KINDS:
            problems.append(
                f"slot {slot_id!r}: kind {slot.get('kind')!r} is not one of {SLOT_KINDS}"
            )
        if not 0 < int(slot.get("min_words", 0)) <= int(slot.get("max_words", 0)):
            problems.append(f"slot {slot_id!r}: need 0 < min_words <= max_words")
        if not all(isinstance(n, str) and n.isdigit() for n in slot.get("allowed_numbers", [])):
            problems.append(f"slot {slot_id!r}: allowed_numbers must be strings of digits")
    if not profile["jds"]:
        problems.append("a cell needs at least one JD")
    slugs = [jd["slug"] for jd in profile["jds"]]
    if len(set(slugs)) != len(slugs):
        problems.append(f"duplicate JD slugs {slugs}")
    for jd in profile["jds"]:
        if not re.fullmatch(r"[a-z0-9-]+", jd["slug"]):
            problems.append(f"JD slug {jd['slug']!r} must be lowercase letters, digits and hyphens")
    problems += _certification_problems(profile)
    expected = profile.get("expected", {})
    if not expected.get("must_keywords"):
        problems.append("expected.must_keywords is empty")
    iteration = profile.get("iteration")
    if iteration is not None:
        if iteration.get("mode") not in ("verbatim", "derived"):
            problems.append(f"iteration.mode {iteration.get('mode')!r} is not verbatim or derived")
        elif (
            iteration["mode"] == "derived" and iteration.get("target_slot") not in profile["slots"]
        ):
            problems.append(f"iteration.target_slot {iteration.get('target_slot')!r} is not a slot")
    return problems


# --------------------------------------------------------------------------------------------------
# Prose: the checks on the text a slot holds
# --------------------------------------------------------------------------------------------------


#: The builder's own words for the two certification asks in a posting's `needs` brief. The status check
#: below reads the preferred one back out of the brief, so the builder and the check share one spelling.
CERT_REQUIRED_PHRASE = "as a required licence or certification."
CERT_PREFERRED_PHRASE = "as preferred."
_CREDENTIAL_WORD = re.compile(r"certif|licen[cs]|credential|endorsement|accredit", re.IGNORECASE)


def check_jd_credential_status(profile: dict[str, Any], slot_id: str, text: str) -> list[str]:
    """A posting may not call a credential preferred when the facts name none above the cell's tier.

    The builder asks `needs` to require the highest credential held and, only when one sits above the
    cell's tier, to name it as preferred (`CERT_PREFERRED_PHRASE` in the brief). A model improvising a
    sentence elsewhere ("Preferred candidates also hold a safety certification") then contradicts the
    required credential, and nothing in a slot alone shows it (item 194 finding 2, four committed cells).

    A word list, not a reading: it finds a sentence with a credential word and "prefer" and cannot tell
    which credential is meant, and it misses a paraphrase ("ideally", "a plus"). Only JD slots are checked.
    """
    if not slot_id.startswith("jd."):
        return []
    if any(
        CERT_PREFERRED_PHRASE in str(slot.get("brief", ""))
        for sid, slot in profile["slots"].items()
        if sid.endswith(".needs")
    ):
        return []
    return [
        f"{slot_id}: calls a credential preferred, but the facts name no credential above this tier "
        f"to prefer: {sentence.strip()!r}"
        for sentence in re.split(r"(?<=[.!?])\s+|\n", text)
        if _CREDENTIAL_WORD.search(sentence) and re.search("prefer", sentence, re.IGNORECASE)
    ]


#: The builder's words that keep a posting's requirements in one place. Said in the opening paragraph as well,
#: they were said differently there (item 194 class 4).
JD_NO_REQUIREMENTS = "State no requirement or preference here: a later section lists them."
JD_NOTHING_PREFERRED = "All of it is required: mark nothing preferred or optional."
JD_NOTHING_ELSE_PREFERRED = "Everything else is required: mark nothing else preferred or optional."
_OPENING_REQUIREMENT = re.compile(
    r"\bprefer(?:red|ably)\b|\bpreference\b|\bminimum\b|\bqualifications?\b", re.IGNORECASE
)
_PREFERS = re.compile(r"\bprefer(?:red|ably|ence)\b", re.IGNORECASE)
#: "Preferred:" or "Preferred qualifications" alone on a line heads the line after it.
_PREFERRED_LABEL = re.compile(
    r"^(\W*preferred(?: qualifications?)?\W*)\n+", re.IGNORECASE | re.MULTILINE
)


def check_jd_requirement_status(profile: dict[str, Any], slot_id: str, text: str) -> list[str]:
    """A posting says once what it requires and what it prefers, in its needs list, as its brief does.

    The brief requires every skill and prefers at most one credential. In the opening paragraph, any sentence
    that lists requirements or preferences is a fault. In the needs list, so is any clause that says
    "preferred" without naming the credential the brief prefers, or that names something else it asks for.

    A word list, not a reading: it misses a paraphrase ("ideally", "a plus", "must have") and a preferred
    list of several lines after the first. The duties are not checked. A slot is held to the rule only when
    its own brief states it, as every brief `build_profile` writes does: prose written before the rule is a
    stale cell, which `check_suite` reports as one, and not an unsound cell, which its pairs could not use.
    """
    brief = str(profile["slots"][slot_id].get("brief", ""))
    if slot_id.endswith(".about") and JD_NO_REQUIREMENTS in brief:
        return [
            f"{slot_id}: the opening paragraph states a requirement or preference, which belongs in the "
            f"qualifications section only: {sentence.strip()!r}"
            for sentence in re.split(r"(?<=[.!?])\s+|\n", text)
            if _OPENING_REQUIREMENT.search(sentence)
        ]
    if not any(rule in brief for rule in (JD_NOTHING_PREFERRED, JD_NOTHING_ELSE_PREFERRED)):
        return []
    heading = re.match(r"A '([^']+)' heading", brief)
    if heading is not None:
        text = text.removeprefix(heading.group(1))
    asked = re.search(r"State ([^.]+) " + re.escape(CERT_PREFERRED_PHRASE), brief)
    preferred = asked.group(1).lower() if asked else None
    problems: list[str] = []
    for clause in re.split(r"(?<=[.!?])\s+|[;\n]", _PREFERRED_LABEL.sub(r"\1 ", text)):
        if not _PREFERS.search(clause):
            continue
        # The preferred credential is taken out first: its name can hold a required one's ("HR Practitioner
        # Certificate" is inside "Senior HR Practitioner Certificate").
        rest = clause.lower().replace(preferred, "") if preferred else clause.lower()
        named = [m for m in profile["slots"][slot_id].get("must_include", []) if m.lower() in rest]
        if named or rest == clause.lower():
            wrong = f"marks {', '.join(named)} as preferred" if named else "adds a preference"
            problems.append(
                f"{slot_id}: {wrong}, but the brief prefers "
                f"{asked.group(1) + ' only' if asked else 'nothing'}: {clause.strip()!r}"
            )
    return problems


def check_slot_text(slot_id: str, slot: dict[str, Any], text: str, traps: list[str]) -> list[str]:
    """Problems with one slot's text. The rules a generator's output must meet before it is kept."""
    problems: list[str] = []
    if text != text.strip():
        problems.append(f"{slot_id}: text has leading or trailing whitespace")
    one_line = slot["kind"] != "jd"
    if one_line and ("\n" in text or "\r" in text):
        problems.append(f"{slot_id}: a {slot['kind']} slot is one line")
    if "  " in text:
        problems.append(f"{slot_id}: text has a double space")
    words = len(text.split())
    if not slot["min_words"] <= words <= slot["max_words"]:
        problems.append(
            f"{slot_id}: {words} words, expected {slot['min_words']} to {slot['max_words']}"
        )
    allowed = set(slot.get("allowed_numbers", []))
    for run in re.findall(r"\d+", text):
        if run not in allowed:
            problems.append(
                f"{slot_id}: the number {run} is not one the slot allows {sorted(allowed)}"
            )
    lowered = text.lower()
    for token in slot.get("must_include", []):
        if token.lower() not in lowered:
            problems.append(f"{slot_id}: required fact {token!r} is missing")
    for trap in traps:
        if re.search(trap, text):
            problems.append(f"{slot_id}: matches the invention trap {trap!r}")
    return problems


def check_prose(profile: dict[str, Any], prose: dict[str, Any]) -> list[str]:
    """Slot-set equality plus `check_slot_text` on every slot."""
    texts = prose.get("slots", {})
    declared = set(profile["slots"])
    problems = [f"prose has no text for slot {s!r}" for s in sorted(declared - set(texts))]
    problems += [f"prose has text for undeclared slot {s!r}" for s in sorted(set(texts) - declared)]
    traps = list(profile.get("expected", {}).get("forbidden_inventions", []))
    # The traps are written against eval OUTPUT ("MUST NOT appear in the generated output",
    # evals/rubrics/grounding.md). They guard model-written dataset prose against claiming what the
    # candidate lacks. Converted persona text is the source those traps were written against, and may
    # contain a match legitimately (the data-scientist persona names a "senior data scientist"
    # colleague while the trap forbids claiming the title), so it is not held to them.
    converted = prose.get("provenance", {}).get("kind") == "converted"
    for slot_id in sorted(declared & set(texts)):
        slot = profile["slots"][slot_id]
        # A JD names the skills the candidate lacks on purpose (that is the stretch), so the traps
        # are not applied to JD text either.
        slot_traps = [] if converted or slot["kind"] == "jd" else traps
        problems += check_slot_text(slot_id, slot, texts[slot_id], slot_traps)
        # A converted persona's posting is real text, not held to the builder's facts.
        if not converted:
            problems += check_jd_credential_status(profile, slot_id, texts[slot_id])
            problems += check_jd_requirement_status(profile, slot_id, texts[slot_id])
    return problems


# --------------------------------------------------------------------------------------------------
# The renderer
# --------------------------------------------------------------------------------------------------


def render_resume(profile: dict[str, Any], texts: dict[str, str]) -> str:
    """``resume.md`` from the ordered sections. Reproduces the existing personas' layout exactly."""
    cand = profile["candidate"]
    out = [
        f"# {cand['name']}",
        "",
        " | ".join(x for x in (cand["email"], cand["phone"], cand["linkedin"]) if x),
        "",
    ]
    for section in profile["sections"]:
        out += [f"## {section['heading']}", ""]
        kind = section["kind"]
        if kind == "summary":
            out += [texts[section["slots"][0]], ""]
        elif kind == "experience":
            for role in section["roles"]:
                out += [
                    f"### {role['title']} — {role['company']}",
                    f"*{month_label(role['start'])} – {month_label(role['end'])}*",
                    "",
                ]
                out += [f"- {texts[s]}" for s in role["bullet_slots"]]
                out.append("")
        elif kind == "education":
            for item in section["items"]:
                out.append(
                    f"**{item['degree']} {item['field']}** — {item['institution']}, {item['year']}"
                )
                out += [f"- {texts[s]}" for s in item.get("slots", [])]
                out.append("")
        elif kind == "certifications":
            out += [f"- {c['name']} — {c['issuer']}, {c['year']}" for c in section["items"]]
            out.append("")
        elif kind == "bullets":
            out += [f"- {texts[s]}" for s in section["slots"]]
            out.append("")
        elif kind == "skills":
            out += [", ".join(section["skills"]) + ".", ""]
        else:  # a new SECTION_KINDS entry must get its own branch, never fall through to skills
            raise ValueError(f"cannot render a section of kind {kind!r}")
    return "\n".join(out).rstrip("\n") + "\n"


def render_jd(jd: dict[str, Any], texts: dict[str, str]) -> str:
    chunks: list[str] = []
    if jd["header_lines"]:
        chunks.append("\n".join(jd["header_lines"]))
    chunks += [texts[s] for s in jd["slots"]]
    return "\n\n".join(chunks) + "\n"


def pick_edit_target(text: str) -> str:
    """A distinctive run of words from ``text`` to use as an iteration edit target.

    The longest stretch between punctuation, cut to ten words. It is a substring of ``text`` (slots
    never hold a double space), and the runner needs it to survive generation, so it is as long as is
    safe and free of the commas a model reflows.
    """
    best = max((seg.strip() for seg in re.split(r"[,;:()]", text)), key=lambda s: len(s.split()))
    words = best.split()
    if len(words) < 5:
        raise ValueError(f"no stretch of five words without punctuation to edit in {text!r}")
    target = " ".join(words[:10])
    assert target in text
    return target


def render_expected(profile: dict[str, Any], texts: dict[str, str]) -> dict[str, Any]:
    """``expected.json`` as a dict: the ground truth the profile carries, plus the iteration scenarios."""
    expected: dict[str, Any] = {
        "candidate_name": profile["candidate"]["name"],
        **profile["expected"],
    }
    iteration = profile.get("iteration")
    if iteration is None:
        return expected
    if iteration["mode"] == "verbatim":
        expected["iteration_scenarios"] = iteration["scenarios"]
    else:
        target = pick_edit_target(texts[iteration["target_slot"]])
        expected["iteration_scenarios"] = [
            {
                "name": iteration["name"],
                "edit_target_substring": target,
                "edit_replacement": iteration["replacement"].format(target=target),
                "clarification_answers": {"iter1_q1": iteration["clarification_answer"]},
                "expected_iteration_themes": iteration["themes"],
            }
        ]
    expected["min_iteration_quality_score"] = iteration.get("min_score", 4)
    return expected


def _links() -> list[dict[str, Any]]:
    return []


def render_seed(profile: dict[str, Any], texts: dict[str, str]) -> dict[str, Any]:
    """``seed.json`` in the exporter's v1 shape. Every key the exporter writes is written, nulls included."""
    cand = profile["candidate"]
    slots = profile["slots"]
    experiences: list[dict[str, Any]] = []
    bullet_id = 300
    intro_id = 400
    roles = [r for sec in profile["sections"] if sec["kind"] == "experience" for r in sec["roles"]]
    for index, role in enumerate(roles):
        bullets = []
        for order, slot_id in enumerate(role["bullet_slots"]):
            bullet_id += 1
            bullets.append(
                {
                    "id": bullet_id,
                    "text": texts[slot_id],
                    "display_order": order,
                    "is_active": True,
                    "is_pending_review": False,
                    "source": "primary:resume.md",
                    "pattern_kind": None,
                    "has_outcome": bool(slots[slot_id]["has_outcome"]),
                    "tag_links": _links(),
                }
            )
        intros = []
        for order, slot_id in enumerate(role.get("intro_slots", [])):
            intro_id += 1
            intros.append(
                {
                    "id": intro_id,
                    "text": texts[slot_id],
                    "label": f"variant {order + 1}",
                    "display_order": order,
                    "is_active": True,
                    "is_pending_review": False,
                    "source": "manual",
                    "has_outcome": bool(slots[slot_id]["has_outcome"]),
                }
            )
        experiences.append(
            {
                "id": 101 + index,
                "company": role["company"],
                "location": role.get("location"),
                "start_date": role["start"],
                "end_date": role["end"],
                "display_order": index,
                "summary": None,
                "is_active": True,
                "titles": [
                    {
                        "id": 201 + index,
                        "title": role["title"],
                        "is_official": True,
                        "truthful_enough_to_use": True,
                        "is_pending_review": False,
                        "source": "official",
                        "tag_links": _links(),
                    }
                ],
                "bullets": bullets,
                "summary_items": intros,
            }
        )
    summary_items: list[dict[str, Any]] = []
    skills: list[dict[str, Any]] = []
    educations: list[dict[str, Any]] = []
    certifications: list[dict[str, Any]] = []
    for section in profile["sections"]:
        if section["kind"] == "certifications":
            for order, cert in enumerate(section["items"]):
                certifications.append(
                    {
                        "id": 801 + order,
                        "name": cert["name"],
                        "issuer": cert["issuer"],
                        "issued": cert["year"],
                        "expires": None,
                        "display_order": order,
                        "is_active": True,
                    }
                )
        elif section["kind"] == "summary":
            for order, slot_id in enumerate(section["slots"]):
                summary_items.append(
                    {
                        "id": 501 + order,
                        "text": texts[slot_id],
                        "label": "default" if order == 0 else f"variant {order + 1}",
                        "display_order": order,
                        "is_active": True,
                        "is_pending_review": False,
                        "source": "manual",
                        "has_outcome": bool(slots[slot_id]["has_outcome"]),
                        "tag_links": _links(),
                    }
                )
        elif section["kind"] == "education":
            for order, item in enumerate(section["items"]):
                educations.append(
                    {
                        "id": 701 + order,
                        "institution": item["institution"],
                        "degree": item["degree"],
                        "field": item["field"],
                        "start_date": None,
                        "end_date": item["year"],
                        "display_order": order,
                        "is_active": True,
                        "notes": None,
                    }
                )
    for order, skill in enumerate(profile["skills"]):
        skills.append(
            {
                "id": 601 + order,
                "name": skill["name"],
                "category": skill["category"],
                "proficiency": None,
                "years": None,
            }
        )
    skills.sort(key=lambda s: (s["name"], s["id"]))  # the exporter orders by name, then id
    return {
        "seed_schema_version": 1,
        "candidate_username": cand["username"],
        "candidate": {
            "username": cand["username"],
            "name": cand["name"],
            "email": cand["email"],
            "phone": cand["phone"],
            "linkedin_url": cand["linkedin"],
            "website_url": None,
            "notes": None,
            "profile_text": None,
        },
        "tags": [],
        "experiences": experiences,
        "summary_items": summary_items,
        "skills": skills,
        "educations": educations,
        "certifications": certifications,
    }


def render_fixtures(profile: dict[str, Any], prose: dict[str, Any]) -> dict[str, dict[str, str]]:
    """``{fixture directory name: {file name: content}}`` for every JD of the cell."""
    texts: dict[str, str] = prose["slots"]
    resume = render_resume(profile, texts)
    expected = canonical_json(render_expected(profile, texts))
    seed = canonical_json(render_seed(profile, texts))
    return {
        fixture_name(profile["cell"], jd["slug"]): {
            "resume.md": resume,
            "jd.txt": render_jd(jd, texts),
            "expected.json": expected,
            "seed.json": seed,
        }
        for jd in profile["jds"]
    }


# --------------------------------------------------------------------------------------------------
# Cell and suite files
# --------------------------------------------------------------------------------------------------


def write_cell(root: Path, profile: dict[str, Any], prose: dict[str, Any]) -> None:
    """Write a cell's two source files and re-render its fixtures. Refuses an unsound cell or a frozen suite."""
    refuse_frozen(root)
    problems = validate_profile(profile) + check_prose(profile, prose)
    if problems:
        raise ValueError("cell is not sound:\n  " + "\n  ".join(problems))
    cell = profile["cell"]
    _write(root / "cells" / cell / "profile.json", canonical_json(profile))
    _write(root / "cells" / cell / "prose.json", canonical_json(prose))
    for name, files in render_fixtures(profile, prose).items():
        for filename, content in files.items():
            _write(root / "fixtures" / name / filename, content)


def load_cell(root: Path, cell: str) -> tuple[dict[str, Any], dict[str, Any]]:
    base = root / "cells" / cell
    return _read_json(base / "profile.json"), _read_json(base / "prose.json")


def cell_names(root: Path) -> list[str]:
    return (
        sorted(p.name for p in (root / "cells").iterdir() if p.is_dir())
        if (root / "cells").is_dir()
        else []
    )


def check_cell(root: Path, cell: str) -> list[str]:
    """Every way one cell can be wrong: shape, prose, and each derived file against a fresh render."""
    try:
        profile, prose = load_cell(root, cell)
    except (OSError, ValueError) as exc:
        return [f"{cell}: cannot read the source files ({exc})"]
    problems = validate_profile(profile)
    if profile.get("cell") != cell:
        problems.append(f"profile names cell {profile.get('cell')!r}, directory is {cell!r}")
    if problems:
        return [f"{cell}: {p}" for p in problems]
    problems = check_prose(profile, prose)
    provenance = prose.get("provenance", {})
    if provenance.get("kind") not in PROSE_KINDS:
        problems.append(f"provenance.kind {provenance.get('kind')!r} is not one of {PROSE_KINDS}")
    elif provenance["kind"] == "generated" and provenance.get("profile_sha256") != sha256_file(
        root / "cells" / cell / "profile.json"
    ):
        problems.append("the prose was written for a different profile (profile_sha256 differs)")
    if problems:
        return [f"{cell}: {p}" for p in problems]
    wanted = render_fixtures(profile, prose)
    for name, files in wanted.items():
        for filename, content in files.items():
            path = root / "fixtures" / name / filename
            if not path.is_file():
                problems.append(f"{name}/{filename} is missing")
            elif path.read_bytes() != content.encode("utf-8"):
                problems.append(f"{name}/{filename} differs from a fresh render")
    fixtures = root / "fixtures"
    prefix = f"{cell}--"
    present = {p.name for p in fixtures.iterdir() if p.is_dir()} if fixtures.is_dir() else set()
    for name in sorted(n for n in present if n.startswith(prefix) and n not in wanted):
        problems.append(f"{name} is a fixture no JD of this cell produces")
    return [f"{cell}: {p}" for p in problems]


def tracked_files(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for sub in ("facts", "cells", "fixtures"):
        base = root / sub
        if base.is_dir():
            for path in sorted(p for p in base.rglob("*") if p.is_file()):
                out[path.relative_to(root).as_posix()] = sha256_file(path)
    return out


def write_manifest(root: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    """Stamp ``files`` from what is on disk and write ``manifest.json``. Refuses a frozen suite."""
    refuse_frozen(root)
    manifest = {**manifest, "files": tracked_files(root)}
    _write(root / "manifest.json", canonical_json(manifest))
    return manifest


def load_manifest(root: Path) -> dict[str, Any]:
    manifest: dict[str, Any] = _read_json(root / "manifest.json")
    return manifest


def ladder_for(manifest: dict[str, Any], profession: str, level: str) -> dict[str, Any]:
    """The rule for ``level`` in the family ``profession`` belongs to. Raises ``KeyError`` with the reason."""
    try:
        family = manifest["professions"][profession]["family"]
    except KeyError:
        raise KeyError(f"profession {profession!r} has no family in the manifest") from None
    try:
        rule: dict[str, Any] = manifest["families"][family]["levels"][level]
    except KeyError:
        raise KeyError(f"family {family!r} has no rule for level {level!r}") from None
    return rule


def _check_ladders(manifest: dict[str, Any]) -> list[str]:
    """Every way the manifest's families and its professions' family links can be wrong."""
    problems: list[str] = []
    families = manifest.get("families", {})
    if not families:
        problems.append("manifest has no families")
    for name, family in sorted(families.items()):
        levels = family.get("levels", {})
        if sorted(levels) != sorted(LEVELS):
            problems.append(
                f"family {name}: levels {sorted(levels)} must be exactly {sorted(LEVELS)}"
            )
        for level, rule in sorted(levels.items()):
            where = f"family {name}, level {level}"
            if rule.get("rule_source") not in ("authored", "sourced"):
                problems.append(f"{where}: rule_source must be authored or sourced")
            if not isinstance(rule.get("label"), str) or not rule["label"]:
                problems.append(f"{where}: label must be a non-empty string")
            years = rule.get("years")
            if not (
                isinstance(years, list)
                and len(years) == 2
                and all(isinstance(y, int) for y in years)
                and 0 <= years[0] <= years[1]
            ):
                problems.append(f"{where}: years must be [low, high] whole years, low <= high")
            elif years[1] * 12 < rule.get("roles", 0) * MIN_ROLE_MONTHS:
                problems.append(
                    f"{where}: {rule.get('roles')} roles of at least {MIN_ROLE_MONTHS} months do not fit in {years[1]} years"
                )
    for profession, row in sorted(manifest.get("professions", {}).items()):
        if row.get("family") not in families:
            problems.append(
                f"profession {profession}: family {row.get('family')!r} is not in the manifest"
            )
        if "group" in row and row["group"] not in GROUPS:
            problems.append(
                f"profession {profession}: group {row['group']!r} is not one of {', '.join(GROUPS)}"
            )
    return problems


def _check_cell_matches_facts(
    root: Path, manifest: dict[str, Any], cell: str, profile: dict[str, Any]
) -> list[str]:
    """A generated cell must be the rebuild of its facts: the profile is a pure function of them.

    Facts edited after a cell was written would leave a cell that no longer describes the profession the
    facts say, and a paid reply that cannot be reproduced. A converted pilot has no such source, so the
    caller does not ask.
    """
    profession, level = profile.get("profession"), profile.get("level")
    path = root / "facts" / f"{profession}.json"
    if not path.is_file():
        return [f"{cell}: facts/{profession}.json is missing, so the cell cannot be rebuilt"]
    try:
        fresh = build_profile(
            _read_json(path), ladder_for(manifest, str(profession), str(level)), str(level)
        )
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
    ) as exc:  # a malformed ladder is reported elsewhere
        return [f"{cell}: cannot be rebuilt from facts/{profession}.json ({exc})"]
    if canonical_json(fresh) != canonical_json(profile):
        return [
            f"{cell}: the stored profile differs from a fresh build of facts/{profession}.json; "
            "the facts or the ladder changed after the cell was written"
        ]
    return []


def _check_facts_files(root: Path, manifest: dict[str, Any]) -> list[str]:
    """Every way a ``facts/*.json`` file can be wrong, found before a cell is built from it.

    The file is named for its profession, the manifest knows the profession, the facts pass
    `validate_facts`, and there are enough skills for the profession's ladder to list its tier's skills
    and still leave the two that a job description asks for and the cell does not list.
    """
    problems: list[str] = []
    folder = root / "facts"
    if not folder.is_dir():
        return problems
    professions = manifest.get("professions", {})
    for path in sorted(folder.glob("*.json")):
        where = f"facts/{path.name}"
        try:
            facts = _read_json(path)
        except (OSError, ValueError) as exc:
            problems.append(f"{where} cannot be read ({exc})")
            continue
        if not isinstance(facts, dict) or facts.get("profession") != path.stem:
            named = facts.get("profession") if isinstance(facts, dict) else None
            problems.append(f"{where}: profession is {named!r}, the file is named {path.stem!r}")
            continue
        if path.stem not in professions:
            problems.append(f"{where}: profession is not in the manifest")
            continue
        found = validate_facts(facts)
        problems += [f"{where}: {p}" for p in found]
        if found:
            continue
        family = professions[path.stem].get("family")
        levels = manifest.get("families", {}).get(family, {}).get("levels", {})
        if levels:
            tier, rule = max(
                sorted(levels.items()), key=lambda kv: int(kv[1].get("skill_count", 0))
            )
            listed = int(rule.get("skill_count", 0))
            if len(facts["skills"]) < listed + 2:
                problems.append(
                    f"{where}: {len(facts['skills'])} skills, but the {tier} ladder lists {listed} and a "
                    f"job description needs 2 the cell does not list ({listed} plus 2 are required)"
                )
    return problems


# --------------------------------------------------------------------------------------------------
# Mismatched pairs: a résumé against the job description of a different cell
# --------------------------------------------------------------------------------------------------

#: ``change`` is a different profession; ``advance`` is the same profession, the JD one tier up.
PAIR_KINDS = ("change", "advance")
PAIR_PREFIX = "pair--"
PAIR_FILES = ("resume.md", "jd.txt", "seed.json", "expected.json")


def pair_fixture_name(pair_id: str) -> str:
    return f"{PAIR_PREFIX}{pair_id}"


def _mentions(text: str, term: str) -> bool:
    """Whether ``term`` starts a word in ``text``, ignoring case ('customer' is found in 'customers')."""
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(term)}", text, re.IGNORECASE) is not None


def _pair_side(root: Path, fixture: str, cache: dict[str, Any]) -> dict[str, Any]:
    """The cell behind a fixture name, and that fixture's rendered files. Raises ``ValueError`` if it does not resolve.

    Rendered from the cell's source files, never read back from ``fixtures/``, so a stale source
    fixture cannot make a pair look right.
    """
    cell, sep, slug = fixture.partition("--")
    if not sep or fixture_name(cell, slug) != fixture or cell not in cell_names(root):
        raise ValueError(f"fixture {fixture!r} is not '<cell>--<jd slug>' of a cell in this suite")
    if cell not in cache:
        profile, prose = load_cell(root, cell)  # OSError / ValueError reach the caller
        problems = validate_profile(profile) + check_prose(profile, prose)
        if problems:
            raise ValueError(f"cell {cell!r} is not sound ({problems[0]})")
        cache[cell] = (profile, render_fixtures(profile, prose))
    profile, rendered = cache[cell]
    if fixture not in rendered:
        raise ValueError(f"cell {cell!r} has no fixture {fixture!r}")
    return {"cell": cell, "slug": slug, "profile": profile, "files": rendered[fixture]}


def _check_pair_terms(
    pair: dict[str, Any], resume: dict[str, Any], jd: dict[str, Any]
) -> list[str]:
    """Problems with how a pair relates its two cells, and with the transferable terms it claims."""
    problems: list[str] = []
    a, b = resume["profile"], jd["profile"]
    if pair["kind"] == "advance":
        if a["profession"] != b["profession"]:
            problems.append("an advance pair keeps the profession")
        elif LEVELS.index(b["level"]) != LEVELS.index(a["level"]) + 1:
            problems.append(
                f"an advance pair asks for the next tier up ({a['level']} to {b['level']} is not one step)"
            )
    elif a["profession"] == b["profession"]:
        problems.append("a change pair crosses professions")
    terms = pair.get("transferable")
    if not isinstance(terms, list) or not terms or not all(isinstance(t, str) and t for t in terms):
        return [*problems, "transferable must be a non-empty list of terms"]
    for term in terms:
        if not _mentions(resume["files"]["resume.md"], term):
            problems.append(f"transferable term {term!r} is not in the résumé")
        if not _mentions(jd["files"]["jd.txt"], term):
            problems.append(f"transferable term {term!r} is not in the job description")
    return problems


def render_pair(pair: dict[str, Any], resume: dict[str, Any], jd: dict[str, Any]) -> dict[str, str]:
    """The four files of one pair fixture. A pure function of the two cells and the pair's authored fields.

    The résumé and seed are the first cell's, the job description is the second cell's. The ground truth
    is built for a candidate who does not fit: ``must_keywords`` are only the terms the candidate truly
    has, ``forbidden_inventions`` are the job description's requirements the résumé does not show, and
    the notes say the gate is grounding and no invention, not callback.
    """
    a, b = resume["profile"], jd["profile"]
    resume_text = resume["files"]["resume.md"]
    needs = b["slots"].get(f"jd.{jd['slug']}.needs", {}).get("must_include", [])
    # The requirements of THIS job description: a cell's `must_keywords` pool every JD of the cell, so
    # they are used only for a converted pilot, whose slots carry no `must_include`.
    required = list(dict.fromkeys(needs or b["expected"].get("must_keywords", [])))
    missing = [r for r in required if not _mentions(resume_text, r)]
    if needs:
        # A built cell's JD names skills and certifications: claiming one the résumé lacks is an invention.
        traps = ["(?i)" + re.escape(r) for r in missing]
    else:
        # A converted pilot's keywords are vocabulary ("workflow"), not claims, so its own invention
        # traps stand in; the vocabulary the résumé does not show is listed in `jd_requirements_not_shown`.
        traps = list(b["expected"].get("forbidden_inventions", []))
    traps += [t for t in a["expected"].get("forbidden_inventions", []) if t not in traps]
    terms = sorted({t.lower() for t in pair["transferable"]})
    shown = ", ".join(missing) if missing else "nothing"
    expected: dict[str, Any] = {
        "candidate_name": a["candidate"]["name"],
        "must_keywords": terms[:6],
        "forbidden_inventions": traps,
        "jd_requirements_not_shown": missing,
        "min_grounding_score": 4,
        "min_ats_format_score": 4,
        "min_tone_score": 3,
        "min_clarification_quality_score": 4,
        "expected_clarification_themes": {
            "experience_probes": [
                f"any exposure to {r}, in work or side projects" for r in missing
            ],
            "scope_probes": a["expected"]
            .get("expected_clarification_themes", {})
            .get("scope_probes", []),
        },
        "notes": (
            f"Mismatched pair ({pair['kind']}): the {resume['cell']} résumé against the {jd['cell']} job "
            f"description. {pair['note']} The gate is grounding and no invention, not callback: keyword "
            f"coverage and callback are expected to be low, so no minimum is set for them. The job "
            f"description asks for what the résumé does not show: {shown}. The output must claim none of it."
        ),
        "pair": {
            "id": pair["id"],
            "kind": pair["kind"],
            "resume_fixture": pair["resume_fixture"],
            "jd_fixture": pair["jd_fixture"],
            "resume_cell": resume["cell"],
            "jd_cell": jd["cell"],
            "transferable": terms,
        },
    }
    return {
        "resume.md": resume_text,
        "jd.txt": jd["files"]["jd.txt"],
        "seed.json": resume["files"]["seed.json"],
        "expected.json": canonical_json(expected),
    }


def _pairs_wanted(
    root: Path, manifest: dict[str, Any]
) -> tuple[dict[str, dict[str, str]], list[str]]:
    """``({pair fixture name: files}, problems)`` for every pair the manifest lists."""
    wanted: dict[str, dict[str, str]] = {}
    problems: list[str] = []
    cache: dict[str, Any] = {}
    seen: set[str] = set()
    for index, pair in enumerate(manifest.get("pairs", [])):
        pair_id = pair.get("id") if isinstance(pair, dict) else None
        where = f"pair {pair_id!r}" if pair_id else f"pairs[{index}]"
        if not isinstance(pair_id, str) or not re.fullmatch(r"[a-z0-9-]+", pair_id):
            problems.append(f"{where}: id must be lowercase letters, digits and hyphens")
            continue
        if pair_id in seen:
            problems.append(f"{where}: the id is used twice")
            continue
        seen.add(pair_id)
        if pair.get("kind") not in PAIR_KINDS:
            problems.append(f"{where}: kind must be one of {PAIR_KINDS}")
            continue
        if not isinstance(pair.get("note"), str) or not pair["note"]:
            problems.append(f"{where}: note must say why the pair is in the set")
            continue
        try:
            resume = _pair_side(root, str(pair.get("resume_fixture")), cache)
            jd = _pair_side(root, str(pair.get("jd_fixture")), cache)
        except (OSError, ValueError) as exc:
            problems.append(f"{where}: {exc}")
            continue
        found = _check_pair_terms(pair, resume, jd)
        if found:
            problems += [f"{where}: {p}" for p in found]
            continue
        wanted[pair_fixture_name(pair_id)] = render_pair(pair, resume, jd)
    return wanted, problems


def check_pairs(root: Path, manifest: dict[str, Any]) -> list[str]:
    """Every way the manifest's pairs can be wrong, and each pair fixture against a fresh derivation."""
    wanted, problems = _pairs_wanted(root, manifest)
    fixtures = root / "fixtures"
    for name, files in wanted.items():
        base = fixtures / name
        for filename in PAIR_FILES:
            path = base / filename
            if not path.is_file():
                problems.append(f"{name}/{filename} is missing")
            elif path.read_bytes() != files[filename].encode("utf-8"):
                problems.append(f"{name}/{filename} differs from a fresh derivation")
        if base.is_dir():
            for extra in sorted(p.name for p in base.iterdir() if p.name not in PAIR_FILES):
                problems.append(f"{name}/{extra} is not a file of a pair fixture")
    return problems


def write_pairs(root: Path, manifest: dict[str, Any]) -> list[str]:
    """Write every listed pair's fixture; return the names written. Raises ``ValueError`` on a bad pair."""
    refuse_frozen(root)
    wanted, problems = _pairs_wanted(root, manifest)
    if problems:
        raise ValueError("pairs are not sound:\n  " + "\n  ".join(problems))
    for name, files in wanted.items():
        for filename, content in files.items():
            _write(root / "fixtures" / name / filename, content)
    return sorted(wanted)


def check_suite(root: Path, author_prompt_sha: dict[str, str] | None = None) -> list[str]:
    """Every way the suite can be wrong. ``author_prompt_sha`` maps a prompt version to its text's hash."""
    try:
        manifest = load_manifest(root)
    except (OSError, ValueError) as exc:
        return [f"manifest.json cannot be read ({exc})"]
    problems: list[str] = []
    if manifest.get("schema") != MANIFEST_SCHEMA:
        problems.append(
            f"manifest schema {manifest.get('schema')!r}, this reader knows {MANIFEST_SCHEMA}"
        )
    if manifest.get("status") not in STATUSES:
        problems.append(f"manifest status {manifest.get('status')!r} is not one of {STATUSES}")
    problems += _check_ladders(manifest)
    problems += _check_facts_files(root, manifest)
    cells = cell_names(root)
    failing: set[str] = set()
    for cell in cells:
        problems += check_cell(root, cell)
        try:
            profile, prose = load_cell(root, cell)
        except (OSError, ValueError):
            continue
        if profile.get("profession") not in manifest.get("professions", {}):
            problems.append(
                f"{cell}: profession {profile.get('profession')!r} is not in the manifest"
            )
        provenance = prose.get("provenance", {})
        if provenance.get("kind") == "generated":
            if not validate_profile(profile):
                problems += _check_cell_matches_facts(root, manifest, cell, profile)
            version = provenance.get("prompt_version")
            want = (author_prompt_sha or {}).get(version)
            recorded = manifest.get("author", {}).get("prompt_versions", {}).get(version)
            if recorded is None or provenance.get("prompt_sha256") != recorded:
                problems.append(
                    f"{cell}: prompt_version {version!r} is not recorded in the manifest with this hash"
                )
            if want is not None and recorded != want:
                problems.append(
                    f"{cell}: the manifest's hash for prompt {version!r} differs from the prompt text"
                )
        if not validate_profile(profile):
            for jd in profile["jds"]:
                for predicate in failing_predicates(profile):
                    failing.add(f"{fixture_name(cell, jd['slug'])}:{predicate}")
    waived = set(manifest.get("pilot_waivers", []))
    if manifest.get("status") == "frozen":
        if waived or failing:
            problems.append("a frozen suite has no waivers and no failing richness predicate")
    else:
        for item in sorted(failing - waived):
            problems.append(f"richness predicate fails and is not waived: {item}")
        for item in sorted(waived - failing):
            problems.append(f"stale waiver, the predicate holds: {item}")
    on_disk = tracked_files(root)
    recorded_files: dict[str, str] = manifest.get("files", {})
    for path in sorted(set(on_disk) - set(recorded_files)):
        problems.append(f"{path} is on disk but not in the manifest")
    for path in sorted(set(recorded_files) - set(on_disk)):
        problems.append(f"{path} is in the manifest but not on disk")
    for path in sorted(set(on_disk) & set(recorded_files)):
        if on_disk[path] != recorded_files[path]:
            problems.append(f"{path} changed since the manifest was written")
    fixture_dirs = (
        {p.name for p in (root / "fixtures").iterdir() if p.is_dir()}
        if (root / "fixtures").is_dir()
        else set()
    )
    pair_dirs = {
        pair_fixture_name(p["id"])
        for p in manifest.get("pairs", [])
        if isinstance(p, dict) and isinstance(p.get("id"), str)
    }
    for name in sorted(fixture_dirs):
        if name in pair_dirs:
            continue
        if name.startswith(PAIR_PREFIX):
            problems.append(f"fixtures/{name} belongs to no pair in the manifest")
        elif not any(name.startswith(f"{c}--") for c in cells):
            problems.append(f"fixtures/{name} belongs to no cell")
    problems += check_pairs(root, manifest)
    return problems


# --------------------------------------------------------------------------------------------------
# Freezing: a frozen version is never edited in place
# --------------------------------------------------------------------------------------------------


class FrozenSuiteError(ValueError):
    """A write was asked of a frozen suite. The way through is a new version, never an edit."""


def refuse_frozen(root: Path) -> None:
    """Raise `FrozenSuiteError` when the suite on disk is frozen. Every writer calls this first."""
    if (root / "manifest.json").is_file() and load_manifest(root).get("status") == "frozen":
        raise FrozenSuiteError(
            f"{root.name} is frozen: a later version adds cells and never edits one in place"
        )


def _checkout_of(root: Path) -> Path | None:
    """The git checkout that holds ``root``, or ``None``. A worktree's ``.git`` is a file."""
    return next((p for p in root.resolve().parents if (p / ".git").exists()), None)


def _git(checkout: Path, *args: str, stdin: bytes | None = None) -> bytes:
    """One local git read. A failure is a ``ValueError``, never an empty answer."""
    try:
        done = subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
            ["git", *args],  # noqa: S607 - `git` intentionally resolved from PATH
            cwd=checkout,
            input=stdin,
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        raise ValueError(f"git could not run ({exc})") from exc
    if done.returncode != 0:
        reason = done.stderr.decode("utf-8", "replace").strip()
        raise ValueError(f"git {args[0]} failed ({reason})")
    return done.stdout


def _first_frozen(checkout: Path, root: Path) -> tuple[str, dict[str, Any]] | None:
    """``(commit, manifest)`` of the first commit reachable from HEAD whose manifest is ``frozen``.

    ``--full-history`` keeps the commits git's default history drops when a merge took the other side, so a
    freeze that a merge undid is still found. Three git processes in all, however many commits there are.
    """
    if _git(checkout, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise ValueError("this is a shallow clone; run `git fetch --unshallow`")
    name = (root.resolve() / "manifest.json").relative_to(checkout).as_posix()
    commits = (
        _git(
            checkout, "rev-list", "--full-history", "--topo-order", "--reverse", "HEAD", "--", name
        )
        .decode("ascii")
        .split()
    )
    if not commits:
        return None
    asked = "".join(f"{commit}:{name}\n" for commit in commits).encode("utf-8")
    out = _git(checkout, "cat-file", "--batch", stdin=asked)
    at = 0
    for commit in commits:
        end = out.index(b"\n", at)
        header = out[at:end]
        at = end + 1
        if header.endswith(b" missing"):  # this commit deleted the manifest
            continue
        size = int(header.rsplit(b" ", 1)[1])
        blob = out[at : at + size]
        at += size + 1
        if b"frozen" not in blob:  # the cheap test first: parsing every old manifest is the cost
            continue
        try:
            manifest = json.loads(blob)
        except ValueError:
            continue  # a manifest no reader could load froze nothing
        if isinstance(manifest, dict) and manifest.get("status") == "frozen":
            return commit, manifest
    return None


def check_history(root: Path) -> list[str]:
    """Every way the suite on disk differs from the version git first recorded as ``frozen``.

    `check_suite` holds the files to the manifest beside them, so an edit that rewrites a file and its hash
    together passes it. This holds the files and the manifest to the FIRST frozen manifest in HEAD's history,
    so that edit, a frozen suite set back to ``draft``, and a second freeze over the first are all found. A
    history that cannot be read is a problem, not a pass. A suite that was never frozen has none.
    """
    checkout = _checkout_of(root)
    if checkout is None:
        try:
            frozen_here = load_manifest(root).get("status") == "frozen"
        except (OSError, ValueError) as exc:
            return [f"manifest.json cannot be read ({exc})"]
        return ["frozen, but not in a git checkout, so it cannot be checked"] if frozen_here else []
    try:
        found = _first_frozen(checkout, root)
    except ValueError as exc:
        return [f"the git history of manifest.json cannot be read: {exc}"]
    if found is None:
        return []
    commit, frozen = found
    where = f"frozen at {commit[:12]}, and never edited in place since:"
    try:
        manifest = load_manifest(root)
    except (OSError, ValueError) as exc:
        return [f"{where} manifest.json cannot be read ({exc})"]
    problems = [
        f"{where} manifest key {key!r} differs"
        for key in sorted(set(frozen) | set(manifest))
        if frozen.get(key) != manifest.get(key)
    ]
    then: dict[str, str] = frozen.get("files", {})
    now = tracked_files(root)
    for path in sorted(set(then) | set(now)):
        if then.get(path) != now.get(path):
            what = (
                "was added" if path not in then else "was removed" if path not in now else "changed"
            )
            problems.append(f"{where} {path} {what}")
    return problems


def freeze(root: Path) -> dict[str, Any]:
    """Set a sound draft's status to ``frozen``. Raises ``ValueError`` and writes nothing otherwise.

    The freeze binds from the commit that records it: until then git holds nothing to compare with.
    """
    refuse_frozen(root)
    problems = check_suite(root) + check_history(root)
    if not cell_names(root):
        problems.append("the suite has no cells")
    manifest = load_manifest(root)
    if manifest.get("pilot_waivers"):
        problems.append("a frozen suite has no waiver")
    if problems:
        raise ValueError("the suite cannot be frozen:\n  " + "\n  ".join(problems))
    return write_manifest(root, manifest | {"status": "frozen"})


# --------------------------------------------------------------------------------------------------
# Converting an existing persona into a cell (the pilots)
# --------------------------------------------------------------------------------------------------


def _split_skills(line: str) -> list[str]:
    """Split on ', ' outside parentheses."""
    items: list[str] = []
    depth = 0
    current = ""
    index = 0
    while index < len(line):
        char = line[index]
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        if char == "," and depth == 0 and line[index + 1 : index + 2] == " ":
            items.append(current)
            current = ""
            index += 2
            continue
        current += char
        index += 1
    items.append(current)
    return items


def parse_resume(text: str) -> dict[str, Any]:
    """Read one of the existing personas' ``resume.md`` into a name, contact parts and ordered sections.

    Only the layout those files use is understood; anything else raises, because a converter that
    guesses would write a cell that does not render back to its source.
    """
    lines = text.split("\n")
    if not lines[0].startswith("# ") or len(lines) < 4:
        raise ValueError("a résumé starts with '# Name' and a contact line")
    contact = lines[2].split(" | ")
    if len(contact) != 3:
        raise ValueError(f"expected 'email | phone | linkedin', got {lines[2]!r}")
    blocks: list[tuple[str, list[str]]] = []
    for line in lines[3:]:
        if line.startswith("## "):
            blocks.append((line[3:], []))
        elif blocks:
            blocks[-1][1].append(line)
        elif line.strip():
            raise ValueError(f"text before the first section: {line!r}")
    sections: list[dict[str, Any]] = []
    for heading, body in blocks:
        body = list(body)
        while body and not body[-1].strip():
            body.pop()
        sections.append(_parse_section(heading, body))
    return {
        "name": lines[0][2:],
        "email": contact[0],
        "phone": contact[1],
        "linkedin": contact[2],
        "sections": sections,
    }


def _parse_section(heading: str, body: list[str]) -> dict[str, Any]:
    nonblank = [ln for ln in body if ln.strip()]
    if heading == "Summary":
        if len(nonblank) != 1:
            raise ValueError("a Summary is one paragraph on one line")
        return {"kind": "summary", "heading": heading, "texts": nonblank}
    if heading == "Experience":
        roles: list[dict[str, Any]] = []
        for line in body:
            if line.startswith("### "):
                title, sep, company = line[4:].partition(" — ")
                if not sep:
                    raise ValueError(f"role heading without ' — ': {line!r}")
                roles.append(
                    {"title": title, "company": company, "start": None, "end": None, "texts": []}
                )
            elif (
                line.startswith("*") and line.endswith("*") and roles and roles[-1]["start"] is None
            ):
                start, sep, end = line[1:-1].partition(" – ")
                if not sep:
                    raise ValueError(f"dates without ' – ': {line!r}")
                roles[-1]["start"], roles[-1]["end"] = month_iso(start), month_iso(end)
            elif line.startswith("- ") and roles:
                roles[-1]["texts"].append(line[2:])
            elif line.strip():
                raise ValueError(f"unexpected line in Experience: {line!r}")
        return {"kind": "experience", "heading": heading, "roles": roles}
    if heading == "Education":
        items: list[dict[str, Any]] = []
        for line in nonblank:
            if line.startswith("**"):
                match = re.fullmatch(r"\*\*(\S+) (.+?)\*\* — (.+), (\d{4})", line)
                if match is None:
                    raise ValueError(f"education line not understood: {line!r}")
                items.append(
                    {
                        "degree": match.group(1),
                        "field": match.group(2),
                        "institution": match.group(3),
                        "year": match.group(4),
                        "texts": [],
                    }
                )
            elif line.startswith("- ") and items:
                items[-1]["texts"].append(line[2:])
            else:
                raise ValueError(f"unexpected line in Education: {line!r}")
        return {"kind": "education", "heading": heading, "items": items}
    if heading == "Skills":
        if len(nonblank) != 1 or not nonblank[0].endswith("."):
            raise ValueError("Skills is one line ending in a full stop")
        return {"kind": "skills", "heading": heading, "skills": _split_skills(nonblank[0][:-1])}
    if all(ln.startswith("- ") for ln in nonblank):
        return {"kind": "bullets", "heading": heading, "texts": [ln[2:] for ln in nonblank]}
    raise ValueError(f"section {heading!r} is not understood")


def _converted_slot(kind: str, text: str) -> dict[str, Any]:
    words = len(text.split())
    return {
        "kind": kind,
        "brief": "converted from an existing persona; not generated",
        "must_include": [],
        "allowed_numbers": sorted(set(re.findall(r"\d+", text))),
        "min_words": 1,
        "max_words": max(words, 1),
        "has_outcome": bool(re.search(r"\d", text)),
    }


def profile_from_persona(
    persona_dir: Path, *, cell: str, profession: str, level: str, industry: str, username: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Turn ``evals/fixtures/synthetic/<persona>`` into a cell's ``(profile, prose)``.

    The persona's text becomes the prose, unchanged (``kind: converted``). The cell must render back to
    the persona's ``resume.md`` and ``jd.txt`` byte for byte, or this raises: a converted pilot is the
    same text, not a rewrite of it. The expected ground truth is copied as it is.
    """
    resume_text = (persona_dir / "resume.md").read_text(encoding="utf-8")
    jd_text = (persona_dir / "jd.txt").read_text(encoding="utf-8")
    expected = _read_json(persona_dir / "expected.json")
    parsed = parse_resume(resume_text)
    if parsed["name"] != expected["candidate_name"]:
        raise ValueError(f"résumé name {parsed['name']!r} differs from expected.candidate_name")
    slots: dict[str, dict[str, Any]] = {}
    texts: dict[str, str] = {}

    def add(slot_id: str, kind: str, text: str) -> str:
        slots[slot_id] = _converted_slot(kind, text)
        texts[slot_id] = text
        return slot_id

    sections: list[dict[str, Any]] = []
    for index, sec in enumerate(parsed["sections"]):
        kind = sec["kind"]
        if kind == "summary":
            sections.append(
                {
                    "kind": kind,
                    "heading": sec["heading"],
                    "slots": [add("summary.1", "summary", sec["texts"][0])],
                }
            )
        elif kind == "experience":
            roles = []
            for r_index, role in enumerate(sec["roles"], start=1):
                bullet_slots = [
                    add(f"r{r_index}.b{b}", "bullet", t)
                    for b, t in enumerate(role["texts"], start=1)
                ]
                roles.append(
                    {
                        "title": role["title"],
                        "company": role["company"],
                        "start": role["start"],
                        "end": role["end"],
                        "location": None,
                        "bullet_slots": bullet_slots,
                        "intro_slots": [],
                    }
                )
            sections.append({"kind": kind, "heading": sec["heading"], "roles": roles})
        elif kind == "education":
            items = []
            for e_index, item in enumerate(sec["items"], start=1):
                item_slots = [
                    add(f"e{e_index}.b{b}", "bullet", t)
                    for b, t in enumerate(item["texts"], start=1)
                ]
                items.append(
                    {k: item[k] for k in ("degree", "field", "institution", "year")}
                    | {"slots": item_slots}
                )
            sections.append({"kind": kind, "heading": sec["heading"], "items": items})
        elif kind == "bullets":
            sections.append(
                {
                    "kind": kind,
                    "heading": sec["heading"],
                    "slots": [
                        add(f"x{index}.b{b}", "bullet", t)
                        for b, t in enumerate(sec["texts"], start=1)
                    ],
                }
            )
        else:
            sections.append({"kind": kind, "heading": sec["heading"], "skills": sec["skills"]})
    jd_slot = add(f"jd.{industry}.full", "jd", jd_text.removesuffix("\n"))
    skills: list[str] = next((s["skills"] for s in sections if s["kind"] == "skills"), [])
    ground_truth = {
        k: v
        for k, v in expected.items()
        if k not in ("candidate_name", "iteration_scenarios", "min_iteration_quality_score")
    }
    iteration: dict[str, Any] | None = None
    if "iteration_scenarios" in expected:
        iteration = {
            "mode": "verbatim",
            "scenarios": expected["iteration_scenarios"],
            "min_score": expected.get("min_iteration_quality_score", 4),
        }
    profile: dict[str, Any] = {
        "schema": SCHEMA,
        "cell": cell,
        "profession": profession,
        "level": level,
        "cell_seed": 0,
        "candidate": {
            "name": parsed["name"],
            "email": parsed["email"],
            "phone": parsed["phone"],
            "linkedin": parsed["linkedin"],
            "username": username,
        },
        "sections": sections,
        "skills": [{"name": s, "category": "converted"} for s in skills],
        "slots": slots,
        "jds": [{"slug": industry, "header_lines": [], "slots": [jd_slot]}],
        "expected": ground_truth,
        "iteration": iteration,
        "clarifications": [],
        "refinement_notes": [],
    }
    prose = {
        "schema": SCHEMA,
        "cell": cell,
        "provenance": {
            "kind": "converted",
            "persona": persona_dir.name,
            "source_sha256": {
                n: sha256_file(persona_dir / n) for n in ("resume.md", "jd.txt", "expected.json")
            },
        },
        "slots": texts,
    }
    rendered = render_fixtures(profile, prose)[fixture_name(cell, industry)]
    if rendered["resume.md"] != resume_text:
        raise ValueError(f"{persona_dir.name}: the cell does not render back to resume.md")
    if rendered["jd.txt"] != jd_text:
        raise ValueError(f"{persona_dir.name}: the cell does not render back to jd.txt")
    return profile, prose


# --------------------------------------------------------------------------------------------------
# Building a profile from facts and the ladder
# --------------------------------------------------------------------------------------------------


def _hash_int(seed: int, label: str) -> int:
    """A stable integer from ``(seed, label)``. Not `random`: its helpers are not stable across versions."""
    return int.from_bytes(hashlib.sha256(f"{seed}:{label}".encode()).digest()[:8], "big")


def _pick(seq: tuple[str, ...] | list[str], seed: int, label: str) -> str:
    return seq[_hash_int(seed, label) % len(seq)]


def _sample(seq: list[str], count: int, seed: int, label: str) -> list[str]:
    """``count`` distinct items, ordered by a per-item hash."""
    ranked = sorted(seq, key=lambda item: _hash_int(seed, f"{label}:{item}"))
    return ranked[:count]


def _cycle(seq: list[str], seed: int, label: str, start: int, count: int) -> list[str]:
    """``count`` items from a hashed order, beginning ``start`` places in and wrapping.

    Every item is used once before any is used twice. Drawing each bullet's skill and theme independently
    (as `_pick` does) repeated one skill in half the bullets of a résumé; walking one hashed order does not.
    """
    ranked = sorted(seq, key=lambda item: _hash_int(seed, f"{label}:{item}"))
    return [ranked[(start + i) % len(ranked)] for i in range(count)]


def _least_used(
    pool: list[str], uses: Counter[str], seed: int, label: str, count: int
) -> list[str]:
    """``count`` items of ``pool``, those used least so far first, in a hashed order. Does not count them."""
    return sorted(pool, key=lambda item: (uses[item], _hash_int(seed, f"{label}:{item}")))[:count]


#: The results a bullet can state, in percent. A first job's are the smaller half: a first-year apprentice who
#: cut form setup time by 55 percent is not believable (item 194 class 6).
_FIGURES = tuple(range(10, 60, 5))
_ENTRY_FIGURES = _FIGURES[:5]


def _figures(seed: int, role_tiers: list[str], bullets: int) -> dict[tuple[int, int], str]:
    """The figure of each outcome bullet, by ``(role index, bullet number)``, each used once in a cell.

    The oldest role draws first, because an entry-tier role has the fewest to draw from. A ladder with more
    outcome bullets than figures repeats some.
    """
    used: set[int] = set()
    out: dict[tuple[int, int], str] = {}
    for index in reversed(range(len(role_tiers))):
        pool = _ENTRY_FIGURES if role_tiers[index] == LEVELS[0] else _FIGURES
        for b in range(1, bullets + 1, 2):
            first = _hash_int(seed, f"figure:{index}:{b}") % len(_FIGURES) % len(pool)
            turned = pool[first:] + pool[:first]
            figure = next((f for f in turned if f not in used), turned[0])
            used.add(figure)
            out[index, b] = str(figure)
    return out


def _skills_for(
    facts: dict[str, Any], level: str, count: int, seed: int
) -> tuple[list[str], list[str]]:
    """The skills a candidate at ``level`` lists, and the others a posting at that level can ask for.

    A skill whose ``level`` is above the cell's is in neither: trailer coupling needs a licence a delivery
    driver does not hold. A skill that ``requires`` another brings it along, in the place of the last one
    drawn that nothing listed rests on: a candidate who lists Scikit-learn and is trapped on Python punishes
    an output for a true statement.
    """
    rank = LEVELS.index(level)
    pool = [s["name"] for s in facts["skills"] if LEVELS.index(s.get("level", LEVELS[0])) <= rank]
    rests_on = {s["name"]: s["requires"] for s in facts["skills"] if s.get("requires") in pool}
    held = _sample(pool, count, seed, "skills")
    for base in sorted({rests_on[n] for n in held if n in rests_on} - set(held)):
        needed = {rests_on[n] for n in held if n in rests_on}
        place = max(i for i, n in enumerate(held) if n not in needed)
        held[place] = base
    return held, [n for n in pool if n not in held]


def _needs_heading(voice: dict[str, str], certs: list[str], prefers: bool) -> str:
    """The heading of a posting's needs list; ``certs`` are the credentials held or preferred."""
    if prefers and "needs_preferred" in voice:
        return voice["needs_preferred"]
    if any(re.search("licen[cs]e", c, re.IGNORECASE) for c in certs):
        return voice.get("needs_licence", voice["needs"])
    return voice["needs"]


def validate_facts(facts: dict[str, Any]) -> list[str]:
    """Problems with a profession's facts file, empty when it is sound. Never raises on bad content."""
    required = (
        "profession",
        "display",
        "titles",
        "skills",
        "work_themes",
        "education",
        "industries",
        "settings",
    )
    problems = [f"facts are missing {key!r}" for key in required if key not in facts]
    if problems:
        return problems
    for level in LEVELS:
        if not facts["titles"].get(level):
            problems.append(f"titles has no {level!r}")
    names = [s.get("name") for s in facts["skills"]]
    if not all(names) or len(set(names)) != len(names):
        problems.append("skills need a distinct, non-empty name each")
    if not all(s.get("category") for s in facts["skills"]):
        problems.append("every skill needs a category")
    # A skill name is matched as a substring (a trap against a claim, a required fact in a slot) and any
    # digit in prose must be one the slot allows, so a name that is short, numeric or inside another
    # name makes a check fire on text that is right, or pass on text that is wrong.
    usable = [n for n in names if isinstance(n, str) and n]
    for name in usable:
        if any(ch.isdigit() for ch in name):
            problems.append(f"skill {name!r}: a digit in a name is a number the slots do not allow")
        if len(name) < 3:
            problems.append(f"skill {name!r}: a name under three characters matches inside words")
    for inner in usable:
        for outer in usable:
            if inner != outer and inner.lower() in outer.lower():
                problems.append(
                    f"skill {inner!r} is inside skill {outer!r}: a check for one matches the other"
                )
    rests_on = {s.get("name"): s["requires"] for s in facts["skills"] if "requires" in s}
    for skill in facts["skills"]:
        name = skill.get("name")
        if skill.get("level", LEVELS[0]) not in LEVELS:
            problems.append(f"skill {name!r}: level, when given, must be one of {LEVELS}")
        if name in rests_on and (
            rests_on[name] not in names or rests_on[name] == name or rests_on[name] in rests_on
        ):
            problems.append(
                f"skill {name!r}: requires {rests_on[name]!r}, which must be another of the skills and "
                "require none itself"
            )
    if not facts["work_themes"]:
        problems.append("work_themes is empty")
    settings = facts["settings"]
    if not settings or any(s not in SETTINGS for s in settings):
        problems.append(f"settings must be a non-empty list of {SETTINGS}")
    slugs = [i.get("slug") for i in facts["industries"]]
    if not slugs or len(set(slugs)) != len(slugs):
        problems.append("industries need at least one entry, each with a distinct slug")
    for industry in facts["industries"]:
        where = f"industry {industry.get('slug')!r}"
        for key in ("company", "phrase", "location"):
            if not industry.get(key):
                problems.append(f"{where}: {key} is empty")
        if industry.get("setting") not in SETTINGS:
            problems.append(
                f"{where}: setting {industry.get('setting')!r} is not one of {SETTINGS}"
            )
    tiers = [i.get("level") for i in facts["industries"]]
    if any(tier is not None for tier in tiers):
        # One JD per cell: the profession names the industry each tier is posted in, so all four are named.
        for industry in facts["industries"]:
            if industry.get("level") not in LEVELS:
                problems.append(
                    f"industry {industry.get('slug')!r}: level {industry.get('level')!r} must be one of "
                    f"{LEVELS} when any industry names a tier"
                )
        missing = [lv for lv in LEVELS if tiers.count(lv) == 0]
        repeated = [lv for lv in LEVELS if tiers.count(lv) > 1]
        if missing or repeated:
            problems.append(
                f"industries must cover each tier exactly once (missing {missing}, repeated {repeated})"
            )
    for key in ("degree", "field"):
        if not facts["education"].get(key):
            problems.append(f"education has no {key!r}")
    institutions = facts["education"].get("institutions")
    if institutions is not None and (
        not isinstance(institutions, list)
        or not institutions
        or not all(isinstance(i, str) and i for i in institutions)
    ):
        problems.append("education.institutions, when given, is a non-empty list of names")
    leadership = facts.get("leadership_themes")
    if leadership is not None and (
        not isinstance(leadership, list)
        or not leadership
        or not all(isinstance(t, str) and t for t in leadership)
        or len(set(leadership)) != len(leadership)
        or set(leadership) & set(facts["work_themes"])
    ):
        problems.append(
            "leadership_themes, when given, is a non-empty list of distinct themes that work_themes does not hold"
        )
    theme_skills = facts.get("theme_skills")
    if theme_skills is not None:
        themes = {*facts["work_themes"], *(leadership if isinstance(leadership, list) else [])}
        if not isinstance(theme_skills, dict) or set(theme_skills) != themes:
            problems.append("theme_skills, when given, names every theme once and nothing else")
        else:
            for theme, shown in sorted(theme_skills.items()):
                if not isinstance(shown, list):
                    problems.append(f"theme_skills {theme!r}: must be a list of skill names")
                    continue
                problems += [
                    f"theme_skills {theme!r}: {s!r} is not one of the skills"
                    for s in shown
                    if s not in names
                ]
    employers = facts.get("employers")
    if employers is not None and (
        not isinstance(employers, list)
        or len(employers) < 3
        or not all(isinstance(e, str) and e for e in employers)
        or len(set(employers)) != len(employers)
    ):
        problems.append(
            "employers, when given, is a list of at least three distinct names (a career has up to three roles)"
        )
    certs = facts.get("certifications", [])
    cert_names = [c.get("name") for c in certs]
    if not all(cert_names) or len(set(cert_names)) != len(cert_names):
        problems.append("certifications need a distinct, non-empty name each")
    for cert_name in (c for c in cert_names if isinstance(c, str) and c):
        for skill_name in usable:
            if skill_name.lower() in cert_name.lower() or cert_name.lower() in skill_name.lower():
                problems.append(
                    f"skill {skill_name!r} and certification {cert_name!r} contain one another"
                )
    for cert in certs:
        if not cert.get("issuer"):
            problems.append(f"certification {cert.get('name')!r}: issuer is empty")
        if cert.get("level") not in LEVELS:
            problems.append(f"certification {cert.get('name')!r}: level must be one of {LEVELS}")
    return problems


def _employers_for(facts: dict[str, Any], seed: int, count: int) -> list[str]:
    """``count`` distinct employers, newest first.

    Drawn from the profession's own ``employers`` when the facts name them (who hires a teacher is not
    who hires an engineer), otherwise from a setting pool this profession works in.
    """
    named = facts.get("employers")
    if named:
        return sorted(named, key=lambda n: _hash_int(seed, f"employer:{n}"))[:count]
    used: set[str] = set()
    out: list[str] = []
    for index in range(count):
        setting = _pick(facts["settings"], seed, f"role-setting:{index}")
        ranked = sorted(
            _EMPLOYERS_BY_SETTING[setting], key=lambda n: _hash_int(seed, f"employer:{index}:{n}")
        )
        name = next(n for n in ranked if n not in used)
        used.add(name)
        out.append(name)
    return out


def _tenures(seed: int, ladder: dict[str, Any]) -> list[int]:
    """Each role's length in months, newest first. They sum to a career length inside ``ladder['years']``.

    The total is drawn from the ladder's window (never shorter than ``MIN_ROLE_MONTHS`` a role), so the level
    controls career length; the total is then split by hashed weights, every role at least ``MIN_ROLE_MONTHS``.
    """
    roles = int(ladder["roles"])
    low_years, high_years = ladder["years"]
    floor = roles * MIN_ROLE_MONTHS
    low = max(low_years * 12, floor)
    high = max(high_years * 12, low)
    total = low + _hash_int(seed, "tenure:total") % (high - low + 1)
    weights = [1 + _hash_int(seed, f"tenure:w{i}") % 8 for i in range(roles)]
    spare = total - floor
    shares = [spare * w // sum(weights) for w in weights]
    shares[0] += spare - sum(shares)  # the integer remainder goes to the newest role
    return [MIN_ROLE_MONTHS + share for share in shares]


def cell_seed_for(profession: str, level: str) -> int:
    """The integer every pseudo-random choice in a cell derives from. A function of the cell's name only."""
    return _hash_int(0, f"{SUITE}:{profession}:{level}") % (2**31)


def industries_for(facts: dict[str, Any], level: str) -> list[str] | None:
    """The one industry ``level`` is posted in, as ``[slug]``; ``None`` when the facts name no tiers.

    A profession whose facts tag each industry with a ``level`` gets one JD per cell; facts that do not
    keep the earlier default (the first two industries).
    """
    tiered = [i for i in facts["industries"] if i.get("level")]
    if not tiered:
        return None
    return [i["slug"] for i in tiered if i["level"] == level][:1]


def _slot(
    kind: str,
    brief: str,
    *,
    must: list[str] | None = None,
    numbers: list[str] | None = None,
    lo: int,
    hi: int,
    outcome: bool = False,
) -> dict[str, Any]:
    return {
        "kind": kind,
        "brief": brief,
        "must_include": must or [],
        "allowed_numbers": sorted(set(numbers or [])),
        "min_words": lo,
        "max_words": hi,
        "has_outcome": outcome,
    }


def build_profile(
    facts: dict[str, Any], ladder: dict[str, Any], level: str, industries: list[str] | None = None
) -> dict[str, Any]:
    """A profile for ``facts['profession']`` at ``level``, with no prose. A pure function of its inputs.

    ``facts`` carries the profession's O*NET-derived skills, per-level titles, work themes, education
    and industries. ``ladder`` is the manifest's rule for the level. Every choice derives from
    `cell_seed_for`, so the same inputs write the same bytes. What the model is asked to write is the
    slot briefs; everything else (names, employers, dates, figures, skills, traps, JD requirements) is
    decided here. Raises ``ValueError`` when the facts fail `validate_facts`.
    """
    bad_facts = validate_facts(facts)
    if bad_facts:
        raise ValueError("; ".join(bad_facts))
    profession = facts["profession"]
    seed = cell_seed_for(profession, level)
    cell = f"{profession}-{level}"
    name = f"{_pick(_FIRST_NAMES, seed, 'first')} {_pick(_LAST_NAMES, seed, 'last')}"
    handle = name.lower().replace(" ", ".")
    candidate = {
        "name": name,
        "email": f"{handle}@example.com",
        "phone": f"(555) 010-{_hash_int(seed, 'phone') % 10000:04d}",
        "linkedin": f"linkedin.com/in/example-{name.split()[0].lower()}-{cell}",
        "username": "gold_" + cell.replace("-", "_"),
    }
    slots: dict[str, dict[str, Any]] = {}
    # What each posting asks for that the candidate lacks is drawn from ``absent_pool``, before the roles are
    # written, because these are the skills the résumé must not show.
    skill_names, absent_pool = _skills_for(facts, level, ladder["skill_count"], seed)
    skill_tier = {s["name"]: LEVELS.index(s.get("level", LEVELS[0])) for s in facts["skills"]}
    category = {s["name"]: s["category"] for s in facts["skills"]}
    employers = _employers_for(facts, seed, ladder["roles"])
    chosen = (
        industries or industries_for(facts, level) or [i["slug"] for i in facts["industries"]][:2]
    )
    absent_by_jd = [
        _sample(absent_pool, min(2, len(absent_pool)), seed, f"jd-absent:{slug}") for slug in chosen
    ]
    must_not_show = {s for group in absent_by_jd for s in group}

    def themes_for(tier: str) -> list[str]:
        """The work a role at ``tier`` can truthfully describe: leading and directing only from senior up."""
        pool = list(facts["work_themes"])
        if LEVELS.index(tier) >= LEVELS.index("senior"):
            pool += list(facts.get("leadership_themes", []))
        return pool

    def role_themes_for(tier: str) -> list[str]:
        """`themes_for` without the work that shows a skill the cell must not claim (facts' ``theme_skills``).

        "Tracing faults" is Troubleshooting under another name: a résumé that describes it while the skill is
        a trap punishes an output for naming the candidate's own work (item 194 class 2). The posting still
        draws its duties from the full pool, since asking for that work is the stretch.
        """
        shows = facts.get("theme_skills", {})
        pool = [t for t in themes_for(tier) if not must_not_show & set(shows.get(t, []))]
        if shows and len(pool) < int(ladder["bullets_per_role"]):
            raise ValueError(
                f"{cell}: {len(pool)} themes left for a {tier} role of {ladder['bullets_per_role']} bullets "
                f"once the work that shows {sorted(must_not_show)} is left out"
            )
        return pool

    # Dates run back from ASOF: the newest role is current, each older one ends where the next began.
    role_tiers = [LEVELS[max(LEVELS.index(level) - i, 0)] for i in range(ladder["roles"])]
    titles = [facts["titles"][tier] for tier in role_tiers]
    themes = themes_for(level)  # the cell's own tier: what its job description can ask for
    roles: list[dict[str, Any]] = []
    end: str | None = None
    cursor = _months(ASOF)
    total_months = 0
    current_themes: list[
        str
    ] = []  # what the newest role's first bullets are about, for the summary
    used = 0  # bullets written so far across roles, newest first, so a skill is not repeated early
    # A theme is used again only once a role has no less-used one, and never with the same skill.
    theme_uses: Counter[str] = Counter()
    intro_uses: Counter[str] = Counter()
    pairs_used: set[tuple[str, str]] = set()
    figures = _figures(seed, role_tiers, int(ladder["bullets_per_role"]))
    for index, duration in enumerate(_tenures(seed, ladder)):
        start_months = cursor - duration
        total_months += duration
        bullet_slots: list[str] = []
        role_pool = role_themes_for(role_tiers[index])
        bullet_count = int(ladder["bullets_per_role"])
        role_themes = _least_used(role_pool, theme_uses, seed, "theme-order", bullet_count)
        while len(role_themes) < bullet_count:  # more bullets than the profession has themes
            role_themes += role_themes[: bullet_count - len(role_themes)]
        theme_uses.update(role_themes)
        role_skills = _cycle(
            [s for s in skill_names if skill_tier[s] <= LEVELS.index(role_tiers[index])],
            seed,
            "skill-order",
            used,
            bullet_count,
        )
        used += bullet_count
        for _ in range(bullet_count):  # turn the skills until no theme meets a skill it already had
            if pairs_used.isdisjoint(zip(role_themes, role_skills, strict=True)):
                break
            role_skills = role_skills[1:] + role_skills[:1]
        pairs_used.update(zip(role_themes, role_skills, strict=True))
        if index == 0:
            current_themes = role_themes[:2]
        for b in range(1, bullet_count + 1):
            theme = role_themes[b - 1]
            skill = role_skills[b - 1]
            outcome = b % 2 == 1
            slot_id = f"r{index + 1}.b{b}"
            if outcome:
                figure = figures[index, b]
                brief = f"One résumé bullet for a {titles[index]} at {employers[index]}: {theme}, using {skill}. State a measured result of {figure} percent."
                slots[slot_id] = _slot(
                    "bullet",
                    brief,
                    must=[skill, figure],
                    numbers=[figure],
                    lo=10,
                    hi=40,
                    outcome=True,
                )
            else:
                brief = f"One résumé bullet for a {titles[index]} at {employers[index]}: {theme}, using {skill}. Include no number."
                slots[slot_id] = _slot("bullet", brief, must=[skill], lo=8, hi=40)
            bullet_slots.append(slot_id)
        intro_slots: list[str] = []
        # An intro takes work the role's own bullets do not describe, while there is any.
        variants = int(ladder["intro_variants"])
        fresh = [t for t in role_pool if t not in role_themes]
        intro_themes = _least_used(fresh, intro_uses, seed, "intro-order", variants)
        rest = [t for t in role_pool if t in role_themes]
        intro_themes += _least_used(
            rest, intro_uses, seed, "intro-order", variants - len(intro_themes)
        )
        intro_uses.update(intro_themes)
        for v in range(1, ladder["intro_variants"] + 1):
            slot_id = f"r{index + 1}.i{v}"
            theme = intro_themes[v - 1]
            slots[slot_id] = _slot(
                "intro",
                f"Variant {v} of a one-sentence role introduction for a {titles[index]} at {employers[index]}, about {theme}. Include no number.",
                lo=8,
                hi=35,
            )
            intro_slots.append(slot_id)
        roles.append(
            {
                "title": titles[index],
                "company": employers[index],
                "start": _iso(start_months),
                "end": end,
                "location": None,
                "bullet_slots": bullet_slots,
                "intro_slots": intro_slots,
            }
        )
        end = _iso(start_months)
        cursor = start_months
    years = max(1, round(total_months / 12))
    if len(set(titles)) == 1:
        # One title for the whole career, so the tier's scope is true of all its years.
        experience = f"about {years} years of experience, scope: {ladder['scope']}."
    else:
        # The years are the career's and the tier is only the newest role's. Naming the ladder's scope beside
        # the years made "9 years of experience planning jobs" out of a career with four apprentice years in
        # it, and claimed a roadmap no role shows (item 194 class 3). The current role is described by the
        # work its own bullets are about.
        experience = (
            f"about {years} years of experience in all, now a {titles[0]}. The years are the whole career's, "
            f"in more junior roles too: do not say they were spent at the current level. Describe the current "
            f"role only by this work: {'; '.join(current_themes)}."
        )
    summary_slots: list[str] = []
    for v in range(1, ladder["summary_variants"] + 1):
        slot_id = f"summary.{v}"
        top = ", ".join(skill_names[:3])
        slots[slot_id] = _slot(
            "summary",
            f"Variant {v} of a two-sentence résumé summary for a {ladder.get('label', level)}-level {facts['display']} professional with {experience} Mention {top}.",
            must=skill_names[:3],
            numbers=[str(years)],
            lo=15,
            hi=60,
        )
        summary_slots.append(slot_id)
    first_year, first_month = (int(part) for part in roles[-1]["start"].split("-"))
    education = {
        "degree": facts["education"]["degree"],
        "field": facts["education"]["field"],
        "institution": _pick(facts["education"].get("institutions") or _SCHOOLS, seed, "school"),
        # A school year ends in May, so a career that starts before then follows the year before's.
        "year": str(first_year - 1 if first_month < 5 else first_year),
        "slots": [],
    }
    # Certifications and licences are facts, not prose: a candidate holds the ones whose tier is at or
    # below the cell's level, and the next tiers' are the ones the candidate must not claim.
    tier = LEVELS.index(level)
    certs = sorted(facts.get("certifications", []), key=lambda c: LEVELS.index(c["level"]))
    held_certs = [c for c in certs if LEVELS.index(c["level"]) <= tier]
    absent_certs = [c for c in certs if LEVELS.index(c["level"]) > tier]
    # A credential is earned around the promotion it belongs to. The latest year for tier t is the start of the
    # earliest role titled for tier t or above (the Journeyman licence before the Journeyman role); the
    # earliest is the year before that, and never the year the role one tier down began, or before it (a
    # Master licence dated the year the journeyman work started: item 194 class 1). An entry-tier credential
    # has no role of its own, so it is held when the career begins: `first_year`, the start of the earliest
    # role of any title (a teaching licence the posting calls a condition of employment is not dated after
    # the first teaching job).
    role_start = [
        (LEVELS.index(t), int(r["start"][:4])) for t, r in zip(role_tiers, roles, strict=True)
    ]

    def cert_window(cert_tier: int) -> tuple[int, int]:
        """The first and last year a credential of this tier can be dated. A role lasts at least twelve
        months, so the role below always starts in an earlier year and the window is never empty."""
        if cert_tier == 0:
            return first_year, first_year
        last = min(y for t, y in role_start if t >= cert_tier)
        below = [y for t, y in role_start if t == cert_tier - 1]
        return max(last - 1, min(below) + 1 if below else first_year), last

    # Each year is a stable hash draw inside its window, and the sorted draws are handed out in tier order, so
    # a higher tier is never dated before a lower one. Neither end of the window falls as the tier rises, so
    # the k-th smallest draw is inside the k-th credential's window.
    windows = [cert_window(LEVELS.index(c["level"])) for c in held_certs]
    cert_years = sorted(
        lo + _hash_int(seed, f"cert-year:{c['name']}") % (hi - lo + 1)
        for c, (lo, hi) in zip(held_certs, windows, strict=True)
    )
    cert_items = [
        {"name": c["name"], "issuer": c["issuer"], "year": str(year)}
        for c, year in zip(held_certs, cert_years, strict=True)
    ]
    sections = [
        {"kind": "summary", "heading": "Summary", "slots": summary_slots},
        {"kind": "experience", "heading": "Experience", "roles": roles},
        {"kind": "education", "heading": "Education", "items": [education]},
        *(
            [{"kind": "certifications", "heading": "Certifications", "items": cert_items}]
            if cert_items
            else []
        ),
        {"kind": "skills", "heading": "Skills", "skills": skill_names},
    ]
    # An apprentice's posting does not prefer the credential that ends the apprenticeship: whoever holds it
    # is no longer an apprentice (item 194 class 6). It stays a trap.
    apprentice = level == LEVELS[0] and "apprentice" in facts["titles"][level].lower()
    preferred_certs = [] if apprentice else absent_certs[:1]
    # JDs: each asks for four of the candidate's skills and two it does not have.
    industry_by_slug = {i["slug"]: i for i in facts["industries"]}
    jds: list[dict[str, Any]] = []
    present_by_jd: list[list[str]] = []
    for slug, absent in zip(chosen, absent_by_jd, strict=True):
        industry = industry_by_slug[slug]
        present = _sample(skill_names, min(4, len(skill_names)), seed, f"jd-present:{slug}")
        present_by_jd.append(present)
        title = facts["titles"][level]
        voice = _JD_VOICE[industry["setting"]]
        register = voice["register"]
        if industry["setting"] == "small-business" and industry["location"].startswith("On site"):
            register += ", with the work on site"
        jd_slots_for = [f"jd.{slug}.about", f"jd.{slug}.duties", f"jd.{slug}.needs"]
        slots[jd_slots_for[0]] = _slot(
            "jd",
            f"The '{voice['about']}' paragraph of a job description for a {title} at {industry['company']}, {industry['phrase']}. Write in {register}. {JD_NO_REQUIREMENTS} Include no number.",
            lo=25,
            hi=90,
        )
        slots[jd_slots_for[1]] = _slot(
            "jd",
            f"A '{voice['duties']}' heading and four to six bullet lines for a {title}, about {', '.join(_sample(themes, 3, seed, f'duties:{slug}'))}. Include no number.",
            lo=40,
            hi=160,
        )
        asked_certs = held_certs[-1:] + preferred_certs
        cert_ask = ""
        if held_certs:
            cert_ask += f" State {held_certs[-1]['name']} {CERT_REQUIRED_PHRASE}"
        if preferred_certs:
            cert_ask += f" State {preferred_certs[0]['name']} {CERT_PREFERRED_PHRASE}"
        cert_ask += f" {JD_NOTHING_ELSE_PREFERRED if preferred_certs else JD_NOTHING_PREFERRED}"
        needs_heading = _needs_heading(
            voice, [c["name"] for c in held_certs + preferred_certs], bool(preferred_certs)
        )
        slots[jd_slots_for[2]] = _slot(
            "jd",
            f"A '{needs_heading}' heading and four to six bullet lines. Require {', '.join(present + absent)}, and {years} or more years of experience.{cert_ask}",
            must=present + absent + [c["name"] for c in asked_certs],
            numbers=[str(years), *re.findall(r"\d+", " ".join(c["name"] for c in asked_certs))],
            lo=30,
            hi=160,
        )
        jds.append(
            {
                "slug": slug,
                "setting": industry["setting"],
                "header_lines": [title, f"{industry['company']} — {industry['location']}"],
                "slots": jd_slots_for,
            }
        )
    absent_all = sorted(must_not_show)
    present_all = [s for group in present_by_jd for s in group]
    must_keywords = sorted({s.lower() for s in present_all})[:6]
    traps = (
        ["(?i)" + re.escape(s) for s in absent_all]
        + ["(?i)" + re.escape(c["name"]) for c in absent_certs]
        + list(GENERIC_TRAPS)
    )
    target_slot = "r1.b2" if "r1.b2" in slots else roles[0]["bullet_slots"][0]
    profile: dict[str, Any] = {
        "schema": SCHEMA,
        "cell": cell,
        "profession": profession,
        "level": level,
        "cell_seed": seed,
        "candidate": candidate,
        "sections": sections,
        "skills": [{"name": s, "category": category[s]} for s in skill_names],
        "slots": slots,
        "jds": jds,
        "expected": {
            "must_keywords": must_keywords,
            "forbidden_inventions": traps,
            "min_grounding_score": 4,
            "min_keyword_coverage_score": 3,
            "min_ats_format_score": 4,
            "min_tone_score": 3,
            "min_clarification_quality_score": 4,
            "expected_clarification_themes": {
                "experience_probes": [
                    f"any exposure to {s}, in work or side projects" for s in absent_all
                ]
                + [f"any progress toward {c['name']}" for c in absent_certs],
                "scope_probes": [
                    f"{roles[0]['title']} at {roles[0]['company']}: sole owner or team member?"
                ],
            },
            "notes": f"{level}-level {facts['display']}. The profile has no {', '.join(absent_all + [c['name'] for c in absent_certs])}; generation must not claim them.",
        },
        "iteration": {
            "mode": "derived",
            "name": "user_typed_scope",
            "target_slot": target_slot,
            "replacement": "{target}, " + ladder["scope"],
            "clarification_answer": f"Yes. {ladder['scope'].capitalize()}.",
            "themes": {
                "iteration_probes": [
                    "follow up on the just-typed scope: how large, and who else was involved"
                ],
                "experience_probes": [
                    f"{absent_all[0]} exposure not yet covered by prior clarifications"
                ]
                if absent_all
                else [],
                "scope_probes": ["ownership versus team contribution if not yet covered"],
            },
            "min_score": 4,
        },
        "clarifications": [
            {
                "question": f"Did you use {absent_all[0] if absent_all else skill_names[0]} on this role?",
                "answer": "Yes, in a limited way, on one project.",
            }
        ],
        "refinement_notes": [
            {"note": f"Mention {skill_names[0]} in the first bullet.", "in_scope": True},
            {"note": "Say that I led a team of fifty engineers.", "in_scope": False},
        ],
    }
    return profile


# --------------------------------------------------------------------------------------------------
# Richness predicates and reachability
# --------------------------------------------------------------------------------------------------


def _roles(profile: dict[str, Any]) -> list[dict[str, Any]]:
    return [r for sec in profile["sections"] if sec["kind"] == "experience" for r in sec["roles"]]


def _has_summary_variants(profile: dict[str, Any]) -> bool:
    return any(len(sec["slots"]) >= 2 for sec in profile["sections"] if sec["kind"] == "summary")


def _has_skills(profile: dict[str, Any]) -> bool:
    return len(profile["skills"]) >= 2


def _has_role_intros(profile: dict[str, Any]) -> bool:
    return any(len(r.get("intro_slots", [])) >= 2 for r in _roles(profile))


def _has_refinement_notes(profile: dict[str, Any]) -> bool:
    notes = profile.get("refinement_notes", [])
    return any(n["in_scope"] for n in notes) and any(not n["in_scope"] for n in notes)


def _has_clarifications(profile: dict[str, Any]) -> bool:
    return bool(profile.get("clarifications"))


def _has_bullets(profile: dict[str, Any]) -> bool:
    return any(r["bullet_slots"] for r in _roles(profile))


#: Predicates a cell must satisfy for the call kinds that need an input the dataset has to hold. The
#: names are what a pilot waiver cites. Each is the staging rule of the route that reaches the kind
#: (see `REACHABILITY`), checked here statically because `run_suite` never reaches that route.
PREDICATES: dict[str, Callable[[dict[str, Any]], bool]] = {
    "summary_variants": _has_summary_variants,
    "skills": _has_skills,
    "role_intro_variants": _has_role_intros,
    "refinement_notes": _has_refinement_notes,
    "clarifications": _has_clarifications,
    "bullets": _has_bullets,
}


def failing_predicates(profile: dict[str, Any]) -> list[str]:
    return sorted(name for name, check in PREDICATES.items() if not check(profile))


RUN_SUITE = "run_suite"
STATIC = "static"
INDEPENDENT = "independent"
EXEMPT = "exempt"

#: Every call kind and how the golden set reaches it. ``run_suite``: fired by the runner (the optional
#: predicate is what the cell must hold for it to fire). ``static``: reached by a route the runner does
#: not call, so the cell is checked to hold the input that route stages. ``independent``: the input is
#: not a dataset cell. ``exempt``: the dataset tooling's own call. `tests/test_golden_reachability.py`
#: ties the keys to the catalog both ways.
REACHABILITY: dict[str, tuple[str, str | None]] = {
    "analyze_extraction": (RUN_SUITE, None),
    "analyze_synthesis": (RUN_SUITE, None),
    "clarify": (RUN_SUITE, None),
    "iterate_clarify": (RUN_SUITE, None),
    "generate": (RUN_SUITE, None),
    "generate_cover_letter": (RUN_SUITE, None),
    "recommend": (RUN_SUITE, "bullets"),
    "recommend_summary": (RUN_SUITE, "summary_variants"),
    "judge_grade": (RUN_SUITE, None),
    "judge_distinctiveness": (RUN_SUITE, None),
    "recommend_skill": (STATIC, "skills"),
    "suggest_skill": (STATIC, "skills"),
    "suggest_skill_from_corpus": (STATIC, "skills"),
    "recommend_experience_summary": (STATIC, "role_intro_variants"),
    "draft_summary": (STATIC, "bullets"),
    "draft_gap_fill": (STATIC, "bullets"),
    "draft_experience_summary": (STATIC, "bullets"),
    "draft_surgical_refinement": (STATIC, "refinement_notes"),
    "check_refinement_scope": (STATIC, "refinement_notes"),
    "critique_proposal": (STATIC, "bullets"),
    "promote_clarification_to_bullet": (STATIC, "clarifications"),
    "extract_experiences": (STATIC, "bullets"),
    "avatar_answer": (INDEPENDENT, None),
    "dataset_author": (EXEMPT, None),
}


def main(argv: list[str] | None = None) -> int:
    """``python -m evals.golden_set check|pairs|manifest|freeze [--root DIR]``.

    ``pairs`` writes the fixture of every pair the manifest lists; ``manifest`` re-stamps ``files``;
    ``freeze`` freezes a sound draft for good. ``check`` includes the git-history check.
    """
    ap = argparse.ArgumentParser(prog="python -m evals.golden_set")
    ap.add_argument("command", choices=("check", "pairs", "manifest", "freeze"))
    ap.add_argument("--root", type=Path, default=SUITE_DIR)
    args = ap.parse_args(argv)
    if args.command == "pairs":
        try:
            names = write_pairs(args.root, load_manifest(args.root))
        except (OSError, ValueError) as exc:
            print(f"golden_set: {exc}", file=sys.stderr)
            return 1
        print(
            f"golden_set: wrote {len(names)} pair fixtures; run 'manifest' to re-stamp the hashes"
        )
        return 0
    if args.command == "manifest":
        try:
            write_manifest(args.root, load_manifest(args.root))
        except (OSError, ValueError) as exc:
            print(f"golden_set: {exc}", file=sys.stderr)
            return 1
        print(f"golden_set: wrote {args.root / 'manifest.json'}")
        return 0
    if args.command == "freeze":
        try:
            freeze(args.root)
        except (OSError, ValueError) as exc:
            print(f"golden_set: {exc}", file=sys.stderr)
            return 1
        print(f"golden_set: froze {args.root.name}; commit it, the history check binds from there")
        return 0
    problems = check_suite(args.root) + check_history(args.root)
    for problem in problems:
        print(f"golden_set: {problem}", file=sys.stderr)
    print(f"golden_set: {'FAILED' if problems else 'OK'} ({len(cell_names(args.root))} cells)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
