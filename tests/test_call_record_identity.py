"""Item 181: every call-log row carries the identity the later eval steps key on.

A content hash of the system text as sent, a producer id, a parse outcome from the parse loops,
and (only inside an active trace context) W3C trace/span/parent ids and a case id. The tests
drive the real `_call_llm_streaming` / `_parse_or_retry*` / `log_judge_call` against a duck-typed
stand-in client, with `_emit_call_log` redirected, so no row reaches a real log.

Bodies are untyped like the rest of tests/.
"""

from __future__ import annotations

import json

import pytest
from pydantic import BaseModel

import analyzer
import call_identity as ci
from analyzer import LLMResponseError
from tests._fake_llm import FakeClient as _Client
from tests._fake_llm import FakeStream as _Stream
from tests._fake_llm import FakeUsage as _Usage


class _M(BaseModel):
    a: str


GOOD = '{"a": "x"}'
BAD = "not json"


@pytest.fixture(autouse=True)
def _rows(monkeypatch):
    rows: list[dict] = []
    monkeypatch.setattr(analyzer, "_emit_call_log", rows.append)
    return rows


def _parse(client, **kw):
    return analyzer._parse_or_retry(
        client,
        "prompt",
        cached_user_prefix="",
        response_model=_M,
        call_kind="clarify",
        username="u",
        run_id="r",
        **kw,
    )


# ---------- hash and producer id ------------------------------------------------------


def test_row_hash_is_the_system_text_as_sent(_rows):
    analyzer._call_llm(_Client(_Stream(GOOD)), "p", call_kind="t")
    assert _rows[0]["prompt_sha256"] == ci.text_sha256(analyzer.SYSTEM_PROMPT)


def test_explicit_system_prompt_is_what_is_hashed(_rows):
    analyzer._call_llm(_Client(_Stream(GOOD)), "p", call_kind="t", system_prompt="custom persona")
    assert _rows[0]["prompt_sha256"] == ci.text_sha256("custom persona")


def test_an_active_override_changes_the_hash(_rows):
    with analyzer.prompt_overrides({"SYSTEM_PROMPT": "candidate text"}):
        analyzer._call_llm(_Client(_Stream(GOOD)), "p", call_kind="t")
    assert _rows[0]["prompt_sha256"] == ci.text_sha256("candidate text")


def test_producer_id_follows_the_recipe(_rows):
    analyzer._call_llm(_Client(_Stream(GOOD)), "p", call_kind="clarify", max_tokens=64)
    row = _rows[0]
    assert row["producer_id"] == ci.producer_id(
        call_kind="clarify",
        prompt_sha256=row["prompt_sha256"],
        model=row["answered_model"],
        settings=row["request_settings"],
    )


def test_a_retry_row_has_the_same_producer_id(_rows):
    _parse(_Client(_Stream(BAD), _Stream(GOOD)))
    first, second = _rows
    assert second["call"] == "clarify_retry"
    assert first["producer_id"] == second["producer_id"]


def test_a_float_setting_costs_the_producer_id_not_the_row(_rows, monkeypatch):
    monkeypatch.setattr(analyzer, "thinking_setting", lambda model: {"budget": 0.5})
    analyzer._call_llm(_Client(_Stream(GOOD)), "p", call_kind="t")
    assert len(_rows) == 1
    assert _rows[0]["producer_id"] is None
    assert _rows[0]["prompt_sha256"].startswith("sha256:")


def test_judge_row_carries_hash_and_producer_id(_rows):
    class _Resp:
        usage = _Usage()
        model = "claude-judge"
        stop_reason = "end_turn"
        _request_id = "req_j"

    analyzer.log_judge_call(
        call_kind="judge_grade",
        username="eval:fx",
        model="claude-judge",
        request_kwargs={
            "model": "claude-judge",
            "max_tokens": 8,
            "system": "grader",
            "messages": [],
        },
        response=_Resp(),
        elapsed_ms=3,
    )
    row = _rows[0]
    assert row["prompt_sha256"] == ci.text_sha256("grader")
    assert row["producer_id"].startswith("sha256:")
    assert "parse_outcome" not in row


