"""Unit tests for evals/runner.py and dashboard normalization.

These cover the eval-result schema migration (0-5 int → 0.0-5.0 float),
the score-coercion safety net at the judge boundary, and the dashboard's
backward-compatible record normalization.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from dashboard.routes import _normalize_eval_record


class TestNormalizeEvalRecord:
    """The dashboard reads old (int score) and new (float score) records side
    by side. _normalize_eval_record coerces them to a single shape."""

    def test_int_score_becomes_float(self):
        out = _normalize_eval_record({"score": 4, "rubric": "grounding"})
        assert isinstance(out["score"], float)
        assert out["score"] == 4.0

    def test_float_score_passes_through(self):
        out = _normalize_eval_record({"score": 3.7, "rubric": "grounding"})
        assert out["score"] == pytest.approx(3.7)

    def test_none_score_preserved(self):
        out = _normalize_eval_record({"score": None, "rubric": "grounding"})
        assert out["score"] is None

    def test_missing_score_field_left_absent(self):
        # Pipeline-error rows may legitimately lack the field
        out = _normalize_eval_record({"rubric": None, "status": "pipeline_error"})
        assert "score" not in out or out.get("score") is None

    def test_malformed_score_becomes_none(self):
        out = _normalize_eval_record({"score": "not-a-number", "rubric": "grounding"})
        assert out["score"] is None

    def test_defaults_for_missing_fields(self):
        out = _normalize_eval_record({"score": 5, "rubric": "grounding"})
        assert out["schema_version"] == 1  # legacy default
        assert out["score_max"] == 5.0
        assert out["prompt_version"] == ""
        assert out["failed_rules"] == []
        assert out["reasons"] == []
        # F-14: records predating the JD-label field default to blank.
        assert out["jd_label"] == {"title": "", "company": ""}

    def test_existing_fields_retained(self):
        out = _normalize_eval_record(
            {
                "score": 5,
                "schema_version": 2,
                "score_max": 5.0,
                "prompt_version": "2026-05-09.1",
                "run_id": "abc123def456",
                "failed_rules": ["invented_metric"],
                "reasons": ["test"],
            }
        )
        assert out["schema_version"] == 2
        assert out["prompt_version"] == "2026-05-09.1"
        assert out["run_id"] == "abc123def456"
        assert out["failed_rules"] == ["invented_metric"]

    def test_default_run_id_is_empty_string(self):
        # Legacy records without run_id should normalize to "" so the dashboard
        # template's `or "—"` fallback works without raising.
        out = _normalize_eval_record({"score": 5, "rubric": "grounding"})
        assert out["run_id"] == ""

    def test_does_not_mutate_input(self):
        original = {"score": 4, "rubric": "grounding"}
        _normalize_eval_record(original)
        assert original == {"score": 4, "rubric": "grounding"}


class TestPassThreshold:
    """4.0 should pass; 3.9 should fail. Verifies the float boundary."""

    def test_pass_threshold_is_float(self):
        from evals.runner import PASS_THRESHOLD

        assert PASS_THRESHOLD == 4.0
        assert isinstance(PASS_THRESHOLD, float)

    def test_classification_at_boundary(self):
        from evals.runner import PASS_THRESHOLD

        assert PASS_THRESHOLD <= 4.0
        assert PASS_THRESHOLD > 3.9
        assert PASS_THRESHOLD <= 4.1


class TestGradeCoercion:
    """Haiku judges occasionally emit integer scores. The runner must coerce
    to float at the boundary so all downstream code can assume float."""

    def _make_judge_response(self, json_text: str) -> MagicMock:
        msg = MagicMock()
        msg.content = [MagicMock(text=json_text)]
        return msg

    def test_integer_score_coerced_to_float(self, tmp_path: Path):
        from evals.runner import _grade

        client = MagicMock()
        client.messages.create.return_value = self._make_judge_response(
            '{"score": 4, "reasons": ["ok"], "failed_rules": []}'
        )

        rubric = tmp_path / "rubric.md"
        rubric.write_text("Grade this.", encoding="utf-8")

        grade = _grade(client, rubric, {"fixture": "test"})
        assert isinstance(grade["score"], float)
        assert grade["score"] == 4.0

    def test_fractional_score_preserved(self, tmp_path: Path):
        from evals.runner import _grade

        client = MagicMock()
        client.messages.create.return_value = self._make_judge_response(
            '{"score": 4.3, "reasons": ["nearly"], "failed_rules": []}'
        )

        rubric = tmp_path / "rubric.md"
        rubric.write_text("Grade this.", encoding="utf-8")

        grade = _grade(client, rubric, {"fixture": "test"})
        assert isinstance(grade["score"], float)
        assert grade["score"] == pytest.approx(4.3)

    def test_string_score_falls_back_to_zero(self, tmp_path: Path):
        from evals.runner import _grade

        client = MagicMock()
        client.messages.create.return_value = self._make_judge_response(
            '{"score": "high", "reasons": ["bad judge output"], "failed_rules": []}'
        )

        rubric = tmp_path / "rubric.md"
        rubric.write_text("Grade this.", encoding="utf-8")

        grade = _grade(client, rubric, {"fixture": "test"})
        # Coercion failure → score becomes 0.0 (a clear "did not pass")
        assert grade["score"] == 0.0

    def test_unparseable_json_returns_zero(self, tmp_path: Path):
        from evals.runner import _grade

        client = MagicMock()
        client.messages.create.return_value = self._make_judge_response("not json at all")

        rubric = tmp_path / "rubric.md"
        rubric.write_text("Grade this.", encoding="utf-8")

        grade = _grade(client, rubric, {"fixture": "test"})
        assert grade["score"] == 0
        assert "raw" in grade

    def test_unparseable_json_marks_status_judge_error(self, tmp_path: Path):
        """Malformed judge responses must be flagged as judge_error so
        _detect_regression and the summary roll-up skip them. Without
        this, the caller's grade.setdefault('status', 'ok') labels the
        record as a successful 0-score grading and fires a
        false-positive WARN against the baseline.
        """
        from evals.runner import _grade

        client = MagicMock()
        client.messages.create.return_value = self._make_judge_response("not json at all")

        rubric = tmp_path / "rubric.md"
        rubric.write_text("Grade this.", encoding="utf-8")

        grade = _grade(client, rubric, {"fixture": "test"})
        assert grade["status"] == "judge_error"
        assert "judge response was not valid JSON" in grade["reasons"]


class TestSchemaConstants:
    """Schema version + score max constants must be exported from the runner."""

    def test_schema_version_present(self):
        from evals.runner import SCHEMA_VERSION

        assert SCHEMA_VERSION == 3

    def test_score_max_present(self):
        from evals.runner import SCORE_MAX

        assert SCORE_MAX == 5.0


class TestRegressionDetection:
    """The runner compares each new (fixture, rubric) score to the most-recent
    prior score and warns when the drop exceeds REGRESSION_DELTA."""

    def test_no_baseline_returns_none(self):
        from evals.runner import _detect_regression

        out = _detect_regression("a", "grounding", 4.5, baseline={})
        assert out is None

    def test_score_drop_flagged_as_regression(self, monkeypatch):
        # Force a tight delta so any drop > 0.1 trips
        monkeypatch.setattr("evals.runner.REGRESSION_DELTA", 0.1)
        from evals.runner import _detect_regression

        baseline = {("a", "grounding"): {"score": 4.8, "prompt_version": "v1"}}
        out = _detect_regression("a", "grounding", 3.5, baseline)
        assert out is not None
        assert out["is_regression"] is True
        assert out["is_improvement"] is False
        assert out["delta"] == -1.3
        assert out["prev_prompt_version"] == "v1"

    def test_score_improvement_flagged(self, monkeypatch):
        monkeypatch.setattr("evals.runner.REGRESSION_DELTA", 0.1)
        from evals.runner import _detect_regression

        baseline = {("a", "tone"): {"score": 3.8}}
        out = _detect_regression("a", "tone", 4.7, baseline)
        assert out is not None
        assert out["is_improvement"] is True
        assert out["is_regression"] is False
        assert out["delta"] == 0.9

    def test_within_delta_is_neither(self, monkeypatch):
        monkeypatch.setattr("evals.runner.REGRESSION_DELTA", 0.5)
        from evals.runner import _detect_regression

        baseline = {("a", "tone"): {"score": 4.5}}
        out = _detect_regression("a", "tone", 4.2, baseline)
        assert out is not None
        assert out["is_regression"] is False
        assert out["is_improvement"] is False
        # delta = -0.3, within ±0.5

    def test_int_baseline_score_handled(self, monkeypatch):
        # Legacy int score in baseline should still compare
        monkeypatch.setattr("evals.runner.REGRESSION_DELTA", 0.5)
        from evals.runner import _detect_regression

        baseline = {("a", "grounding"): {"score": 5}}
        out = _detect_regression("a", "grounding", 3.0, baseline)
        assert out is not None
        assert out["is_regression"] is True
        assert out["prev_score"] == 5.0

    def test_load_baseline_excludes_current_file(self, tmp_path, monkeypatch):
        # Two prior result files + a "current" one. Current file's records
        # should be excluded so the new run can be compared against history only.
        from evals.runner import _load_baseline_scores

        results_dir = tmp_path / "results"
        results_dir.mkdir()
        monkeypatch.setattr("evals.runner.RESULTS_DIR", results_dir)

        (results_dir / "20260501_000000Z.jsonl").write_text(
            '{"fixture": "a", "rubric": "grounding", "score": 4.5, "timestamp": "2026-05-01T00:00:00Z"}\n',
            encoding="utf-8",
        )
        (results_dir / "20260507_000000Z.jsonl").write_text(
            '{"fixture": "a", "rubric": "grounding", "score": 4.8, "timestamp": "2026-05-07T00:00:00Z"}\n',
            encoding="utf-8",
        )
        current = results_dir / "20260509_000000Z.jsonl"
        current.write_text(
            '{"fixture": "a", "rubric": "grounding", "score": 1.0, "timestamp": "2026-05-09T00:00:00Z"}\n',
            encoding="utf-8",
        )
        baseline = _load_baseline_scores(current)
        # Should pick the more-recent prior run (4.8), not the current one (1.0)
        assert baseline[("a", "grounding")]["score"] == 4.8


class TestLegacyResultCompatibility:
    """A real result line from before the migration must still load via the
    dashboard normalize helper without raising."""

    def test_v1_record_loads(self):
        v1_record = json.loads(
            '{"timestamp": "2026-05-06T23:50:05Z", "source": "eval", '
            '"fixture": "data-scientist-junior", "rubric": "grounding", '
            '"score": 2, "reasons": ["a", "b"], "failed_rules": ["invented_metric"], '
            '"status": "ok"}'
        )
        out = _normalize_eval_record(v1_record)
        assert out["score"] == 2.0
        assert out["schema_version"] == 1
        assert out["failed_rules"] == ["invented_metric"]


class TestGroundednessComposite:
    """The reportable groundedness signal is L0-only by default and gracefully
    enriches to L0+L1+L2 only when --grounding-signals produced real scores."""

    def test_l0_only_by_default(self):
        from evals.runner import _groundedness_composite

        block = _groundedness_composite({"fabricated_specifics_rate": 0.2, "flagged": 3})
        assert block["layers"] == ["L0"]
        assert block["fabricated_specifics_rate"] == 0.2
        assert block["flagged_count"] == 3
        # score is a 0–5 projection: 5 * (1 - 0.2) = 4.0
        assert block["score"] == 4.0
        # No L1/L2 keys until enriched.
        assert "mean_entailment" not in block

    def test_clean_l0_scores_five(self):
        from evals.runner import _groundedness_composite

        block = _groundedness_composite({"fabricated_specifics_rate": 0.0, "flagged": 0})
        assert block["score"] == 5.0

    def test_enrich_adds_l1_l2_in_place(self):
        from evals.runner import _enrich_groundedness, _groundedness_composite

        block = _groundedness_composite({"fabricated_specifics_rate": 0.0, "flagged": 0})
        _enrich_groundedness(
            block,
            {
                "bullet_count": 10,
                "nli_summary": {"mean_entailment": 0.82, "contradiction_count": 1},
                "minicheck_summary": {"mean_score": 0.74, "low_score_count": 2},
            },
        )
        assert block["layers"] == ["L0", "L1", "L2"]
        assert block["mean_entailment"] == 0.82
        assert block["contradiction_count"] == 1
        assert block["mean_minicheck"] == 0.74
        # unsupported_claim_rate = low_score_count / bullet_count = 2 / 10
        assert block["unsupported_claim_rate"] == 0.2

    def test_enrich_handles_zero_bullets(self):
        from evals.runner import _enrich_groundedness, _groundedness_composite

        block = _groundedness_composite({"fabricated_specifics_rate": 0.0, "flagged": 0})
        _enrich_groundedness(
            block,
            {
                "bullet_count": 0,
                "nli_summary": {"mean_entailment": 0.0, "contradiction_count": 0},
                "minicheck_summary": {"mean_score": 0.0, "low_score_count": 0},
            },
        )
        assert block["unsupported_claim_rate"] == 0.0


class TestRunSuite:
    """The importable core extracted from main(): structured args + an optional
    progress sartor + an EvalRunResult return. main() is now a thin wrapper, and
    the no-flag default path forwards nothing extra (the byte-identical guarantee)."""

    def test_main_delegates_to_run_suite(self, monkeypatch):
        """main() parses flags and forwards them to run_suite, returning its
        exit_code — the thin-wrapper contract."""
        import evals.runner as runner
        from evals.runner import EvalRunResult

        captured: dict = {}

        def fake_run_suite(**kwargs):
            captured.update(kwargs)
            return EvalRunResult(
                exit_code=2,
                out_path=None,
                n_pass=1,
                n_fail=1,
                regressions=[],
                improvements=[],
            )

        monkeypatch.setattr(runner, "run_suite", fake_run_suite)
        rc = runner.main(["--suite", "anchor", "--subset", "smoke"])
        assert rc == 2
        assert captured["suite"] == "anchor"
        assert captured["subset"] == "smoke"
        assert captured["fixture_name"] is None
        assert captured["grounding_signals"] is False

    def test_main_default_path_forwards_no_overrides(self, monkeypatch):
        """The no-flag default path injects nothing — the byte-identical guarantee
        at the wrapper boundary (run_suite's default path is itself unchanged)."""
        import evals.runner as runner
        from evals.runner import EvalRunResult

        captured: dict = {}

        def fake_run_suite(**kwargs):
            captured.update(kwargs)
            return EvalRunResult(0, None, 0, 0, [], [])

        monkeypatch.setattr(runner, "run_suite", fake_run_suite)
        rc = runner.main([])
        assert rc == 0
        assert captured["suite"] == "synthetic"
        assert captured["subset"] == "full"
        assert captured["seed_data"] is None
        assert captured["prompt_overrides_map"] == {}
        assert captured["grounding_signals"] is False

    def _stub_pipeline(self, runner, monkeypatch, tmp_path):
        """Stub every paid call + isolate baseline lookup to tmp_path. The real
        deterministic pipeline (parse/keywords/metrics) still runs on the committed
        synthetic fixtures, so no API calls and no real baseline interference."""
        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        monkeypatch.setattr(runner, "analyze", lambda *a, **k: {"overall_strategy": "ok"})
        monkeypatch.setattr(runner, "clarify", lambda *a, **k: {"questions": [], "reasoning": ""})
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {
                "resume_content": "- Led a project\n- Built a system",
                "cover_letter_content": "Dear team,",
            },
        )
        monkeypatch.setattr(
            runner,
            "_grade",
            lambda *a, **k: {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"},
        )
        monkeypatch.setattr(
            runner,
            "_score_distinctiveness",
            lambda *a, **k: {"score": 4.0, "summary": "ok"},
        )

    def test_run_suite_writes_records_with_stubbed_llm(self, tmp_path, monkeypatch):
        """run_suite writes the same JSONL records and returns a populated
        EvalRunResult. No paid calls (every LLM hop stubbed)."""
        import evals.runner as runner
        from evals.runner import EvalRunResult, run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path)
        result = run_suite(
            suite="synthetic",
            subset="smoke",
            out_dir=tmp_path,
            client=MagicMock(),
        )
        assert isinstance(result, EvalRunResult)
        assert result.out_path is not None and result.out_path.exists()
        assert result.candidate_version is None
        # 3 committed synthetic fixtures, grounding rubric each, all stub-passing.
        assert result.n_pass == 3
        assert result.n_fail == 0
        assert result.exit_code == 0

        lines = [
            json.loads(ln)
            for ln in result.out_path.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        grounding = [r for r in lines if r.get("rubric") == "grounding"]
        assert len(grounding) == 3
        assert all(r["status"] == "ok" and r["score"] == 4.5 for r in grounding)
        # Default (no-override) path stamps the real PROMPT_VERSION, not candidate:<hash>.
        assert all(not str(r["prompt_version"]).startswith("candidate:") for r in grounding)

    def test_run_suite_default_out_dir_follows_patched_results_dir(self, tmp_path, monkeypatch):
        """With no ``out_dir``, ``run_suite`` writes under the module's CURRENT ``RESULTS_DIR``.

        Item 179: the default was bound at def time, so a test (or any caller) that patched
        ``RESULTS_DIR`` was ignored by the diagnostics routes, which pass no ``out_dir``, and 337
        stub runs landed in the developer's real ``evals/results/``.
        """
        import evals.runner as runner
        from evals.runner import run_suite

        results = tmp_path / "patched_results"
        self._stub_pipeline(runner, monkeypatch, tmp_path)
        monkeypatch.setattr(runner, "RESULTS_DIR", results)
        result = run_suite(suite="synthetic", subset="smoke", client=MagicMock())
        assert result.out_path is not None
        assert result.out_path.parent == results

    def test_run_suite_progress_sartor_fires(self, tmp_path, monkeypatch):
        """The optional progress sartor is invoked with (event, payload) at the
        documented milestones; the default (None) path stays a no-op."""
        import evals.runner as runner
        from evals.runner import run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path)
        events: list[str] = []
        run_suite(
            suite="synthetic",
            subset="smoke",
            fixture_name="sre-mid-level",
            out_dir=tmp_path,
            client=MagicMock(),
            progress=lambda ev, payload: events.append(ev),
        )
        for milestone in (
            "fixture_start",
            "analyzing",
            "generating",
            "rubric_done",
            "fixture_done",
        ):
            assert milestone in events, f"missing progress event: {milestone}"

    def test_run_suite_unknown_fixture_raises(self, tmp_path, monkeypatch):
        """An unknown --fixture surfaces as FileNotFoundError for the caller to map
        (main → exit 1; the route → 4xx) rather than a half-written run."""
        import evals.runner as runner
        from evals.runner import run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path)
        with pytest.raises(FileNotFoundError):
            run_suite(fixture_name="does-not-exist", out_dir=tmp_path, client=MagicMock())


