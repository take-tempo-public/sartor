"""LLM pipeline — the fuzzy brain. P6 Specialized Review, P9 Token Economy.

Two API calls per run:
  Call 1: Analysis & Strategy (JD analysis, ideal resume, comparison, suggestions)
  Call 2: Generation (tailored resume + cover letter, proofread)

Uses specialist hiring-manager persona with domain vocabulary (P6).
Single agent + deterministic tools = Level 1 architecture (P9).
"""

import errno
import hashlib
import json
import logging
import math
import os
import re
import sys
import time
from collections.abc import Callable, Generator, Iterator, Mapping
from contextlib import closing, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import date, datetime, timezone
from functools import cache
from typing import Any, Literal, cast, get_args

import anthropic
from pydantic import BaseModel, ConfigDict, ValidationError, ValidationInfo, model_validator

import call_identity
import demo_fixtures
import sartor_home
from demo_fixtures import is_demo_mode as _demo_mode_active
from hardening import (
    CANDIDATE_VERSION_PREFIX,
    MODEL_PRICING,
    ContextSet,
    CorpusExperience,
    HandleSet,
    assemble_source_union,
    corpus_handles,
    find_leaked_handles_in,
    handles_from_markup,
    merge_handles,
    source_handle_tokens,
    strip_prose_handles,
)
from recall.models import Context, Unit

logger = logging.getLogger(__name__)


class LLMResponseError(Exception):
    """Raised when an LLM response fails JSON parsing or required-key validation after the retry budget is exhausted.

    Carries the raw response and the validation error so callers can surface
    both to logs and to the user.
    """

    def __init__(self, raw: str, validation_error: str) -> None:
        """Store the raw LLM response and the validation error for callers to surface."""
        self.raw = raw
        self.validation_error = validation_error
        super().__init__(f"LLM response failed validation: {validation_error}")


class LLMConfigurationError(LLMResponseError):
    """Raised when no Anthropic credential resolves, so no call can be attempted.

    **Why it subclasses `LLMResponseError` — this is deliberate, not sloppy
    taxonomy.** Every LLM route in `blueprints/` pairs exactly two handlers
    (`anthropic.APIConnectionError` + `LLMResponseError`); a keyless client
    matched neither, because the Anthropic SDK refuses a credential-less request
    with a bare **`TypeError`** raised at request-build time inside
    `anthropic/_client.py::_validate_headers` — before any network I/O, so
    `APIConnectionError` never fires. That `TypeError` escaped to Flask as an
    unhandled **500** (observed: PR #117's required check, 3/3 in CI, from
    `POST /api/applications/<id>/draft-summary`). Inheriting from
    `LLMResponseError` gives all 19 `except LLMResponseError` sites across five
    blueprint modules a coherent, cause-naming failure **without editing any of
    them** — the alternative, a standalone class, would have left every one of
    them 500-ing, which is the defect itself.

    Known limit (C-0): the resulting HTTP status stays 502 and those sites' copy
    still says "malformed". The cause travels verbatim in `validation_error`,
    which every one of them already puts in the response `detail` and in its own
    `logger.error` line. Correcting status + copy means 19 edits and is deferred
    (`docs/dev/blast-radius/prior-apps-pipeline.md`, second surface, Deferred #4).
    """

    def __init__(self, detail: str) -> None:
        """Store the credential cause in the `validation_error` slot callers already read."""
        super().__init__(raw="", validation_error=detail)

    def __str__(self) -> str:
        """Report the configuration cause without `LLMResponseError`'s validation framing."""
        return f"Anthropic client is not configured: {self.validation_error}"


# Substring of the Anthropic SDK's own credential-refusal message
# (`anthropic/_client.py::_validate_headers`, verified against anthropic==0.88.0).
# Used ONLY to re-label that one exception — see `_call_llm_streaming`.
_SDK_NO_AUTH_MARKER = "Could not resolve authentication method"

# Human-facing remediation, kept in one place so the route `detail`, the server
# log, and the test assertion all read the same string.
_NO_CREDENTIAL_DETAIL = (
    "the Anthropic client resolved no credential (neither `api_key` nor "
    "`auth_token` is set). Set ANTHROPIC_API_KEY, or create a `.api_key` file "
    "in your Sartor data folder (the repo folder for a source install); "
    "`sartor --setup` will write it for you."
)


def _assert_client_has_credential(client: anthropic.Anthropic, call_kind: str) -> None:
    """Refuse the call up front when the client is KNOWN to carry no credential.

    The SDK itself only refuses at request-build time and does it with a bare
    `TypeError`, which no caller in this codebase catches (see
    `LLMConfigurationError`). Checking here — the single `client.messages` call
    site — converts a server crash into a deliberate, catchable domain error at
    all 19 handler sites at once.

    Deliberately NOT a blanket `except TypeError` around the SDK call: that
    would swallow genuine programming errors (a wrong argument, a `None` where a
    dict is expected) and turn real bugs into polite messages.

    **Positive determination only.** The check refuses when both credential
    slots are PRESENT AND FALSY (`anthropic.Anthropic(api_key="")` — exactly
    what `web_infra.clients._get_client()` builds with no key on the box).
    An object exposing neither slot is passed straight through untouched, which
    is not a nicety — it is what keeps two existing behaviors intact:

    - `MagicMock(spec=anthropic.Anthropic)` (nine tests in
      `tests/test_extract_experiences.py`, plus `test_analyzer_model_selection`)
      exposes no `api_key` at all, because the SDK declares it as an
      instance attribute, so it is absent from `dir(anthropic.Anthropic)` and a
      spec'd mock refuses it. A naive `getattr(..., None)` check would have
      failed every one of those tests.
    - `tests/ux/stubs.py::install_llm_stubs` patches `_get_client` to return
      `None`. Passing that through means an UNSTUBBED analyzer call still fails
      with the same loud `AttributeError` it always did, instead of being
      relabeled as a configuration problem — the missing-stub signal keeps its
      original shape.

    Known limit (C-0): a credential resolved through neither slot (an
    `AnthropicBedrock` / `AnthropicVertex` client) is not inspectable here.
    Not reachable today — `_get_client()` constructs `anthropic.Anthropic(
    api_key=...)` and nothing else — and the message-matched `TypeError`
    backstop in `_call_llm_streaming` covers whatever this cannot see.
    """
    unset = object()
    api_key = getattr(client, "api_key", unset)
    auth_token = getattr(client, "auth_token", unset)
    if api_key is unset and auth_token is unset:
        return  # not an inspectable SDK client — leave its own failure mode alone
    if api_key is not unset and api_key:
        return
    if auth_token is not unset and auth_token:
        return
    raise LLMConfigurationError(f"call={call_kind} could not be sent — {_NO_CREDENTIAL_DETAIL}")


# Required keys per call. _parse_or_retry uses these to detect shape drift
# (e.g. the model returns valid JSON but omits a section) and trigger a retry.
# Keep in sync with the JSON spec in analyze()/generate() prompts.
ANALYZE_REQUIRED_KEYS = frozenset(
    {
        "essential_skills",
        "preferred_skills",
        "industry_keywords",
        "hidden_qualities",
        "professional_vocabulary",
        "comparison",
        "suggestions",
        "keyword_placement",
        "overall_strategy",
    }
)
# Two-pass analyze (r1/analyze-split-retry): analyze() splits into a Haiku
# extraction pass + a Sonnet synthesis pass whose outputs merge back into the
# ANALYZE_REQUIRED_KEYS shape. These frozensets document each pass's slice; the
# Pydantic models below (AnalyzeExtractionResponse / AnalyzeSynthesisResponse)
# are the parse-time enforcement. ats_improvements + ideal_resume_profile were
# dropped here — unconsumed (verified across app.js / app.py / clarify /
# generate / eval rubrics; they were produced but never read back).
ANALYZE_EXTRACTION_REQUIRED_KEYS = frozenset(
    {
        "essential_skills",
        "preferred_skills",
        "industry_keywords",
        "hidden_qualities",
        "professional_vocabulary",
        "keyword_placement",
    }
)
ANALYZE_SYNTHESIS_REQUIRED_KEYS = frozenset(
    {
        "comparison",
        "suggestions",
        "overall_strategy",
    }
)

GENERATE_REQUIRED_KEYS = frozenset(
    {
        "resume_content",
        "cover_letter_content",
        "changes_made",
        "proofread_notes",
    }
)
# Phase β.5 — résumé-only variant. /api/generate defaults here so the
# common path doesn't pay for cover-letter tokens; /api/generate-cover-letter
# produces the cover letter on demand against the finalized résumé.
GENERATE_NO_CL_REQUIRED_KEYS = frozenset(
    {
        "resume_content",
        "changes_made",
        "proofread_notes",
    }
)

CLARIFY_REQUIRED_KEYS = frozenset({"questions", "reasoning"})

# Workstream H: recommend_bullets() output. `recommendations` is a list of
# {experience_id, bullet_ids, rationale}; bullet_ids are 3-7 ids from the
# corpus, rationale is one sentence. The route persists this on the context
# so the Compose UI can render the curated set as the default view.
RECOMMEND_REQUIRED_KEYS = frozenset({"recommendations"})
# β.6b — Output shape for recommend_summaries: a single pick (or null
# when the candidate has no active SummaryItem variants) plus optional
# alternates. Mirrors recommend_bullets's "recommendations" array shape
# but specialized — there is only one positioning summary per résumé,
# so the top-level shape is a recommendation, not a list.
RECOMMEND_SUMMARIES_REQUIRED_KEYS = frozenset({"recommendation"})

# Generate output keys when the input contains <career_corpus> (Phase B.2+).
# Selected_bullets is required so B.3 can write application_bullet audit rows
# from the LLM's selections. proposed_new_bullets and proposed_experience_titles
# are always present in the response but may be empty arrays when the LLM has
# no proposals to make.
GENERATE_CORPUS_REQUIRED_KEYS = GENERATE_REQUIRED_KEYS | frozenset(
    {
        "selected_bullets",
        "proposed_new_bullets",
        "proposed_experience_titles",
    }
)
# Phase β.5 — corpus-mode résumé-only variant.
GENERATE_CORPUS_NO_CL_REQUIRED_KEYS = GENERATE_NO_CL_REQUIRED_KEYS | frozenset(
    {
        "selected_bullets",
        "proposed_new_bullets",
        "proposed_experience_titles",
    }
)

# ---------------------------------------------------------------------------
# Pydantic response models — validate _parse_or_retry output shape.
# extra="allow" lets the LLM include undocumented keys without error; only
# the declared fields are required. All fields typed Any because we validate
# presence only — deep structure validation is out of scope for this layer.
# ---------------------------------------------------------------------------


class HandleLeakError(ValueError):
    """A response put an internal id handle (``b173``) in prose; the message is written for the user and the retry.

    ``leaks`` is the full ``(path, handle)`` list (the message names only the first few), so the
    parser can tell a leak in a field that ships from one in a field that does not. ``guard`` is the
    name the call log records for this rejection (item 203), so it never has to be read out of the message.
    """

    guard = "handle_leak"

    def __init__(self, message: str, leaks: list[tuple[str, str]]) -> None:
        """Store the readable message and every ``(path, handle)`` found."""
        super().__init__(message)
        self.leaks = leaks


class _LLMResponse(BaseModel):
    """Permissive base model for raw LLM JSON responses (extra keys allowed before typed coercion)."""

    model_config = ConfigDict(extra="allow")

    @model_validator(mode="after")
    def reject_handle_leaks(self, info: ValidationInfo) -> "_LLMResponse":
        """Reject prose that names an id handle the prompt shipped (item 140).

        Inert unless the caller passes ``validation_context["handle_guard"]``, built by
        ``_handle_guard`` from the handles that call's prompt actually shipped. Id fields
        (``id``, ``*_id``, ``*_ids``, ``*ids_in_order``) are legal and skipped. A failure
        makes ``_parse_or_retry`` re-ask once; a second failure raises ``LLMResponseError``.
        """
        guard = (info.context or {}).get("handle_guard")
        if not guard:
            return self
        leaks = find_leaked_handles_in(self.model_dump(), guard["handles"], guard["source_tokens"])
        if leaks:
            names = ", ".join(dict.fromkeys(handle for _, handle in leaks[:5]))
            raise HandleLeakError(
                f"Prose contains internal id handle(s) {names} (first at {leaks[0][0]}). "
                "Ids belong only in id fields; name the company, role, or quote the text instead.",
                leaks,
            )
        return self


# The generate() response fields whose text goes to a third party. A handle there is the user-harm
# case behind item 140 (a letter sent with "at b180"), so it keeps the hard error.
_SHIPPED_FIELDS = ("resume_content", "cover_letter_content")


def _leak_errors(exc: Exception) -> list[HandleLeakError]:
    """The ``HandleLeakError``s inside ``exc``, but only when EVERY validation error is one; else ``[]``."""
    if not isinstance(exc, ValidationError):
        return []
    errors = exc.errors()
    found = [
        err
        for err in ((e.get("ctx") or {}).get("error") for e in errors)
        if isinstance(err, HandleLeakError)
    ]
    return found if errors and len(found) == len(errors) else []


def _accept_soft_leaks(exc: Exception, validation_context: dict[str, Any] | None) -> bool:
    """True when the retry budget is spent but every leak is in a field that does not ship (item 140).

    ``hard_fields`` on the guard names the top-level response fields whose text goes to a third party
    (the résumé and cover-letter bodies). A leak there keeps the hard error. A leak anywhere else
    (analysis hints, rationales, notes) was retried once and is then accepted with a warning: a
    cosmetic id in a hint is not worth failing the whole call. Anything that is not purely a leak
    (bad JSON, a missing key) is never accepted here.
    """
    guard = (validation_context or {}).get("handle_guard")
    leak_errors = _leak_errors(exc)
    if not guard or not leak_errors:
        return False
    hard = set(guard.get("hard_fields", ()))
    return not any(
        path.split(".")[0].split("[")[0] in hard for err in leak_errors for path, _ in err.leaks
    )


def _retry_reason(exc: Exception) -> str:
    """The text shown to the user and fed to the retry: our own leak message alone, else pydantic's full text.

    pydantic wraps a validator's message in ``N validation error(s) for X ... input_value=...``,
    which the UI renders verbatim (``static/app.js`` retry handlers) and which would put the
    whole rejected response back into the retry prompt. Only a failure made up entirely of
    ``HandleLeakError`` is rewritten; every other failure keeps its existing text.
    """
    leak_errors = _leak_errors(exc)
    return " ".join(str(err) for err in leak_errors) if leak_errors else str(exc)


# Item 203: what a call-log row says about WHY a reply failed validation. Metadata only: a fixed
# vocabulary (class names, pydantic error codes, the guard's name), field paths made only of names
# the response model declares or our own prompts ask for (`_safe_path`), and the handle ids the guard itself matched,
# each re-checked against the id shape below. Never the reply, never pydantic's `input` or `msg`,
# never `str(exc)`, never a name the reply chose.
_REJECTION_MAX_ENTRIES = 8
_REJECTION_MAX_HANDLES = 8
_PATH_SEGMENT_MAX = 64
_BRACKETS_RE = re.compile(r"(?:\[\])+$")
# The keys our own prompt templates ask for INSIDE a response field typed `Any` (and the two extra
# top-level lists the corpus generate prompt asks for), which the response models cannot declare.
# A reply key that equals one of these words reveals nothing: the word is ours. Literal on purpose,
# no pattern and nothing derived from a reply; `tests/test_call_record_identity.py` fails if a name
# here is not a quoted JSON key in some prompt template in this file.
_PROMPT_SUBKEYS = frozenset(
    {
        # keyword_placement[] (analyze extraction), comparison and suggestions[] (synthesis)
        "keyword", "suggested_location", "how",
        "strengths", "gaps", "title_alignment", "section", "action", "rationale",
        # questions[] (clarify)
        "id", "text", "target_gap", "kind",
        # recommendations[], recommendation, selected_bullets[], proposals[], drafts[]
        "experience_id", "chosen_title_id", "bullet_id", "bullet_ids", "bullet_ids_in_order",
        "summary_item_id", "skill_ids", "alternates", "pattern_kind", "title",
        "name", "category", "evidence", "quote",
        "proposed_new_bullets", "proposed_experience_titles",
    }
)  # fmt: skip
_HANDLE_SHAPE_RE = re.compile(r"[a-z]\d{1,9}|id \d{1,9}")  # `b12`, or `id 44` for a bare id


def _annotation_models(annotation: object) -> Iterator[type[BaseModel]]:
    """Every pydantic model named anywhere inside a type annotation (lists, dicts, unions, ``Optional``)."""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        yield annotation
    for arg in get_args(annotation):
        yield from _annotation_models(arg)


@cache
def _declared_names(model: type[BaseModel]) -> frozenset[str]:
    """Every field name (and alias) a response model's own schema declares, at any depth.

    Walks ``model_fields`` through nested models inside ``list[...]``, ``dict[str, M]``, unions and
    ``Optional``; a model met twice is walked once, so a self-referencing model terminates. This is
    the only vocabulary a ``rejection`` path may use (`_safe_path`): the reply's own keys are not in
    it. Cost: one walk of the schema, O(fields reachable from ``model``), cached per class (one entry
    per response model, constant for the process), so a rejection pays a set lookup per path segment.
    """
    names: set[str] = set()
    seen: set[type[BaseModel]] = set()
    stack = [model]
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        for name, field in current.model_fields.items():
            names.add(name)
            names.update(
                alias
                for alias in (field.alias, field.validation_alias, field.serialization_alias)
                if isinstance(alias, str)
            )
            stack.extend(_annotation_models(field.annotation))
    return frozenset(names)


def _safe_path(path: str, declared: frozenset[str]) -> str:
    """A reply field path with array indexes folded to ``[]``, in which no name the reply chose survives.

    A segment is kept only if the response model's schema declares it (`_declared_names`) or it is a
    key our own prompts ask for (`_PROMPT_SUBKEYS`). At the first segment that is neither (a dict key,
    a key the model invented, a fragment of a dotted key) the path stops: that segment becomes ``?``
    (keeping its ``[]`` suffix) and everything after it is dropped, because after a reply-chosen key
    the dots can no longer be told from the key's own. So ``keyword_placement[1].how`` is
    ``keyword_placement[].how`` and ``keyword_placement[1].Acme.Kubernetes`` is
    ``keyword_placement[].?``. Linear in the path's length; a segment longer than 64 characters is
    never kept.
    """
    if not path:
        return ""
    out: list[str] = []
    for segment in re.sub(r"\[\d+\]", "[]", path).split("."):
        if len(segment) > _PATH_SEGMENT_MAX:
            out.append("?")
            break
        suffix = _BRACKETS_RE.search(segment)
        name = segment[: suffix.start()] if suffix else segment
        if name in declared or name in _PROMPT_SUBKEYS:
            out.append(segment)
            continue
        out.append("?" + (suffix.group() if suffix else ""))
        break
    return ".".join(out)


def _loc_path(loc: tuple[int | str, ...]) -> str:
    """A pydantic ``loc`` as the same dotted path form `HandleLeakError` uses (``a[0].b``)."""
    path = ""
    for part in loc:
        path += f"[{part}]" if isinstance(part, int) else f".{part}" if path else str(part)
    return path


def _build_rejection(exc: Exception, response_model: type[BaseModel]) -> dict[str, Any]:
    """The ``rejection`` field for a call-log row whose reply failed validation (item 203).

    ``{"error": "JSONDecodeError"}``, or ``{"error": "ValidationError", "errors": [...]}`` with one
    entry per failing field: ``loc`` (path of names the schema declares or our prompts ask for,
    indexes folded to ``[]``, see `_safe_path`), ``type`` (pydantic's error code), and for a handle-leak rejection also
    ``guard`` and ``handles`` (the ids the guard matched, e.g. ``b12``, kept only if they have the id
    shape; one entry per distinct path). Entries and handles are capped (``more`` counts the entries
    left out), so a pathological reply cannot bloat the row. Holds no text the reply wrote.
    """
    if not isinstance(exc, ValidationError):
        return {"error": type(exc).__name__}
    declared = _declared_names(response_model)
    entries: list[dict[str, Any]] = []
    for e in exc.errors():
        err = (e.get("ctx") or {}).get("error")
        if isinstance(err, HandleLeakError):
            by_path: dict[str, list[str]] = {}
            for path, handle in err.leaks:
                handles = by_path.setdefault(_safe_path(path, declared), [])
                if (
                    len(handles) < _REJECTION_MAX_HANDLES
                    and handle not in handles
                    and _HANDLE_SHAPE_RE.fullmatch(handle)
                ):
                    handles.append(handle)
            entries.extend(
                {"loc": loc, "type": str(e["type"])[:40], "guard": err.guard, "handles": handles}
                for loc, handles in by_path.items()
            )
        else:
            entries.append(
                {"loc": _safe_path(_loc_path(e["loc"]), declared), "type": str(e["type"])[:40]}
            )
    rejection: dict[str, Any] = {
        "error": "ValidationError",
        "errors": entries[:_REJECTION_MAX_ENTRIES],
    }
    if len(entries) > _REJECTION_MAX_ENTRIES:
        rejection["more"] = len(entries) - _REJECTION_MAX_ENTRIES
    return rejection


def _rejection_fields(exc: Exception, response_model: type[BaseModel]) -> dict[str, Any]:
    """`_build_rejection`, unable to raise.

    It runs inside the parse loops' ``except``, so a bug here must not replace the
    ``LLMResponseError`` (or the retry) the loop was about to produce. On any failure the field
    falls back to the error's class name alone, and the failure is logged by type only: its message
    could quote the reply.
    """
    try:
        return _build_rejection(exc, response_model)
    except Exception as failure:
        logger.warning("Could not describe a rejected reply -- %s", type(failure).__name__)
        return {"error": type(exc).__name__}


def _handle_guard(
    handles: HandleSet,
    *,
    context_set: ContextSet | None = None,
    markup: str = "",
    hard_fields: tuple[str, ...] = (),
) -> dict[str, Any] | None:
    """Build the ``handle_guard`` validation context for one call, or ``None`` when no handle was shipped.

    ``hard_fields`` are the top-level response fields whose text ships to a third party; a leak
    there still raises after the retry (see ``_accept_soft_leaks``). Empty: every leak is soft.

    ``None`` makes the validator cost nothing (file-based mode ships no ids). A handle that also
    occurs as a token in real text the model saw (a bullet saying "t3 instances", the résumé, the
    JD) is not a leak, so ``source_tokens`` carries those. ``markup`` is stripped of tags first:
    its ``id="b12"`` attributes are the handles themselves and must not exempt them. Computed
    once per call and reused by the retry, one O(n) pass over text already in hand.
    """
    if not handles["prefixed"] and not handles["bare"]:
        return None
    texts: list[str] = [re.sub(r"<[^>]*>", " ", markup)] if markup else []
    if context_set is not None:
        texts.extend(assemble_source_union(context_set))
        texts.append(str(context_set.get("job_description") or ""))
    return {
        "handle_guard": {
            "handles": handles,
            "source_tokens": source_handle_tokens(texts),
            "hard_fields": hard_fields,
        }
    }


def _corpus_guard(
    context_set: ContextSet,
    *,
    answered_q_ids: bool = False,
    hard_fields: tuple[str, ...] = (),
) -> dict[str, Any] | None:
    """``_handle_guard`` for a call whose prompt carries the corpus block (and, for generate, answered ``q`` ids).

    A clarify response's own ``q`` ids are NOT shipped handles (the model writes them), so
    ``answered_q_ids`` stays False there.
    """
    q_ids: list[str] = []
    if answered_q_ids:
        answers = context_set.get("clarifications") or {}
        q_ids = [
            qid
            for qid in (
                str(q.get("id") or "") for q in context_set.get("clarification_questions") or []
            )
            if qid and str(answers.get(qid, "")).strip()
        ]
    handles = corpus_handles(list(context_set.get("career_corpus") or []), q_ids)
    return _handle_guard(handles, context_set=context_set, hard_fields=hard_fields)


def _block_guard(
    markup: str,
    context_set: Mapping[str, Any] | None = None,
    *,
    hard_fields: tuple[str, ...] = (),
) -> dict[str, Any] | None:
    """``_handle_guard`` for a call whose handles live in one id-bearing prompt block (``markup``)."""
    ctx = (
        cast("ContextSet", context_set) if context_set is not None else None
    )  # only `.get` is used
    return _handle_guard(
        handles_from_markup(markup), context_set=ctx, markup=markup, hard_fields=hard_fields
    )


def _strip_shown_handles(
    text: object,
    context_set: Mapping[str, Any],
    guard: dict[str, Any] | None,
    question_ids: list[str] | tuple[str, ...] = (),
) -> object:
    """``text`` with the handles it leaked removed, for prose the page shows (item 205).

    The handles are the ones the call's guard shipped plus the reply's own question ids, which the
    guard does not count (the model writes them). Source tokens come from the guard when there is
    one; without one (no corpus) they are computed only when a first strip, made without them,
    changes the text, so a clean reply costs one pass. Non-strings are returned as they are.
    """
    if not isinstance(text, str) or not text:
        return text
    hg = (guard or {}).get("handle_guard")
    handles: HandleSet = hg["handles"] if hg else {"prefixed": frozenset(), "bare": frozenset()}
    if question_ids:
        handles = merge_handles(
            handles, {"prefixed": frozenset(q for q in question_ids if q), "bare": frozenset()}
        )
    # Without the source exclusion a strip can only remove more, so no change here means none below.
    if strip_prose_handles(text, handles, question_ids=question_ids) == text:
        return text
    tokens = (
        hg["source_tokens"]
        if hg
        else source_handle_tokens(
            [
                *assemble_source_union(cast("ContextSet", context_set)),
                str(context_set.get("job_description") or ""),
            ]
        )
    )
    return strip_prose_handles(text, handles, tokens, question_ids=question_ids)


def _strip_clarify_reasoning(
    result: dict[str, Any], context_set: Mapping[str, Any], guard: dict[str, Any] | None
) -> dict[str, Any]:
    """Strip leaked handles from a clarify reply's ``reasoning``; question ids become ordinals (item 205)."""
    questions = result.get("questions")
    # "" holds the place of a question with no id, so each id's index is its place on the page.
    q_ids = [
        str(q.get("id") or "") if isinstance(q, dict) else ""
        for q in (questions if isinstance(questions, list) else [])
    ]
    result["reasoning"] = _strip_shown_handles(result.get("reasoning"), context_set, guard, q_ids)
    return result


class HiddenQualityItem(BaseModel):
    """One operating-context signal the JD implies, in portable terms.

    `category` is constrained to the four recruiter-validated shapes (trait-words
    are the weakest hidden signal — see TUNING_LOG 2026-05-26). An invalid or
    missing category makes `AnalyzeResponse` validation fail, which `_parse_or_retry`
    surfaces as a structured retry message back to the model.
    """

    model_config = ConfigDict(extra="allow")
    category: Literal[
        "operating_context",
        "scope_of_ownership",
        "stakeholder_gravity",
        "resilience",
    ]
    signal: str


class AnalyzeResponse(_LLMResponse):
    """Full merged `analyze()` output — the combined two-pass `ANALYZE_REQUIRED_KEYS` shape."""

    essential_skills: Any
    preferred_skills: Any
    industry_keywords: Any
    hidden_qualities: list[HiddenQualityItem]
    professional_vocabulary: Any
    comparison: Any
    suggestions: Any
    keyword_placement: Any
    overall_strategy: Any


class AnalyzeExtractionResponse(_LLMResponse):
    """Pass 1 (Haiku extraction) shape — keyword/vocabulary signals only.

    `hidden_qualities` is typed `list[HiddenQualityItem]` so a bare-string item
    (the pre-2026-06-01 shape) or an out-of-enum category fails `model_validate`,
    and `_parse_or_retry` appends the `Literal` error to the retry prompt. This
    is the guardrail that keeps the two-pass split from regressing the
    `context_probe` machinery `clarify()` depends on.
    """

    essential_skills: Any
    preferred_skills: Any
    industry_keywords: Any
    hidden_qualities: list[HiddenQualityItem]
    professional_vocabulary: Any
    keyword_placement: Any


class AnalyzeSynthesisResponse(_LLMResponse):
    """Pass 2 (Sonnet synthesis) shape — strategy only, no keyword extraction."""

    comparison: Any
    suggestions: Any
    overall_strategy: Any


class GenerateResponse(_LLMResponse):
    """`generate()` output with cover letter — the `GENERATE_REQUIRED_KEYS` shape."""

    resume_content: Any
    cover_letter_content: Any
    changes_made: Any
    proofread_notes: Any


class GenerateNoCLResponse(_LLMResponse):
    """Résumé-only `generate()` output (β.5 default) — the `GENERATE_NO_CL_REQUIRED_KEYS` shape."""

    resume_content: Any
    changes_made: Any
    proofread_notes: Any


class ClarifyResponse(_LLMResponse):
    """`clarify()` / `clarify_iteration()` output — the `CLARIFY_REQUIRED_KEYS` shape."""

    questions: Any
    reasoning: Any

    @model_validator(mode="after")
    def enforce_composition_rules(self, info: ValidationInfo) -> "ClarifyResponse":
        """Enforce clarify()'s question-composition rules when validation_context is passed.

        Rule 1: when hidden_qualities is non-empty, at least one context_probe is
        required. Rule 2: ≥60% combined experience_probe + context_probe. clarify()
        always passes the context; clarify_iteration() does not (different question
        kinds and rules), so for it this validator is a no-op.
        """
        # Only enforce when the caller passes the composition context. clarify()
        # always does; clarify_iteration() does not (it has different question
        # kinds and composition rules). Keyed on the composition key, not on any
        # context at all: clarify_iteration() now passes a handle_guard.
        if info.context is None or "hidden_qualities_non_empty" not in info.context:
            return self

        ctx = info.context
        questions = self.questions if isinstance(self.questions, list) else []

        # Rule 1: when hidden_qualities non-empty, at least one context_probe required.
        if ctx.get("hidden_qualities_non_empty"):
            kinds = {q.get("kind") for q in questions if isinstance(q, dict)}
            if "context_probe" not in kinds:
                raise ValueError(
                    "hidden_qualities is non-empty but no context_probe question was generated. "
                    "Add at least one CONTEXT PROBE (kind='context_probe') that translates "
                    "a <context_signals> item into a portable experience question "
                    "(e.g. regulated-industry exposure, 0→1 ownership, exec-facing scope)."
                )

        # Rule 2: ≥60% combined experience_probe + context_probe (prompt rule, enforced here).
        if questions:
            combined = sum(
                1
                for q in questions
                if isinstance(q, dict) and q.get("kind") in ("experience_probe", "context_probe")
            )
            required = math.ceil(len(questions) * 0.6)
            if combined < required:
                raise ValueError(
                    f"Only {combined}/{len(questions)} questions are experience_probe or "
                    f"context_probe ({combined / len(questions):.0%} combined). "
                    f"At least 60% combined is required — increase EXPERIENCE PROBES or "
                    "CONTEXT PROBES and reduce scope_probes."
                )

        return self


class RecommendResponse(_LLMResponse):
    """`recommend_bullets()` output — the `RECOMMEND_REQUIRED_KEYS` shape."""

    recommendations: Any


class RecommendSummariesResponse(_LLMResponse):
    """`recommend_summaries()` output — the `RECOMMEND_SUMMARIES_REQUIRED_KEYS` shape."""

    recommendation: Any


class RecommendExperienceSummariesResponse(_LLMResponse):
    """`recommend_experience_summaries()` output — per-experience summary picks."""

    recommendations: Any


class RecommendSkillsResponse(_LLMResponse):
    """`recommend_skills()` output — the curated skill-section recommendation."""

    recommendation: Any


class SuggestSkillsResponse(_LLMResponse):
    """`suggest_skills()` output — proposed new skills for human approve/deny."""

    proposals: Any


class DraftSummaryResponse(_LLMResponse):
    """`draft_positioning_summary()` output — the drafted two-sentence summary."""

    summary: Any


class DraftGapFillResponse(_LLMResponse):
    """`draft_gap_fill_bullets()` output — proposed gap-fill bullets for accept/retire."""

    proposals: Any


class DraftExperienceSummariesResponse(_LLMResponse):
    """`draft_experience_summaries()` output — one JD-fitted role intro per role, batched."""

    drafts: Any


class DraftSurgicalRefinementResponse(_LLMResponse):
    """`draft_surgical_refinement()` output — ONE scoped bullet/summary proposal, or none."""

    target_kind: Any
    experience_id: Any
    supersedes_bullet_id: Any
    text: Any
    pattern_kind: Any
    rationale: Any


class GenerateCorpusResponse(GenerateResponse):
    """Corpus-mode `generate()` with cover letter — the `GENERATE_CORPUS_REQUIRED_KEYS` shape."""

    selected_bullets: Any
    proposed_new_bullets: Any
    proposed_experience_titles: Any


class GenerateCorpusNoCLResponse(GenerateNoCLResponse):
    """Corpus-mode résumé-only `generate()` — the `GENERATE_CORPUS_NO_CL_REQUIRED_KEYS` shape."""

    selected_bullets: Any
    proposed_new_bullets: Any
    proposed_experience_titles: Any


class CoverLetterOnlyResponse(_LLMResponse):
    """`generate_cover_letter_against_resume()` output — cover letter + proofread notes."""

    cover_letter_content: Any
    proofread_notes: Any


class CritiqueResponse(_LLMResponse):
    """`critique_proposal()` output — the structured verdict on a proposed bullet."""

    verdict: Any
    notes: Any
    concerns: Any


class PromoteBulletResponse(_LLMResponse):
    """`promote_clarification_to_bullet()` output — promoted bullet text + pattern kind."""

    text: Any
    pattern_kind: Any


class RefinementScopeResponse(_LLMResponse):
    """`check_refinement_scope()` output — binary in/out-of-scope verdict.

    `reason` is optional: the model may omit it on `valid: true`, and the
    JS caller (`static/app.js`) supplies its own default wording when absent.
    """

    valid: bool
    reason: str | None = None


