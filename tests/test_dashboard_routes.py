"""Unit tests for dashboard.routes — aggregation helpers and route smoke.

These cover the four new aggregations that drive the eval charts and
heatmap, plus a smoke test that confirms the index route renders cleanly
when no eval results exist (graceful degradation).
"""

from __future__ import annotations

import json
from typing import ClassVar

import pytest

from dashboard.routes import (
    _baseline_health,
    _cost_by_call_kind,
    _dedup_by_run,
    _failure_mode_frequency,
    _fixture_jd_labels,
    _groundedness_trend,
    _jd_label_display,
    _latest_groundedness_detail,
    _pareto_data,
    _per_rubric_pass_rate,
    _percentile,
    _reliability,
    _rubric_fixture_heatmap,
    _run_trace,
    _score_over_time,
    _summarize_calls,
)


class TestPerRubricPassRate:
    def test_empty(self):
        assert _per_rubric_pass_rate([]) == []

    def test_mixed_int_float_scores(self):
        # Phase-0 normalization should already have coerced ints to floats,
        # but the helper must work for both shapes regardless.
        records = [
            {"rubric": "grounding", "score": 4},
            {"rubric": "grounding", "score": 4.5},
            {"rubric": "grounding", "score": 3.9},
            {"rubric": "tone", "score": 5.0},
        ]
        out = _per_rubric_pass_rate(records)
        rubric_map = {r["rubric"]: r for r in out}
        assert rubric_map["grounding"]["pass_count"] == 2
        assert rubric_map["grounding"]["fail_count"] == 1
        assert rubric_map["grounding"]["pass_rate"] == round(2 / 3, 3)
        assert rubric_map["tone"]["pass_count"] == 1

    def test_pipeline_error_rows_count_as_fail(self):
        records = [
            {"rubric": "grounding", "score": None, "status": "judge_error"},
            {"rubric": "grounding", "score": 5.0},
        ]
        out = _per_rubric_pass_rate(records)
        assert out[0]["pass_count"] == 1
        assert out[0]["fail_count"] == 1

    def test_skips_records_without_rubric(self):
        records = [{"rubric": None, "score": None}, {"rubric": "tone", "score": 4.0}]
        out = _per_rubric_pass_rate(records)
        assert len(out) == 1
        assert out[0]["rubric"] == "tone"


class TestScoreOverTime:
    def test_groups_by_prompt_version(self):
        records = [
            {
                "rubric": "grounding",
                "score": 3.0,
                "prompt_version": "v1",
                "timestamp": "2026-05-01T00:00:00Z",
            },
            {
                "rubric": "grounding",
                "score": 4.5,
                "prompt_version": "v2",
                "timestamp": "2026-05-09T00:00:00Z",
            },
            {
                "rubric": "tone",
                "score": 5.0,
                "prompt_version": "v2",
                "timestamp": "2026-05-09T00:00:00Z",
            },
        ]
        out = _score_over_time(records)
        labels = sorted({d["label"] for d in out["datasets"]})
        assert labels == ["grounding", "tone"]
        # Each dataset's point carries the prompt_version label
        for ds in out["datasets"]:
            for pt in ds["data"]:
                assert "v" in pt

    def test_filters_records_without_prompt_version(self):
        records = [
            {
                "rubric": "grounding",
                "score": 3.0,
                "prompt_version": "",
                "timestamp": "2026-05-01T00:00:00Z",
            },
            {
                "rubric": "grounding",
                "score": 4.0,
                "prompt_version": "v2",
                "timestamp": "2026-05-09T00:00:00Z",
            },
        ]
        out = _score_over_time(records)
        # 1 of 2 records filtered
        assert out["filtered_records"] == 1

    def test_handles_empty_input(self):
        out = _score_over_time([])
        assert out["datasets"] == []
        assert out["labels"] == []

    def test_judge_error_record_excluded_from_trend(self):
        # _grade's in-function json.JSONDecodeError path (evals/runner.py)
        # tags status="judge_error" but leaves score=0 (not None) — this is
        # the common case where Haiku responds with unparseable text. That
        # 0 must not be plotted as a real quality score on the trend line,
        # indistinguishable from a genuine 0/5 rubric failure.
        records = [
            {
                "rubric": "grounding",
                "score": 0,
                "status": "judge_error",
                "prompt_version": "v1",
                "timestamp": "2026-05-01T00:00:00Z",
            },
            {
                "rubric": "grounding",
                "score": 4.5,
                "prompt_version": "v1",
                "timestamp": "2026-05-02T00:00:00Z",
            },
        ]
        out = _score_over_time(records)
        grounding = next(d for d in out["datasets"] if d["label"] == "grounding")
        scores = [pt["y"] for pt in grounding["data"]]
        assert 0 not in scores


class TestRubricFixtureHeatmap:
    def test_takes_most_recent_per_pair(self):
        records = [
            {
                "rubric": "grounding",
                "fixture": "A",
                "score": 3.0,
                "timestamp": "2026-05-01T00:00:00Z",
            },
            {
                "rubric": "grounding",
                "fixture": "A",
                "score": 4.5,
                "timestamp": "2026-05-09T00:00:00Z",
            },
        ]
        out = _rubric_fixture_heatmap(records)
        cell = out["rows"][0]["cells"][0]
        assert cell["score"] == 4.5

    def test_missing_pairs_are_empty_cells(self):
        # Two rubrics, but only one has data for fixture B
        records = [
            {
                "rubric": "grounding",
                "fixture": "A",
                "score": 4.0,
                "timestamp": "2026-05-09T00:00:00Z",
            },
            {"rubric": "tone", "fixture": "B", "score": 5.0, "timestamp": "2026-05-09T00:00:00Z"},
        ]
        out = _rubric_fixture_heatmap(records)
        # 2 rubrics × 2 fixtures = 4 cells; 2 should be empty (score=None)
        all_cells = [c for row in out["rows"] for c in row["cells"]]
        assert len([c for c in all_cells if c["score"] is None]) == 2

    def test_color_scales_with_score(self):
        records = [
            {
                "rubric": "grounding",
                "fixture": "A",
                "score": 0.0,
                "timestamp": "2026-05-09T00:00:00Z",
            },
            {
                "rubric": "grounding",
                "fixture": "B",
                "score": 5.0,
                "timestamp": "2026-05-09T00:00:00Z",
            },
        ]
        out = _rubric_fixture_heatmap(records)
        cells = out["rows"][0]["cells"]
        # Score 0 → hue 0 (red); score 5 → hue 120 (green)
        assert "hsl(0 " in cells[0]["color"]
        assert "hsl(120 " in cells[1]["color"]

    def test_judge_error_record_rendered_as_empty_not_red(self):
        # Same mechanism as TestScoreOverTime.test_judge_error_record_excluded_from_trend:
        # _grade's in-function json.JSONDecodeError path leaves score=0 with
        # status="judge_error". The heatmap must not color this cell hard
        # red (hsl(0 ...)) — that's visually identical to a genuine 0/5
        # rubric failure.
        records = [
            {
                "rubric": "grounding",
                "fixture": "A",
                "score": 0,
                "status": "judge_error",
                "timestamp": "2026-05-09T00:00:00Z",
            },
        ]
        out = _rubric_fixture_heatmap(records)
        cell = out["rows"][0]["cells"][0]
        assert cell["score"] is None