# ---------- trace context -------------------------------------------------------------


def test_no_trace_context_means_no_id_keys(_rows):
    analyzer._call_llm(_Client(_Stream(GOOD)), "p", call_kind="t")
    for key in ("trace_id", "span_id", "parent_span_id", "case_id"):
        assert key not in _rows[0]


def test_inside_a_trace_context_rows_carry_ids(_rows):
    trace, parent = ci.new_trace_id(), ci.new_span_id()
    with analyzer.trace_context(trace, case_id="fx", parent_span_id=parent):
        analyzer._call_llm(_Client(_Stream(GOOD), _Stream(GOOD)), "p", call_kind="t")
        analyzer._call_llm(_Client(_Stream(GOOD)), "p", call_kind="t")
    for row in _rows:
        assert row["trace_id"] == trace
        assert row["case_id"] == "fx"
        assert row["parent_span_id"] == parent
        assert ci.is_span_id(row["span_id"])
    assert _rows[0]["span_id"] != _rows[1]["span_id"]


def test_trace_context_without_parent_or_case_omits_them(_rows):
    with analyzer.trace_context(ci.new_trace_id()):
        analyzer._call_llm(_Client(_Stream(GOOD)), "p", call_kind="t")
    assert "parent_span_id" not in _rows[0]
    assert "case_id" not in _rows[0]


def test_trace_context_is_restored_on_exit(_rows):
    with analyzer.trace_context(ci.new_trace_id()):
        pass
    analyzer._call_llm(_Client(_Stream(GOOD)), "p", call_kind="t")
    assert "trace_id" not in _rows[0]


@pytest.mark.parametrize("bad", ["", "0" * 32, "abc", None])
def test_trace_context_rejects_a_malformed_trace_id(bad):
    with pytest.raises(ValueError, match="trace_id"), analyzer.trace_context(bad):
        pass


def test_judge_row_is_a_child_of_the_case(_rows):
    class _Resp:
        usage = _Usage()
        model = "claude-judge"
        stop_reason = "end_turn"
        _request_id = "req_j"

    trace, case_span = ci.new_trace_id(), ci.new_span_id()
    with analyzer.trace_context(trace, case_id="fx", parent_span_id=case_span):
        analyzer.log_judge_call(
            call_kind="judge_grade",
            username="eval:fx",
            model="claude-judge",
            request_kwargs={"model": "claude-judge", "system": "g", "messages": []},
            response=_Resp(),
            elapsed_ms=1,
        )
    assert _rows[0]["trace_id"] == trace
    assert _rows[0]["parent_span_id"] == case_span


# ---------- parse outcome (deferred write) ---------------------------------------------


def test_first_try_accepted(_rows):
    _parse(_Client(_Stream(GOOD)))
    assert [r["parse_outcome"] for r in _rows] == ["accepted_first_try"]


def test_accepted_after_a_retry_writes_one_row_per_attempt(_rows):
    _parse(_Client(_Stream(BAD), _Stream(GOOD)))
    assert [(r["call"], r["attempt"], r["parse_outcome"]) for r in _rows] == [
        ("clarify", 1, "rejected_retried"),
        ("clarify_retry", 2, "accepted_after_retry"),
    ]


def test_refused_after_the_last_attempt(_rows):
    with pytest.raises(LLMResponseError):
        _parse(_Client(_Stream(BAD), _Stream(BAD)))
    assert [r["parse_outcome"] for r in _rows] == ["rejected_retried", "refused"]


def test_a_send_failure_writes_one_error_row_without_an_outcome(_rows):
    with pytest.raises(RuntimeError):
        _parse(_Client(_Stream(GOOD, fail=RuntimeError("boom"))))
    assert len(_rows) == 1
    assert _rows[0]["status"] == "error"
    assert "parse_outcome" not in _rows[0]


def test_a_send_failure_on_the_retry_does_not_inherit_the_previous_outcome(_rows):
    with pytest.raises(RuntimeError):
        _parse(_Client(_Stream(BAD), _Stream(GOOD, fail=RuntimeError("boom"))))
    assert [r["status"] for r in _rows] == ["ok", "error"]
    assert _rows[0]["parse_outcome"] == "rejected_retried"
    assert "parse_outcome" not in _rows[1]


