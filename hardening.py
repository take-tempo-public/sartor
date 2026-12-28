"""Deterministic analysis tools — P1 Hardening, P2 Context Hygiene.

These replace what would otherwise be unreliable LLM work:
keyword extraction, ATS format checks, context assembly, plus four
post-generation metrics that act as a deterministic safety net for the
fuzzy LLM output (verb diversity, specificity density, n-gram source
overlap, per-call cost).
"""

import difflib
import hashlib
import json
import logging
import os
import re
import threading
import time
import uuid
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, NotRequired, TypedDict
from urllib.parse import urlparse

from json_resume import md_to_json_resume

logger = logging.getLogger(__name__)


class CandidateInfo(TypedDict):
    """Candidate identity, contact, and profile fields, sourced from the user config."""

    name: str
    email: str
    phone: str
    linkedin_url: str
    website_url: str
    skills: list[str]
    certifications: list[str]
    education_summary: str
    # Item 202: corpus contexts only (`db.build_context`). One line per education or
    # certification row, with the field of study and the issuer; when present and non-empty
    # the prompt's <candidate_profile> prints them in place of the two names-only lines.
    # Absent on legacy file-based contexts, which keep the old lines byte for byte.
    education_lines: NotRequired[list[str]]
    certification_lines: NotRequired[list[str]]
    notes: str
    profile_text: str
    # PX-02: cached opt-in profile/website/portfolio scrape — a DISTINCT channel
    # from profile_text (the β.6 positioning summary). Always set at construction
    # (""=no scrape); readers use .get() so pre-PX-02 saved contexts stay valid.
    online_profile_text: str


class ResumeInfo(TypedDict):
    """The candidate's primary résumé — parsed text, format, and section structure."""

    format: str
    sections: list[dict[str, Any]]
    text: str
    filename: str
    path: str


class SupplementalResume(TypedDict):
    """One additional résumé folded in alongside the primary as reference material."""

    filename: str
    text: str
    sections: list[dict[str, Any]]


class DeterministicAnalysisBlock(TypedDict):
    """Deterministic (non-LLM) JD/résumé keyword analysis attached to every context_set."""

    jd_keywords: dict[str, Any]
    resume_keywords: dict[str, Any]
    keyword_overlap: dict[str, Any]
    ats_warnings: list[str]


class _ContextSetRequired(TypedDict):
    """The always-present keys of ``ContextSet`` (its optional keys live in the ``total=False`` subclass)."""

    timestamp: str
    candidate: CandidateInfo
    resume: ResumeInfo
    supplemental_resumes: list[SupplementalResume]
    job_description: str
    deterministic_analysis: DeterministicAnalysisBlock


class CorpusBullet(TypedDict, total=False):
    """One corpus bullet eligible for selection into a tailored résumé."""

    id: int
    text: str
    tags: list[str]
    has_outcome: bool
    source: str  # provenance: 'primary:<file>' | 'supplemental:<file>' | etc.


class CorpusEligibleTitle(TypedDict, total=False):
    """One job title a candidate may legitimately claim for an experience."""

    id: int
    title: str
    is_official: bool


class CorpusExperience(TypedDict, total=False):
    """One work experience (company + role span) with its eligible titles and bullets."""

    id: int
    company: str
    location: str
    start_date: str
    end_date: str | None
    eligible_titles: list[CorpusEligibleTitle]
    bullets: list[CorpusBullet]
    # B.4 (Sprint 6.6) — the user's chosen per-role intro for one application,
    # injected at generate time by app._apply_chosen_experience_summaries (NOT
    # part of the frozen analyze-time snapshot). _corpus_block emits a <summary>
    # for it when present.
    summary: str | None


class ClarificationQuestion(TypedDict, total=False):
    """One interview-style question the clarifier surfaces to fill a résumé gap."""

    id: str
    text: str
    target_gap: str
    kind: str  # "experience_probe" | "scope_probe" | "iteration_probe"


class PriorClarification(TypedDict, total=False):
    """One candidate-confirmed Q&A fact reused from a DIFFERENT application.

    D5 (feat/clarifications-to-corpus) — the `clarification` DB table is
    candidate-scoped by design (cross-application candidate memory), so a fact
    confirmed while working JD-A is real evidence for JD-B too. Shape mirrors
    the `prior_clarifications` param `clarify_iteration()` already accepts for
    same-application reuse.
    """

    question: str
    answer: str
    kind: str
    origin_application_id: int | None


class IterationNote(TypedDict, total=False):
    """One append-only audit entry recording a step in the generate/iterate loop."""

    timestamp: str
    action: str  # "generate" | "save_edits" | "iterate_clarify" | "answer_iteration"
    summary: str


class ContextSet(_ContextSetRequired, total=False):
    """The JSON contract passed between every pipeline stage (analyze → clarify → generate → iterate)."""

    # Added by app.py after analyze(); not present at build_context_set time
    llm_analysis: dict[str, Any]
    run_id: str
    # The full set of questions surfaced by /api/clarify. Persisted (not cleared
    # by /api/answer-clarifications) so generate() can pair each answer with
    # its question text in the prompt.
    clarification_questions: list[ClarificationQuestion]
    # Question-id -> user's free-form answer. Skipped questions are absent.
    # Treated as first-person ground truth by generate() and may be cited in
    # output even when absent from the resume.
    clarifications: dict[str, str]
    # --- Iteration loop (Phase 1) ----------------------------------------------
    # 0 = analyze-only; 1+ = state AFTER the Nth generation. The condition
    # context_set.get("iteration", 0) >= 1 controls whether the next generate
    # treats the original primary + supplementals as historical references and
    # treats the current draft (edited or last_generated) as the <resume> block.
    iteration: int
    # Path to the context file this one was derived from. Forms the audit chain.
    parent_context_path: str
    # When set by /api/save-edits, replaces the <resume>/<cover_letter> block
    # for the NEXT generate() call. Consumed (cleared) on the new iteration
    # context that generate() writes.
    edited_resume_text: str
    edited_cover_letter_text: str
    # Per-iteration metadata appended by routes. Useful for the dashboard to
    # reconstruct the user's path through the loop. Append-only; never rewritten.
    iteration_notes: list[IterationNote]
    # Frozen-at-generation snapshot of what the LLM produced. The frontend
    # diffs the live preview against this to detect user edits.
    last_generated_resume: str
    last_generated_cover_letter: str
    # WYSIWYG Option 1 (v1.0.5): the deterministic md_to_json_resume() of
    # last_generated_resume, cached at generate time so the preview route can
    # serve EXACTLY the document the user downloads (preview == download). No
    # LLM call — derived from the markdown above, so the two can never drift.
    # Absent on pre-generate contexts; the preview falls back to the
    # corpus-direct render in that case.
    last_generated_json_resume: dict[str, Any]
    # Phase B.2: when populated by db.build_context.build_context_set_from_db,
    # the LLM prompt emits a structured <career_corpus> XML block instead of
    # the legacy <resume> block, and the generate output schema requires
    # selected_bullets / proposed_new_bullets / proposed_experience_titles.
    # When absent, the file-based path runs unchanged.
    career_corpus: list[CorpusExperience]
    # Phase B.3: DB anchor IDs persisted across the analyze→generate boundary.
    # /api/analyze (corpus-backed) stashes them; /api/generate reads them and
    # writes application_bullet / proposal_review rows to record the LLM's
    # selections and proposals. Absent on file-based contexts.
    application_id: int
    application_run_id: int
    # Wizard "Compose" step (Workstream B + H + I): user overrides on the
    # per-application fit-ranked corpus.
    #   {"pinned":   [bullet_id...],   # must-include
    #    "excluded": [bullet_id...],   # drop from prompt entirely
    #    "added":    [bullet_id...]}   # pulled in via the per-experience drawer (I)
    # generate() drops excluded bullets, marks pinned ones must-include,
    # and when llm_recommendations is also present restricts the corpus to
    # (recommended ∪ added ∪ pinned) − excluded. total=False so older
    # contexts round-trip unchanged.
    # Also carries the generation-experience re-architecture Compose-authoring
    # keys (all optional, absent → default path byte-identical):
    #   "summary_text": str          # the Compose-drafted/edited 2-sentence
    #                                #   positioning summary (draft_positioning_summary);
    #                                #   resolved into basics.summary at freeze time.
    #   "summary_text_edited": bool  # True once the user hand-edited the draft.
    #   "accepted_generated_bullet_ids": [bullet_id...]  # gap-fill Bullet rows
    #                                #   (source='llm_proposed:<hash>') the user
    #                                #   ACCEPTED at Compose; folded into the
    #                                #   per-role effective set like corpus bullets.
    #   "retired_gap_fill_keys": [key...]  # feat/regenerate-gap-fill: gap-fill
    #                                #   proposal keys (sha256(eid|text)[:12], the
    #                                #   same key used as Bullet.source's suffix on
    #                                #   accept) the user explicitly RETIRED at
    #                                #   Compose. Durable — unlike the transient
    #                                #   llm_gap_fill_proposals list (fully rebuilt
    #                                #   on every draft), this key is read back on
    #                                #   every /draft-gap-fill call (including an
    #                                #   explicit Regenerate) so a retired proposal
    #                                #   never resurfaces. Like every other key
    #                                #   here, the client must resend the FULL
    #                                #   current set on every /composition save (the
    #                                #   route rebuilds composition_overrides
    #                                #   wholesale) or it is silently dropped.
    composition_overrides: dict[str, Any]
    # Workstream H: the recommend_bullets() output keyed by experience id
    # (str or int). {"<exp_id>": {"bullet_ids": [<int>...], "rationale": str}}
    # When present, the corpus block restricts to the curated effective set.
    # total=False — applications generated before the recommendation step
    # ran (or whose call failed) keep the prior full-corpus behavior.
    llm_recommendations: dict[str, Any]
    # Generation-experience re-architecture (fix/compose-frozen-composition):
    # the SINGLE content contract. A resolved JSON-Resume document (resolved
    # bullet / summary / skills text in final order) PLUS a meta.sartor
    # provenance block (highlight_ids / title_id / role_intro_id / skill_ids /
    # summary_source / accepted_generated_bullet_ids). Produced by the one
    # deterministic resolver (corpus_to_json_resume.freeze_approved_composition)
    # and written on the explicit Compose "Save and continue" (freeze) — NOT on
    # every autosave. Every downstream surface (template preview, deterministic
    # assemble, preview, download) renders THIS, so nothing downstream re-resolves
    # or re-authors and preview == assemble == download by construction. Absent on
    # pre-freeze contexts (the corpus-direct render is the fallback). total=False
    # so older contexts round-trip unchanged.
    approved_composition: dict[str, Any]
    # fix/frozen-composition-staleness (items 106/66): how many corpus edits this
    # application's Compose has made (bullet text, approve, add title/intro, skill
    # approve/deny). Bumped only by POST /composition/touch, which only Compose calls,
    # so a Career Corpus panel edit never moves it. One of COMPOSITION_INPUT_KEYS: a
    # bump after a freeze makes `composition_is_stale` true. Absent = 0.
    compose_corpus_edits: int
    # Generation-experience re-architecture Phase 3: transient gap-fill proposals
    # authored at Compose (analyzer.draft_gap_fill_bullets, Sonnet). Each is
    # {key, experience_id, text, pattern_kind, requirement, evidence, rationale} —
    # unpersisted candidate text the user ACCEPTS (→ a pending Bullet row whose id
    # joins composition_overrides.accepted_generated_bullet_ids) or RETIRES (dropped
    # here, no row). Key PRESENCE (not list non-emptiness) drives the GET's
    # has_gap_fill flag, so the AUTO-FIRE draft fires once and never re-loops.
    # feat/regenerate-gap-fill: an explicit user-triggered Regenerate is a SEPARATE
    # firing path that bypasses this once-only latch on purpose (it always
    # overwrites this key with a fresh draft) — retired proposals are kept out by
    # composition_overrides.retired_gap_fill_keys instead, not by this latch.
    # total=False; absent on contexts that never reached the Compose gap-fill draft.
    llm_gap_fill_proposals: list[dict[str, Any]]
    # D5 (feat/clarifications-to-corpus): candidate-confirmed clarification
    # facts from OTHER applications. Staged ONCE at analyze/context-build time
    # (db.build_context.build_context_set_from_db, corpus-mode only — the
    # just-created Application row cannot own any of these rows yet, so no
    # origin filter is needed there), so it round-trips with the rest of the
    # JSON contract and reaches both Compose drafting (draft_positioning_summary
    # / draft_gap_fill_bullets / suggest_skills) and the deterministic grounding
    # metric (assemble_source_union below) without either needing live DB
    # access. Absent on legacy (file-based) contexts — the default path (and
    # --suite synthetic) stay byte-identical. total=False.
    prior_clarifications: list[PriorClarification]
    # A3 (feat/role-summary-drafting): the candidate's ACTIVE per-role intro
    # variants (ExperienceSummaryItem rows), grouped by experience. Staged
    # durably at context-build time (db.build_context.build_context_set_from_db,
    # corpus-mode only) for the same reason prior_clarifications is: it is
    # legitimate grounding source material that does NOT appear in the
    # synthesized `resume.text` (_synthesize_resume_markdown emits titles +
    # bullets + skills + education + certifications, never intro variants), so
    # a metric scored without it reports a chosen-or-reworked role intro as
    # fabrication. Read by assemble_source_union below and by
    # analyzer.recommend_experience_summaries / draft_experience_summaries,
    # which the /recommend-experience-summaries + /draft-experience-summaries
    # routes ALSO stage transiently with a fresher DB read (the route copy wins
    # in-memory; the durable copy is what survives to disk). Absent on legacy
    # file-based contexts. Element shape:
    #   {"experience_id": int, "company": str,
    #    "items": [{"id": int, "text": str, "label": str|None,
    #               "has_outcome": bool}, ...]}
    # Typed `list[Any]`, deliberately, and NOT as a nested TypedDict: this value
    # is read back off JSON on disk (or staged by a route), so every consumer
    # defensively isinstance-checks each element before touching it. A precise
    # element type would make mypy declare those live runtime guards
    # `unreachable` — which is a type-checker artifact, not a fact about the
    # data — and would ALSO break list-invariance against the
    # `list[dict[str, Any]]` the routes build. total=False.
    experience_summary_items: list[Any]


# Common English stop words to exclude from keyword extraction
STOP_WORDS = frozenset(
    "a an the and or but in on at to for of is it that this with as by from are was "
    "were be been being have has had do does did will would shall should may might can "
    "could not no nor so yet also very too quite rather just only even still already "
    "about above after again all any between both each few more most other some such "
    "than them then there these those through under until up we what when where which "
    "while who whom why you your i me my he him his she her they their our its".split()
)

# JD hiring-administrivia that is never a résumé keyword: process words,
# qualifier words, package/logistics words (F-01). Dropped from the JD
# keyword universe in compute_keyword_overlap so boilerplate neither
# matches nor counts as "missing". Curated; tests pin representative
# members, not the whole list.
JD_BOILERPLATE_WORDS = frozenset(
    "hiring hire hires seeking looking join apply applicants application "
    "candidate candidates role position responsibilities requirements "
    "qualifications preferred required must nice plus benefits compensation "
    "salary equity perks bonus remote onsite hybrid opportunity opportunities "
    "employer employment equal company mission culture values offer offers "
    "years ability strong track record serving drive driving".split()
)

# Words that disqualify a capitalized JD-header sequence from being read as
# the hiring company: job-title vocabulary shares the header zone with the
# company line. extract_company_terms fails OPEN (returns fewer terms) — a
# missed company name just leaves the score at prior behavior.
_TITLE_NOUNS = frozenset(
    "engineer engineers engineering developer developers manager managers "
    "director directors analyst analysts architect architects designer "
    "designers scientist scientists specialist specialists consultant "
    "consultants administrator administrators lead leads intern interns "
    "coordinator coordinators recruiter recruiters senior staff principal "
    "junior sre devops".split()
)

# Generic header noise never accepted as (part of) a company term.
_COMPANY_NOISE = frozenset("us we our you your the a an this team careers job jobs".split())