class TestJdLabelDisplay:
    def test_both_fields(self):
        assert _jd_label_display({"title": "Senior PM", "company": "Acme"}) == "Senior PM · Acme"

    def test_company_only(self):
        assert _jd_label_display({"title": "", "company": "Acme"}) == "Acme"

    def test_title_only(self):
        assert _jd_label_display({"title": "Senior PM", "company": ""}) == "Senior PM"

    def test_both_blank(self):
        assert _jd_label_display({"title": "", "company": ""}) == ""

    def test_none(self):
        assert _jd_label_display(None) == ""

    def test_non_dict_string(self):
        # A malformed record could carry jd_label as a bare string. Without the
        # isinstance guard, Jinja's `.title` would resolve to str.title (a
        # method), not a KeyError — this must degrade to "", not crash or leak
        # a bound-method repr into the page.
        assert _jd_label_display("Acme") == ""

    def test_whitespace_only_fields(self):
        assert _jd_label_display({"title": "  ", "company": " "}) == ""

    def test_missing_keys(self):
        assert _jd_label_display({}) == ""


class TestFixtureJdLabels:
    def test_most_recent_non_blank_wins_over_newer_blank(self):
        records = [
            {
                "fixture": "A",
                "jd_label": {"title": "Senior PM", "company": "Acme"},
                "timestamp": "2026-05-01T00:00:00Z",
            },
            {
                "fixture": "A",
                "jd_label": {"title": "", "company": ""},
                "timestamp": "2026-05-09T00:00:00Z",
            },
        ]
        assert _fixture_jd_labels(records) == {"A": "Senior PM · Acme"}

    def test_newer_label_evicts_older_label(self):
        records = [
            {
                "fixture": "A",
                "jd_label": {"title": "", "company": "Acme"},
                "timestamp": "2026-05-01T00:00:00Z",
            },
            {
                "fixture": "A",
                "jd_label": {"title": "", "company": "Initech"},
                "timestamp": "2026-05-09T00:00:00Z",
            },
        ]
        assert _fixture_jd_labels(records) == {"A": "Initech"}

    def test_records_without_jd_label_key_do_not_raise(self):
        # The raw dict shape every other test class in this file already uses.
        records = [{"fixture": "A", "rubric": "grounding", "score": 4.0}]
        assert _fixture_jd_labels(records) == {}

    def test_record_without_fixture_skipped(self):
        assert _fixture_jd_labels([{"jd_label": {"title": "", "company": "Acme"}}]) == {}

    def test_empty_records(self):
        assert _fixture_jd_labels([]) == {}


class TestFailureModeFrequency:
    def test_per_record_dedup(self):
        # One record with duplicates of "a" should still count as 1
        records = [{"failed_rules": ["a", "a", "b"]}, {"failed_rules": ["a"]}]
        out = _failure_mode_frequency(records)
        slug_map = {f["slug"]: f["count"] for f in out}
        assert slug_map["a"] == 2  # 2 records mention "a"
        assert slug_map["b"] == 1

    def test_empty_records(self):
        assert _failure_mode_frequency([]) == []

    def test_skips_empty_or_non_string_slugs(self):
        records = [{"failed_rules": ["", None, 42, "valid_slug"]}]
        out = _failure_mode_frequency(records)
        assert len(out) == 1
        assert out[0]["slug"] == "valid_slug"

    def test_sorts_by_count_desc(self):
        records = [
            {"failed_rules": ["a"]},
            {"failed_rules": ["b"]},
            {"failed_rules": ["b"]},
            {"failed_rules": ["b"]},
            {"failed_rules": ["a", "c"]},
        ]
        out = _failure_mode_frequency(records)
        assert out[0]["slug"] == "b"
        assert out[0]["count"] == 3

    def test_caps_at_twenty(self):
        records = [{"failed_rules": [f"slug_{i}"]} for i in range(40)]
        out = _failure_mode_frequency(records)
        assert len(out) == 20


class TestPercentile:
    def test_empty_list_returns_zero(self):
        assert _percentile([], 50) == 0.0
        assert _percentile([], 95) == 0.0

    def test_single_value(self):
        assert _percentile([42.0], 50) == 42.0
        assert _percentile([42.0], 95) == 42.0

    def test_p50_is_median_for_odd_count(self):
        # Sorted [1,2,3,4,5] → p50 == 3
        assert _percentile([1.0, 2.0, 3.0, 4.0, 5.0], 50) == 3.0

    def test_p95_near_top(self):
        # Sorted 0..100 → p95 should land near 95
        vals = [float(i) for i in range(101)]
        assert _percentile(vals, 95) == 95.0

    def test_interpolation(self):
        # Sorted [10, 20] → p50 should interpolate to 15
        assert _percentile([10.0, 20.0], 50) == 15.0


class TestSummarizeCalls:
    def test_includes_cost_fields(self):
        records = [
            {
                "model": "claude-sonnet-4-6",
                "input_tokens": 1000,
                "output_tokens": 500,
                "cache_creation_input_tokens": 0,
                "cache_read_input_tokens": 0,
                "latency_ms": 1000,
                "status": "ok",
            },
        ]
        out = _summarize_calls(records)
        assert "total_cost_usd" in out
        assert "mean_cost_per_call" in out
        assert out["total_cost_usd"] > 0

    def test_empty_returns_zero_cost(self):
        out = _summarize_calls([])
        assert out["total_cost_usd"] == 0.0
        assert out["mean_cost_per_call"] == 0.0
        assert out["p50_latency_ms"] == 0
        assert out["p95_latency_ms"] == 0
        assert out["p50_cost_usd"] == 0.0
        assert out["p95_cost_usd"] == 0.0

    def test_percentiles_reflect_distribution(self):
        # Six calls with widely varying latencies; mean is dragged by the
        # outlier but p50 stays near the bulk.
        records = [
            {
                "model": "claude-sonnet-4-6",
                "input_tokens": 100,
                "output_tokens": 100,
                "cache_creation_input_tokens": 0,
                "cache_read_input_tokens": 0,
                "latency_ms": ms,
                "status": "ok",
            }
            for ms in [1000, 1100, 1200, 1300, 1400, 90000]
        ]
        out = _summarize_calls(records)
        # Mean is dragged way up by the outlier; p50 stays near the bulk
        assert out["mean_latency_ms"] > 15000  # dragged by 90000
        assert 1000 <= out["p50_latency_ms"] <= 1500
        assert out["p95_latency_ms"] >= out["p50_latency_ms"]