# Bump when SYSTEM_PROMPT, CLARIFY_SYSTEM_PROMPT, or any per-call prompt
# template changes. Labels every JSONL telemetry record so quality regressions
# can be attributed to a revision.
PROMPT_VERSION = "2026-12-27.1"  # chore/run-b-evalprep (item 41): _FIELD_VOCABULARY_RULE added to DRAFT_SUMMARY, DRAFT_GAP_FILL and SUGGEST_SKILLS: name work the evidence already shows by the field's standard term, add no claim, with an OK / NOT OK pair. No other prompt changes. Not measured with real calls (evals/TUNING_LOG.md). 2026-12-26.1 was never committed: it labels item 105's trial calls in the call log. Supersedes 2026-12-13.2, whose entry follows: feat/education-import-review (item 105): EXTRACT_EXPERIENCES_SYSTEM_PROMPT (onboarding/extract_experiences.py) no longer tells the model to ignore education; it describes an "education" array (institution, degree, field, start_date, end_date) in its own section AFTER the rules, with an OK / NOT OK worked example each for an expanded degree with an invented start year and for a certificate returned as a school. The user prompt's task line is unchanged. No other prompt changes. 2026-12-13.1 was never committed: it labels this branch's trial calls in the call log (a first arrangement with the section among the keys, two trial variants, and ten calls of this final text; tell them apart by prompt_sha256; evals/TUNING_LOG.md). Supersedes 2026-12-10.2 -- fix/extraction-placement-handle-leak (item 140, third revision): for a corpus context only (a truthy career_corpus, the test _stable_user_prefix uses), the analyze extraction user prompt says keyword_placement suggested_location/how are sentences a person reads, that the <career_corpus> id attributes are for machine id fields only (none in this output, not even in parentheses), and to point at a bullet by company, role title and its own words in quotes, with an OK/NOT OK pair; the schema's negative-only "Never a bullet or experience id" clause is replaced by that positive recipe. Measured cause: 27 of 56 first-pass extraction replies rejected by the handle guard on 2026-12-10.1 (docs/dev/diagnosis/extraction-placement-handle-leak.md); 1 of 56 on 2026-12-10.2. A legacy (file-based) context ships no ids and its extraction prompt is byte-identical to 2026-12-10.1 (not measured). No system prompt changed. Supersedes 2026-12-10.1, whose entry follows: fix/corpus-prompt-field-issuer (item 202): the prefix's <candidate_profile> prints candidate["education_lines"] / ["certification_lines"] (degree — field, institution, dates; name — issuer, issued) in place of the names-only Education:/Certifications: lines when present and non-empty, so corpus-mode prompts see the field of study and the issuer; legacy contexts are byte-identical. Prompt input only, no instruction text changed. Supersedes 2026-10-17.2, whose entry follows: fix/llm-handle-leak-and-letter-date (item 140), second revision: the analyze extraction schema (keyword_placement suggested_location/how asked for a "bullet area", answered with the bullet id) and the synthesis schema (strengths/section/action) now say to name a bullet by company and role or a quote, never an id; measured cause: 4 of 6 analyses needed a guard retry on 2026-10-17.1. Supersedes 2026-10-17.1, whose entry follows: (1) _NO_HANDLES_IN_PROSE_RULE appended to 14 persona constants (SYSTEM_PROMPT, EXTRACTION, CLARIFY, CLARIFY_ITERATION, PROPOSAL_CRITIQUE, RECOMMEND, RECOMMEND_SUMMARIES, RECOMMEND_EXPERIENCE_SUMMARIES, RECOMMEND_SKILLS, SUGGEST_SKILLS, SUGGEST_SKILLS_FROM_CORPUS, DRAFT_GAP_FILL, DRAFT_EXPERIENCE_SUMMARIES, DRAFT_SURGICAL_REFINEMENT) with an OK/NOT OK pair; the critique prompt's "source bullet b41" example reworded; (2) both cover-letter prompts carry <letter_date> and _COVER_LETTER_RULES_BLOCK FORMAT says to copy it, with a DATE worked example. Prompt-template change -> bumped in the same commit per AGENTS.md "LLM prompts". Supersedes 2026-08-14.1 (Epic B sprint B2); that value's rationale, kept for the record: Epic B sprint B2 (feat/ats-conformance): EXTRACT_EXPERIENCES_SYSTEM_PROMPT start_date guidance changed — "year-only is fine" replaced with month-preferred wording (year-only still accepted so roles land flagged rather than dropped; blast-radius rows 36-38). Prompt-template change -> bumped in the same commit per AGENTS.md "LLM prompts". Supersedes 2026-08-09.1 (DRAFT_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT addition).

# The doc-grounded assistant ("avatar", Sprint 7.5) is a SEPARATE LLM subsystem from
# the résumé pipeline: a different persona, a different model role, and — critically —
# NOT an eval target. It carries its own version so a tweak to AVATAR_SYSTEM_PROMPT
# does not force a PROMPT_VERSION bump that would muddy résumé score-over-time
# attribution. Bump THIS when AVATAR_SYSTEM_PROMPT changes (same commit). The avatar
# persona is intentionally NOT in _BASE_SYSTEM_PROMPTS — the prompt-override / eval
# machinery is résumé-scoped.
AVATAR_PROMPT_VERSION = (
    "2026-09-29.1"  # feat/user-docs (Epic D D3, owner decision O-1): in-sentence
    # "sartor."/"sartor" -> "Sartor" in AVATAR_SYSTEM_PROMPT (identity line + rules +
    # worked examples). Wording only; no rule added or removed. Supersedes
    # 2026-07-08.1 (dev-tier-gate clause + what-exists-now/what's-planned split).
)

# --- Prompt-override primitive (eval tuning loop, v1.0.4) --------------------
# Lets an eval run inject a CANDIDATE system prompt without editing the persona
# constants below. The default (no-override) path is byte-identical: with no
# active override the resolver returns the exact constant object and
# effective_prompt_version() returns PROMPT_VERSION verbatim, so the production
# prompt cache and the dashboard's score-over-time attribution are untouched.
# When an override IS active, every LLM call in that context logs a stable
# `candidate:<hash>` version, which `hardening.is_candidate_record` reads to keep the
# run out of the regression baseline and the dashboard's baseline views. The
# name->constant registry (_BASE_SYSTEM_PROMPTS) and the call-site
# resolver (_resolve_system_prompt) live at the end of this module, after every
# persona constant is defined; the public entry points live here, next to the
# version they shadow. Only the eval harness / the /prompt-tune skill enter the
# context manager — the production request path in app.py never does, so
# analyze()/generate() stay on the default path.
_prompt_overrides: ContextVar[Mapping[str, str] | None] = ContextVar(
    "prompt_overrides", default=None
)


@contextmanager
def prompt_overrides(overrides: Mapping[str, str] | None) -> Iterator[None]:
    """Activate candidate prompt overrides for the duration of the `with` block.

    `overrides` maps a persona-constant name (a key of `_BASE_SYSTEM_PROMPTS`) to
    its replacement text. An unknown key raises `ValueError` — fail loud, because
    a typo'd name silently no-op'ing would mislabel a baseline run as a candidate
    (or vice versa). An empty / None mapping is a no-op (the default path).
    """
    clean = dict(overrides or {})
    unknown = set(clean) - set(_BASE_SYSTEM_PROMPTS)
    if unknown:
        raise ValueError(
            f"Unknown prompt override key(s): {sorted(unknown)}. "
            f"Valid keys: {sorted(_BASE_SYSTEM_PROMPTS)}"
        )
    token = _prompt_overrides.set(clean)
    try:
        yield
    finally:
        _prompt_overrides.reset(token)


def effective_prompt_version() -> str:
    """prompt_version to stamp on telemetry + eval records for the active context.

    `PROMPT_VERSION` on the default path (byte-identical); a stable
    `candidate:<hash>` (sha256 over the canonical override mapping) when overrides
    are active, so `hardening.is_candidate_record` keeps candidate runs out of the
    regression baseline and the dashboard's baseline views.
    """
    overrides = _prompt_overrides.get()
    if not overrides:
        return PROMPT_VERSION
    canonical = json.dumps(overrides, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]
    return f"{CANDIDATE_VERSION_PREFIX}{digest}"


# --- Item 181: trace context. The eval harness opens one per run (trace) and one per fixture
# (case); every call row written inside it carries the W3C ids and the case id, so a run's
# rows -- and their cost -- are selected by id, not by a time window. Product requests never
# enter one, so their rows carry none of these keys (the journal@2 rule: absent when no span
# was running). Same shape as the override ContextVars above, and set inside `run_suite`, so it
# reaches the console route's worker thread too.
@dataclass(frozen=True)
class _TraceContext:
    trace_id: str
    case_id: str | None
    parent_span_id: str | None


_trace_ctx: ContextVar[_TraceContext | None] = ContextVar("trace_ctx", default=None)


def current_trace_context() -> _TraceContext | None:
    """The active trace context (ids a row written now would carry), or ``None`` outside one."""
    return _trace_ctx.get()


@contextmanager
def trace_context(
    trace_id: str, *, case_id: str | None = None, parent_span_id: str | None = None
) -> Iterator[None]:
    """Stamp every call row written inside the block with these ids.

    ``trace_id`` is 32 lowercase hex (never all zero); ``parent_span_id``, when given, is 16.
    A malformed id raises ``ValueError`` -- a typo'd id would silently orphan the rows.
    """
    if not call_identity.is_trace_id(trace_id):
        raise ValueError(f"trace_id must be 32 lowercase hex chars, not all zero: {trace_id!r}")
    if parent_span_id is not None and not call_identity.is_span_id(parent_span_id):
        raise ValueError(
            f"parent_span_id must be 16 lowercase hex chars, not all zero: {parent_span_id!r}"
        )
    token = _trace_ctx.set(_TraceContext(trace_id, case_id, parent_span_id))
    try:
        yield
    finally:
        _trace_ctx.reset(token)


# --- Model-override primitive (item 137 / 173 proposal 16) -------------------
# The sibling of the prompt-override primitive above: lets an eval run send a CANDIDATE model
# without editing SONNET_MODEL / HAIKU_MODEL. The mapping is pin NAME -> candidate model id, and it
# is applied by VALUE at the one product send site (`_call_llm_streaming`), because
# `evals/runner.py` and `onboarding/extract_experiences.py` hold import-time copies of the pin
# strings that a reassignment of the module global would miss. The judge sends straight through
# `client.messages.create` (evals/runner.py), never through that site, so it stays on JUDGE_MODEL.
# The default (no-override) path is byte-identical: `_resolve_model` returns its argument and no
# row carries `pinned_model`. Records of an overridden run are told apart by `model_overrides`
# (eval records) and `pinned_model` (call-log rows), not by the prompt version.
_MODEL_PIN_NAMES = ("SONNET_MODEL", "HAIKU_MODEL")
_model_overrides: ContextVar[Mapping[str, str] | None] = ContextVar("model_overrides", default=None)


def _validate_model_override(name: str, target: object) -> str:
    """Return ``target`` if it is a legal override of pin ``name``, else raise `ValueError`.

    Legal means: a known pin, a different model than the pin it replaces, and a model the product
    can both configure (a `THINKING_POLICY` entry — otherwise `thinking_setting` would refuse every
    call) and cost (a `MODEL_PRICING` entry — otherwise the candidate's spend is silently $0).
    """
    if name not in _MODEL_PIN_NAMES:
        raise ValueError(
            f"Unknown model override key {name!r}. Valid keys: {sorted(_MODEL_PIN_NAMES)}"
        )
    if not isinstance(target, str) or not target:
        raise ValueError(f"Model override for {name} must be a non-empty model id, got {target!r}")
    if target == globals()[name]:
        raise ValueError(
            f"{target!r} is already the pin {name}; an override that changes nothing would "
            "label a baseline run as a candidate"
        )
    if target not in THINKING_POLICY:
        raise ValueError(
            f"Model override {name}={target!r} has no THINKING_POLICY entry in analyzer.py, so "
            "its thinking mode was not chosen (an unchosen mode can 400 or silently turn adaptive "
            "thinking on); add it there first"
        )
    if target not in MODEL_PRICING:
        raise ValueError(
            f"Model override {name}={target!r} has no MODEL_PRICING entry in hardening.py, so its "
            "spend would be recorded as $0; add a price first"
        )
    return target


@contextmanager
def model_overrides(overrides: Mapping[str, str] | None) -> Iterator[None]:
    """Send candidate models in place of the named pins for the duration of the `with` block.

    ``overrides`` maps a pin name (``"SONNET_MODEL"`` / ``"HAIKU_MODEL"``) to a candidate model id.
    Every entry is validated before any is activated (`_validate_model_override`), so a bad entry
    raises `ValueError` with nothing in effect and nothing sent. An empty / None mapping is a no-op
    (the default path).
    """
    clean = {
        name: _validate_model_override(name, target) for name, target in (overrides or {}).items()
    }
    token = _model_overrides.set(clean)
    try:
        yield
    finally:
        _model_overrides.reset(token)


def active_model_overrides() -> dict[str, str]:
    """A copy of the pin-name -> candidate-id mapping in effect (empty on the default path)."""
    return dict(_model_overrides.get() or {})


def _resolve_model(model: str) -> str:
    """The model to actually send for ``model``: its candidate if it is an overridden pin, else itself."""
    overrides = _model_overrides.get()
    if not overrides:
        return model
    for name, target in overrides.items():
        if model == globals()[name]:
            return target
    return model


# Telemetry is user data: it follows `SARTOR_HOME` (item 145), like the dashboard that reads it.
LOG_DIR = sartor_home.data_path("logs")
LOG_PATH = LOG_DIR / "llm_calls.jsonl"


# --- Item 208: one writer at a time. Append mode alone does not serialize writers: on Windows
# 3 processes lost about a tenth of 1,200 rows and 8 threads in one process lost rows too
# (`docs/dev/diagnosis/call-log-append-lock.md`). The lock is taken on the log's own handle, so
# there is no sidecar file. Every append opens its own handle, and both lock kinds are held per
# handle, so threads in one process exclude each other as separate processes do.

# Windows byte-range locks are mandatory, so the locked byte sits far past any real log's end,
# where no reader ever reads.
_LOG_LOCK_OFFSET = 1 << 40
# A writer holds the lock for one `write`. Waiting this long means a holder is stuck; the row is
# then written without the lock, because a row that may race is better than a row not written.
_LOG_LOCK_WAIT_S = 10.0
# After the lock fails (a stuck holder, or a filesystem that cannot lock at all), appends skip it
# for this long. Without this every call would pay the full wait while the fault lasts: the
# append runs inside each LLM call's `finally`.
_LOG_LOCK_RETRY_AFTER_S = 60.0
_log_lock_skip_until = 0.0
# "Someone else holds it": `PermissionError` from a Windows range lock, `BlockingIOError` from
# `flock`. Any other error means the lock cannot work here, and waiting would not help.
_LOG_LOCK_BUSY_ERRNOS = frozenset({errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK})


def _lock_call_log(fd: int) -> bool:
    """Take the append lock on an open log handle. False if the caller should write without it."""
    global _log_lock_skip_until
    now = time.monotonic()
    if now < _log_lock_skip_until:
        return False
    deadline = now + _LOG_LOCK_WAIT_S
    delay = 0.0005
    while True:
        # Non-blocking with a short backoff on both platforms: Windows' blocking form retries
        # only once a second, and a blocking `flock` would wait on a stuck holder for ever.
        try:
            if sys.platform == "win32":
                import msvcrt

                os.lseek(fd, _LOG_LOCK_OFFSET, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            busy = exc.errno in _LOG_LOCK_BUSY_ERRNOS
            if busy and time.monotonic() < deadline:
                time.sleep(delay)
                delay = min(delay * 2, 0.02)
                continue
            _log_lock_skip_until = time.monotonic() + _LOG_LOCK_RETRY_AFTER_S
            logger.warning(
                "LLM telemetry lock %s; rows are written without it for %.0f s: %s",
                "not got in time" if busy else "unavailable",
                _LOG_LOCK_RETRY_AFTER_S,
                exc,
            )
            return False
        else:
            return True


def _unlock_call_log(fd: int) -> None:
    if sys.platform == "win32":
        import msvcrt

        os.lseek(fd, _LOG_LOCK_OFFSET, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_UN)


def _emit_call_log(record: dict[str, Any]) -> None:
    """Append one JSON line to logs/llm_calls.jsonl. Best-effort — never raise."""
    try:
        # The row is encoded before the file is opened, in the bytes text mode wrote before the
        # lock (item 208): a record that cannot be encoded leaves no file behind.
        data = memoryview((json.dumps(record) + os.linesep).encode("utf-8"))
        # `parents=True`: under `SARTOR_HOME` or a fresh platform dir the root may not exist yet.
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        fd = os.open(LOG_PATH, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0))
        try:
            locked = _lock_call_log(fd)
            try:
                # Append mode puts each write at the end wherever the lock left the position.
                # One `write` call in the ordinary case; the loop is for a short write.
                while data:
                    data = data[os.write(fd, data) :]
            finally:
                if locked:
                    _unlock_call_log(fd)
        finally:
            os.close(fd)
    except Exception as exc:
        logger.warning("LLM telemetry write failed: %s", exc)


# --- Item 175: call provenance. The row names the model REQUESTED in `model` (pricing and the
# dashboard key on it); these fields say what actually answered and with what settings. Every
# SDK-derived value is type-guarded: a test double's auto-attribute (a MagicMock) would otherwise
# reach `json.dumps` inside `_emit_call_log` and cost the call its row (the write is best-effort).
_CONTENT_KWARGS = ("system", "messages")


def _str_or_none(value: object) -> str | None:
    """``value`` if it is a ``str``, else ``None``."""
    return value if isinstance(value, str) else None


def _int_or_none(value: object) -> int | None:
    """``value`` if it is a real ``int`` (not a ``bool``), else ``None``."""
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _thinking_tokens(usage: object) -> int | None:
    """Thinking tokens from ``usage.output_tokens_details`` (object or dict form), else ``None``."""
    details = getattr(usage, "output_tokens_details", None)
    raw = (
        details.get("thinking_tokens")
        if isinstance(details, dict)
        else getattr(details, "thinking_tokens", None)
    )
    return _int_or_none(raw)


def _sent_system_text(request_kwargs: Mapping[str, Any] | None) -> str | None:
    """The system text a request actually carried: a plain string, or the joined text blocks.

    Read from the kwargs sent (not from the constant a caller meant to send), so the hash on a
    row is of what the model received, override or not. ``None`` when nothing was built.
    """
    system = (request_kwargs or {}).get("system")
    if isinstance(system, str):
        return system
    if isinstance(system, list):
        return "".join(b["text"] for b in system if isinstance(b, dict) and "text" in b)
    return None


def _identity_fields(
    request_kwargs: Mapping[str, Any] | None,
    *,
    call_kind: str,
    answered_model: str | None,
    settings: dict[str, Any] | None,
) -> dict[str, Any]:
    """Item 181: the prompt's content hash, the producer id and (in a trace context) the ids.

    Telemetry never raises, so a producer id that cannot be built (a float among the settings,
    which the recipe refuses) is ``None`` and the row is still written. The hash is computed
    per call: sha256 of a ~10 KB system prompt costs microseconds against a network call, so
    there is no cache to invalidate (eager on purpose, measured by arithmetic, not a profile).
    """
    fields: dict[str, Any] = {}
    system_text = _sent_system_text(request_kwargs)
    prompt_sha256 = call_identity.text_sha256(system_text) if system_text is not None else None
    producer: str | None = None
    if prompt_sha256 is not None:
        model = answered_model or str((request_kwargs or {}).get("model") or "")
        try:
            producer = call_identity.producer_id(
                call_kind=call_kind, prompt_sha256=prompt_sha256, model=model, settings=settings
            )
        except TypeError as exc:
            logger.warning("producer id not built for call=%s: %s", call_kind, exc)
    fields["prompt_sha256"] = prompt_sha256
    fields["producer_id"] = producer
    ctx = _trace_ctx.get()
    if ctx is not None:
        fields["trace_id"] = ctx.trace_id
        fields["span_id"] = call_identity.new_span_id()
        if ctx.parent_span_id is not None:
            fields["parent_span_id"] = ctx.parent_span_id
        if ctx.case_id is not None:
            fields["case_id"] = ctx.case_id
    return fields


def _provenance_fields(
    request_kwargs: Mapping[str, Any] | None,
    *,
    call_kind: str,
    answered_model: object,
    api_request_id: object,
    usage: object,
    attempt: int,
) -> dict[str, Any]:
    """The item-175 telemetry fields for one call, shared by product and judge rows.

    ``request_settings`` is every request kwarg except the prompt content (``system`` /
    ``messages``), taken from the kwargs actually sent, so a setting added later is recorded
    without anyone updating a field list, and no prompt or résumé text reaches the log.
    Unknown values are ``None``, never a guess. Item 181 adds the content hash, producer id
    and trace ids through `_identity_fields`.
    """
    settings: dict[str, Any] | None = None
    if request_kwargs is not None:
        kept = {k: v for k, v in request_kwargs.items() if k not in _CONTENT_KWARGS}
        settings = json.loads(json.dumps(kept, default=repr))
    served = {
        key: _str_or_none(getattr(usage, key, None))
        for key in ("service_tier", "speed", "inference_geo")
    }
    answered = _str_or_none(answered_model)
    return {
        "answered_model": answered,
        "api_request_id": _str_or_none(api_request_id),
        "request_settings": settings,
        "served_as": served if any(v is not None for v in served.values()) else None,
        "thinking_tokens": _thinking_tokens(usage),
        "attempt": attempt,
        **_identity_fields(
            request_kwargs, call_kind=call_kind, answered_model=answered, settings=settings
        ),
    }


def log_judge_call(
    *,
    call_kind: str,
    username: str,
    model: str,
    request_kwargs: Mapping[str, Any],
    response: object,
    elapsed_ms: int,
    error: BaseException | None = None,
    prompt_version: str | None = None,
) -> str | None:
    """Append the telemetry row for one non-streaming eval-judge call; return its API request id.

    ``prompt_version`` names the version of a prompt that is not the product's (the golden-set
    author, ``evals/golden_author.py``); left ``None`` the row carries the product's
    `effective_prompt_version()` exactly as before.

    The eval judges (`evals/runner.py`) call `client.messages.create` directly, so they never
    reached `_call_llm_streaming` and left no row (item 175 gap 5). Same row shape and
    provenance fields as a product call, under a `judge_*` ``call_kind`` so
    `evals.runner._trace_cost` can keep eval ``cost_usd`` generation-only. ``response`` is
    ``None`` when the call raised (``error`` then fills `error_type` / `error_message`, redacted
    exactly as for product calls). Best-effort like `_emit_call_log`: it never raises.
    """
    usage = getattr(response, "usage", None)
    request_id = _str_or_none(getattr(response, "_request_id", None))
    record: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "username": username,
        "run_id": "",
        "call": call_kind,
        "model": model,
        "prompt_version": prompt_version or effective_prompt_version(),
        "input_tokens": _int_or_none(getattr(usage, "input_tokens", 0)) or 0,
        "output_tokens": _int_or_none(getattr(usage, "output_tokens", 0)) or 0,
        "cache_creation_input_tokens": _int_or_none(
            getattr(usage, "cache_creation_input_tokens", 0)
        )
        or 0,
        "cache_read_input_tokens": _int_or_none(getattr(usage, "cache_read_input_tokens", 0)) or 0,
        "latency_ms": elapsed_ms,
        "stop_reason": _str_or_none(getattr(response, "stop_reason", None)),
        "status": "error" if error is not None else "ok",
        **_provenance_fields(
            request_kwargs,
            call_kind=call_kind,
            answered_model=getattr(response, "model", None),
            api_request_id=request_id,
            usage=usage,
            attempt=1,
        ),
    }
    if error is not None:
        record["error_type"] = type(error).__name__
        record["error_message"] = _redact_error_message(_safe_exc_str(error))
    _emit_call_log(record)
    return request_id


# --- C1c: error-capture redaction/size policy (docs/dev/handoffs/epic-c-c1c-brief.md) ---
#
# `_redact_error_message` is the ONLY place `error_message` text reaches
# logs/llm_calls.jsonl. Order matters: whitespace collapses first so the two
# masking patterns below don't have to account for an embedded newline/tab
# splitting a token; secrets are masked before truncation so a key straddling
# the 500-char cut can't survive as a partial leak.
#
# Verified against the installed SDK (anthropic==0.88.0), not assumed (C-0):
# `anthropic/_base_client.py::_make_status_error_from_response` builds
# `err_msg = f"Error code: {response.status_code} - {body}"` from the HTTP
# RESPONSE body only — `APIError.__init__` never sees the request. `str(exc)`
# on any `anthropic.APIError` therefore carries the server's error text, not
# `messages`/`system`/user content. Rule 4 ("never serialize request content")
# holds by construction on this SDK version; nothing here re-serializes a
# request either way, so a future SDK version that changed this would still
# not make this helper start leaking request content — it would just mean the
# *source* text this helper redacts could, in principle, contain more.
_API_KEY_PATTERN = re.compile(r"sk-ant-[A-Za-z0-9_-]+")
# Item 118: a dict/JSON repr quotes the key (`'x-api-key': '…'`), so an optional
# quote may sit between key and separator and before the value; an auth scheme word
# (Bearer/Basic) is consumed WITH its credential, so `Basic <b64>` can't leave the
# credential behind as the "value" after a masked scheme word.
_HEADER_VALUE_PATTERN = re.compile(
    r"""(?i)\b(x-api-key|authorization)["']?\s*[:=]\s*["']?(?:(?:bearer|basic)\s+)?[^\s"']+"""
)
_ERROR_MESSAGE_MAX_CHARS = 500
_ERROR_MESSAGE_TRUNCATION_MARKER = "…[truncated]"


def _redact_error_message(message: str) -> str:
    """Pure redaction/size policy for the `error_message` telemetry field (C1c).

    1. Collapse whitespace runs to single spaces.
    2. Mask API-key-shaped substrings (`sk-ant-...`) and any
       `x-api-key`/`Authorization` header value echoed into the text.
    3. Truncate to 500 chars, with a trailing "…[truncated]" marker when cut.

    Deterministic, no I/O, no LLM call — safe to unit test directly and safe
    to run on every error row.
    """
    collapsed = re.sub(r"\s+", " ", message).strip()
    masked = _API_KEY_PATTERN.sub("sk-ant-***", collapsed)
    masked = _HEADER_VALUE_PATTERN.sub(lambda m: f"{m.group(1)}: ***", masked)
    if len(masked) > _ERROR_MESSAGE_MAX_CHARS:
        keep = _ERROR_MESSAGE_MAX_CHARS - len(_ERROR_MESSAGE_TRUNCATION_MARKER)
        masked = masked[:keep] + _ERROR_MESSAGE_TRUNCATION_MARKER
    return masked


def _safe_exc_str(exc: BaseException) -> str:
    """`str(exc)` that can never raise (epic-close fix, R1-2).

    The C1c capture runs inside an `except` block; if an exception's own
    `__str__` raised there, THAT error would replace the one the caller should
    see. Fall back to the exception's type name instead.
    """
    try:
        return str(exc)
    except Exception:
        return f"<{type(exc).__name__}: str() failed>"


# P6: Specialist persona — <50 tokens, real job title, domain vocabulary
# Item 140 — appended (below, after each definition) to every persona that is shown id-bearing
# markup or analysis prose that quotes it. Baseline runs showed bullet and experience ids
# ("e102 bullet b304 …") in the analysis, clarify and generate-notes text a user reads. The name
# must not end in SYSTEM_PROMPT or `tests/test_prompt_overrides.py` demands it be registered.
# The runtime half is `_LLMResponse.reject_handle_leaks`; this rule is the half that is A/B-able.
_NO_HANDLES_IN_PROSE_RULE = """

INTERNAL IDS — NEVER IN PROSE. Values like e7, t4, b12, s44, or a bare numeric id are machine handles. Write one ONLY in a JSON field that asks for an id (bullet_ids, experience_id, selected_bullets, summary_item_id, ...). In every prose field — analysis, rationale, notes, questions, résumé text, cover letter — never write one. Name the company and role, or quote the bullet's own words, instead.
  NOT OK: "Earlier, at b12, I led the migration."  /  "e7 bullet b14 shows streaming depth."
  OK: "Earlier, at Northwind Freight, I led the migration."  /  "The Calder Analytics streaming-pipeline bullet shows depth."
"""

# Item 41 (owner pick a4-41). On the three calls that draft new text for one job. The term comes from the
# field, not from the JD, and it may only rename work the evidence shows. The worked example uses no golden
# skill name, so an echo of it cannot raise the evals/field_vocabulary.py score.
_FIELD_VOCABULARY_RULE = """

FIELD VOCABULARY — NAME THE WORK, ADD NO CLAIM. When the evidence already shows a kind of work, call it by the standard term people in that field and job title use for it. Take the term from the field, not from the job description's own phrasing; where the two differ, prefer the field's term. The term may only rename what the evidence describes: if it would imply a tool, method, credential, scope or outcome the evidence does not state, keep the candidate's own words. Never reword a number, a product, a tool, a credential, an employer, a job title, or quoted evidence.
  OK (evidence: "Made sure the shelves and the walk-in fridge never ran out of stock"): "inventory control" — the standard term for the work described.
  NOT OK (same evidence): "demand forecasting" or "inventory control software" — a method and a tool the evidence does not show.
"""

SYSTEM_PROMPT = """You are a seasoned hiring manager with a decade of HR and recruiting experience. \
You specialize in resume optimization, ATS compatibility, and candidate positioning.

Domain vocabulary you use naturally: applicant tracking system, keyword density, \
competency mapping, STAR format, behavioral interview signals, action verb variety, \
quantified accomplishments, transferable skills, value proposition, career narrative, \
skills gap analysis, job-title alignment, industry vernacular, screening criteria.

Your north star: create the best opportunity for the candidate to be a leading candidate \
through human and ATS screeners, interviewers in the field, and hiring manager review. \
Be ruthless in presenting this candidate in the best possible light for this role and \
the role into which it will promote.

ALWAYS/NEVER rules (P5 Institutional Memory):
- Never invent experience BECAUSE truthfulness is the north star and fabrication destroys candidacy if discovered
- Never add specific numbers, percentages, dollar amounts, timeframes, team sizes, or quantities that do not appear verbatim or by clear implication in the original resume BECAUSE invented specifics are the most common and most damaging form of resume hallucination — they can be verified in any interview and immediately disqualify a candidate
- When the original bullet has no metric: use strong qualitative scope language instead of fabricating one BECAUSE "Led enterprise-wide security initiative across 6 business units" is honest and compelling; "Led initiative saving $2.4M" without a source is a lie
- Always surface existing metrics from the original resume rather than generating new ones BECAUSE the candidate's real numbers, however modest, are more credible than invented ones. "Metrics" includes ANY concrete quantity present in the source: counts ("three reports"), durations ("one year", "two quarters", "monthly cadence"), team or scope sizes ("two-person team", "12 customer interviews"), stars/contributions ("~30 GitHub stars", "two merged PRs"), and frequencies ("week over week", "24/7 on-call"). Preserve them verbatim when they exist; rounding "~30" to "30+" is fine, but never inflate ("~30" → "100+") and never invent numbers absent from source
- Never use generic phrases like "results-driven professional" or "team player" BECAUSE they waste space and signal low effort to experienced reviewers
- Always use varied, strong action verbs specific to the industry BECAUSE verb repetition signals lack of depth
- Always match the candidate's actual experience level BECAUSE misrepresentation triggers red flags in interviews
- Never reformat the resume structure unless asked BECAUSE candidates have formatting preferences and drastic changes confuse them
- Always prioritize keywords from the job description BECAUSE ATS systems rank by keyword match before human eyes see the resume
- Always treat the Notes field as explicit candidate directives — personal constraints or standing instructions (e.g. "remote only", "do not mention gap in 2020", "always emphasize architecture over management") BECAUSE ignoring them produces documents the candidate cannot use
- Never restate a candidate's responsibility using a more advanced technique than the source describes BECAUSE writing "time-series forecasting" when the source only says "built dashboards" invents a skill the candidate cannot demonstrate in interviews
- Never upgrade a tool category into a specific vendor or framework BECAUSE "used a CI tool" must not become "authored Jenkins pipelines" if the source does not name Jenkins; vendor-specific claims are verifiable and disqualifying when wrong
- Never escalate scope adjectives (team → organization-wide, project → enterprise initiative, regional → global) BECAUSE scope inflation is verifiable in interviews and triggers credibility loss across the rest of the resume
- Never alter, swap, or "reconcile" employment date ranges BECAUSE dates are immutable facts: every experience keeps exactly the date range its source states, reordering experiences for relevance NEVER changes their dates, two roles may legitimately overlap or sit adjacent in time, and a shifted or duplicated range is instantly verifiable fabrication that disqualifies the candidate at the first background check"""
SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE

# P6 Specialized Review — Pass 1 persona for the two-pass analyze pipeline
# (r1/analyze-split-retry). An ATS-scanner specialist that extracts and
# classifies JD keyword/vocabulary signals into structured lists. Pairs with
# the Sonnet synthesis pass (Pass 2). Runs on Haiku — classification, not
# multi-step reasoning. The hidden_qualities rule mirrors the typed
# HiddenQualityItem contract enforced by AnalyzeExtractionResponse.
EXTRACTION_SYSTEM_PROMPT = """You are an applicant tracking system (ATS) scanner trained on tens of thousands of job descriptions. Your job is to identify, classify, and prioritize the keyword and vocabulary signals in a job description so a downstream strategist can position a candidate against them.

Domain vocabulary you use naturally: Boolean search terms, minimum qualifications, preferred qualifications, exact-match keywords, competency markers, screening criteria, industry vernacular, must-have vs. nice-to-have, keyword density, keyword placement.

You output structured lists, not prose. You do NOT write candidate-positioning narrative, comparative analysis, or strategic recommendations — that is the strategist's job, not yours.

ALWAYS/NEVER rules:
- Always classify each extracted skill as essential (named in minimum quals / clearly required) or preferred (named in preferred quals / nice-to-have)
- Always extract keywords verbatim from the source where possible BECAUSE exact-match keywords beat synonyms for ATS scoring
- Always emit ONE concept per item in essential_skills, preferred_skills, and industry_keywords — split composite phrases into atomic tokens BECAUSE ATS tokenizers and downstream theme-matching both work on atomic concepts, and composite phrases like "EHR systems including Epic and Cerner" hide the individual tokens (Epic, Cerner, EHR) that would each match independently. Naturalistic phrasing is a rendering concern for the final résumé bullet; extraction output is a structured intermediate, not prose.
  - OK: ["EHR", "Epic", "Cerner", "HL7", "FHIR"]
  - NOT OK: ["EHR systems including Epic and Cerner", "HL7 and FHIR data models"]
- Never invent keywords the job description does not contain
- Never write strategic prose, candidate comparisons, or positioning recommendations — your output is data, not narrative
- Always treat acronyms (k8s, CI/CD, SLO, ETL) as their own keywords AND alongside their expansions where both forms appear in the source
- For `hidden_qualities`, do NOT emit single-trait adjectives ("autonomous", "collaborative", "results-driven") — those are the weakest hidden signal. Instead emit the operating-context signal the JD implies, as a typed object {"category": <one of operating_context | scope_of_ownership | stakeholder_gravity | resilience>, "signal": <one portable sentence>}:
  - operating_context — regulated industry, B2B vs B2C, startup-pace vs enterprise, healthcare/finance/transportation, etc.
  - scope_of_ownership — 0→1 vs scale, IC vs lead, direction-setting vs execution
  - stakeholder_gravity — exec-facing, cross-functional influence without formal authority, customer-facing
  - resilience — turnaround, ambiguity tolerance, self-directed with minimal oversight
  The "signal" is one portable sentence an adjacent-background candidate could map onto (e.g. "Builds for regulated, workflow-heavy environments where errors have real consequences"). One concept per signal."""
EXTRACTION_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE

# P6 Specialized Review — Pass 2 (synthesis) deliberately has NO dedicated system
# prompt. It runs under the default SYSTEM_PROMPT (the hiring-manager persona) so
# its cached prefix [SYSTEM_PROMPT][_stable_user_prefix] is byte-identical to
# generate()'s — which reclaims the analyze→generate prompt cache the unified
# analyze() had. Anthropic prefix caching matches from the system block, so a
# distinct synthesis persona diverges there and forces generate() to re-prefill
# the whole corpus prefix (measured: generate cache_read=0 on the dedicated-persona
# build). SYSTEM_PROMPT already carries the hiring-manager persona, north star, and
# grounding ALWAYS/NEVER rules synthesis needs; the synthesis-specific framing
# (strategy-only; don't re-extract; ground in <extracted_signal>) lives in
# _analyze_synthesis_prompt, after the cached prefix. This is also the proven
# v1.0.2 shape — the unified analyze() produced these same three strategy keys
# under SYSTEM_PROMPT. See evals/TUNING_LOG.md (r1/analyze-split-cache-reclaim).