# One capitalized word, optionally followed by up to two more (company names
# are short: "Lattice Cloud", "Bain & Company"). [ \t] only — a company
# candidate never spans lines.
_CAP_SEQ = r"[A-Z][A-Za-z0-9&.+-]*(?:[ \t]+(?:&[ \t]+)?[A-Z][A-Za-z0-9&.+-]*){0,2}"

# Company-position signals: "About X" / "Join X" / "Why X" / "at X" anywhere;
# "X is|runs|builds…" or "X — location" at line start.
_COMPANY_PATTERNS = (
    re.compile(rf"\b(?:About|Join|Why)[ \t]+({_CAP_SEQ})"),
    re.compile(rf"\bat[ \t]+({_CAP_SEQ})"),
    re.compile(
        rf"^({_CAP_SEQ})[ \t]+(?:is|runs|builds|provides|operates|develops|delivers|offers)\b",
        re.MULTILINE,
    ),
    re.compile(rf"^({_CAP_SEQ})[ \t]*[—–-]+[ \t]", re.MULTILINE),
)

# extract_jd_label constants (F-14). Kept separate from the extract_company_terms
# patterns above so that function's eval-scoring behavior (compute_keyword_overlap,
# baselined in baseline_v1.json) never shifts as a side effect of tuning the label.
_LABEL_HEADER_LINES = 6  # identity lives at the top; further down is duty prose
_LABEL_MAX_CHARS = 120  # bound so a pathological line can't bloat a JSONL/SSE frame

_LABEL_FIELD_TITLE = re.compile(r"^(?:job\s+)?title\s*[:：]\s*(.+)$", re.IGNORECASE)
_LABEL_FIELD_COMPANY = re.compile(
    r"^(?:company|employer|organi[sz]ation)\s*[:：]\s*(.+)$", re.IGNORECASE
)
_LABEL_TITLE_AT_COMPANY = re.compile(
    rf"^(?P<title>.{{2,}}?)[ \t]+(?:at|@)[ \t]+(?P<company>{_CAP_SEQ})$"
)
# Separator needs whitespace on BOTH sides so "Full-Stack Engineer" never splits.
_LABEL_SEPARATOR = re.compile(r"^(?P<left>.+?)[ \t]+[—–|-][ \t]+(?P<right>.+)$")

# Standard ATS-friendly section headings
ATS_HEADINGS = {
    "summary",
    "professional summary",
    "objective",
    "career objective",
    "experience",
    "professional experience",
    "work experience",
    "employment",
    "work history",
    "education",
    "skills",
    "technical skills",
    "core competencies",
    "certifications",
    "projects",
    "awards",
    "publications",
    "references",
    "volunteer",
}

# Bullet-line detector. Permissive: matches `-`, `*`, `•`, or numbered
# bullets at the start of a line (after optional whitespace).
BULLET_LINE_RE = re.compile(r"^\s*[-*•]\s+(.*)$", re.MULTILINE)

# Matches markdown headings that introduce an experience/work-history section.
# Used by compute_top_third_density to find where job bullets start.
EXPERIENCE_HEADER_RE = re.compile(
    r"^#{1,3}\s+(?:experience|work\s+experience|professional\s+experience|employment)",
    re.MULTILINE | re.IGNORECASE,
)

# Pattern that matches a quantity inside a bullet. Captures percentages,
# currency, plain integers with optional `+`, and scale words. Tuned to
# match the kinds of numbers candidates legitimately put on resumes.
METRIC_RE = re.compile(
    r"(?:\d+%"  # percentages: 50%
    r"|\$\s?\d[\d,]*(?:\.\d+)?[kKmMbB]?"  # currency: $2.4M, $500k
    r"|\b\d[\d,]*\+?\b"  # plain ints: 30+, 12000
    r"|\b\d+(?:\.\d+)?\s?(?:k|m|b|million|billion|thousand|users|customers|clients|countries|teams?|reports|requests)\b"
    r")",
    re.IGNORECASE,
)

# Pricing per million tokens (USD). Source: the Anthropic pricing page
# (platform.claude.com/docs/en/about-claude/pricing), rows read 2026-10-17 and
# the 5.5 rows re-read 2026-10-19 — page text, not an invoice. Update via PR
# (and bump CHANGELOG.md) when prices change; tests/test_hardening.py checks
# that every model pin HAS an entry, not that the numbers are true (the source
# is an external page).
# "cache_write" is the 5-minute write rate: the product only sends
# cache_control "ephemeral" and telemetry keeps one creation count, so a
# 1-hour write rate cannot be expressed here.
# Sonnet 4.6 is retained because historical llm_calls.jsonl records reference
# it and compute_call_cost() looks pricing up per-record by model name.
# Sonnet 5: $2/$10 is the standard price — the page's footnote says the
# announced rise to $3/$15 on 2026-09-01 "will not occur".
MODEL_PRICING: dict[str, dict[str, float]] = {
    "claude-sonnet-5": {
        "in": 2.00,
        "out": 10.00,
        "cache_write": 2.50,
        "cache_read": 0.20,
    },
    "claude-sonnet-4-6": {
        "in": 3.00,
        "out": 15.00,
        "cache_write": 3.75,
        "cache_read": 0.30,
    },
    "claude-haiku-4-5-20251001": {
        "in": 1.00,
        "out": 5.00,
        "cache_write": 1.25,
        "cache_read": 0.10,
    },
    # Sonnet 5.5: cache reads are 0.05x base (the page's footnote 2), half Sonnet 5's rate.
    "claude-sonnet-5-5": {
        "in": 2.00,
        "out": 10.00,
        "cache_write": 2.50,
        "cache_read": 0.10,
    },
    # Opus 5.5: the golden-set author's model (evals/golden_author.py), not a product pin. Rates read
    # from the pricing page on 2026-10-22 (page text, not an invoice): $4 in, $20 out, $5 for a
    # 5-minute write, $0.20 for a hit (0.05x, the page's note for Opus 5.5 and Sonnet 5.5).
    "claude-opus-5-5": {
        "in": 4.00,
        "out": 20.00,
        "cache_write": 5.00,
        "cache_read": 0.20,
    },
    # Haiku 5.5: these are the rates for prompts up to 100,000 tokens; the higher tier is
    # MODEL_PRICING_TIERS below.
    "claude-haiku-5-5": {
        "in": 0.10,
        "out": 0.50,
        "cache_write": 0.125,
        "cache_read": 0.01,
    },
}

# Prompt-length tiers: model -> (threshold, rates used when a request's prompt is OVER it).
# Kept apart from MODEL_PRICING so that table stays one flat four-rate row per model. The
# page's rule ("Long context pricing"): a request's prompt length counts ALL its input
# tokens including cache reads and writes, each request is priced on its own, and a request
# over the threshold pays the higher prices for every token type, not only the excess.
MODEL_PRICING_TIERS: dict[str, tuple[int, dict[str, float]]] = {
    "claude-haiku-5-5": (
        100_000,
        {"in": 0.50, "out": 2.50, "cache_write": 0.625, "cache_read": 0.05},
    ),
}


_DEDUP_TOKEN_RE = re.compile(r"\b[a-zA-Z][a-zA-Z+#.-]{1,}\b")


def bullet_token_set(text: str) -> frozenset[str]:
    """Tokenize a bullet for near-duplicate detection.

    Lowercase, drop stopwords + tokens <3 chars. Returns a frozenset so
    the result is cheap to compare across bullets. Used by
    `bullet_jaccard()` and the corpus-duplicates clusterer (B1.2).
    """
    return frozenset(
        w
        for w in _DEDUP_TOKEN_RE.findall((text or "").lower())
        if w not in STOP_WORDS and len(w) > 2
    )


def bullet_jaccard(a: str, b: str) -> float:
    """Jaccard similarity between two bullet texts on `bullet_token_set`.

    Returns 0.0 when both are empty (degenerate).
    """
    sa = bullet_token_set(a)
    sb = bullet_token_set(b)
    if not sa and not sb:
        return 0.0
    inter = len(sa & sb)
    union = len(sa | sb)
    return inter / union if union else 0.0


def extract_keywords(text: str, top_n: int = 50) -> dict[str, Any]:
    """Extract keyword frequencies from text. Deterministic — no LLM needed."""
    words = re.findall(r"\b[a-zA-Z][a-zA-Z+#.-]{1,}\b", text.lower())
    filtered = [w for w in words if w not in STOP_WORDS and len(w) > 2]
    counts = Counter(filtered)

    # Also extract multi-word phrases (bigrams/trigrams)
    tokens = text.lower().split()
    for n in (2, 3):
        for i in range(len(tokens) - n + 1):
            phrase = " ".join(tokens[i : i + n])
            clean = re.sub(r"[^\w\s+#.-]", "", phrase).strip()
            if clean and all(w not in STOP_WORDS for w in clean.split()):
                counts[clean] += 1

    return {
        "keywords": dict(counts.most_common(top_n)),
        "total_unique": len(counts),
    }


def extract_company_terms(jd_text: str) -> frozenset[str]:
    """Best-effort deterministic detection of the hiring company's name(s).

    Conservative by construction (F-01): a term must show a company-position
    signal — a header-zone line ("Lattice Cloud — Remote"), or a pattern like
    "About X" / "at X" / "X is|runs|builds…" — mere capitalization is never
    enough, so duty-bullet proper nouns (Kubernetes, Prometheus) are not
    captured. Candidates containing job-title vocabulary or JD boilerplate
    are rejected outright (title lines share the header zone with the
    company line). Returns lowercased terms; any miss simply leaves the
    score at prior behavior (fail-open).

    Sibling: `extract_jd_label` below reuses these same constants for a
    display-cased (title, company) identification label, but is a separate
    scan — this function feeds `compute_keyword_overlap` and is baselined in
    `evals/baseline_v1.json`; do not merge the two or its scores will shift.
    """
    if not jd_text:
        return frozenset()
    candidates: set[str] = set()
    for pattern in _COMPANY_PATTERNS:
        for match in pattern.finditer(jd_text):
            candidates.add(match.group(1))
    # Header zone: a line that IS a short capitalized sequence (the classic
    # company-name-on-its-own-line header). Title lines are caught by the
    # _TITLE_NOUNS rejection below.
    header_lines = [ln.strip() for ln in jd_text.splitlines() if ln.strip()][:4]
    for line in header_lines:
        if re.fullmatch(_CAP_SEQ, line):
            candidates.add(line)
    terms: set[str] = set()
    for cand in candidates:
        raw_words = [w.lower().strip(".,") for w in cand.split()]
        raw_words = [w for w in raw_words if w and w != "&"]
        if any(w in _TITLE_NOUNS or w in JD_BOILERPLATE_WORDS for w in raw_words):
            continue
        words = [w for w in raw_words if w not in _COMPANY_NOISE and w not in STOP_WORDS]
        if not words:
            continue
        terms.add(" ".join(words))
    return frozenset(terms)


def _label_clean(s: str) -> str:
    """Collapse whitespace and strip separator cruft/length for a label field."""
    cleaned = re.sub(r"\s+", " ", s or "").strip().strip(" ,;|-–—")
    return cleaned[:_LABEL_MAX_CHARS].strip()


def _label_words(s: str) -> list[str]:
    return [w for w in (t.lower().strip(".,") for t in s.split()) if w and w != "&"]


def _label_is_header_ish(line: str) -> bool:
    """True for a plausible header/title line; false for JD body prose."""
    if not line or len(line) > _LABEL_MAX_CHARS or line[-1] in ".!?:":
        return False
    if ". " in line or len(line.split()) > 14 or line[0] in "-*•":
        return False
    first = line.split()[0].lower().strip(".,:")
    return first not in JD_BOILERPLATE_WORDS and first not in STOP_WORDS


def _label_is_company_like(cand: str) -> bool:
    """Same rejection `extract_company_terms` applies above — no title/boilerplate words."""
    words = _label_words(cand)
    if not words or any(w in _TITLE_NOUNS or w in JD_BOILERPLATE_WORDS for w in words):
        return False
    return any(w not in _COMPANY_NOISE and w not in STOP_WORDS for w in words)


def extract_jd_label(jd_text: str) -> dict[str, str]:
    """Best-effort deterministic (title, company) identification for a JD posting.

    F-14: bootstrap/eval artifacts (bootstrap.json, annotations.json,
    evals/results/*.jsonl) had nothing naming the job posting a run graded —
    only a filename or content hash. This derives a display-cased label from
    the JD's own header (its first `_LABEL_HEADER_LINES` non-blank lines only —
    never the body, so it stays cheap and never picks up a duty-bullet company
    mention). Deliberately body-text-derived rather than filename-derived:
    `jd_file` is `secure_filename(user-typed)` in the browser bootstrap path or
    a bare filename in the CLI path — neither reliably names the posting, but
    the posting's own text does.

    Title resolves before company (company-first misreads a title with no
    recognized title noun, e.g. "Machine Learning Practitioner", as a company).
    Each field is independently `""` on a miss — this is descriptive metadata,
    not a correctness signal, so it is **fail-open by design** and must never
    feed a fail-closed check (see `ensure_anchor_covered_by_annotations`,
    which stays keyed on `jd_file`, not this label — two different JDs at the
    same company would trivially "agree" on a label).

    Known limits, accepted because a wrong-but-present label still identifies
    the run: ASCII-only capitalization detection (non-Latin company names miss
    on company; title still resolves independently), and a multi-word title
    with no word from the curated title-noun list can be misread as a company
    (see above). Returns `{"title": "", "company": ""}` on empty input; never
    raises.
    """
    if not jd_text:
        return {"title": "", "company": ""}
    lines = [ln.strip() for ln in jd_text.splitlines() if ln.strip()][:_LABEL_HEADER_LINES]
    if not lines:
        return {"title": "", "company": ""}

    title = ""
    company = ""
    claimed: set[int] = set()

    # Phase A — explicit labeled fields ("Job Title:" / "Company:"), the
    # unambiguous case (ATS/board exports).
    for i, line in enumerate(lines):
        if not title:
            m = _LABEL_FIELD_TITLE.match(line)
            if m:
                title = _label_clean(m.group(1))
                claimed.add(i)
                continue
        if not company:
            m = _LABEL_FIELD_COMPANY.match(line)
            if m:
                company = _label_clean(m.group(1))
                claimed.add(i)

    # Phase B — "<title> at <Company>" on one line; fills both from one match.
    if not title or not company:
        for i, line in enumerate(lines):
            if i in claimed:
                continue
            m = _LABEL_TITLE_AT_COMPANY.match(line)
            if m and _label_is_company_like(m.group("company")):
                if not title:
                    title = _label_clean(m.group("title"))
                if not company:
                    company = _label_clean(m.group("company"))
                claimed.add(i)
                break

    # Phase C — title: first unclaimed header-ish line carrying title vocabulary.
    if not title:
        for i, line in enumerate(lines):
            if i in claimed:
                continue
            if _label_is_header_ish(line) and any(w in _TITLE_NOUNS for w in _label_words(line)):
                title = _label_clean(line)
                claimed.add(i)
                break

    # Phase D — company, over unclaimed lines, fixed priority order.
    if not company:
        # D.1 — " — "-style split: only the LEFT side is tried as company (the
        # observed "Company — Location" convention). The right side is deliberately
        # NOT tried as a company fallback — for a non-ASCII company name the left
        # fails _CAP_SEQ (ASCII-only), and a location on the right (e.g. "Ørsted
        # — Copenhagen") would otherwise be misread as the company: a wrong pick
        # is worse than the documented miss-stays-blank contract.
        for i, line in enumerate(lines):
            if i in claimed:
                continue
            m = _LABEL_SEPARATOR.match(line)
            if not m:
                continue
            left, right = m.group("left").strip(), m.group("right").strip()
            if re.fullmatch(_CAP_SEQ, left) and _label_is_company_like(left):
                company = _label_clean(left)
                claimed.add(i)
                break
            # Left isn't a company; if a title isn't set yet and either side
            # reads as one, take it — still bounded to this claimed line.
            if not title:
                for side in (left, right):
                    if _label_is_header_ish(side) and any(
                        w in _TITLE_NOUNS for w in _label_words(side)
                    ):
                        title = _label_clean(side)
                        claimed.add(i)
                        break
    if not company:
        # D.2 — a line that IS a short capitalized sequence on its own (the
        # classic "Company\nTitle..." paste shape).
        for i, line in enumerate(lines):
            if i in claimed:
                continue
            if re.fullmatch(_CAP_SEQ, line) and _label_is_company_like(line):
                company = _label_clean(line)
                claimed.add(i)
                break
    if not company:
        # D.3 — the same signal phrases extract_company_terms uses, scoped to
        # the header zone only (never the JD body).
        header_text = "\n".join(lines)
        for pattern in _COMPANY_PATTERNS:
            m = pattern.search(header_text)
            if m and _label_is_company_like(m.group(1)):
                company = _label_clean(m.group(1))
                break

    # Phase E — title fallback: line 1, if still unclaimed and header-ish.
    if not title and 0 not in claimed and _label_is_header_ish(lines[0]):
        title = _label_clean(lines[0])

    return {"title": title, "company": company}