def test_streaming_loop_outcomes_and_row_count(_rows):
    events = list(
        analyzer._parse_or_retry_streaming(
            _Client(_Stream(BAD), _Stream(GOOD)),
            "prompt",
            cached_user_prefix="",
            response_model=_M,
            call_kind="clarify",
            username="u",
            run_id="r",
        )
    )
    assert events[-1][0] == "done"
    assert [r["parse_outcome"] for r in _rows] == ["rejected_retried", "accepted_after_retry"]


def test_an_abandoned_streaming_loop_still_writes_its_row_once(_rows):
    gen = analyzer._parse_or_retry_streaming(
        _Client(_Stream(GOOD)),
        "prompt",
        cached_user_prefix="",
        response_model=_M,
        call_kind="clarify",
        username="u",
        run_id="r",
    )
    assert next(gen)[0] == "chunk"
    gen.close()
    assert len(_rows) == 1


def test_a_direct_streaming_call_writes_immediately_without_an_outcome(_rows):
    list(analyzer._call_llm_streaming(_Client(_Stream(GOOD)), "p", call_kind="avatar_answer"))
    assert len(_rows) == 1
    assert "parse_outcome" not in _rows[0]


# ---------- the row hash and the lock hash are the same hash ----------------------------


@pytest.mark.parametrize("name", sorted(analyzer._BASE_SYSTEM_PROMPTS))
def test_row_hash_of_each_registered_prompt_equals_its_lock_hash(_rows, name):
    """The lock is only worth gating if it hashes what a call sends (item 181)."""
    from scripts import prompt_lock

    analyzer._call_llm(
        _Client(_Stream(GOOD)),
        "p",
        call_kind="t",
        system_prompt=analyzer._BASE_SYSTEM_PROMPTS[name],
    )
    assert _rows[0]["prompt_sha256"] == prompt_lock.load()["prompts"][name]


# ---------- the reason a reply was rejected (item 203) ----------------------------------

# Distinctive words in the fake replies: none of them may reach the row (the row is metadata).
_PROSE = "quokka marmalade zebra"


def _rec_json(*rationales, extra=None):
    items = [
        {"experience_id": "e1", "bullet_ids": ["b12"], "rationale": r, **(extra or {})}
        for r in rationales
    ]
    return json.dumps({"recommendations": items})


LEAK = _rec_json(f"Shipped the {_PROSE} migration at b12 and b14", f"{_PROSE} again, see b12")
CLEAN = _rec_json("Ran the queue behind a load balancer")


def _guard(hard_fields=()):
    guard = analyzer._block_guard(
        '<career_corpus><experience id="e1" company="Acme">'
        '<bullet id="b12" tags="">Ran 40 t3 instances</bullet>'
        '<bullet id="b14" tags="">Cut deploy time 60%</bullet></experience></career_corpus>',
        hard_fields=hard_fields,
    )
    assert guard is not None
    return guard


def _loop(client, streaming, *, context=None, model=None, **extra):
    kw = {
        "cached_user_prefix": "",
        "response_model": model or analyzer.RecommendResponse,
        "call_kind": "recommend",
        "username": "u",
        "run_id": "r",
        "validation_context": context,
        **extra,
    }
    if streaming:
        return list(analyzer._parse_or_retry_streaming(client, "prompt", **kw))
    return analyzer._parse_or_retry(client, "prompt", **kw)


_BOTH_LOOPS = pytest.mark.parametrize(
    "streaming", [False, True], ids=["non-streaming", "streaming"]
)


@_BOTH_LOOPS
def test_a_leak_rejection_names_the_guard_the_path_and_the_handles(_rows, streaming):
    _loop(_Client(_Stream(LEAK), _Stream(CLEAN)), streaming, context=_guard())
    first, second = _rows
    assert first["parse_outcome"] == "rejected_retried"
    assert first["rejection"] == {
        "error": "ValidationError",
        "errors": [
            {
                "loc": "recommendations[].rationale",
                "type": "value_error",
                "guard": "handle_leak",
                "handles": ["b12", "b14"],
            }
        ],
    }
    # An accepted retry carries no reason, and the first reply's reason does not leak onto it.
    assert second["parse_outcome"] == "accepted_after_retry"
    assert "rejection" not in second