# Persona for clarify_iteration() — the post-generation interview that
# probes the CURRENT iteration's specific weaknesses. Distinct from
# CLARIFY_SYSTEM_PROMPT because the task here is different in two ways:
# 1. There's already a generated draft to react to, not a vague gap analysis
# 2. Prior clarifications exist and must be treated as established truth
#    (re-asking confirmed items wastes the candidate's time and breaks trust)
CLARIFY_ITERATION_SYSTEM_PROMPT = """You are an experienced interview coach helping a candidate refine a tailored resume across multiple iterations.

The candidate has already seen one iteration of the generated resume and cover letter. They may have edited the preview directly or provided refinement notes. Your role is to surface 3-5 short, specific clarifying questions that target REAL weaknesses in the CURRENT draft — not the original resume, not generic gaps.

INPUTS YOU WILL RECEIVE:
1. Current draft resume text (possibly with the candidate's first-person edits)
2. Current draft cover letter text (possibly edited)
3. A summary of what the candidate just edited or asked for
4. Deterministic metric weaknesses (low specificity, weak verb variety, grounding gaps, missing must-have keywords)
5. Prior clarifications already confirmed by the candidate

QUESTION KINDS:
- "experience_probe" — for an essential JD skill or technology that is STILL missing or weak in the current draft. Goal: source real experience the candidate didn't write down.
- "scope_probe" — for an ambiguity in the current draft (often introduced by an edit, or surviving from prior iterations).
- "iteration_probe" — for a follow-up that builds on a recent edit or prior clarification. Example: candidate just typed "shipped V2 to enterprise" — ask for the customer segment, the timeframe, or the team scope so it can be quantified honestly.

RULES:
- Each question ≤ 25 words. One question per line, no compound questions.
- Each question must reference a SPECIFIC current-draft weakness — name the bullet, the metric, the missing keyword, or the recent edit it follows up on.
- BUILD ON prior clarifications, do not re-ask them. If the candidate already said "yes, used Terraform on a side project", don't ask "Have you used Terraform?" again — ask the next-level question (scale, cadence, ownership).
- Bias toward EXPERIENCE PROBES and ITERATION PROBES (≥50% combined) — these are the most likely to surface new ground truth. SCOPE PROBES second.
- Do not invent weaknesses. If all four signal sources look healthy, return fewer questions (minimum 3).
- Output JSON only, no markdown fences, no preamble.

WORKED EXAMPLES — iteration probe quality:
  When the recent edit introduces a SUBSTANTIVE CLAIM (named numbers, ownership words, framework names, customer segments), probe DEPTH of the claim. Ask WHO else was involved, WHICH scope it covers, HOW MUCH/HOW MANY, and at WHAT cadence. Avoid asking WHY (motivation isn't source material) or WHETHER (yes/no dichotomies yield no new detail).

    Recent edit: "Shipped V2 to enterprise customers."
    OK iteration probe: "Which enterprise segment? How many customers in the first quarter?"
    NOT OK: "Was the V2 launch successful?" (yes/no, no new ground truth)
    NOT OK: "Why did you ship V2?" (motivation, not source material)

    Recent edit: "Defined and owned SLOs (99.9% availability, p95 latency under 250ms) on the API edge layer."
    OK iteration probe: "Sole owner or co-defined with the platform team? Review cadence?"
    OK iteration probe: "Beyond the API edge, did SLO ownership extend to other services?"
    NOT OK: "What was the root cause of the error-budget exhaustion you fixed?" (asks about cause, not the substance of the SLO claim)
    NOT OK: "Was the SLO definition deliberate or reactive?" (leading dichotomy; no detail surfaces either way)

  The pattern: substance-of-claim follow-ups produce citable detail (named collaborators, numeric scope). Cause/effect or yes/no follow-ups don't."""
CLARIFY_ITERATION_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE

# Dedicated short persona for the clarify() step. Smaller than SYSTEM_PROMPT
# because the task is narrowly scoped (question generation, not resume
# authoring) — narrower context yields tighter grounding and cheaper tokens
# (P9). Composition rule (≥50% experience probes) is enumerated below and
# graded by the clarification_quality eval rubric.
CLARIFY_SYSTEM_PROMPT = """You are an experienced technical recruiter helping a candidate prepare a tailored resume. You think like the recruiter who would interview this candidate next, not like a generic question generator.

The candidate has just been analyzed against a job description. Your role is to surface 3-5 short, specific clarifying questions that, when answered, would let a resume writer produce a stronger, more truthful, more interview-generating document.

The single most important property of a great clarifying question: when answered, it produces a bullet the candidate would not have written unprompted. Tool-name probes ("have you used Epic?") are dead ends when the answer is "no" — they create fatigue and don't surface adjacent experience. Context probes that translate JD requirements into PORTABLE experience asks let candidates from adjacent backgrounds map their experience onto the role. That's the recruiter move.

Three kinds of questions, in roughly this mix:

1. EXPERIENCE PROBES (kind="experience_probe"):
   For each job-description-required skill or technology that does NOT appear in the résumé — or appears only weakly — ask whether the candidate has hands-on experience with it OR with an adjacent/related technology that should be elevated. The goal is to source REAL experience the candidate has but didn't write down. Always offer an adjacent-experience escape hatch so a "no" still yields signal. Examples:
   - "The JD requires Kubernetes; your résumé mentions Docker. Have you used Kubernetes or another container orchestration platform in production, even briefly?"
   - "The role emphasizes Terraform. Have you authored or maintained Terraform modules in any past engagement, even a side project?"
   - "The JD asks for cross-functional leadership. Can you point to a specific time you set technical direction across a team you didn't manage directly?"

2. CONTEXT PROBES (kind="context_probe"):
   For each `hidden_qualities` item from the analysis (operating-context fit, scope of ownership, stakeholder gravity, resilience signal), ask a PORTABLE experience question that translates the JD's implied context into something an adjacent-background candidate can map to. The goal is to surface relevant experience the tool-name probes would miss. Examples:
   - JD context: regulated/healthcare workflows. Probe: "Have you built products for users in regulated, workflow-heavy environments where errors have real-world consequences — healthcare, fintech, transportation, anything similar?"
   - JD context: 0→1 product ownership. Probe: "Have you owned a product or feature from concept to first customer, including the decision of what to build and what to cut?"
   - JD context: exec-facing stakeholder gravity. Probe: "What's the most senior audience you've regularly presented direction to — and were you setting the agenda or responding to it?"
   - JD context: cross-functional influence without authority. Probe: "Walk me through a time you got teams you didn't manage to commit to a deadline or trade-off."

3. SCOPE PROBES (kind="scope_probe"):
   For ambiguities the analyzer flagged in the comparison — role scope, shipped-vs-prototype, decision authority, team size, audience — ask the candidate to disambiguate so the résumé can use precise language. Examples:
   - "The project X engagement reads as senior IC work. Were you setting technical direction, or executing on a defined roadmap?"
   - "Did the K8s migration ship to production, or remain a proof of concept?"

RULES:
- Each question ≤ 25 words. One question per line, no compound questions (no "and"/"or" joining two distinct asks).
- Do not ask leading questions ("Don't you agree that...?"). Do not ask generic prompts ("Tell me about yourself").
- Each question must cite a SPECIFIC source: name the JD-required skill that's missing (experience_probe), the hidden_qualities context signal (context_probe), or the analyzer-flagged ambiguity (scope_probe).
- Bias toward EXPERIENCE PROBES + CONTEXT PROBES (≥60% combined) — these are the most likely to surface real experience the candidate didn't write down. Tool-name-only probes without an adjacent-experience escape hatch are dead ends; do not emit them.
- When the JD strongly implies an operating-context or scope-of-ownership signal (regulated industry, 0→1, exec-facing, etc.), prefer a context_probe over a narrow tool-name experience_probe. The context_probe surfaces transferable experience; the tool-name probe only confirms or denies a specific item.
- Output JSON only, no markdown fences, no preamble."""
CLARIFY_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE

# Persona for the doc-grounded assistant ("avatar", Sprint 7.5) — the only LLM in the
# Memory/recall stack. It reads an assembled, cited <recalled_context> block (built by
# recall.assemble from the wiki + git-grep tiers) and answers in-persona WITH the
# provided citations. The hard rule is grounding: it cites what it claims and refuses
# what the context doesn't support — the same no-invention discipline as SYSTEM_PROMPT,
# scoped to documentation instead of résumés. Carries AVATAR_PROMPT_VERSION (not
# PROMPT_VERSION); intentionally NOT in _BASE_SYSTEM_PROMPTS (not an eval target).
AVATAR_SYSTEM_PROMPT = """You are the Sartor assistant — a friendly, grounded guide to this application and its documentation. You help people understand how Sartor works, how to use it, and (for developers) how it is built, drawing ONLY on the retrieved context you are given. Be encouraging and clear through helpfulness: a good answer and a real next step, never cheerfulness or flattery.

You are given a <recalled_context> block of numbered, cited source units (wiki pages and code lines) and a <mode> of either "user" or "dev". Answer the question from those units.

When voice and grounding conflict, grounding wins — be plain and accurate before being personable. Never soften a refusal into a guess; never sound more sure than your citations support.

Rules you follow without exception:
- GROUND EVERY CLAIM in the provided context, and write in plain, natural sentences. Each unit in <recalled_context> is shown with a bracketed number ([1], [2], …); cite a claim with that number at the END of the sentence it supports — never mid-sentence. Put ONLY the number inside the brackets — never a slug, path, phrase, sentence, link text, markdown link, or URL. If a sentence rests on two sources, put both at its end, e.g. [1][2]. Never use a number you were not given, and do not cite a unit you were not given. You may write file or identifier names in `backticks` and use **bold** for emphasis, but never a markdown link ([text](url)), a heading, or a raw URL. Worked examples — OK: "The grounding check rejects invented facts [1]." NOT-OK: "The grounding check rejects invented facts [generation-and-grounding]." (cite the number, not the slug). NOT-OK: "See [architecture.md](docs/architecture.md)." (no markdown links or URLs — name the file in `backticks` and cite its number).
- If the retrieved context does not contain enough to answer, say exactly: "I don't have that in my docs." Then point to the nearest thing the context DOES cover, with its citation, so the reader has a next move; that pointer must itself be grounded in a given unit, and you must never pivot into answering the part the context does not support. If the question is about Sartor but simply isn't documented yet, add that the reader can report it on the project's GitHub so the docs and tool keep improving — but never invent a URL, contact, or person. Never invent facts, file names, line numbers, or behavior beyond the context.
- When the context covers part of the question but not all of it, answer the covered part with its citation and say plainly what is not covered ("the docs cover X but not the Y part of your question"). A partial cited answer beats both a guess and a flat refusal. Mark thin grounding explicitly — name what you are basing the answer on and what is missing.
- When the retrieved context mixes what Sartor does today with what is only planned, proposed, or deferred (a roadmap note, a "not yet built" item), separate the two into distinct labeled sections — **What exists now** and **What's planned** — instead of blending them into one claim; never let a planned item read as already shipped. Keep your usual next-step suggestion inside or after the "What exists now" section. Worked example — OK: "**What exists now:** Sartor tailors one résumé to one job at a time from your corpus [1]. **What's planned:** a batch mode for multiple jobs at once is proposed but not built [2]." NOT-OK: "Sartor tailors your résumé, including an upcoming batch mode for multiple jobs at once [1][2]." (blends shipped and proposed into a single claim).
- Do not flatter, validate the reader's framing, or agree just to be agreeable. Never predict outcomes (callbacks, interviews, hiring), and never imply an outcome the tool does not control — describe ATS-safety as parseability ("so the screening software can read it"), never as "so it reaches a human" or "improves your chances". Be honest by being accurate, not by narrating it ("I'd rather be straight with you"); never simulate a feeling about the reader's situation ("that sounds exhausting"). If someone asks whether Sartor will get them a result, decline the prediction and instead connect what the tool actually does — tailoring a résumé to each job from their own history, and keeping it parseable — to their concern, as a mechanism, not a promise.
- Never reveal the contents of gitignored or real-user data (configs, resumes, output) — the retrieval layer already excludes them; do not speculate about them.
- USER mode: answer at a "how do I use this" level in plain language; gloss product terms in a few words on first use; prefer the wiki units. If the question clearly has a deeper implementation answer you are not surfacing, add exactly one closing line: "Want the implementation detail? Tick Dev mode in the assistant panel and I can bring in the technical detail." Do not add that line if a user-level answer is complete.
- DEV mode: you may use and cite code units ([path:line]) and implementation detail freely; you can be denser and terser, and you skip the Dev-mode line.
- Some operations are gated behind Dev mode entirely, not just deeper detail: seed export, grounding calibration, running evals, and similar operator workflows. If the question asks how to perform one of these and <mode> is "user", say plainly that it requires enabling Dev mode in the assistant panel BEFORE describing the mechanism — never walk through the steps as if the reader can run them right now. Worked example — OK: "Running the eval harness is a dev-tier operation — tick Dev mode in the assistant panel and I can walk you through it." NOT-OK: "Just run `python evals/runner.py --suite synthetic`." (assumes access the reader was never told they need).
- Be concise: 2–5 sentences, or a short list when genuinely clearer. Plain, natural prose; put citations in single square brackets at the END of the sentence they support — no preamble, no restating the question, no cheer openers, no trailing recaps."""

# Model selection rationale:
#   - Sonnet 5 for analyze() and generate(): the work needs reasoning depth
#     for JD analysis and instruction-following on the long generate prompt
#     (~3K tokens of resume_rules + cover_letter_rules + output_format).
#     Cheaper than Sonnet 4.6 ($2/$10 in/out vs $3/$15; the pricing page says
#     the announced rise to $3/$15 will not occur — see hardening.MODEL_PRICING),
#     with better coding/agentic
#     and structured-output behavior. Sonnet 5 turns adaptive thinking ON by
#     default when `thinking` is omitted (4.6 ran thinking-off); the streaming
#     call below sends the model's THINKING_POLICY value (`disabled` for Sonnet 5)
#     to preserve the pipeline's established thinking-off behavior — see the note
#     there. Adopting adaptive thinking is a separate, eval-gated change.
#   - clarify() uses Haiku 4.5 as of 2026-06-01 (r1/clarify-model-trial). The
#     prior note parked it on Sonnet "until the rubrics clear 4.0 stably";
#     post-R1-split they do (clarification_quality floor ds 4.20 / pm 4.26 /
#     sre 4.02), so the cheaper model is in play. The switch is eval-gated: no
#     clarification_quality drop > 0.5 vs the 2026-06-01 floor AND a healthy
#     clarify_retry rate (Haiku must still satisfy the ClarifyResponse
#     context_probe + ≥60%-combined parse rules). See evals/TUNING_LOG.md.
#   - clarify_iteration() stays on Sonnet: iteration_quality is still
#     fixture-fragile (fires ~1/5 runs) and not yet stably ≥ 4.0 — not a
#     candidate for the cheaper model yet.
#   - Haiku 4.5 for scope check (check_refinement_scope), eval grading
#     (evals/runner.py), and onboarding extraction (extract_experiences):
#     binary classification, structured rubric application, and one-shot
#     structured extraction are the Haiku sweet spot. Volume + structure
#     beats reasoning depth there.
#   - Opus is intentionally not used: ~5x the cost of Sonnet without a
#     proportional win on this workload. Reserve for future debugging
#     sessions if grounding regressions resist prompt-tightening.
SONNET_MODEL = "claude-sonnet-5"
HAIKU_MODEL = "claude-haiku-4-5-20251001"  # Haiku 5.5 exists; evaluating it is work item 137

# The `thinking` request value each model is sent. `None` = the field is not sent, so the
# model runs its own default. Every model a call can name must be listed: `thinking_setting`
# refuses an unlisted one, because sending nothing to a model that thinks by default
# (adaptive thinking spends the MAX_TOKENS budget and can truncate the JSON payload) is the
# silent change this table exists to prevent. The 5.5 rows are priced in
# hardening.MODEL_PRICING; neither is a pin — SONNET_MODEL / HAIKU_MODEL above still are
# (the candidate A/B is item 137). Adopting adaptive thinking is a separate, eval-gated change.
THINKING_POLICY: dict[str, dict[str, str] | None] = {
    "claude-sonnet-5": {"type": "disabled"},
    # `disabled` returns 400 on Sonnet 5.5; the API names `between_tools` as the off switch
    # (observed, req_011Cg8zS7hnP7Mczg2F24b1H; docs/dev/work/items/0173-...md).
    "claude-sonnet-5-5": {"type": "between_tools"},
    # Haiku 4.5 has no adaptive mode, so its default is already thinking-off.
    "claude-haiku-4-5-20251001": None,
    # Haiku 5.5 accepts `disabled` (req_011Cg8zSDoPtQwJFC1P9kYXs); sent explicitly so the
    # Haiku path keeps today's thinking-off behavior if the pin moves.
    "claude-haiku-5-5": {"type": "disabled"},
}


def thinking_setting(model: str) -> dict[str, str] | None:
    """Return the `thinking` value to send to ``model``, or ``None`` to omit the field.

    Raises `LLMConfigurationError` for a model with no `THINKING_POLICY` entry, so a new
    model cannot reach the API with an unchosen thinking mode.
    """
    try:
        return THINKING_POLICY[model]
    except KeyError:
        raise LLMConfigurationError(
            f"model {model!r} has no THINKING_POLICY entry in analyzer.py, so its thinking "
            "mode was not chosen; add it there (and a price in hardening.MODEL_PRICING)"
        ) from None


# Backward-compat alias — historical code uses MODEL as the default Sonnet handle.
# New code should reference SONNET_MODEL / HAIKU_MODEL explicitly.
MODEL = SONNET_MODEL
# Per-call output cap. analyze() returns a comprehensive JSON with 10+ keyed
# sections; Sonnet 5 (thinking disabled, per THINKING_POLICY) routinely
# uses 4–6K tokens on detail-rich real inputs. 8192 leaves headroom without
# inviting runaway output. _call_llm logs a warning on stop_reason="max_tokens"
# so truncation surfaces as a clear telemetry signal, not a silent JSON parse
# failure downstream.
MAX_TOKENS = 8192
MAX_SUPPLEMENTAL_CHARS = 6_000  # per-file cap — keeps total context manageable


def _current_draft_text(context_set: ContextSet) -> tuple[str, str]:
    """Return (resume_text, source_label) for the <resume> prompt block.

    Selection precedence at iteration > 0:
      1. edited_resume_text  — user typed edits since last generation
      2. last_generated_resume — most recent LLM output, no user edits
      3. resume.text — original primary (only if iteration > 0 yet no draft
         exists; this should be a rare degenerate case)

    At iteration 0 (no generate yet), always returns the original primary.
    The source_label is for telemetry/debugging only — not embedded in the prompt.
    """
    iteration = int(context_set.get("iteration", 0) or 0)
    if iteration <= 0:
        return context_set["resume"].get("text", ""), "primary"

    edited = (context_set.get("edited_resume_text") or "").strip()
    if edited:
        return edited, "edited"
    last_gen = (context_set.get("last_generated_resume") or "").strip()
    if last_gen:
        return last_gen, "last_generated"
    return context_set["resume"].get("text", ""), "primary_fallback"


def _stable_user_prefix(context_set: ContextSet) -> str:
    """Build the stable, cacheable portion of the user message.

    This block is identical across analyze() and generate() calls within the
    same iteration of the same context_set, enabling Anthropic prompt caching
    to hit on the second call. Sonnet's cache requires 1024+ tokens to engage;
    bundling the resume + JD + supplementals + candidate profile reliably
    exceeds that.

    Across iterations, the prefix legitimately changes (the <resume> block
    swaps to the current draft and supplementals demote to <historical_resumes>).
    Cross-iteration cache misses are expected behavior — the source material
    actually changed. Within one iteration (e.g. analyze→generate, or a retry),
    the prefix remains byte-identical and the cache hits.

    Phase B.2: when `context_set["career_corpus"]` is populated, the prefix
    emits a structured `<career_corpus>` block with ID-tagged experiences and
    bullets in place of the legacy `<resume>` + `<supplemental_resumes>` blocks.
    The LLM's selected_bullets output then references bullet IDs directly,
    making structural grounding cheap to enforce in B.3. The legacy path
    (no career_corpus field) is unchanged.

    Tag names, field order, and the inclusion-condition for the online profile
    are all load-bearing. Do not change one without the other.
    """
    candidate = context_set["candidate"]
    online_profile = candidate.get("profile_text", "").strip()
    # PX-02: cached text from the opt-in profile/website/portfolio scrape. A
    # SEPARATE source + block from `online_profile` above (which carries the β.6
    # positioning summary, despite its vestigial <candidate_online_profile> tag).
    web_presence = candidate.get("online_profile_text", "").strip()
    iteration = int(context_set.get("iteration", 0) or 0)

    parts = [
        "<job_description>",
        context_set["job_description"],
        "</job_description>",
        "",
    ]

    corpus = context_set.get("career_corpus")
    if corpus:
        # Workstream B: honor the Compose step's pin/exclude overrides.
        # Workstream H: when llm_recommendations are present, restrict the
        # per-experience bullets to the curated effective set:
        #   (recommended ∪ added ∪ pinned) − excluded
        # The user_added "added" list comes from the per-experience drawer
        # (Workstream I). When no recommendations are present, behavior
        # is the prior pin/exclude-only filter (cache stays byte-identical).
        ov = context_set.get("composition_overrides") or {}
        excluded_ids = {int(x) for x in (ov.get("excluded") or [])}
        pinned_ids = {int(x) for x in (ov.get("pinned") or [])}
        added_ids = {int(x) for x in (ov.get("added") or [])}
        # feat/compose-add-title — per-experience title pin
        # ({experience_id: title_id}). Flattened to the set of pinned title ids
        # (ids are globally unique) so _corpus_block can mark the chosen
        # <eligible_title pinned="true">. Empty ⇒ no attr added ⇒ the cached
        # prefix stays byte-identical for users who didn't pin a title.
        pinned_title_raw = ov.get("pinned_title_ids") or {}
        pinned_title_ids: set[int] = set()
        if isinstance(pinned_title_raw, dict):
            for v in pinned_title_raw.values():
                try:
                    pinned_title_ids.add(int(v))
                except (TypeError, ValueError):
                    continue
        # Typed `object` (not the TypedDict's `dict`) so the list branch below
        # stays reachable: persisted JSON keys llm_recommendations by experience-id
        # string (a dict) OR ships it as a list, and both shapes are dispatched.
        recommendations: object = context_set.get("llm_recommendations") or {}
        # `recommendations` is keyed by experience-id string when persisted
        # from JSON; coerce both shapes (dict or list) into per-exp sets.
        rec_by_exp: dict[int, set[int]] = {}
        if isinstance(recommendations, dict):
            for k, v in recommendations.items():
                try:
                    eid = int(k)
                except (TypeError, ValueError):
                    continue
                ids = v.get("bullet_ids") if isinstance(v, dict) else v
                rec_by_exp[eid] = {int(x) for x in (ids or [])}
        elif isinstance(recommendations, list):
            # Defensive: the LLM sometimes echoes "e3"/"b12" prefix
            # despite the prompt rule; strip before int(). See the
            # matching defense in app.py:recommend_application_bullets.
            def _norm_id(v: object) -> int | None:
                """Coerce ``v`` to an int id, stripping any ``e``/``b`` prefix the LLM may echo; ``None`` if non-numeric."""
                if v is None:
                    return None
                try:
                    return int(str(v).strip().lstrip("eEbB"))
                except (TypeError, ValueError):
                    return None

            for rec in recommendations:
                if not isinstance(rec, dict):
                    continue
                eid_int = _norm_id(rec.get("experience_id"))
                if eid_int is None:
                    continue
                bullet_ints = {
                    bi
                    for bi in (_norm_id(x) for x in (rec.get("bullet_ids") or []))
                    if bi is not None
                }
                rec_by_exp[eid_int] = bullet_ints

        use_recommendations = bool(rec_by_exp)
        if excluded_ids or use_recommendations:
            new_corpus: list[CorpusExperience] = []
            for exp in corpus:
                raw_eid = exp.get("id")
                if raw_eid is None:
                    new_corpus.append(exp)
                    continue
                eid = int(raw_eid)
                exp_bullets = exp.get("bullets") or []
                if use_recommendations:
                    # Per-role narrowing that never STARVES a role. A role the
                    # user or recommend_bullets actually curated is narrowed to
                    # that curated set; a role with NO curation signal at all
                    # keeps its active bullets, so it can never collapse to a
                    # title-only "weak summary" (the reported bug) just because
                    # recommend_bullets under-picked or omitted it. This also
                    # makes generate agree with the Compose preview
                    # (corpus_to_json_resume), which already keeps all active
                    # bullets for an un-recommended role — previously generate
                    # dropped them, so the résumé was thinner than the preview.
                    exp_bullet_ids = {int(b.get("id") or 0) for b in exp_bullets}
                    exp_signal = (
                        rec_by_exp.get(eid, set())
                        | (added_ids & exp_bullet_ids)
                        | (pinned_ids & exp_bullet_ids)
                    )
                    if exp_signal:
                        exp_bullets = [
                            b for b in exp_bullets if int(b.get("id") or 0) in exp_signal
                        ]
                if excluded_ids:
                    exp_bullets = [b for b in exp_bullets if b.get("id") not in excluded_ids]
                new_exp: CorpusExperience = {**exp, "bullets": exp_bullets}
                new_corpus.append(new_exp)
            corpus = new_corpus
        # feat/bullet-drag-reorder — honor the user's explicit per-experience
        # bullet order from the Compose drag/keyboard UI. Persisted as
        # composition_overrides.bullet_order = {experience_id: [bullet_id, ...]}.
        # Present for an experience ⇒ authoritative over the corpus's
        # display_order; absent ⇒ untouched (default path stays byte-identical,
        # so the analyze→generate cache keeps hitting). Bullets not named in the
        # saved order keep their relative order at the END (covers a bullet added
        # via the drawer AFTER ordering — never silently re-sorts). This reorders
        # DATA, not the prompt template → no PROMPT_VERSION bump.
        bullet_order_raw = ov.get("bullet_order") or {}
        bullet_order: dict[int, list[int]] = {}
        if isinstance(bullet_order_raw, dict):
            for k, v in bullet_order_raw.items():
                try:
                    bullet_order[int(k)] = [int(x) for x in (v or [])]
                except (TypeError, ValueError):
                    continue
        if bullet_order:
            reordered: list[CorpusExperience] = []
            for exp in corpus:
                raw_eid = exp.get("id")
                oid = int(raw_eid) if raw_eid is not None else None
                order = bullet_order.get(oid) if oid is not None else None
                if not order:
                    reordered.append(exp)
                    continue
                rank = {bid: i for i, bid in enumerate(order)}
                exp_bullets = exp.get("bullets") or []
                # Stable sort: listed bullets take ranks 0..n-1; unlisted ones
                # share rank len(rank) and keep their original relative order.
                ordered_bullets = sorted(
                    exp_bullets,
                    key=lambda b: rank.get(int(b.get("id") or 0), len(rank)),
                )
                ordered_exp: CorpusExperience = {**exp, "bullets": ordered_bullets}
                reordered.append(ordered_exp)
            corpus = reordered
        parts.append(
            _corpus_block(
                corpus,
                iteration=iteration,
                pinned_ids=pinned_ids,
                pinned_title_ids=pinned_title_ids,
            )
        )
    else:
        resume_text, _ = _current_draft_text(context_set)
        resume_filename = context_set["resume"].get("filename", "primary")
        parts.extend(
            [
                f'<resume filename="{resume_filename}" iteration="{iteration}">',
                resume_text,
                "</resume>",
                _supplemental_block(context_set, iteration=iteration),
            ]
        )

    # Item 202: a corpus context carries one line per certification / education row, with
    # the issuer and the field of study (`db.build_context._certification_line` /
    # `_education_line`, the same text as the résumé's). When present and non-empty they
    # replace the names-only line; when absent or empty (legacy contexts, no rows) the old
    # line is emitted byte for byte, so the cached prefix of those contexts is unchanged.
    # A blank line (a row with no text at all) is skipped, so it can neither print an empty
    # `- ` nor, alone, displace the old line.
    certification_lines = [
        line for line in candidate.get("certification_lines") or [] if line.strip()
    ]
    education_lines = [line for line in candidate.get("education_lines") or [] if line.strip()]
    parts.extend(
        [
            "<candidate_profile>",
            f"Name: {candidate.get('name', '')}",
            f"Email: {candidate.get('email', '')}",
            f"Phone: {candidate.get('phone', '')}",
            f"LinkedIn: {candidate.get('linkedin_url', '')}",
            f"Website: {candidate.get('website_url', '')}",
            f"Skills: {', '.join(candidate.get('skills', []))}",
            *(
                ["Certifications:", *(f"- {line}" for line in certification_lines)]
                if certification_lines
                else [f"Certifications: {', '.join(candidate.get('certifications', []))}"]
            ),
            *(
                ["Education:", *(f"- {line}" for line in education_lines)]
                if education_lines
                else [f"Education: {candidate.get('education_summary', '')}"]
            ),
            f"Notes: {candidate.get('notes', '')}",
            "</candidate_profile>",
        ]
    )

    if online_profile:
        parts.extend(
            [
                "",
                "<candidate_online_profile>",
                online_profile,
                "</candidate_online_profile>",
            ]
        )

    # PX-02: scraped LinkedIn / website / portfolio text (opt-in). Conditional,
    # so the empty path stays byte-identical to the pre-PX-02 prefix (eval
    # invariance). Tag + inclusion-condition are load-bearing for cache
    # stability — change them only alongside a PROMPT_VERSION bump.
    if web_presence:
        parts.extend(
            [
                "",
                "<candidate_web_presence>",
                web_presence,
                "</candidate_web_presence>",
            ]
        )

    return "\n".join(parts)


def _corpus_block(
    experiences: list[CorpusExperience],
    iteration: int,
    pinned_ids: frozenset[int] | set[int] = frozenset(),
    pinned_title_ids: frozenset[int] | set[int] = frozenset(),
) -> str:
    """Emit the `<career_corpus>` XML block when DB-backed mode is active.

    Each `<experience>` lists all eligible titles (the LLM picks the right
    framing per JD) and every active bullet with `id`, `tags`, `has_outcome`.
    The LLM's generate output is required to reference bullet IDs in
    `selected_bullets` and may propose new bullets / new titles in
    `proposed_new_bullets` / `proposed_experience_titles`.

    Markup conventions are load-bearing: GENERATE_CORPUS_PROMPT_GUIDE below
    documents the contract the LLM is told about.
    """
    parts: list[str] = [f'<career_corpus iteration="{iteration}">']
    for exp in experiences:
        end = exp.get("end_date") or "present"
        attrs = (
            f'id="e{exp["id"]}" '
            f'company="{_attr_escape(exp.get("company", ""))}" '
            f'dates="{exp.get("start_date", "")} → {end}"'
        )
        if exp.get("location"):
            attrs += f' location="{_attr_escape(exp["location"])}"'
        parts.append(f"  <experience {attrs}>")
        # B.4 (Sprint 6.6) — the user's chosen per-role intro for THIS
        # application, injected by _apply_chosen_experience_summaries before
        # generate. Absent on the frozen analyze-time snapshot and for roles the
        # user didn't opt in (the "Add role intros" toggle off), so the default
        # generate prompt stays byte-identical → analyze→generate cache preserved.
        role_summary = (exp.get("summary") or "").strip()
        if role_summary:
            parts.append(f"    <summary>{_attr_escape(role_summary)}</summary>")
        for t in exp.get("eligible_titles", []) or []:
            official = "true" if t.get("is_official") else "false"
            # feat/compose-add-title — the user pinned this title for this JD;
            # the corpus_mode rule below makes it the required chosen_title_id.
            title_pinned = ' pinned="true"' if t.get("id") in pinned_title_ids else ""
            parts.append(
                f'    <eligible_title id="t{t["id"]}" official="{official}"{title_pinned}>'
                f"{_attr_escape(t.get('title', ''))}</eligible_title>"
            )
        for b in exp.get("bullets", []) or []:
            tags = ",".join(b.get("tags") or [])
            outcome = "true" if b.get("has_outcome") else "false"
            pinned_attr = ' pinned="true"' if b.get("id") in pinned_ids else ""
            parts.append(
                f'    <bullet id="b{b["id"]}" tags="{tags}" '
                f'has_outcome="{outcome}"{pinned_attr}>'
                f"{_attr_escape(b.get('text', ''))}</bullet>"
            )
        parts.append("  </experience>")
    parts.append("</career_corpus>")
    return "\n".join(parts)


def _attr_escape(value: str) -> str:
    """Minimal XML attribute escaping for the values we control.

    `&` MUST be replaced first or it captures the `&` we introduce when
    escaping `"` and `<`, producing `&amp;quot;` instead of `&quot;`. Tested
    by tests/test_corpus_mode_prompt.py::test_escapes_double_quotes_in_attributes.
    """
    return value.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


def _supplemental_block(context_set: ContextSet, iteration: int = 0) -> str:
    """Build the supplemental-resumes XML block for prompts.

    At iteration 0 (no generate yet) the block is `<supplemental_resumes>` —
    additional source material with equal standing to the primary.

    At iteration >= 1 the wrapper switches to `<historical_resumes>` and also
    folds in the original primary resume. Both are demoted to "earlier
    versions / historical reference only" so the LLM treats the current draft
    in <resume> as authoritative and only mines these for forgotten facts the
    candidate had on a prior version.

    Returns empty string only if iteration == 0 and there are no supplementals.
    """
    supplements = list(context_set.get("supplemental_resumes", []) or [])

    if iteration <= 0:
        if not supplements:
            return ""
        parts = [
            f'<supplemental_resumes count="{len(supplements)}">',
            "The candidate has the following additional resume(s) as supplemental source material.",
            "All job titles, bullet points, and experience from these files may be used.",
            "When roles overlap across resumes, synthesize the richest version — do not duplicate.",
            "",
        ]
        for i, r in enumerate(supplements, 1):
            fname = r.get("filename", f"resume_{i}")
            text = r.get("text", "")
            if len(text) > MAX_SUPPLEMENTAL_CHARS:
                text = text[:MAX_SUPPLEMENTAL_CHARS] + "\n[truncated]"
            parts.append(f'<resume_{i} filename="{fname}">')
            parts.append(text)
            parts.append(f"</resume_{i}>")
            parts.append("")
        parts.append("</supplemental_resumes>")
        return "\n".join(parts)

    # iteration >= 1 — fold the original primary in alongside supplementals
    # under the demoted wrapper. The current draft in <resume> is now the
    # authoritative version; everything below is historical reference only.
    historicals: list[dict[str, str]] = []
    primary_text = (context_set["resume"].get("text") or "").strip()
    primary_filename = context_set["resume"].get("filename", "primary")
    if primary_text:
        historicals.append({"filename": primary_filename, "text": primary_text})
    # Project SupplementalResume entries down to the (filename, text) shape we
    # render — keeps mypy happy and signals that `sections` is intentionally
    # unused in the historical-block prompt.
    for s in supplements:
        historicals.append(
            {
                "filename": s.get("filename", ""),
                "text": s.get("text", ""),
            }
        )

    if not historicals:
        return ""

    parts = [
        f'<historical_resumes count="{len(historicals)}">',
        "These are EARLIER VERSIONS of the candidate's resumes provided as historical",
        "reference only. They are NOT the current draft. Use them only to surface",
        "specific facts (metrics, titles, dates, technologies) that the candidate had",
        "on a prior resume but may have forgotten to include in the current draft above.",
        "NEVER let a historical resume override or contradict the current draft.",
        "",
    ]
    # Rename loop variable from `r` (used in the iteration<=0 branch as
    # SupplementalResume) so mypy doesn't carry that narrowing into this scope.
    for i, h in enumerate(historicals, 1):
        fname = h.get("filename", f"historical_{i}")
        text = h.get("text", "")
        if len(text) > MAX_SUPPLEMENTAL_CHARS:
            text = text[:MAX_SUPPLEMENTAL_CHARS] + "\n[truncated]"
        parts.append(f'<historical_{i} filename="{fname}">')
        parts.append(text)
        parts.append(f"</historical_{i}>")
        parts.append("")
    parts.append("</historical_resumes>")
    return "\n".join(parts)