def _make_composite(
    fixture: str = "pm-senior",
    prompt_version: str = "v1",
    timestamp: str = "2026-05-01T00:00:00Z",
    score: float = 4.2,
    run_id: str = "aabbcc112233",
    phase_latencies_ms: dict | None = None,
) -> dict:
    """Build a minimal eval_composite record for testing."""
    return {
        "rubric": "eval_composite",
        "fixture": fixture,
        "prompt_version": prompt_version,
        "timestamp": timestamp,
        "score": score,
        "run_id": run_id,
        "phase_latencies_ms": phase_latencies_ms or {"analyze": 90000, "generate": 50000},
        "scores_used": {"grounding": score},
    }


def _make_cost_record(run_id: str = "aabbcc112233", cost_usd: float = 0.13) -> dict:
    """Build a minimal non-composite record carrying cost_usd."""
    return {
        "rubric": "grounding",
        "fixture": "pm-senior",
        "run_id": run_id,
        "cost_usd": cost_usd,
        "timestamp": "2026-05-01T00:00:00Z",
    }


class TestParetoData:
    def test_empty_records(self):
        out = _pareto_data([])
        assert out["has_data"] is False
        assert out["scatter_datasets"] == []
        assert out["summary"] is None
        assert out["latency_trend"]["labels"] == []
        assert out["cost_trend"]["labels"] == []

    def test_composite_with_none_score_skipped(self):
        record = _make_composite(score=None)
        record["score"] = None
        out = _pareto_data([record])
        assert out["has_data"] is False

    def test_single_version_no_summary(self):
        records = [
            _make_composite(fixture="pm-senior", run_id="run1"),
            _make_composite(fixture="sre-mid", run_id="run2", timestamp="2026-05-02T00:00:00Z"),
            _make_cost_record(run_id="run1"),
            _make_cost_record(run_id="run2"),
        ]
        out = _pareto_data(records)
        assert out["has_data"] is True
        assert out["summary"] is None  # only one prompt_version
        assert len(out["scatter_datasets"]) == 1
        assert len(out["scatter_datasets"][0]["data"]) == 2

    def test_cost_join_by_run_id(self):
        composite = _make_composite(run_id="known_run")
        cost_record = _make_cost_record(run_id="known_run", cost_usd=0.14)
        out = _pareto_data([composite, cost_record])
        assert out["has_data"] is True
        pt = out["scatter_datasets"][0]["data"][0]
        assert pt["cost_usd"] == 0.14
        assert pt["r"] == 20.0  # only point → max_cost == 0.14 → radius = 5 + 15*1 = 20

    def test_missing_cost_defaults_radius(self):
        composite = _make_composite(run_id="no_cost_run")
        out = _pareto_data([composite])  # no cost record
        pt = out["scatter_datasets"][0]["data"][0]
        assert pt["cost_usd"] is None
        assert pt["r"] == 8.0

    def test_two_versions_delta_summary(self):
        records = [
            _make_composite(
                prompt_version="v1",
                timestamp="2026-05-01T00:00:00Z",
                score=4.0,
                run_id="r1",
                phase_latencies_ms={"analyze": 90000, "generate": 50000},
            ),
            _make_cost_record(run_id="r1", cost_usd=0.13),
            _make_composite(
                prompt_version="v2",
                timestamp="2026-05-10T00:00:00Z",
                score=4.4,
                run_id="r2",
                phase_latencies_ms={"analyze": 95000, "generate": 55000},
            ),
            _make_cost_record(run_id="r2", cost_usd=0.14),
        ]
        out = _pareto_data(records)
        assert out["summary"] is not None
        s = out["summary"]
        assert s["v_prev"] == "v1"
        assert s["v_new"] == "v2"
        assert s["delta_composite"] == pytest.approx(0.4, abs=0.001)
        assert s["delta_latency_ms"] > 0  # v2 latency is higher

    def test_pareto_improving_classification(self):
        records = [
            _make_composite(
                prompt_version="v1",
                timestamp="2026-05-01T00:00:00Z",
                score=4.0,
                run_id="r1",
                phase_latencies_ms={"analyze": 100000, "generate": 60000},
            ),
            _make_cost_record(run_id="r1", cost_usd=0.15),
            _make_composite(
                prompt_version="v2",
                timestamp="2026-05-10T00:00:00Z",
                score=4.5,
                run_id="r2",
                phase_latencies_ms={"analyze": 80000, "generate": 40000},
            ),
            _make_cost_record(run_id="r2", cost_usd=0.12),
        ]
        out = _pareto_data(records)
        assert out["summary"]["classification"] == "Pareto-improving"

    def test_dominated_classification(self):
        records = [
            _make_composite(
                prompt_version="v1",
                timestamp="2026-05-01T00:00:00Z",
                score=4.5,
                run_id="r1",
                phase_latencies_ms={"analyze": 80000, "generate": 40000},
            ),
            _make_cost_record(run_id="r1", cost_usd=0.12),
            _make_composite(
                prompt_version="v2",
                timestamp="2026-05-10T00:00:00Z",
                score=4.0,
                run_id="r2",
                phase_latencies_ms={"analyze": 100000, "generate": 60000},
            ),
            _make_cost_record(run_id="r2", cost_usd=0.15),
        ]
        out = _pareto_data(records)
        assert out["summary"]["classification"] == "Dominated"


@pytest.fixture
def dash_client(tmp_path, monkeypatch):
    """A Flask test client wired to empty tmp_path log/results dirs.

    Tests write JSONL/baseline files into ``results_dir`` before GETting, so
    the same fixture serves both the empty-state and populated-render tests.
    """
    from flask import Flask

    from dashboard import routes as dashboard_routes

    results_dir = tmp_path / "results"
    monkeypatch.setattr(dashboard_routes, "LLM_LOG", tmp_path / "no.jsonl")
    monkeypatch.setattr(dashboard_routes, "EVAL_RESULTS_DIR", results_dir)

    app = Flask(__name__)
    app.register_blueprint(dashboard_routes.dashboard_bp, url_prefix="/dashboard")

    with app.test_client() as client:
        yield client, results_dir


class TestIndexRoute:
    """Smoke test the route renders cleanly when there's nothing to display."""

    def test_index_renders_with_no_data(self, dash_client):
        client, _results_dir = dash_client
        resp = client.get("/dashboard/", headers={"Host": "127.0.0.1"})
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        # Empty-states explain what populates each panel (Sprint 6.5 education
        # rewrite — feat/education-diagnostics-annotate): pipeline (no log
        # file yet), quality, and groundedness.
        assert "Nothing to chart yet" in body
        assert "No eval scores yet" in body
        assert "No groundedness scores yet" in body
        # The throughput detail block still carries its own empty-state.
        assert "No call records" in body
        # Chart.js is vendored locally — assert the local tag AND no external CDN.
        assert "vendor/chart.umd.min.js" in body
        assert "cdn.jsdelivr.net" not in body