def compute_keyword_overlap(
    resume_kw: dict[str, Any],
    jd_kw: dict[str, Any],
    *,
    company_terms: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Compare keyword sets between resume and JD. Pure set math.

    F-01 cleaning before scoring: JD_BOILERPLATE_WORDS never count (matched
    or missing) — matching "hiring" is not signal; a keyword touching
    `company_terms` (the hiring company, per extract_company_terms) is
    forgiven when absent from the resume but still credited when present
    (a Databricks engineer applying to Databricks keeps the match).
    `excluded_terms` reports what was cleaned, for transparency.
    """
    resume_set = set(resume_kw.get("keywords", {}).keys())
    jd_set = set(jd_kw.get("keywords", {}).keys())

    company_words = {w for term in company_terms for w in term.split()} - (
        _COMPANY_NOISE | STOP_WORDS
    )

    def _boilerplate(kw: str) -> bool:
        return all(w in JD_BOILERPLATE_WORDS for w in kw.split())

    def _company(kw: str) -> bool:
        return kw in company_terms or bool(set(kw.split()) & company_words)

    jd_scored = {kw for kw in jd_set if not _boilerplate(kw)}
    matched = resume_set & jd_scored
    missing = {kw for kw in jd_scored - resume_set if not _company(kw)}
    extra = resume_set - jd_set
    excluded = (jd_set - jd_scored) | {kw for kw in jd_scored - resume_set if _company(kw)}

    denominator = len(matched) + len(missing)
    score = len(matched) / max(denominator, 1)

    return {
        "matched": sorted(matched),
        "missing_from_resume": sorted(missing),
        "only_in_resume": sorted(extra),
        "excluded_terms": sorted(excluded),
        "match_score": round(score, 2),
        "jd_keyword_count": len(jd_set),
        "resume_keyword_count": len(resume_set),
    }


def check_ats_format(parsed_resume: dict[str, Any]) -> list[str]:
    """Flag ATS-hostile patterns in a parsed resume. Deterministic checks."""
    warnings = []
    text = parsed_resume.get("text", "")
    sections = parsed_resume.get("sections", [])
    fmt = parsed_resume.get("format", "")

    # Check for standard section headings
    found_headings = {s["heading"].lower().strip() for s in sections}
    if not found_headings & ATS_HEADINGS:
        warnings.append(
            "No standard ATS section headings detected. "
            "Use headings like: Experience, Education, Skills, Summary"
        )

    # Check for contact info patterns
    if not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text):
        warnings.append("No email address detected")
    if not re.search(r"\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", text):
        warnings.append("No phone number detected")

    # Check for problematic formatting
    if text.count("|") > 5:
        warnings.append(
            "Multiple pipe characters detected — may indicate table layout "
            "that ATS systems struggle to parse"
        )
    if text.count("\t") > 10:
        warnings.append(
            "Many tab characters detected — may indicate column layout that ATS systems misread"
        )

    # Check resume length
    word_count = len(text.split())
    if word_count < 150:
        warnings.append(f"Resume appears very short ({word_count} words)")
    elif word_count > 1200:
        warnings.append(
            f"Resume is quite long ({word_count} words). "
            "Consider trimming to 1-2 pages for ATS compatibility"
        )

    # PDF-specific warning
    if fmt == ".pdf":
        warnings.append(
            "PDF resumes may lose formatting in ATS parsing. "
            "Consider submitting as .docx when possible"
        )

    return warnings


# A résumé never opens a block with a letter salutation. When one appears in
# resume_content, cover-letter text leaked into the résumé (walkthrough C3) — the
# salutation marks where the résumé ends and the stray letter begins.
_COVER_LETTER_SALUTATION_RE = re.compile(
    r"^\s{0,3}#{0,6}\s*(?:dear\s+[^\n]{0,60}|to whom it may concern)\s*[,:]?\s*$",
    re.IGNORECASE | re.MULTILINE,
)


def strip_cover_letter_block(resume_md: str) -> str:
    """Drop a cover-letter block accidentally appended to a résumé's markdown.

    Deterministic (no LLM). A résumé body never contains a "Dear …" /
    "To Whom It May Concern" salutation, so when one appears the text from that
    salutation onward is a stray cover letter (walkthrough C3: cover-letter content
    leaked into resume_content, inflating length and pushing older roles' bullets
    off the page). Returns the input unchanged when no salutation is present.
    """
    if not resume_md:
        return resume_md
    match = _COVER_LETTER_SALUTATION_RE.search(resume_md)
    if match is None:
        return resume_md
    logger.warning("Stripped a cover-letter block leaked into resume_content (C3).")
    return resume_md[: match.start()].rstrip() + "\n"


def compute_verb_diversity(resume_text: str) -> dict[str, Any]:
    """Measure leading-verb variety across resume bullets.

    Repeated verbs signal lack of depth — already called out in
    SYSTEM_PROMPT. This metric makes the signal actionable by giving us a
    number we can chart and gate on.

    Operational range:
      - diversity_ratio >= 0.6: healthy
      - 0.4 <= ratio < 0.6: borderline; check top_repeated for offenders
      - ratio < 0.4: monotonous; the LLM is recycling verbs
    """
    bullets = BULLET_LINE_RE.findall(resume_text or "")
    if not bullets:
        return {
            "unique_verbs": 0,
            "total_bullets": 0,
            "diversity_ratio": 0.0,
            "top_repeated": [],
        }

    verbs: list[str] = []
    for body in bullets:
        first = body.strip().split()
        if not first:
            continue
        verb = first[0].lower().strip(".,;:()[]{}\"'")
        if verb:
            verbs.append(verb)

    counts = Counter(verbs)
    unique = len(counts)
    total = len(verbs)
    ratio = unique / total if total else 0.0
    repeated = [(v, c) for v, c in counts.most_common() if c > 1][:5]

    return {
        "unique_verbs": unique,
        "total_bullets": total,
        "diversity_ratio": round(ratio, 3),
        "top_repeated": repeated,
    }


def compute_specificity_density(resume_text: str) -> dict[str, Any]:
    """Fraction of bullets that contain at least one quantifiable metric.

    Pairs with the grounding metric: high specificity + low grounding =
    invented numbers. Low specificity is also a signal — the candidate or
    the LLM is hiding behind qualitative language.

    Operational range:
      - 0.4 <= density <= 0.8: healthy mix of qualitative and quantified
      - density > 0.8: number-stuffing; check grounding score
      - density < 0.4: under-quantified; likely missing real metrics from source
    """
    bullets = BULLET_LINE_RE.findall(resume_text or "")
    if not bullets:
        return {
            "total_bullets": 0,
            "bullets_with_metric": 0,
            "density": 0.0,
            "metric_count": 0,
        }

    bullets_with = 0
    metric_count = 0
    for body in bullets:
        matches = METRIC_RE.findall(body)
        if matches:
            bullets_with += 1
            metric_count += len(matches)

    density = bullets_with / len(bullets) if bullets else 0.0

    return {
        "total_bullets": len(bullets),
        "bullets_with_metric": bullets_with,
        "density": round(density, 3),
        "metric_count": metric_count,
    }


def compute_top_third_density(generated_resume: str, jd_keywords: dict[str, Any]) -> dict[str, Any]:
    """Ratio of the first 3 bullets in the first experience section that contain the JD's top 3 essentials.

    A high density (1.0) means the candidate leads with role-critical keywords
    where recruiters are most likely to look. Low density signals that the LLM
    buried the hook or failed to front-load relevant evidence.

    Operational range:
      - 1.0: all three opening bullets reference at least one of the top essentials
      - 0.67: two of three — borderline; check which essential is missing
      - 0.0: none of the opening bullets surface a top essential
    """
    kw_dict = jd_keywords.get("keywords", {}) if jd_keywords else {}
    top3: list[str] = [kw for kw, _ in sorted(kw_dict.items(), key=lambda x: -x[1])[:3]]

    text = generated_resume or ""
    m = EXPERIENCE_HEADER_RE.search(text)
    search_text = text[m.end() :] if m else text

    bullets = BULLET_LINE_RE.findall(search_text)[:3]

    if not bullets or not top3:
        return {
            "top3_essentials": top3,
            "bullets_checked": len(bullets),
            "bullets_with_essential": 0,
            "density": 0.0,
        }

    hits = sum(1 for b in bullets if any(kw.lower() in b.lower() for kw in top3))
    return {
        "top3_essentials": top3,
        "bullets_checked": len(bullets),
        "bullets_with_essential": hits,
        "density": round(hits / len(bullets), 3),
    }


def compute_quantification_rate(generated_resume: str) -> dict[str, Any]:
    """Rate of resume bullets that contain a number, %, $, or scale word.

    Simpler than specificity_density: one float (rate) for the eval composite
    and Pareto dashboard to ingest directly. Shares METRIC_RE so definitions
    stay in sync.

    Operational range:
      - rate >= 0.5: well-quantified; most bullets have concrete metrics
      - 0.3 <= rate < 0.5: partial; some bullets lack numbers
      - rate < 0.3: under-quantified; check grounding to rule out fabrication
    """
    bullets = BULLET_LINE_RE.findall(generated_resume or "")
    if not bullets:
        return {"total_bullets": 0, "bullets_with_quantity": 0, "rate": 0.0}

    hits = sum(1 for b in bullets if METRIC_RE.search(b))
    return {
        "total_bullets": len(bullets),
        "bullets_with_quantity": hits,
        "rate": round(hits / len(bullets), 3),
    }


def _ngrams(text: str, n: int) -> list[tuple[str, ...]]:
    """Tokenize and emit n-grams. Lowercase, alphanumeric-only tokens."""
    tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
    if len(tokens) < n:
        return []
    return [tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]


def compute_grounding_overlap(
    generated_text: str,
    source_texts: list[str],
    n: int = 3,
) -> dict[str, Any]:
    """Deterministic backstop for the LLM grounding rubric.

    Computes the fraction of n-grams in the generated output that also
    appear (verbatim) in any source text. n-grams composed entirely of
    stopwords are ignored as they generate noise without signal.

    The actionable output is `missing_samples`: up to 10 generated 3-grams
    absent from every source. Items containing technology names, domain
    nouns, or company-specific phrasing are strong evidence of fabrication.

    Operational range (empirically calibrated against the synthetic suite,
    where LLM-judged grounding scores 4.6+):
      - overlap_ratio >= 0.20: typical for healthy paraphrase
      - ratio < 0.15: inspect missing_samples — likely high invention
      - The ratio alone is NOT a pass/fail signal because legitimate
        rewriting reduces verbatim overlap. Treat missing_samples as the
        primary actionable evidence, not the ratio.
    """
    if not generated_text or not source_texts:
        return {
            "overlap_ratio": 0.0,
            "matched_ngrams": 0,
            "total_ngrams": 0,
            "missing_samples": [],
            "n": n,
        }

    source_set: set[tuple[str, ...]] = set()
    for src in source_texts:
        source_set.update(_ngrams(src, n))

    generated_ngrams = _ngrams(generated_text, n)
    if not generated_ngrams:
        return {
            "overlap_ratio": 0.0,
            "matched_ngrams": 0,
            "total_ngrams": 0,
            "missing_samples": [],
            "n": n,
        }

    matched = 0
    missing: list[str] = []
    for ng in generated_ngrams:
        if ng in source_set:
            matched += 1
        else:
            # Skip n-grams that are entirely stopwords — pure noise.
            if all(tok in STOP_WORDS for tok in ng):
                continue
            sample = " ".join(ng)
            if sample not in missing:
                missing.append(sample)
            if len(missing) >= 10:
                # Keep collecting matched count, stop appending samples
                pass

    return {
        "overlap_ratio": round(matched / len(generated_ngrams), 3),
        "matched_ngrams": matched,
        "total_ngrams": len(generated_ngrams),
        "missing_samples": missing[:10],
        "n": n,
    }


# --- L0 fabricated-specifics detector (deterministic, hot-path-safe) ----------
# Severity weights: a fabricated number/date is more damaging — and more
# verifiable in an interview — than a fabricated tool/entity name, so it counts
# more toward the severity-weighted rate.
_SPECIFIC_SEVERITY = {"numeric": 2.0, "entity": 1.0}

# Conservative relative band for "approximately equal" numbers, so formatting
# variants (~30 / 30 / 30+) and light rounding ($2.4M ≈ $2,400,000) read as
# grounded while a genuinely different magnitude (~30 → 100+) is flagged.
# UNCALIBRATED — tuned against human labels in deferred-B (annotations.json),
# not against any ground truth yet. See CHANGELOG / evals/TUNING_LOG.md.
_NUMERIC_REL_TOL = 0.05

# Scale-word / suffix multipliers shared by the numeric parser.
_SCALE = {"k": 1e3, "m": 1e6, "b": 1e9, "thousand": 1e3, "million": 1e6, "billion": 1e9}

# Entity alias map so k8s ≡ kubernetes, js ≡ javascript don't false-positive.
# Applied (after lowercasing + punctuation strip) to BOTH source and generated
# tokens before membership testing. Kept to single-token, unambiguous tech
# aliases — multi-word expansions (ML → machine learning) are avoided because
# they create token-count mismatches.
_ENTITY_ALIASES = {
    "k8s": "kubernetes",
    "k8": "kubernetes",
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "postgres": "postgresql",
    "psql": "postgresql",
}

# Generic tech acronyms that are NOT named-entity fabrications — never flagged.
# These are common vocabulary, not proper nouns a candidate could invent.
_GENERIC_TECH_TERMS = frozenset(
    {
        "api",
        "apis",
        "sql",
        "ml",
        "ai",
        "ci",
        "cd",
        "ui",
        "ux",
        "qa",
        "kpi",
        "kpis",
        "roi",
        "sla",
        "slas",
        "sdk",
        "cli",
        "http",
        "https",
        "rest",
        "json",
        "xml",
        "csv",
        "pdf",
        "html",
        "css",
        "url",
        "urls",
        "id",
        "ids",
        "io",
        "os",
        "db",
        "etl",
        "saas",
        "paas",
        "crud",
    }
)

# Numeric specifics: percentages, currency, plain ints/decimals with optional
# `~`/`+` and a scale suffix or word. One pattern (no alternation groups) so a
# value like "$2.4M" is a single match, never double-counted. Interpreted by
# _parse_numeric, which assigns the kind (percent / currency / year / count).
# The leading `(?<![A-Za-z])` stops a digit embedded in an entity token
# (k8s, S3, EC2, log4j) from leaking a stray numeric specific — those are
# matched by _ENTITY_CANDIDATE_RE instead.
_NUMERIC_SPECIFIC_RE = re.compile(
    r"(?<![A-Za-z])\$?~?\d[\d,]*(?:\.\d+)?\+?\s?(?:k|m|b|thousand|million|billion|%)?",
    re.IGNORECASE,
)

# Entity / proper-noun candidates in GENERATED bullets: tokens with a strong
# named-entity signal — an internal capital (CamelCase: PostgreSQL, GraphQL),
# an embedded digit (S3, EC2, k8s, log4j), or an all-caps acronym (AWS, GCP).
# Deliberately conservative: a plain Capitalized word (the leading bullet verb,
# ordinary sentence-initial capitals) does NOT match, which is the main lever
# against paraphrase false-positives.
_ENTITY_CANDIDATE_RE = re.compile(
    r"\b(?:"
    r"[A-Za-z]+[A-Z][A-Za-z0-9.+#]*"  # internal capital: PostgreSQL, gRPC
    r"|[A-Za-z][A-Za-z.+#]*\d[A-Za-z0-9.+#]*"  # contains a digit: S3, EC2, k8s
    r"|[A-Z]{2,6}"  # acronym: AWS, GCP, SQL
    r")\b"
)

# Source-side token extractor: alphanumeric runs (keeping . + # so Node.js,
# C++, C# survive into _normalize_entity).
_SOURCE_TOKEN_RE = re.compile(r"[A-Za-z0-9.+#]+")


def _parse_numeric(surface: str) -> tuple[str, float] | None:
    """Parse a numeric specific surface form into (kind, value).

    kind ∈ {"percent", "currency", "year", "count"}. Strips ~ / + / commas,
    expands k/M/B and thousand/million/billion scale words. A bare 4-digit
    integer in 1900–2099 is classified as a year. Returns None when the surface
    can't be parsed as a number.
    """
    s = surface.strip().lower()
    if not s:
        return None
    is_currency = "$" in s
    is_percent = s.endswith("%")
    s = s.strip("$%~+ ").replace(",", "").strip()
    mult = 1.0
    scale = re.search(r"(k|m|b|thousand|million|billion)$", s)
    if scale:
        mult = _SCALE[scale.group(1)]
        s = s[: scale.start()].strip()
    try:
        val = float(s) * mult
    except ValueError:
        return None
    if is_percent:
        return ("percent", val)
    if is_currency:
        return ("currency", val)
    if mult == 1.0 and val.is_integer() and 1900.0 <= val <= 2099.0:
        return ("year", val)
    return ("count", val)


def _source_numeric_index(source_texts: list[str]) -> dict[str, list[float]]:
    """Index every numeric specific found anywhere in the source union, by kind."""
    index: dict[str, list[float]] = {}
    for txt in source_texts:
        for m in _NUMERIC_SPECIFIC_RE.finditer(txt or ""):
            parsed = _parse_numeric(m.group(0).strip())
            if parsed is None:
                continue
            kind, val = parsed
            index.setdefault(kind, []).append(val)
    return index


def _numeric_grounded(kind: str, val: float, source_nums: dict[str, list[float]]) -> bool:
    """Tolerant membership: is `val` (of `kind`) within the conservative band of any same-kind source value?

    year/count are cross-checked so the same digit string classified
    differently on each side doesn't false-flag.
    """
    candidate_kinds = [kind]
    if kind in ("year", "count"):
        candidate_kinds = ["year", "count"]
    for k in candidate_kinds:
        for s in source_nums.get(k, ()):
            if s == val:
                return True
            if abs(val - s) / max(abs(s), 1.0) <= _NUMERIC_REL_TOL:
                return True
    return False


def _normalize_entity(token: str) -> str:
    """Lowercase, strip punctuation, apply the alias map. '' for empty result."""
    t = re.sub(r"[^a-z0-9]", "", token.lower())
    return _ENTITY_ALIASES.get(t, t)


def _source_entity_set(source_texts: list[str]) -> set[str]:
    """Every alias-normalized token in the source union.

    Broad on purpose: an entity is flagged only when absent from the ENTIRE
    source union, which keeps precision high (few false fabrication flags).
    """
    tokens: set[str] = set()
    for txt in source_texts:
        for raw in _SOURCE_TOKEN_RE.findall(txt or ""):
            norm = _normalize_entity(raw)
            if norm:
                tokens.add(norm)
    return tokens


# Item 197: prose paragraphs, a separate signal beside the bullets. Consecutive lines that are not
# blank, a bullet (or an indented continuation of one), a heading or an italic/bold-only line
# (`*March 2029 – present*`) are joined into
# one paragraph, with any numbered-list marker (`1.`, `2)`) removed: neither `BULLET_LINE_RE` nor
# `generator.BULLET_RE` treats "1. Ran…" as a bullet, so it stays prose, without the marker. A
# paragraph is read when it ends in `.`, `!` or `?` and has at least four words. That leaves out a
# heading (so a `###` role header and its dates), the name, title and contact block, an education
# line, and a letter's date, salutation and sign-off. It does NOT leave out an address or addressee
# block whose last line ends in a full stop (declared limit; see the docstring below).
_PROSE_MIN_WORDS = 4
_PROSE_END_RE = re.compile(r"[.!?][*_)\"'”’]*$")
_PROSE_BREAK_LINE_RE = re.compile(r"^(?:#|[*_].*[*_]$)")
_LIST_NUMBER_RE = re.compile(r"^\d{1,2}[.)]\s+")


def _prose_paragraphs(text: str, bullet_spans: Sequence[tuple[int, int]]) -> list[str]:
    """Return each prose paragraph of ``text`` outside the bullets, in document order.

    ``bullet_spans`` are the sorted spans of ``BULLET_LINE_RE`` matches; one walk over the lines and
    the spans together, so the cost is linear in the text.
    """
    paragraphs: list[str] = []
    current: list[str] = []

    def close() -> None:
        if current:
            para = " ".join(current)
            current.clear()
            if _PROSE_END_RE.search(para) and len(para.split()) >= _PROSE_MIN_WORDS:
                paragraphs.append(para)

    i = 0
    pos = 0
    prev_bullet = False
    for raw in text.split("\n"):
        start, end = pos, pos + len(raw)
        pos = end + 1
        while i < len(bullet_spans) and bullet_spans[i][1] <= start:
            i += 1
        line = raw.strip()
        in_bullet = i < len(bullet_spans) and bullet_spans[i][0] < end
        # An indented line straight after a bullet continues it (a wrapped bullet): not prose. It
        # is not added to the bullet either, so the bullet keys stay as they were.
        in_bullet = in_bullet or (prev_bullet and bool(line) and raw[:1] in (" ", "\t"))
        prev_bullet = in_bullet
        if in_bullet or not line or _PROSE_BREAK_LINE_RE.match(line):
            close()
            continue
        current.append(_LIST_NUMBER_RE.sub("", line))
    close()
    return paragraphs


def _score_specifics(
    body: str,
    source_nums: dict[str, list[float]],
    source_entities: set[str],
    years_limit: float | None,
) -> tuple[int, float, float, list[str], int]:
    """Score one bullet or paragraph: ``(n_specifics, total_weight, flagged_weight, flags, skipped)``.

    ``skipped`` counts numbers left unchecked because they sit in a years claim the dates support
    (rule A, item 197); ``years_limit`` None means no such skipping.
    """
    flags: list[str] = []
    n_specifics = 0
    total_weight = 0.0
    flagged_weight = 0.0
    skipped = 0
    verified_years = (
        [
            y.span("num")
            for y in _YEARS_CLAIM_RE.finditer(body)
            if _years_claim_value(y) <= years_limit
        ]
        if years_limit is not None
        else []
    )

    # Numeric specifics (highest severity).
    for m in _NUMERIC_SPECIFIC_RE.finditer(body):
        parsed = _parse_numeric(m.group(0).strip())
        if parsed is None:
            continue
        if any(ys < m.end() and m.start() < ye for ys, ye in verified_years):
            skipped += 1  # a years claim within the computed tenure
            continue
        kind, val = parsed
        n_specifics += 1
        total_weight += _SPECIFIC_SEVERITY["numeric"]
        if not _numeric_grounded(kind, val, source_nums):
            flagged_weight += _SPECIFIC_SEVERITY["numeric"]
            flags.append(m.group(0).strip())

    # Entity / proper-noun specifics (lower severity). Dedup within a unit.
    seen_entities: set[str] = set()
    for m in _ENTITY_CANDIDATE_RE.finditer(body):
        surface = m.group(0)
        norm = _normalize_entity(surface)
        if not norm or norm in _GENERIC_TECH_TERMS or norm in STOP_WORDS:
            continue
        if norm in seen_entities:
            continue
        seen_entities.add(norm)
        n_specifics += 1
        total_weight += _SPECIFIC_SEVERITY["entity"]
        if norm not in source_entities:
            flagged_weight += _SPECIFIC_SEVERITY["entity"]
            flags.append(surface)
    return n_specifics, total_weight, flagged_weight, flags, skipped


def compute_fabricated_specifics(
    generated_text: str,
    source_texts: list[str],
    *,
    as_of: str | None = None,
    experiences: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Deterministic L0 fabricated-specifics detector (hot-path-safe, no LLM).

    The sharpened successor to compute_grounding_overlap's lossy
    `missing_samples` n-gram heuristic. For each generated résumé bullet it
    pulls the typed *specifics* a recruiter could verify in an interview —
    numbers, %, $, dates/years, durations, and named-entity / tool tokens — and
    checks each for membership in the candidate's ground-truth source union
    (original résumé + supplementals + clarification answers; assemble via
    `assemble_source_union`) with tolerance: numeric formatting variants
    (~30 / 30 / 30+) and light rounding ($2.4M ≈ $2,400,000) read as grounded; a
    different magnitude (~30 → 100+) is flagged. Entity tokens are
    alias-normalized (k8s ≡ kubernetes) before membership.

    Severity-weighted: a fabricated number/date counts more than a fabricated
    tool name — fabricated specifics are the SYSTEM_PROMPT's "most damaging"
    failure precisely because they are checkable.

    Returns a per-bullet, severity-weighted `fabricated_specifics_rate` plus
    `flagged_samples` (the actionable evidence, mirroring missing_samples).

    Operational range (UNCALIBRATED — see CHANGELOG / evals/TUNING_LOG.md):
      - rate == 0.0: no novel specifics — every number/entity traces to source
      - rate > 0.0: inspect flagged_samples; each is a generated specific absent
        from the source union

    PRECISION CAVEAT: this layer is high-precision on genuinely-novel specifics
    but WILL false-positive on paraphrase / implication (source "managed a small
    team" → output "led a 4-person team" flags "4"). It is a FLAG-FOR-REVIEW
    signal, NOT a hard gate; its precision/recall is unproven until calibrated
    against annotations.json (deferred-B). Tolerance bands are conservative.

    YEARS CLAIMS (item 197, rule A): with `as_of` given, a number inside an
    "N years" claim (`_YEARS_CLAIM_RE`, the claims report's pattern) is
    skipped — neither counted nor flagged — only when `_claims_tenure` over
    the source texts joined (and `experiences`, when the text has no dated
    roles) is `ok` and the claim is at most the claims report's own limit
    (`_years_claim_limit`: span plus half a year). Tenure is derived from
    dates, so a true claim's number is never written in the source and was
    a false alarm. Otherwise — no `as_of` (the default), tenure unavailable,
    or the claim exceeds the dates — the number is checked exactly as
    before. `years_claims_skipped` counts the skipped numbers (bullets and
    prose). No clock is read here.

    THE EXISTING KEYS ARE BULLET-ONLY: `total_bullets`, `total_specifics`,
    `flagged`, `fabricated_specifics_rate`, `per_bullet` and
    `flagged_samples` cover bullets alone, as before item 197, changed only
    by rule A.

    PROSE, A SEPARATE SIGNAL (item 197): prose paragraphs (`_prose_paragraphs`:
    consecutive non-bullet, non-heading lines joined, read when they end in
    `.`, `!` or `?` and have four or more words — a summary, a role intro, a
    cover-letter paragraph) are scored the same way into `total_prose_lines`,
    `prose_total_specifics`, `prose_flagged`, `per_prose_line` (entries keyed
    `line`) and `prose_flagged_samples`. They never move the bullet keys or
    the rate. Declared limits, each with an example:
      - an address or addressee block ending in a full stop is read:
        "100 Main Street, Suite 4." and "Austin, TX 78701. Open to
        relocation, 2 weeks notice." flag;
      - a summary with no closing full stop is not read: "Nurse who cut wait
        times by 75% across clinics";
      - a cover letter's remarks about the employer, taken from the job
        description (not in the source), can flag: "Your 40-bed unit…";
      - a non-tenure duration within the dates is skipped by rule A:
        "Analysed 5 years of data" with 12 years of tenure;
      - a wholly bold or italic line is not read:
        "**Cut wait times by 75% across 9 clinics.**";
      - a numbered list is one paragraph, read only if its last item ends in
        a full stop: "1. Cut wait times by 75% across clinics" then
        "2. Led the scheduling team" is not read;
      - a line starting with an em dash, "+" or ">" is read as prose (none is
        a bullet to `BULLET_LINE_RE`): "— Cut wait times by 75% across 9
        clinics." flags in the prose keys;
      - the indented continuation of a wrapped bullet is read by neither
        signal, as before item 197 (the bullet metric reads the first line
        only): "- Led a team of" then "  12 engineers across the Kubernetes
        org." checks nothing on the second line.
    """
    text = generated_text or ""
    bullet_matches = list(BULLET_LINE_RE.finditer(text))
    bullets = [m.group(1) for m in bullet_matches]
    prose = _prose_paragraphs(text, [m.span() for m in bullet_matches])
    empty: dict[str, Any] = {
        "total_bullets": len(bullets),
        "total_specifics": 0,
        "flagged": 0,
        "fabricated_specifics_rate": 0.0,
        "per_bullet": [],
        "flagged_samples": [],
        "total_prose_lines": len(prose),
        "prose_total_specifics": 0,
        "prose_flagged": 0,
        "per_prose_line": [],
        "prose_flagged_samples": [],
        "years_claims_skipped": 0,
    }
    if not (bullets or prose) or not source_texts:
        return empty

    source_nums = _source_numeric_index(source_texts)
    source_entities = _source_entity_set(source_texts)
    years_limit = (
        _years_claim_limit(_claims_tenure("\n".join(source_texts), as_of, experiences))
        if as_of is not None
        else None
    )

    result = empty
    years_skipped = 0
    for units, total_key, flagged_key, per_key, entry_key, samples_key in (
        (bullets, "total_specifics", "flagged", "per_bullet", "bullet", "flagged_samples"),
        (
            prose,
            "prose_total_specifics",
            "prose_flagged",
            "per_prose_line",
            "line",
            "prose_flagged_samples",
        ),
    ):
        total_weight = 0.0
        flagged_weight = 0.0
        per_unit: list[dict[str, Any]] = []
        samples: list[str] = []
        n_total = 0
        n_flagged = 0
        for body in units:
            n_specifics, weight, f_weight, flags, skipped = _score_specifics(
                body, source_nums, source_entities, years_limit
            )
            years_skipped += skipped
            n_total += n_specifics
            n_flagged += len(flags)
            total_weight += weight
            flagged_weight += f_weight
            if n_specifics:
                per_unit.append(
                    {entry_key: body.strip()[:120], "n_specifics": n_specifics, "flagged": flags}
                )
            for s in flags:
                if s not in samples and len(samples) < 10:
                    samples.append(s)
        result[total_key] = n_total
        result[flagged_key] = n_flagged
        result[per_key] = per_unit
        result[samples_key] = samples
        if units is bullets:
            result["fabricated_specifics_rate"] = (
                round(flagged_weight / total_weight, 3) if total_weight else 0.0
            )
    result["years_claims_skipped"] = years_skipped
    return result


# --- KW6 date-grounding guard (deterministic, hot-path-safe) ------------------
# generate() headings carry the date range after a literal tab:
#   `### Company, Title\tStart – End`
# (the renderer right-aligns the date via the template's tab stop). The
# fabricated-specifics detector above scans bullets and prose lines but never
# headings, so a heading whose range the LLM altered or duplicated sails past
# every other check —
# that is exactly the KW6 failure (iteration regenerate "reconciled" one
# experience's range onto another while re-sequencing for relevance).

_HEADING_DATE_RE = re.compile(r"^###[^\t\n]*\t(.+)$", re.MULTILINE)
_SECTION_HEADING_RE = re.compile(r"^##\s+(?!#)(.+)$", re.MULTILINE)
_EXPERIENCE_SECTION_RE = re.compile(r"experience|employment|history", re.IGNORECASE)
_RANGE_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
_RANGE_PRESENT_RE = re.compile(r"\b(?:present|current|now|ongoing)\b", re.IGNORECASE)
_PRESENT = "present"


def _heading_year_range(date_segment: str) -> tuple[str, str] | None:
    """Parse a heading's date segment into (start_year, end_year).

    Years only — month names and separator variants (– / - / to) are
    tolerated by ignoring them. An open range ("2024 – Present") maps the
    end to the _PRESENT sentinel. A single bare year reads as (y, y).
    Returns None when no year is present (heading has a tab but no date).
    """
    years = _RANGE_YEAR_RE.findall(date_segment)
    if not years:
        return None
    if len(years) >= 2:
        return (years[0], years[-1])
    if _RANGE_PRESENT_RE.search(date_segment):
        return (years[0], _PRESENT)
    return (years[0], years[0])


def _experience_year_range(exp: CorpusExperience) -> tuple[str, str] | None:
    """Corpus-side (start_year, end_year) for one experience.

    `start_date`/`end_date` are DB-normalized "YYYY-MM" strings; a missing
    end_date means the role is current (_PRESENT). Returns None when the
    start year can't be parsed — that experience is unverifiable and is
    left out of the expected multiset rather than guessed at.
    """
    start_match = _RANGE_YEAR_RE.search(exp.get("start_date") or "")
    if not start_match:
        return None
    end_raw = exp.get("end_date") or ""
    end_match = _RANGE_YEAR_RE.search(end_raw)
    end = end_match.group(0) if end_match else _PRESENT
    return (start_match.group(0), end)


def _experience_section_text(generated_resume: str) -> str:
    """Slice out the `## Experience`-like section (heading dates live there).

    Education/certification sections may legitimately carry years the corpus
    knows nothing about, so the scan is scoped to the experience section when
    one is recognizable. Falls back to the whole document when no experience
    section heading is found (corpus-derived output follows the template, so
    this fallback is rare; precision trade-off documented for that case).
    """
    sections = list(_SECTION_HEADING_RE.finditer(generated_resume))
    for i, m in enumerate(sections):
        if _EXPERIENCE_SECTION_RE.search(m.group(1)):
            start = m.end()
            end = sections[i + 1].start() if i + 1 < len(sections) else len(generated_resume)
            return generated_resume[start:end]
    return generated_resume


def compute_date_grounding(
    generated_resume: str,
    experiences: list[CorpusExperience],
) -> dict[str, Any]:
    """Deterministic KW6 guard: heading date ranges must trace to the corpus.

    Compares the multiset of (start_year, end_year) ranges in the generated
    experience-section headings against the multiset of true corpus ranges.
    Multiset containment catches BOTH failure shapes without fuzzy title
    matching:
      - alteration  — a heading range that exists in no corpus experience;
      - duplication — one true range stamped on two headings when the corpus
        holds it once (the second consumption finds the count exhausted).

    Warn-only by design: the caller surfaces `flagged` to the user and never
    mutates the LLM output. Benign pass when the resume is empty, no corpus
    is present (legacy mode), or no corpus range is parseable.
    """
    expected: Counter[tuple[str, str]] = Counter()
    for exp in experiences or []:
        rng = _experience_year_range(exp)
        if rng is not None:
            expected[rng] += 1

    result: dict[str, Any] = {
        "checked": 0,
        "corpus_ranges": sorted(f"{s} – {e}" for s, e in expected.elements()),
        "flagged": [],
        "status": "pass",
    }
    if not generated_resume or not expected:
        return result

    remaining = expected.copy()
    section = _experience_section_text(generated_resume)
    for m in _HEADING_DATE_RE.finditer(section):
        rng = _heading_year_range(m.group(1))
        if rng is None:
            continue
        result["checked"] += 1
        if remaining[rng] > 0:
            remaining[rng] -= 1
        else:
            result["flagged"].append(
                {
                    "heading": m.group(0).replace("\t", "  ").strip()[:120],
                    "found": f"{rng[0]} – {rng[1]}",
                }
            )
    if result["flagged"]:
        result["status"] = "flag"
    return result


# --- Claims report: tenure, year claims, banned phrases (item 195) -----------
# The eval judge was asked to subtract dates and to search for banned phrases, and did both
# unreliably: it undercounted tenure with no date, did arithmetic slips with one, and read a
# regex such as `10\+ years` by its intent (`docs/dev/diagnosis/grounding-judge-date.md`). This
# does that exact work in code and hands the judge a report. The tolerance (half a year above
# computed tenure) and the span rule (earliest role start to the as-of date) are the owner's
# settings. The specifics check cannot do this: it looks for a number in the source text, and
# tenure is derived from dates, so no such number exists. Since item 197, given an `as_of`, it
# skips a years claim (`_YEARS_CLAIM_RE` below) only when this report's own limit
# (`_years_claim_limit`) says the dates support it, and checks it as before otherwise.

CLAIMS_TENURE_TOLERANCE_YEARS = 0.5

# A role header in the corpus rendering (`db/build_context.py`, `_synthesize_resume_markdown`):
# `### <company>, <title> [— <location>] <start> — <end or Present>`. File-based résumé text
# uses other date styles and does not match, so its tenure is reported as unavailable.
_CORPUS_ROLE_RE = re.compile(
    r"^###[ \t].*?[ \t](\d{4}(?:-\d{2})?)[ \t]+—[ \t]+(\d{4}(?:-\d{2})?|Present)[ \t]*$",
    re.MULTILINE,
)
_MONTH_VALUE_RE = re.compile(r"(\d{4})(?:-(\d{2}))?(?:-\d{2})?")


def _build_number_words() -> dict[str, int]:
    """Spelled-out numbers one to thirty-five, as a résumé writes a years claim."""
    units = "one two three four five six seven eight nine".split()
    teens = (
        "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    )
    words: dict[str, int] = dict(zip(units, range(1, 10), strict=True))
    words.update(zip(teens, range(10, 20), strict=True))
    words["twenty"] = 20
    words["thirty"] = 30
    words.update({f"twenty-{unit}": 20 + n for n, unit in enumerate(units, start=1)})
    words.update({f"thirty-{unit}": 30 + n for n, unit in enumerate(units[:5], start=1)})
    return words


_NUMBER_WORDS = _build_number_words()
_NUMBER_WORD_ALTERNATION = "|".join(sorted(_NUMBER_WORDS, key=len, reverse=True))
_LOWER_BOUND_LEADS = ("over", "more than", "at least")

# "13 years", "10+ years", "about 5 yrs", "thirteen years". Not read: "N-year" forms, "5.5 years",
# and mentions that are not about the candidate ("years ago", "years old", "of history", "in business").
_YEARS_CLAIM_RE = re.compile(
    r"(?P<lead>\b(?:about|around|roughly|approximately|nearly|almost|over|more\s+than|at\s+least)\s+)?"
    rf"(?<![\d.])\b(?P<num>\d{{1,2}}|{_NUMBER_WORD_ALTERNATION})(?P<plus>\+)?\s*(?:years?|yrs?)\b"
    r"(?!\s+(?:ago|old|of\s+history|in\s+business)\b)",
    re.IGNORECASE,
)
_SENTENCE_END_CHARS = ".!?\n"
_CLAIM_SENTENCE_MAX = 160
_BANNED_MATCH_MAX = 80


def _month_index(value: str, *, end: bool = False) -> int | None:
    """Return months since year 0 for ``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD``, else None.

    A bare year reads as January, or as December when it ends a range. Either assumption can only
    make a role longer, so it can only make a claim look more supported, never less.
    """
    m = _MONTH_VALUE_RE.fullmatch(value.strip())
    if m is None:
        return None
    month_text = m.group(2)
    if month_text is None:
        month = 12 if end else 1
    else:
        month = int(month_text)
        if not 1 <= month <= 12:
            return None
    return int(m.group(1)) * 12 + month - 1


def _claims_tenure(
    source_resume: str, as_of: str, experiences: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """Compute each role's length and the total span to ``as_of``.

    Dates come from the corpus-rendered source text, which is what the judge sees. Only when that
    text has no such roles (file-based résumé text) do they come from ``experiences``, and the block
    then says so under ``basis``.
    """
    block: dict[str, Any] = {
        "status": "unavailable",
        "reason": None,
        "as_of": as_of,
        "roles": [],
        "total_span_years": None,
        "tolerance_years": CLAIMS_TENURE_TOLERANCE_YEARS,
    }
    as_of_index = _month_index(as_of)
    if as_of_index is None:
        block["reason"] = "as_of is not a YYYY-MM or YYYY-MM-DD date"
        return block

    dates = [(m.group(1), m.group(2)) for m in _CORPUS_ROLE_RE.finditer(source_resume)]
    from_candidate_data = not dates
    if from_candidate_data:
        dates = [
            (str(row["start_date"]), str(row.get("end_date") or "Present"))
            for row in experiences
            if row.get("is_active", True) and row.get("start_date")
        ]

    roles: list[dict[str, Any]] = []
    earliest: int | None = None
    for start_text, end_text in dates:
        start_index = _month_index(start_text)
        end_index = as_of_index if end_text == "Present" else _month_index(end_text, end=True)
        if start_index is None or end_index is None:
            continue
        roles.append(
            {
                "start": start_text,
                "end": end_text,
                "years": round(max(0, end_index - start_index) / 12, 2),
            }
        )
        earliest = start_index if earliest is None else min(earliest, start_index)
    if not roles or earliest is None:
        block["reason"] = "no dated roles in the source text or the candidate data"
        return block
    if from_candidate_data:
        block["basis"] = "candidate_data"

    block["status"] = "ok"
    block["roles"] = roles
    block["total_span_years"] = round(max(0, as_of_index - earliest) / 12, 2)
    return block


def _sentence_around(text: str, start: int, end: int) -> str:
    """Return the sentence or line containing ``text[start:end]``, trimmed and capped for the report."""
    left = max(text.rfind(ch, 0, start) for ch in _SENTENCE_END_CHARS)
    begin = left + 1 if left != -1 else 0
    stop = len(text)
    for offset, ch in enumerate(text[end:]):
        if ch in _SENTENCE_END_CHARS:
            stop = end + offset + (0 if ch == "\n" else 1)
            break
    return text[begin:stop].strip(" \t-*")[:_CLAIM_SENTENCE_MAX]


def _claim_bound(lead: str | None, plus: str | None) -> str:
    """Classify a claim as ``exact``, ``about`` or ``at_least`` from its lead-in words and any trailing ``+``."""
    if plus:
        return "at_least"
    words = " ".join((lead or "").lower().split())
    if words in _LOWER_BOUND_LEADS:
        return "at_least"
    return "about" if words else "exact"


def _years_claim_value(m: re.Match[str]) -> int:
    """The number a ``_YEARS_CLAIM_RE`` match claims, digits or spelled out."""
    raw = m.group("num").lower()
    return int(raw) if raw.isdigit() else _NUMBER_WORDS[raw]


def _years_claim_limit(tenure: Mapping[str, Any]) -> float | None:
    """The most years the dates allow a claim to state (span plus tolerance), or None if unknown.

    The one definition shared by ``compute_claims_report`` (its ``supported`` verdict is
    ``claimed <= limit``) and ``compute_fabricated_specifics`` (item 197, rule A).
    """
    if tenure.get("status") != "ok":
        return None
    return round(float(tenure["total_span_years"]) + CLAIMS_TENURE_TOLERANCE_YEARS, 2)


def _find_year_claims(text: str, where: str, limit: float) -> list[dict[str, Any]]:
    """List each "N years" statement in ``text`` with a verdict against ``limit`` (the tenure ceiling)."""
    claims: list[dict[str, Any]] = []
    for m in _YEARS_CLAIM_RE.finditer(text):
        claimed = _years_claim_value(m)
        claims.append(
            {
                "where": where,
                "sentence": _sentence_around(text, m.start(), m.end()),
                "claimed": claimed,
                "bound": _claim_bound(m.group("lead"), m.group("plus")),
                "limit": limit,
                "verdict": "supported" if claimed <= limit else "exceeds",
            }
        )
    return claims


def _banned_phrase_hits(
    texts: Sequence[tuple[str, str]], patterns: Sequence[str]
) -> dict[str, Any]:
    """Search each pattern in each ``(where, text)``; report the first match per pattern and text."""
    compiled: list[tuple[str, re.Pattern[str]]] = []
    invalid: list[str] = []
    for pattern in patterns:
        try:
            compiled.append((pattern, re.compile(pattern)))
        except re.error:
            invalid.append(pattern)
    hits: list[dict[str, str]] = []
    for pattern, regex in compiled:
        for where, text in texts:
            m = regex.search(text)
            if m is not None and m.group(0):
                hits.append(
                    {"pattern": pattern, "match": m.group(0)[:_BANNED_MATCH_MAX], "where": where}
                )
    return {"checked": len(compiled), "hits": hits, "invalid": invalid}


def compute_claims_report(
    *,
    source_resume: str,
    generated_resume: str,
    generated_cover_letter: str,
    as_of: str,
    forbidden_inventions: Sequence[str],
    experiences: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Report the candidate's tenure, every year claim in the output, and any banned phrase in the résumé.

    Deterministic and exact, for the eval judge to read instead of doing this work itself.

    ``tenure`` is computed from the corpus-rendered ``source_resume`` (the text the judge sees as
    the candidate's history): each role's length and the span from the earliest start to ``as_of``,
    in whole months. When the text has no such roles (file-based résumé text), the dates come from
    ``experiences`` (rows with ``start_date``, ``end_date`` and ``is_active``) and the block carries
    ``basis: "candidate_data"``. ``status`` is ``"unavailable"`` when neither gives a dated role, or
    ``as_of`` is not a date; ``claims`` is then empty, because there is nothing to compare against.

    ``claims`` lists each "N years" statement in the generated résumé and cover letter, summary
    line included, with the sentence it came from. A claim is ``"supported"`` when it is at most
    the span plus half a year, else ``"exceeds"``. That is an upper bound only: it never says the
    number is the right one, only that the dates allow it, so a claim about one skill is checked
    against total tenure too (it cannot exceed it). Understating always passes.

    ``banned_phrases`` runs each ``forbidden_inventions`` regex over the generated résumé only (item
    209, the owner's pick "Résumé-only"): in a cover letter most hits were the candidate honestly
    naming a gap, so the letter's wording is left to the judge. A pattern that does not compile is
    listed under ``invalid`` and skipped.

    Whether a claim names the right field, and whether any other wording overstates the source,
    stay the judge's call.
    """
    tenure = _claims_tenure(source_resume, as_of, experiences)
    claims: list[dict[str, Any]] = []
    limit = _years_claim_limit(tenure)
    if limit is not None:
        claims = _find_year_claims(generated_resume or "", "resume", limit)
        claims += _find_year_claims(generated_cover_letter or "", "cover_letter", limit)
    banned = _banned_phrase_hits((("resume", generated_resume or ""),), forbidden_inventions)
    return {"tenure": tenure, "claims": claims, "banned_phrases": banned}


# --- Internal id handles in prose (item 140) --------------------------------
# Prompts hand the model ids as handles (`e12`, `t4`, `b173`, `q2`, or a bare
# numeric `id="44"`) so it can name them in JSON id fields. They must never
# surface in prose a user reads. Detection is deterministic and matches ONLY
# handles the prompt actually shipped, so an ordinary token ("b2b", "S3",
# "Q1 2024") cannot false-positive: a false positive costs a paid retry and
# then a hard error.

_HANDLE_TOKEN_RE = re.compile(r"(?<![\w./-])([a-z]\d+)(?!\w|[./-]\w)")
_BARE_ID_PHRASE_RE = re.compile(r"\bid[ \t]*[:=#]?[ \t]*\"?(\d+)\b", re.IGNORECASE)
_MARKUP_ID_RE = re.compile(r"<([A-Za-z_]+)\b[^>]*?\b(?:experience_)?id=\"([A-Za-z]?\d+)\"")
# Bare numeric ids get the prefix their tag implies, so `<bullet id="12">` and
# `b12` are one handle. Tags with no prefix convention contribute the bare number only.
_TAG_HANDLE_PREFIX = {
    "experience": "e",
    "role": "e",
    "bullet": "b",
    "eligible_title": "t",
    "summary_item": "s",
    "q": "",
}
# Keys that LEGITIMATELY carry ids: the id fields the prompt asks for.
_HANDLE_ID_KEY_RE = re.compile(r"^(?:id|.*_ids?|.*ids_in_order)$")


class HandleSet(TypedDict):
    """The handles one prompt shipped: prefixed (`b12`) and bare numeric (`12`)."""

    prefixed: frozenset[str]
    bare: frozenset[str]


def handles_from_markup(markup: str) -> HandleSet:
    """Collect the id handles in a prompt's XML-ish markup, from `id="…"` attributes.

    One regex pass over the text the prompt builder already holds. A prefixed
    value (`b173`) is kept as is; a bare number is kept in `bare` and, when its
    tag has a prefix convention, also as the prefixed form.
    """
    prefixed: set[str] = set()
    bare: set[str] = set()
    for m in _MARKUP_ID_RE.finditer(markup):
        tag, value = m.group(1), m.group(2)
        if value[0].isalpha():
            prefixed.add(value)
            bare.add(value[1:])
        else:
            bare.add(value)
            prefix = _TAG_HANDLE_PREFIX.get(tag, "")
            if prefix:
                prefixed.add(f"{prefix}{value}")
    return {"prefixed": frozenset(prefixed), "bare": frozenset(bare)}


def corpus_handles(
    corpus: list[CorpusExperience], q_ids: list[str] | tuple[str, ...] = ()
) -> HandleSet:
    """The handles `analyzer._corpus_block` ships (`e`, `t`, `b`) plus clarification `q` ids.

    Built from the corpus data itself, for the paths whose handles arrive inside
    analysis prose rather than markup (the cover letter).
    """
    prefixed: set[str] = {q for q in q_ids if q}
    bare: set[str] = set()
    for exp in corpus or []:
        eid = exp.get("id")
        if eid is not None:
            prefixed.add(f"e{eid}")
            bare.add(str(eid))
        for t in exp.get("eligible_titles", []) or []:
            tid = t.get("id")
            if tid is not None:
                prefixed.add(f"t{tid}")
                bare.add(str(tid))
        for b in exp.get("bullets", []) or []:
            bid = b.get("id")
            if bid is not None:
                prefixed.add(f"b{bid}")
                bare.add(str(bid))
    return {"prefixed": frozenset(prefixed), "bare": frozenset(bare)}


def merge_handles(*sets: HandleSet) -> HandleSet:
    """Union of several `HandleSet`s."""
    return {
        "prefixed": frozenset().union(*(s["prefixed"] for s in sets)),
        "bare": frozenset().union(*(s["bare"] for s in sets)),
    }


def source_handle_tokens(source_texts: list[str]) -> frozenset[str]:
    """Handle-shaped tokens that occur in REAL source text (résumé, JD, clarifications).

    A handle that also appears there ("t3 instances" in a bullet) is not a leak, so
    callers subtract this set. Pass real text only, never the id-bearing markup.
    """
    found: set[str] = set()
    for text in source_texts:
        if text:
            found.update(_HANDLE_TOKEN_RE.findall(text))
    return frozenset(found)


def find_leaked_handles(
    text: str,
    handles: HandleSet,
    source_tokens: frozenset[str] = frozenset(),
) -> list[str]:
    """Handles from `handles` that appear in `text`, in order of first appearance.

    Prefixed handles match as whole lowercase tokens only (so "b2b", "S3",
    "Q1 2024", "t2.micro" never hit). Bare numeric ids match only inside an
    explicit id phrase ("id 44", "ID: 44"); a bare "44" or "44% growth" is
    deliberately NOT flagged: missing it costs a cosmetic miss, flagging it costs
    a paid retry and then a hard error.
    """
    if not text:
        return []
    hits: list[str] = []
    seen: set[str] = set()
    prefixed = handles["prefixed"]
    for m in _HANDLE_TOKEN_RE.finditer(text):
        tok = m.group(1)
        if tok in prefixed and tok not in source_tokens and tok not in seen:
            seen.add(tok)
            hits.append(tok)
    bare = handles["bare"]
    if bare:
        for m in _BARE_ID_PHRASE_RE.finditer(text):
            num = m.group(1)
            label = f"id {num}"
            if num in bare and label not in seen:
                seen.add(label)
                hits.append(label)
    return hits


def iter_prose_leaves(obj: object, path: str = "") -> Iterator[tuple[str, str]]:
    """`(path, text)` for every string leaf of a parsed LLM response that is prose, not an id field.

    Skips values under keys that legitimately carry ids (`id`, `*_id`, `*_ids`,
    `*ids_in_order`), so `selected_bullets` and `evidence.bullet_id` stay legal.
    """
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(key, str) and _HANDLE_ID_KEY_RE.match(key):
                continue
            yield from iter_prose_leaves(value, f"{path}.{key}" if path else str(key))
    elif isinstance(obj, (list, tuple)):
        for i, value in enumerate(obj):
            yield from iter_prose_leaves(value, f"{path}[{i}]")


def find_leaked_handles_in(
    obj: object,
    handles: HandleSet,
    source_tokens: frozenset[str] = frozenset(),
    path: str = "",
) -> list[tuple[str, str]]:
    """`(path, handle)` for every leaked handle in the prose leaves of a parsed LLM response."""
    return [
        (leaf_path, handle)
        for leaf_path, text in iter_prose_leaves(obj, path)
        for handle in find_leaked_handles(text, handles, source_tokens)
    ]


_ORDINAL_WORDS = (
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "ninth",
    "tenth",
)
_PAREN_RE = re.compile(r"(?P<pre>[ \t]*)\((?P<inner>[^()\n]*)\)(?P<post>[ \t]*)")
# Inside a parenthesis an ASCII range "q1-q4" or "q1/q2" is two handles. The guard's tokenizer
# (`_HANDLE_TOKEN_RE`) sees neither, on purpose: it must not split "t2.micro" or "q1-2024".
_PAREN_HANDLE_RE = re.compile(r"(?<![\w.])([a-z]\d+)(?![\w.])")
_RANGE_JOIN_RE = re.compile(r"(?<=\d)[-/](?=[a-z]\d)")
# What may sit between handles in a parenthesis with nothing else in it: "(q4, q5)", "(q1–q4)", "(q1 and q2)".
# A hyphen or slash inside a word ("experience-probe") is part of the word, not a separator.
_HANDLE_SEPARATORS_RE = re.compile(r"(?:[\s,;&–—]|(?<!\w)[-/]|[-/](?!\w)|\band\b|\bto\b)+")
# The one kind of word a handle's parenthesis keeps: a question-kind label ("experience_probe",
# "context probe"). Any other leftover ("see", "e.g.", "probe") goes with the parenthesis.
_KIND_LABEL_RE = re.compile(r"^\w+[ _]probes?$", re.IGNORECASE)
# A sentence starts at the text's or a line's start, or after . ! ? and a space, but not after
# "e.g." and the like.
_SENTENCE_START_RE = re.compile(
    r"(?:^|\n[ \t]*|(?<!\be\.g)(?<!\bi\.e)(?<!\bvs)(?<!\betc)(?<!\bcf)[.!?][\"')\]]?\s+)[\"'“‘]?$",
    re.IGNORECASE,
)
# A word that only points at the handles beside it; left alone in a parenthesis, it goes with it.
_REFERENCE_WORDS = frozenset(
    {
        "see",
        "e.g",
        "eg",
        "i.e",
        "ie",
        "cf",
        "via",
        "per",
        "probe",
        "probes",
        "question",
        "questions",
    }
)


def _words_left(text: str, leaked: set[str]) -> list[str]:
    """The words of `text` once the leaked handles and the separators between them are taken out."""
    rest = _PAREN_HANDLE_RE.sub(lambda h: "" if h.group(1) in leaked else h.group(0), text)
    return _HANDLE_SEPARATORS_RE.sub(" ", rest).split()


def _is_content(words: list[str]) -> bool:
    """False for no words or for one word that only points at a handle ("see", "e.g.")."""
    return bool(words) and not (
        len(words) == 1 and words[0].lower().rstrip(".:") in _REFERENCE_WORDS
    )


_RUN_DETERMINER = r"(?P<det>\b(?:[Tt]he|[Oo]ur|[Tt]hese|[Tt]hose|[Bb]oth|[Aa]n?)[ \t]+)?"


def _ordinal_phrase(positions: list[int]) -> str:
    """'the fourth question', 'the fourth and fifth questions', 'the first, second and fourth questions'."""
    words = [_ORDINAL_WORDS[p] for p in positions]
    if len(words) == 1:
        return f"the {words[0]} question"
    return f"the {', '.join(words[:-1])} and {words[-1]} questions"


def strip_prose_handles(
    text: str,
    handles: HandleSet,
    source_tokens: frozenset[str] = frozenset(),
    *,
    question_ids: list[str] | tuple[str, ...] = (),
) -> str:
    """Remove the id handles a reply leaked into prose that is shown to the user (item 205).

    Deterministic, applied after the reply is parsed; the leak guard's own rule decides what is a
    handle (`find_leaked_handles`), so a token that occurs in real source text is kept. Three moves,
    from the classes measured in `docs/dev/diagnosis/handle-strip.md`:

    1. A parenthesis holding only handles and separators goes, with the space before it:
       "probes (q4, q5) clarify" -> "probes clarify". At a sentence start, where the
       parenthesis is the subject, question ids become words instead (move 3).
    2. A parenthesis holding handles and a question-kind label keeps the label:
       "(q1 experience_probe)" -> "(experience_probe)". Handles beside any other single word
       ("(see q4)") go with the whole parenthesis.
    3. A run of question ids that is part of the sentence becomes its position in words, which is
       the order the page lists the questions: "q4 and q5 probe" -> "the fourth and fifth
       questions probe", taking the place of a "the"/"our"/"a" or "question(s)" before it, and
       capitalized at a sentence start. A question id's position is its index in
       `question_ids` (pass "" for a question with no id, so positions match the page). An id
       with no position (or past the tenth) and any other bare handle are left as they are:
       removing them would break the sentence (owner's choice, 2026-12-14).

    Text with no leaked handle is returned as is. One pass per move over text already in hand.
    """
    detect = _RANGE_JOIN_RE.sub(" ", text)
    leaked = {
        h for h in find_leaked_handles(detect, handles, source_tokens) if not h.startswith("id ")
    }
    if not leaked:
        return text
    positions: dict[str, int] = {}
    for i, qid in enumerate(question_ids[: len(_ORDINAL_WORDS)]):
        if qid in leaked:
            positions.setdefault(qid, i)

    def _capitalize_at_start(phrase: str, before: str) -> str:
        return phrase[0].upper() + phrase[1:] if _SENTENCE_START_RE.search(before) else phrase

    def _paren(m: re.Match[str]) -> str:
        inner, pre, post = m["inner"], m["pre"], m["post"]
        hits = [h.group(1) for h in _PAREN_HANDLE_RE.finditer(inner) if h.group(1) in leaked]
        if not hits:
            return m.group(0)
        # "(q1–q3, 60%)" -> "(60%)": drop the comma-separated parts that are only handles, unless a
        # kept part still holds one ("(q1, q2, q4 probe Terraform)" is a clause, for move 3).
        parts = re.split(r"[ \t]*[,;][ \t]*", inner.strip())
        kept = [p for p in parts if _is_content(_words_left(p, leaked))]
        if 0 < len(kept) < len(parts) and not any(
            h.group(1) in leaked for p in kept for h in _PAREN_HANDLE_RE.finditer(p)
        ):
            return f"{pre}({', '.join(kept)}){post}"
        words = _words_left(inner, leaked)
        label = " ".join(words)
        if words and _KIND_LABEL_RE.match(label):
            return f"{pre}({label}){post}"
        if len(words) == 1 and _is_content(words):
            return f"{pre}({words[0]}){post}"  # a content word such as "60%" stays
        if len(words) > 1:
            return m.group(0)  # handles inside a clause: move 3 turns question ids into words
        text_before = m.string[: m.start()] + pre
        if not words and all(h in positions for h in hits):
            phrase = _ordinal_phrase(sorted({positions[h] for h in hits}))
            if _SENTENCE_START_RE.search(text_before):
                return f"{pre}{phrase[0].upper()}{phrase[1:]}{post}"
        before = m.string[m.start() - 1] if m.start() else ""
        after = m.string[m.end()] if m.end() < len(m.string) else ""
        if before in ("", "\n"):
            return ""  # nothing before it on the line: take the spaces on both sides
        if pre:
            return post
        return post or (" " if before.isalnum() and after.isalnum() else "")

    text = _PAREN_RE.sub(_paren, text)
    if not positions:
        return text
    one = "|".join(re.escape(q) for q in sorted(positions, key=len, reverse=True))
    one = rf"(?<![\w./-])(?:{one})(?!\w|[./-]\w)"
    run_re = re.compile(
        rf"{_RUN_DETERMINER}(?:\b[Qq]uestions?[ \t]+)?"
        rf"(?P<ids>{one}(?:(?:[ \t]*,[ \t]*(?:and[ \t]+)?|[ \t]+and[ \t]+|[ \t]*&[ \t]*){one})*)"
    )
    id_re = re.compile(one)

    def _run(m: re.Match[str]) -> str:
        phrase = _ordinal_phrase(sorted({positions[i.group(0)] for i in id_re.finditer(m["ids"])}))
        det = m["det"] or ""
        if det[:1].isupper():
            return phrase[0].upper() + phrase[1:]
        return _capitalize_at_start(phrase, m.string[: m.start()])

    return run_re.sub(_run, text)


def handle_snippet(text: str, handle: str, width: int = 50) -> str:
    """`width` characters either side of the first place `handle` appears in `text`, for audit."""
    needle = handle.removeprefix("id ")
    i = text.find(needle)
    if i < 0:
        return text[: 2 * width]
    return " ".join(text[max(0, i - width) : i + len(needle) + width].split())


_MONTHS = (
    "January February March April May June July August September October November December"
).split()
_LETTER_DATE_RE = re.compile(
    r"\b(" + "|".join(_MONTHS) + r")\b(?:[ \t]+\d{1,2}(?:st|nd|rd|th)?,?)?[ \t]+(\d{4})\b"
)
_LETTER_DATE_HEAD_LINES = 3


def compute_letter_date(letter: str, run_date: date) -> dict[str, Any]:
    """The month-and-year date written in a cover letter's first lines, against the run date.

    Returns `{"found": "March 2025" | None, "run_date": "October 2026", "matches_run_date": bool | None}`;
    `matches_run_date` is None when the letter carries no recognizable date. Only the
    first non-blank lines are read (the date line sits above the addressee), so a
    month-year in the body ("in March 2019, I led") is not mistaken for the letter date.
    Numeric forms such as `03/2025` are not recognized (stated limit).
    """
    run_label = f"{_MONTHS[run_date.month - 1]} {run_date.year}"
    head = [ln for ln in (letter or "").splitlines() if ln.strip()][:_LETTER_DATE_HEAD_LINES]
    for line in head:
        m = _LETTER_DATE_RE.search(line)
        if m:
            found = f"{m.group(1)} {m.group(2)}"
            return {"found": found, "run_date": run_label, "matches_run_date": found == run_label}
    return {"found": None, "run_date": run_label, "matches_run_date": None}


def compute_call_cost(record: dict[str, Any]) -> float:
    """Per-call USD cost given a telemetry record from logs/llm_calls.jsonl.

    Pure function: takes the record's model + token counts and returns
    USD rounded to 6 decimals. Unknown model returns 0.0 with a logged
    warning so dashboards don't silently undercount.

    Cost = (input * in_rate
          + output * out_rate
          + cache_creation * cache_write_rate
          + cache_read * cache_read_rate) / 1_000_000

    A model in `MODEL_PRICING_TIERS` whose prompt (input + cache writes + cache reads)
    is over its threshold is priced at the tier's rates for every token type.
    """
    model = record.get("model", "")
    pricing = MODEL_PRICING.get(model)
    if pricing is None:
        if model:
            logger.warning("compute_call_cost: unknown model %r — returning 0.0", model)
        return 0.0

    in_tok = record.get("input_tokens") or 0
    out_tok = record.get("output_tokens") or 0
    cache_w = record.get("cache_creation_input_tokens") or 0
    cache_r = record.get("cache_read_input_tokens") or 0

    tier = MODEL_PRICING_TIERS.get(model)
    if tier is not None and in_tok + cache_w + cache_r > tier[0]:
        pricing = tier[1]

    cost = (
        in_tok * pricing["in"]
        + out_tok * pricing["out"]
        + cache_w * pricing["cache_write"]
        + cache_r * pricing["cache_read"]
    ) / 1_000_000.0
    return round(cost, 6)


# --- Candidate runs (item 137) ---------------------------------------------------------------
# An eval run under a prompt override is stamped `prompt_version="candidate:<hash>"`
# (`analyzer.effective_prompt_version`); one under a model override carries `model_overrides` on
# every record. This is the one definition of "not a baseline record": the eval runner's
# regression baseline and the dashboard's baseline views both skip such records. It lives here
# (packaged, deterministic) rather than in `evals/`, which the wheel does not ship.
CANDIDATE_VERSION_PREFIX = "candidate:"


def is_candidate_record(record: Mapping[str, Any]) -> bool:
    """True for an eval record produced under a prompt override or a model override."""
    version = record.get("prompt_version")
    if isinstance(version, str) and version.startswith(CANDIDATE_VERSION_PREFIX):
        return True
    return bool(record.get("model_overrides"))


_URL_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://")


def _normalize_url_scheme(url: str) -> str:
    """Prepend https:// when a user-supplied URL omits a scheme.

    Mirrors scraper._ensure_scheme so validation is tolerant of the same bare
    hosts the fetch layer already accepts (e.g. "linkedin.com/in/you"). Keeps
    an explicit scheme untouched.
    """
    url = url.strip()
    if not url or _URL_SCHEME_RE.match(url):
        return url
    return f"https://{url}"


def validate_config(config: dict[str, Any]) -> list[str]:
    """Validate a user config for required fields and well-formed URLs.

    URLs are normalized (https:// prepended when scheme-less) before the
    scheme/netloc check, so a bare host the fetch layer would accept is not
    rejected here.
    """
    errors = []
    if not config.get("name"):
        errors.append("Missing required field: name")

    for url_field in ("linkedin_url", "website_url"):
        url = config.get(url_field, "")
        if url and not _is_valid_url(url):
            errors.append(f"Invalid URL in {url_field}: {url}")

    for url in config.get("portfolio_urls", []):
        if not _is_valid_url(url):
            errors.append(f"Invalid portfolio URL: {url}")

    return errors


def _is_valid_url(url: str) -> bool:
    """A URL is acceptable if, after scheme-normalization, it has a dotted host.

    The dotted-host requirement keeps genuine non-URLs ("not-a-url") invalid
    while accepting the bare hosts the fetch layer already tolerates
    ("linkedin.com/in/you"). Mirrors the client-side _isPlausibleUrl check.
    """
    parsed = urlparse(_normalize_url_scheme(url))
    return bool(parsed.scheme) and "." in parsed.netloc


def build_context_set(
    jd_text: str,
    parsed_resume: dict[str, Any],
    config: dict[str, Any],
    profile_text: str,
    jd_keywords: dict[str, Any],
    resume_keywords: dict[str, Any],
    keyword_overlap: dict[str, Any],
    ats_warnings: list[str],
    supplemental_resumes: list[dict[str, Any]] | None = None,
    original_resume_path: str = "",
) -> ContextSet:
    """Assemble the optimized context payload for LLM calls.

    P2 Context Hygiene: compact, structured, only what the LLM needs.
    P3 Living Documentation: machine-readable JSON.
    P4 Disposable Blueprint: saved to disk, versioned by timestamp.
    """
    return {
        "timestamp": datetime.now().isoformat(),
        "candidate": {
            "name": config.get("name", ""),
            "email": config.get("email", ""),
            "phone": config.get("phone", ""),
            "linkedin_url": config.get("linkedin_url", ""),
            "website_url": config.get("website_url", ""),
            "skills": config.get("skills", []),
            "certifications": config.get("certifications", []),
            "education_summary": config.get("education_summary", ""),
            "notes": config.get("notes", ""),
            "profile_text": profile_text,
            # Legacy file-based path has no scrape wiring (DB-mode only feature).
            "online_profile_text": "",
        },
        "resume": {
            "format": parsed_resume.get("format", ""),
            "sections": parsed_resume.get("sections", []),
            "text": parsed_resume.get("text", ""),
            "filename": parsed_resume.get("filename", ""),
            "path": original_resume_path,
        },
        "supplemental_resumes": [
            {
                "filename": r.get("filename", ""),
                "text": r.get("text", ""),
                "sections": r.get("sections", []),
            }
            for r in (supplemental_resumes or [])
        ],
        "job_description": jd_text,
        "deterministic_analysis": {
            "jd_keywords": jd_keywords,
            "resume_keywords": resume_keywords,
            "keyword_overlap": keyword_overlap,
            "ats_warnings": ats_warnings,
        },
    }


# `os.replace` is atomic everywhere, but on **Windows** it raises PermissionError
# while any other handle holds the destination open — Python's `open()` does not
# grant FILE_SHARE_DELETE, and (measured) granting it does not lift the block
# either. POSIX has no such constraint, so this retry never fires on Linux, which
# is where CI and the container run. Readers here are request-driven — one read per
# route, around a multi-second LLM call — so a collision is rare and brief, and a
# short bounded backoff clears it. Exhausting it raises, rather than falling back to
# a torn write: a loud 500 beats silent corruption of the pipeline's audit trail.
_REPLACE_ATTEMPTS = 12
_REPLACE_BACKOFF_S = 0.004


def write_context_atomic(path: Path, context: Mapping[str, Any]) -> None:
    """Serialize `context` to `path` as JSON, atomically.

    `Path.write_text` truncates the destination *before* it writes, so a reader
    that opens the file inside that window sees empty or half-written JSON and
    its `json.loads` raises. Compose fires several context-writing routes against
    the same `context_*.json`, so the window is reachable under load: it was the
    root cause of a settled-but-empty positioning draft (a 400 "Context file
    unreadable" that the client then swallowed — see `_fireDraftSummary` in
    `static/app.js`). Writing to a unique temp file and `os.replace`-ing it into
    place is atomic on POSIX and Windows alike, so a concurrent reader always
    sees either the whole old file or the whole new one.

    This closes torn *reads*, and ONLY torn reads. On its own it does not serialize
    read-modify-write cycles — two routes that both read, then both write, are still
    last-writer-wins, and the loser's delta is erased. That is a *different* defect
    (a lost update), it was live and user-visible, and it is closed by
    `context_transaction` below. Every read-modify-write of a context file must go
    through that; calling this directly with a dict you read before a slow call is
    exactly the bug.

    Args:
        path: Destination file. Its parent directory is created if absent.
        context: Any JSON-serializable object (a `ContextSet` or a plain dict).

    Raises:
        PermissionError: Windows only, and only under sustained concurrent reads
            of `path` — see `_REPLACE_ATTEMPTS`. Raised rather than silently
            falling back to a torn write.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    # Unique per writer: two concurrent writers must not share a temp path, or
    # one could `os.replace` the other's half-written file into place.
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        tmp.write_text(json.dumps(context, indent=2), encoding="utf-8")
        for attempt in range(_REPLACE_ATTEMPTS):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if attempt == _REPLACE_ATTEMPTS - 1:
                    raise
                time.sleep(_REPLACE_BACKOFF_S * (attempt + 1))
    finally:
        # No-op after a successful replace (the temp name no longer exists);
        # on a failed write it keeps the output dir free of debris.
        tmp.unlink(missing_ok=True)


# One lock per context file, created on demand. A Lock is a few dozen bytes and the
# key set is bounded by the number of context files a single process ever touches, so
# this is left unbounded deliberately — an eviction policy would have to prove no lock
# is held at eviction time, which costs more than it saves.
_context_locks: dict[Path, threading.Lock] = {}
_context_locks_guard = threading.Lock()


def _context_lock(path: Path) -> threading.Lock:
    """Return the process-wide lock for `path`, creating it on first use.

    Keyed on the RESOLVED path: two spellings of the same file (a relative and an
    absolute form, say) must contend on the same lock or the serialization is a
    fiction.
    """
    key = path.resolve()
    with _context_locks_guard:
        lock = _context_locks.get(key)
        if lock is None:
            lock = threading.Lock()
            _context_locks[key] = lock
        return lock


@contextmanager
def context_transaction(path: Path) -> Iterator[dict[str, Any]]:
    """Read-modify-write a context file atomically AND without lost updates.

    Originally twelve routes in `blueprints/applications.py` shared one shape: read
    the whole `context_*.json`, spend seconds in an LLM call, then write the whole
    dict back. Any route that writes inside that window has its delta silently
    erased by the other's stale write-back. That is a **lost update**, and it was
    live: a user's drafted positioning summary could vanish permanently after being
    persisted.

    Observed, reproduced, and pinned by
    `tests/test_draft_summary.py::TestConcurrentContextWriters`; the full evidence
    record is `docs/dev/diagnosis/compose-summary-draft-settle-hole.md` (O-2, O-4,
    O-7). `write_context_atomic` does NOT close this — atomic writes stop torn
    *reads* and do nothing whatsoever about lost *updates*.

    Five more sites in `blueprints/analysis.py` and `blueprints/generation.py`
    shared the identical unprotected shape, unaudited by the original fix (it scoped
    itself to `applications.py` only) — found via a repo-wide sweep, dynamically
    reproduced, and converted in `fix/context-write-lost-update-gap`. Full record:
    `docs/dev/diagnosis/context-write-lost-update-gap.md`. All 17 sites now route
    through this function; `grep -rn "with context_transaction("` is the way to
    confirm the current count rather than trusting either dossier's number, which
    will drift the next time a new context-writing route is added.

    This closes it by re-reading the file **fresh inside the lock** and discarding
    the caller's optimistic pre-call copy. Usage:

        result = slow_llm_call(ctx)          # LLM stays OUTSIDE the lock
        with context_transaction(cp) as ctx: # fresh read, serialized
            ctx["llm_recommendations"] = by_exp   # apply ONLY your own delta

    **The contract is that you apply only your own delta to the yielded dict.**
    Carrying a sub-dict you derived from the stale pre-call read back into this
    block (`ctx["composition_overrides"] = overrides_i_built_earlier`) re-creates
    the very bug inside the fix — re-derive it from the yielded dict instead.

    Two properties fall out for free:

    - The **LLM call stays outside the lock** (callers make it before entering), so
      no request ever waits on another's LLM latency. Only the delta application is
      serialized, and that is microseconds.
    - The transient staging keys (`jd_text`, `career_facts`, `summary_items`, …) are
      not present on a fresh read, so the defensive `ctx.pop(transient)` at each
      write site — and the whole "don't leak staging keys into the iteration chain"
      hazard — disappears structurally rather than by vigilance.

    The server **is threaded**, so this lock is load-bearing today. `app.py`'s
    `app.run(...)` names `threaded=True`, which is also what Flask's `Flask.run()` does
    by default, `options.setdefault("threaded", True)` (Flask 3.0.0 through the installed 3.1.3),
    and the Dockerfile's `CMD ["sartor", "--host", "0.0.0.0"]` reaches the same call via
    the console script. Observed, not inferred:
    `tests/test_production_server_concurrency.py` answers a full request while another
    connection is half-sent, against `python app.py` itself. (An earlier version of this
    docstring said the server is single-threaded because Werkzeug's `run_simple`
    defaults to `threaded=False`; that was a grep for the kwarg, never a request to a
    running server. Record: `docs/dev/diagnosis/threaded-server-claim.md`.)

    Two requests that share a `context_*.json` can therefore run at the same time, which
    is what this lock serializes. If the deployment ever becomes multi-*process* (not
    just multi-threaded) this must become a file lock — that is the moment to revisit,
    not before.

    Args:
        path: The context file. Must already exist — this is a read-modify-write, not
            a create. Callers validate existence (and `_within` containment) on their
            optimistic read, before the slow call.

    Yields:
        The freshly-read context dict. Mutate it in place; it is written on clean exit.

    Raises:
        json.JSONDecodeError, OSError: if the fresh in-lock re-read fails. Not caught:
            writes are atomic, so a torn read is no longer reachable, and a file that
            became unreadable between the caller's optimistic read and this one is a
            genuine anomaly. A loud 500 beats silently dropping the user's delta.
        Exception: anything the caller's block raises propagates, and **the write is
            skipped entirely** — a failed delta must not half-land.
    """
    with _context_lock(path):
        fresh: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        yield fresh
        # Reached only on a clean exit from the caller's block — an exception
        # propagates past this line and the file is left exactly as it was.
        write_context_atomic(path, fresh)


def save_context_set(context_set: ContextSet, username: str, base_dir: str = "output") -> str:
    """Save context set to disk as timestamped JSON. P4 Disposable Blueprint."""
    out_dir = Path(base_dir) / username
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = out_dir / f"context_{ts}.json"
    write_context_atomic(path, context_set)
    return str(path)


def frozen_composition_doc(context_set: Mapping[str, Any]) -> dict[str, Any] | None:
    """Return the frozen ``approved_composition`` doc a context will ASSEMBLE from, else None.

    **The single definition of "this context is frozen."** Generation-experience
    re-architecture Phase 4 made this the deterministic-assemble gate; it lives here,
    in the module that owns the ``ContextSet`` contract, because more than one seam
    has to ask the question and they must not answer it differently:

    - ``blueprints/generation.py::_frozen_composition`` — decides whether
      ``/api/generate`` assembles deterministically or falls through to the legacy
      full-LLM ``generate()``.
    - ``blueprints/applications.py::_pre_generate_hydration`` (``has_frozen_composition``)
      and the ``/composition`` freeze response's ``frozen`` field — together decide
      whether the Step-5 wizard rail OPENS (``_wizardReachable`` in static/app.js).

    Neither of those seams could host it. ``blueprints/applications.py`` cannot import
    ``blueprints/generation.py``: ``generation`` imports ``blueprints.templates``, which
    imports ``blueprints.applications``, so the reverse edge would close an import cycle.
    ``hardening`` imports no blueprint at all and both already import it, so it is the
    only shared home that costs nothing structurally.

    Those two were separate implementations of "frozen" for one sprint and disagreed:
    the client's asked only "is there an ``approved_composition`` dict?", so a freeze
    that produced a CONTENTLESS document (or a context whose analyze-time
    ``career_corpus`` snapshot is empty) opened the rail onto Step-5 copy claiming
    "Assembled instantly … no AI variation" over a run the server then handed to the
    LLM. Adding a second copy of this predicate is how that recurs — call this.

    Present ONLY when all three hold:

    1. the context is corpus-mode (``career_corpus`` non-empty) — a legacy file-based
       context, or a candidate with zero ACTIVE roles at analyze time, has none;
    2. ``approved_composition`` is a dict — Compose's Save-and-continue (freeze) wrote
       one; the debounced autosave never does;
    3. that document has CONTENT — any of ``work`` / ``basics.summary`` / ``skills``.

    Otherwise None, and the caller falls through to the UNCHANGED ``generate()`` LLM
    path, so legacy + ``--suite synthetic`` stay byte-identical.

    Deterministic and allocation-free: at most six ``dict.get`` lookups on an
    already-loaded dict, short-circuiting on the first miss, and the document is
    returned BY REFERENCE — no copy, no traversal of ``work``/``skills`` beyond a
    truthiness test. Cheap enough to call on every resume-state build and on every
    composition save, which is why the fix is "call this from all three seams" rather
    than "cache the answer somewhere".

    Args:
        context_set: A loaded context dict (a ``ContextSet`` or the plain ``json.loads``
            of a ``context_*.json`` — both are read by key only).
    """
    if not context_set.get("career_corpus"):
        return None
    doc = context_set.get("approved_composition")
    if not isinstance(doc, dict):
        return None
    basics = doc.get("basics")
    summary = basics.get("summary") if isinstance(basics, dict) else None
    has_content = bool(doc.get("work") or summary or doc.get("skills"))
    return doc if has_content else None


def composition_lock_reason(context_set: Mapping[str, Any]) -> str | None:
    """Return why ``frozen_composition_doc`` answers None, or None when it does not.

    Item 68. The wizard's Step 5 is locked for two causes with different ways out, and
    the page cannot tell them apart from a yes/no answer:

    - ``"empty_corpus"``: the analysis ran with no active role, so nothing saved in
      Compose can unlock Step 5. The way out is the Career corpus tab and a new analysis.
      This one wins when both hold, because it has to be fixed first.
    - ``"not_approved"``: nothing usable has been approved in Compose yet.

    A STALE composition is frozen, so it gives no reason here; ``composition_is_stale``
    reports it.
    """
    if frozen_composition_doc(context_set) is not None:
        return None
    return "not_approved" if context_set.get("career_corpus") else "empty_corpus"


#: The context keys a freeze depends on: the four top-level keys
#: ``corpus_to_json_resume.build_json_resume_from_corpus`` reads (observed in
#: docs/dev/diagnosis/frozen-composition-staleness.md O6; kept equal to the builder's
#: read set by tests/test_composition_staleness.py), plus ``compose_corpus_edits``,
#: which stands in for the corpus rows Compose edited. Everything else the builder
#: uses comes from the DB, and a DB change made outside Compose must not stale an
#: approved application (owner decision, 2026-10-10).
COMPOSITION_INPUT_KEYS: tuple[str, ...] = (
    "composition_overrides",
    "llm_recommendations",
    "llm_skill_recommendations",
    "llm_summary_recommendation",
    "compose_corpus_edits",
)


def composition_inputs_digest(context_set: Mapping[str, Any]) -> str:
    """Return a sha256 of the context's ``COMPOSITION_INPUT_KEYS`` values.

    The JSON round-trip normalizes int dict keys to strings first, so the digest of a
    dict loaded from disk equals the digest of the in-memory dict it was written from.
    A few KB of JSON and one hash: cheap enough to compute on every read that asks.
    """
    payload = json.loads(json.dumps({k: context_set.get(k) for k in COMPOSITION_INPUT_KEYS}))
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def composition_is_stale(context_set: Mapping[str, Any]) -> bool:
    """True when a frozen composition no longer matches what Compose would approve now.

    fix/frozen-composition-staleness (items 106/66/132). A freeze stamps
    ``meta.sartor.inputs_digest``; any later change to ``COMPOSITION_INPUT_KEYS`` made
    by this application's Compose (an autosave, a gap-fill decision, a touch after a
    corpus edit) makes the current digest differ. Derived on read rather than stored
    as a flag, so no list of writer routes has to be kept in step with it, and undoing
    a context-level edit makes the snapshot fresh again.

    False whenever ``frozen_composition_doc`` is None: there is nothing approved to be
    stale. A snapshot frozen before the digest existed is stale only once Compose has
    made a corpus edit (``compose_corpus_edits``); its context-level edits are not
    detectable until it is frozen again (a declared limit).
    """
    doc = frozen_composition_doc(context_set)
    if doc is None:
        return False
    meta = doc.get("meta")
    sartor = meta.get("sartor") if isinstance(meta, dict) else None
    stamped = sartor.get("inputs_digest") if isinstance(sartor, dict) else None
    if not isinstance(stamped, str):
        return bool(context_set.get("compose_corpus_edits"))
    return stamped != composition_inputs_digest(context_set)


def summarize_recent_edits(context_set: ContextSet) -> str:
    """Compact text summary of what the candidate edited since last generation.

    Used by both /api/iterate-clarify (live route) and the eval runner
    (simulated iteration). Output is a short unified diff per document,
    capped to keep prompt tokens predictable. Returns "" when no edits exist.
    """
    parts: list[str] = []
    for label, before_key, after_key in (
        ("resume", "last_generated_resume", "edited_resume_text"),
        ("cover_letter", "last_generated_cover_letter", "edited_cover_letter_text"),
    ):
        # Values come from JSON-loaded TypedDict fields whose value type mypy
        # widens to object — coerce to str via fallback before .strip().
        before_raw = context_set.get(before_key) or ""
        after_raw = context_set.get(after_key) or ""
        before = str(before_raw).strip()
        after = str(after_raw).strip()
        if not after or before == after:
            continue
        diff = list(
            difflib.unified_diff(
                before.splitlines(),
                after.splitlines(),
                fromfile=f"prior_{label}",
                tofile=f"edited_{label}",
                lineterm="",
                n=2,
            )
        )
        if not diff:
            continue
        # Cap at first ~60 diff lines — covers most bullet-level edits without
        # blowing prompt tokens for users who rewrote whole sections.
        snippet = "\n".join(diff[:60])
        if len(diff) > 60:
            snippet += f"\n... [{len(diff) - 60} more diff lines truncated]"
        parts.append(f"## {label} edits\n{snippet}")
    return "\n\n".join(parts)


def assemble_source_union(context_set: ContextSet) -> list[str]:
    """Assemble the dynamic ground-truth source union for grounding checks.

    Mirrors exactly what generate() treats as legitimate source material when
    its grounding check widens (AGENTS.md "LLM prompts"): the original primary
    résumé, every supplemental résumé, the candidate's clarification answers
    for THIS application, and — D5 (feat/clarifications-to-corpus) — confirmed
    clarification answers reused from the candidate's OTHER applications
    (`context_set["prior_clarifications"]`). The latter is exactly what Compose
    drafting (draft_positioning_summary / draft_gap_fill_bullets /
    suggest_skills) is shown as grounding material once it starts citing prior
    clarifications, so the metric must see the same union the prompt does or
    it over-reports legitimately-reused facts as fabrication. Returned as a
    list of raw text blocks (empty entries skipped).

    A3 (feat/role-summary-drafting) adds a FIFTH source for the same reason:
    the candidate's own per-role intro variants
    (`context_set["experience_summary_items"]`). These are real, candidate-owned
    corpus text, but they are NOT part of the synthesized `resume.text` in
    corpus mode (`db.build_context._synthesize_resume_markdown` emits titles,
    bullets, skills, education and certifications — never intro variants), so
    without this a role intro the candidate already wrote, or a
    `draft_experience_summaries` reframing of one, scores as fabricated.
    Widened here because `draft_experience_summaries` is shown these variants
    as grounding material, and the prompt-side and metric-side source sets must
    not diverge. Absent on legacy file-based contexts -> the union is unchanged
    and `--suite synthetic` stays byte-identical.

    This is the single source-union definition, shared by
    compute_iteration_signals (the iteration clarifier) and the eval-time L0
    fabricated-specifics check, so the two can never score against divergent
    source sets. Recompute per iteration — the union grows as the candidate
    answers clarifications. A metric scored against only the original primary
    over-reports, flagging legitimately-clarified facts as fabrication.
    """
    source_texts: list[str] = []
    # The defensive `or {}` fallback is dead under the ContextSet TypedDict
    # (which types "resume" as always-present/truthy), but persisted context
    # JSON can be partial or null at runtime, so the fallback is deliberately
    # retained.
    primary_text = (context_set.get("resume", {}) or {}).get("text", "")  # type: ignore[unreachable]
    if primary_text:
        source_texts.append(primary_text)
    for s in context_set.get("supplemental_resumes", []) or []:
        if s.get("text"):
            source_texts.append(s["text"])
    for ans in (context_set.get("clarifications") or {}).values():
        if ans:
            source_texts.append(ans)
    for prior in context_set.get("prior_clarifications") or []:
        prior_ans = prior.get("answer") if isinstance(prior, dict) else None
        if prior_ans:
            source_texts.append(str(prior_ans))
    # A3: per-role intro variants. One pass over an already-materialized list —
    # no re-scan, no DB access (this module is deterministic, C-6).
    for group in context_set.get("experience_summary_items") or []:
        if not isinstance(group, dict):
            continue
        for variant in group.get("items") or []:
            if not isinstance(variant, dict):
                continue
            variant_text = str(variant.get("text") or "").strip()
            if variant_text:
                source_texts.append(variant_text)
    return source_texts


def compute_iteration_signals(
    context_set: ContextSet,
    current_resume_text: str,
) -> dict[str, Any]:
    """Compute the four deterministic signal sources for the iteration clarifier.

    Each signal is independently informative — the LLM uses them to target
    questions at concrete weaknesses rather than guessing. Names match the
    metric functions above so the dashboard can correlate iteration-time
    signals with the post-generation metrics that ride along on every
    eval result.
    """
    # The defensive `or {}` chain is dead under the ContextSet TypedDict (which
    # types this access as always-truthy), but persisted context JSON can be
    # partial or null at runtime, so the fallback is deliberately retained.
    overlap = (context_set.get("deterministic_analysis", {}) or {}).get("keyword_overlap", {}) or {}  # type: ignore[unreachable]
    jd_kw_set = set(overlap.get("matched", [])) | set(overlap.get("missing_from_resume", []))

    # Recompute keyword coverage against the CURRENT draft. The analyzer's
    # original overlap was vs the original primary; the diff (original missing
    # minus current missing) tells the LLM whether a recent revision actually
    # closed any keyword gaps.
    current_kw = extract_keywords(current_resume_text or "")
    current_kw_set = set(current_kw.get("keywords", {}).keys())
    still_missing = sorted(set(overlap.get("missing_from_resume", [])) - current_kw_set)

    # Sources for grounding overlap mirror what generate() considers ground
    # truth: original primary, supplementals, clarification answers.
    source_texts = assemble_source_union(context_set)

    return {
        "verb_diversity": compute_verb_diversity(current_resume_text),
        "specificity_density": compute_specificity_density(current_resume_text),
        "grounding_overlap": compute_grounding_overlap(current_resume_text, source_texts),
        "keyword_coverage": {
            "jd_total": len(jd_kw_set),
            "still_missing_from_current_draft": still_missing[:20],
            "still_missing_count": len(still_missing),
        },
    }


def resolve_cover_letter_after_generate(
    parent_context: ContextSet,
    generated_letter: str,
    *,
    carry_edits: bool = False,
) -> tuple[str, str]:
    """Return ``(last_generated_cover_letter, edited_cover_letter_text)`` for a child context.

    fix/regenerate-keeps-cover-letter (item 162). The client never asks a generate for a
    cover letter (``generate_cover_letter`` defaults False), so a résumé regenerate after a
    detached ``/api/generate-cover-letter`` produced none. It must not blank the stored one
    (the route's own promise: refinements "preserve the cover letter"), nor drop a typed
    letter edit that generate never read.

    - A generate that produced a letter replaces the stored one. It also consumes the typed
      letter edit (the edit was the draft it evolved), except under ``carry_edits``, where
      the frozen path keeps both edits as it always has.
    - A generate that produced none leaves the parent's letter and the typed edit alone.

    Pure and I/O-free: ``save_iteration_context`` applies it to the child file and both
    generate routes read it for the response, so the two cannot disagree. An absent value
    is ``""``.
    """
    parent_letter = str(parent_context.get("last_generated_cover_letter") or "")
    parent_edit = str(parent_context.get("edited_cover_letter_text") or "")
    if generated_letter:
        return generated_letter, parent_edit if carry_edits else ""
    return parent_letter, parent_edit


def save_iteration_context(
    parent_context: ContextSet,
    parent_path: str,
    last_generated_resume: str,
    last_generated_cover_letter: str,
    username: str,
    base_dir: str = "output",
    action: str = "generate",
    summary: str = "",
    carry_edits: bool = False,
) -> str:
    """Persist a new iteration context derived from a parent context.

    Used by /api/generate to record each iteration as its own immutable file
    rather than mutating the prior one. The chain of `parent_context_path`
    pointers is the audit trail; the dashboard can walk it to render iteration
    progression.

    Behavior:
      - Deep-copies parent_context (avoid aliasing surprises if the caller
        keeps reading from it after this call returns).
      - Increments `iteration` by 1 (parent default 0 → child 1).
      - Sets `parent_context_path` to parent_path.
      - Sets `last_generated_resume` to the freshly generated text (used by the
        frontend to diff against the live preview for edit detection on the NEXT
        iteration). `last_generated_cover_letter` follows the same rule only when
        the generate produced a letter; otherwise the parent's letter is kept
        (`resolve_cover_letter_after_generate`, item 162).
      - Sets `last_generated_json_resume` to the deterministic
        `md_to_json_resume()` of `last_generated_resume` (WYSIWYG Option 1) so
        the preview route can render the exact future download. No LLM call.
      - Clears `edited_resume_text` — it was consumed by generate() to build the
        prompt; carrying it forward would cause double-application on the next
        iteration. `edited_cover_letter_text` is cleared only by a generate that
        produced a letter (the one that read it); a résumé-only generate leaves
        it (item 162, owner decisions D2 and D4).
      - Unless `carry_edits` (fix/frozen-composition-staleness, owner decision 4):
        the frozen path consumes no edits, so when it re-assembles the SAME résumé
        the edits were typed over, the caller keeps them — `edited_*_text` and the
        parent's `last_generated_json_resume` (the edit's render, written by
        /api/save-edits) ride into the child, and the preview keeps showing them.
      - Appends an IterationNote so dashboards can reconstruct the path.
      - Writes to `context_{ts}_iter{N}.json` to keep the iteration count
        visible at the filename level. Pre-iteration files (`context_{ts}.json`,
        no iter suffix) remain on disk untouched.
    """
    child: ContextSet = json.loads(json.dumps(parent_context))  # deep copy via JSON round-trip
    child["iteration"] = int(parent_context.get("iteration", 0)) + 1
    child["parent_context_path"] = parent_path
    child["last_generated_resume"] = last_generated_resume
    letter, typed_letter_edit = resolve_cover_letter_after_generate(
        parent_context, last_generated_cover_letter, carry_edits=carry_edits
    )
    child["last_generated_cover_letter"] = letter
    # WYSIWYG Option 1: cache the deterministic JSON Resume of the markdown the
    # LLM just wrote so the preview route can serve the exact future download.
    # Derived from last_generated_resume above (no LLM, no drift); empty
    # markdown yields an empty skeleton, which the preview treats as "fall back
    # to the corpus-direct render".
    child["last_generated_json_resume"] = md_to_json_resume(last_generated_resume)
    if carry_edits:
        edited_json = parent_context.get("last_generated_json_resume")
        if parent_context.get("edited_resume_text") and isinstance(edited_json, dict):
            child["last_generated_json_resume"] = json.loads(json.dumps(edited_json))
    else:
        # Consume the résumé edit — it fed the prompt that produced this generation;
        # it must not re-apply on the next iteration's generate() call.
        child.pop("edited_resume_text", None)
    # The letter edit is consumed only by a generate that produced a letter (it was
    # that generate's draft); a résumé-only one never read it, so it stays.
    if typed_letter_edit:
        child["edited_cover_letter_text"] = typed_letter_edit
    else:
        child.pop("edited_cover_letter_text", None)

    notes: list[IterationNote] = list(child.get("iteration_notes") or [])
    notes.append(
        {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "summary": summary or f"iteration {child['iteration']}",
        }
    )
    child["iteration_notes"] = notes

    out_dir = Path(base_dir) / username
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = out_dir / f"context_{ts}_iter{child['iteration']}.json"
    write_context_atomic(path, child)
    return str(path)