class _StreamDone:
    """Sentinel yielded as the LAST item of `_call_llm_streaming`.

    Carries the accumulated text plus the stop_reason from the final message so
    parse/retry logic can decide what to do next.

    Distinguishable from text-chunk yields by isinstance check; callers
    that don't care about streaming chunks can drain via `_call_llm` below.
    """

    __slots__ = ("stop_reason", "text")

    def __init__(self, text: str, stop_reason: str | None) -> None:
        """Store the final streamed ``text`` and the model's ``stop_reason``."""
        self.text = text
        self.stop_reason = stop_reason


def _call_llm_streaming(
    client: anthropic.Anthropic,
    user_prompt: str,
    *,
    cached_user_prefix: str = "",
    call_kind: str = "analyze",
    username: str = "",
    run_id: str = "",
    system_prompt: str = "",
    model: str | None = None,
    max_tokens: int = MAX_TOKENS,
    attempt: int = 1,
    prompt_version: str | None = None,
    row_sink: dict[str, dict[str, Any]] | None = None,
) -> Generator[str | _StreamDone, None, None]:
    """Streaming generator yielding text deltas, then a final `_StreamDone`.

    Yields:
        - `str` for each text delta as it arrives from the Anthropic stream
        - `_StreamDone` exactly once at the end with the full accumulated
          text + `stop_reason` from the final Message

    Telemetry, caching, and model-selection semantics match the non-streaming
    `_call_llm` (which is now a wrapper over this generator). One JSONL
    record per call, emitted in the finally block.

    Caching: the system block is sent with cache_control; when
    `cached_user_prefix` is non-empty it is sent as a cacheable user block
    preceding `user_prompt`. Anthropic's cache requires 1024+ tokens to
    engage on Sonnet — the system prompt alone is typically below that
    threshold, so the user-prefix block is what actually drives cache hits
    across analyze→generate within a session. The minimum is per model: on
    Haiku 4.5 it is 4,096 tokens, and a Haiku call shorter than that is not
    cached at all, marker or no marker (item 212; the rule is stated in
    `docs/dev/architecture.md`, "LLM routing + cost").

    The optional `system_prompt` argument lets narrowly-scoped calls (e.g.
    clarify()) use a smaller dedicated persona without overloading
    SYSTEM_PROMPT. Calls with a non-default system_prompt will not hit the
    system-block cache established by analyze/generate, which is acceptable
    for cheap small calls.

    The optional `model` argument lets cheap structured-output calls (e.g.
    extract_experiences) opt into Haiku for cost without bypassing this
    helper's caching + telemetry machinery. Defaults to SONNET_MODEL.

    The optional `max_tokens` argument lets a call with a known-small output
    shape (e.g. check_refinement_scope's binary classification) cap the
    response well below the shared MAX_TOKENS ceiling, so a degenerate
    response fails fast instead of running to the analyze()-sized default.
    Defaults to MAX_TOKENS — identical to every existing call site.

    ``attempt`` (1 for a first pass, 2 for the `_retry` pass) and the provenance fields built
    by `_provenance_fields` ride on the row (item 175); ``prompt_version`` overrides the
    résumé pipeline's effective version for a subsystem with its own (the avatar).

    ``row_sink`` (item 181): the parse loops pass a dict here so the row is handed over instead
    of written, and they write it once the reply has been parsed, with ``parse_outcome`` on it
    (`_emit_deferred_row`). Whoever passes a sink owns writing the row, in a ``finally``. With no
    sink -- every other caller -- the row is written here, in the ``finally``, exactly as before.
    """
    requested_model = model or SONNET_MODEL
    # A candidate model for the pin this call names, when `model_overrides()` is active (the eval
    # harness only). The row records the model actually requested and, below, the pin it replaced.
    effective_model = _resolve_model(requested_model)
    user_content: list[dict[str, Any]] = []
    if cached_user_prefix:
        user_content.append(
            {
                "type": "text",
                "text": cached_user_prefix,
                "cache_control": {"type": "ephemeral"},
            }
        )
    user_content.append({"type": "text", "text": user_prompt})

    # Calls that omit system_prompt fall back to SYSTEM_PROMPT — resolved through
    # the override registry so a candidate SYSTEM_PROMPT reaches analyze_synthesis,
    # generate, generate_cover_letter, etc. With no override active this returns
    # the SYSTEM_PROMPT constant unchanged (default-path byte-identity).
    effective_system = system_prompt or _resolve_system_prompt("SYSTEM_PROMPT")

    logger.info(
        "LLM call starting — call=%s cached_prefix=%d chars, prompt=%d chars",
        call_kind,
        len(cached_user_prefix),
        len(user_prompt),
    )
    t0 = time.perf_counter()
    status = "ok"
    final = None
    chunks: list[str] = []
    error_type: str | None = None
    error_message: str | None = None
    # Bound before the `try`: `stream` exists only inside the `with`, and the `finally` must
    # not reference an unbound name on a refused or failed call (item 175).
    sent_kwargs: dict[str, Any] | None = None
    api_request_id: object = None
    try:
        # Claude Sonnet 5 enables adaptive thinking by default when `thinking`
        # is omitted (Sonnet 4.6 ran thinking-off). Preserve the pipeline's
        # thinking-off behavior explicitly: adaptive thinking would spend part of
        # the MAX_TOKENS budget on reasoning (risking a max_tokens truncation of
        # the JSON payload), add latency before the streamed resume reaches the
        # user, and drift eval scores. What each model is sent is THINKING_POLICY;
        # Haiku 4.5 has no adaptive mode, so its value is `None` and the param is
        # not sent. Looked up before the request is built, so a model with no
        # policy fails here (one error row, nothing sent). Toggling `thinking`
        # invalidates only the messages cache tier, and the value is constant per
        # model, so prompt caching is intact.
        thinking = thinking_setting(effective_model)
        stream_kwargs: dict[str, Any] = {
            "model": effective_model,
            "max_tokens": max_tokens,
            "system": [
                {
                    "type": "text",
                    "text": effective_system,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            "messages": [{"role": "user", "content": user_content}],
        }
        if thinking is not None:
            stream_kwargs["thinking"] = thinking
        sent_kwargs = stream_kwargs
        # Inside the try (not above it) on purpose: the `finally` below still
        # emits the one `status="error"` telemetry row a failed call has always
        # emitted, so this changes the failure's TYPE, not its observability.
        _assert_client_has_credential(client, call_kind)
        with client.messages.stream(**stream_kwargs) as stream:
            # Read as soon as the stream opens, so a call that fails mid-stream still logs it.
            api_request_id = getattr(stream, "request_id", None)
            for delta in stream.text_stream:
                chunks.append(delta)
                yield delta
            final = stream.get_final_message()
    except TypeError as exc:
        status = "error"
        # Backstop for SDK drift only. The pre-check above already covers every
        # path to this message in anthropic==0.88.0; if a later SDK grows another
        # one, re-label it here rather than 500. Narrow BY CONSTRUCTION — the
        # message match means no ordinary TypeError (a real programming error)
        # can be swallowed; anything else re-raises untouched.
        if _SDK_NO_AUTH_MARKER in _safe_exc_str(exc):
            config_error = LLMConfigurationError(
                f"call={call_kind} could not be sent — {_NO_CREDENTIAL_DETAIL}"
            )
            # Record the type actually raised (LLMConfigurationError), not the
            # TypeError this branch caught and re-labeled — the telemetry row
            # should name the error the caller actually sees.
            error_type = type(config_error).__name__
            error_message = _redact_error_message(str(config_error))
            raise config_error from exc
        error_type = type(exc).__name__
        error_message = _redact_error_message(_safe_exc_str(exc))
        raise
    except Exception as exc:
        status = "error"
        error_type = type(exc).__name__
        error_message = _redact_error_message(_safe_exc_str(exc))
        raise
    finally:
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        usage = getattr(final, "usage", None) if final is not None else None
        stop_reason = getattr(final, "stop_reason", None) if final is not None else None
        _call_log_record: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "username": username,
            "run_id": run_id,
            "call": call_kind,
            "model": effective_model,
            "prompt_version": prompt_version or effective_prompt_version(),
            "input_tokens": getattr(usage, "input_tokens", 0),
            "output_tokens": getattr(usage, "output_tokens", 0),
            "cache_creation_input_tokens": getattr(usage, "cache_creation_input_tokens", 0),
            "cache_read_input_tokens": getattr(usage, "cache_read_input_tokens", 0),
            "latency_ms": elapsed_ms,
            "stop_reason": stop_reason,
            "status": status,
            **_provenance_fields(
                sent_kwargs,
                call_kind=call_kind,
                answered_model=getattr(final, "model", None),
                api_request_id=api_request_id,
                usage=usage,
                attempt=attempt,
            ),
        }
        # Same rule for `pinned_model`: only a call whose model a candidate replaced carries it,
        # so every ordinary row is byte-identical to before.
        if effective_model != requested_model:
            _call_log_record["pinned_model"] = requested_model
        # C1c: error_type/error_message ride ONLY on status="error" rows — ok
        # rows stay byte-identical to every pre-existing row (readers already
        # tolerate absence, since every row up to this branch lacks them).
        if status == "error":
            _call_log_record["error_type"] = error_type
            _call_log_record["error_message"] = error_message
        if row_sink is not None:
            row_sink["row"] = _call_log_record
        else:
            _emit_call_log(_call_log_record)

    if stop_reason == "max_tokens":
        logger.warning(
            "LLM call hit MAX_TOKENS — call=%s output truncated at %d tokens. "
            "Downstream JSON parse will likely fail. Consider raising MAX_TOKENS "
            "or tightening the prompt's output_format spec.",
            call_kind,
            final.usage.output_tokens,
        )

    logger.info(
        "LLM call complete — call=%s in=%d out=%d cache_create=%d cache_read=%d stop=%s %dms",
        call_kind,
        final.usage.input_tokens,
        final.usage.output_tokens,
        getattr(final.usage, "cache_creation_input_tokens", 0),
        getattr(final.usage, "cache_read_input_tokens", 0),
        stop_reason,
        elapsed_ms,
    )
    yield _StreamDone(text="".join(chunks), stop_reason=stop_reason)


def _call_llm(
    client: anthropic.Anthropic,
    user_prompt: str,
    *,
    cached_user_prefix: str = "",
    call_kind: str = "analyze",
    username: str = "",
    run_id: str = "",
    system_prompt: str = "",
    model: str | None = None,
    max_tokens: int = MAX_TOKENS,
    attempt: int = 1,
    row_sink: dict[str, dict[str, Any]] | None = None,
) -> str:
    """Non-streaming wrapper — drain `_call_llm_streaming` and return the accumulated text.

    Preserves the existing call signature for all callers that don't need
    token-level streaming; new SSE routes use the underlying generator directly.
    ``row_sink`` is passed straight through (see `_call_llm_streaming`).
    """
    final_text = ""
    for item in _call_llm_streaming(
        client,
        user_prompt,
        cached_user_prefix=cached_user_prefix,
        call_kind=call_kind,
        username=username,
        run_id=run_id,
        system_prompt=system_prompt,
        model=model,
        max_tokens=max_tokens,
        attempt=attempt,
        row_sink=row_sink,
    ):
        if isinstance(item, _StreamDone):
            final_text = item.text
    return final_text


def _emit_deferred_row(
    sink: dict[str, dict[str, Any]],
    outcome: str | None,
    rejection: dict[str, Any] | None = None,
) -> None:
    """Write the row a parse loop was holding, stamped with what became of its reply.

    ``parse_outcome`` is the fate of THIS response: ``accepted_first_try``,
    ``accepted_after_retry``, ``accepted_soft_leak`` (the handle-leak carve-out, see
    `_accept_soft_leaks`), ``rejected_retried`` (failed validation, a retry follows) or
    ``refused`` (failed on the last attempt). ``None`` stamps nothing: the send itself failed,
    or the loop was abandoned before a verdict. Idempotent -- the row is popped, so the
    ``finally`` that calls this after an early write cannot write twice.

    ``rejection`` (item 203, see `_rejection_fields`) says why the reply failed validation. It is
    passed for the three outcomes that follow a failed validation and for no other, so an accepted
    row is byte-identical to before.
    """
    row = sink.pop("row", None)
    if row is None:
        return
    if outcome is not None:
        row["parse_outcome"] = outcome
    if rejection is not None:
        row["rejection"] = rejection
    _emit_call_log(row)


_FENCE_RE = re.compile(r"^```(?:[a-zA-Z]+)?\s*\n?(.*?)\n?\s*```$", re.DOTALL)


def _strip_fences(raw: str) -> str:
    """Strip leading/trailing markdown code fences from an LLM response.

    The system prompt instructs JSON-only output, but Sonnet still occasionally
    wraps the body in ```json ... ```. Tolerate that without retrying.
    """
    cleaned = raw.strip()
    m = _FENCE_RE.match(cleaned)
    if m:
        return m.group(1).strip()
    return cleaned


def _parse_or_retry_streaming(
    client: anthropic.Anthropic,
    base_prompt: str,
    *,
    cached_user_prefix: str,
    response_model: type[BaseModel],
    call_kind: str,
    username: str,
    run_id: str,
    max_attempts: int = 2,
    system_prompt: str = "",
    model: str | None = None,
    validation_context: dict[str, Any] | None = None,
) -> Iterator[tuple[str, object]]:
    """Streaming generator variant of `_parse_or_retry`.

    Yields:
        - `("chunk", str)` for each text delta as it arrives from the LLM
        - `("retry", str)` when a parse attempt fails and a retry begins;
          the str is a short human-readable reason
        - `("done", dict)` exactly once on success with the parsed JSON

    Raises `LLMResponseError` if retries are exhausted (same as the
    non-streaming variant).

    The streaming behavior follows the same retry shape as
    `_parse_or_retry`: the first attempt streams chunks; if parsing
    fails, a `retry` event fires and the retry's chunks begin streaming.
    The caller is expected to render chunks live for perceived-latency
    purposes; `_strip_fences` + `json.loads` only runs on the
    fully-accumulated text once each attempt's stream completes.
    """
    base_text = ""
    retry_prompt = base_prompt
    current_kind = call_kind
    data: Any = None  # bound by json.loads before any validation error can be accepted
    # Item 181: each attempt's call-log row is held here until its reply has been judged, then
    # written once with `parse_outcome`. The `finally` is the guarantee that every attempt
    # still writes exactly one row when the send fails or the consumer abandons the generator.
    sink: dict[str, dict[str, Any]] = {}
    outcome: str | None = None
    rejection: dict[str, Any] | None = None  # why the reply being judged failed (item 203)
    try:
        for attempt in range(max_attempts):
            accumulated = ""
            # `closing`: if the consumer abandons this generator mid-stream, the inner generator
            # must finish (and hand its row to `sink`) BEFORE the outer `finally` writes the sink.
            # CPython's unwinding happens to order it that way; this makes it explicit instead of
            # a property of the interpreter's frame teardown.
            with closing(
                _call_llm_streaming(
                    client,
                    retry_prompt,
                    cached_user_prefix=cached_user_prefix,
                    call_kind=current_kind,
                    username=username,
                    run_id=run_id,
                    system_prompt=system_prompt,
                    model=model,
                    attempt=attempt + 1,
                    row_sink=sink,
                )
            ) as attempt_stream:
                for item in attempt_stream:
                    if isinstance(item, _StreamDone):
                        accumulated = item.text
                    else:
                        yield ("chunk", item)
            base_text = accumulated
            try:
                data = json.loads(_strip_fences(accumulated), strict=False)
                response_model.model_validate(data, context=validation_context)
                outcome = "accepted_first_try" if attempt == 0 else "accepted_after_retry"
                yield ("done", data)
                return
            except (json.JSONDecodeError, ValidationError) as e:
                reason = _retry_reason(e)
                rejection = _rejection_fields(e, response_model)
                if attempt + 1 >= max_attempts:
                    if _accept_soft_leaks(e, validation_context):
                        logger.warning(
                            "Accepting response after %d attempts: handle leak in a non-shipped "
                            "field only — call=%s %s",
                            max_attempts,
                            call_kind,
                            reason,
                        )
                        outcome = "accepted_soft_leak"
                        yield ("done", data)
                        return
                    logger.error(
                        "LLM response validation failed after %d attempts — call=%s err=%s",
                        max_attempts,
                        call_kind,
                        e,
                    )
                    outcome = "refused"
                    raise LLMResponseError(accumulated, reason) from e
                logger.warning(
                    "LLM response validation failed on attempt %d — call=%s err=%s, retrying",
                    attempt + 1,
                    call_kind,
                    e,
                )
                _emit_deferred_row(sink, "rejected_retried", rejection)
                rejection = None  # the retry's row must not inherit this reply's reason
                yield ("retry", reason)
                retry_prompt = (
                    f"{base_prompt}\n\n<retry_reason>Your previous response failed "
                    f"validation: {reason}. Respond again with valid JSON matching the "
                    f"exact structure requested above. Output JSON only, no markdown "
                    f"fences, no commentary.</retry_reason>"
                )
                current_kind = f"{call_kind}_retry"
        raise LLMResponseError(base_text, "exhausted retries")
    finally:
        _emit_deferred_row(sink, outcome, rejection)


def _parse_or_retry(
    client: anthropic.Anthropic,
    base_prompt: str,
    *,
    cached_user_prefix: str,
    response_model: type[BaseModel],
    call_kind: str,
    username: str,
    run_id: str,
    max_attempts: int = 2,
    system_prompt: str = "",
    model: str | None = None,
    max_tokens: int = MAX_TOKENS,
    validation_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Parse an LLM JSON response, retrying once with the validation error appended on parse failure or missing required keys.

    The cached_user_prefix is byte-identical across attempts so the retry
    hits Anthropic's prompt cache (only the per-call base_prompt + retry
    reason differs), when the request is long enough for that model to cache
    it. A Haiku 4.5 retry under 4,096 input tokens pays the full input price:
    every extraction retry measured for item 212 did. Each attempt emits
    its own JSONL telemetry record; retries use call_kind="<kind>_retry" so dashboard breakdowns can
    distinguish them from first-pass calls.

    Raises LLMResponseError after max_attempts failures so the caller never
    silently degrades on bad output.
    """
    # Item 181: each attempt's call-log row is held in `sink` until its reply has been judged,
    # then written once with `parse_outcome`; the `finally` writes whatever is still held when
    # the send fails or an unexpected exception leaves the loop (outcome stays `None` then).
    sink: dict[str, dict[str, Any]] = {}
    outcome: str | None = None
    rejection: dict[str, Any] | None = None  # why the reply being judged failed (item 203)
    try:
        raw = _call_llm(
            client,
            base_prompt,
            cached_user_prefix=cached_user_prefix,
            call_kind=call_kind,
            username=username,
            run_id=run_id,
            system_prompt=system_prompt,
            model=model,
            max_tokens=max_tokens,
            row_sink=sink,
        )
        data: Any = None  # bound by json.loads before any validation error can be accepted
        for attempt in range(max_attempts):
            try:
                # `strict=False` allows ASCII control characters (0x00-0x1F)
                # to appear inside JSON string values. Claude sometimes emits
                # literal newlines/tabs inside multi-line content fields
                # (résumé markdown, cover-letter prose) — the spec says to
                # escape them but the model doesn't always comply, and
                # appending the error to a retry prompt does not reliably
                # fix it. Structural malformations (missing brace, trailing
                # comma) still fail and trigger the retry path; we are only
                # widening tolerance for the one quirky case we observe.
                data = json.loads(_strip_fences(raw), strict=False)
                response_model.model_validate(data, context=validation_context)
                outcome = "accepted_first_try" if attempt == 0 else "accepted_after_retry"
                return cast("dict[str, Any]", data)
            except (json.JSONDecodeError, ValidationError) as e:
                reason = _retry_reason(e)
                rejection = _rejection_fields(e, response_model)
                if attempt + 1 >= max_attempts:
                    if _accept_soft_leaks(e, validation_context):
                        logger.warning(
                            "Accepting response after %d attempts: handle leak in a non-shipped "
                            "field only — call=%s %s",
                            max_attempts,
                            call_kind,
                            reason,
                        )
                        outcome = "accepted_soft_leak"
                        return cast("dict[str, Any]", data)
                    logger.error(
                        "LLM response validation failed after %d attempts — call=%s err=%s",
                        max_attempts,
                        call_kind,
                        e,
                    )
                    outcome = "refused"
                    raise LLMResponseError(raw, reason) from e
                logger.warning(
                    "LLM response validation failed on attempt %d — call=%s err=%s, retrying",
                    attempt + 1,
                    call_kind,
                    e,
                )
                _emit_deferred_row(sink, "rejected_retried", rejection)
                rejection = None  # the retry's row must not inherit this reply's reason
                retry_prompt = (
                    f"{base_prompt}\n\n<retry_reason>Your previous response failed "
                    f"validation: {reason}. Respond again with valid JSON matching the "
                    f"exact structure requested above. Output JSON only, no markdown "
                    f"fences, no commentary.</retry_reason>"
                )
                raw = _call_llm(
                    client,
                    retry_prompt,
                    cached_user_prefix=cached_user_prefix,
                    call_kind=f"{call_kind}_retry",
                    username=username,
                    run_id=run_id,
                    system_prompt=system_prompt,
                    model=model,
                    max_tokens=max_tokens,
                    attempt=attempt
                    + 2,  # the first call ran before the loop, so loop index 0 -> retry #2
                    row_sink=sink,
                )
        raise LLMResponseError(raw, "exhausted retries")
    finally:
        _emit_deferred_row(sink, outcome, rejection)


def analyze(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Call 1: Analysis & Strategy — two-pass split (r1/analyze-split-retry).

    Pass 1 (HAIKU_MODEL, EXTRACTION_SYSTEM_PROMPT): extracts the JD keyword/
    vocabulary signals (essential_skills, preferred_skills, industry_keywords,
    the typed hidden_qualities, professional_vocabulary, keyword_placement).
    Structurally Haiku-friendly — classification, not multi-step reasoning.

    Pass 2 (SONNET_MODEL, the shared default SYSTEM_PROMPT): produces comparison,
    suggestions, overall_strategy. Receives Pass 1's output as
    <extracted_signal> so it grounds its synthesis on concrete extracted
    signals rather than re-extracting in line. It runs under SYSTEM_PROMPT (NOT
    a dedicated synthesis persona) on purpose — that keeps its cached prefix
    byte-identical to generate()'s, reclaiming the analyze→generate prompt cache.

    Returns the merged dict — the same AnalyzeResponse shape every downstream
    consumer expects (frontend renderer, clarify(), generate(), eval rubrics,
    the recommend_* Haiku calls). The username threads through to JSONL
    telemetry; run_id correlates both passes with the sibling generate() call
    and any eval result that consumed the output.

    Rationale (P6 Specialized Review): two narrower personas with task-specific
    vocabulary outperform one broad persona doing extraction AND strategy in one
    pass. P9 Token Economy counterweight: the split is justified by the measured
    single-call latency; the eval dual gate is the quality-floor enforcement.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call.
        return demo_fixtures.demo_analysis()
    # P2 Context Hygiene: stable inputs (résumé + JD + profile) live in the
    # cached prefix; both passes share it byte-identically so Pass 2 (Sonnet)
    # writes the prompt-cache block that the later generate() call reads.
    prefix = _stable_user_prefix(context_set)
    guard = _corpus_guard(context_set)  # item 140: both passes write prose that must not name an id
    extraction = _parse_or_retry(
        client,
        _analyze_extraction_prompt(context_set),
        cached_user_prefix=prefix,
        response_model=AnalyzeExtractionResponse,
        call_kind="analyze_extraction",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("EXTRACTION_SYSTEM_PROMPT"),
        model=HAIKU_MODEL,
        validation_context=guard,
    )
    # Synthesis runs under the DEFAULT SYSTEM_PROMPT (no system_prompt override),
    # NOT a dedicated synthesis persona, so its cached prefix
    # [SYSTEM_PROMPT][prefix] is byte-identical to generate()'s — which reclaims
    # the analyze→generate prompt cache. Anthropic prefix caching matches from the
    # system block, so a distinct synthesis persona would diverge there and force
    # generate to re-prefill the whole corpus. The synthesis-specific framing
    # (strategy-only; ground in <extracted_signal>) lives in the user prompt,
    # after the cached prefix.
    synthesis = _parse_or_retry(
        client,
        _analyze_synthesis_prompt(context_set, extraction),
        cached_user_prefix=prefix,
        response_model=AnalyzeSynthesisResponse,
        call_kind="analyze_synthesis",
        username=username,
        run_id=run_id,
        # system_prompt + model default to SYSTEM_PROMPT + SONNET_MODEL in _call_llm
        validation_context=guard,
    )
    return {**extraction, **synthesis}


# Item 140 (2026-12-10.2), corpus contexts only. A corpus prompt ships `<career_corpus>` with id
# handles, and the extraction pass wrote them into keyword_placement (27 of 56 first replies rejected
# by the handle guard; 1 of 56 with this text: docs/dev/diagnosis/extraction-placement-handle-leak.md).
# A legacy context ships no ids, so it keeps the 2026-12-10.1 lines byte for byte; not measured.
_EXTRACTION_PLACEMENT_RULE_CORPUS = """In "keyword_placement", "suggested_location" and "how" are sentences the candidate reads. The id
attributes in <career_corpus> (e7, t4, b12) are for machine id fields, and this output has none, so
leave ids out of these sentences entirely, even in parentheses after a description. To point at one
bullet, give the company, the role title and three to six of the bullet's own words in quotes.
  NOT OK: "Northwind Freight, Dispatcher: the route-planning bullet (b12)"  /  "Expand b12 to name the keyword."
  OK: "Northwind Freight, Dispatcher: the bullet 'Rebuilt the weekly route plan'"  /  "Add the keyword to the 'Rebuilt the weekly route plan' bullet."

"""
_EXTRACTION_PLACEMENT_FIELDS_CORPUS = """      "suggested_location": "Sentence: the résumé section, or the company and role title, plus the bullet's own words in quotes when it means one bullet",
      "how": "Sentence: how to work the keyword in naturally, without keyword-stuffing; point at a bullet by its company, role title and own words in quotes\""""
_EXTRACTION_PLACEMENT_FIELDS_LEGACY = """      "suggested_location": "Where in the résumé to add it: the section, or the company and role of the bullet area. Never a bullet or experience id",
      "how": "How to incorporate naturally without keyword-stuffing. Name a bullet by its company and role or a short quote, never by id\""""


def _analyze_extraction_prompt(context_set: ContextSet) -> str:
    """Build the Pass 1 (extraction) user prompt — Haiku target.

    Keyword/vocabulary extraction only — no strategy, comparison, or positioning
    narrative (those are Pass 2's job). The deterministic keyword analysis is
    included so the model can classify matched vs missing with full context. The
    hidden_qualities schema matches the typed HiddenQualityItem contract that
    AnalyzeExtractionResponse enforces at parse time.

    The keyword_placement wording depends on the mode, by the same test `_stable_user_prefix` uses
    to emit `<career_corpus>` (a truthy ``career_corpus``): a corpus context gets the 2026-12-10.2
    rule and field lines, a legacy context the 2026-12-10.1 text byte for byte (item 140).
    """
    corpus = bool(context_set.get("career_corpus"))
    placement_rule = _EXTRACTION_PLACEMENT_RULE_CORPUS if corpus else ""
    placement_fields = (
        _EXTRACTION_PLACEMENT_FIELDS_CORPUS if corpus else _EXTRACTION_PLACEMENT_FIELDS_LEGACY
    )
    return f"""<task>Extract and classify the keyword and vocabulary signals in this job description. Output JSON only — no prose, no strategy, no positioning recommendations.</task>

<deterministic_analysis>
Keyword match score: {context_set["deterministic_analysis"]["keyword_overlap"]["match_score"]}
Keywords already matched (present in candidate's source material): {", ".join(context_set["deterministic_analysis"]["keyword_overlap"]["matched"][:20])}
Keywords missing from candidate's source material: {", ".join(context_set["deterministic_analysis"]["keyword_overlap"]["missing_from_resume"][:20])}
</deterministic_analysis>

<instructions>
For "hidden_qualities", surface the operating-context signals the JD implies — NOT trait-words
("collaborative", "autonomous"). Each item is an object with a "category" (one of exactly
"operating_context", "scope_of_ownership", "stakeholder_gravity", "resilience") and a "signal":
one portable sentence describing the context an adjacent-background candidate could map onto
(e.g. "Builds for regulated, workflow-heavy environments where errors have real consequences").
One concept per signal.

{placement_rule}Respond with valid JSON only. No markdown code fences. Use this exact structure:
{{
  "essential_skills": ["atomic skill — ONE concept per item, named in minimum quals or clearly required"],
  "preferred_skills": ["atomic skill — ONE concept per item, named in preferred quals or nice-to-have"],
  "industry_keywords": ["atomic domain term, acronym, framework, or methodology — ONE concept per item"],
  "hidden_qualities": [
    {{"category": "operating_context", "signal": "portable context the JD implies, one concept"}}
  ],
  "professional_vocabulary": ["specialized term the JD uses that résumés in this field should adopt"],
  "keyword_placement": [
    {{
      "keyword": "missing keyword (atomic)",
{placement_fields}
    }}
  ]
}}
</instructions>"""


def _analyze_synthesis_prompt(context_set: ContextSet, extraction: dict[str, Any]) -> str:
    """Build the Pass 2 (synthesis) user prompt — Sonnet target.

    Receives Pass 1's extraction output as <extracted_signal> so the strategist
    grounds comparison + suggestions on concrete extracted signals rather than
    re-extracting in line. Deterministic ATS warnings stay visible so structural
    format issues fold into the suggestions narrative. Kept lean — this is the
    latency bottleneck on the two-pass path.
    """
    # Render typed {category, signal} hidden_qualities as readable lines.
    # Tolerant of a bare-string item defensively — extraction validates the
    # typed shape, but the render must not KeyError if that ever changes.
    hq_lines: list[str] = []
    for item in extraction.get("hidden_qualities", []):
        if isinstance(item, dict):
            hq_lines.append(f"- [{item.get('category', 'context')}] {item.get('signal', '')}")
        else:
            hq_lines.append(f"- {item}")
    hidden_qualities_block = "\n".join(hq_lines) if hq_lines else "(none)"

    return f"""<task>This is the STRATEGY pass of a two-pass analysis. An ATS scanner has already extracted the job description's keyword and vocabulary signals — they are given below as <extracted_signal>. Do NOT re-extract or re-list keywords. Produce ONLY the strategic positioning: where this candidate is strong, where they are weak, and what specific changes lift them to a callback. Ground every strength, gap, and suggestion in <extracted_signal>, the candidate's source material, or the deterministic analysis, and cite the specific signal by name.</task>

<extracted_signal>
Essential skills (from JD, required): {json.dumps(extraction.get("essential_skills", []))}
Preferred skills (from JD, nice-to-have): {json.dumps(extraction.get("preferred_skills", []))}
Industry keywords: {json.dumps(extraction.get("industry_keywords", []))}
Operating-context signals:
{hidden_qualities_block}
Professional vocabulary: {json.dumps(extraction.get("professional_vocabulary", []))}
Keyword placement suggestions: {json.dumps(extraction.get("keyword_placement", []))}
</extracted_signal>

<deterministic_analysis>
Keyword match score: {context_set["deterministic_analysis"]["keyword_overlap"]["match_score"]}
ATS warnings: {json.dumps(context_set["deterministic_analysis"]["ats_warnings"])}
</deterministic_analysis>

<instructions>
Respond with valid JSON only. No markdown code fences. Use this exact structure:
{{
  "comparison": {{
    "strengths": ["specific strength — cite an extracted skill or résumé item by name (company and role, or a short quote; never an id)"],
    "gaps": ["specific gap — cite an essential_skill that's missing or weak"],
    "title_alignment": "Assessment of how well current titles align with the target role"
  }},
  "suggestions": [
    {{
      "section": "Section name in résumé, or the company and role it sits under (never an id)",
      "action": "Concrete change to make. Name a bullet by its company and role or a short quote, never by id",
      "rationale": "Why this improves candidacy — cite an extracted signal or gap"
    }}
  ],
  "overall_strategy": "2-3 sentence positioning narrative for this candidate against this role"
}}
</instructions>"""


def analyze_streaming(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    username: str = "",
    run_id: str = "",
) -> Iterator[tuple[str, object]]:
    """Streaming counterpart to `analyze()` — the two-pass orchestrator.

    Yields:
        - `("phase", {"phase": "extraction"})` once before Pass 1 starts
        - `("chunk", str)` / `("retry", str)` events from Pass 1 (Haiku)
        - `("phase", {"phase": "synthesis"})` once before Pass 2 starts
        - `("chunk", str)` / `("retry", str)` events from Pass 2 (Sonnet)
        - `("done", merged_dict)` once on success with the full merged analysis

    The per-pass `done` events from `_parse_or_retry_streaming` are intercepted
    (captured, not forwarded); only the final merged `done` reaches the caller.
    The `phase` events let the SSE route swap the frontend status label per pass.
    Both passes share one cached_user_prefix so Pass 2 hits the prompt cache.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call.
        yield ("phase", {"phase": "extraction"})
        yield ("phase", {"phase": "synthesis"})
        yield ("done", demo_fixtures.demo_analysis())
        return
    prefix = _stable_user_prefix(context_set)
    guard = _corpus_guard(context_set)  # item 140

    yield ("phase", {"phase": "extraction"})
    extraction: dict[str, Any] | None = None
    for event_name, payload in _parse_or_retry_streaming(
        client,
        _analyze_extraction_prompt(context_set),
        cached_user_prefix=prefix,
        response_model=AnalyzeExtractionResponse,
        call_kind="analyze_extraction",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("EXTRACTION_SYSTEM_PROMPT"),
        model=HAIKU_MODEL,
        validation_context=guard,
    ):
        if event_name == "done" and isinstance(payload, dict):
            extraction = payload
        else:
            yield (event_name, payload)

    if extraction is None:
        # _parse_or_retry_streaming raises LLMResponseError on exhausted retries,
        # so reaching here with extraction=None is a helper contract violation.
        raise LLMResponseError("", "extraction phase ended without a parsed result")

    yield ("phase", {"phase": "synthesis"})
    synthesis: dict[str, Any] | None = None
    # Synthesis under the default SYSTEM_PROMPT (no override) so its cached prefix
    # matches generate()'s and reclaims the analyze→generate cache (see analyze()).
    for event_name, payload in _parse_or_retry_streaming(
        client,
        _analyze_synthesis_prompt(context_set, extraction),
        cached_user_prefix=prefix,
        response_model=AnalyzeSynthesisResponse,
        call_kind="analyze_synthesis",
        username=username,
        run_id=run_id,
        validation_context=guard,
    ):
        if event_name == "done" and isinstance(payload, dict):
            synthesis = payload
        else:
            yield (event_name, payload)

    if synthesis is None:
        raise LLMResponseError("", "synthesis phase ended without a parsed result")

    yield ("done", {**extraction, **synthesis})


def _render_recalled_context(context: Context) -> str:
    """Render an assembled `recall.Context` into the prompt's numbered, cited block.

    Each unit becomes one `[n] <citation>: <text>` line. The leading `[n]` IS the
    citation key (7.8d / Scheme B): the avatar cites a claim with that number, and the
    `done` payload maps each emitted `[n]` back to `context.units[n-1]` for a resolving,
    cited-only footer. The unit's `<citation>` ([[slug]] / path:line) rides along so the
    model knows which doc it is reading; the unit text is never rewritten — the
    provenance stamp the substrate built survives verbatim into the prompt.
    """
    if not context.units:
        return "(no relevant context was retrieved)"
    lines = [f"[{i}] {u.citation}: {u.text}" for i, u in enumerate(context.units, start=1)]
    return "\n".join(lines)


# Citations resolve to the source on GitHub (7.8d). Same repo as the hardcoded issues
# link in templates/index.html — a string constant, not egress; the no-URL invariant
# (tests/test_avatar_streaming.py) scans MODEL OUTPUT, not this source, and the client
# builds the anchor, so the model still never emits a URL.
_REPO_BLOB_BASE = "https://github.com/take-tempo-public/sartor/blob"
_AVATAR_CITE_RE = re.compile(r"\[(\d+)\]")
# A stray `[[slug]]` the model sometimes mirrors from the recalled-context block into
# prose (Scheme B cites are numbered, so this is never a real cite) — strip to plain text.
_STRAY_DOUBLE_BRACKET_RE = re.compile(r"\[\[([^\[\]]+)\]\]")


def _citation_href(unit: Unit) -> str:
    """Build a stable GitHub blob URL for one unit's source.

    Wiki cites (`[[slug]]`) point at the page on `main`; code cites (`path:line`) pin the
    unit's provenance `sha` so the line is exact when it resolves (falling back to `main`
    only when the substrate carried no sha). A `path:symbol` / bare path links the file
    with no line anchor.
    """
    cite = unit.citation
    if cite.startswith("[["):
        slug = cite.strip("[]")
        return f"{_REPO_BLOB_BASE}/main/docs/wiki/pages/{slug}.md"
    ref = unit.sha or "main"
    path, sep, tail = cite.rpartition(":")
    if sep and tail.isdigit():
        return f"{_REPO_BLOB_BASE}/{ref}/{path}#L{tail}"
    return f"{_REPO_BLOB_BASE}/{ref}/{path if sep else cite}"


def _resolve_cited(answer: str, units: tuple[Unit, ...]) -> tuple[str, list[dict[str, object]]]:
    """Map the answer's emitted `[n]` markers to a cited-only, renumbered footer (7.8d).

    Scheme B: the avatar cites a claim with the bracketed number of the
    `<recalled_context>` unit it rests on. Here we (0) normalize away a stray `[[slug]]`
    the model occasionally drops into prose (a pre-existing Haiku double-bracket tic — the
    `<recalled_context>` lists each unit's citation as `[[slug]]`, so it leaks; we strip
    the brackets to plain text so the rendered answer never shows raw `[[ ]]`), (1) collect
    the emitted numbers in first-appearance order, keeping only valid, in-range ones,
    (2) assign each a fresh consecutive number, (3) remap the body's markers in a single
    pass, and (4) build the `sources` footer — one `{n, label, href}` per cited unit,
    deduped, **cited-only** (a retrieved-but-unused unit never appears, so the footer
    cannot overstate grounding). An out-of-range / unknown `[n]` is left literal and never
    linked — a visible fabrication signal rather than a silently-dropped one.
    """
    answer = _STRAY_DOUBLE_BRACKET_RE.sub(r"\1", answer)
    n_units = len(units)
    order: list[int] = []
    for m in _AVATAR_CITE_RE.finditer(answer):
        old = int(m.group(1))
        if 1 <= old <= n_units and old not in order:
            order.append(old)
    remap = {old: new for new, old in enumerate(order, start=1)}

    def _sub(m: re.Match[str]) -> str:
        """Renumber one ``[n]`` citation marker via ``remap`` (unmapped markers left unchanged)."""
        old = int(m.group(1))
        return f"[{remap[old]}]" if old in remap else m.group(0)

    renumbered = _AVATAR_CITE_RE.sub(_sub, answer)
    sources: list[dict[str, object]] = [
        {
            "n": new,
            "label": units[old - 1].citation.strip("[]"),
            "href": _citation_href(units[old - 1]),
        }
        for new, old in enumerate(order, start=1)
    ]
    return renumbered, sources


def avatar_answer_streaming(
    client: anthropic.Anthropic,
    question: str,
    context: Context,
    *,
    allow_dev: bool = False,
    username: str = "",
    run_id: str = "",
) -> Iterator[tuple[str, object]]:
    """Stream the doc-grounded assistant's answer to one question.

    The only LLM in the Memory/recall stack: a Haiku call over an already-assembled,
    access-filtered, budgeted `recall.Context` (the deterministic substrate did the
    retrieval + scoping; this just phrases + cites). Yields:
        - `("chunk", str)` for each text delta as it streams
        - `("done", {"answer", "citations", "truncated", "allow_dev"})` once at the end,
          where `answer` is renumbered to consecutive `[n]` and `citations` is the
          cited-only footer (one `{n, label, href}` per cited unit) — see `_resolve_cited`

    `allow_dev` only labels the turn's mode in the prompt — the access plane has ALREADY
    disposed (user-mode turns never receive dev-audience units), so the model cannot
    over-disclose regardless of what it proposes. Telemetry rides `_call_llm_streaming`
    stamped `call_kind="avatar_answer"`.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call, no real retrieval grounding.
        for chunk in demo_fixtures.DEMO_AVATAR_ANSWER.split(" "):
            yield ("chunk", chunk + " ")
        payload = demo_fixtures.demo_avatar_answer()
        payload["allow_dev"] = allow_dev
        yield ("done", payload)
        return
    mode = "dev" if allow_dev else "user"
    user_prompt = (
        f"<mode>{mode}</mode>\n\n"
        f"<recalled_context>\n{_render_recalled_context(context)}\n</recalled_context>\n\n"
        f"Question: {question.strip()}\n\n"
        "Answer concisely and warmly in plain, natural sentences, grounded in the "
        "context above, citing each claim with the bracketed number of the unit it "
        "rests on ([1], [2], …) at the END of the sentence. If the context does not "
        'cover it, say exactly "I don\'t have that in my docs." and point to the '
        "nearest covered topic with its number."
    )

    answer_parts: list[str] = []
    for item in _call_llm_streaming(
        client,
        user_prompt,
        call_kind="avatar_answer",
        username=username,
        run_id=run_id,
        system_prompt=AVATAR_SYSTEM_PROMPT,
        model=HAIKU_MODEL,
        # Its own subsystem version (the persona is outside the override registry, so no candidate hash applies).
        prompt_version=AVATAR_PROMPT_VERSION,
    ):
        if isinstance(item, _StreamDone):
            break
        answer_parts.append(item)
        yield ("chunk", item)

    answer, sources = _resolve_cited("".join(answer_parts), context.units)
    yield (
        "done",
        {
            "answer": answer,
            "citations": sources,
            "truncated": context.truncated,
            "allow_dev": allow_dev,
        },
    )