class TestIndexRoutePopulated:
    """The route renders POPULATED eval records (item 32's F-14 jd_label surfaces).

    Prior to this class, no test rendered the template with real eval data —
    TestIndexRoute only exercised the empty-state path.
    """

    def test_jd_labels_render_and_blank_labels_degrade_cleanly(self, dash_client):
        client, results_dir = dash_client
        results_dir.mkdir()
        records = [
            {
                "schema_version": 3,
                "source": "eval",
                "fixture": "pm-senior",
                "rubric": "grounding",
                "score": 4.5,
                "status": "ok",
                "prompt_version": "2026-06-06.1",
                "run_id": "r1",
                "timestamp": "2026-06-06T12:00:00Z",
                "failed_rules": [],
                "jd_label": {"title": "Senior PM", "company": "Acme"},
            },
            {
                # No baseline entry for this (fixture, rubric) — exercises the
                # blank-jd_label path on a SECOND fixture so the count assertion
                # below actually proves absence, not just presence.
                "schema_version": 3,
                "source": "eval",
                "fixture": "eng-staff",
                "rubric": "tone",
                "score": 3.0,
                "status": "ok",
                "prompt_version": "2026-06-06.1",
                "run_id": "r2",
                "timestamp": "2026-06-05T12:00:00Z",
                "failed_rules": [],
                "jd_label": {"title": "", "company": ""},
            },
        ]
        (results_dir / "seed.jsonl").write_text(
            "\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8"
        )
        (results_dir / "baseline_v1.json").write_text(
            json.dumps(
                {
                    "baseline_id": "v1",
                    "prompt_version": "2026-06-06.1",
                    "fixtures": {"pm-senior": {"grounding": {"mean": 4.6}}},
                }
            ),
            encoding="utf-8",
        )

        resp = client.get("/dashboard/", headers={"Host": "127.0.0.1"})
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)

        # Surfaces 1 & 2: the labeled fixture's span, stable because we own
        # that markup.
        assert '<span class="jd-label" title="Senior PM · Acme">Senior PM · Acme</span>' in body
        # Blank degradation, gated NUMERICALLY: pm-senior appears on both the
        # heatmap <th> and the baseline-health row = 2. eng-staff has no
        # baseline entry (so no health row) and a blank label (so no heatmap
        # span) — a positive-substring check alone couldn't prove that.
        assert body.count('class="jd-label"') == 2

        # Surface 3: the restored recent-eval table, both rows present —
        # labeled and blank-degraded (empty cell, not a stray separator).
        assert 'data-detail="recent"' in body
        assert "<td>Senior PM · Acme</td>" in body
        recent_start = body.index('<div class="detail" data-detail="recent">')
        recent_block = body[recent_start : recent_start + 2000]
        assert "<td>eng-staff</td><td></td>" in recent_block

    def test_non_eval_record_sharing_the_results_dir_does_not_crash(self, dash_client):
        # A real repro, not a hypothetical: evals/results/*.jsonl can hold
        # reports from OTHER tools (a vector_before_after_*.jsonl comparison
        # run) that share the directory but carry no "fixture"/"score" at
        # all. Every other aggregation already gates on a truthy fixture; the
        # restored table renders raw records directly and must not 500 on
        # Jinja's Undefined when it meets one.
        client, results_dir = dash_client
        results_dir.mkdir()
        records = [
            {"kind": "vector_before_after", "mean_delta": 0.3, "top_k": 5},
            {
                "schema_version": 3,
                "source": "eval",
                "fixture": "pm-senior",
                "rubric": "grounding",
                "score": 4.5,
                "status": "ok",
                "prompt_version": "2026-06-06.1",
                "run_id": "r1",
                "timestamp": "2026-06-06T12:00:00Z",
                "failed_rules": [],
            },
        ]
        (results_dir / "vector_before_after_seed.jsonl").write_text(
            "\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8"
        )

        resp = client.get("/dashboard/", headers={"Host": "127.0.0.1"})
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        assert "<td>pm-senior</td>" in body
        assert "vector_before_after" not in body


def _make_grounded(
    run_id: str,
    score: float,
    rate: float = 0.0,
    timestamp: str = "2026-06-06T00:00:00Z",
    prompt_version: str = "v1",
    rubric: str = "grounding",
    fixture: str = "pm-senior",
    flagged_count: int = 0,
    flagged_samples: list | None = None,
    per_bullet: list | None = None,
) -> dict:
    """A per-rubric eval record carrying the 2026-06-06 groundedness block."""
    return {
        "rubric": rubric,
        "fixture": fixture,
        "run_id": run_id,
        "prompt_version": prompt_version,
        "timestamp": timestamp,
        "score": 4.5,
        "deterministic_metrics": {
            "groundedness": {
                "layers": ["L0"],
                "fabricated_specifics_rate": rate,
                "flagged_count": flagged_count,
                "score": score,
            },
            "fabricated_specifics": {
                "total_bullets": 10,
                "total_specifics": 20,
                "flagged": flagged_count,
                "fabricated_specifics_rate": rate,
                "per_bullet": per_bullet or [],
                "flagged_samples": flagged_samples or [],
            },
        },
    }


class TestDedupByRun:
    def test_keeps_first_per_run_id(self):
        records = [
            {"run_id": "r1", "n": 1},
            {"run_id": "r1", "n": 2},
            {"run_id": "r2", "n": 3},
        ]
        out = _dedup_by_run(records)
        assert [r["n"] for r in out] == [1, 3]

    def test_records_without_run_id_kept_individually(self):
        records = [{"run_id": ""}, {"run_id": ""}, {"run_id": "r1"}]
        assert len(_dedup_by_run(records)) == 3


class TestGroundednessTrend:
    def test_empty(self):
        out = _groundedness_trend([])
        assert out["has_data"] is False
        assert out["datasets"] == []
        assert out["points"] == 0

    def test_dedups_by_run_id(self):
        # Same run, two rubrics carrying the identical groundedness block → 1 point.
        records = [
            _make_grounded("r1", score=4.5, rubric="grounding"),
            _make_grounded("r1", score=4.5, rubric="tone"),
        ]
        out = _groundedness_trend(records)
        assert out["points"] == 1
        assert out["datasets"][0]["data"][0]["y"] == 4.5

    def test_sorted_by_timestamp_and_carries_version_and_rate(self):
        records = [
            _make_grounded(
                "r2", score=4.0, rate=0.2, timestamp="2026-06-07T00:00:00Z", prompt_version="v2"
            ),
            _make_grounded(
                "r1", score=5.0, rate=0.0, timestamp="2026-06-06T00:00:00Z", prompt_version="v1"
            ),
        ]
        out = _groundedness_trend(records)
        data = out["datasets"][0]["data"]
        assert [d["x"] for d in data] == ["2026-06-06T00:00:00Z", "2026-06-07T00:00:00Z"]
        assert data[0]["v"] == "v1" and data[1]["v"] == "v2"
        assert data[1]["rate"] == 0.2

    def test_skips_records_without_groundedness(self):
        records = [
            {
                "rubric": "grounding",
                "run_id": "r1",
                "timestamp": "2026-06-06T00:00:00Z",
                "deterministic_metrics": {"verb_diversity": 1.0},
            },  # pre-2026-06-06 shape
        ]
        out = _groundedness_trend(records)
        assert out["has_data"] is False