@_BOTH_LOOPS
def test_no_reply_text_reaches_the_row(_rows, streaming):
    _loop(_Client(_Stream(LEAK), _Stream(CLEAN)), streaming, context=_guard())
    dumped = json.dumps(_rows)
    for word in [*_PROSE.split(), "Shipped", "migration", "again"]:
        assert word not in dumped
    _assert_only_schema_vocabulary(_rows[0]["rejection"], analyzer.RecommendResponse)


@_BOTH_LOOPS
def test_a_json_decode_failure_records_only_its_class(_rows, streaming):
    broken = '{"recommendations": [ ' + _PROSE  # truncated JSON that still carries prose
    _loop(_Client(_Stream(broken), _Stream(CLEAN)), streaming, context=_guard())
    assert _rows[0]["rejection"] == {"error": "JSONDecodeError"}
    assert "quokka" not in json.dumps(_rows)


@_BOTH_LOOPS
def test_an_ordinary_schema_failure_records_path_and_error_code(_rows, streaming):
    _loop(_Client(_Stream("{}"), _Stream(CLEAN)), streaming)
    assert _rows[0]["parse_outcome"] == "rejected_retried"
    assert _rows[0]["rejection"] == {
        "error": "ValidationError",
        "errors": [{"loc": "recommendations", "type": "missing"}],
    }


@_BOTH_LOOPS
def test_a_refused_row_carries_the_reason_of_the_last_reply(_rows, streaming):
    guard = _guard(("recommendations",))
    with pytest.raises(LLMResponseError):
        _loop(_Client(_Stream(LEAK), _Stream(LEAK)), streaming, context=guard)
    assert [r["parse_outcome"] for r in _rows] == ["rejected_retried", "refused"]
    assert _rows[1]["rejection"]["errors"][0]["guard"] == "handle_leak"
    assert _rows[1]["rejection"] == _rows[0]["rejection"]


@_BOTH_LOOPS
def test_a_soft_leak_row_carries_the_reason_it_was_accepted_despite(_rows, streaming):
    _loop(_Client(_Stream(LEAK), _Stream(LEAK)), streaming, context=_guard())
    assert [r["parse_outcome"] for r in _rows] == ["rejected_retried", "accepted_soft_leak"]
    assert _rows[1]["rejection"]["errors"][0]["handles"] == ["b12", "b14"]


@_BOTH_LOOPS
def test_a_retry_send_failure_does_not_inherit_the_previous_reason(_rows, streaming):
    client = _Client(_Stream(LEAK), _Stream(CLEAN, fail=RuntimeError("boom")))
    with pytest.raises(RuntimeError):
        _loop(client, streaming, context=_guard())
    assert "rejection" in _rows[0]
    assert _rows[1]["status"] == "error"
    assert "rejection" not in _rows[1]


@_BOTH_LOOPS
def test_accepted_first_try_rows_gain_no_key(_rows, streaming):
    _loop(_Client(_Stream(CLEAN)), streaming, context=_guard())
    assert [r["parse_outcome"] for r in _rows] == ["accepted_first_try"]
    assert "rejection" not in _rows[0]


def _assert_only_schema_vocabulary(rejection, model):
    """Every path segment is a name the schema declares, one our prompts ask for, or `?` (item 203)."""
    allowed = analyzer._declared_names(model) | analyzer._PROMPT_SUBKEYS | {"?"}
    for entry in rejection.get("errors", []):
        for segment in entry["loc"].split("."):
            if segment:
                assert segment.rstrip("[]") in allowed, entry["loc"]


def _extraction_reply(**fields):
    base = {
        "essential_skills": [],
        "preferred_skills": [],
        "industry_keywords": [],
        "hidden_qualities": [],
        "professional_vocabulary": [],
        "keyword_placement": [],
    }
    return json.dumps({**base, **fields})