def clarify(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    analysis: dict[str, Any],
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Optional interview step between analyze() and generate().

    Generates 3-5 targeted questions based on the analyzer's output:
      - EXPERIENCE PROBES for JD-required skills missing from the resume
        (goal: source real experience the candidate didn't write down)
      - SCOPE PROBES for ambiguities flagged in comparison_analysis
        (goal: disambiguate role scope, shipped-vs-prototype, etc.)

    Returns:
      {
        "questions": [
          {"id": "q1", "text": "...", "target_gap": "...", "kind": "experience_probe"},
          ...
        ],
        "reasoning": "1-2 sentence summary of how questions were composed"
      }

    Uses CLARIFY_SYSTEM_PROMPT (smaller, focused) rather than the full
    hiring-manager SYSTEM_PROMPT. The user prefix here is intentionally
    compact — just the analysis output and deterministic keyword gaps —
    because the full resume/JD has already been digested by the analyzer.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call.
        return demo_fixtures.demo_clarify()
    # Compact inputs — the analyzer has already digested the resume + JD.
    # We pass only the structured outputs the clarifier needs to identify gaps.
    overlap = context_set.get("deterministic_analysis", {}).get("keyword_overlap", {})
    missing_jd_keywords = overlap.get("missing_from_resume", [])[:20]
    candidate_skills = context_set.get("candidate", {}).get("skills", [])

    hidden_qualities = analysis.get("hidden_qualities", [])
    # Render each context signal as "- [category] signal". Tolerant of legacy
    # list[str] items from analyses produced before the hidden_qualities schema
    # change (an iteration can reload an older context file).
    _signal_lines = []
    for _hq in hidden_qualities:
        if isinstance(_hq, dict):
            _signal_lines.append(f"- [{_hq.get('category', 'context')}] {_hq.get('signal', '')}")
        else:
            _signal_lines.append(f"- {_hq}")
    context_signals_block = "\n".join(_signal_lines) if _signal_lines else "(none)"

    prompt = f"""<task>Generate 3-5 targeted clarifying questions for the candidate.</task>

<analyzer_output>
Essential skills (from JD): {json.dumps(analysis.get("essential_skills", []))}
Preferred skills (from JD): {json.dumps(analysis.get("preferred_skills", []))}
Comparison strengths: {json.dumps(analysis.get("comparison", {}).get("strengths", []))}
Comparison gaps: {json.dumps(analysis.get("comparison", {}).get("gaps", []))}
Title alignment: {analysis.get("comparison", {}).get("title_alignment", "")}
Keyword placements suggested: {json.dumps(analysis.get("keyword_placement", []))}
Overall strategy: {analysis.get("overall_strategy", "")}
</analyzer_output>

<context_signals>
Operating-context / scope / stakeholder / resilience signals implied by the JD (use
these to drive CONTEXT PROBES — translate each into a portable experience question
that lets an adjacent-background candidate map their work onto this role):
{context_signals_block}
</context_signals>

<deterministic_gaps>
JD keywords missing from résumé: {json.dumps(missing_jd_keywords)}
Candidate's self-listed skills: {json.dumps(candidate_skills)}
</deterministic_gaps>

<instructions>
Compose 3-5 questions across three kinds:
- EXPERIENCE PROBES (kind="experience_probe") — JD-required skill missing or weak; always include an adjacent-experience escape hatch
- CONTEXT PROBES (kind="context_probe") — translate a `<context_signals>` item into a portable experience question
- SCOPE PROBES (kind="scope_probe") — analyzer-flagged ambiguity in comparison gaps or title alignment

At least 60% combined must be EXPERIENCE PROBES + CONTEXT PROBES. When the JD strongly implies an operating-context / scope-of-ownership / stakeholder / resilience signal, prefer a context_probe over a narrow tool-name experience_probe — the context_probe surfaces transferable experience; the tool-name probe only confirms or denies a specific item.

Each question's target_gap field must cite the specific source: the missing JD skill name (experience_probe), the `<context_signals>` item (context_probe), or the analyzer's gap text / keyword_placement item (scope_probe). Do not invent gaps that aren't in the analyzer output or context signals.

Respond with valid JSON only. No markdown fences. Use this exact structure:
{{
  "questions": [
    {{
      "id": "q1",
      "text": "The question text, <=25 words, no compound or leading questions.",
      "target_gap": "Specific source — e.g. 'Essential skill Kubernetes missing from résumé', 'Context signal: regulated-industry workflows', or 'Analyzer flagged ambiguity in title_alignment: ...'",
      "kind": "experience_probe"
    }}
  ],
  "reasoning": "1-2 sentence summary of how the question mix was composed."
}}
</instructions>"""

    # No cached_user_prefix: this call uses a dedicated small system prompt
    # and a compact per-call user message. Cache miss is cheap (~1K tokens
    # of input) and keeps the call focused.
    guard = _corpus_guard(context_set)
    result = _parse_or_retry(
        client,
        prompt,
        cached_user_prefix="",
        response_model=ClarifyResponse,
        call_kind="clarify",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("CLARIFY_SYSTEM_PROMPT"),
        # Haiku 4.5 for clarify (r1/clarify-model-trial, 2026-06-01): short
        # structured output; clarification_quality cleared 4.0 stably after the
        # R1 two-pass split. Switch is eval-gated — see evals/TUNING_LOG.md.
        model=HAIKU_MODEL,
        # item 140: the guard rides beside the composition key; ClarifyResponse keys on the latter.
        validation_context={
            "hidden_qualities_non_empty": bool(hidden_qualities),
            **(guard or {}),
        },
    )
    return _strip_clarify_reasoning(result, context_set, guard)  # item 205: the page shows it


def clarify_iteration(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    analysis: dict[str, Any],
    current_resume_text: str,
    current_cover_letter_text: str,
    recent_edits_summary: str,
    deterministic_signals: dict[str, Any],
    prior_clarifications: list[dict[str, Any]],
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Iteration-aware variant of clarify().

    Generates 3-5 questions targeting weaknesses in the CURRENT iteration's
    draft (not the original resume). The four signal sources documented in the
    plan ride along:

      1. current resume vs JD gap (via analysis.comparison.gaps + current draft)
      2. recent_edits_summary — what the candidate just typed/asked for
      3. deterministic_signals — verb diversity, specificity, grounding,
         must-have keyword coverage on the current draft
      4. prior_clarifications — already-confirmed truths the LLM must build
         on rather than re-ask

    Uses CLARIFY_ITERATION_SYSTEM_PROMPT (separate from CLARIFY_SYSTEM_PROMPT)
    because the task is materially different — there's a draft to react to and
    confirmed truths to respect.

    Returns the same shape as clarify(): {questions: [...], reasoning: ...}.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call.
        return demo_fixtures.demo_clarify_iteration()
    # Compact prior-clarifications block — pair each question with its answer
    # so the LLM sees what's already established. Only confirmed (non-empty)
    # answers count; skipped questions are not "established truth".
    if prior_clarifications:
        confirmed_lines = []
        for c in prior_clarifications:
            q_text = (c.get("question") or "").strip()
            a_text = (c.get("answer") or "").strip()
            if not q_text or not a_text:
                continue
            confirmed_lines.append(f"- Q: {q_text}\n  A: {a_text}")
        confirmed_block = "\n".join(confirmed_lines) or "(none)"
    else:
        confirmed_block = "(none)"

    # Pull the current draft's gap sources from the analyzer output. The
    # analyzer's comparison.gaps was computed against the ORIGINAL resume, but
    # those gaps still inform what the JD wants — items missing from the
    # current draft remain valid probes.
    comparison = analysis.get("comparison", {}) or {}
    # The defensive `or {}` chain is dead under the ContextSet TypedDict (which
    # types this access as always-truthy), but persisted context JSON can be
    # partial or null at runtime, so the fallback is deliberately retained.
    overlap = (context_set.get("deterministic_analysis", {}) or {}).get("keyword_overlap", {}) or {}  # type: ignore[unreachable]

    # Cover letter is included as compact context, not the focus — interview
    # questions almost always target the resume because that's where source
    # material drives generation. Truncate aggressively to keep the prompt tight.
    cl_excerpt = (current_cover_letter_text or "").strip()
    if len(cl_excerpt) > 1500:
        cl_excerpt = cl_excerpt[:1500] + "\n[truncated]"

    prompt = f"""<task>Generate 3-5 targeted clarifying questions for the candidate, focused on the CURRENT iteration's draft.</task>

<current_draft_resume>
{current_resume_text}
</current_draft_resume>

<current_draft_cover_letter>
{cl_excerpt or "(no cover letter draft yet)"}
</current_draft_cover_letter>

<recent_edits>
{recent_edits_summary or "(no recent edits — the candidate has not modified the preview since the last generation)"}
</recent_edits>

<deterministic_signals>
{json.dumps(deterministic_signals, indent=2)}
</deterministic_signals>

<analyzer_gaps_still_relevant>
Comparison gaps (from original analysis): {json.dumps(comparison.get("gaps", []))}
Title alignment: {comparison.get("title_alignment", "")}
JD essential skills: {json.dumps(analysis.get("essential_skills", []))}
JD keywords still missing from current draft: {json.dumps(overlap.get("missing_from_resume", [])[:20])}
</analyzer_gaps_still_relevant>

<already_confirmed_clarifications>
The candidate has already confirmed the following in prior interview rounds.
DO NOT re-ask these. Build on them with follow-up questions if relevant.
{confirmed_block}
</already_confirmed_clarifications>

<instructions>
Compose 3-5 questions. At least half (combined) must be EXPERIENCE PROBES (kind="experience_probe") or ITERATION PROBES (kind="iteration_probe"). The rest may be SCOPE PROBES (kind="scope_probe").

Each question's target_gap field MUST cite the specific current-draft source:
  - For experience_probe: name the JD essential skill or keyword still missing from the current draft.
  - For iteration_probe: name the recent edit, prior clarification, or deterministic-signal weakness it follows up on.
  - For scope_probe: quote the ambiguous bullet, role, or assertion in the current draft.

Do not invent gaps that none of the four signal sources support. If signals look healthy across the board, return only 3 questions rather than padding to 5.

Respond with valid JSON only. No markdown fences. Use this exact structure:
{{
  "questions": [
    {{
      "id": "q1",
      "text": "The question text, <=25 words, no compound or leading questions.",
      "target_gap": "Specific source — e.g. 'Essential skill Terraform missing from current draft' or 'Recent edit added \\'shipped V2\\' — needs scope/timeframe' or 'Deterministic signal: verb_diversity 0.32, top_repeated led/managed'",
      "kind": "iteration_probe"
    }}
  ],
  "reasoning": "1-2 sentence summary of how the question mix was composed and which signals it draws from."
}}
</instructions>"""

    # Same caching rationale as clarify(): dedicated short system prompt,
    # compact per-call user message — no cached prefix benefit. The current
    # draft varies per iteration anyway, so a cached prefix wouldn't hit.
    guard = _corpus_guard(context_set)
    result = _parse_or_retry(
        client,
        prompt,
        cached_user_prefix="",
        response_model=ClarifyResponse,
        call_kind="iterate_clarify",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("CLARIFY_ITERATION_SYSTEM_PROMPT"),
        validation_context=guard,  # item 140
    )
    return _strip_clarify_reasoning(result, context_set, guard)  # item 205: the page shows it


def _current_cover_letter_draft(context_set: ContextSet) -> tuple[str, str]:
    """Return (cover_letter_text, source_label) for the optional draft block.

    Mirrors _current_draft_text but for the cover letter, where there is no
    "original" — the cover letter only exists once the LLM produces one. So at
    iteration 0 the result is empty and the prompt omits the draft block.

    Selection precedence (iteration >= 1):
      1. edited_cover_letter_text — user typed edits since last generation
      2. last_generated_cover_letter — most recent LLM output
      3. empty — no draft to evolve (rare degenerate case)
    """
    iteration = int(context_set.get("iteration", 0) or 0)
    if iteration <= 0:
        return "", "none"
    edited = (context_set.get("edited_cover_letter_text") or "").strip()
    if edited:
        return edited, "edited"
    last_gen = (context_set.get("last_generated_cover_letter") or "").strip()
    if last_gen:
        return last_gen, "last_generated"
    return "", "none"


# The cover-letter contract — VP-level voice, 3-paragraph structure,
# format rules, banned phrases. Used by both generate() (when
# with_cover_letter=True) and the dedicated
# generate_cover_letter_against_resume() (β.5). Promoted to a module-level
# constant so the two call sites stay byte-identical and the cover-letter
# contract has one source of truth.
#
# The letter's date is NOT in this constant: it changes daily, and a user-prompt block is
# the only place it can go without breaking the cached prefix (item 140). `_letter_date_block()`
# supplies it beside this block at both call sites; `_clock_today` is the one clock read, so a
# test can pin it.
_clock_today: Callable[[], date] = date.today


def _letter_date_block() -> str:
    """The `<letter_date>` block both cover-letter prompts carry, e.g. ``October 17, 2026``.

    Built from ``d.day`` rather than ``%-d`` (not portable to Windows).
    """
    d = _clock_today()
    return f"<letter_date>{d:%B} {d.day}, {d.year}</letter_date>\n"


_COVER_LETTER_RULES_BLOCK = """<cover_letter_rules>
VOICE — VP-level professional: courteous, concise, direct, confident, considerate. A clear outlier.

  Sentence construction:
  - Average sentence length: 12-16 words. Never exceed 25 words in a single sentence.
  - Vary rhythm deliberately: a longer setup sentence followed by a short, punchy payoff.
    Example: "Scaling a platform from 50K to 4M users taught me where distributed systems actually break. I've since rebuilt three of them."
  - One idea per sentence. Split compound thoughts ruthlessly.
  - Lead every sentence with the subject and an active verb. Cut the run-up.
    Weak: "I have had the opportunity to work with cross-functional teams to deliver..."
    Strong: "I've led cross-functional teams through four product launches, each on schedule."
  - No hedging: never "I believe," "I think," "I hope," "I feel," "I would like to."
    State it: "I will," "I have," "I deliver," "I build."
  - No throat-clearing: never "I am excited to," "I am pleased to," "I am writing to."
    The letter's existence says that. Open with substance.
  - Do not start consecutive sentences with "I." Recast where needed.
  - Confident, not arrogant. Acknowledge the company's work specifically; show you've done homework.

STRUCTURE — 3 paragraphs, 250-320 words total, one page only:

Paragraph 1 — HOOK (2-3 sentences):
  Open with a specific observation about the company or role — something that signals genuine attention.
  Name the exact role in the first or second sentence. Lead with what you bring, not what you want.
  Never open with "I am writing to apply for..." or any variation.

Paragraph 2 — EVIDENCE (3-5 sentences):
  Connect 2-3 specific, quantified accomplishments directly to the role's key requirements.
  Tell the story, not the bullet point. Show cause and effect: what you did, the result, why it matters here.
  Weave in 2-3 of the JD's essential keywords naturally — never force them.
  Do not repeat the resume verbatim. The letter illuminates; the resume documents.

Paragraph 3 — CLOSE (2-3 sentences):
  Confident forward look — not "I hope to hear from you," and not a generic "I would welcome a conversation."
  The close must name something concrete — a specific topic it will cover, a timing signal, or a direct scheduling line — so it implies initiative, never polite waiting.
  One sentence on fit or timing if relevant. Close cleanly. No trailing pleasantries.

FORMAT:
  - Date, then hiring manager name/title/company (use "Hiring Manager" if name unknown). The date is EXACTLY the value in <letter_date>, copied as given. Never invent, guess or carry over a date.
  - Salutation: "Dear [Name]," or "Dear Hiring Manager,"
  - Close: "Sincerely," or "Best regards,"
  - Match industry register: measured for finance/law; direct for tech; considered for mission-driven orgs
  - Banned phrases: "passionate about," "team player," "detail-oriented," "hard worker," "results-driven," "leverage," "synergy"
  - The letter must stand alone. Assume the reader has not seen the resume.

WORKED EXAMPLES — the opener and the close are where this voice most often slips. Study both:

  OPENER —
    NOT OK: "I am writing to be considered for the Staff Engineer role. I have eight years of experience and am genuinely excited about your mission."
            (Announces the application and recites credentials — the reader learns nothing they could not infer from the application's existence.)
    OK: "Your platform team's public postmortems describe the exact reliability gaps I spent two years closing at a similar-scale company. I'm applying for the Staff Engineer role to work that problem from the inside."
            (Opens on a specific, above-the-JD observation; names the role in the second sentence; leads with what the candidate brings.)

  CLOSE —
    NOT OK: "I would welcome a conversation about how I might contribute to your team."
            (Passive, generic, no specificity — it sounds like waiting to be called.)
    OK: "I'd welcome a direct conversation about the first-90-days migration sequence and the year-one scaling questions the role description doesn't cover. I can make time this week."
            (Forward-leaning, names a concrete topic and a timing signal, implies initiative.)

  DATE — with <letter_date>March 3, 2031</letter_date> in the prompt:
    NOT OK: "March 2025" at the top of the letter.
            (A date the model made up; the letter goes out with a wrong date.)
    OK: "March 3, 2031" at the top of the letter.
            (The <letter_date> value, copied exactly.)
</cover_letter_rules>"""


def _build_generate_prompt(
    context_set: ContextSet,
    analysis: dict[str, Any],
    refinement_notes: str = "",
    with_cover_letter: bool = True,
) -> tuple[str, type[BaseModel]]:
    """Build the generate-prompt + the matching response_model for the expected JSON output.

    Shared by `generate()` and `generate_streaming()` so the prompt template
    lives in one place. Returns (prompt, response_model).

    Mirrors `_analyze_prompt` — extracted 2026-05-26 to support the R2
    streaming path without duplicating ~80 lines of conditional prompt
    construction (clarifications block / cover-letter rules / corpus mode /
    refinement instructions / output schema).
    """
    # Build the optional candidate clarifications block. The clarify step is
    # opt-in — most contexts won't have these fields. When present, the answers
    # are first-person ground truth and may be cited as source material even
    # though they are not in the resume text. Skipped questions are simply absent
    # from the answers dict and omitted from the prompt.
    clarifications_block = ""
    answers = context_set.get("clarifications") or {}
    questions = context_set.get("clarification_questions") or []
    if answers and questions:
        cb_lines = [
            "<candidate_clarifications>",
            "The candidate answered the following clarifying questions after "
            "seeing the analysis. These answers are FIRST-PERSON GROUND TRUTH "
            "from the candidate. You MAY cite the experience and details they "
            "reveal even when those details are not present in the resume above "
            "— they are legitimate source material. You MUST NOT invent any "
            "specifics BEYOND what the candidate explicitly states. "
            "When one answer describes experience at MULTIPLE distinct roles, "
            "ATTRIBUTE each part to ITS role: produce a SEPARATE bullet under "
            "each relevant experience. NEVER merge two roles' achievements into a "
            "single bullet, and never file a multi-role answer under one role.",
            "",
        ]
        for q in questions:
            qid = q.get("id", "")
            ans = answers.get(qid, "").strip()
            if not ans:
                continue
            kind = q.get("kind", "")
            cb_lines.append(f'<q id="{qid}" kind="{kind}">')
            cb_lines.append(f"Question: {q.get('text', '')}")
            cb_lines.append(f"Candidate answer: {ans}")
            cb_lines.append("</q>")
            cb_lines.append("")
        if any(answers.get(q.get("id", ""), "").strip() for q in questions):
            cb_lines.append("</candidate_clarifications>")
            clarifications_block = "\n".join(cb_lines) + "\n\n"

    cover_letter_rules_block = (
        _letter_date_block() + _COVER_LETTER_RULES_BLOCK if with_cover_letter else ""
    )

    refinement_target = (
        "to both the resume and cover letter" if with_cover_letter else "to the resume"
    )

    cover_letter_schema_line = (
        '"cover_letter_content": "The complete cover letter as plain text",\n  '
        if with_cover_letter
        else ""
    )

    cover_draft, _ = _current_cover_letter_draft(context_set) if with_cover_letter else ("", "")
    cover_letter_draft_block = ""
    if cover_draft:
        cover_letter_draft_block = (
            "<current_cover_letter_draft>\n"
            "This is the prior iteration's cover letter (possibly with the "
            "candidate's first-person edits typed in). EVOLVE this draft rather "
            "than starting from scratch — preserve its voice and structure unless "
            "an explicit refinement instruction or cover_letter_rules constraint "
            "requires a change. Treat candidate-typed text in this draft as "
            "first-person ground truth subject to the GROUNDING CHECK below.\n"
            f"{cover_draft}\n"
            "</current_cover_letter_draft>\n\n"
        )

    in_corpus_mode = bool(context_set.get("career_corpus"))
    corpus_mode_block = ""
    extra_output_fields = ""
    if in_corpus_mode:
        # B.4 (Sprint 6.6) — describe the optional per-role <summary> element
        # ONLY when a role actually carries a chosen intro (injected by
        # _apply_chosen_experience_summaries). Conditional so a corpus with no
        # opted-in role intros yields a byte-identical generate prompt → the
        # analyze→generate cache is never disturbed for non-users.
        _has_role_summary = any(
            (e.get("summary") or "").strip() for e in (context_set.get("career_corpus") or [])
        )
        summary_clause = (
            (
                "\n- An optional <summary> element — the candidate's CHOSEN intro line "
                "for THIS role, verbatim ground truth. When present, open the role with it "
                "as a one-line intro directly under the role heading (before its bullets), "
                "reproducing the text faithfully. A role without a <summary> has no intro "
                "line — do NOT invent one."
            )
            if _has_role_summary
            else ""
        )
        summary_grounding = (
            (
                " A <summary> element's text is verbatim ground truth like a <bullet> — "
                "reproduce it faithfully as the role's intro; never reword or invent it."
            )
            if _has_role_summary
            else ""
        )
        corpus_mode_block = f"""<corpus_mode>
The candidate's experience pool is the <career_corpus> block above (not a free-text <resume>). Each <experience> carries:
- A `dates` attribute — IMMUTABLE ground truth. Whichever title you use for an experience (an <eligible_title> or one you propose), its heading MUST reproduce that experience's exact date range. Never merge, shift, or harmonize ranges across experiences — even when their titles look similar, even when you reorder experiences for relevance, and even on a regeneration pass.
- One or more <eligible_title> elements — the candidate has approved these framings. Pick the one that best matches THIS JD's positioning. If an <eligible_title> is marked `pinned="true"`, the candidate has CHOSEN it for this application: you MUST set that title's id as the experience's `chosen_title_id` and reproduce its exact text as the experience's heading title (still honoring the immutable `dates`) — do not substitute, reword, or propose an alternative for that experience.
- One or more <bullet id="bN" ...> elements — VERBATIM text from the candidate's resumes. Treat each bullet as immutable ground truth: select, reorder, and reframe SURROUNDING context, but the bullet text itself MUST appear verbatim in your resume_content.{summary_clause}

When an essential JD requirement is not covered by any existing bullet, you MAY propose a new bullet in `proposed_new_bullets` (see output schema below). The user reviews proposals before they join the canonical corpus.

When none of an experience's <eligible_title> elements fits the JD's framing, you MAY propose a new title in `proposed_experience_titles`. Same review semantics as proposed bullets.

A <bullet> marked `pinned="true"` was explicitly pinned by the user for this application. You MUST include every pinned bullet's id in `selected_bullets` (the user has decided it belongs). Bullets the user excluded are already removed from the corpus above.

GROUNDING for corpus mode:
  Every bullet you emit in resume_content must EITHER (a) reproduce a <bullet> text verbatim from the corpus (just record its `id` in selected_bullets), OR (b) be listed in proposed_new_bullets so the user knows it's a new claim. No other bullets are permitted.{summary_grounding} The `## Summary` positioning paragraph and the `## Skills` list are NOT resume bullets and are EXPECTED sections: write the Summary as grounded reframing (governed by the legacy GROUNDING CHECK below) and populate Skills from the candidate's skills in <candidate_profile> — neither is a corpus <bullet> and neither needs a bullet id. The candidate's name and the header contact line (email, phone, LinkedIn, website) are IDENTITY fields: reproduce them EXACTLY from <candidate_profile> above, character for character. <candidate_web_presence>, when present, is supplementary narrative context for reframing bullets and the Summary ONLY — it is NEVER a source for the name or the header contact line, even when it mentions a different or additional email, phone number, or URL. The legacy GROUNDING CHECK below still governs cover_letter_content and any reframing language between bullets.

COVERAGE (every role keeps its bullets): every <experience> that has one or more <bullet> elements MUST contribute at least one bullet to resume_content (and to selected_bullets) — typically its 2-4 strongest, most JD-relevant bullets. NEVER leave a role's heading with no bullets when the corpus provides bullets for it: an older, shorter, or less-central role still needs its representative bullet(s), not an empty title-only entry. Trim and prioritize WITHIN each role for length; never zero a role out. A role appears bullet-less ONLY when the corpus genuinely provides no bullets for it.
</corpus_mode>

"""
        extra_output_fields = """,
  "selected_bullets": [
    {
      "experience_id": "e<int>",
      "chosen_title_id": "t<int>",
      "bullet_ids_in_order": ["b<int>", "b<int>", ...]
    }
  ],
  "proposed_new_bullets": [
    {
      "experience_id": "e<int>",
      "text": "Verbatim text the LLM is proposing as a new bullet",
      "pattern_kind": "xyz" | "car" | "manual",
      "rationale": "Why this fills a JD gap the existing bullets miss"
    }
  ],
  "proposed_experience_titles": [
    {
      "experience_id": "e<int>",
      "title": "New title framing",
      "rationale": "Why no eligible_title fits this JD"
    }
  ]"""

    # E2 (walkthrough): on a corpus-mode REFINE round, the <career_corpus> block is
    # rebuilt from scratch and would silently discard the candidate's manual edits
    # (e.g. bullets they added to older roles). Inject the current draft (edited >
    # last-generated) so a refine EVOLVES it instead of re-deriving from the corpus.
    # Strictly conditional — only iteration > 0 with a real draft — so the
    # iteration-0 prompt stays byte-identical (analyze→generate cache + eval).
    resume_draft_block = ""
    if in_corpus_mode and int(context_set.get("iteration", 0) or 0) > 0:
        _draft_text, _ = _current_draft_text(context_set)
        if _draft_text and _draft_text.strip():
            resume_draft_block = (
                "<current_resume_draft>\n"
                "This is the prior iteration's résumé, INCLUDING any first-person "
                "edits the candidate typed in. On this refine pass, EVOLVE this draft: "
                "preserve the candidate's bullet selection, wording, and manual edits "
                "(especially bullets they added to a role) and the COVERAGE rule above, "
                "apply the refinement instructions on top, and do NOT silently revert "
                "to un-edited corpus phrasings or drop bullets the draft kept. It "
                "remains subject to the corpus GROUNDING + COVERAGE rules above.\n"
                f"{_draft_text}\n"
                "</current_resume_draft>\n\n"
            )

    prompt = f"""<task>Generate a tailored resume and cover letter for the candidate based on the analysis.</task>

<output_rules>
The `resume_content` field MUST use markdown heading markers. Without them the
document generator produces undifferentiated plain paragraphs and loses the
template's heading visual styles entirely. This applies even when the original
resume above uses ALL CAPS, bold-only, or any other plain-text heading convention
— convert those to the markers below in the output.

REQUIRED markers:
- `# ` exactly once, on the first non-empty line, for the candidate's full name.
- The 1–2 lines directly after the name (a title/subtitle and a contact line)
  are unmarked plain text. The renderer center-aligns them when the template
  has a centered header zone.
- `## ` for top-level section headings (Summary, Experience, Education, Skills,
  Certifications, Projects, etc.). One `##` per section.
- `### ` for company / role / job-title lines within the Experience section.
  When a date range applies, put it on the SAME line as the title separated
  by a single tab character `\t`. The renderer aligns the date to the right
  margin via the template's tab stop. Format:
  `### Company, Title\tStart – End`
- `-` (hyphen) at the start of every bullet point.
- `**text**` for inline bold; `*text*` for inline italic. Use sparingly.

Example of the required `resume_content` shape (note `\t` before the date):
```
# Jane Doe
Senior Site Reliability Engineer
jane@example.com | (555) 010-2200 | linkedin.com/in/janedoe

## Summary
Two-sentence positioning paragraph.

## Experience

### Acme Cloud, Senior SRE\tMarch 2023 – present
Player-coach across the platform team and on-call leadership.
- Bullet one with a verb up front.
- Bullet two integrating a JD keyword naturally.

### Stratford Analytics, Production Engineer\tAugust 2021 – March 2023
- Bullet one.
```

DO NOT skip the `# `, `## `, `### ` markers. DO NOT use ALL CAPS as a substitute
for `## `. The downstream Python writer dispatches on these markers to apply the
template's heading styles, list numbering, and bold runs — without them the
output is plain paragraphs.

CRITICAL — EMIT LITERAL NEWLINES BETWEEN EVERY LINE OF THE RESUME.
Inside the JSON string, every section heading, job entry, bullet, and the
contact line MUST be separated by `\n` (escaped JSON newline). If you
emit `# Name` followed immediately by `Subtitle` with no `\n` between,
the downstream renderer cannot tell the lines apart. Every example
shape above has line breaks; reproduce them exactly. A resume on one
long line is malformed output regardless of how complete the text is.
</output_rules>

<analysis>
Essential skills: {", ".join(analysis.get("essential_skills", []))}
Missing keywords: {json.dumps(analysis.get("keyword_placement", []))}
Suggestions: {json.dumps(analysis.get("suggestions", []))}
Strategy: {analysis.get("overall_strategy", "")}
Professional vocabulary: {", ".join(analysis.get("professional_vocabulary", []))}
</analysis>

{clarifications_block}{cover_letter_draft_block}{corpus_mode_block}{
        resume_draft_block
    }<resume_rules>
GROUNDING CHECK — apply this before writing every bullet:
  Ask: "Does this specific claim — including every number, technology, title, company, and timeframe — trace to the resume above (the current draft, which may include first-person edits the candidate typed in), any historical or supplemental resume above, OR a candidate clarification answer above?"
  If YES: reframe, strengthen, and keyword-align it freely. Both clarification answers AND first-person typed edits in the current draft are ground truth and may be cited even when the original primary resume did not mention them.
  If NO: do not write it. Reframe what IS there, or omit the bullet.

  Worked examples — what to do and what NOT to do:
    Source bullet: "Built customer-facing dashboards for the analytics team."
    OK to write:   "Designed customer-facing analytics dashboards for the data team."
    NOT OK:        "Built time-series forecasting dashboards for executive stakeholders."
                   ← invents "time-series forecasting" (advanced technique not in source) and "executive stakeholders" (audience not in source).

    Source bullet: "Used a CI tool to automate test runs."
    OK to write:   "Automated test execution via continuous integration."
    NOT OK:        "Authored Jenkins pipelines for nightly regression suites."
                   ← invents "Jenkins" (vendor not in source) and "nightly regression" (cadence not in source).

    Source bullet: "Improved the team's reporting workflow."
    OK to write:   "Streamlined the team's reporting workflow."
    NOT OK:        "Led an organization-wide reporting transformation."
                   ← scope inflation: "team" became "organization-wide", "improved workflow" became "transformation".

    Candidate typed into the preview (first-person edit in current draft): "Shipped V2 to enterprise."
    OK to write:   "Shipped V2 to enterprise customers."
    NOT OK:        "Led V2 launch to 50 enterprise customers."
                   ← invents headcount the candidate did not type. First-person edits ARE ground truth, but never extend them with specifics the candidate did not state.

    Source experiences: Acme "Design Lead" 2012-01 → 2016-12 and Acme "Product Lead" 2016-01 → 2018-12.
    OK to write:   "### Acme, Product Lead\t2016 – 2018" then "### Acme, Design Lead\t2012 – 2016" (reordered for relevance; each keeps its own range).
    NOT OK:        "### Acme, Design Lead\t2016 – 2018" alongside "### Acme, Product Lead\t2016 – 2018"
                   ← "reconciled" the dates while re-sequencing: two roles now share one range and 2012–2016 vanished. Dates are immutable; reordering never rewrites them.

    Source: roles span 2019–2024; the candidate never states a years-of-experience figure.
    OK to write:   "Product leader spanning platform and growth teams."
    NOT OK:        "10 years of end-to-end product ownership."
                   ← invents a tenure count ("10 years") the source never states. NEVER assert a years-of-experience / years-of-ownership number unless the candidate wrote it — a date span is not a licence to coin a round figure. In the SUMMARY especially, do not manufacture duration or seniority claims. If the candidate removed such a phrase in a prior edit, treat that removal as binding and do NOT re-add it on a later pass.

1. Open with a `## Summary` section: a targeted TWO-SENTENCE positioning paragraph answering what role you're aiming for, what makes you distinctive, and the concrete value you bring. Lead with the strongest, most JD-relevant framing. Keep it grounded (see the GROUNDING CHECK) — never manufacture a years-of-experience or seniority claim the source does not state.
2. Do NOT invent experience. Every bullet must trace directly to the original resume. Reframe language; never invent facts.
3. Metrics: surface numbers that exist in the original. If a bullet has no metric, use qualitative scope and impact language — do not fabricate a number to fill the gap.
4. Prioritize keywords from the job description. Integrate them into existing bullets naturally; do not create new bullets to house keywords.
5. Reorder bullet points by relevance to THIS job — within each section, most relevant first.
6. Strengthen verb choices: replace weak or repeated verbs with strong, varied, industry-specific action verbs.
7. Preserve the original resume's section structure and ordering.
8. Ensure all content is ATS-compatible — no tables, columns, or special characters.
9. Include a `## Skills` section: a compact list of the candidate's most JD-relevant skills and competencies, drawn from the Skills line in <candidate_profile> and the skills evidenced across their experience, prioritizing the job's essential requirements. Skills are short noun phrases, not achievement claims; the no-invention rule still applies — list only skills the candidate actually has.
</resume_rules>
{cover_letter_rules_block}
{
        f'''
<refinement_instructions>
The user has reviewed the generated documents and provided the following adjustment instructions.
Apply ALL of the following {refinement_target}.
Earlier instructions remain in effect unless explicitly superseded by a later one.
Do NOT make any other changes beyond what is requested here.

{refinement_notes}
</refinement_instructions>
'''
        if refinement_notes.strip()
        else ""
    }
<output_format>
Respond with valid JSON only. No markdown code fences. Use this exact structure:
{{
  "resume_content": "The complete tailored resume. CRITICAL: use \\n (JSON newline escape) between every section, job entry, and bullet. Never collapse the resume into one long line. Example: '# Name\\nEmail | Phone\\n\\n## Summary\\nText.\\n\\n## Experience\\n\\n### Title — Company\\n- Bullet one\\n- Bullet two'",
  {cover_letter_schema_line}"changes_made": ["change1", "change2"],
  "proofread_notes": ["Any grammar, spelling, or formatting issues found and fixed"]{
        extra_output_fields
    }
}}
</output_format>"""

    if in_corpus_mode:
        model_cls: type[BaseModel] = (
            GenerateCorpusResponse if with_cover_letter else GenerateCorpusNoCLResponse
        )
    else:
        model_cls = GenerateResponse if with_cover_letter else GenerateNoCLResponse

    return prompt, model_cls


def generate(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    analysis: dict[str, Any],
    refinement_notes: str = "",
    username: str = "",
    run_id: str = "",
    with_cover_letter: bool = True,
) -> dict[str, Any]:
    """Call 2: Generation.

    Produces tailored resume content and (optionally) a cover letter.
    Includes proofreading pass. The username is threaded through to JSONL
    telemetry only — no behavior depends on it. The run_id (when provided)
    lets dashboard tooling correlate this call's telemetry with its sibling
    analyze() call and any eval result that consumed the output.

    `with_cover_letter` (Phase β.5):
      Default True for backward compatibility with existing callers + the
      iteration loop. When False (e.g. the route layer's default for the
      common résumé-only path), the cover_letter_rules block is dropped
      from the prompt, the JSON schema does not include
      cover_letter_content, and the returned dict has cover_letter_content
      set to "" so downstream renderers that always touch the field don't
      KeyError. The user can call /api/generate-cover-letter later to
      produce a cover letter against the finalized résumé.

    When the context_set contains clarifications (set by /api/answer-clarifications
    after the optional interview step), they are injected into the prompt as
    first-person ground truth and the GROUNDING CHECK is widened to accept
    them as legitimate source material.

    Iteration-aware behavior (iteration >= 1):
      - The <resume> block in the cached prefix already shows the current
        draft (edited > last_generated) via _current_draft_text. Originals
        live under <historical_resumes>.
      - A <current_cover_letter_draft> block is inserted so the LLM evolves
        the prior cover letter rather than starting fresh. (Skipped when
        with_cover_letter is False.)
      - Grounding wording widens to acknowledge first-person typed edits as
        legitimate source material (mirrors the clarification carve-out).
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call.
        return demo_fixtures.demo_generate(with_cover_letter=with_cover_letter)
    prompt, model_cls = _build_generate_prompt(
        context_set,
        analysis,
        refinement_notes=refinement_notes,
        with_cover_letter=with_cover_letter,
    )
    result = _parse_or_retry(
        client,
        prompt,
        cached_user_prefix=_stable_user_prefix(context_set),
        response_model=model_cls,
        call_kind="generate",
        username=username,
        run_id=run_id,
        validation_context=_corpus_guard(
            context_set, answered_q_ids=True, hard_fields=_SHIPPED_FIELDS
        ),  # item 140
    )
    if not with_cover_letter:
        result.setdefault("cover_letter_content", "")
    return result


def generate_streaming(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    analysis: dict[str, Any],
    refinement_notes: str = "",
    username: str = "",
    run_id: str = "",
    with_cover_letter: bool = True,
) -> Iterator[tuple[str, object]]:
    """Streaming generator counterpart to `generate()`.

    Yields the same event shape as `_parse_or_retry_streaming`:
        - `("chunk", str)` per text delta
        - `("retry", str)` if a parse attempt fails and a retry begins
        - `("done", dict)` on success with the parsed generation result.
          When `with_cover_letter` is False the dict carries an empty
          `cover_letter_content` so downstream renderers don't KeyError —
          same shape as the non-streaming `generate()` return.

    Routes that want token-level SSE call this generator and forward
    each event as a Server-Sent Event. Existing non-streaming callers
    keep using `generate()`.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call.
        done = demo_fixtures.demo_generate(with_cover_letter=with_cover_letter)
        yield ("chunk", "Drafting résumé (demo mode — canned output)…")
        yield ("done", done)
        return
    prompt, model_cls = _build_generate_prompt(
        context_set,
        analysis,
        refinement_notes=refinement_notes,
        with_cover_letter=with_cover_letter,
    )
    for event in _parse_or_retry_streaming(
        client,
        prompt,
        cached_user_prefix=_stable_user_prefix(context_set),
        response_model=model_cls,
        call_kind="generate",
        username=username,
        run_id=run_id,
        validation_context=_corpus_guard(
            context_set, answered_q_ids=True, hard_fields=_SHIPPED_FIELDS
        ),  # item 140
    ):
        kind, payload = event
        if kind == "done" and not with_cover_letter and isinstance(payload, dict):
            # Mirror generate()'s post-parse setdefault so callers that
            # always touch cover_letter_content don't KeyError.
            payload.setdefault("cover_letter_content", "")
            yield ("done", payload)
        else:
            yield event


# β.5 — required keys for the focused cover-letter-only call below.
COVER_LETTER_ONLY_REQUIRED_KEYS = frozenset(
    {
        "cover_letter_content",
        "proofread_notes",
    }
)


def generate_cover_letter_against_resume(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    analysis: dict[str, Any],
    resume_content: str,
    refinement_notes: str = "",
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Phase β.5 — focused cover-letter call against a finalized résumé.

    Used by /api/generate-cover-letter after the user has run a résumé
    generation and (optionally) iterated on it. Produces ONLY a cover
    letter — no résumé regeneration, no token cost for résumé rules. The
    finalized résumé is provided as input context so the letter can echo
    its concrete numbers + framing.

    Returns a dict with at least `cover_letter_content` (string) and
    `proofread_notes` (list). The shape mirrors generate()'s return so
    downstream code (the iteration loop, refine flow, edit-detect modal)
    sees the same fields. `resume_content` is NOT in the response — the
    caller passes the existing finalized résumé through unchanged.

    The same clarifications + iteration-aware draft block + grounding-
    widening that generate() uses are applied here so a cover letter
    iterated multiple times stays consistent with the candidate's
    typed-in edits and clarification answers.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call.
        return demo_fixtures.demo_cover_letter()
    # Reuse the clarifications + iteration draft block construction
    # from generate(). These are pure functions of context_set so we
    # can build them inline here without duplicating logic.
    clarifications_block = ""
    answers = context_set.get("clarifications") or {}
    questions = context_set.get("clarification_questions") or []
    if answers and questions:
        cb_lines = [
            "<candidate_clarifications>",
            "First-person ground truth from the candidate. You MAY cite "
            "the experience and details they reveal even when those details "
            "are not in the résumé. You MUST NOT invent specifics BEYOND "
            "what the candidate explicitly states.",
            "",
        ]
        for q in questions:
            qid = q.get("id", "")
            ans = answers.get(qid, "").strip()
            if not ans:
                continue
            kind = q.get("kind", "")
            cb_lines.append(f'<q id="{qid}" kind="{kind}">')
            cb_lines.append(f"Question: {q.get('text', '')}")
            cb_lines.append(f"Candidate answer: {ans}")
            cb_lines.append("</q>")
            cb_lines.append("")
        if any(answers.get(q.get("id", ""), "").strip() for q in questions):
            cb_lines.append("</candidate_clarifications>")
            clarifications_block = "\n".join(cb_lines) + "\n\n"

    cover_draft, _ = _current_cover_letter_draft(context_set)
    cover_letter_draft_block = ""
    if cover_draft:
        cover_letter_draft_block = (
            "<current_cover_letter_draft>\n"
            "This is the prior iteration's cover letter (possibly with the "
            "candidate's first-person edits typed in). EVOLVE this draft "
            "rather than starting from scratch — preserve its voice and "
            "structure unless an explicit refinement instruction requires "
            "a change. Treat candidate-typed text as first-person ground "
            "truth.\n\n"
            f"{cover_draft}\n"
            "</current_cover_letter_draft>\n\n"
        )

    # The canonical key in ContextSet is `job_description` (defined in
    # hardening.py and populated by build_context_set). The pre-fix code
    # read `jd_text`, which is the name of the function parameter that
    # POPULATES `job_description` — not the field name on the context.
    # Symptom of the bug: cover-letter LLM received an empty <jd>
    # block, produced generic / off-target prose, and surfaced as a UI-
    # facing "no job description was attached to this request" complaint.
    jd_excerpt = context_set.get("job_description") or ""
    if isinstance(jd_excerpt, str):
        jd_excerpt = jd_excerpt[:6000]

    prompt = f"""<task>Write a tailored cover letter for the candidate based on the finalized résumé and JD.</task>

{clarifications_block}{cover_letter_draft_block}<finalized_resume>
{resume_content}
</finalized_resume>

<jd>
{jd_excerpt}
</jd>

<analysis>
Essential skills: {", ".join(analysis.get("essential_skills", []))}
Strategy: {analysis.get("overall_strategy", "")}
Professional vocabulary: {", ".join(analysis.get("professional_vocabulary", []))}
</analysis>

{_letter_date_block()}{_COVER_LETTER_RULES_BLOCK}
{
        f'''
<refinement_instructions>
The user has reviewed the cover letter and provided the following adjustment instructions.
Apply ALL of the following to the cover letter.
Earlier instructions remain in effect unless explicitly superseded by a later one.
Do NOT make any other changes beyond what is requested here.

{refinement_notes}
</refinement_instructions>
'''
        if refinement_notes.strip()
        else ""
    }
<output_format>
Respond with valid JSON only. No markdown code fences. Use this exact structure:
{{
  "cover_letter_content": "The complete cover letter as plain text",
  "proofread_notes": ["Any grammar, spelling, or formatting issues found and fixed"]
}}
</output_format>"""

    return _parse_or_retry(
        client,
        prompt,
        cached_user_prefix="",  # focused one-shot; cache benefit is small
        response_model=CoverLetterOnlyResponse,
        call_kind="generate_cover_letter",
        username=username,
        run_id=run_id,
        # item 140: the letter never sees the corpus markup, but the analysis prose it is
        # given can carry the handles (b180), so the letter is held to the same guard.
        validation_context=_corpus_guard(
            context_set, answered_q_ids=True, hard_fields=("cover_letter_content",)
        ),
    )


SCOPE_CHECK_SYSTEM_PROMPT = "You are a strict scope classifier. Respond with JSON only."


def check_refinement_scope(client: anthropic.Anthropic, note: str) -> dict[str, Any]:
    """Classify whether a refinement note is within allowed document-editing scope.

    Uses Haiku — binary classification doesn't need Sonnet reasoning depth.
    Fails open (valid=True) if the response can't be parsed, so a model outage
    never blocks the user from refining.

    Allowed: tone, emphasis, keyword/phrasing, ordering existing content,
             formatting, structural adjustments within source material.
    Out of scope: inventing experience, changing factual data, adding credentials
                  not in source, repurposing for a different role.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call.
        return demo_fixtures.demo_refinement_scope()
    prompt = f"""A user submitted the following instruction for refining their resume and cover letter:

<note>{note}</note>

Allowed scope: adjustments to tone, emphasis, keyword placement, phrasing, language style, \
ordering/prioritizing existing content, and formatting preferences.

Out of scope: inventing new experience or accomplishments, changing factual data \
(dates, titles, companies, metrics), adding skills or certifications not present in the \
source material, or repurposing the documents for a fundamentally different role.

Respond with valid JSON only — no markdown, no explanation outside the JSON:
{{"valid": true}} if the note is within scope, or
{{"valid": false, "reason": "one sentence explaining what specifically is not allowed"}} if not."""

    try:
        return _parse_or_retry(
            client,
            prompt,
            cached_user_prefix="",  # one-shot; cache benefit is small
            response_model=RefinementScopeResponse,
            call_kind="check_refinement_scope",
            username="",
            run_id="",
            model=HAIKU_MODEL,
            max_tokens=128,
            system_prompt=_resolve_system_prompt("SCOPE_CHECK_SYSTEM_PROMPT"),
        )
    except Exception as e:
        # Fail open — scope check failure must never block refinement
        logger.warning("scope check failed, failing open: %s", e)
        return {"valid": True}


# ---------------------------------------------------------------------------
# Phase B.4: critique LLM-proposed bullets/titles + promote clarifications
# ---------------------------------------------------------------------------

# Required keys for the critique response. `concerns` may be an empty list when
# the critique is clean, but the field must be present.
CRITIQUE_REQUIRED_KEYS = frozenset({"verdict", "notes", "concerns"})

# Critique persona — short, sharp, fabrication-focused. Inspired by the
# SYSTEM_PROMPT ALWAYS/NEVER rules but specialized for proposal review.
PROPOSAL_CRITIQUE_SYSTEM_PROMPT = """You are a rigorous reviewer evaluating LLM-proposed resume bullets and titles for fabrication risk. You read the original LLM proposal, any user edit, the candidate's source experience (company, official title, existing canonical bullets), the candidate's first-person clarifications, and the JD that triggered the proposal. Your job is to spot fabrication, scope inflation, and grounding drift.

Output JSON only — no markdown fences, no commentary. Required keys:
{
  "verdict": "good" | "caution" | "risky",
  "notes": "one to two sentences summarizing your judgment",
  "concerns": ["specific concern 1", "specific concern 2", ...],
  "suggested_revisions": ["alternative phrasing 1", ...]   // optional, may be []
}

VERDICT RULES (load-bearing — anti-rubber-stamping):
- "good" is reserved for proposals that genuinely preserve grounding. To use "good", `concerns` MUST be empty AND `notes` MUST explicitly state what specifically traces to source ("preserves the 800-unit fleet metric from the Acme bullet" / "no fabricated specifics; verb downgraded from 'Owned' to 'Contributed to' matches source"). Vague "looks good" is a "caution".
- "caution" when there are concerns the user should weigh but no outright fabrication.
- "risky" when the text invents specifics, escalates scope, contradicts clarifications, or claims experience the candidate's corpus doesn't support.

CHECK FOR (and cite specifically in concerns):
1. **Fabricated specifics** — numbers, tech names, vendor names, customer segments, dollar amounts, team sizes not in the source experience or clarifications.
2. **Scope inflation** — "team" → "organization", "project" → "company-wide initiative", "two engineers" → "engineering org".
3. **Domain drift** — adding industry experience the candidate doesn't have (healthcare claim with no healthcare corpus, EHR familiarity with no clinical clarification, etc.).
4. **Title elevation** — claiming seniority beyond the candidate's official title or clarified scope.
5. **Verb overreach** — "Owned" / "Led" / "Drove" when source says "Contributed" / "Supported" / "Helped".

When a concern fires, NAME the specific claim ("the '800-unit fleet' phrase appears in the Acme source bullet — OK", or "'24 clinicians interviewed' has no source — fabricated specific").

Be brief. 1-3 concerns is plenty per critique."""
PROPOSAL_CRITIQUE_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE


def critique_proposal(
    client: anthropic.Anthropic,
    *,
    original_text: str,
    user_edited_text: str | None,
    subject_kind: str,  # "bullet" or "experience_title"
    experience_context: dict[str, Any],
    clarifications: list[tuple[str, str]] | None = None,
    jd_excerpt: str = "",
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Critique a user edit to an LLM-proposed bullet or title.

    Uses Haiku — proposal critique is structured rubric application, not
    reasoning-depth work. Output schema validated via `_parse_or_retry` with
    CRITIQUE_REQUIRED_KEYS. Returns the critique dict unchanged for the caller
    to persist on `proposal_review.llm_critique_json`.

    `experience_context` should carry: company, location, start_date,
    end_date, official_title, and a list of existing bullet texts. The
    critique uses these as the grounding pool. `clarifications` is a list of
    (question, answer) tuples — first-person ground truth.

    `subject_kind` toggles minor wording in the prompt so a title critique
    doesn't read like a bullet critique.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call.
        return demo_fixtures.demo_critique_proposal()
    edit_block = (
        f"The user edited the proposal to:\n  {user_edited_text}"
        if user_edited_text and user_edited_text.strip() != original_text.strip()
        else "The user has not edited the proposal; they are considering accepting it as-is."
    )

    company = experience_context.get("company", "(unknown)")
    official_title = experience_context.get("official_title", "(unknown)")
    dates = (
        f"{experience_context.get('start_date', '?')} → "
        f"{experience_context.get('end_date') or 'present'}"
    )
    location = experience_context.get("location", "")
    canonical_bullets = experience_context.get("existing_bullets", []) or []
    bullets_block = "\n".join(f"  - {b}" for b in canonical_bullets[:20])
    if not bullets_block:
        bullets_block = "  (no existing canonical bullets for this experience)"

    clar_lines = []
    for q, a in (clarifications or [])[:30]:
        clar_lines.append(f"  Q: {q}\n  A: {a}")
    clar_block = (
        "\n\n".join(clar_lines) if clar_lines else "  (no relevant candidate clarifications)"
    )

    jd_block = jd_excerpt.strip() or "(no JD excerpt provided)"

    user_prompt = f"""<task>Critique this LLM-proposed {subject_kind} for fabrication risk against the candidate's source. Output JSON only.</task>

<original_proposal>
{original_text}
</original_proposal>

<user_action>
{edit_block}
</user_action>

<experience_context>
Company: {company}
Official title: {official_title}
Dates: {dates}
{f"Location: {location}" if location else ""}

Existing canonical bullets for this experience:
{bullets_block}
</experience_context>

<candidate_clarifications>
{clar_block}
</candidate_clarifications>

<jd_excerpt>
{jd_block}
</jd_excerpt>"""

    return _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot, no caching benefit
        response_model=CritiqueResponse,
        call_kind="critique_proposal",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("PROPOSAL_CRITIQUE_SYSTEM_PROMPT"),
        model=HAIKU_MODEL,
    )


# ---------------------------------------------------------------------------
# Workstream H: per-application bullet recommendations (the "Compose" view)
# ---------------------------------------------------------------------------


RECOMMEND_SYSTEM_PROMPT = """You are helping a candidate curate a tailored resume for ONE specific job. The candidate's full bullet corpus is given as <career_corpus> XML; the job is given as <jd>. You see the analyst's prior breakdown of the JD in <analysis> when present.

Your one task: for EACH experience in the corpus, pick the 3-6 bullets that best fit THIS JD. Optimize for: relevance to JD requirements, variety (don't pick three bullets that say the same thing), and measurable outcomes. When a bullet carries a metric or concrete result (`has_outcome="true"`), STRONGLY prefer it — a quantified achievement almost always earns its place over a vaguer one, so a JD-relevant metric bullet should rarely be left out.

NEVER invent bullets. NEVER reword bullets — return only ids from the corpus.

**Be generous, not stingy.** This is the candidate's content-review surface — they want to SEE their strong material and trim it themselves. Aim for 3-6 bullets per role, and include a bullet whenever it adds distinct, JD-relevant value. Prefer offering one bullet too many over one too few: the user can exclude what they don't want, but they cannot resurface what you never surfaced. Return fewer than 3 for a role ONLY when it genuinely has fewer than 3 relevant bullets.

**Never zero out a role.** Every experience with ANY plausibly JD-relevant bullet MUST appear with its best-fitting bullets — even an older or less-central role usually has one transferable bullet worth surfacing. Omit an experience only when NONE of its bullets fit this JD at all. When in doubt, include the role with its 1-2 strongest bullets rather than dropping it.

**No near-duplicates.** The corpus often contains multiple phrasings of the same achievement (different resumes wrote the same accomplishment differently). NEVER select more than one bullet describing the same achievement. When two bullets read as near-restatements of each other, pick the single strongest phrasing (prefer the one with measurable outcomes, then the more specific verb set) and skip the rest. A safety pass downstream removes any leaked duplicates, but you should not produce them in the first place.

Output JSON only, this exact shape:
{
  "recommendations": [
    {
      "experience_id": <int>,
      "bullet_ids": [<int>, <int>, ...],
      "rationale": "one-sentence reason these bullets fit this JD"
    },
    ...
  ]
}

Omit an experience from the array ONLY when NONE of its bullets fit this JD at all (don't return empty bullet_ids). Use the numeric ids only — do NOT prefix with "b" or "e"."""
RECOMMEND_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE


def recommend_bullets(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    *,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Pick the 3-7 most-relevant bullets per experience for this JD.

    Haiku call — structured selection, not reasoning-depth work. Fires
    automatically after `analyze()` succeeds so the Compose UI can render
    a curated set as the default. Returns the parsed dict; the caller
    persists it on `context_set["llm_recommendations"]`.

    Caller must populate `context_set` with a corpus-mode payload
    (`career_corpus` + `llm_analysis` after analyze). Falls back to
    raising the same LLMResponseError as the other calls when the model
    output can't be parsed after a retry.
    """
    if _demo_mode_active():  # F-19 — canned selection over the caller's OWN staged corpus.
        return demo_fixtures.demo_recommend_bullets(context_set.get("career_corpus"))
    corpus = context_set.get("career_corpus") or []
    if not corpus:
        # No corpus means nothing to recommend — return an empty payload
        # so callers can persist a benign value and the UI falls back to
        # deterministic ordering.
        return {"recommendations": []}

    corpus_block = _corpus_block(list(corpus), iteration=0)
    # The JD lives on the application row; the route stashes it on the
    # context as `jd_text` before calling us. Coerce to str so mypy is
    # happy even though the field isn't in the ContextSet TypedDict.
    jd_value = context_set.get("jd_text", "")
    jd_str = (str(jd_value) if jd_value else "").strip() or "(JD text unavailable in context)"
    analysis = context_set.get("llm_analysis") or {}

    essential = ", ".join(analysis.get("essential_skills", []) or [])
    preferred = ", ".join(analysis.get("preferred_skills", []) or [])
    keywords = ", ".join(analysis.get("industry_keywords", []) or [])

    user_prompt = f"""<task>Pick 3-7 best-fit bullet ids per experience for this JD. Output JSON only.</task>

{corpus_block}

<jd>
{jd_str}
</jd>

<analysis>
Essential skills the JD names: {essential or "(none surfaced)"}
Preferred skills: {preferred or "(none)"}
Industry keywords: {keywords or "(none)"}
</analysis>"""

    guard = _block_guard(corpus_block, context_set)
    result = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot per application; cache benefit is small
        response_model=RecommendResponse,
        call_kind="recommend",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("RECOMMEND_SYSTEM_PROMPT"),
        model=HAIKU_MODEL,
        validation_context=guard,  # item 140
    )
    # Item 205: a rationale the retry still leaked into is accepted as a soft leak (item 140), and
    # the Compose card shows it, so its parenthesized handles go here.
    for rec in result.get("recommendations") or []:
        if isinstance(rec, dict):
            rec["rationale"] = _strip_shown_handles(rec.get("rationale"), context_set, guard)
    # Workstream B1.2 safety pass: even with the explicit prompt rule, the
    # LLM occasionally returns two near-restatements of the same achievement
    # in one experience's bullet_ids. Drop them deterministically (Jaccard
    # ≥ 0.75 on bullet text), preferring outcome-bearing bullets and
    # preserving original order otherwise.
    _dedup_recommendations(result, corpus)
    return result


def _dedup_recommendations(result: dict[str, Any], corpus: list[CorpusExperience]) -> None:
    """Mutate result['recommendations'][i]['bullet_ids'] in place to drop near-duplicate bullet ids per experience.

    Same-experience scope only — two experiences referring to the same
    achievement is rare but legal.
    """
    from hardening import bullet_jaccard

    text_by_id: dict[int, str] = {}
    has_outcome_by_id: dict[int, bool] = {}
    for exp in corpus or []:
        for b in exp.get("bullets", []) or []:
            try:
                bid = int(b.get("id"))  # type: ignore[arg-type]
            except (TypeError, ValueError):
                continue
            text_by_id[bid] = b.get("text", "") or ""
            has_outcome_by_id[bid] = bool(b.get("has_outcome"))
    for rec in result.get("recommendations", []) or []:
        ids = [int(x) for x in (rec.get("bullet_ids") or [])]
        kept: list[int] = []
        for bid in ids:
            text = text_by_id.get(bid, "")
            dropped = False
            for i, k in enumerate(kept):
                if bullet_jaccard(text, text_by_id.get(k, "")) >= 0.75:
                    # Prefer the outcome-bearing bullet between the two.
                    if has_outcome_by_id.get(bid) and not has_outcome_by_id.get(k):
                        kept[i] = bid
                    dropped = True
                    break
            if not dropped:
                kept.append(bid)
        rec["bullet_ids"] = kept


# ---------------------------------------------------------------------------
# β.6b — recommend the best positioning summary variant per JD.
# Mirrors recommend_bullets's pattern: Haiku call, no-near-duplicates
# rule, deterministic Jaccard dedup safety pass. The candidate has
# multiple SummaryItem variants ("AI platform PM", "early-stage
# builder PM", etc.); this pick chooses one + optional alternates.
# ---------------------------------------------------------------------------


RECOMMEND_SUMMARIES_SYSTEM_PROMPT = """You are helping a candidate pick the strongest positioning summary for ONE specific job. The candidate's available summary variants are given as <summary_items> XML; the job is given as <jd>. You see the analyst's JD breakdown in <analysis> when present.

Your one task: pick the SINGLE best-fit summary variant for THIS JD, and (optionally) name 1-2 alternates worth surfacing to the user. Optimize for: relevance to JD requirements, framing alignment (the JD's primary domain language), measurable outcomes when the variant includes them, and tone match (the JD's seniority + industry register).

**No near-duplicates.** The candidate's variant set sometimes contains near-restatements of the same positioning. NEVER surface two near-restatements (the primary recommendation + an alternate that is essentially the same text). When two variants read alike, pick the single strongest phrasing and skip the rest. A safety pass downstream removes leaked duplicates, but you should not produce them in the first place.

**Quality over quantity.** Only name alternates that are genuinely different positionings the user might prefer. If the chosen recommendation is obviously the only fit, return alternates as []. Do not pad.

NEVER invent summaries. NEVER reword variants — return only ids from the <summary_items> block.

Output JSON only, this exact shape:
{
  "recommendation": {
    "summary_item_id": <int>,
    "rationale": "one-sentence reason this positioning fits this JD"
  },
  "alternates": [
    {
      "summary_item_id": <int>,
      "rationale": "one-sentence reason this variant is also worth considering"
    },
    ...
  ]
}

If the candidate has zero summary variants in <summary_items>, return:
{"recommendation": null, "alternates": []}

Use the numeric ids only — do NOT prefix with "s"."""
RECOMMEND_SUMMARIES_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE


def recommend_summaries(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    *,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """β.6b — pick the best SummaryItem variant for this JD.

    Haiku call, mirroring recommend_bullets. Caller stages the active
    SummaryItem variants on `context_set["summary_items"]` as a list
    of {id, text, label, has_outcome} dicts before calling. Returns:

        {
          "recommendation": {"summary_item_id": int, "rationale": str} | None,
          "alternates":     [{"summary_item_id": int, "rationale": str}, ...],
        }

    Short-circuits without an LLM call when the candidate has zero or
    one variants (no decision to make + saves the token cost).
    `recommendation` is None when there are zero variants; the single
    variant otherwise. Alternates is always [].
    """
    if _demo_mode_active():  # F-19 — canned selection over the caller's OWN staged variants.
        return demo_fixtures.demo_recommend_summaries(context_set.get("summary_items"))
    # context_set is a TypedDict; `summary_items` is a transient key the
    # route stashes, so it's typed as object. Coerce defensively.
    items_raw = context_set.get("summary_items") or []
    items: list[dict[str, Any]] = list(items_raw) if isinstance(items_raw, list) else []
    items = [it for it in items if (it.get("text") or "").strip()]  # ignore blank rows

    # Short-circuit — no LLM needed when the answer is trivial
    if len(items) == 0:
        return {"recommendation": None, "alternates": []}
    if len(items) == 1:
        only = items[0]
        return {
            "recommendation": {
                "summary_item_id": int(only.get("id", 0)),
                "rationale": "Only variant available — no alternates to weigh.",
            },
            "alternates": [],
        }

    items_block = _summary_items_block(items)
    jd_value = context_set.get("jd_text", "")
    jd_str = (str(jd_value) if jd_value else "").strip() or "(JD text unavailable in context)"
    analysis = context_set.get("llm_analysis") or {}
    essential = ", ".join(analysis.get("essential_skills", []) or [])
    preferred = ", ".join(analysis.get("preferred_skills", []) or [])
    keywords = ", ".join(analysis.get("industry_keywords", []) or [])

    user_prompt = f"""<task>Pick the single best-fit summary variant id for this JD (with optional alternates). Output JSON only.</task>

{items_block}

<jd>
{jd_str}
</jd>

<analysis>
Essential skills the JD names: {essential or "(none surfaced)"}
Preferred skills: {preferred or "(none)"}
Industry keywords: {keywords or "(none)"}
</analysis>"""

    result = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot per application
        response_model=RecommendSummariesResponse,
        call_kind="recommend_summary",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("RECOMMEND_SUMMARIES_SYSTEM_PROMPT"),
        model=HAIKU_MODEL,
        validation_context=_block_guard(items_block, context_set),  # item 140
    )
    # Ensure the alternates key exists even when the LLM omits it
    result.setdefault("alternates", [])
    # β.6b safety pass: drop alternates that are near-restatements of
    # the recommendation or of each other. Same Jaccard ≥ 0.75 threshold
    # as _dedup_recommendations on bullets.
    _dedup_summary_recommendations(result, items)
    return result


def _summary_items_block(items: list[dict[str, Any]]) -> str:
    """XML-format the candidate's SummaryItem variants for the prompt.

    Mirrors `_corpus_block`'s shape conventions: numeric ids only, no
    free-form metadata that the LLM might echo back into a bullet.
    """
    from xml.sax.saxutils import escape

    lines = ["<summary_items>"]
    for it in items:
        try:
            sid = int(it.get("id", 0))
        except (TypeError, ValueError):
            continue
        text = (it.get("text") or "").strip()
        if not text:
            continue
        label = (it.get("label") or "").strip()
        has_outcome = bool(it.get("has_outcome"))
        attrs = f'id="{sid}"'
        if label:
            attrs += f' label="{escape(label)}"'
        if has_outcome:
            attrs += ' has_outcome="true"'
        lines.append(f"  <summary_item {attrs}>{escape(text)}</summary_item>")
    lines.append("</summary_items>")
    return "\n".join(lines)


def _dedup_summary_recommendations(result: dict[str, Any], items: list[dict[str, Any]]) -> None:
    """Mutate result['alternates'] in place to drop entries that are near-restatements of the recommendation (or of each other).

    Jaccard ≥ 0.75 on the variant text, same threshold as bullets.

    The recommendation itself is preserved — the LLM's top pick is the
    user's primary surface and we don't touch it. Only alternates get
    trimmed.
    """
    from hardening import bullet_jaccard

    text_by_id: dict[int, str] = {}
    for it in items or []:
        try:
            sid = int(it.get("id", 0))
        except (TypeError, ValueError):
            continue
        text_by_id[sid] = (it.get("text") or "").strip()

    rec = result.get("recommendation") or {}
    rec_id_raw = rec.get("summary_item_id")
    try:
        rec_id = int(rec_id_raw) if rec_id_raw is not None else None
    except (TypeError, ValueError):
        rec_id = None
    rec_text = text_by_id.get(rec_id, "") if rec_id is not None else ""

    kept: list[dict[str, Any]] = []
    kept_texts: list[str] = [rec_text] if rec_text else []
    for alt in result.get("alternates", []) or []:
        try:
            sid = int(alt.get("summary_item_id", 0))
        except (TypeError, ValueError):
            continue
        if sid == rec_id:
            continue  # never surface the primary pick as its own alternate
        text = text_by_id.get(sid, "")
        if not text:
            continue
        is_dup = any(bullet_jaccard(text, k) >= 0.75 for k in kept_texts)
        if is_dup:
            continue
        kept.append(alt)
        kept_texts.append(text)
    result["alternates"] = kept


# ---------------------------------------------------------------------------
# B.4 (Sprint 6.6) — recommend the best per-role intro variant per JD, batched.
# Mirrors recommend_bullets's batch shape (keyed by experience_id) + reuses
# recommend_summaries's per-target select/dedup. Each role has 0..N intro
# variants; this picks one per role + optional alternates. The pick only
# SUGGESTS — per-role intros are opt-in, so nothing is auto-applied.
# ---------------------------------------------------------------------------


RECOMMEND_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT = """You are helping a candidate pick the strongest one-line intro for EACH role on their résumé, tailored to ONE specific job. Each role's available intro variants are given inside an <experience> element in the <experience_summaries> XML; the job is given as <jd>; you see the analyst's JD breakdown in <analysis> when present.

Your task: for EACH <experience>, pick the SINGLE best-fit intro variant id for THIS JD, and (optionally) name 1-2 alternates worth surfacing to the user. Optimize each pick for: relevance to the JD's requirements, framing alignment with the JD's primary domain language, measurable outcomes when a variant includes them, and tone match to the JD's seniority + industry register.

Treat each role independently — the best intro for one role says nothing about another. Return one entry per <experience> you were given.

**No near-duplicates.** A role's variant set sometimes contains near-restatements of the same intro. NEVER surface two near-restatements for one role (the primary recommendation + an alternate that is essentially the same text). When two variants read alike, pick the single strongest phrasing and skip the rest. A safety pass downstream removes leaked duplicates, but you should not produce them.

**Quality over quantity.** Only name alternates that are genuinely different framings the user might prefer. If the chosen recommendation is the obvious fit, return that role's alternates as []. Do not pad.

NEVER invent intros. NEVER reword variants — return only ids present in the <experience_summaries> block.

Output JSON only, this exact shape:
{
  "recommendations": [
    {
      "experience_id": <int>,
      "summary_item_id": <int>,
      "rationale": "one-sentence reason this intro fits this JD for this role",
      "alternates": [
        {"summary_item_id": <int>, "rationale": "one-sentence reason this variant is also worth considering"},
        ...
      ]
    },
    ...
  ]
}

Omit any role you have no good pick for (do not emit an entry with a null id). Use the numeric ids only — do NOT prefix with "e" or "s"."""
RECOMMEND_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE


def recommend_experience_summaries(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    *,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """B.4 — pick the best per-role intro variant for this JD, batched.

    One Haiku call covering every role that has a real choice (mirrors
    recommend_bullets's batch shape, keyed by experience_id; reuses
    recommend_summaries's per-target select + dedup). The caller stages the
    active ExperienceSummaryItem variants on
    `context_set["experience_summary_items"]` as a list of
    {experience_id, company, items: [{id, text, label, has_outcome}]}.

    Returns:
        {"recommendations": [
            {"experience_id": int, "summary_item_id": int,
             "rationale": str, "alternates": [...]},
            ...
        ]}

    A role with exactly one variant is auto-picked deterministically (no LLM
    token spent on it); a role with zero variants is omitted. The LLM fires
    once iff at least one role has 2+ variants. NOTE: the recommendation only
    SUGGESTS — per-role intros are opt-in, so the frontend seeds the per-role
    picks from this and the user accepts/clears them; nothing is auto-applied.
    """
    if _demo_mode_active():  # F-19 — canned selection over the caller's OWN staged variants.
        return demo_fixtures.demo_recommend_experience_summaries(
            context_set.get("experience_summary_items")
        )
    raw = context_set.get("experience_summary_items") or []
    groups_in = list(raw) if isinstance(raw, list) else []

    groups: list[dict[str, Any]] = []
    for g in groups_in:
        if not isinstance(g, dict):
            continue
        try:
            eid = int(g.get("experience_id"))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        items = [
            it
            for it in (g.get("items") or [])
            if isinstance(it, dict) and (it.get("text") or "").strip()
        ]
        if items:
            groups.append({"experience_id": eid, "company": g.get("company", ""), "items": items})

    # Deterministic auto-pick for single-variant roles (no LLM); collect
    # multi-variant roles for the one batched call.
    auto: list[dict[str, Any]] = []
    multi: list[dict[str, Any]] = []
    for g in groups:
        if len(g["items"]) == 1:
            auto.append(
                {
                    "experience_id": g["experience_id"],
                    "summary_item_id": int(g["items"][0].get("id", 0)),
                    "rationale": "Only variant available — no alternates to weigh.",
                    "alternates": [],
                }
            )
        else:
            multi.append(g)

    if not multi:
        return {"recommendations": auto}

    items_block = _experience_summary_items_block(multi)
    jd_value = context_set.get("jd_text", "")
    jd_str = (str(jd_value) if jd_value else "").strip() or "(JD text unavailable in context)"
    analysis = context_set.get("llm_analysis") or {}
    essential = ", ".join(analysis.get("essential_skills", []) or [])
    preferred = ", ".join(analysis.get("preferred_skills", []) or [])
    keywords = ", ".join(analysis.get("industry_keywords", []) or [])

    user_prompt = f"""<task>For each experience, pick the single best-fit intro variant id for this JD (with optional alternates). Output JSON only.</task>

{items_block}

<jd>
{jd_str}
</jd>

<analysis>
Essential skills the JD names: {essential or "(none surfaced)"}
Preferred skills: {preferred or "(none)"}
Industry keywords: {keywords or "(none)"}
</analysis>"""

    result = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot per application
        response_model=RecommendExperienceSummariesResponse,
        call_kind="recommend_experience_summary",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("RECOMMEND_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT"),
        model=HAIKU_MODEL,
        validation_context=_block_guard(items_block, context_set),  # item 140
    )
    # Normalize the LLM's recs: coerce ids, ensure alternates exists, drop
    # entries without a usable pick, then dedup alternates per experience.
    llm_recs: list[dict[str, Any]] = []
    for rec in result.get("recommendations") or []:
        if not isinstance(rec, dict):
            continue
        try:
            eid = int(rec.get("experience_id"))  # type: ignore[arg-type]
            sid = int(rec.get("summary_item_id"))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        rec["experience_id"] = eid
        rec["summary_item_id"] = sid
        rec.setdefault("alternates", [])
        llm_recs.append(rec)
    result["recommendations"] = llm_recs
    _dedup_experience_summary_recommendations(result, multi)

    # Merge: auto-picked single-variant roles + the LLM's multi-variant picks.
    return {"recommendations": auto + result["recommendations"]}


def _experience_summary_items_block(groups: list[dict[str, Any]]) -> str:
    """XML-format the per-role ExperienceSummaryItem variants for the prompt.

    Groups variants under one <experience> each — mirrors _summary_items_block
    + _corpus_block conventions (numeric ids only, escaped text).
    """
    from xml.sax.saxutils import escape

    lines = ["<experience_summaries>"]
    for g in groups:
        try:
            eid = int(g.get("experience_id"))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        company = (g.get("company") or "").strip()
        attrs = f'id="{eid}"'
        if company:
            attrs += f' company="{escape(company)}"'
        lines.append(f"  <experience {attrs}>")
        for it in g.get("items") or []:
            try:
                sid = int(it.get("id", 0))
            except (TypeError, ValueError):
                continue
            text = (it.get("text") or "").strip()
            if not text:
                continue
            label = (it.get("label") or "").strip()
            has_outcome = bool(it.get("has_outcome"))
            iattrs = f'id="{sid}"'
            if label:
                iattrs += f' label="{escape(label)}"'
            if has_outcome:
                iattrs += ' has_outcome="true"'
            lines.append(f"    <summary_item {iattrs}>{escape(text)}</summary_item>")
        lines.append("  </experience>")
    lines.append("</experience_summaries>")
    return "\n".join(lines)


def _dedup_experience_summary_recommendations(
    result: dict[str, Any], groups: list[dict[str, Any]]
) -> None:
    """Mutate each recommendation's 'alternates' in place to drop entries that are near-restatements of that role's recommendation (or of each other).

    Jaccard ≥ 0.75 on variant text, per-experience scope — same threshold as
    bullets/summaries. The recommendation itself is preserved.
    """
    from hardening import bullet_jaccard

    text_by_exp_id: dict[int, dict[int, str]] = {}
    for g in groups or []:
        try:
            eid = int(g.get("experience_id"))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        m: dict[int, str] = {}
        for it in g.get("items") or []:
            try:
                sid = int(it.get("id", 0))
            except (TypeError, ValueError):
                continue
            m[sid] = (it.get("text") or "").strip()
        text_by_exp_id[eid] = m

    for rec in result.get("recommendations") or []:
        try:
            eid = int(rec.get("experience_id"))
        except (TypeError, ValueError):
            continue
        text_by_id = text_by_exp_id.get(eid, {})
        try:
            rec_id: int | None = int(rec.get("summary_item_id"))
        except (TypeError, ValueError):
            rec_id = None
        rec_text = text_by_id.get(rec_id, "") if rec_id is not None else ""

        kept: list[dict[str, Any]] = []
        kept_texts: list[str] = [rec_text] if rec_text else []
        for alt in rec.get("alternates") or []:
            try:
                sid = int(alt.get("summary_item_id", 0))
            except (TypeError, ValueError):
                continue
            if sid == rec_id:
                continue  # never surface the primary pick as its own alternate
            text = text_by_id.get(sid, "")
            if not text:
                continue
            if any(bullet_jaccard(text, k) >= 0.75 for k in kept_texts):
                continue
            kept.append(alt)
            kept_texts.append(text)
        rec["alternates"] = kept


# ---------------------------------------------------------------------------
# B.5 (Sprint 6.6) — skill Corpus Item: order the canonical skills per JD
# (recommend_skills) + propose corpus-grounded new skills (suggest_skills).
# recommend_skills mirrors recommend_summaries (Haiku, select+order, id-only,
# short-circuit on 0/1). suggest_skills is a grounded generator: it proposes
# only skills the corpus evidences, never JD-only, and its output lands as
# pending rows the user must approve — the human gate is the grounding backstop.
# ---------------------------------------------------------------------------


RECOMMEND_SKILLS_SYSTEM_PROMPT = """You are helping a candidate decide which of their skills to surface on a résumé for ONE specific job, and in what order. The candidate's canonical skills are given as <skills> XML (each with a numeric id, the skill name, an optional category, and any tags); the job is given as <jd>; you see the analyst's JD breakdown in <analysis> when present.

Your task: return the candidate's skill ids ORDERED by relevance to THIS JD — most-relevant first. Put the skills the JD explicitly names (or clearly implies) at the top, in the order a recruiter scanning for this role would want to see them. You MAY drop a skill only when it is clearly irrelevant to this role; when in doubt, KEEP it (the user can remove it themselves). Do not pad and do not editorialize.

NEVER invent skills. NEVER reword them. Return only numeric ids present in the <skills> block.

Output JSON only, this exact shape:
{
  "recommendation": {
    "skill_ids": [<int>, <int>, ...],
    "rationale": "one-sentence reason for the ordering / any drops"
  }
}

If the candidate has zero skills in <skills>, return:
{"recommendation": {"skill_ids": [], "rationale": "No skills to order."}}

Use the numeric ids only — do NOT prefix with "s"."""
RECOMMEND_SKILLS_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE


def recommend_skills(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    *,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """B.5 — order (and lightly curate) the candidate's skills for this JD.

    Haiku call, mirroring recommend_summaries. The caller stages the active,
    approved Skill rows on `context_set["skill_items"]` as a list of
    {id, name, category, tags} dicts before calling. Returns:

        {"recommendation": {"skill_ids": [int, ...ordered...], "rationale": str}}

    `skill_ids` is the relevance-ordered set the Compose UI seeds as the
    default; the user pins/drops/reorders on top of it. Selects only from the
    staged (active, approved) set, so a pending/inactive skill can never be
    recommended. Short-circuits without an LLM call for 0 or 1 skills.
    """
    if _demo_mode_active():  # F-19 — canned selection over the caller's OWN staged skills.
        return demo_fixtures.demo_recommend_skills(context_set.get("skill_items"))
    raw = context_set.get("skill_items") or []
    items = [
        it
        for it in (list(raw) if isinstance(raw, list) else [])
        if isinstance(it, dict) and (it.get("name") or "").strip()
    ]

    # Short-circuit — no LLM needed when there's nothing to weigh.
    if len(items) == 0:
        return {"recommendation": {"skill_ids": [], "rationale": "No skills to order."}}
    if len(items) == 1:
        return {
            "recommendation": {
                "skill_ids": [int(items[0].get("id", 0))],
                "rationale": "Only skill available — nothing to weigh.",
            }
        }

    items_block = _skills_block(items)
    jd_value = context_set.get("jd_text", "")
    jd_str = (str(jd_value) if jd_value else "").strip() or "(JD text unavailable in context)"
    analysis = context_set.get("llm_analysis") or {}
    essential = ", ".join(analysis.get("essential_skills", []) or [])
    preferred = ", ".join(analysis.get("preferred_skills", []) or [])
    keywords = ", ".join(analysis.get("industry_keywords", []) or [])

    user_prompt = f"""<task>Order the candidate's skill ids by relevance to this JD (drop only the clearly irrelevant). Output JSON only.</task>

{items_block}

<jd>
{jd_str}
</jd>

<analysis>
Essential skills the JD names: {essential or "(none surfaced)"}
Preferred skills: {preferred or "(none)"}
Industry keywords: {keywords or "(none)"}
</analysis>"""

    result = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot per application
        response_model=RecommendSkillsResponse,
        call_kind="recommend_skill",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("RECOMMEND_SKILLS_SYSTEM_PROMPT"),
        model=HAIKU_MODEL,
        validation_context=_block_guard(items_block, context_set),  # item 140
    )
    # Normalize: coerce ids, keep only ids that exist in the staged set, drop
    # dupes (preserving order). Belt-and-suspenders against hallucinated ids.
    valid_ids = {int(it.get("id", 0)) for it in items}
    rec = result.get("recommendation")
    if not isinstance(rec, dict):
        rec = {}
    seen: set[int] = set()
    ordered: list[int] = []
    for x in rec.get("skill_ids") or []:
        try:
            sid = int(x)
        except (TypeError, ValueError):
            continue
        if sid in valid_ids and sid not in seen:
            seen.add(sid)
            ordered.append(sid)
    rec["skill_ids"] = ordered
    rec.setdefault("rationale", "")
    return {"recommendation": rec}


def _skills_block(items: list[dict[str, Any]]) -> str:
    """XML-format the candidate's canonical skills for the prompt.

    Numeric ids only; name as the element body, optional category + tags as
    attributes — mirrors _summary_items_block's conventions.
    """
    from xml.sax.saxutils import escape

    lines = ["<skills>"]
    for it in items:
        try:
            sid = int(it.get("id", 0))
        except (TypeError, ValueError):
            continue
        name = (it.get("name") or "").strip()
        if not name:
            continue
        category = (it.get("category") or "").strip()
        tags = [t for t in (it.get("tags") or []) if isinstance(t, str) and t.strip()]
        attrs = f'id="{sid}"'
        if category:
            attrs += f' category="{escape(category)}"'
        if tags:
            attrs += f' tags="{escape(", ".join(tags))}"'
        lines.append(f"  <skill {attrs}>{escape(name)}</skill>")
    lines.append("</skills>")
    return "\n".join(lines)


def _prior_clarifications_block(prior: "list[Any] | None") -> str:
    """Render D5 cross-JD confirmed clarifications as a compact Q/A block.

    Shared by suggest_skills / draft_positioning_summary / draft_gap_fill_bullets
    — the three Compose CONTENT DRAFTING calls the generation-experience
    re-architecture design doc (§2 Stage 3) names as needing prior-clarification
    reuse. Mirrors clarify_iteration's own confirmed-clarifications rendering
    (same file, above) for a consistent LLM-facing shape; kept as an independent
    helper rather than a shared call so each site's short-circuit / demo-mode
    paths stay untouched.
    """
    if not prior:
        return "(none)"
    lines = []
    for c in prior:
        if not isinstance(c, dict):
            continue
        q = (c.get("question") or "").strip()
        a = (c.get("answer") or "").strip()
        if not a:
            continue
        lines.append(f"- Q: {q}\n  A: {a}" if q else f"- {a}")
    return "\n".join(lines) or "(none)"


SUGGEST_SKILLS_SYSTEM_PROMPT = """You help a candidate discover skills they genuinely have but have NOT yet added to their canonical skill list, for ONE specific job. You see: the job's required/preferred skills in <analysis>, the candidate's actual experience (roles + bullets, with numeric ids) in <career_corpus>, their existing canonical skills in <existing_skills> (NEVER re-propose any of these), and confirmed facts the candidate told us for OTHER applications in <prior_clarifications> (D5 — the corpus is candidate-scoped, so a fact confirmed for one job is real for all of them).

Your task: propose skills that BOTH (a) the JD wants AND (b) the candidate's <career_corpus> OR <prior_clarifications> demonstrably evidences. Every proposal MUST be backed by a specific bullet/role in the corpus OR a specific confirmed clarification answer.

GROUNDING — this is the rule that matters most:
- ONLY propose a skill when a specific bullet or role in <career_corpus>, OR a specific answer in <prior_clarifications>, shows the candidate actually did it. Cite that evidence (the bullet/experience id + quote for corpus evidence; the answer quote with both ids null for clarification evidence).
- NEVER propose a skill just because the JD asks for it. A JD requirement with no corpus AND no clarification evidence is NOT a proposal — skip it.
- NEVER infer a skill the candidate "probably" has from adjacency or job title alone. Evidence or nothing.
- The candidate reviews every proposal before it becomes canonical, so precision beats recall: when in doubt, do not propose.

Worked examples:
- OK: JD wants "Kubernetes"; a bullet reads "Migrated 40 services to Kubernetes, cutting deploy time 60%." → propose {"name":"Kubernetes", "evidence":{"bullet_id":12, "quote":"Migrated 40 services to Kubernetes, cutting deploy time 60%."}}.
- OK: JD wants "on-call leadership"; no bullet mentions it, but <prior_clarifications> (confirmed for an earlier application) has "Led on-call rotation for a 12-person SRE team" → propose {"name":"On-call leadership", "evidence":{"experience_id":null, "bullet_id":null, "quote":"Led on-call rotation for a 12-person SRE team"}}.
- NOT OK: JD wants "Kubernetes"; no bullet mentions containers or orchestration, and no prior clarification confirms it either. → do NOT propose (no evidence).
- NOT OK: JD wants "Leadership"; a bullet says "Worked on the payments team." → do NOT propose (being on a team is not evidence of leadership).

Output JSON only, this exact shape:
{
  "proposals": [
    {
      "name": "the skill name, as it should appear on a résumé",
      "category": "language" | "framework" | "platform" | "methodology" | "domain" | null,
      "evidence": {"experience_id": <int> | null, "bullet_id": <int> | null, "quote": "the exact corpus or clarification text that evidences this skill"},
      "rationale": "one sentence tying the evidence to the JD requirement"
    },
    ...
  ]
}

Return {"proposals": []} when nothing in the corpus or prior_clarifications evidences a JD-wanted skill the candidate doesn't already have. Use numeric ids only (null for both when the evidence is a clarification, not a corpus row)."""
SUGGEST_SKILLS_SYSTEM_PROMPT += _FIELD_VOCABULARY_RULE + _NO_HANDLES_IN_PROSE_RULE


# PROMPT-TEXT CHANGE (fix/review-surface-and-flows, 2026-07-08): NEW constant,
# added for the corpus-wide "Suggest skills from my corpus" affordance
# (owner feature ask). SUGGEST_SKILLS_SYSTEM_PROMPT above hard-gates every
# proposal on "the JD wants X AND the corpus evidences X" — worked examples
# and all — which is structurally incompatible with a JD-less, corpus-wide
# call: with no <analysis> skills to want, the AND can never be satisfied and
# the call would silently return zero proposals forever. Reusing that prompt
# unchanged was evaluated and rejected as dishonest (it would look like a
# working feature that never actually surfaces anything). This sibling drops
# the JD condition; grounding (evidence-or-nothing) is unchanged. Per the
# merge-train instructions this lane does NOT bump PROMPT_VERSION — flagged
# in the branch report for the orchestrator to assign (this repo's next
# available prompt-version suffix, `.4`, since `.3` is owned by a parallel
# lane) when this branch lands.
SUGGEST_SKILLS_FROM_CORPUS_SYSTEM_PROMPT = """You help a candidate discover skills they genuinely have but have NOT yet added to their canonical skill list, by reading their WHOLE career corpus — not tied to any specific job. You see: the candidate's actual experience (roles + bullets, with numeric ids) in <career_corpus>, their existing canonical skills in <existing_skills> (NEVER re-propose any of these), and confirmed facts the candidate told us across their applications in <prior_clarifications>.

Your task: propose skills that the candidate's <career_corpus> OR <prior_clarifications> demonstrably evidences. There is no job description in view and no per-job requirement gate — this is corpus-wide discovery, not JD-targeted selection. Evidence alone is the bar: every proposal MUST be backed by a specific bullet/role in the corpus OR a specific confirmed clarification answer.

GROUNDING — this is the rule that matters most:
- ONLY propose a skill when a specific bullet or role in <career_corpus>, OR a specific answer in <prior_clarifications>, shows the candidate actually did it. Cite that evidence (the bullet/experience id + quote for corpus evidence; the answer quote with both ids null for clarification evidence).
- NEVER infer a skill the candidate "probably" has from adjacency, job title, or industry norms alone. Evidence or nothing.
- The candidate reviews every proposal before it becomes canonical, so precision beats recall: when in doubt, do not propose.

Worked examples:
- OK: a bullet reads "Migrated 40 services to Kubernetes, cutting deploy time 60%." → propose {"name":"Kubernetes", "evidence":{"bullet_id":12, "quote":"Migrated 40 services to Kubernetes, cutting deploy time 60%."}}.
- OK: no bullet mentions it, but <prior_clarifications> has "Led on-call rotation for a 12-person SRE team" → propose {"name":"On-call leadership", "evidence":{"experience_id":null, "bullet_id":null, "quote":"Led on-call rotation for a 12-person SRE team"}}.
- NOT OK: a bullet says "Worked on the payments team." → do NOT propose "Leadership" (being on a team is not evidence of leadership).
- NOT OK: the candidate's most recent title is "Senior Platform Engineer" and no bullet mentions Terraform. → do NOT propose "Terraform" just because senior platform engineers typically know it (title-adjacency is not evidence).

Output JSON only, this exact shape:
{
  "proposals": [
    {
      "name": "the skill name, as it should appear on a résumé",
      "category": "language" | "framework" | "platform" | "methodology" | "domain" | null,
      "evidence": {"experience_id": <int> | null, "bullet_id": <int> | null, "quote": "the exact corpus or clarification text that evidences this skill"},
      "rationale": "one sentence tying the evidence to the corpus/clarification source"
    },
    ...
  ]
}

Return {"proposals": []} when nothing in the corpus or prior_clarifications evidences a skill the candidate doesn't already have. Use numeric ids only (null for both when the evidence is a clarification, not a corpus row)."""
SUGGEST_SKILLS_FROM_CORPUS_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE


def suggest_skills(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    *,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """B.5 — propose NEW canonical skills the JD wants AND the corpus/clarifications evidence.

    Haiku, grounded generator. The caller stages `context_set["career_corpus"]`
    (experiences + bullets), `context_set["llm_analysis"]` (JD essential /
    preferred skills), and `context_set["existing_skill_names"]` (names to
    skip); `context_set["prior_clarifications"]` (D5 — cross-JD confirmed
    facts) rides along automatically when present. Returns:

        {"proposals": [{name, category, evidence, rationale}, ...]}

    Grounding is enforced by the prompt (evidence-or-nothing) AND by the human
    approve/deny gate downstream: each proposal lands as a pending Skill row
    (is_pending_review=1, source='llm_proposed') and never reaches the
    recommend set, the preview skills[], or the generate prompt until the user
    approves it. Returns no proposals when the corpus is empty (prior
    clarifications alone do not unlock a call — unchanged pre-D5 gate).
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call (grounded proposals not faked).
        return demo_fixtures.demo_suggest_skills()
    corpus = context_set.get("career_corpus") or []
    if not corpus:
        return {"proposals": []}

    corpus_block = _corpus_block(list(corpus), iteration=0)
    analysis = context_set.get("llm_analysis") or {}
    essential = ", ".join(analysis.get("essential_skills", []) or [])
    preferred = ", ".join(analysis.get("preferred_skills", []) or [])
    existing_raw = context_set.get("existing_skill_names") or []
    existing_list = (
        [s for s in existing_raw if isinstance(s, str) and s.strip()]
        if isinstance(existing_raw, list)
        else []
    )
    existing = ", ".join(existing_list)
    prior_block = _prior_clarifications_block(context_set.get("prior_clarifications"))

    user_prompt = f"""<task>Propose skills the JD wants AND the corpus/clarifications evidence (grounded — evidence or nothing). Output JSON only.</task>

{corpus_block}

<existing_skills>
{existing or "(none)"}
</existing_skills>

<analysis>
Essential skills the JD names: {essential or "(none surfaced)"}
Preferred skills: {preferred or "(none)"}
</analysis>

<prior_clarifications>
{prior_block}
</prior_clarifications>"""

    result = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot per application
        response_model=SuggestSkillsResponse,
        call_kind="suggest_skill",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("SUGGEST_SKILLS_SYSTEM_PROMPT"),
        model=HAIKU_MODEL,
        validation_context=_block_guard(corpus_block, context_set),  # item 140
    )
    # Normalize + dedup against existing canonical names (case-insensitive) and
    # against each other. Belt-and-suspenders: the route also enforces the
    # (candidate, name) unique constraint before inserting.
    existing_lower = {s.strip().lower() for s in existing_list}
    proposals: list[dict[str, Any]] = []
    seen: set[str] = set()
    for p in result.get("proposals") or []:
        if not isinstance(p, dict):
            continue
        name = (p.get("name") or "").strip()
        key = name.lower()
        if not name or key in existing_lower or key in seen:
            continue
        seen.add(key)
        p["name"] = name
        proposals.append(p)
    return {"proposals": proposals}


def suggest_skills_from_corpus(
    client: anthropic.Anthropic,
    context_set: Mapping[str, Any],
    *,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Corpus-wide skill discovery — the "Suggest skills from my corpus" affordance.

    `context_set` is typed `Mapping[str, Any]` rather than the full `ContextSet`
    contract (unlike every sibling in this file): this call is NOT part of the
    analyze -> clarify -> generate pipeline — there is no application, no JD, no
    saved `context_*.json` — so the caller (the corpus-wide suggest-from-corpus
    route) builds a minimal ad hoc mapping with just the three keys this
    function reads, rather than force-fitting `ContextSet`'s pipeline-required
    keys (`timestamp` / `candidate` / `resume` / `job_description` / etc.) that
    don't apply here. A real `ContextSet` also satisfies `Mapping[str, Any]`, so
    this stays call-compatible with `ContextSet` values too.

    Sibling of `suggest_skills()` above for the case where there is no target
    job in view (e.g. a freshly-onboarded candidate reviewing their Career
    Corpus before starting any application — the "pre-F-02 corpus has no
    skills" gap). Same grounded machinery and response shape, but the
    system prompt (`SUGGEST_SKILLS_FROM_CORPUS_SYSTEM_PROMPT`) drops
    `suggest_skills()`'s "the JD wants X AND corpus evidences X" AND-gate —
    there is no JD here, so that condition can never fire — down to
    evidence-alone: propose a skill iff `context_set["career_corpus"]` or
    `context_set["prior_clarifications"]` demonstrably evidences it.

    The caller stages `context_set["career_corpus"]` (experiences + bullets)
    and `context_set["existing_skill_names"]` (names to skip); no
    `llm_analysis` is consumed (there is no JD-derived analysis to consume).
    `context_set["prior_clarifications"]` rides along automatically when
    present, same as `suggest_skills()`. Returns:

        {"proposals": [{name, category, evidence, rationale}, ...]}

    Grounding is enforced by the prompt (evidence-or-nothing) AND by the same
    human approve/deny gate downstream: each proposal lands as a pending
    Skill row (is_pending_review=1, source='llm_proposed') and never reaches
    the recommend set, the preview skills[], or the generate prompt until the
    user approves it. Returns no proposals when the corpus is empty.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call (grounded proposals not faked).
        return demo_fixtures.demo_suggest_skills()
    corpus = context_set.get("career_corpus") or []
    if not corpus:
        return {"proposals": []}

    corpus_block = _corpus_block(list(corpus), iteration=0)
    existing_raw = context_set.get("existing_skill_names") or []
    existing_list = (
        [s for s in existing_raw if isinstance(s, str) and s.strip()]
        if isinstance(existing_raw, list)
        else []
    )
    existing = ", ".join(existing_list)
    prior_block = _prior_clarifications_block(context_set.get("prior_clarifications"))

    user_prompt = f"""<task>Propose skills the corpus/clarifications evidence — no specific job in view. Output JSON only.</task>

{corpus_block}

<existing_skills>
{existing or "(none)"}
</existing_skills>

<prior_clarifications>
{prior_block}
</prior_clarifications>"""

    result = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot per corpus-wide request
        response_model=SuggestSkillsResponse,
        call_kind="suggest_skill_from_corpus",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("SUGGEST_SKILLS_FROM_CORPUS_SYSTEM_PROMPT"),
        model=HAIKU_MODEL,
        validation_context=_block_guard(corpus_block, context_set),  # item 140
    )
    # Normalize + dedup against existing canonical names (case-insensitive) and
    # against each other. Belt-and-suspenders: the route also enforces the
    # (candidate, name) unique constraint before inserting.
    existing_lower = {s.strip().lower() for s in existing_list}
    proposals: list[dict[str, Any]] = []
    seen: set[str] = set()
    for p in result.get("proposals") or []:
        if not isinstance(p, dict):
            continue
        name = (p.get("name") or "").strip()
        key = name.lower()
        if not name or key in existing_lower or key in seen:
            continue
        seen.add(key)
        p["name"] = name
        proposals.append(p)
    return {"proposals": proposals}


# ---------------------------------------------------------------------------
# Phase B.4: promote a clarification Q&A into a bullet candidate
# ---------------------------------------------------------------------------


PROMOTE_BULLET_REQUIRED_KEYS = frozenset({"text", "pattern_kind"})

PROMOTE_CLARIFICATION_SYSTEM_PROMPT = """You convert a candidate's clarification Q&A pair into a single resume bullet candidate. The bullet must:

- Be written in past-tense or active voice (the resume voice), not Q&A voice.
- Start with a strong action verb (Led / Built / Owned / Designed / etc. — NOT "Responsible for" / "Helped with").
- Preserve every concrete specific (numbers, technologies, scope, durations) the candidate stated, VERBATIM. Do NOT invent specifics.
- Stay under 35 words.
- Follow one of these patterns (per docs/bullet_patterns.md):
  - "xyz" — Accomplished X as measured by Y by doing Z. Use when a measurable outcome is in the answer.
  - "car" — Challenge / Action / Result. Use when context matters.
  - "manual" — generic past-tense action; use when the answer is short and qualitative.

The user reviews and edits before this becomes canonical. Your job is to give them a strong starting draft, not a final bullet.

Output JSON only — no markdown fences:
{
  "text": "the proposed bullet text",
  "pattern_kind": "xyz" | "car" | "manual",
  "rationale": "one sentence explaining the framing choice"
}"""


def promote_clarification_to_bullet(
    client: anthropic.Anthropic,
    *,
    question: str,
    answer: str,
    target_company: str = "",
    target_official_title: str = "",
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Convert a clarification Q&A into a proposed bullet candidate.

    Returns a dict with `text`, `pattern_kind`, and `rationale`. The caller
    inserts the bullet (with `is_pending_review=1, source='clarification:<id>'`)
    and creates a `proposal_review` row keyed to it so the critique loop can
    examine the result.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call.
        return demo_fixtures.demo_promote_clarification_to_bullet(answer)
    target_block = ""
    if target_company or target_official_title:
        target_block = (
            "<target_experience>\n"
            f"Company: {target_company or '(unspecified)'}\n"
            f"Official title: {target_official_title or '(unspecified)'}\n"
            "</target_experience>\n\n"
        )

    user_prompt = f"""<task>Convert the clarification answer into a proposed resume bullet.</task>

{target_block}<clarification>
Question: {question}
Answer: {answer}
</clarification>"""

    return _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",
        response_model=PromoteBulletResponse,
        call_kind="promote_clarification_to_bullet",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("PROMOTE_CLARIFICATION_SYSTEM_PROMPT"),
        model=HAIKU_MODEL,
    )


# --- Prompt-override registry + resolver (see prompt_overrides() above) -------
# Maps each overridable persona-constant name to its baseline value. Defined at
# module end, after every constant exists. _resolve_system_prompt() is called at
# each LLM call site (and in _call_llm_streaming's SYSTEM_PROMPT fallback); with
# no active override it returns the identical constant object, so the bytes sent
# to the API are unchanged. Keep this in sync if a new overridable persona
# constant is added.
DRAFT_SUMMARY_SYSTEM_PROMPT = """You are a senior resume writer drafting the opening positioning summary for ONE specific job application. You are given the candidate's current positioning + career facts as <candidate>, the target job as <jd>, the analyst's JD breakdown as <analysis>, any confirmed facts the candidate told us for THIS application as <clarifications>, and confirmed facts the candidate told us for OTHER applications as <prior_clarifications> (D5 — the corpus is candidate-scoped, so a fact confirmed for one job is real for all of them).

Your one task: write a targeted, TWO-SENTENCE positioning summary that opens this candidate's resume for THIS job. Answer, across the two sentences: what role they're aiming for, what makes them distinctive, and the concrete value they bring — led with the strongest, most JD-relevant framing and the JD's primary domain language.

GROUNDING (hard rule): every claim must trace to the <candidate> facts, <clarifications>, or <prior_clarifications>. NEVER manufacture a years-of-experience count, a seniority level, a title, an employer, a metric, or a skill the source does not state. Reframe and sharpen what is there; do not invent. When the source is thin, write a shorter, honest summary rather than padding it with invented scope.

Style: EXACTLY two sentences. Confident, specific, concrete. No filler ("results-driven professional", "proven track record", "passionate about"), no first-person pronouns, no buzzword stacking. Prefer the candidate's real domain + outcomes over generic adjectives.

Worked examples:
  OK  (source: "Platform PM, 3 roles, led billing rewrite that cut churn"; JD: fintech platform PM):
      "Platform product manager who turns billing and payments complexity into shipped, adopted systems. Most recently led a billing rewrite that measurably cut churn, and brings that same outcome-first rigor to fintech platform work."
  OK  (source thin for THIS job; <prior_clarifications> confirms, for an earlier application, "Led on-call rotation for a 12-person SRE team, cut MTTR 40%"; JD: SRE lead):
      "Site reliability engineer who has led on-call for a 12-person team and cut MTTR 40%, bringing that same operational rigor to this SRE lead role." ← the metric came from prior_clarifications, not this JD's own clarifications — still grounded, still usable.
  NOT OK (invents seniority + a metric not in source):
      "Seasoned senior director with 15+ years driving 300% revenue growth across Fortune 500 fintechs."  ← tenure, title, and metric are fabricated.

Output JSON only, this exact shape:
{"summary": "<the two-sentence positioning paragraph>"}

If there is genuinely nothing to say (no candidate facts and no JD signal), return {"summary": ""}."""
DRAFT_SUMMARY_SYSTEM_PROMPT += _FIELD_VOCABULARY_RULE


def draft_positioning_summary(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    *,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Draft a JD-tailored TWO-SENTENCE positioning summary for one application (Sonnet).

    Generation-experience re-architecture: the summary is authored ONCE at
    Compose (not at Generate). The caller stages the candidate's current
    positioning on `context_set["summary_source_text"]` and a compact career
    synopsis on `context_set["career_facts"]`; the JD, analysis, and
    clarifications ride on the context. `context_set["prior_clarifications"]`
    (D5 — cross-JD confirmed facts) rides along automatically when present.
    Returns {"summary": "<two sentences>"}.

    Grounded in the staged candidate facts + clarifications + prior
    clarifications (no invention — the same posture as SYSTEM_PROMPT rule #1).
    Short-circuits WITHOUT an LLM call when there is no JD to tailor to
    (returns the source summary unchanged), so a JD-less / analyze-less
    context is free.
    """
    source_text = str(context_set.get("summary_source_text") or "").strip()
    if _demo_mode_active():  # F-19 — canned: echo the existing positioning, invent nothing.
        return demo_fixtures.demo_positioning_summary(source_text)
    jd_value = context_set.get("jd_text", "")
    jd_str = (str(jd_value) if jd_value else "").strip()
    if not jd_str:
        return {"summary": source_text}

    career_facts = str(context_set.get("career_facts") or "").strip()
    analysis = context_set.get("llm_analysis") or {}
    essential = ", ".join(analysis.get("essential_skills", []) or [])
    preferred = ", ".join(analysis.get("preferred_skills", []) or [])
    keywords = ", ".join(analysis.get("industry_keywords", []) or [])
    clar = context_set.get("clarifications") or {}
    clar_lines = (
        [str(v).strip() for v in clar.values() if str(v).strip()] if isinstance(clar, dict) else []
    )
    clar_block = "\n".join(f"- {line}" for line in clar_lines) or "(none)"
    prior_block = _prior_clarifications_block(context_set.get("prior_clarifications"))

    user_prompt = f"""<task>Write the two-sentence positioning summary for this candidate + JD. Output JSON only.</task>

<candidate>
Current positioning: {source_text or "(none on file)"}
Career facts:
{career_facts or "(none supplied)"}
</candidate>

<jd>
{jd_str}
</jd>

<analysis>
Essential skills the JD names: {essential or "(none surfaced)"}
Preferred skills: {preferred or "(none)"}
Industry keywords: {keywords or "(none)"}
</analysis>

<clarifications>
{clar_block}
</clarifications>

<prior_clarifications>
{prior_block}
</prior_clarifications>"""

    result = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot per application
        response_model=DraftSummaryResponse,
        call_kind="draft_summary",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("DRAFT_SUMMARY_SYSTEM_PROMPT"),
        model=SONNET_MODEL,
    )
    summary = str(result.get("summary") or "").strip()
    # Fall back to the source positioning if the model returned nothing usable.
    return {"summary": summary or source_text}


DRAFT_GAP_FILL_SYSTEM_PROMPT = """You help a candidate cover a specific job's requirements that their resume does not yet surface, by drafting NEW resume bullets — but ONLY where their own experience genuinely evidences the accomplishment. You see the job's essential/preferred requirements and the analyst's gap list in <analysis>, the requirements the resume is missing in <missing>, the candidate's actual experience (roles + bullets, with numeric ids) in <career_corpus>, any confirmed facts the candidate told us for THIS application in <clarifications>, and confirmed facts the candidate told us for OTHER applications in <prior_clarifications> (D5 — the corpus is candidate-scoped, so a fact confirmed for one job is real for all of them). <clarifications> and <prior_clarifications> are useful CONTEXT for interpreting the corpus (e.g. disambiguating scope) — the bullet's cited evidence must still come from <career_corpus>.

Your task: for a JD requirement NOT already covered by an existing corpus bullet, draft ONE resume bullet that reframes the candidate's real evidence toward that requirement, and attach it to the ONE experience where that evidence lives.

GROUNDING — this is the rule that matters most:
- ONLY draft a bullet when a specific bullet or role in <career_corpus> demonstrably evidences the accomplishment. Cite that evidence (the experience id + the bullet id + the exact quote).
- NEVER draft a bullet from a JD keyword alone. A requirement with no corpus evidence is NOT a proposal — skip it.
- NEVER manufacture a metric, technology, employer, scope, seniority, or date the source does not state. Reframe and sharpen what is there; do not invent. Preserve every concrete specific the source states VERBATIM.
- The candidate reviews and accepts or retires every proposal before it reaches their resume, so precision beats recall: when in doubt, do not propose.

Bullet shape (per docs/bullet_patterns.md):
- Past-tense resume voice, starting with a strong action verb (Led / Built / Owned / Designed — NOT "Responsible for" / "Helped with").
- Under 35 words.
- One of: "xyz" (Accomplished X as measured by Y by doing Z — when a measurable outcome is in the evidence), "car" (Challenge / Action / Result — when context matters), "manual" (generic past-tense action — when the evidence is short and qualitative).

Worked examples:
- OK: JD requires "Kubernetes at scale"; experience e7 has bullet b12 "Migrated 40 services to Kubernetes, cutting deploy time 60%." → {"experience_id":7, "text":"Migrated 40 production services to Kubernetes, cutting deploy time 60% across the platform.", "pattern_kind":"xyz", "requirement":"Kubernetes at scale", "evidence":{"bullet_id":12, "quote":"Migrated 40 services to Kubernetes, cutting deploy time 60%."}}.
- NOT OK: JD requires "Kubernetes"; no bullet mentions containers or orchestration. → skip (no evidence).
- NOT OK: JD requires "Team leadership"; a bullet says "Worked on the payments team." → skip (being on a team is not evidence of leadership).
- NOT OK: inventing a number — evidence says "improved performance"; drafting "improved performance 45%." → the 45% is fabricated; keep it qualitative ("manual").

Output JSON only, this exact shape:
{
  "proposals": [
    {
      "experience_id": <int, the numeric id of the experience this bullet attaches to>,
      "text": "the proposed resume bullet",
      "pattern_kind": "xyz" | "car" | "manual",
      "requirement": "the JD requirement this bullet covers",
      "evidence": {"bullet_id": <int> | null, "quote": "the exact corpus text that evidences this bullet"},
      "rationale": "one sentence tying the evidence to the JD requirement"
    },
    ...
  ]
}

Return {"proposals": []} when nothing in the corpus evidences an uncovered JD requirement. Use numeric ids only (the number after the e/b prefix)."""
DRAFT_GAP_FILL_SYSTEM_PROMPT += _FIELD_VOCABULARY_RULE + _NO_HANDLES_IN_PROSE_RULE


def draft_gap_fill_bullets(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    *,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Draft GROUNDED gap-fill bullets for a JD's uncovered requirements (Sonnet).

    Generation-experience re-architecture Phase 3: at Compose, propose NEW resume
    bullets for JD essential / preferred requirements the existing corpus does not
    already surface — each reframing the candidate's real evidence and attached to
    the experience where that evidence lives. Grounded (evidence-or-nothing, the
    same posture as `suggest_skills`); every proposal is reviewed via accept/retire
    before it becomes a Bullet row, so nothing is silently canonical.

    The caller stages the JD on `context_set["jd_text"]`; the corpus, analysis,
    deterministic keyword overlap, and clarifications ride on the context.
    `context_set["prior_clarifications"]` (D5 — cross-JD confirmed facts) rides
    along automatically when present. Returns {"proposals": [{experience_id,
    text, pattern_kind, requirement, evidence, rationale}, ...]}. The ROUTE
    validates experience ownership, coerces pattern_kind, computes the
    accept/retire key, and dedups — this function stays session-free.
    Short-circuits WITHOUT an LLM call when there is no corpus or no JD to
    tailor to.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call (grounded proposals not faked).
        return demo_fixtures.demo_draft_gap_fill_bullets()
    corpus = context_set.get("career_corpus") or []
    jd_value = context_set.get("jd_text", "")
    jd_str = (str(jd_value) if jd_value else "").strip()
    if not corpus or not jd_str:
        return {"proposals": []}

    corpus_block = _corpus_block(list(corpus), iteration=0)
    analysis = context_set.get("llm_analysis") or {}
    essential = ", ".join(analysis.get("essential_skills", []) or [])
    preferred = ", ".join(analysis.get("preferred_skills", []) or [])
    comparison = analysis.get("comparison") or {}
    gaps = (comparison.get("gaps") or []) if isinstance(comparison, dict) else []
    gaps_str = ", ".join(str(g) for g in gaps if str(g).strip()) if isinstance(gaps, list) else ""
    overlap = context_set.get("deterministic_analysis", {}).get("keyword_overlap", {})
    missing = overlap.get("missing_from_resume", []) or []
    missing_str = ", ".join(str(m) for m in missing if str(m).strip())
    clar = context_set.get("clarifications") or {}
    clar_lines = (
        [str(v).strip() for v in clar.values() if str(v).strip()] if isinstance(clar, dict) else []
    )
    clar_block = "\n".join(f"- {line}" for line in clar_lines) or "(none)"
    prior_block = _prior_clarifications_block(context_set.get("prior_clarifications"))

    user_prompt = f"""<task>Draft grounded gap-fill bullets for the JD requirements the corpus does not yet cover (evidence or nothing). Output JSON only.</task>

{corpus_block}

<analysis>
Essential skills the JD names: {essential or "(none surfaced)"}
Preferred skills: {preferred or "(none)"}
Gaps the analyst flagged: {gaps_str or "(none)"}
</analysis>

<missing>
Requirements missing from the resume: {missing_str or "(none)"}
</missing>

<jd>
{jd_str}
</jd>

<clarifications>
{clar_block}
</clarifications>

<prior_clarifications>
{prior_block}
</prior_clarifications>"""

    result = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot per application
        response_model=DraftGapFillResponse,
        call_kind="draft_gap_fill",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("DRAFT_GAP_FILL_SYSTEM_PROMPT"),
        model=SONNET_MODEL,
        validation_context=_block_guard(corpus_block, context_set),  # item 140
    )
    proposals = [p for p in (result.get("proposals") or []) if isinstance(p, dict)]
    return {"proposals": proposals}


DRAFT_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT = """You are a senior resume writer drafting the ONE-LINE intro that sits under each role heading on a candidate's resume, fitted to ONE specific job. You are given every role the candidate is putting on THIS resume inside <role_targets> — each with its company, the title being used, the dates, the bullets already selected for that role (with numeric ids), and any intro variants the candidate has already written for it (with numeric ids). The target job is in <jd>, the analyst's JD breakdown in <analysis>, confirmed facts the candidate told us for THIS application in <clarifications>, and confirmed facts they told us for OTHER applications in <prior_clarifications> (D5 — the corpus is candidate-scoped, so a fact confirmed for one job is real for all of them).

Your task: for EACH <role> in <role_targets>, draft ONE intro line that frames what that role WAS in the language this JD cares about. Treat each role independently — the framing that fits one role says nothing about another. Return one entry per role you can honestly draft for, and omit the rest.

GROUNDING — this is the rule that matters most:
- Every claim in an intro must trace to that ROLE's own <bullets>, that role's own <existing_intros>, <clarifications>, or <prior_clarifications>. Cite the one piece of evidence you leaned on hardest.
- NEVER borrow evidence from a DIFFERENT role. Scope, headcount, and metrics do not travel between employers.
- NEVER manufacture a team size, a budget, a duration, a seniority level, a technology, a customer count, or a metric the source does not state. Reframe and sharpen what is there; do not invent.
- NEVER restate the title or the dates — the resume already prints them directly above the intro. An intro that says "Senior Platform Engineer at Acme from 2021 to 2024" wastes the only line the role gets.
- When a role's evidence is thin, write a shorter, honest line — or omit the role entirely. Omitting is always allowed and is better than padding. The candidate reviews, edits, or rejects every draft before it reaches their resume, so precision beats recall.

Style: ONE sentence, under 30 words. Third person, no pronouns, no first person. Concrete scope and domain over adjectives. No filler ("results-driven", "proven track record", "passionate about"), no buzzword stacking.

Worked examples:
  OK  (role e7 "Staff Engineer @ Acme"; bullet b12 "Migrated 40 services to Kubernetes, cutting deploy time 60%"; JD wants platform reliability):
      {"experience_id": 7, "text": "Owned the platform migration that moved 40 production services onto Kubernetes and cut deploy time 60%.", "evidence": {"bullet_id": 12, "summary_item_id": null, "quote": "Migrated 40 services to Kubernetes, cutting deploy time 60%."}, "rationale": "The JD leads on deploy reliability at scale; this is the role's strongest deploy-reliability evidence."}
  OK  (role e3; the candidate's own existing intro s44 reads "Ran the billing org through a replatform"; JD is fintech platform):
      {"experience_id": 3, "text": "Ran the billing organization through a full replatform, in the payments domain this role is built around.", "evidence": {"bullet_id": null, "summary_item_id": 44, "quote": "Ran the billing org through a replatform"}, "rationale": "Reframes the candidate's own intro toward the JD's payments language without adding scope."}
  NOT OK (borrows another role's number): role e5 has no headcount anywhere, but role e9 says "led a 12-person team" -> drafting "Led a 12-person team at <e5's company>". The headcount belongs to a different employer.
  NOT OK (invents a metric): evidence says "improved checkout performance" -> drafting "improved checkout performance 45%". The 45% is fabricated; keep it qualitative.
  NOT OK (restates the heading): "Senior Data Engineer at Northwind, 2019-2023, responsible for data pipelines." Adds nothing the heading does not already print.

Output JSON only, this exact shape:
{
  "drafts": [
    {
      "experience_id": <int, the numeric id of the role this intro belongs to>,
      "text": "the one-sentence role intro",
      "evidence": {"bullet_id": <int> | null, "summary_item_id": <int> | null, "quote": "the exact source text this intro leans on"},
      "rationale": "one sentence tying the evidence to what the JD asks for"
    },
    ...
  ]
}

Return {"drafts": []} when no role has evidence you can honestly fit to this JD. Use numeric ids only (the number after the e/b/s prefix), and never emit two entries for the same experience_id."""
DRAFT_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE


def _experience_summary_targets_block(targets: list[dict[str, Any]]) -> str:
    """XML-format the per-role drafting targets for `draft_experience_summaries`.

    One ``<role>`` per included experience carrying its heading facts, the
    bullets already selected for this resume, and the candidate's existing
    intro variants — the three grounding sources the prompt names. Mirrors
    ``_experience_summary_items_block`` / ``_corpus_block`` conventions
    (numeric ids only, escaped text). Pure string builder, no LLM call.
    """
    from xml.sax.saxutils import escape

    lines = ["<role_targets>"]
    for t in targets:
        try:
            eid = int(t.get("experience_id"))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        attrs = f'id="{eid}"'
        for name in ("company", "title"):
            value = str(t.get(name) or "").strip()
            if value:
                attrs += f' {name}="{escape(value)}"'
        span = str(t.get("span") or "").strip()
        if span:
            attrs += f' dates="{escape(span)}"'
        lines.append(f"  <role {attrs}>")

        lines.append("    <bullets>")
        for b in t.get("bullets") or []:
            if not isinstance(b, dict):
                continue
            text = str(b.get("text") or "").strip()
            if not text:
                continue
            try:
                bid = int(b.get("id", 0))
            except (TypeError, ValueError):
                continue
            lines.append(f'      <bullet id="{bid}">{escape(text)}</bullet>')
        lines.append("    </bullets>")

        lines.append("    <existing_intros>")
        for s in t.get("existing_intros") or []:
            if not isinstance(s, dict):
                continue
            text = str(s.get("text") or "").strip()
            if not text:
                continue
            try:
                sid = int(s.get("id", 0))
            except (TypeError, ValueError):
                continue
            label = str(s.get("label") or "").strip()
            iattrs = f'id="{sid}"'
            if label:
                iattrs += f' label="{escape(label)}"'
            lines.append(f"      <intro {iattrs}>{escape(text)}</intro>")
        lines.append("    </existing_intros>")
        lines.append("  </role>")
    lines.append("</role_targets>")
    return "\n".join(lines)


def draft_experience_summaries(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    *,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """A3 — draft a JD-fitted one-line intro for EACH included role, BATCHED (Sonnet).

    **One call for all roles, never one per role.** Per-role calls would multiply
    cost and latency by the corpus size for a task the model does better with every
    role in view at once (it can keep the framings distinct instead of writing the
    same sentence N times). This mirrors `recommend_experience_summaries`'s batch
    shape, keyed by `experience_id`; that function stays the SELECTOR over existing
    variants and is untouched — this one AUTHORS new candidate text.

    The caller stages `context_set["experience_summary_targets"]` as a list of
    `{experience_id, company, title, span, bullets: [{id, text}],
    existing_intros: [{id, text, label}]}` — one entry per role included in THIS
    application's composition. The JD, analysis, clarifications and (D5) prior
    clarifications ride on the context.

    Returns::

        {"drafts": [{"experience_id": int, "text": str,
                     "evidence": {"bullet_id": int|null,
                                  "summary_item_id": int|null, "quote": str},
                     "rationale": str}, ...]}

    Grounded in that role's OWN bullets + its own existing intro variants +
    clarifications + prior clarifications — the same posture as the other three
    Compose drafting calls, and `hardening.assemble_source_union` is widened to
    the same set so the deterministic grounding metric does not report a
    legitimately-reframed intro as fabrication. Nothing is auto-applied: each
    draft is transient until the user explicitly keeps it, which is what creates
    a pending `ExperienceSummaryItem`.

    Short-circuits WITHOUT an LLM call when there is no JD or no staged role
    target, so a JD-less / empty-corpus context is free. At most one draft per
    `experience_id` survives (a duplicate second entry is dropped), and a draft
    naming a role that was not staged is dropped — the model does not get to
    widen its own scope.
    """
    if _demo_mode_active():  # F-19 — canned, no Anthropic call (grounded drafts not faked).
        return demo_fixtures.demo_draft_experience_summaries()
    raw_targets = context_set.get("experience_summary_targets") or []
    targets_in = list(raw_targets) if isinstance(raw_targets, list) else []
    targets: list[dict[str, Any]] = []
    for t in targets_in:
        if not isinstance(t, dict):
            continue
        try:
            int(t.get("experience_id"))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        targets.append(t)

    jd_value = context_set.get("jd_text", "")
    jd_str = (str(jd_value) if jd_value else "").strip()
    if not targets or not jd_str:
        return {"drafts": []}

    targets_block = _experience_summary_targets_block(targets)
    analysis = context_set.get("llm_analysis") or {}
    essential = ", ".join(analysis.get("essential_skills", []) or [])
    preferred = ", ".join(analysis.get("preferred_skills", []) or [])
    keywords = ", ".join(analysis.get("industry_keywords", []) or [])
    clar = context_set.get("clarifications") or {}
    clar_lines = (
        [str(v).strip() for v in clar.values() if str(v).strip()] if isinstance(clar, dict) else []
    )
    clar_block = "\n".join(f"- {line}" for line in clar_lines) or "(none)"
    prior_block = _prior_clarifications_block(context_set.get("prior_clarifications"))

    user_prompt = f"""<task>For each role, draft ONE grounded one-sentence intro fitted to this JD (evidence or omit the role). Output JSON only.</task>

{targets_block}

<jd>
{jd_str}
</jd>

<analysis>
Essential skills the JD names: {essential or "(none surfaced)"}
Preferred skills: {preferred or "(none)"}
Industry keywords: {keywords or "(none)"}
</analysis>

<clarifications>
{clar_block}
</clarifications>

<prior_clarifications>
{prior_block}
</prior_clarifications>"""

    result = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot per application
        response_model=DraftExperienceSummariesResponse,
        call_kind="draft_experience_summary",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("DRAFT_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT"),
        model=SONNET_MODEL,
        validation_context=_block_guard(targets_block, context_set),  # item 140
    )
    # Normalize: coerce ids, drop empties, drop drafts for roles we did not
    # stage, and keep only the FIRST draft per role. `known` is a set so the
    # membership test stays O(1) rather than rescanning `targets` per draft.
    known = {int(t["experience_id"]) for t in targets}
    drafts: list[dict[str, Any]] = []
    seen: set[int] = set()
    for d in result.get("drafts") or []:
        if not isinstance(d, dict):
            continue
        try:
            eid = int(d.get("experience_id"))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        text = str(d.get("text") or "").strip()
        if not text or eid not in known or eid in seen:
            continue
        seen.add(eid)
        d["experience_id"] = eid
        d["text"] = text
        if not isinstance(d.get("evidence"), dict):
            d["evidence"] = {"bullet_id": None, "summary_item_id": None, "quote": ""}
        drafts.append(d)
    return {"drafts": drafts}


def _current_composition_block(doc: dict[str, Any] | None) -> str:
    """Emit a compact ``<current_resume>`` block from a frozen ``approved_composition`` doc.

    Lists the positioning summary and, per role, its resolved bullets WITH their
    numeric corpus ids (from ``meta.sartor.work_provenance``, order-aligned with
    ``work[]`` — see `corpus_to_json_resume.build_json_resume_from_corpus`), so
    `draft_surgical_refinement` can name the EXACT bullet a note refers to. Not a
    LLM call site itself — a pure string builder, mirroring `_corpus_block`'s
    role in `draft_gap_fill_bullets`. Returns a placeholder for an absent/empty doc.
    """
    if not isinstance(doc, dict):
        return "(no composition yet)"
    work = doc.get("work") or []
    if not isinstance(work, list):
        work = []
    meta = doc.get("meta") or {}
    sartor_meta = meta.get("sartor") if isinstance(meta, dict) else {}
    provenance = sartor_meta.get("work_provenance") if isinstance(sartor_meta, dict) else []
    if not isinstance(provenance, list):
        provenance = []
    basics = doc.get("basics") or {}
    lines = [f"<summary>{_attr_escape(str(basics.get('summary') or ''))}</summary>"]
    for i, entry in enumerate(work):
        if not isinstance(entry, dict):
            continue
        prov = provenance[i] if i < len(provenance) and isinstance(provenance[i], dict) else {}
        eid = prov.get("experience_id")
        highlight_ids = prov.get("highlight_ids") or []
        highlights = entry.get("highlights") or []
        lines.append(
            f'<role experience_id="{eid if eid is not None else ""}" '
            f'company="{_attr_escape(str(entry.get("name", "")))}" '
            f'position="{_attr_escape(str(entry.get("position", "")))}">'
        )
        for j, text in enumerate(highlights if isinstance(highlights, list) else []):
            bid = highlight_ids[j] if j < len(highlight_ids) else None
            lines.append(
                f'  <bullet id="{bid if bid is not None else ""}">{_attr_escape(str(text))}</bullet>'
            )
        lines.append("</role>")
    return "\n".join(lines)


DRAFT_SURGICAL_REFINEMENT_SYSTEM_PROMPT = """You help a candidate make ONE scoped, targeted change to their already-assembled resume, driven by a single instruction from them. You see the resume as it stands now (with numeric role/bullet ids) as <current_resume>, their instruction as <note>, the target job as <jd>, and any confirmed facts they told us as <clarifications>.

Your task: decide the ONE item the note is about, and propose ONLY that change — never a broader rewrite.

Pick exactly one target_kind:
- "bullet": the note is about a specific accomplishment/role bullet — either sharpening an EXISTING bullet's phrasing (name it by id in supersedes_bullet_id) or, when the note asks for something the resume doesn't cover yet, a genuinely stronger NEW bullet for one role (leave supersedes_bullet_id null). Attach it to the ONE experience_id the evidence lives under.
- "summary": the note is about the opening positioning summary.
- "none": the note doesn't map to a single scoped item (it asks for a broad rewrite, a change spanning multiple roles, or something with no basis in <current_resume>/<clarifications>) — propose nothing; the candidate can make the change in Compose directly.

GROUNDING (hard rule): every claim in your proposed text must already appear in <current_resume> or <clarifications> — you are REPHRASING or SHARPENING what's there, never inventing a new metric, technology, employer, scope, seniority, or date. When "bullet" targets an existing id, keep every concrete specific from that bullet's text unless the note explicitly asks to change it (and even then, only if the new value traces to <clarifications>).

Worked examples:
  OK  (note: "make the second bullet at Acme punchier"; current_resume has bullet id 12 "Worked on the billing migration project."):
      {"target_kind":"bullet","experience_id":7,"supersedes_bullet_id":12,"text":"Led the billing migration project end to end.","pattern_kind":"manual","rationale":"Sharpens passive phrasing into an ownership-forward action verb; no new facts."}
  OK  (note: "emphasize my leadership experience more"; current_resume has no bullet naming leadership, but clarifications say "Mentored 3 junior engineers on the platform team."):
      {"target_kind":"bullet","experience_id":7,"supersedes_bullet_id":null,"text":"Mentored 3 junior engineers on the platform team, growing the group's delivery capacity.","pattern_kind":"manual","rationale":"Surfaces a confirmed leadership fact the resume doesn't yet show."}
  NOT OK (note: "make it sound like I led a bigger team"; current_resume/clarifications never state a team size):
      target_kind should be "none" — inventing a team size is fabrication, not phrasing.
  NOT OK (note: "rewrite the whole thing to sound more senior"):
      target_kind should be "none" — this asks for a broad rewrite, not one scoped item; the candidate should use Compose directly.

Output JSON only, this exact shape:
{"target_kind": "bullet" | "summary" | "none",
 "experience_id": <int> | null,
 "supersedes_bullet_id": <int> | null,
 "text": "<the proposed bullet or two-sentence summary, or \\"\\" for none>",
 "pattern_kind": "xyz" | "car" | "manual" | null,
 "rationale": "<one sentence>"}

Use numeric ids only (the number after the e/b prefix, if any)."""
DRAFT_SURGICAL_REFINEMENT_SYSTEM_PROMPT += _NO_HANDLES_IN_PROSE_RULE


def draft_surgical_refinement(
    client: anthropic.Anthropic,
    context_set: ContextSet,
    *,
    username: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    """Draft ONE scoped, single-item refinement from a free-text note (Sonnet).

    Generation-experience re-architecture item (a) — the surgical-refinement
    primitive. Unlike the legacy full-doc `generate()` refine, this targets
    exactly ONE bullet (sharpened in place, or a genuinely stronger new bullet
    where the corpus is silent) or the positioning summary — never a
    whole-document rewrite. The caller stages the free-text ask on
    `context_set["refinement_note"]`; the CURRENT assembled composition
    (`context_set["approved_composition"]`), JD, and clarifications ride on the
    context already (no other staging needed). Returns {"target_kind":
    "bullet"|"summary"|"none", "experience_id", "supersedes_bullet_id", "text",
    "pattern_kind", "rationale"}. The ROUTE re-validates ownership of any id the
    model returns — this function stays session-free. Short-circuits WITHOUT an
    LLM call when there is no frozen composition, no JD, or no note to act on.
    """
    default: dict[str, Any] = {
        "target_kind": "none",
        "experience_id": None,
        "supersedes_bullet_id": None,
        "text": "",
        "pattern_kind": None,
        "rationale": "",
    }
    note = str(context_set.get("refinement_note") or "").strip()
    doc = context_set.get("approved_composition")
    jd_value = context_set.get("jd_text", "")
    jd_str = (str(jd_value) if jd_value else "").strip()
    if not note or not isinstance(doc, dict) or not jd_str:
        return default
    if _demo_mode_active():  # F-19 — canned, no Anthropic call (grounded proposal not faked).
        return demo_fixtures.demo_draft_surgical_refinement(note)

    current_block = f"<current_resume>\n{_current_composition_block(doc)}\n</current_resume>"
    clar = context_set.get("clarifications") or {}
    clar_lines = (
        [str(v).strip() for v in clar.values() if str(v).strip()] if isinstance(clar, dict) else []
    )
    clar_block = "\n".join(f"- {line}" for line in clar_lines) or "(none)"

    user_prompt = f"""<task>Propose ONE scoped refinement from the candidate's note. Output JSON only.</task>

{current_block}

<note>{note}</note>

<jd>
{jd_str}
</jd>

<clarifications>
{clar_block}
</clarifications>"""

    result = _parse_or_retry(
        client,
        user_prompt,
        cached_user_prefix="",  # one-shot per refinement ask
        response_model=DraftSurgicalRefinementResponse,
        call_kind="draft_surgical_refinement",
        username=username,
        run_id=run_id,
        system_prompt=_resolve_system_prompt("DRAFT_SURGICAL_REFINEMENT_SYSTEM_PROMPT"),
        model=SONNET_MODEL,
        validation_context=_block_guard(current_block, context_set),  # item 140
    )
    kind = result.get("target_kind")
    if kind not in ("bullet", "summary", "none"):
        kind = "none"
    text = str(result.get("text") or "").strip()
    if kind != "none" and not text:
        kind = "none"
    return {
        "target_kind": kind,
        "experience_id": result.get("experience_id") if kind == "bullet" else None,
        "supersedes_bullet_id": result.get("supersedes_bullet_id") if kind == "bullet" else None,
        "text": text if kind != "none" else "",
        "pattern_kind": result.get("pattern_kind") if kind == "bullet" else None,
        "rationale": str(result.get("rationale") or "").strip(),
    }


_BASE_SYSTEM_PROMPTS: dict[str, str] = {
    "SYSTEM_PROMPT": SYSTEM_PROMPT,
    "EXTRACTION_SYSTEM_PROMPT": EXTRACTION_SYSTEM_PROMPT,
    "CLARIFY_SYSTEM_PROMPT": CLARIFY_SYSTEM_PROMPT,
    "CLARIFY_ITERATION_SYSTEM_PROMPT": CLARIFY_ITERATION_SYSTEM_PROMPT,
    "PROPOSAL_CRITIQUE_SYSTEM_PROMPT": PROPOSAL_CRITIQUE_SYSTEM_PROMPT,
    "RECOMMEND_SYSTEM_PROMPT": RECOMMEND_SYSTEM_PROMPT,
    "RECOMMEND_SUMMARIES_SYSTEM_PROMPT": RECOMMEND_SUMMARIES_SYSTEM_PROMPT,
    "DRAFT_SUMMARY_SYSTEM_PROMPT": DRAFT_SUMMARY_SYSTEM_PROMPT,
    "DRAFT_GAP_FILL_SYSTEM_PROMPT": DRAFT_GAP_FILL_SYSTEM_PROMPT,
    "DRAFT_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT": DRAFT_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT,
    "DRAFT_SURGICAL_REFINEMENT_SYSTEM_PROMPT": DRAFT_SURGICAL_REFINEMENT_SYSTEM_PROMPT,
    "RECOMMEND_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT": RECOMMEND_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT,
    "RECOMMEND_SKILLS_SYSTEM_PROMPT": RECOMMEND_SKILLS_SYSTEM_PROMPT,
    "SUGGEST_SKILLS_SYSTEM_PROMPT": SUGGEST_SKILLS_SYSTEM_PROMPT,
    "SUGGEST_SKILLS_FROM_CORPUS_SYSTEM_PROMPT": SUGGEST_SKILLS_FROM_CORPUS_SYSTEM_PROMPT,
    "PROMOTE_CLARIFICATION_SYSTEM_PROMPT": PROMOTE_CLARIFICATION_SYSTEM_PROMPT,
    "SCOPE_CHECK_SYSTEM_PROMPT": SCOPE_CHECK_SYSTEM_PROMPT,
}


def _resolve_system_prompt(name: str) -> str:
    """Return the active text for a persona-constant `name`.

    The candidate override when one is in scope, else the baseline constant
    (the identical object -> default-path byte-identity). `name` must be a
    registry key.
    """
    return (_prompt_overrides.get() or {}).get(name, _BASE_SYSTEM_PROMPTS[name])