class TestLatestGroundednessDetail:
    def test_empty(self):
        assert _latest_groundedness_detail([])["has_data"] is False

    def test_picks_most_recent_and_surfaces_evidence(self):
        records = [
            _make_grounded("r1", score=5.0, timestamp="2026-06-06T00:00:00Z"),
            _make_grounded(
                "r2",
                score=3.5,
                rate=0.3,
                timestamp="2026-06-08T00:00:00Z",
                prompt_version="v2",
                flagged_count=2,
                flagged_samples=["$5M", "Kubernetes"],
                per_bullet=[{"bullet": "Led $5M migration", "n_specifics": 2, "flagged": ["$5M"]}],
            ),
        ]
        out = _latest_groundedness_detail(records)
        assert out["has_data"] is True
        assert out["prompt_version"] == "v2"
        assert out["run_id"] == "r2"
        assert out["score"] == 3.5
        assert out["flagged_count"] == 2
        assert "$5M" in out["flagged_samples"]
        assert out["per_bullet"][0]["flagged"] == ["$5M"]

    def test_prose_line_count_passes_through_and_defaults_to_zero(self):
        # Item 197: the check reads prose lines too, so the tile must be able to say so.
        # Records written before it carry no such key.
        old = _make_grounded("r1", score=5.0, timestamp="2026-06-06T00:00:00Z")
        assert _latest_groundedness_detail([old])["total_prose_lines"] == 0
        assert _latest_groundedness_detail([old])["prose_flagged"] == 0
        assert _latest_groundedness_detail([old])["per_prose_line"] == []
        new = _make_grounded("r2", score=4.0, timestamp="2026-06-08T00:00:00Z")
        line = {"line": "Cut waits by 75%.", "n_specifics": 1, "flagged": ["75%"]}
        new["deterministic_metrics"]["fabricated_specifics"].update(
            total_prose_lines=3, prose_total_specifics=4, prose_flagged=1, per_prose_line=[line]
        )
        out = _latest_groundedness_detail([old, new])
        assert out["total_prose_lines"] == 3
        assert out["prose_total_specifics"] == 4
        assert out["prose_flagged"] == 1
        assert out["per_prose_line"] == [line]
        assert out["total_bullets"] == 10


class TestCostByCallKind:
    def _call(self, kind: str, out_tokens: int) -> dict:
        return {
            "call": kind,
            "model": "claude-sonnet-4-6",
            "input_tokens": 1000,
            "output_tokens": out_tokens,
            "cache_creation_input_tokens": 0,
            "cache_read_input_tokens": 0,
        }

    def test_empty(self):
        assert _cost_by_call_kind([]) == []

    def test_groups_and_sorts_by_total_cost_desc(self):
        records = [
            self._call("generate", 2000),
            self._call("generate", 2000),
            self._call("clarify", 100),
        ]
        out = _cost_by_call_kind(records)
        assert out[0]["call_kind"] == "generate"
        assert out[0]["count"] == 2
        assert out[0]["total_cost_usd"] >= out[1]["total_cost_usd"]

    def test_missing_call_kind_labeled_unknown(self):
        out = _cost_by_call_kind(
            [{"model": "claude-sonnet-4-6", "output_tokens": 10, "input_tokens": 10}]
        )
        assert out[0]["call_kind"] == "unknown"


class TestReliability:
    def test_empty(self):
        out = _reliability([])
        assert out["total"] == 0
        assert out["error_rate"] == 0.0
        assert out["truncation_rate"] == 0.0
        assert out["by_call_kind"] == []

    def test_error_and_truncation_rates(self):
        records = [
            {"call": "generate", "status": "ok", "stop_reason": "end_turn"},
            {"call": "generate", "status": "error", "stop_reason": None},
            {"call": "generate", "status": "ok", "stop_reason": "max_tokens"},
            {"call": "analyze", "status": "ok", "stop_reason": "end_turn"},
        ]
        out = _reliability(records)
        assert out["total"] == 4
        assert out["error_count"] == 1
        assert out["error_rate"] == 0.25
        assert out["truncation_count"] == 1
        assert out["truncation_rate"] == 0.25
        gen = next(k for k in out["by_call_kind"] if k["call_kind"] == "generate")
        assert gen["total"] == 3
        assert gen["error_count"] == 1
        assert gen["truncation_count"] == 1


class TestRunTrace:
    def test_no_run_id(self):
        out = _run_trace([{"call": "generate", "latency_ms": 100}])
        assert out["has_data"] is False
        assert out["runs"] == []

    def test_groups_orders_and_computes_pct(self):
        records = [
            {
                "run_id": "r1",
                "call": "generate",
                "latency_ms": 30000,
                "timestamp": "2026-06-06T00:00:02Z",
                "model": "m",
                "status": "ok",
            },
            {
                "run_id": "r1",
                "call": "analyze",
                "latency_ms": 90000,
                "timestamp": "2026-06-06T00:00:01Z",
                "model": "m",
                "status": "ok",
            },
        ]
        out = _run_trace(records)
        assert out["has_data"] is True
        spans = out["latest"]["spans"]
        # Ordered by timestamp ascending → analyze first
        assert [s["call_kind"] for s in spans] == ["analyze", "generate"]
        assert out["latest"]["total_latency_ms"] == 120000
        assert spans[0]["pct"] == 75.0
        assert spans[1]["pct"] == 25.0
        # bar_pct scales each bar to the LONGEST span (max → 100%), not the total,
        # so a short span stays visible: analyze (90000) is the max → 100.0;
        # generate (30000) → 30000/90000 = 33.3.
        assert spans[0]["bar_pct"] == 100.0
        assert spans[1]["bar_pct"] == 33.3

    def test_latest_run_is_most_recent(self):
        records = [
            {
                "run_id": "old",
                "call": "generate",
                "latency_ms": 1,
                "timestamp": "2026-06-01T00:00:00Z",
                "model": "m",
                "status": "ok",
            },
            {
                "run_id": "new",
                "call": "generate",
                "latency_ms": 1,
                "timestamp": "2026-06-09T00:00:00Z",
                "model": "m",
                "status": "ok",
            },
        ]
        out = _run_trace(records)
        assert out["latest"]["run_id"] == "new"
        assert len(out["runs"]) == 2