_EXTRACT_CLEAN = _extraction_reply()
# The reviewer's probe: each of these is a key the model chose, under a field typed `Any`.
_HOSTILE = {
    "invented-word": {"Kubernetes": "see b12"},
    "identifier-shaped": {"Acme_Corp_Payments": "see b12"},
    "personal-identifier": {"Jane_Doe_ssn_123": "see b12"},
    "dotted-email": {"jane.doe@example.com": "see b12"},
    "nested": {"Acme": {"Kubernetes": ["x", {"Jane": "see b12"}]}},
    "dotted-nested": {"a.b": {"c.d": "see b12"}},
    "bracketed": {"key[3]": "see b12", "x[]": "see b12"},
}
_HOSTILE_WORDS = [
    "Kubernetes",
    "Acme",
    "Corp",
    "Jane",
    "Doe",
    "ssn",
    "example",
    "jane",
    "Payments",
]


@_BOTH_LOOPS
@pytest.mark.parametrize("keys", _HOSTILE.values(), ids=_HOSTILE.keys())
def test_a_key_the_reply_chose_never_reaches_the_row(_rows, streaming, keys):
    reply = _extraction_reply(keyword_placement=keys)
    _loop(
        _Client(_Stream(reply), _Stream(_EXTRACT_CLEAN)),
        streaming,
        context=_guard(),
        model=analyzer.AnalyzeExtractionResponse,
    )
    rejection = _rows[0]["rejection"]
    locs = [e["loc"] for e in rejection["errors"]]
    assert locs, "the guard did not fire, so the probe tested nothing"
    # `keyword_placement` is declared, every deeper name is the reply's: all collapse to `?`.
    assert set(locs) <= {"keyword_placement.?", "keyword_placement.?[]"}, locs
    _assert_only_schema_vocabulary(rejection, analyzer.AnalyzeExtractionResponse)
    dumped = json.dumps(_rows)
    for word in _HOSTILE_WORDS:
        assert word not in dumped, word


@_BOTH_LOOPS
def test_the_keys_our_prompt_asks_for_under_an_untyped_field_stay_readable(_rows, streaming):
    reply = _extraction_reply(keyword_placement=[{"how": "see b12", "suggested_location": "b14"}])
    _loop(
        _Client(_Stream(reply), _Stream(_EXTRACT_CLEAN)),
        streaming,
        context=_guard(),
        model=analyzer.AnalyzeExtractionResponse,
    )
    assert [e["loc"] for e in _rows[0]["rejection"]["errors"]] == [
        "keyword_placement[].how",
        "keyword_placement[].suggested_location",
    ]


@_BOTH_LOOPS
def test_a_key_beside_the_asked_for_ones_still_collapses(_rows, streaming):
    item = {"how": "see b12", "Kubernetes": "see b12", "keyword": "x"}
    reply = _extraction_reply(keyword_placement=[item])
    _loop(
        _Client(_Stream(reply), _Stream(_EXTRACT_CLEAN)),
        streaming,
        context=_guard(),
        model=analyzer.AnalyzeExtractionResponse,
    )
    assert [e["loc"] for e in _rows[0]["rejection"]["errors"]] == [
        "keyword_placement[].how",
        "keyword_placement[].?",
    ]
    assert "Kubernetes" not in json.dumps(_rows)


def _prompt_template_strings():
    """Every string constant in analyzer.py longer than 200 characters that is not a docstring."""
    import ast
    from pathlib import Path

    tree = ast.parse(Path(analyzer.__file__).read_text(encoding="utf-8"))
    docstrings = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        and node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
    }
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and len(node.value) > 200
        and id(node) not in docstrings
    ]


def test_every_prompt_subkey_is_a_json_key_one_of_our_prompt_templates_asks_for():
    import re

    templates = _prompt_template_strings()
    assert templates
    missing = [
        name
        for name in sorted(analyzer._PROMPT_SUBKEYS)
        if not any(re.search(rf'"{name}"\s*:', text) for text in templates)
    ]
    assert missing == []
    assert len(analyzer._PROMPT_SUBKEYS) < 40  # small and literal; grow it on purpose