class TestRunSuiteCancel:
    """feat/diagnostics-run-cancel: cancel_check is polled before each remaining
    paid call. These are new-feature tests (fail before this branch, pass after)
    — there's no pre-existing bug to falsify, the gap itself is the absence of
    any cancellation mechanism."""

    def _stub_pipeline(self, runner, monkeypatch, tmp_path):
        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        monkeypatch.setattr(runner, "analyze", lambda *a, **k: {"overall_strategy": "ok"})
        monkeypatch.setattr(runner, "clarify", lambda *a, **k: {"questions": [], "reasoning": ""})
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {
                "resume_content": "- Led a project\n- Built a system",
                "cover_letter_content": "Dear team,",
            },
        )
        monkeypatch.setattr(
            runner,
            "_grade",
            lambda *a, **k: {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"},
        )
        monkeypatch.setattr(
            runner,
            "_score_distinctiveness",
            lambda *a, **k: {"score": 4.0, "summary": "ok"},
        )

    def test_cancel_before_first_fixture_runs_nothing(self, tmp_path, monkeypatch):
        """cancel_check already True at the top-of-loop checkpoint: no paid call
        happens at all, and the zero-records guard doesn't raise for an
        intentional cancellation (only for the RH-2 silent-failure case)."""
        import evals.runner as runner
        from evals.runner import run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path)
        analyze_calls: list[int] = []
        monkeypatch.setattr(
            runner, "analyze", lambda *a, **k: analyze_calls.append(1) or {"overall_strategy": "ok"}
        )

        result = run_suite(
            suite="synthetic",
            subset="smoke",
            out_dir=tmp_path,
            client=MagicMock(),
            cancel_check=lambda: True,
        )

        assert analyze_calls == []
        assert result.cancelled is True
        assert result.n_pass == 0
        assert result.n_fail == 0
        # Guard deletes the empty file but does not raise when cancelled.
        assert result.out_path is not None
        assert not result.out_path.exists()

    def test_cancel_after_generate_skips_distinctiveness_and_grading(self, tmp_path, monkeypatch):
        """A cancellation observed between generate and the distinctiveness
        judge stops before that (and every later) paid call for the fixture,
        and writes no record for it."""
        import evals.runner as runner
        from evals.runner import run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path)
        generate_calls: list[int] = []
        distinctiveness_calls: list[int] = []
        grade_calls: list[int] = []
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: (
                generate_calls.append(1)
                or {"resume_content": "- Led a project", "cover_letter_content": "Dear team,"}
            ),
        )
        monkeypatch.setattr(
            runner,
            "_score_distinctiveness",
            lambda *a, **k: distinctiveness_calls.append(1) or {"score": 4.0, "summary": "ok"},
        )
        monkeypatch.setattr(
            runner,
            "_grade",
            lambda *a, **k: (
                grade_calls.append(1)
                or {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"}
            ),
        )

        result = run_suite(
            suite="synthetic",
            subset="smoke",
            fixture_name="sre-mid-level",
            out_dir=tmp_path,
            client=MagicMock(),
            cancel_check=lambda: bool(generate_calls),
        )

        assert len(generate_calls) == 1
        assert distinctiveness_calls == []
        assert grade_calls == []
        assert result.cancelled is True
        assert result.n_pass == 0
        assert result.n_fail == 0
        assert result.out_path is not None
        assert not result.out_path.exists()

    def test_cancel_between_fixtures_keeps_already_written_records(self, tmp_path, monkeypatch):
        """A cancellation observed at the top of the next fixture's loop
        iteration leaves the already-completed fixture's records on disk —
        nothing already billed and graded is discarded."""
        import evals.runner as runner
        from evals.runner import run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path)
        grade_calls: list[int] = []
        monkeypatch.setattr(
            runner,
            "_grade",
            lambda *a, **k: (
                grade_calls.append(1)
                or {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"}
            ),
        )

        result = run_suite(
            suite="synthetic",
            subset="smoke",
            out_dir=tmp_path,
            client=MagicMock(),
            cancel_check=lambda: bool(grade_calls),
        )

        # 3 committed synthetic fixtures under smoke; only the first completes.
        assert len(grade_calls) == 1
        assert result.cancelled is True
        assert result.n_pass == 1
        assert result.n_fail == 0
        assert result.out_path is not None and result.out_path.exists()
        lines = [
            json.loads(ln)
            for ln in result.out_path.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        grounding = [r for r in lines if r.get("rubric") == "grounding"]
        assert len(grounding) == 1


class TestGroundingSignalsDegrade:
    """Fix (2026-07-08): a grounding-scorer exception must degrade the fixture
    to un-scored and continue the run, never abort it — run_suite now honors
    the same contract as evals/bootstrap.py's build_bootstrap_document (EV-2,
    "grounding failure degrades to un-scored, never discards paid work").
    Before this fix, run_grounding_signals(...) sat outside the per-fixture
    try/except, so a scorer exception (e.g. transformers' offload_folder
    error on a low-RAM host) aborted the ENTIRE run via the worker-thread
    handler in blueprints/diagnostics.py — this exact scenario had zero
    coverage across the existing suite.
    """

    def _stub_pipeline(self, runner, monkeypatch, tmp_path):
        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        monkeypatch.setattr(runner, "analyze", lambda *a, **k: {"overall_strategy": "ok"})
        monkeypatch.setattr(runner, "clarify", lambda *a, **k: {"questions": [], "reasoning": ""})
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {
                "resume_content": "- Led a project\n- Built a system",
                "cover_letter_content": "Dear team,",
            },
        )
        monkeypatch.setattr(
            runner,
            "_grade",
            lambda *a, **k: {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"},
        )
        monkeypatch.setattr(
            runner,
            "_score_distinctiveness",
            lambda *a, **k: {"score": 4.0, "summary": "ok"},
        )

    def test_scorer_exception_degrades_to_unscored_and_continues(self, tmp_path, monkeypatch):
        import evals.grounding_signals as grounding_signals_module
        import evals.runner as runner
        from evals.runner import run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path)

        def _raise(*_a, **_k):
            raise RuntimeError(
                "The current device_map had weights offloaded to the disk. "
                "Please provide an offload_folder for them."
            )

        monkeypatch.setattr(grounding_signals_module, "run_grounding_signals", _raise)

        events: list[tuple[str, dict]] = []
        result = run_suite(
            suite="synthetic",
            subset="smoke",
            out_dir=tmp_path,
            client=MagicMock(),
            grounding_signals=True,
            progress=lambda ev, payload: events.append((ev, payload)),
        )

        # The run completes to the end — paid analyze/clarify/generate/judge
        # work is never discarded because the scorer blew up.
        assert result.n_pass == 3
        assert result.n_fail == 0
        assert result.exit_code == 0

        lines = [
            json.loads(ln)
            for ln in result.out_path.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        grounding = [r for r in lines if r.get("rubric") == "grounding"]
        assert len(grounding) == 3
        # Records are written un-scored on the grounding_signals axis; the
        # judge-graded score/status are completely untouched by the failure.
        assert all(r["status"] == "ok" and r["score"] == 4.5 for r in grounding)
        assert all(r["grounding_signals"] is None for r in grounding)

        # A "warning" progress event fired per fixture instead of the run
        # raising out of run_suite (which would abort the worker thread in
        # blueprints/diagnostics.py's /api/eval/run route).
        warnings = [p for ev, p in events if ev == "warning"]
        assert len(warnings) == 3
        assert all("Grounding signals failed" in w.get("message", "") for w in warnings)

    def test_scorer_success_path_unaffected(self, tmp_path, monkeypatch):
        """Sanity companion: when the scorer succeeds, grounding_signals_data
        still lands on every record and no warning fires (the try/except/else
        split didn't disturb the happy path)."""
        import evals.grounding_signals as grounding_signals_module
        import evals.runner as runner
        from evals.runner import run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path)

        fake_signals = {
            "bullet_count": 2,
            "nli": [],
            "nli_summary": {"mean_entailment": 0.9, "contradiction_count": 0},
            "minicheck": [],
            "minicheck_summary": {"mean_score": 0.85, "low_score_count": 0},
        }
        monkeypatch.setattr(
            grounding_signals_module, "run_grounding_signals", lambda *a, **k: fake_signals
        )

        events: list[str] = []
        result = run_suite(
            suite="synthetic",
            subset="smoke",
            out_dir=tmp_path,
            client=MagicMock(),
            grounding_signals=True,
            progress=lambda ev, payload: events.append(ev),
        )
        assert result.n_fail == 0
        assert "warning" not in events

        lines = [
            json.loads(ln)
            for ln in result.out_path.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        grounding = [r for r in lines if r.get("rubric") == "grounding"]
        assert all(r["grounding_signals"] == fake_signals for r in grounding)


class TestAssembleMode:
    """F-11 (2026-07 UX review) — ``--mode assemble`` drives the SAME Compose ->
    freeze -> assemble path corpus-mode ``/api/generate`` uses (instead of the LLM
    ``generate()`` fallback), so the harness scores the deterministically ASSEMBLED
    résumé body users actually download, not an LLM-authored stand-in."""

    def test_requires_seed(self):
        """mode='assemble' without seed_data is a config error, raised before any
        paid call — mirrors the unknown-prompt-override-name ValueError contract."""
        from evals.runner import run_suite

        with pytest.raises(ValueError, match="requires --seed"):
            run_suite(mode="assemble", seed_data=None, client=MagicMock())

    def test_unknown_mode_rejected(self):
        from evals.runner import run_suite

        with pytest.raises(ValueError, match="Unknown mode"):
            run_suite(mode="bogus", client=MagicMock())

    def _seed_corpus(self, db_session):
        """Insert one real candidate (experience + official title + 2 active
        bullets + 1 active SummaryItem), then export it to a seed dict via the
        SAME exporter --seed corpus-backed runs consume. Returns (seed_data,
        experience_id, bullet1_id, bullet2_id, summary_item_id)."""
        from db.models import Bullet, Candidate, Experience, ExperienceTitle, SummaryItem
        from scripts.export_corpus_seed import export_seed

        c = Candidate(
            username="casey_assemble",
            name="Casey Rivera",
            email="casey@example.com",
            profile_text="Fallback text — must not win; a SummaryItem exists.",
        )
        db_session.add(c)
        db_session.flush()

        e = Experience(
            candidate_id=c.id,
            company="Polaris",
            location="Remote",
            start_date="2022-09",
            end_date=None,
            display_order=0,
            summary="Backend.",
        )
        db_session.add(e)
        db_session.flush()

        db_session.add(
            ExperienceTitle(
                experience_id=e.id,
                title="Senior SRE",
                is_official=1,
                truthful_enough_to_use=1,
                is_pending_review=0,
                source="official",
            )
        )
        b1 = Bullet(
            experience_id=e.id,
            text="Cut p99 latency 40% by redesigning the caching tier.",
            display_order=0,
            is_active=1,
            is_pending_review=0,
            source="primary:r.md",
            pattern_kind=None,
            has_outcome=1,
        )
        b2 = Bullet(
            experience_id=e.id,
            text="Ran incident response for the Kafka pipeline fleet.",
            display_order=1,
            is_active=1,
            is_pending_review=0,
            source="primary:r.md",
            pattern_kind=None,
            has_outcome=0,
        )
        db_session.add_all([b1, b2])
        s1 = SummaryItem(
            candidate_id=c.id,
            text="Platform SRE who ships reliability wins under real production load.",
            display_order=0,
            is_active=1,
        )
        db_session.add(s1)
        db_session.flush()
        db_session.commit()

        seed = export_seed(db_session, candidate_username="casey_assemble")
        return seed, e.id, b1.id, b2.id, s1.id

    def test_assemble_mode_scores_the_deterministic_frozen_composition(
        self, db_session, tmp_path, monkeypatch
    ):
        """The résumé text graded in assemble mode is BYTE-IDENTICAL to
        freeze_approved_composition(...) -> json_resume_to_markdown(...) — the exact
        product resolver + serializer — not an LLM-authored string. analyzer.generate()
        is never called (patched to raise); the cover letter stays a real LLM call
        (Sonnet parity with the legacy generate() default); the record carries
        eval_mode="assemble" and is exempt from baseline-regression comparison."""
        import evals.runner as runner
        from corpus_to_json_resume import freeze_approved_composition
        from evals.runner import run_suite
        from evals.seed_import import seeded_session
        from json_resume import json_resume_to_markdown

        seed_data, exp_id, b1_id, b2_id, summary_id = self._seed_corpus(db_session)

        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        monkeypatch.setattr(runner, "analyze", lambda *a, **k: {"overall_strategy": "ok"})
        monkeypatch.setattr(runner, "clarify", lambda *a, **k: {"questions": [], "reasoning": ""})

        def _generate_must_not_be_called(*a, **k):
            raise AssertionError("analyzer.generate() must not run in mode='assemble'")

        monkeypatch.setattr(runner, "generate", _generate_must_not_be_called)
        monkeypatch.setattr(
            runner,
            "recommend_bullets",
            lambda *a, **k: {
                "recommendations": [
                    {"experience_id": exp_id, "bullet_ids": [b1_id, b2_id], "rationale": "fit"}
                ]
            },
        )
        monkeypatch.setattr(
            runner,
            "recommend_summaries",
            lambda *a, **k: {
                "recommendation": {"summary_item_id": summary_id, "rationale": "fit"},
                "alternates": [],
            },
        )

        cover_letter_calls = {"n": 0}

        def _fake_cover_letter(client, ctx, analysis, resume_content, username="", run_id=""):
            cover_letter_calls["n"] += 1
            return {"cover_letter_content": "Dear hiring manager, ..."}

        import blueprints.generation as bgen

        monkeypatch.setattr(bgen, "generate_cover_letter_against_resume", _fake_cover_letter)

        captured_payloads: list[dict] = []

        def _capture_grade(client, rubric_path, payload, **k):
            captured_payloads.append(payload)
            return {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"}

        monkeypatch.setattr(runner, "_grade", _capture_grade)
        monkeypatch.setattr(
            runner, "_score_distinctiveness", lambda *a, **k: {"score": 4.0, "summary": "ok"}
        )

        result = run_suite(
            suite="synthetic",
            subset="smoke",
            fixture_name="sre-mid-level",
            seed_data=seed_data,
            mode="assemble",
            out_dir=tmp_path,
            client=MagicMock(),
        )
        assert result.exit_code == 0
        assert result.n_fail == 0
        assert cover_letter_calls["n"] == 1  # cover letter stays a real LLM call
        assert len(captured_payloads) == 1  # exactly one grounding-rubric grade call
        graded_resume = captured_payloads[0]["generated_resume"]

        # Independently re-derive the expected text via the SAME product resolver +
        # serializer, against a FRESH import of the identical seed — proves the
        # assembled artifact IS freeze_approved_composition's output, not a
        # generate()-shaped stand-in.
        with seeded_session(seed_data) as (session2, username2):
            from db.models import Candidate

            candidate2 = session2.query(Candidate).filter_by(username=username2).first()
            expected_doc = freeze_approved_composition(
                session2,
                candidate2.id,
                application_id=999,
                context_data={
                    "llm_recommendations": {
                        str(exp_id): {"bullet_ids": [b1_id, b2_id], "rationale": "fit"}
                    },
                    "llm_summary_recommendation": {
                        "recommendation": {"summary_item_id": summary_id, "rationale": "fit"},
                        "alternates": [],
                    },
                },
            )
        expected_md = json_resume_to_markdown(expected_doc)
        assert graded_resume == expected_md
        assert "Cut p99 latency 40%" in graded_resume

        lines = [
            json.loads(ln)
            for ln in result.out_path.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        grounding = [r for r in lines if r.get("rubric") == "grounding"]
        assert len(grounding) == 1
        assert grounding[0]["eval_mode"] == "assemble"
        # F-11: assemble-mode scores are never compared against the generate-mode
        # baseline_v1.json population.
        assert grounding[0]["baseline_comparison"] is None

    def test_generate_mode_default_never_touches_assemble_helpers(self, tmp_path, monkeypatch):
        """mode='generate' (the default) is the byte-identical historical path: it
        never calls recommend_bullets / recommend_summaries / freeze_approved_composition
        — patched here to raise, proving the default path never reaches them — and
        every record carries eval_mode="generate"."""
        import evals.runner as runner
        from evals.runner import run_suite

        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        monkeypatch.setattr(runner, "analyze", lambda *a, **k: {"overall_strategy": "ok"})
        monkeypatch.setattr(runner, "clarify", lambda *a, **k: {"questions": [], "reasoning": ""})
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {
                "resume_content": "- Led a project\n- Built a system",
                "cover_letter_content": "Dear team,",
            },
        )
        monkeypatch.setattr(
            runner,
            "_grade",
            lambda *a, **k: {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"},
        )
        monkeypatch.setattr(
            runner, "_score_distinctiveness", lambda *a, **k: {"score": 4.0, "summary": "ok"}
        )

        def _must_not_be_called(*a, **k):
            raise AssertionError("mode='generate' must not touch the assemble-mode helpers")

        monkeypatch.setattr(runner, "recommend_bullets", _must_not_be_called)
        monkeypatch.setattr(runner, "recommend_summaries", _must_not_be_called)
        monkeypatch.setattr(runner, "freeze_approved_composition", _must_not_be_called)

        result = run_suite(suite="synthetic", subset="smoke", out_dir=tmp_path, client=MagicMock())
        assert result.exit_code == 0
        lines = [
            json.loads(ln)
            for ln in result.out_path.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        grounding = [r for r in lines if r.get("rubric") == "grounding"]
        assert len(grounding) == 3
        assert all(r["eval_mode"] == "generate" for r in grounding)


class TestEvalGateGuard:
    """PX-13 — guard the eval-smoke gate's exit-2 failure path so it can't silently rot.

    The gate is a real machine gate: ``run_suite`` returns process exit-code 2 on
    EITHER a sub-``PASS_THRESHOLD`` rubric fail OR a regression past
    ``REGRESSION_DELTA`` vs the committed baseline
    (``evals/runner.py``: ``exit_code = 0 if (n_fail == 0 and not regressions) else 2``).
    These two LLM-free meta-tests pin BOTH exit-2 contributors, so a future change that
    quietly softens the gate (e.g. dropping ``not regressions``, or loosening the
    threshold) fails here in the default ``pytest`` run. See the
    "Do-not-regress (machine-enforced)" note in ``evals/README.md``.
    """

    def _stub_pipeline(self, runner, monkeypatch, tmp_path, grade_score):
        """Mirror of ``TestRunSuite._stub_pipeline`` with the judge score as a
        parameter, so each arm can drive a specific (fixture × grounding) result.
        Every paid call is stubbed; the real deterministic pipeline still runs on the
        committed synthetic fixtures; the baseline lookup is isolated to ``tmp_path``."""
        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        monkeypatch.setattr(runner, "analyze", lambda *a, **k: {"overall_strategy": "ok"})
        monkeypatch.setattr(runner, "clarify", lambda *a, **k: {"questions": [], "reasoning": ""})
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {
                "resume_content": "- Led a project\n- Built a system",
                "cover_letter_content": "Dear team,",
            },
        )
        monkeypatch.setattr(
            runner,
            "_grade",
            lambda *a, **k: {
                "score": grade_score,
                "reasons": [],
                "failed_rules": [],
                "status": "ok",
            },
        )
        monkeypatch.setattr(
            runner,
            "_score_distinctiveness",
            lambda *a, **k: {"score": 4.0, "summary": "ok"},
        )

    def test_subthreshold_score_forces_exit_2(self, tmp_path, monkeypatch):
        """Threshold arm: a grounding score below ``PASS_THRESHOLD`` (4.0) fails the
        gate with exit-code 2 via ``n_fail`` — no baseline involved."""
        import evals.runner as runner
        from evals.runner import run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path, grade_score=3.5)
        result = run_suite(
            suite="synthetic",
            subset="smoke",
            out_dir=tmp_path,
            client=MagicMock(),
        )
        # 3 committed synthetic fixtures × grounding, all below threshold.
        assert result.n_fail == 3
        assert result.n_pass == 0
        assert result.regressions == []  # no baseline seeded → nothing to regress against
        assert result.exit_code == 2

    def test_regression_past_delta_forces_exit_2(self, tmp_path, monkeypatch):
        """Regression arm: a grounding score that PASSES the absolute threshold
        (4.2 >= 4.0, so ``n_fail == 0``) but drops past ``REGRESSION_DELTA`` (0.5)
        below the committed baseline mean (4.8) STILL fails the gate with exit-code 2,
        via ``regressions``. This is the exact "grounding drop near/past 0.5 vs the
        committed baseline" the PX-13 prescription names."""
        import evals.runner as runner
        from evals.runner import run_suite

        baseline = {
            "schema_version": 3,
            "baseline_id": "px13-meta-test",
            "prompt_version": "px13-test",
            "fixtures": {
                name: {"grounding": {"mean": 4.8, "stdev": 0.0, "n": 5, "min": 4.8, "max": 4.8}}
                for name in ("data-scientist-junior", "pm-senior", "sre-mid-level")
            },
        }
        (tmp_path / "baseline_v1.json").write_text(json.dumps(baseline), encoding="utf-8")

        self._stub_pipeline(runner, monkeypatch, tmp_path, grade_score=4.2)
        result = run_suite(
            suite="synthetic",
            subset="smoke",
            out_dir=tmp_path,
            client=MagicMock(),
        )
        # 4.2 >= PASS_THRESHOLD → zero threshold fails; 4.8 - 4.2 = 0.6 > REGRESSION_DELTA.
        assert result.n_fail == 0
        assert len(result.regressions) == 3
        assert result.exit_code == 2


class TestGroundingSignalsAnnotationPersistence:
    """RH-1 (2026-07 e2e-run-health-review): grounding signals computed during a
    ``--suite real`` eval run land in every JSONL result record but, before this
    fix, never made it back to the fixture's ``annotations.json`` — the
    ground-truth file the Annotate tab edits (the SAME
    ``evals/fixtures/real/<slug>/`` directory ``--suite real --fixture <slug>``
    reads ``jd.txt``/``expected.json`` from — ``evals/fixtures/real`` ==
    ``blueprints.diagnostics``'s ``ANNOTATION_ROOT``).

    Drives the REAL ``run_suite`` (every LLM hop + the grounding scorer
    STUBBED — the DeBERTa/MiniCheck ``[eval-grounding]`` extras are heavy
    CPU-bound models not assumed installed in a dev worktree) against a SCRATCH
    fixture this test creates under a monkeypatched ``FIXTURES_DIR`` — never the
    owner's e2e clone or ``evals/fixtures/real/robert-bootstrap/``.
    """

    _BULLET_TEXT = "Cut p99 latency 40% by redesigning the caching tier."

    def _write_scratch_fixture(self, tmp_path: Path, slug: str) -> Path:
        fdir = tmp_path / "real" / slug
        fdir.mkdir(parents=True)
        (fdir / "jd.txt").write_text("Senior SRE role.", encoding="utf-8")
        (fdir / "expected.json").write_text(
            json.dumps(
                {
                    "candidate_name": "Casey Rivera",
                    "must_keywords": [],
                    "forbidden_inventions": [],
                    "min_grounding_score": 4.0,
                    "min_keyword_coverage_score": 4.0,
                    "min_ats_format_score": 4.0,
                    "min_tone_score": 3.0,
                    "min_clarification_quality_score": 4.0,
                    "notes": "scratch fixture (RH-1 test)",
                }
            ),
            encoding="utf-8",
        )
        return fdir

    def _annotations_doc(self) -> dict:
        return {
            "annotation_schema_version": 1,
            "bootstrap_source": "scratch",
            "candidate_username": "casey_rh1",
            "prompt_version": "2026-07-06.3",
            "bullets": [
                {
                    "cluster_index": 0,
                    "representative": self._BULLET_TEXT,
                    "jd_files": ["jd.txt"],
                    "size": 1,
                    "nli_entailment_score": None,
                    "nli_contradiction_flag": None,
                    "minicheck_grounding_score": None,
                    "verdict": "keep",
                    "failed_rules": [],
                    "note": "human note — must survive the patch",
                    "should_omit": False,
                    "honest_rewrite": None,
                    "forbidden_pattern": None,
                }
            ],
            "skills": [],
            "clarification_ratings": [],
            "min_scores": {},
            "notes": "",
        }

    def _stub_pipeline(self, runner, monkeypatch, resume_content):
        monkeypatch.setattr(runner, "analyze", lambda *a, **k: {"overall_strategy": "ok"})
        monkeypatch.setattr(runner, "clarify", lambda *a, **k: {"questions": [], "reasoning": ""})
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {
                "resume_content": resume_content,
                "cover_letter_content": "Dear team,",
            },
        )
        monkeypatch.setattr(
            runner,
            "_grade",
            lambda *a, **k: {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"},
        )
        monkeypatch.setattr(
            runner, "_score_distinctiveness", lambda *a, **k: {"score": 4.0, "summary": "ok"}
        )

    def test_persists_grounding_scores_by_bullet_text(self, db_session, tmp_path, monkeypatch):
        import evals.grounding_signals as grounding_signals_module
        import evals.runner as runner
        from db.models import Candidate
        from evals.runner import run_suite
        from scripts.export_corpus_seed import export_seed

        db_session.add(Candidate(username="casey_rh1", name="Casey Rivera"))
        db_session.commit()
        seed_data = export_seed(db_session, candidate_username="casey_rh1")

        slug = "scratch-rh1"
        self._write_scratch_fixture(tmp_path, slug)
        ann_path = tmp_path / "real" / slug / "annotations.json"
        ann_path.write_text(json.dumps(self._annotations_doc()), encoding="utf-8")

        monkeypatch.setattr(runner, "FIXTURES_DIR", tmp_path)
        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        self._stub_pipeline(
            runner,
            monkeypatch,
            f"- {self._BULLET_TEXT}\n- An unrelated, unmatched bullet.\n",
        )

        def _fake_scorer(resume_md, source_texts):
            """STUBBED scorer — proves the persistence SEAM, not the DeBERTa/
            MiniCheck models themselves (covered separately, gated on the
            [eval-grounding] extras, by tests/test_grounding_signals.py)."""
            bullets = [
                ln[2:].strip() for ln in resume_md.splitlines() if ln.strip().startswith("- ")
            ]
            return {
                "bullet_count": len(bullets),
                "nli": [
                    {"bullet": b, "nli_entailment_score": 0.93, "nli_contradiction_flag": False}
                    for b in bullets
                ],
                "nli_summary": {"mean_entailment": 0.93, "contradiction_count": 0},
                "minicheck": [{"bullet": b, "minicheck_grounding_score": 0.81} for b in bullets],
                "minicheck_summary": {"mean_score": 0.81, "low_score_count": 0},
            }

        monkeypatch.setattr(grounding_signals_module, "run_grounding_signals", _fake_scorer)

        result = run_suite(
            suite="real",
            subset="smoke",
            fixture_name=slug,
            seed_data=seed_data,
            grounding_signals=True,
            out_dir=tmp_path,
            client=MagicMock(),
        )
        assert result.n_fail == 0
        assert result.out_path is not None and result.out_path.exists()

        # The eval RESULT record carries the grounding signals (already worked
        # before this fix)...
        lines = [
            json.loads(ln)
            for ln in result.out_path.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        assert lines[0]["grounding_signals"]["bullet_count"] == 2

        # ...and now so does the fixture's annotations.json (the RH-1 fix): the
        # matching bullet is patched by TEXT, the human verdict/note untouched,
        # and no spurious new item was invented for the unmatched 2nd bullet.
        patched = json.loads(ann_path.read_text(encoding="utf-8"))
        assert len(patched["bullets"]) == 1
        item = patched["bullets"][0]
        assert item["nli_entailment_score"] == 0.93
        assert item["minicheck_grounding_score"] == 0.81
        assert item["verdict"] == "keep"
        assert item["note"] == "human note — must survive the patch"

    def test_no_annotations_json_is_a_silent_noop(self, db_session, tmp_path, monkeypatch):
        """When the fixture has no annotations.json (most --suite real fixtures,
        e.g. a freshly-collated one before any grounding run), the RH-1 hook must
        not create one or raise — it only patches an EXISTING file."""
        import evals.grounding_signals as grounding_signals_module
        import evals.runner as runner
        from db.models import Candidate
        from evals.runner import run_suite
        from scripts.export_corpus_seed import export_seed

        db_session.add(Candidate(username="casey_rh1b", name="Casey Rivera"))
        db_session.commit()
        seed_data = export_seed(db_session, candidate_username="casey_rh1b")

        slug = "scratch-rh1b"
        self._write_scratch_fixture(tmp_path, slug)
        # Deliberately NO annotations.json written.

        monkeypatch.setattr(runner, "FIXTURES_DIR", tmp_path)
        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        self._stub_pipeline(runner, monkeypatch, f"- {self._BULLET_TEXT}\n")
        monkeypatch.setattr(
            grounding_signals_module,
            "run_grounding_signals",
            lambda resume_md, source_texts: {
                "bullet_count": 1,
                "nli": [
                    {
                        "bullet": self._BULLET_TEXT,
                        "nli_entailment_score": 0.9,
                        "nli_contradiction_flag": False,
                    }
                ],
                "nli_summary": {"mean_entailment": 0.9, "contradiction_count": 0},
                "minicheck": [{"bullet": self._BULLET_TEXT, "minicheck_grounding_score": 0.8}],
                "minicheck_summary": {"mean_score": 0.8, "low_score_count": 0},
            },
        )

        result = run_suite(
            suite="real",
            subset="smoke",
            fixture_name=slug,
            seed_data=seed_data,
            grounding_signals=True,
            out_dir=tmp_path,
            client=MagicMock(),
        )
        assert result.n_fail == 0
        assert not (tmp_path / "real" / slug / "annotations.json").exists()


class TestZeroResultGuard:
    """RH-2 (2026-07 e2e-run-health-review): a run whose fixture loop writes ZERO
    result records must fail loudly + clean up any empty file, not report success
    against a silent 0-byte results file — the ``20260709_014042Z.jsonl`` finding."""

    def test_all_fixtures_failing_to_load_raises_and_cleans_up(self, tmp_path, monkeypatch):
        import evals.runner as runner
        from evals.runner import run_suite

        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        monkeypatch.setattr(runner, "FIXTURES_DIR", tmp_path)

        # A "real" fixture directory that exists but has no jd.txt/expected.json —
        # _load_fixture raises for it, caught by the per-fixture try/except
        # (continue), so the loop completes having written NOTHING — exactly the
        # silent-empty-results-file scenario.
        (tmp_path / "real" / "broken-fixture").mkdir(parents=True)

        with pytest.raises(RuntimeError, match="zero result records"):
            run_suite(
                suite="real",
                subset="smoke",
                fixture_name="broken-fixture",
                out_dir=tmp_path,
                client=MagicMock(),
            )

        # No 0-byte (or any) results file left behind under out_dir.
        assert list(tmp_path.glob("*.jsonl")) == []

    def test_main_maps_zero_result_runtimeerror_to_exit_1(self, monkeypatch):
        """main() surfaces the RH-2 guard's RuntimeError as a clean exit 1
        (logged), not an unhandled traceback — mirrors the FileNotFoundError /
        ValueError mapping already in place for run_suite's other failure modes."""
        import evals.runner as runner

        def _raise(**kwargs):
            raise RuntimeError("Eval run wrote zero result records (suite='real')")

        monkeypatch.setattr(runner, "run_suite", _raise)
        rc = runner.main(["--suite", "real", "--fixture", "broken-fixture"])
        assert rc == 1


class TestRealSuiteWithoutAFixture:
    """Item 16: the repo ships no real fixture, on purpose. `--suite real` with none that can run
    said nothing useful: an empty folder passed (exit 0), and a folder holding only a seed failed
    after asking for an API key, with a message that named no missing file."""

    @pytest.fixture
    def real_dir(self, tmp_path, monkeypatch) -> Path:
        import evals.runner as runner

        def _no_client():
            raise AssertionError("a client was asked for")

        monkeypatch.setattr(runner, "FIXTURES_DIR", tmp_path)
        monkeypatch.setattr(runner, "_get_client", _no_client)
        real = tmp_path / "real"
        real.mkdir()
        return real

    @staticmethod
    def _refusal(tmp_path: Path, **kwargs) -> str:
        from evals.runner import run_suite

        with pytest.raises(ValueError) as err:
            run_suite(suite="real", subset="smoke", out_dir=tmp_path / "out", **kwargs)
        assert not (tmp_path / "out").exists()
        return str(err.value)

    def test_an_empty_folder_says_what_a_fixture_needs_and_where_the_guide_is(
        self, real_dir: Path, tmp_path: Path
    ) -> None:
        said = self._refusal(tmp_path)
        for needed in ("jd.txt", "expected.json", "resume.md", "Nothing was spent"):
            assert needed in said
        guide = "docs/dev/real-fixtures.md"
        assert guide in said
        assert (Path(__file__).resolve().parents[1] / guide).is_file()

    def test_a_folder_that_cannot_run_is_named_with_what_it_lacks(
        self, real_dir: Path, tmp_path: Path
    ) -> None:
        (real_dir / "alex").mkdir()
        (real_dir / "alex" / "seed.json").write_text("{}", encoding="utf-8")
        (real_dir / "sam").mkdir()
        (real_dir / "sam" / "jd.txt").write_text("A job.", encoding="utf-8")
        (real_dir / "sam" / "resume.md").write_text("# Sam", encoding="utf-8")
        (real_dir / "sam" / "expected.json").write_text("{not json", encoding="utf-8")
        said = self._refusal(tmp_path)
        assert "alex: no jd.txt, no expected.json, no resume file" in said
        assert "sam: expected.json cannot be read as JSON" in said

    def test_with_a_seed_no_resume_file_is_asked_for(self, real_dir: Path, tmp_path: Path) -> None:
        (real_dir / "alex").mkdir()
        (real_dir / "alex" / "expected.json").write_text("{}", encoding="utf-8")
        said = self._refusal(tmp_path, seed_data={"seed_schema_version": 1})
        assert "alex: no jd.txt" in said
        assert "no resume file" not in said

    def test_the_command_line_ends_with_exit_1_and_the_message(
        self, real_dir: Path, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import evals.runner as runner

        # Another test's migration run may have disabled this logger (alembic's `fileConfig`).
        monkeypatch.setattr(runner.logger, "disabled", False)
        assert runner.main(["--suite", "real"]) == 1
        assert "docs/dev/real-fixtures.md" in caplog.text

    def test_one_usable_fixture_beside_an_unusable_one_still_runs(
        self, real_dir: Path, tmp_path: Path
    ) -> None:
        from evals.runner import run_suite

        (real_dir / "alex").mkdir()
        good = real_dir / "sam"
        good.mkdir()
        (good / "jd.txt").write_text("A job.", encoding="utf-8")
        (good / "resume.md").write_text("# Sam", encoding="utf-8")
        (good / "expected.json").write_text("{}", encoding="utf-8")
        # Past the check: the next thing the run needs is a client.
        with pytest.raises(AssertionError, match="a client was asked for"):
            run_suite(suite="real", subset="smoke", out_dir=tmp_path / "out")


class TestJdLabelOnRecords:
    """F-14: every eval-result record carries jd_label, computed once per
    fixture in _load_fixture and reused — never re-derived per rubric. The
    two judge-INPUT payloads (_iteration_payload, the main grading payload)
    must NEVER carry it — that would change the graded prompt and silently
    invalidate baseline_v1.json (schema_version==3 equality gate).

    The main payload's deliberate, recorded changes are ``as_of`` and, for golden cells only, the
    code-computed ``claims_report`` (item 195, pinned by TestJudgeAsOf and TestClaimsReportInPayload):
    both are on the record and in the TUNING_LOG, so neither is silent."""

    def _stub_pipeline(self, runner, monkeypatch, tmp_path):
        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        monkeypatch.setattr(runner, "analyze", lambda *a, **k: {"overall_strategy": "ok"})
        monkeypatch.setattr(runner, "clarify", lambda *a, **k: {"questions": [], "reasoning": ""})
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {
                "resume_content": "- Led a project\n- Built a system",
                "cover_letter_content": "Dear team,",
            },
        )
        monkeypatch.setattr(
            runner,
            "_grade",
            lambda *a, **k: {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"},
        )
        monkeypatch.setattr(
            runner,
            "_score_distinctiveness",
            lambda *a, **k: {"score": 4.0, "summary": "ok"},
        )

    def _records(self, out_path) -> list[dict]:
        return [
            json.loads(ln) for ln in out_path.read_text(encoding="utf-8").splitlines() if ln.strip()
        ]

    def test_every_record_carries_jd_label(self, tmp_path, monkeypatch):
        """subset="full" over all 3 committed synthetic fixtures. sre-mid-level
        has iteration_scenarios but the generic generate() stub's text doesn't
        contain the scripted edit_target_substring, so this run also exercises
        the scenario_misaligned record (site :740) for free."""
        import evals.runner as runner
        from evals.runner import run_suite
        from hardening import extract_jd_label

        self._stub_pipeline(runner, monkeypatch, tmp_path)
        result = run_suite(suite="synthetic", subset="full", out_dir=tmp_path, client=MagicMock())
        records = self._records(result.out_path)
        assert records  # sanity: the run actually wrote something

        expected_by_fixture = {
            slug: extract_jd_label(
                (Path("evals/fixtures/synthetic") / slug / "jd.txt").read_text(encoding="utf-8")
            )
            for slug in ("data-scientist-junior", "pm-senior", "sre-mid-level")
        }
        for rec in records:
            assert "jd_label" in rec, rec
            assert rec["jd_label"] == expected_by_fixture[rec["fixture"]]
        assert any(r.get("status") == "scenario_misaligned" for r in records)

    def test_pipeline_error_record_carries_jd_label(self, tmp_path, monkeypatch):
        """generate() raising hits the outer pipeline_error record (site :1299)."""
        import evals.runner as runner
        from evals.runner import run_suite
        from hardening import extract_jd_label

        self._stub_pipeline(runner, monkeypatch, tmp_path)

        def boom(*a, **k):
            raise RuntimeError("simulated generate failure")

        monkeypatch.setattr(runner, "generate", boom)
        result = run_suite(
            suite="synthetic",
            subset="smoke",
            fixture_name="sre-mid-level",
            out_dir=tmp_path,
            client=MagicMock(),
        )
        records = self._records(result.out_path)
        assert records
        assert all(r["status"] == "pipeline_error" for r in records)
        jd_text = Path("evals/fixtures/synthetic/sre-mid-level/jd.txt").read_text(encoding="utf-8")
        for rec in records:
            assert rec["jd_label"] == extract_jd_label(jd_text)

    def test_clarify_failure_record_carries_jd_label(self, tmp_path, monkeypatch):
        """clarify() raising is non-fatal; the clarification_quality rubric's
        skip-the-judge record (site :1488) still carries jd_label."""
        import evals.runner as runner
        from evals.runner import run_suite
        from hardening import extract_jd_label

        self._stub_pipeline(runner, monkeypatch, tmp_path)

        def boom(*a, **k):
            raise RuntimeError("simulated clarify failure")

        monkeypatch.setattr(runner, "clarify", boom)
        result = run_suite(
            suite="synthetic",
            subset="full",
            fixture_name="sre-mid-level",
            out_dir=tmp_path,
            client=MagicMock(),
        )
        records = self._records(result.out_path)
        cq = [r for r in records if r["rubric"] == "clarification_quality"]
        assert len(cq) == 1
        assert cq[0]["status"] == "pipeline_error"
        jd_text = Path("evals/fixtures/synthetic/sre-mid-level/jd.txt").read_text(encoding="utf-8")
        assert cq[0]["jd_label"] == extract_jd_label(jd_text)

    def test_jd_label_absent_from_judge_payload(self, tmp_path, monkeypatch):
        """Anti-regression for the highest-risk mistake in this change: jd_label
        must never reach the material sent to the judge, or baseline_v1.json's
        scores silently stop being comparable."""
        import evals.runner as runner
        from evals.runner import run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path)
        captured_payloads: list[dict] = []

        def spying_grade(client, rubric_path, payload, **k):
            captured_payloads.append(payload)
            return {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"}

        monkeypatch.setattr(runner, "_grade", spying_grade)
        run_suite(suite="synthetic", subset="full", out_dir=tmp_path, client=MagicMock())

        assert captured_payloads  # sanity
        for payload in captured_payloads:
            assert "jd_label" not in payload

    def test_fixture_hash_is_bytes_only(self, tmp_path, monkeypatch):
        """jd_label must never enter fixture_hash — it stays a pure function of
        file bytes so existing baseline joins hold."""
        import hashlib

        from evals.runner import _load_fixture

        fixture_dir = Path("evals/fixtures/synthetic/sre-mid-level")
        loaded = _load_fixture(fixture_dir)

        h = hashlib.sha256()
        h.update((fixture_dir / "jd.txt").read_bytes())
        h.update((fixture_dir / "resume.md").read_bytes())
        h.update((fixture_dir / "expected.json").read_bytes())
        assert loaded["hash"] == h.hexdigest()


class TestJudgeAsOf:
    """Item 195: the main grading payload carries ``as_of``, the date the judge counts tenure to.

    A fixture in the ``golden-v1`` suite is given the golden set's own ``ASOF`` (its year counts were
    authored against it, and it is never the clock); every other fixture is given the run's date, read
    once per run from ``runner._clock_today``. Only the main payload gets it: the iteration payload is
    a different judge input. Offline: every LLM hop is stubbed, as in TestJdLabelOnRecords.
    """

    _stub_pipeline = TestJdLabelOnRecords._stub_pipeline
    _records = TestJdLabelOnRecords._records

    def _golden_copy(self, tmp_path) -> Path:
        """A copy of a committed fixture placed where ``_suite_of`` names it ``golden-v1``."""
        import shutil

        dest = tmp_path / "golden-v1" / "fixtures" / "pm-senior"
        shutil.copytree(Path("evals/fixtures/synthetic/pm-senior"), dest)
        return dest

    def _run(self, monkeypatch, tmp_path, dirs, today):
        """Run grounding-only over ``dirs``; return (payloads by fixture, records, clock reads)."""
        import evals.runner as runner
        from evals.runner import run_suite

        self._stub_pipeline(runner, monkeypatch, tmp_path)
        monkeypatch.setattr(runner, "_select_fixtures", lambda *a, **k: list(dirs))
        reads: list[int] = []

        def clock():
            reads.append(1)
            return today

        monkeypatch.setattr(runner, "_clock_today", clock)
        payloads: dict[str, dict] = {}

        def spying_grade(client, rubric_path, payload, **k):
            payloads[payload["fixture"]] = payload
            return {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"}

        monkeypatch.setattr(runner, "_grade", spying_grade)
        result = run_suite(suite="synthetic", subset="smoke", out_dir=tmp_path, client=MagicMock())
        # The grounding record per fixture: the run also writes a derived ``eval_composite`` record for each
        # fixture, which would otherwise overwrite it here.
        records = {
            r["fixture"]: r for r in self._records(result.out_path) if r["rubric"] == "grounding"
        }
        return payloads, records, reads

    def test_golden_fixture_is_given_the_sets_asof_not_the_clock(self, tmp_path, monkeypatch):
        from datetime import date

        import evals.golden_set as gs

        # A sentinel: proves the value is READ from golden_set, not hard-coded to today's ASOF.
        monkeypatch.setattr(gs, "ASOF", "2031-02")
        golden = self._golden_copy(tmp_path)
        payloads, records, _ = self._run(monkeypatch, tmp_path, [golden], date(2026, 11, 3))

        payload = payloads["pm-senior"]
        assert payload["as_of"] == "2031-02"
        # Placed right after "fixture": the position the probe measured (item 195's dossier).
        assert list(payload)[:2] == ["fixture", "as_of"]
        assert records["pm-senior"]["as_of"] == "2031-02"

    def test_other_fixture_is_given_the_run_date(self, tmp_path, monkeypatch):
        from datetime import date

        synthetic = Path("evals/fixtures/synthetic/sre-mid-level")
        payloads, records, _ = self._run(monkeypatch, tmp_path, [synthetic], date(2026, 11, 3))

        assert payloads["sre-mid-level"]["as_of"] == "2026-11-03"
        assert records["sre-mid-level"]["as_of"] == "2026-11-03"

    def test_mixed_run_gives_each_fixture_its_own_date_and_reads_the_clock_once(
        self, tmp_path, monkeypatch
    ):
        from datetime import date

        import evals.golden_set as gs

        monkeypatch.setattr(gs, "ASOF", "2031-02")
        golden = self._golden_copy(tmp_path)
        synthetic = Path("evals/fixtures/synthetic/sre-mid-level")
        payloads, records, reads = self._run(
            monkeypatch, tmp_path, [golden, synthetic], date(2026, 11, 3)
        )

        assert payloads["pm-senior"]["as_of"] == "2031-02"
        assert payloads["sre-mid-level"]["as_of"] == "2026-11-03"
        assert records["pm-senior"]["as_of"] == "2031-02"
        assert records["sre-mid-level"]["as_of"] == "2026-11-03"
        # Once per run: a run that crosses midnight must grade every fixture against one date.
        assert len(reads) == 1

    def test_iteration_payload_is_not_given_as_of(self):
        from typing import Any, cast

        from evals.runner import _iteration_payload

        payload = _iteration_payload(
            {"name": "x", "expected": {}},
            cast("Any", {"resume": {"text": "r"}}),
            {},
            [],
            "",
            "",
            "",
            "",
            {},
            [],
        )
        assert "as_of" not in payload
        assert "claims_report" not in payload

    @pytest.mark.parametrize("rubric", ["grounding", "keyword_coverage"])
    def test_the_rubrics_that_count_years_name_as_of(self, rubric):
        """Coupling: a renamed payload key must fail here, not silently drop the instruction."""
        text = (Path("evals/rubrics") / f"{rubric}.md").read_text(encoding="utf-8")
        inputs = text.split("## Inputs", 1)[1].split("## Scoring", 1)[0]
        assert "`as_of`" in inputs

    @pytest.mark.parametrize("rubric", ["grounding", "keyword_coverage"])
    def test_the_rubrics_point_the_judge_at_the_claims_report(self, rubric):
        """Coupling: the judge is told the report is code's answer, so a renamed key cannot orphan it."""
        text = (Path("evals/rubrics") / f"{rubric}.md").read_text(encoding="utf-8")
        inputs = text.split("## Inputs", 1)[1].split("## Scoring", 1)[0]
        assert "deterministic_analysis.claims_report" in inputs

    @pytest.mark.parametrize("rubric", ["grounding", "keyword_coverage"])
    def test_the_rubrics_no_longer_ask_the_judge_to_match_patterns_by_wording(self, rubric):
        """Test 2 showed the judge ignores 'match literally'; code searches the patterns now."""
        text = (Path("evals/rubrics") / f"{rubric}.md").read_text(encoding="utf-8")
        assert "literally" not in text

    def test_grounding_keeps_the_phrase_golden_set_quotes(self):
        """``evals/golden_set.py`` quotes this phrase in a comment; rewording it orphans that comment."""
        text = Path("evals/rubrics/grounding.md").read_text(encoding="utf-8")
        assert "MUST NOT appear in the generated output" in text

    def test_grounding_says_the_banned_phrase_hits_cover_the_resume_only(self):
        """Item 209: code no longer searches the letter, so the judge must not be told it did."""
        text = Path("evals/rubrics/grounding.md").read_text(encoding="utf-8")
        inputs = text.split("## Inputs", 1)[1].split("## Scoring", 1)[0]
        assert "pattern found in the output" not in inputs
        assert "found in `generated_resume` only" in inputs
        # The letter is the judge's to check, and a gap stated honestly there is not an invention.
        assert "not an invention" in inputs


class TestClaimsReportInPayload:
    """Item 195: a golden fixture's judge payload and record carry the code-computed claims report.

    Computed once per fixture and shared by every rubric. Other suites get no report, so their
    judge input is unchanged (the owner's setting 8). Offline: every LLM hop is stubbed.
    """

    _stub_pipeline = TestJdLabelOnRecords._stub_pipeline
    _records = TestJdLabelOnRecords._records
    _golden_copy = TestJudgeAsOf._golden_copy

    def _run(self, monkeypatch, tmp_path, dirs, *, subset="smoke"):
        """Run over ``dirs``; return (every payload per fixture, grounding record per fixture, report calls)."""
        import evals.runner as runner
        from evals.runner import run_suite
        from hardening import compute_claims_report as real

        self._stub_pipeline(runner, monkeypatch, tmp_path)
        monkeypatch.setattr(runner, "_select_fixtures", lambda *a, **k: list(dirs))
        calls: list[int] = []

        def counting(**kw):
            calls.append(1)
            return real(**kw)

        monkeypatch.setattr(runner, "compute_claims_report", counting)
        payloads: dict[str, list[dict]] = {}

        def spying_grade(client, rubric_path, payload, **k):
            payloads.setdefault(payload["fixture"], []).append(payload)
            return {"score": 4.5, "reasons": [], "failed_rules": [], "status": "ok"}

        monkeypatch.setattr(runner, "_grade", spying_grade)
        result = run_suite(suite="synthetic", subset=subset, out_dir=tmp_path, client=MagicMock())
        records = {
            r["fixture"]: r for r in self._records(result.out_path) if r["rubric"] == "grounding"
        }
        return payloads, records, calls

    def test_a_golden_fixture_gets_the_report_in_payload_and_record(self, tmp_path, monkeypatch):
        golden = self._golden_copy(tmp_path)
        payloads, records, _ = self._run(monkeypatch, tmp_path, [golden])

        report = payloads["pm-senior"][0]["deterministic_analysis"]["claims_report"]
        assert set(report) == {"tenure", "claims", "banned_phrases"}
        # This copy is file-based text, with no corpus-dated roles, so tenure is unavailable.
        assert report["tenure"]["status"] == "unavailable"
        expected = json.loads((golden / "expected.json").read_text(encoding="utf-8"))
        banned = report["banned_phrases"]
        assert banned["checked"] + len(banned["invalid"]) == len(
            expected.get("forbidden_inventions", [])
        )
        assert records["pm-senior"]["claims_report"] == report

    def test_a_golden_cell_in_generate_mode_gets_tenure_from_its_own_data(
        self, tmp_path, monkeypatch
    ):
        """Generate mode shows the judge ``resume.md``, so tenure comes from the cell's ``seed.json``."""
        import shutil

        cell = "medical-assistant-lead--medical-group"
        golden = tmp_path / "golden-v1" / "fixtures" / cell
        shutil.copytree(Path("evals/golden/golden-v1/fixtures") / cell, golden)
        payloads, _, _ = self._run(monkeypatch, tmp_path, [golden])

        tenure = payloads[cell][0]["deterministic_analysis"]["claims_report"]["tenure"]
        assert tenure["status"] == "ok"
        assert tenure["basis"] == "candidate_data"
        assert tenure["total_span_years"] == pytest.approx(13.25)  # 2013-07 to the set's ASOF

    def test_runner_passes_as_of_and_role_dates_to_the_specifics_check(self, tmp_path, monkeypatch):
        """Item 197: `_post_generation_metrics` gets `as_of` and the cell's role dates.

        A golden cell in file mode: its text has no corpus-dated roles, so tenure (13.25 years to
        the set's ASOF) is readable only from the `tenure_experiences` the runner passes, and only
        against the `as_of` it passes. Drop either keyword and the true "13 years" bullet is not
        verified: `years_claims_skipped` falls to 0.
        """
        import shutil

        import analyzer
        import evals.runner as runner
        from evals.runner import run_suite

        cell = "medical-assistant-lead--medical-group"
        golden = tmp_path / "golden-v1" / "fixtures" / cell
        shutil.copytree(Path("evals/golden/golden-v1/fixtures") / cell, golden)
        self._stub_pipeline(runner, monkeypatch, tmp_path)
        monkeypatch.setattr(analyzer, "LOG_PATH", tmp_path / "llm_calls.jsonl")
        monkeypatch.setattr(runner, "LLM_LOG_PATH", tmp_path / "llm_calls.jsonl")
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {
                "resume_content": "- Clinic supervisor with 13 years of medical assisting work",
                "cover_letter_content": "",
            },
        )
        monkeypatch.setattr(runner, "_select_fixtures", lambda *a, **k: [golden])
        result = run_suite(
            suite="synthetic", subset="smoke", out_dir=tmp_path / "out", client=MagicMock()
        )
        (record,) = [r for r in self._records(result.out_path) if r["rubric"] == "grounding"]
        fab = record["deterministic_metrics"]["fabricated_specifics"]
        assert fab["years_claims_skipped"] >= 1
        assert "13" not in fab["flagged_samples"]
        assert fab["flagged"] == 0

    @pytest.mark.parametrize(
        "cell",
        [
            "admin-assistant-mid--freight-company",
            "medical-assistant-lead--medical-group",
            "registered-nurse-lead--childrens-hospital",
            "web-backend-lead--freight-startup",
        ],
    )
    def test_both_modes_compute_the_same_tenure(self, cell):
        """The corpus rendering (assemble) and the cell's ``seed.json`` (generate) must agree."""
        from evals import runner
        from evals.golden_set import ASOF
        from evals.seed_import import load_seed, seeded_session
        from hardening import compute_claims_report

        fdir = runner.GOLDEN_DIR / cell
        seed = load_seed(fdir / "seed.json")
        with seeded_session(seed) as (session, username):
            context, _ = runner._build_context_from_seed(
                session, candidate_username=username, jd_text="x", run_id="t"
            )
        common = {
            "generated_resume": "",
            "generated_cover_letter": "",
            "as_of": ASOF,
            "forbidden_inventions": [],
        }
        assembled = compute_claims_report(source_resume=context["resume"]["text"], **common)
        generated = compute_claims_report(
            source_resume="", experiences=seed["experiences"], **common
        )

        for key in ("status", "total_span_years"):
            assert generated["tenure"][key] == assembled["tenure"][key]
        assert sorted((r["start"], r["end"]) for r in generated["tenure"]["roles"]) == sorted(
            (r["start"], r["end"]) for r in assembled["tenure"]["roles"]
        )

    def test_another_suite_gets_no_report(self, tmp_path, monkeypatch):
        synthetic = Path("evals/fixtures/synthetic/sre-mid-level")
        payloads, records, calls = self._run(monkeypatch, tmp_path, [synthetic])

        assert "claims_report" not in payloads["sre-mid-level"][0]["deterministic_analysis"]
        assert records["sre-mid-level"]["claims_report"] is None
        assert calls == []  # not even computed

    def test_the_report_is_computed_once_per_fixture_not_once_per_rubric(
        self, tmp_path, monkeypatch
    ):
        golden = self._golden_copy(tmp_path)
        payloads, _, calls = self._run(monkeypatch, tmp_path, [golden], subset="full")

        assert len(payloads["pm-senior"]) > 1  # several rubrics were graded
        assert len(calls) == 1


class TestCandidateRuns:
    """Item 137: a run under a model override is a candidate run.

    Its records say which models actually ran (`model_snapshots`) and why (`model_overrides`); the
    regression baseline skips candidate records of BOTH kinds (a prompt override stamps
    `candidate:<hash>`); a bad override is refused before any paid call. Offline: every LLM hop is
    stubbed, as in TestRunSuite.
    """

    CAND = "claude-sonnet-5-5"

    @staticmethod
    def _records(result):
        assert result.out_path is not None
        return [
            json.loads(ln)
            for ln in result.out_path.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]

    def test_baseline_skips_prompt_and_model_candidates(self, tmp_path, monkeypatch):
        from evals.runner import _load_baseline_scores

        results_dir = tmp_path / "results"
        results_dir.mkdir()
        monkeypatch.setattr("evals.runner.RESULTS_DIR", results_dir)
        monkeypatch.setattr("evals.runner.BASELINE_JSON", tmp_path / "none.json")

        def line(score, ts, **extra):
            rec = {"fixture": "a", "rubric": "grounding", "score": score, "timestamp": ts}
            return json.dumps({**rec, **extra}) + "\n"

        (results_dir / "20260501_000000Z.jsonl").write_text(
            line(4.5, "2026-05-01T00:00:00Z", prompt_version="2026-10-17.2"), encoding="utf-8"
        )
        # Both candidate kinds are NEWER than the real record and must still lose.
        (results_dir / "20260507_000000Z.jsonl").write_text(
            line(1.0, "2026-05-07T00:00:00Z", prompt_version="candidate:0123456789ab")
            + line(
                2.0,
                "2026-05-08T00:00:00Z",
                prompt_version="2026-10-17.2",
                model_overrides={"SONNET_MODEL": self.CAND},
            ),
            encoding="utf-8",
        )
        current = results_dir / "20260509_000000Z.jsonl"
        current.write_text("", encoding="utf-8")

        baseline = _load_baseline_scores(current)

        assert baseline[("a", "grounding")]["score"] == 4.5

    def test_default_run_records_are_unchanged(self, tmp_path, monkeypatch):
        import evals.runner as runner

        TestRunSuite()._stub_pipeline(runner, monkeypatch, tmp_path)
        result = runner.run_suite(
            suite="synthetic", subset="smoke", out_dir=tmp_path, client=MagicMock()
        )

        recs = self._records(result)
        assert recs
        for rec in recs:
            assert rec["model_snapshots"] == runner.MODEL_SNAPSHOTS
            assert "model_overrides" not in rec

    def test_model_override_run_stamps_every_record(self, tmp_path, monkeypatch):
        import analyzer
        import evals.runner as runner

        TestRunSuite()._stub_pipeline(runner, monkeypatch, tmp_path)
        result = runner.run_suite(
            suite="synthetic",
            subset="smoke",
            out_dir=tmp_path,
            client=MagicMock(),
            model_overrides_map={"SONNET_MODEL": self.CAND},
        )

        recs = self._records(result)
        assert recs
        for rec in recs:
            assert rec["model_overrides"] == {"SONNET_MODEL": self.CAND}
            assert rec["model_snapshots"]["sonnet"] == self.CAND
            assert rec["model_snapshots"]["haiku"] == analyzer.HAIKU_MODEL  # not overridden
            assert rec["model_snapshots"]["haiku_judge"] == runner.JUDGE_MODEL  # judge fixed
            assert rec["prompt_version"] == analyzer.PROMPT_VERSION  # a model run keeps the label
            assert runner.is_candidate_record(rec)
        assert analyzer.active_model_overrides() == {}  # the context closed with the run

    @pytest.mark.parametrize(
        "bad",
        [
            {"OPUS_MODEL": "claude-sonnet-5-5"},
            {"SONNET_MODEL": "claude-opus-5-5"},  # priced, but no THINKING_POLICY entry on purpose
        ],
    )
    def test_bad_override_is_refused_before_any_client_or_record(self, tmp_path, monkeypatch, bad):
        import evals.runner as runner

        def no_client():
            raise AssertionError("a client was created before the override was validated")

        monkeypatch.setattr(runner, "_get_client", no_client)

        with pytest.raises(ValueError, match="override"):
            runner.run_suite(
                suite="synthetic", subset="smoke", out_dir=tmp_path, model_overrides_map=bad
            )

        assert list(tmp_path.glob("*.jsonl")) == []

    def test_cli_forwards_the_parsed_map(self, monkeypatch):
        import evals.runner as runner
        from evals.runner import EvalRunResult

        captured: dict = {}

        def fake_run_suite(**kwargs):
            captured.update(kwargs)
            return EvalRunResult(0, None, 0, 0, [], [])

        monkeypatch.setattr(runner, "run_suite", fake_run_suite)

        rc = runner.main(
            ["--model-override", f"SONNET_MODEL={self.CAND}", "--model-override", "HAIKU_MODEL=h"]
        )

        assert rc == 0
        assert captured["model_overrides_map"] == {"SONNET_MODEL": self.CAND, "HAIKU_MODEL": "h"}

    def test_cli_default_forwards_an_empty_map(self, monkeypatch):
        import evals.runner as runner
        from evals.runner import EvalRunResult

        captured: dict = {}
        monkeypatch.setattr(
            runner,
            "run_suite",
            lambda **kw: captured.update(kw) or EvalRunResult(0, None, 0, 0, [], []),
        )

        assert runner.main([]) == 0
        assert captured["model_overrides_map"] == {}

    @pytest.mark.parametrize(
        "argv",
        [
            ["--model-override", "SONNET_MODEL"],
            ["--model-override", "=claude-sonnet-5-5"],
            ["--model-override", "SONNET_MODEL="],
            ["--model-override", "SONNET_MODEL=a", "--model-override", "SONNET_MODEL=b"],
        ],
    )
    def test_cli_malformed_override_exits_1_without_running(self, monkeypatch, argv):
        import evals.runner as runner

        def boom(**kwargs):
            raise AssertionError("run_suite must not be reached")

        monkeypatch.setattr(runner, "run_suite", boom)

        assert runner.main(argv) == 1


class TestGeneratedTextSidecars:
    """Item 194 preparation (P4, `feat/eval-keep-generated-text`): a run leaves, under its own
    `out_dir`, the exact text each fixture generated, and the judge's raw reply whenever it failed
    to parse; the records point at those files by paths relative to `out_dir`.

    Every LLM hop is stubbed (no paid call), `LLM_LOG_PATH` is redirected, and each run gets its
    own tmp `out_dir`.
    """

    RESUME = "- Led a project\n- Built a system\n"
    LETTER = "Dear team,\r\nThank you.\n"  # a CR LF pair must survive byte-for-byte
    RAW_REPLY = "I would score this a 4 because the bullets are grounded."

    def _stub(self, runner, monkeypatch, tmp_path, *, resume: str | None = None) -> None:
        monkeypatch.setattr(runner, "LLM_LOG_PATH", tmp_path / "llm_calls.jsonl")
        TestRunSuite()._stub_pipeline(runner, monkeypatch, tmp_path)
        text = self.RESUME if resume is None else resume
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {"resume_content": text, "cover_letter_content": self.LETTER},
        )

    @staticmethod
    def _records(out_path: Path) -> list[dict]:
        return [
            json.loads(ln) for ln in out_path.read_text(encoding="utf-8").splitlines() if ln.strip()
        ]

    @staticmethod
    def _read_exact(out_dir: Path, rel: str) -> bytes:
        """The file's bytes, read in binary: a newline translation fails on every platform."""
        assert isinstance(rel, str) and not Path(rel).is_absolute(), rel
        path = (out_dir / rel).resolve()
        assert path.is_relative_to(out_dir.resolve()), rel
        return path.read_bytes()

    @staticmethod
    def _frozen_datetime() -> type:
        from datetime import UTC, datetime

        class _Frozen(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime(2026, 12, 9, 1, 2, 3, tzinfo=UTC)

        return _Frozen

    def test_generated_text_sits_beside_its_record(self, tmp_path, monkeypatch):
        import evals.runner as runner

        self._stub(runner, monkeypatch, tmp_path)
        out_dir = tmp_path / "run"
        result = runner.run_suite(
            suite="synthetic", subset="smoke", out_dir=out_dir, client=MagicMock()
        )

        recs = self._records(result.out_path)
        assert {r["fixture"] for r in recs} == {
            "data-scientist-junior",
            "pm-senior",
            "sre-mid-level",
        }
        for rec in recs:  # the grounding records and each fixture's eval_composite
            assert rec["sidecar_errors"] == {}
            assert self._read_exact(out_dir, rec["generated_resume_path"]) == self.RESUME.encode()
            assert self._read_exact(out_dir, rec["generated_cover_letter_path"]) == (
                self.LETTER.encode()
            )
            # A successful parse keeps no raw reply.
            assert "judge_raw_reply_path" not in rec
            assert "distinctiveness_raw_reply_path" not in rec
        # One résumé file per fixture: three fixtures, three distinct paths.
        assert len({r["generated_resume_path"] for r in recs}) == 3
        # No raw-reply file, and the run's only results file is its own JSONL.
        assert not list(out_dir.rglob("*.txt"))
        assert [p.name for p in out_dir.glob("*.jsonl")] == [result.out_path.name]

    def test_a_judge_reply_that_fails_to_parse_is_kept(self, tmp_path, monkeypatch):
        """The REAL `_grade` and `_score_distinctiveness` run against a client whose reply is not
        JSON; the iteration phase runs too (its scripted edit lands in the stub résumé)."""
        import evals.runner as runner

        target = "error budget burn by tightening retry semantics in the ingress layer"
        monkeypatch.setattr(runner, "LLM_LOG_PATH", tmp_path / "llm_calls.jsonl")
        monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "baseline_v1.json")
        monkeypatch.setattr(runner, "analyze", lambda *a, **k: {"overall_strategy": "ok"})
        monkeypatch.setattr(runner, "clarify", lambda *a, **k: {"questions": [], "reasoning": ""})
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {"resume_content": f"- Cut {target}\n", "cover_letter_content": "Hi"},
        )
        monkeypatch.setattr(
            runner,
            "clarify_iteration",
            lambda **k: {"questions": [{"id": "q1", "text": "Which SLO?"}], "reasoning": ""},
        )
        msg = MagicMock()
        msg.content = [MagicMock(text=self.RAW_REPLY)]
        client = MagicMock()
        client.messages.create.return_value = msg

        out_dir = tmp_path / "run"
        result = runner.run_suite(
            suite="synthetic",
            subset="full",
            fixture_name="sre-mid-level",
            out_dir=out_dir,
            client=client,
        )

        recs = self._records(result.out_path)
        judged = [r for r in recs if r.get("status") == "judge_error"]
        assert judged, "every judge reply was unparseable, so every graded record is judge_error"
        assert "iteration_quality" in {r["rubric"] for r in judged}
        for rec in judged:
            assert self._read_exact(out_dir, rec["judge_raw_reply_path"]) == self.RAW_REPLY.encode()
            assert rec["sidecar_errors"] == {}
        assert len({r["judge_raw_reply_path"] for r in judged}) == len(judged)
        for rec in recs:
            raw_path = rec["distinctiveness_raw_reply_path"]
            assert self._read_exact(out_dir, raw_path) == self.RAW_REPLY.encode()
            # The raw text never rides inside the record itself.
            distinct = rec.get("deterministic_metrics", {}).get("distinctiveness", {})
            assert "raw" not in distinct

    def test_two_runs_in_one_out_dir_in_one_second_do_not_overwrite(self, tmp_path, monkeypatch):
        import evals.runner as runner

        monkeypatch.setattr(runner, "datetime", self._frozen_datetime())
        out_dir = tmp_path / "run"
        texts = ["- First run\n", "- Second run\n"]
        for text in texts:
            self._stub(runner, monkeypatch, tmp_path, resume=text)
            result = runner.run_suite(
                suite="synthetic",
                subset="smoke",
                fixture_name="pm-senior",
                out_dir=out_dir,
                client=MagicMock(),
            )
        recs = self._records(result.out_path)  # one file: the second run appended to it
        by_trace: dict[str, set[str]] = {}
        for rec in recs:
            by_trace.setdefault(rec["trace_id"], set()).add(rec["generated_resume_path"])
        assert len(by_trace) == 2
        contents = []
        for paths in by_trace.values():
            assert len(paths) == 1
            contents.append(self._read_exact(out_dir, next(iter(paths))))
        assert sorted(contents) == sorted(t.encode() for t in texts)

    def test_a_sidecar_write_failure_keeps_the_record(self, tmp_path, monkeypatch):
        """A FILE where the run's sidecar directory belongs makes every sidecar write fail."""
        import evals.runner as runner

        monkeypatch.setattr(runner, "datetime", self._frozen_datetime())
        self._stub(runner, monkeypatch, tmp_path)
        out_dir = tmp_path / "run"
        out_dir.mkdir()
        (out_dir / "20261209_010203Z.texts").write_text("in the way", encoding="utf-8")

        result = runner.run_suite(
            suite="synthetic", subset="smoke", out_dir=out_dir, client=MagicMock()
        )

        assert result.n_pass == 3 and result.n_fail == 0
        recs = self._records(result.out_path)
        grounding = [r for r in recs if r["rubric"] == "grounding"]
        assert len(grounding) == 3
        assert all(r["score"] == 4.5 and r["status"] == "ok" for r in grounding)
        for rec in recs:
            assert rec["generated_resume_path"] is None
            assert rec["generated_cover_letter_path"] is None
            assert set(rec["sidecar_errors"]) == {"resume", "cover_letter"}
            for err in rec["sidecar_errors"].values():
                assert isinstance(err, str) and 0 < len(err) <= 200

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"model_overrides_map": {"SONNET_MODEL": "claude-sonnet-5-5"}},
            {"prompt_overrides_map": {"SYSTEM_PROMPT": "candidate system prompt"}},
        ],
        ids=["model", "prompt"],
    )
    def test_candidate_runs_keep_text_and_stay_candidates(self, tmp_path, monkeypatch, kwargs):
        import evals.runner as runner
        from hardening import is_candidate_record

        self._stub(runner, monkeypatch, tmp_path)
        out_dir = tmp_path / "run"
        result = runner.run_suite(
            suite="synthetic",
            subset="smoke",
            out_dir=out_dir,
            client=MagicMock(),
            **kwargs,
        )

        recs = self._records(result.out_path)
        assert recs
        for rec in recs:
            assert is_candidate_record(rec)
            assert self._read_exact(out_dir, rec["generated_resume_path"]) == self.RESUME.encode()
        # The regression baseline still skips them, sidecar directory and all.
        monkeypatch.setattr(runner, "RESULTS_DIR", out_dir)
        monkeypatch.setattr(runner, "BASELINE_JSON", out_dir / "baseline_v1.json")
        assert runner._load_baseline_scores(out_dir / "20000101_000000Z.jsonl") == {}

    def test_baseline_loader_ignores_the_new_keys_and_the_sidecar_directory(
        self, tmp_path, monkeypatch
    ):
        """No-change consumer (dossier row 5): the same map with and without the new keys/files."""
        import evals.runner as runner

        results = tmp_path / "results"
        results.mkdir()
        monkeypatch.setattr(runner, "RESULTS_DIR", results)
        monkeypatch.setattr(runner, "BASELINE_JSON", results / "baseline_v1.json")
        old = {
            "fixture": "a",
            "rubric": "grounding",
            "score": 4.0,
            "status": "ok",
            "prompt_version": "v1",
            "timestamp": "2026-12-01T00:00:00+00:00",
        }
        run = results / "20261201_000000Z.jsonl"
        run.write_text(json.dumps(old) + "\n", encoding="utf-8")
        current = results / "20261209_000000Z.jsonl"
        before = runner._load_baseline_scores(current)

        new = dict(
            old,
            generated_resume_path="20261201_000000Z.texts/t/a.resume.md",
            generated_cover_letter_path=None,
            sidecar_errors={"cover_letter": "OSError: disk full"},
            judge_raw_reply_path="20261201_000000Z.texts/t/a.judge.grounding.txt",
        )
        run.write_text(json.dumps(new) + "\n", encoding="utf-8")
        texts = results / "20261201_000000Z.texts" / "t"
        texts.mkdir(parents=True)
        (texts / "a.resume.md").write_text("- x\n", encoding="utf-8")
        (texts / "a.judge.grounding.txt").write_text("not json", encoding="utf-8")
        after = runner._load_baseline_scores(current)

        assert after.keys() == before.keys()
        assert after[("a", "grounding")]["score"] == before[("a", "grounding")]["score"]

    def test_sidecar_stems_are_sanitised_and_unique(self, tmp_path):
        from evals.runner import _RunSidecars

        sidecars = _RunSidecars(tmp_path, "20261209_010203Z.texts/abc")
        names = ("pm-senior", "PM-Senior", "../etc/passwd", "a/b", "", "pm-senior")
        stems = [sidecars.fixture_stem(name) for name in names]
        assert len({s.casefold() for s in stems}) == len(stems)
        for stem in stems:
            assert stem
            assert not stem.startswith(".")
            assert all(ch.isalnum() or ch in "._-" for ch in stem), stem

    # --- fix round 1 ------------------------------------------------------------------------

    def _real_judges(self, runner, monkeypatch, tmp_path, reply: str):
        """Stub the pipeline but let the REAL `_grade` / `_score_distinctiveness` parse ``reply``."""
        self._stub(runner, monkeypatch, tmp_path)
        monkeypatch.setattr(runner, "_grade", _REAL_GRADE)
        monkeypatch.setattr(runner, "_score_distinctiveness", _REAL_DISTINCTIVENESS)
        msg = MagicMock()
        msg.content = [MagicMock(text=reply)]
        client = MagicMock()
        client.messages.create.return_value = msg
        return client

    @pytest.mark.parametrize(
        ("reply", "score", "reasons"),
        [
            # Shapes that raise inside `_grade` today: the outcome must stay exactly this.
            ("```", None, ["list index out of range"]),
            ("[1,2]", None, ["'list' object has no attribute 'get'"]),
            # Not JSON after the fence is stripped: the existing score-0 outcome, unchanged.
            ("```json\nnot json\n```", 0, ["judge response was not valid JSON"]),
        ],
        ids=["bare-fence", "json-list", "fenced-not-json"],
    )
    def test_every_unusable_reply_is_kept_as_received(
        self, tmp_path, monkeypatch, reply, score, reasons
    ):
        import evals.runner as runner

        client = self._real_judges(runner, monkeypatch, tmp_path, reply)
        out_dir = tmp_path / "run"
        result = runner.run_suite(
            suite="synthetic",
            subset="smoke",
            fixture_name="pm-senior",
            out_dir=out_dir,
            client=client,
        )

        (rec,) = [r for r in self._records(result.out_path) if r["rubric"] == "grounding"]
        assert rec["status"] == "judge_error"
        assert rec["score"] == score
        assert rec["reasons"] == reasons
        # The reply as received, before any fence stripping.
        assert self._read_exact(out_dir, rec["judge_raw_reply_path"]) == reply.encode()
        assert self._read_exact(out_dir, rec["distinctiveness_raw_reply_path"]) == reply.encode()

    def test_clarify_skip_record_carries_the_text_keys(self, tmp_path, monkeypatch):
        """The reviewer's item 2: the clarification_quality skip record (clarify failed)."""
        import evals.runner as runner

        self._stub(runner, monkeypatch, tmp_path)

        def boom(*a, **k):
            raise RuntimeError("simulated clarify failure")

        monkeypatch.setattr(runner, "clarify", boom)
        out_dir = tmp_path / "run"
        result = runner.run_suite(
            suite="synthetic",
            subset="full",
            fixture_name="pm-senior",
            out_dir=out_dir,
            client=MagicMock(),
        )

        (rec,) = [
            r for r in self._records(result.out_path) if r["rubric"] == "clarification_quality"
        ]
        assert rec["status"] == "pipeline_error"
        assert self._read_exact(out_dir, rec["generated_resume_path"]) == self.RESUME.encode()
        assert rec["sidecar_errors"] == {}

    def test_a_lone_surrogate_is_escaped_not_lost(self, tmp_path, monkeypatch):
        import evals.runner as runner

        self._stub(runner, monkeypatch, tmp_path, resume="- Led a\ud800 launch\n")
        out_dir = tmp_path / "run"
        result = runner.run_suite(
            suite="synthetic",
            subset="smoke",
            fixture_name="pm-senior",
            out_dir=out_dir,
            client=MagicMock(),
        )

        for rec in self._records(result.out_path):
            body = self._read_exact(out_dir, rec["generated_resume_path"])
            assert body == b"- Led a\\ud800 launch\n"
            assert "escaped" in rec["sidecar_errors"]["resume"]
        assert not [p for p in out_dir.rglob("*") if p.is_file() and p.stat().st_size == 0]

    @pytest.mark.parametrize("letter", [None, ""], ids=["none", "empty"])
    def test_missing_or_empty_text_writes_no_file(self, tmp_path, monkeypatch, letter):
        import evals.runner as runner

        self._stub(runner, monkeypatch, tmp_path)
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {"resume_content": self.RESUME, "cover_letter_content": letter},
        )
        out_dir = tmp_path / "run"
        result = runner.run_suite(
            suite="synthetic",
            subset="smoke",
            fixture_name="pm-senior",
            out_dir=out_dir,
            client=MagicMock(),
        )

        for rec in self._records(result.out_path):
            assert rec["generated_cover_letter_path"] is None
            assert rec["sidecar_errors"] == {}
            assert self._read_exact(out_dir, rec["generated_resume_path"]) == self.RESUME.encode()
        assert not list(out_dir.rglob("*.cover_letter.md"))

    def test_stems_are_stable_and_distinct_for_any_id(self, tmp_path):
        from evals.runner import _RunSidecars

        names = ["日本語", "日本語2", "中文", "pm-senior", "x" * 300]
        first = [_RunSidecars(tmp_path, "a").fixture_stem(n) for n in names]
        again = _RunSidecars(tmp_path, "b")
        assert [again.fixture_stem(n) for n in names] == first  # stable across runs
        assert len({s.casefold() for s in first}) == len(names)  # distinct
        assert first[3] == "pm-senior"  # an ordinary id stays as it is
        assert all(len(s) <= 60 for s in first)

    def test_a_write_error_keeps_its_reason_ahead_of_a_long_path(self):
        from evals.runner import _sidecar_error

        long_path = Path("C:/" + "d" * 300 + "/x.resume.md")
        exc = FileNotFoundError(206, "The filename or extension is too long", str(long_path))
        error = _sidecar_error(exc, long_path)
        assert error.startswith("FileNotFoundError: The filename or extension is too long")
        assert len(error) <= 200

    def test_a_run_that_wrote_no_record_leaves_no_texts(self, tmp_path, monkeypatch):
        """Cancelled after generation, before any record: the JSONL is deleted, and so is the
        run's text directory."""
        import evals.runner as runner

        self._stub(runner, monkeypatch, tmp_path)
        generated: list[int] = []

        def generate_once(*a, **k):
            generated.append(1)
            return {"resume_content": self.RESUME, "cover_letter_content": self.LETTER}

        monkeypatch.setattr(runner, "generate", generate_once)

        def cancel_after_generate() -> bool:
            # Cancel at the first poll after generation, however many polls precede it.
            return bool(generated)

        out_dir = tmp_path / "run"
        result = runner.run_suite(
            suite="synthetic",
            subset="smoke",
            fixture_name="pm-senior",
            out_dir=out_dir,
            client=MagicMock(),
            cancel_check=cancel_after_generate,
        )

        assert result.cancelled is True
        assert not result.out_path.exists()
        assert not list(out_dir.glob("*.texts"))

    # --- fix round 2 ------------------------------------------------------------------------

    def test_a_write_that_fails_midway_leaves_no_file(self, tmp_path, monkeypatch):
        """The file is created, then the write fails (a full disk): the partial file is removed."""
        from evals.runner import _RunSidecars

        real_open = Path.open

        class _FailingWrite:
            def __init__(self, f):
                self._f = f

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                self._f.close()
                return False

            def write(self, data):
                raise OSError(28, "No space left on device")

        def open_failing_on_write(self, mode="r", *args, **kwargs):
            handle = real_open(self, mode, *args, **kwargs)
            return _FailingWrite(handle) if mode == "xb" else handle

        monkeypatch.setattr(Path, "open", open_failing_on_write)
        out_dir = tmp_path / "run"
        sidecars = _RunSidecars(out_dir, "20261209_010203Z.texts/abc")
        rel, error = sidecars.write("pm-senior.resume.md", self.RESUME)

        assert rel is None
        assert error is not None and error.startswith("OSError: No space left on device")
        assert not (sidecars.run_dir / "pm-senior.resume.md").exists()

    def test_rubric_label_and_stem_prefix_are_capped_at_40(self, tmp_path):
        from evals.runner import _RunSidecars

        out_dir = tmp_path / "run"
        sidecars = _RunSidecars(out_dir, "t")
        stem = sidecars.fixture_stem("y" * 300)
        assert stem.split("-")[0] == "y" * 40  # the sanitised prefix of a hashed stem
        errors: dict[str, str] = {}
        fields = sidecars.judge_raw(
            stem, "r" * 100, {"status": "judge_error", "raw_reply": "not json"}, errors
        )
        name = Path(fields["judge_raw_reply_path"]).name
        assert name == f"{stem}.judge.{'r' * 40}.txt"
        assert errors == {}

    def test_a_hashed_stem_is_pinned(self, tmp_path):
        """SHA-256, not Python's per-process `hash()`: the same id names the same file in every
        process and every run."""
        from evals.runner import _RunSidecars

        assert _RunSidecars(tmp_path, "t").fixture_stem("日本語") == "fixture-77710aed"

    @pytest.mark.parametrize(
        ("reply", "reasons"),
        [
            ("```", ["list index out of range"]),
            ("[1,2]", ["'list' object has no attribute 'get'"]),
        ],
        ids=["bare-fence", "json-list"],
    )
    def test_iteration_judge_unusable_reply_is_kept(self, tmp_path, monkeypatch, reply, reasons):
        """`_run_iteration_phase` calls `_grade`: an unusable reply records the same judge_error
        as before and the reply is kept."""
        import evals.runner as runner

        target = "error budget burn by tightening retry semantics in the ingress layer"
        client = self._real_judges(runner, monkeypatch, tmp_path, reply)
        monkeypatch.setattr(
            runner,
            "generate",
            lambda *a, **k: {"resume_content": f"- Cut {target}\n", "cover_letter_content": "Hi"},
        )
        monkeypatch.setattr(
            runner,
            "clarify_iteration",
            lambda **k: {"questions": [{"id": "q1", "text": "Which SLO?"}], "reasoning": ""},
        )
        out_dir = tmp_path / "run"
        result = runner.run_suite(
            suite="synthetic",
            subset="full",
            fixture_name="sre-mid-level",
            out_dir=out_dir,
            client=client,
        )

        (rec,) = [r for r in self._records(result.out_path) if r["rubric"] == "iteration_quality"]
        assert rec["status"] == "judge_error"
        assert rec["score"] is None
        assert rec["reasons"] == reasons
        assert self._read_exact(out_dir, rec["judge_raw_reply_path"]) == reply.encode()
        assert rec["sidecar_errors"] == {}


def _real_judge(name: str):
    import evals.runner as runner

    return getattr(runner, name)


_REAL_GRADE = _real_judge("_grade")
_REAL_DISTINCTIVENESS = _real_judge("_score_distinctiveness")