class TestBaselineHealth:
    _BASELINE: ClassVar[dict] = {
        "baseline_id": "v1.0.2_test",
        "prompt_version": "2026-05-24.4",
        "fixtures": {
            "pm-senior": {
                "grounding": {"mean": 4.6},
                "tone": {"mean": 4.2},
                "ats_format": {"mean": 4.5},
            },
        },
    }

    def test_no_baseline(self):
        out = _baseline_health(
            [{"fixture": "pm-senior", "rubric": "grounding", "score": 4.0, "timestamp": "t"}], {}
        )
        assert out["has_baseline"] is False

    def test_verdict_bands(self):
        records = [
            # delta -0.6 → regressed
            {
                "fixture": "pm-senior",
                "rubric": "grounding",
                "score": 4.0,
                "timestamp": "2026-06-06T00:00:00Z",
            },
            # delta -0.35 → watch
            {
                "fixture": "pm-senior",
                "rubric": "tone",
                "score": 3.85,
                "timestamp": "2026-06-06T00:00:00Z",
            },
            # delta -0.1 → ok
            {
                "fixture": "pm-senior",
                "rubric": "ats_format",
                "score": 4.4,
                "timestamp": "2026-06-06T00:00:00Z",
            },
        ]
        out = _baseline_health(records, self._BASELINE)
        by_rubric = {r["rubric"]: r["status"] for r in out["rows"]}
        assert by_rubric["grounding"] == "regressed"
        assert by_rubric["tone"] == "watch"
        assert by_rubric["ats_format"] == "ok"
        # overall is the worst verdict present
        assert out["overall"] == "regressed"
        assert out["counts"] == {"ok": 1, "watch": 1, "regressed": 1}

    def test_overall_ok_when_all_pass(self):
        records = [
            {
                "fixture": "pm-senior",
                "rubric": "grounding",
                "score": 4.7,
                "timestamp": "2026-06-06T00:00:00Z",
            },
        ]
        out = _baseline_health(records, self._BASELINE)
        assert out["overall"] == "ok"

    def test_skips_rubric_absent_from_baseline(self):
        records = [
            {
                "fixture": "pm-senior",
                "rubric": "unknown_rubric",
                "score": 1.0,
                "timestamp": "2026-06-06T00:00:00Z",
            },
        ]
        out = _baseline_health(records, self._BASELINE)
        assert out["rows"] == []
        assert out["overall"] == "unknown"

    def test_takes_most_recent_score_per_pair(self):
        records = [
            {
                "fixture": "pm-senior",
                "rubric": "grounding",
                "score": 4.0,
                "timestamp": "2026-06-06T00:00:00Z",
            },  # regressed, older
            {
                "fixture": "pm-senior",
                "rubric": "grounding",
                "score": 4.6,
                "timestamp": "2026-06-08T00:00:00Z",
            },  # ok, newer → wins
        ]
        out = _baseline_health(records, self._BASELINE)
        assert out["rows"][0]["status"] == "ok"


class TestFilterCallsSinceDate:
    """Item 112: a date-only Since floor parses naive; telemetry timestamps are
    offset-aware (`+00:00`) or `Z`-suffixed. Comparing the two raised TypeError."""

    _RECORDS: ClassVar[list[dict[str, str]]] = [
        {"timestamp": "2026-08-31T23:59:59+00:00", "username": "u", "model": "m"},
        {"timestamp": "2026-09-01T00:00:01+00:00", "username": "u", "model": "m"},
        {"timestamp": "2026-09-02T10:00:00Z", "username": "u", "model": "m"},
        {"timestamp": "2026-08-01T10:00:00", "username": "u", "model": "m"},  # naive row
    ]

    def test_date_only_floor_against_aware_timestamps(self):
        from dashboard.routes import _filter_calls

        out = _filter_calls(list(self._RECORDS), "2026-09-01", "", "")
        assert [r["timestamp"] for r in out] == [
            "2026-09-01T00:00:01+00:00",
            "2026-09-02T10:00:00Z",
        ]

    def test_aware_floor_against_naive_and_aware_timestamps(self):
        from dashboard.routes import _filter_calls

        out = _filter_calls(list(self._RECORDS), "2026-09-02T00:00:00+00:00", "", "")
        assert [r["timestamp"] for r in out] == ["2026-09-02T10:00:00Z"]

    def test_index_route_with_since_renders(self, dash_client, monkeypatch, tmp_path):
        from dashboard import routes as dashboard_routes

        client, _results_dir = dash_client
        log_path = tmp_path / "calls.jsonl"
        log_path.write_text(
            "\n".join(json.dumps(r) for r in self._RECORDS) + "\n", encoding="utf-8"
        )
        monkeypatch.setattr(dashboard_routes, "LLM_LOG", log_path)
        resp = client.get("/dashboard/?since=2026-09-01", headers={"Host": "127.0.0.1"})
        assert resp.status_code == 200


class TestReadJsonlSkipsNonObjects:
    """Item 121: `json.loads` accepts `[1]`, `"s"` and `3`; every caller calls `.get`."""

    def test_non_object_lines_are_skipped(self, tmp_path):
        from dashboard.routes import _read_jsonl

        path = tmp_path / "x.jsonl"
        path.write_text('{"a": 1}\n[1, 2]\n"str"\n42\nnull\n{"b": 2}\n', encoding="utf-8")
        assert _read_jsonl(path) == [{"a": 1}, {"b": 2}]