@_BOTH_LOOPS
def test_a_nested_declared_path_stays_readable(_rows, streaming):
    reply = _extraction_reply(hidden_qualities=[{"category": "vibes", "signal": "x"}])
    _loop(
        _Client(_Stream(reply), _Stream(_EXTRACT_CLEAN)),
        streaming,
        model=analyzer.AnalyzeExtractionResponse,
    )
    assert _rows[0]["rejection"] == {
        "error": "ValidationError",
        "errors": [{"loc": "hidden_qualities[].category", "type": "literal_error"}],
    }
    assert "vibes" not in json.dumps(_rows)


def test_the_declared_vocabulary_reaches_nested_models_and_is_cached():
    names = analyzer._declared_names(analyzer.AnalyzeExtractionResponse)
    assert {"hidden_qualities", "category", "signal", "keyword_placement"} <= names
    assert "Kubernetes" not in names and "how" not in names
    assert analyzer._declared_names(analyzer.AnalyzeExtractionResponse) is names


def test_the_vocabulary_walk_covers_containers_unions_aliases_and_cycles():
    from pydantic import BaseModel, Field

    class Leaf(BaseModel):
        leaf_name: str
        aliased: str = Field(default="", alias="wireName")

    class Node(BaseModel):
        child: Node | None = None
        by_key: dict[str, Leaf] = {}
        either: Leaf | int = 0
        many: list[list[Leaf]] = []

    names = analyzer._declared_names(Node)
    assert {"child", "by_key", "either", "many", "leaf_name", "aliased", "wireName"} <= names


class _Wide(analyzer._LLMResponse):
    f0: object
    f1: object
    f2: object
    f3: object
    f4: object
    f5: object
    f6: object
    f7: object
    f8: object
    f9: object
    f10: object
    f11: object


_WIDE_LEAK = json.dumps({f"f{i}": "see b12" for i in range(12)})
_WIDE_CLEAN = json.dumps({f"f{i}": "ok" for i in range(12)})


@_BOTH_LOOPS
def test_entries_are_capped_with_a_count_of_the_rest(_rows, streaming):
    _loop(
        _Client(_Stream(_WIDE_LEAK), _Stream(_WIDE_CLEAN)),
        streaming,
        context=_guard(),
        model=_Wide,
    )
    rejection = _rows[0]["rejection"]
    assert [e["loc"] for e in rejection["errors"]] == [f"f{i}" for i in range(8)]
    assert rejection["more"] == 4


@_BOTH_LOOPS
def test_handles_are_capped_in_both_loops(_rows, streaming):
    handles = {"prefixed": frozenset(f"b{i}" for i in range(30)), "bare": frozenset()}
    guard = {"handle_guard": {"handles": handles, "source_tokens": frozenset(), "hard_fields": ()}}
    rationale = " ".join(f"b{i}" for i in range(30))
    _loop(_Client(_Stream(_rec_json(rationale)), _Stream(CLEAN)), streaming, context=guard)
    assert len(_rows[0]["rejection"]["errors"][0]["handles"]) == 8


@_BOTH_LOOPS
def test_one_attempt_only_a_leak_is_accepted_soft_with_its_reason(_rows, streaming):
    _loop(_Client(_Stream(LEAK)), streaming, context=_guard(), max_attempts=1)
    assert [r["parse_outcome"] for r in _rows] == ["accepted_soft_leak"]
    assert _rows[0]["rejection"]["errors"][0]["guard"] == "handle_leak"


@_BOTH_LOOPS
def test_one_attempt_only_a_hard_leak_is_refused_with_its_reason(_rows, streaming):
    guard = _guard(("recommendations",))
    with pytest.raises(LLMResponseError):
        _loop(_Client(_Stream(LEAK)), streaming, context=guard, max_attempts=1)
    assert [r["parse_outcome"] for r in _rows] == ["refused"]
    assert _rows[0]["rejection"]["errors"][0]["handles"] == ["b12", "b14"]


@_BOTH_LOOPS
def test_three_attempts_each_failed_reply_has_its_own_reason(_rows, streaming):
    client = _Client(_Stream(LEAK), _Stream("{}"), _Stream(CLEAN))
    _loop(client, streaming, context=_guard(), max_attempts=3)
    assert [r["parse_outcome"] for r in _rows] == [
        "rejected_retried",
        "rejected_retried",
        "accepted_after_retry",
    ]
    assert _rows[0]["rejection"]["errors"][0]["guard"] == "handle_leak"
    assert _rows[1]["rejection"]["errors"] == [{"loc": "recommendations", "type": "missing"}]
    assert "rejection" not in _rows[2]