class TestRunDetailRoute:
    """GET /api/run/<run_id> — Epic C C2, UX-7/UX-8's composite endpoint."""

    def test_non_object_line_in_log_is_not_a_500(self, dash_client, monkeypatch, tmp_path):
        """Item 121: one non-object JSON line used to raise AttributeError -> 500."""
        from dashboard import routes as dashboard_routes

        client, _results_dir = dash_client
        log_path = tmp_path / "calls.jsonl"
        row = {"run_id": "r1", "call": "analyze", "model": "m", "status": "ok"}
        log_path.write_text(
            json.dumps(row) + '\n["r1"]\n"r1"\n' + json.dumps(row) + "\n", encoding="utf-8"
        )
        monkeypatch.setattr(dashboard_routes, "LLM_LOG", log_path)
        resp = client.get("/dashboard/api/run/r1", headers={"Host": "127.0.0.1"})
        assert resp.status_code == 200
        assert resp.get_json()["reliability"]["total"] == 2

    def test_only_this_runs_lines_are_parsed(self, dash_client, monkeypatch, tmp_path):
        """Item 121: the modal used to json-parse the whole log to find one run. Lines
        that cannot belong to the run are now rejected by a substring check first."""
        from dashboard import routes as dashboard_routes

        client, _results_dir = dash_client
        log_path = tmp_path / "calls.jsonl"
        lines = [json.dumps({"run_id": f"other{i}", "call": "x"}) for i in range(50)]
        lines.append(json.dumps({"run_id": "r1", "call": "analyze", "status": "ok"}))
        log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        monkeypatch.setattr(dashboard_routes, "LLM_LOG", log_path)

        parsed: list[str] = []
        real_loads = json.loads

        def counting_loads(s, *a, **kw):
            parsed.append(s)
            return real_loads(s, *a, **kw)

        monkeypatch.setattr(dashboard_routes.json, "loads", counting_loads)
        resp = client.get("/dashboard/api/run/r1", headers={"Host": "127.0.0.1"})
        monkeypatch.setattr(dashboard_routes.json, "loads", real_loads)
        assert resp.status_code == 200
        assert len([s for s in parsed if "other" in s]) == 0

    def test_non_localhost_request_gets_403(self, dash_client):
        client, _results_dir = dash_client
        resp = client.get("/dashboard/api/run/r1", headers={"Host": "example.com"})
        assert resp.status_code == 403

    def test_unknown_run_id_is_404_not_found(self, dash_client):
        client, _results_dir = dash_client
        resp = client.get("/dashboard/api/run/nope", headers={"Host": "127.0.0.1"})
        assert resp.status_code == 404
        body = resp.get_json()
        assert body["found"] is False
        assert body["run_id"] == "nope"

    def test_scopes_spans_cost_and_errors_to_the_one_run(self, dash_client, monkeypatch, tmp_path):
        from dashboard import routes as dashboard_routes

        client, _results_dir = dash_client
        log_path = tmp_path / "calls.jsonl"
        records = [
            {
                "run_id": "r1",
                "call": "analyze",
                "model": "m",
                "status": "ok",
                "latency_ms": 1000,
                "timestamp": "2026-09-24T00:00:01Z",
            },
            {
                "run_id": "r1",
                "call": "generate",
                "model": "m",
                "status": "error",
                "stop_reason": "max_tokens",
                "latency_ms": 500,
                "timestamp": "2026-09-24T00:00:02Z",
                "error_type": "LLMConfigurationError",
                "error_message": "call=generate could not be sent — no credential configured",
            },
            # A second run's calls must NOT leak into r1's detail.
            {
                "run_id": "r2",
                "call": "analyze",
                "model": "m",
                "status": "ok",
                "latency_ms": 9999,
                "timestamp": "2026-09-24T00:00:03Z",
            },
        ]
        log_path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
        monkeypatch.setattr(dashboard_routes, "LLM_LOG", log_path)

        resp = client.get("/dashboard/api/run/r1", headers={"Host": "127.0.0.1"})
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["found"] is True
        assert body["run_id"] == "r1"
        assert len(body["spans"]) == 2
        assert body["total_latency_ms"] == 1500
        assert body["reliability"]["error_count"] == 1
        assert body["reliability"]["total"] == 2  # r2's call excluded

        # The errors list carries the C1c error_type/error_message fields
        # verbatim -- this route never re-derives or re-redacts them.
        assert len(body["errors"]) == 1
        err = body["errors"][0]
        assert err["call_kind"] == "generate"
        assert err["stop_reason"] == "max_tokens"
        assert err["error_type"] == "LLMConfigurationError"
        assert err["error_message"] == "call=generate could not be sent — no credential configured"

        cost_kinds = {c["call_kind"] for c in body["cost_by_call_kind"]}
        assert cost_kinds == {"analyze", "generate"}

    def test_pre_c1c_error_row_has_no_error_type_or_message(
        self, dash_client, monkeypatch, tmp_path
    ):
        """A row logged before C1c (or any row missing the keys) surfaces
        error_type/error_message as None -- never a fabricated string, never
        a KeyError."""
        from dashboard import routes as dashboard_routes

        client, _results_dir = dash_client
        log_path = tmp_path / "calls.jsonl"
        records = [
            {
                "run_id": "r1",
                "call": "generate",
                "model": "m",
                "status": "error",
                "stop_reason": "max_tokens",
                "latency_ms": 500,
                "timestamp": "2026-09-24T00:00:02Z",
                # No error_type/error_message -- a legacy pre-C1c row.
            },
        ]
        log_path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
        monkeypatch.setattr(dashboard_routes, "LLM_LOG", log_path)

        resp = client.get("/dashboard/api/run/r1", headers={"Host": "127.0.0.1"})
        assert resp.status_code == 200
        body = resp.get_json()
        err = body["errors"][0]
        assert err["error_type"] is None
        assert err["error_message"] is None


CAND_PV = "candidate:0123456789ab"
MODEL_CAND = {"SONNET_MODEL": "claude-sonnet-5-5"}


def _as_prompt_candidate(rec: dict) -> dict:
    return {**rec, "prompt_version": CAND_PV}


def _as_model_candidate(rec: dict) -> dict:
    return {**rec, "model_overrides": dict(MODEL_CAND)}


@pytest.fixture(params=[_as_prompt_candidate, _as_model_candidate], ids=["prompt", "model"])
def to_candidate(request):
    """Both candidate kinds must be kept out of every baseline view (item 137)."""
    return request.param


class TestCandidateRecordsAreNotBaseline:
    """A candidate run (prompt override or model override) is labelled AND excluded.

    Before item 137 the dashboard only labelled `candidate:<hash>` in a tooltip, so a losing
    candidate became the heatmap cell, flipped the baseline-health badge, lowered the pass rate and
    sat on the same score-over-time line as the baseline.
    """

    @staticmethod
    def _graded(score, ts, **extra):
        return {
            "rubric": "grounding",
            "fixture": "pm-senior",
            "score": score,
            "prompt_version": "v1",
            "timestamp": ts,
            "run_id": f"run-{ts}",
            **extra,
        }

    def test_pass_rate_ignores_candidates(self, to_candidate):
        recs = [
            self._graded(5.0, "2026-05-01T00:00:00Z"),
            to_candidate(self._graded(1.0, "2026-05-02T00:00:00Z")),
        ]

        out = _per_rubric_pass_rate(recs)

        assert out[0]["total"] == 1
        assert out[0]["pass_count"] == 1

    def test_score_over_time_ignores_candidates_and_counts_them_apart(self, to_candidate):
        recs = [
            self._graded(4.5, "2026-05-01T00:00:00Z"),
            to_candidate(self._graded(1.0, "2026-05-02T00:00:00Z")),
            {**self._graded(3.0, "2026-05-03T00:00:00Z"), "prompt_version": ""},
        ]

        out = _score_over_time(recs)

        points = [pt for ds in out["datasets"] for pt in ds["data"]]
        assert [pt["y"] for pt in points] == [4.5]
        # `filtered_records` keeps its old meaning (untagged, pre-tagging records) ...
        assert out["filtered_records"] == 1
        # ... and the candidate record is reported separately.
        assert out["candidate_records"] == 1

    def test_heatmap_cell_is_the_latest_baseline_record(self, to_candidate):
        recs = [
            self._graded(4.5, "2026-05-01T00:00:00Z"),
            to_candidate(self._graded(1.0, "2026-05-09T00:00:00Z")),  # newer, must not win
        ]

        out = _rubric_fixture_heatmap(recs)

        assert out["rows"][0]["cells"][0]["score"] == 4.5

    def test_failure_modes_ignore_candidates(self, to_candidate):
        recs = [
            self._graded(4.5, "2026-05-01T00:00:00Z", failed_rules=["a"]),
            to_candidate(self._graded(1.0, "2026-05-02T00:00:00Z", failed_rules=["b", "b"])),
        ]

        assert _failure_mode_frequency(recs) == [{"slug": "a", "count": 1}]

    def test_baseline_health_is_not_flipped_by_a_losing_candidate(self, to_candidate):
        baseline = {"fixtures": {"pm-senior": {"grounding": {"mean": 4.5}}}}
        recs = [
            self._graded(4.5, "2026-05-01T00:00:00Z"),
            to_candidate(self._graded(1.0, "2026-05-09T00:00:00Z")),
        ]

        out = _baseline_health(recs, baseline)

        assert out["overall"] == "ok"
        assert out["counts"] == {"ok": 1, "watch": 0, "regressed": 0}

    def test_groundedness_ignores_candidates(self, to_candidate):
        recs = [
            _make_grounded("r-base", 4.8, timestamp="2026-06-06T00:00:00Z"),
            to_candidate(_make_grounded("r-cand", 1.0, timestamp="2026-06-07T00:00:00Z")),
        ]

        trend = _groundedness_trend(recs)
        detail = _latest_groundedness_detail(recs)

        assert [p["y"] for p in trend["datasets"][0]["data"]] == [4.8]
        assert detail["score"] == 4.8  # the candidate is newer but is not "the latest run"

    def test_only_candidates_leaves_the_baseline_views_empty(self, to_candidate):
        recs = [to_candidate(self._graded(1.0, "2026-05-02T00:00:00Z"))]

        assert _score_over_time(recs)["datasets"] == []
        assert _per_rubric_pass_rate(recs) == []
        assert _rubric_fixture_heatmap(recs)["rubrics"] == []


class TestParetoLabelsCandidates:
    def _runs(self):
        return [
            _make_composite(prompt_version="v1", run_id="r1", timestamp="2026-05-01T00:00:00Z"),
            _make_composite(prompt_version="v2", run_id="r2", timestamp="2026-05-05T00:00:00Z"),
            # The candidate runs LAST, so before this change it was "the newest version".
            _make_composite(
                prompt_version=CAND_PV, run_id="r3", timestamp="2026-05-10T00:00:00Z", score=1.0
            ),
            {
                **_make_composite(
                    prompt_version="v2", run_id="r4", timestamp="2026-05-11T00:00:00Z"
                ),
                "model_overrides": dict(MODEL_CAND),
            },
        ]

    def test_candidates_are_their_own_labelled_series(self):
        out = _pareto_data(self._runs())

        labels = [ds["label"] for ds in out["scatter_datasets"]]
        assert labels[:2] == ["v1", "v2"]  # baseline series keep their plain version label
        assert CAND_PV in labels
        # A model candidate shares the real prompt version, so its label must say what differs
        # or its points would merge into the baseline "v2" series.
        model_label = next(lbl for lbl in labels if "SONNET_MODEL" in lbl)
        assert model_label.startswith("v2")
        assert "claude-sonnet-5-5" in model_label
        by_label = {ds["label"]: ds for ds in out["scatter_datasets"]}
        assert len(by_label["v2"]["data"]) == 1

    def test_summary_trajectory_and_trends_use_baseline_versions_only(self):
        out = _pareto_data(self._runs())

        assert out["summary"]["v_prev"] == "v1"
        assert out["summary"]["v_new"] == "v2"
        assert [p["version"] for p in out["timeline_dataset"]["data"]] == ["v1", "v2"]
        assert out["latency_trend"]["labels"] == ["v1", "v2"]
        assert out["cost_trend"]["labels"] == ["v1", "v2"]

    def test_only_candidate_runs_still_plot_without_a_trajectory(self):
        out = _pareto_data([_make_composite(prompt_version=CAND_PV, run_id="r1")])

        assert out["has_data"] is True
        assert [ds["label"] for ds in out["scatter_datasets"]] == [CAND_PV]
        assert out["timeline_dataset"]["data"] == []
        assert out["summary"] is None


class TestGeneratedTextSidecarsAreInvisible:
    """`feat/eval-keep-generated-text` (item 194 preparation): a run now leaves a
    `<timestamp>.texts/` directory of sidecar files beside its JSONL, and its records carry new
    path keys. The dashboard must read both without error and render exactly what it did before."""

    _RECORD: ClassVar[dict] = {
        "schema_version": 3,
        "source": "eval",
        "fixture": "pm-senior",
        "rubric": "grounding",
        "score": 4.5,
        "status": "ok",
        "prompt_version": "2026-06-06.1",
        "run_id": "r1",
        "timestamp": "2026-06-06T12:00:00Z",
        "failed_rules": [],
        "jd_label": {"title": "Senior PM", "company": "Acme"},
    }
    _NEW_KEYS: ClassVar[dict] = {
        "generated_resume_path": "20260606_120000Z.texts/t/pm-senior.resume.md",
        "generated_cover_letter_path": None,
        "sidecar_errors": {"cover_letter": "OSError: disk full"},
        "judge_raw_reply_path": "20260606_120000Z.texts/t/pm-senior.judge.grounding.txt",
        "distinctiveness_raw_reply_path": None,
    }

    def _render(self, client) -> str:
        resp = client.get("/dashboard/", headers={"Host": "127.0.0.1"})
        assert resp.status_code == 200
        return resp.get_data(as_text=True)

    def test_new_keys_and_sidecar_directory_change_nothing(self, dash_client):
        from dashboard import routes as dashboard_routes

        client, results_dir = dash_client
        results_dir.mkdir()
        run = results_dir / "20260606_120000Z.jsonl"
        run.write_text(json.dumps(self._RECORD) + "\n", encoding="utf-8")
        before_records = dashboard_routes._read_eval_results()
        before_body = self._render(client)

        run.write_text(json.dumps({**self._RECORD, **self._NEW_KEYS}) + "\n", encoding="utf-8")
        texts = results_dir / "20260606_120000Z.texts" / "t"
        texts.mkdir(parents=True)
        (texts / "pm-senior.resume.md").write_text("- Led a launch\n", encoding="utf-8")
        (texts / "pm-senior.judge.grounding.txt").write_text("not json", encoding="utf-8")
        after_records = dashboard_routes._read_eval_results()
        after_body = self._render(client)

        assert len(after_records) == len(before_records) == 1
        stripped = {k: v for k, v in after_records[0].items() if k not in self._NEW_KEYS}
        assert stripped == before_records[0]
        assert after_body == before_body