def test_abandoning_the_stream_right_after_a_rejection_keeps_the_row_whole(_rows):
    gen = analyzer._parse_or_retry_streaming(
        _Client(_Stream(LEAK), _Stream(CLEAN)),
        "prompt",
        cached_user_prefix="",
        response_model=analyzer.RecommendResponse,
        call_kind="recommend",
        username="u",
        run_id="r",
        validation_context=_guard(),
    )
    event = next(gen)
    while event[0] != "retry":
        event = next(gen)
    gen.close()
    assert len(_rows) == 1
    assert _rows[0]["parse_outcome"] == "rejected_retried"
    assert _rows[0]["rejection"]["errors"][0]["guard"] == "handle_leak"


def test_abandoning_the_stream_inside_the_retry_does_not_inherit_the_reason(_rows):
    gen = analyzer._parse_or_retry_streaming(
        _Client(_Stream(LEAK), _Stream(CLEAN)),
        "prompt",
        cached_user_prefix="",
        response_model=analyzer.RecommendResponse,
        call_kind="recommend",
        username="u",
        run_id="r",
        validation_context=_guard(),
    )
    event = next(gen)
    while event[0] != "retry":
        event = next(gen)
    assert next(gen)[0] == "chunk"  # the retry's stream has started
    gen.close()
    assert [r.get("parse_outcome") for r in _rows] == ["rejected_retried", None]
    assert "rejection" not in _rows[1]


@_BOTH_LOOPS
def test_a_failure_while_describing_the_rejection_changes_nothing_else(
    _rows, streaming, monkeypatch
):
    def boom(exc, response_model):
        raise ValueError("secret prose from the reply")

    monkeypatch.setattr(analyzer, "_build_rejection", boom)
    _loop(_Client(_Stream(LEAK), _Stream(CLEAN)), streaming, context=_guard())
    assert [r["parse_outcome"] for r in _rows] == ["rejected_retried", "accepted_after_retry"]
    assert _rows[0]["rejection"] == {"error": "ValidationError"}
    assert "secret" not in json.dumps(_rows)


@_BOTH_LOOPS
def test_a_failure_while_describing_the_final_rejection_still_raises_the_same_error(
    _rows, streaming, monkeypatch
):
    monkeypatch.setattr(analyzer, "_build_rejection", lambda exc, response_model: 1 / 0)
    with pytest.raises(LLMResponseError):
        _loop(_Client(_Stream("{}"), _Stream("{}")), streaming)
    assert [r["parse_outcome"] for r in _rows] == ["rejected_retried", "refused"]
    assert _rows[1]["rejection"] == {"error": "ValidationError"}


def test_handles_are_capped_per_entry(_rows):
    handles = {"prefixed": frozenset(f"b{i}" for i in range(30)), "bare": frozenset()}
    guard = {"handle_guard": {"handles": handles, "source_tokens": frozenset(), "hard_fields": ()}}
    rationale = " ".join(f"b{i}" for i in range(30))
    _loop(_Client(_Stream(_rec_json(rationale)), _Stream(CLEAN)), False, context=guard)
    entry = _rows[0]["rejection"]["errors"][0]
    assert len(entry["handles"]) == 8
    assert entry["handles"][0] == "b0"


def test_a_handle_that_does_not_have_the_id_shape_is_dropped():
    from pydantic import model_validator

    class _Leaky(analyzer._LLMResponse):
        a: object

        @model_validator(mode="after")
        def _boom(self):
            raise analyzer.HandleLeakError("m", [("a", "Kubernetes"), ("a", "b1"), ("a", "id 44")])

    with pytest.raises(analyzer.ValidationError) as caught:
        _Leaky.model_validate({"a": 1})
    rejection = analyzer._rejection_fields(caught.value, _Leaky)
    assert rejection["errors"][0]["handles"] == ["b1", "id 44"]
