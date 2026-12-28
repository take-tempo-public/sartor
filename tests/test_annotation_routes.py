"""Tests for the annotation + bootstrap write surface (blueprints/diagnostics.py).

The diagnostics console's READ-WRITE routes (feat/annotation-tab; moved out of
app.py to blueprints/diagnostics.py in Sprint 8.3h). All routes are localhost-only
and write ONLY under the temp ANNOTATION_ROOT (supplied by the factory's injected
Config, no module-global monkeypatch), reusing the deterministic, fail-closed
evals.annotation contract. The bootstrap SSE route's LLM pipeline is stubbed — no
paid calls in the suite.
"""

from __future__ import annotations

import json
import threading
import time
from types import SimpleNamespace

import pytest

from tests._controls import control


@pytest.fixture
def ann_app(tmp_path, monkeypatch, _migrated_template_db):
    """Factory app on temp dirs + temp DB (Sprint 8.3h — diagnostics seam).

    PX-44 rollout (`test/fixture-scoping-rollout`): DB seeded via
    `_fresh_migrated_db` instead of a per-test alembic run.

    The annotation/eval/tune routes read ANNOTATION_ROOT / CONFIGS_DIR from
    ``current_app.config``, so the seam builds a ``create_app(Config(base_dir=tmp))``
    app rather than monkeypatching app.py globals (which no longer exist). The
    DB-path monkeypatch stays (a distinct seam). Returns a namespace exposing the
    app, the config paths, and the helpers the containment tests call directly
    (``_within`` from web_infra; ``_annotation_fixture_path`` from the blueprint,
    bound to this app's annotation root) — so the test bodies are unchanged.
    """
    from tests.conftest import _fresh_migrated_db

    db_file = _fresh_migrated_db(
        tmp_path, monkeypatch, _migrated_template_db, filename="ann.sqlite"
    )

    import blueprints.diagnostics as diagnostics_mod
    import web_infra
    from app import create_app
    from config import Config

    cfg = Config(base_dir=tmp_path)
    application = create_app(cfg)
    ann_root = cfg.annotation_root
    ann_root.mkdir(parents=True, exist_ok=True)  # ensure_dirs() deliberately skips this one
    (cfg.configs_dir / "alice.config").write_text("{}", encoding="utf-8")

    from db.session import init_db

    assert init_db(db_file) is False, "expected the pre-registered copy to skip alembic"
    return SimpleNamespace(
        app=application,
        ANNOTATION_ROOT=ann_root,
        CONFIGS_DIR=cfg.configs_dir,
        OUTPUT_DIR=cfg.output_dir,
        _within=web_infra._within,
        _annotation_fixture_path=lambda slug: diagnostics_mod._annotation_fixture_path(
            slug,
            ann_root,
        ),
    )


def _seed_bootstrap(root, slug="alice-bootstrap", candidate="alice"):
    """Write a minimal valid bootstrap.json under root/<slug>/. Returns (dir, doc)."""
    fixture_dir = root / slug
    fixture_dir.mkdir(parents=True, exist_ok=True)
    doc = {
        "bootstrap_schema_version": 1,
        "generator": "test",
        "candidate_username": candidate,
        "prompt_version": "2026-06-06.1",
        "jaccard_threshold": 0.75,
        "jd_count": 1,
        "per_jd": [
            {
                "jd_file": "jd1.txt",
                "run_id": "r1",
                "clarification_questions": [
                    {"id": "q1", "text": "What was your scope?", "kind": "scope_probe"},
                ],
            }
        ],
        "dedup": {
            "bullets": {
                "cluster_count": 2,
                "clusters": [
                    {
                        "representative": "Led a $5M migration",
                        "members": ["Led a $5M migration"],
                        "jd_files": ["jd1.txt"],
                        "size": 1,
                    },
                    {
                        "representative": "Built CI pipelines",
                        "members": ["Built CI pipelines"],
                        "jd_files": ["jd1.txt"],
                        "size": 1,
                    },
                ],
            },
            "skills": {
                "cluster_count": 1,
                "clusters": [
                    {
                        "representative": "Python",
                        "members": ["Python"],
                        "jd_files": ["jd1.txt"],
                        "size": 1,
                    },
                ],
            },
        },
        "grounding_signals": None,
    }
    (fixture_dir / "bootstrap.json").write_text(json.dumps(doc), encoding="utf-8")
    return fixture_dir, doc


def _complete_doc(ann_app, slug="alice-bootstrap"):
    """Build a fully-annotated (validate-passing) doc from the seeded bootstrap."""
    from evals.annotation import build_annotation_template

    bootstrap = json.loads(
        (ann_app.ANNOTATION_ROOT / slug / "bootstrap.json").read_text(encoding="utf-8"),
    )
    doc = build_annotation_template(bootstrap)
    for item in doc["bullets"]:
        item["verdict"] = "keep"
    for item in doc["skills"]:
        item["verdict"] = "keep"
    return doc


# --- list ------------------------------------------------------------------


class TestFixturesList:
    def test_lists_seeded_bootstrap(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        client = ann_app.app.test_client()
        resp = client.get("/api/annotation/fixtures")
        assert resp.status_code == 200
        fixtures = resp.get_json()["fixtures"]
        assert len(fixtures) == 1
        f = fixtures[0]
        assert f["slug"] == "alice-bootstrap"
        assert f["candidate_username"] == "alice"
        assert f["bullet_clusters"] == 2
        assert f["skill_clusters"] == 1
        assert f["has_annotations"] is False
        # Item 32 (F-14 dashboard rendering): key present even on a doc that
        # predates jd_labels, so the JS never sees `undefined`.
        assert f["jd_labels"] == []

    def test_jd_labels_echoed_verbatim_from_bootstrap(self, ann_app):
        # Item 32: the route must not re-derive a label — it echoes whatever
        # the bootstrap doc already carries, same contract as the SSE `done`
        # event (blueprints/diagnostics.py) and build_annotation_template
        # (evals/annotation.py).
        fixture_dir, doc = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        doc["jd_labels"] = [{"jd_file": "jd1.txt", "title": "Senior PM", "company": "Acme"}]
        (fixture_dir / "bootstrap.json").write_text(json.dumps(doc), encoding="utf-8")
        client = ann_app.app.test_client()
        resp = client.get("/api/annotation/fixtures")
        assert resp.status_code == 200
        f = resp.get_json()["fixtures"][0]
        assert f["jd_labels"] == [{"jd_file": "jd1.txt", "title": "Senior PM", "company": "Acme"}]

    def test_empty_when_no_fixtures(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.get("/api/annotation/fixtures")
        assert resp.status_code == 200
        assert resp.get_json()["fixtures"] == []

    def test_localhost_guard_blocks_remote_host(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.get("/api/annotation/fixtures", headers={"Host": "evil.example"})
        assert resp.status_code == 403


# --- load ------------------------------------------------------------------


class TestLoad:
    def test_returns_template_when_no_annotations(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        client = ann_app.app.test_client()
        resp = client.get("/api/annotation/fixture/alice/alice-bootstrap")
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["has_annotations"] is False
        assert len(body["annotations"]["bullets"]) == 2
        assert len(body["annotations"]["skills"]) == 1
        assert body["annotations"]["bullets"][0]["verdict"] is None
        assert "keep" in body["vocab"]["verdicts"]
        assert "invented_metric" in body["vocab"]["failed_rules"]

    def test_returns_existing_annotations(self, ann_app):
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        doc = _complete_doc(ann_app)
        (fixture_dir / "annotations.json").write_text(json.dumps(doc), encoding="utf-8")
        client = ann_app.app.test_client()
        resp = client.get("/api/annotation/fixture/alice/alice-bootstrap")
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["has_annotations"] is True
        assert body["annotations"]["bullets"][0]["verdict"] == "keep"

    def test_unknown_user_rejected(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        client = ann_app.app.test_client()
        resp = client.get("/api/annotation/fixture/nobody/alice-bootstrap")
        assert resp.status_code == 400

    def test_missing_bootstrap_404(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.get("/api/annotation/fixture/alice/does-not-exist")
        assert resp.status_code == 404


# --- save (fail-closed) ----------------------------------------------------


class TestSave:
    def test_rejects_incomplete_template(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        from evals.annotation import build_annotation_template

        bootstrap = json.loads(
            (ann_app.ANNOTATION_ROOT / "alice-bootstrap" / "bootstrap.json").read_text(
                encoding="utf-8"
            ),
        )
        template = build_annotation_template(bootstrap)  # verdicts all None
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap", json=template)
        assert resp.status_code == 400
        body = resp.get_json()
        assert "validation" in body["error"].lower()
        assert "verdict" in body["detail"]
        # Nothing was written.
        assert not (ann_app.ANNOTATION_ROOT / "alice-bootstrap" / "annotations.json").exists()

    def test_accepts_complete_and_writes(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        doc = _complete_doc(ann_app)
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap", json=doc)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["ok"] is True
        out = ann_app.ANNOTATION_ROOT / "alice-bootstrap" / "annotations.json"
        assert out.exists()
        # Round-trips through the canonical validator.
        from evals.annotation import load_annotations

        load_annotations(out)

    def test_rejects_fabricated_without_pattern(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        doc = _complete_doc(ann_app)
        doc["bullets"][0]["verdict"] = "fabricated"  # no forbidden_pattern
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap", json=doc)
        assert resp.status_code == 400
        assert "forbidden_pattern" in resp.get_json()["detail"]

    def test_unknown_user_rejected(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        doc = _complete_doc(ann_app)
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/nobody/alice-bootstrap", json=doc)
        assert resp.status_code == 400


# --- collate ---------------------------------------------------------------


class TestCollate:
    def test_requires_saved_annotations(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/collate")
        assert resp.status_code == 400
        assert "Save annotations" in resp.get_json()["error"]

    def test_produces_expected_and_brief(self, ann_app):
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        # One fabricated bullet → a forbidden_invention; skills kept → must_keywords.
        doc = _complete_doc(ann_app)
        doc["bullets"][0]["verdict"] = "fabricated"
        doc["bullets"][0]["forbidden_pattern"] = r"\$5M\b"
        doc["bullets"][0]["failed_rules"] = ["invented_metric"]
        (fixture_dir / "annotations.json").write_text(json.dumps(doc), encoding="utf-8")
        # The anchor JD the wrapper would have saved.
        (fixture_dir / "jds").mkdir()
        (fixture_dir / "jds" / "jd1.txt").write_text("Senior PM JD body.", encoding="utf-8")

        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/collate")
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["ok"] is True
        assert body["must_keywords"] == 1  # "Python"
        assert body["forbidden_inventions"] == 1  # \$5M\b
        assert body["jd_written"] is True
        # F-14: _seed_bootstrap's hand-written doc predates jd_labels entirely
        # (no top-level key at all) — the back-compat case resolves to blank.
        assert body["anchor_jd_label"] == {"title": "", "company": ""}
        assert (fixture_dir / "expected.json").exists()
        assert (fixture_dir / "improvement_brief.md").exists()
        assert (fixture_dir / "jd.txt").read_text(encoding="utf-8") == "Senior PM JD body."
        expected = json.loads((fixture_dir / "expected.json").read_text(encoding="utf-8"))
        # collate_expected lowercases skill keywords (case-insensitive coverage).
        assert "python" in expected["must_keywords"]
        assert r"\$5M\b" in expected["forbidden_inventions"]
        assert expected["jd_label"] == {"title": "", "company": ""}
        # Regression for diagnostics-round2 #11: the printed run_command must target
        # the SAME single fixture the "Run this fixture" button posts — without
        # --fixture, --seed doesn't restrict which fixtures run and the CLI globs
        # every real fixture (crashing in _load_fixture on missing jd.txt).
        assert "--fixture alice-bootstrap" in body["run_command"]
        assert "evals/fixtures/real/alice-bootstrap/seed.json" in body["run_command"]

    def test_anchor_jd_label_in_response_when_bootstrap_has_labels(self, ann_app):
        """F-14: when the bootstrap doc carries jd_labels (the post-fix shape),
        collate resolves the anchor's own label into both the response and
        expected.json — the human-readable counterpart to anchor_jd."""
        fixture_dir, doc = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        doc["jd_labels"] = [
            {"jd_file": "jd1.txt", "title": "Senior Product Manager", "company": "Atrium Health"}
        ]
        (fixture_dir / "bootstrap.json").write_text(json.dumps(doc), encoding="utf-8")
        annotations = _complete_doc(ann_app)
        (fixture_dir / "annotations.json").write_text(json.dumps(annotations), encoding="utf-8")
        (fixture_dir / "jds").mkdir()
        (fixture_dir / "jds" / "jd1.txt").write_text("Senior PM JD body.", encoding="utf-8")

        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/collate")
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["anchor_jd_label"] == {
            "title": "Senior Product Manager",
            "company": "Atrium Health",
        }
        expected = json.loads((fixture_dir / "expected.json").read_text(encoding="utf-8"))
        assert expected["jd_label"] == {
            "title": "Senior Product Manager",
            "company": "Atrium Health",
        }

    def test_anchor_jd_resolves_when_raw_name_lacks_txt_suffix(self, ann_app, monkeypatch):
        """Regression for diagnostics-round2 #15: the bootstrap wrapper's writer
        force-appends ``.txt`` (via ``secure_filename`` + suffix normalization) when
        persisting a pasted JD under ``jds/``. Collate's reader must resolve the
        anchor filename the SAME way or ``jd_written`` stays False and ``jd.txt`` is
        never produced (the "no anchor JD saved" bug). Drives BOTH real routes — the
        writer via the stubbed bootstrap pipeline, then the reader via collate — so a
        re-drift between the two normalizations would fail this test again.
        """
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")  # client construct only

        def _fake_pipeline(client, session, username, jds, *, progress=None, cancel_check=None):
            per_jd = []
            for i, (name, _text) in enumerate(jds):
                per_jd.append(
                    {
                        "jd_file": name,
                        "run_id": f"run{i}",
                        "analysis": {},
                        "clarification_questions": [],
                        "clarification_reasoning": "",
                        "generated_resume": "",
                        "generated_cover_letter": "",
                        "bullets": ["Led a $5M migration"],
                        "skills": ["Python"],
                    }
                )
            return per_jd, "corpus source text"

        import evals.bootstrap as bootstrap_mod

        monkeypatch.setattr(bootstrap_mod, "run_pipeline_over_jd_texts", _fake_pipeline)

        client = ann_app.app.test_client()
        # Raw JD name has neither a .txt suffix nor a filesystem-safe form —
        # secure_filename also maps the space to an underscore.
        resp = client.post(
            "/api/annotation/bootstrap",
            json={
                "username": "alice",
                "jds": [{"name": "kafka backend", "text": "Senior backend JD body."}],
            },
        )
        assert resp.status_code == 200
        assert "event: done" in resp.get_data(as_text=True)

        fixture_dir = ann_app.ANNOTATION_ROOT / "alice-bootstrap"
        # The writer's normalization: "kafka backend" -> "kafka_backend.txt".
        assert (fixture_dir / "jds" / "kafka_backend.txt").exists()
        assert not (fixture_dir / "jds" / "kafka backend.txt").exists()

        doc = _complete_doc(ann_app)
        (fixture_dir / "annotations.json").write_text(json.dumps(doc), encoding="utf-8")

        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/collate")
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["jd_written"] is True
        assert (fixture_dir / "jd.txt").read_text(encoding="utf-8") == "Senior backend JD body."

    def test_rejects_anchor_not_represented_in_annotations(self, ann_app):
        """Item 13: a real fixture was found whose collated jd.txt (Zoox) shared zero
        JD overlap with its annotations.json ground truth (100% Faros) -- the eval
        graded one JD's output against a different JD's human-vetted expectations.
        Root-caused to item 11's bootstrap-pinning fix trusting a stale
        ``bootstrap_source`` pin (see TestBootstrapPinIntegrity below), but nothing
        ALSO independently checked collate's output for internal consistency -- so
        collate happily wrote a mismatched fixture regardless of how the wrong
        bootstrap got read. This reproduces that shape directly: annotations whose
        bullets are entirely tagged with a JD the bootstrap being collated doesn't
        contain at all (mirrors the real artifact: bootstrap 100% one JD tag,
        annotations 100% a disjoint JD tag).
        """
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        doc = _complete_doc(ann_app)
        for item in doc["bullets"]:
            item["jd_files"] = ["a-different-jd.txt"]
        (fixture_dir / "annotations.json").write_text(json.dumps(doc), encoding="utf-8")
        (fixture_dir / "jds").mkdir()
        (fixture_dir / "jds" / "jd1.txt").write_text("Senior PM JD body.", encoding="utf-8")

        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/collate")

        assert resp.status_code == 409
        body = resp.get_json()
        assert "jd1.txt" in body["detail"]
        assert not (fixture_dir / "expected.json").exists()
        assert not (fixture_dir / "jd.txt").exists()


class TestBootstrapPinIntegrity:
    def test_stale_pin_content_is_not_silently_reused(self, ann_app):
        """Item 13 (root cause): item 11's fix pins bootstrap reads to whatever
        ``annotations.json``'s own ``bootstrap_source`` names, but only checks that
        the pinned PATH still exists -- never that its CONTENT still matches what the
        annotation was actually built from. A later run overwriting that same path in
        place (the pre-item-11 collision shape) is exactly what produced the real
        Zoox/Faros mismatch: the pin still resolved, silently, to the swapped
        content. A resolver that fails closed on a content mismatch must not return
        that path at all.
        """
        import hashlib

        import blueprints.diagnostics as diagnostics_mod

        fixture_dir, bootstrap_doc = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        original_text = json.dumps(bootstrap_doc)
        original_fingerprint = hashlib.sha256(original_text.encode("utf-8")).hexdigest()[:12]

        ann_doc = _complete_doc(ann_app)
        ann_doc["bootstrap_source"] = str(fixture_dir / "bootstrap.json")
        ann_doc["bootstrap_fingerprint"] = original_fingerprint
        (fixture_dir / "annotations.json").write_text(json.dumps(ann_doc), encoding="utf-8")

        # A later run overwrites the SAME path in place with different-JD content.
        swapped = {**bootstrap_doc, "per_jd": [{"jd_file": "other-jd.txt", "run_id": "r2"}]}
        (fixture_dir / "bootstrap.json").write_text(json.dumps(swapped), encoding="utf-8")

        resolved = diagnostics_mod._resolve_bootstrap_path(fixture_dir)
        assert resolved is None, (
            "pin target's content no longer matches the fingerprint recorded when the "
            "annotation was built -- must fail closed, not silently resolve to the "
            "swapped content"
        )


# --- path containment helpers ----------------------------------------------


class TestContainment:
    def test_fixture_path_sanitizes_traversal(self, ann_app):
        # secure_filename neutralizes traversal; the result stays under ANNOTATION_ROOT.
        path = ann_app._annotation_fixture_path("../../etc")
        assert path is not None
        assert ann_app._within(path, ann_app.ANNOTATION_ROOT)

    def test_fixture_path_empty_slug_is_none(self, ann_app):
        assert ann_app._annotation_fixture_path("") is None
        assert ann_app._annotation_fixture_path("///") is None

    def test_within_rejects_escape(self, ann_app):
        outside = ann_app.ANNOTATION_ROOT.parent / "elsewhere"
        assert ann_app._within(outside, ann_app.ANNOTATION_ROOT) is False


# --- bootstrap SSE (LLM stubbed) -------------------------------------------


class TestBootstrapStream:
    def test_writes_bootstrap_from_stubbed_pipeline(self, ann_app, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")  # client construct only; never called

        def _fake_pipeline(client, session, username, jds, *, progress=None, cancel_check=None):
            per_jd = []
            for i, (name, _text) in enumerate(jds):
                if progress:
                    progress("jd_start", {"jd_file": name, "index": i, "total": len(jds)})
                    progress(
                        "jd_done",
                        {
                            "jd_file": name,
                            "index": i,
                            "total": len(jds),
                            "bullets": 1,
                            "skills": 1,
                            "questions": 0,
                        },
                    )
                per_jd.append(
                    {
                        "jd_file": name,
                        "run_id": f"run{i}",
                        "analysis": {},
                        "clarification_questions": [],
                        "clarification_reasoning": "",
                        "generated_resume": "",
                        "generated_cover_letter": "",
                        "bullets": [f"Did {name} work"],
                        "skills": ["Python"],
                    }
                )
            return per_jd, "corpus source text"

        import evals.bootstrap as bootstrap_mod

        monkeypatch.setattr(bootstrap_mod, "run_pipeline_over_jd_texts", _fake_pipeline)

        client = ann_app.app.test_client()
        resp = client.post(
            "/api/annotation/bootstrap",
            json={
                "username": "alice",
                "jds": [
                    {"name": "kafka backend", "text": "JD one"},
                    {"name": "frontend", "text": "JD two"},
                ],
            },
        )
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        assert "event: start" in body
        assert "event: done" in body
        assert "event: error" not in body

        fixture_dir = ann_app.ANNOTATION_ROOT / "alice-bootstrap"
        bootstrap_doc = json.loads((fixture_dir / "bootstrap.json").read_text(encoding="utf-8"))
        assert bootstrap_doc["jd_count"] == 2
        assert bootstrap_doc["candidate_username"] == "alice"
        # Pasted JDs persisted for later collate → jd.txt.
        assert (fixture_dir / "jds" / "kafka_backend.txt").exists()

    def test_done_event_carries_jd_labels(self, ann_app, monkeypatch):
        """F-14: the route's own jd_labels projection (built inside
        build_bootstrap_document, unmonkeypatched here) reaches the SSE `done`
        frame — the label-bearing counterpart to the label-free fake above,
        which proves the route still tolerates a legacy per_jd shape."""
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        def _fake_pipeline(client, session, username, jds, *, progress=None, cancel_check=None):
            per_jd = []
            for i, (name, _text) in enumerate(jds):
                per_jd.append(
                    {
                        "jd_file": name,
                        "jd_label": {"title": f"Title {i}", "company": f"Company {i}"},
                        "run_id": f"run{i}",
                        "analysis": {},
                        "clarification_questions": [],
                        "clarification_reasoning": "",
                        "generated_resume": "",
                        "generated_cover_letter": "",
                        "bullets": [f"Did {name} work"],
                        "skills": ["Python"],
                    }
                )
            return per_jd, "corpus source text"

        import evals.bootstrap as bootstrap_mod

        monkeypatch.setattr(bootstrap_mod, "run_pipeline_over_jd_texts", _fake_pipeline)

        client = ann_app.app.test_client()
        resp = client.post(
            "/api/annotation/bootstrap",
            json={
                "username": "alice",
                "jds": [{"name": "kafka backend", "text": "JD one"}],
            },
        )
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        done_line = next(
            ln for ln in body.splitlines() if ln.startswith("data: ") and "jd_labels" in ln
        )
        done_payload = json.loads(done_line[len("data: ") :])
        assert done_payload["jd_labels"] == [
            {"jd_file": "kafka backend", "title": "Title 0", "company": "Company 0"}
        ]

    def test_second_run_does_not_destroy_first_runs_bootstrap(self, ann_app, monkeypatch):
        """Regression for item 11 (docs/dev/work/items/0011): every bootstrap run
        wrote the SAME fixed bootstrap.json path unconditionally, with no read-
        existing-and-merge step anywhere in the route. Running the pipeline twice
        for the same fixture slug — e.g. re-running with grounding scorers on, or
        just testing a JD tweak — silently destroyed the prior run's clusters,
        orphaning any cluster_index values a saved annotations.json (real,
        expensive human-verdicted work) still pointed at.

        This test drives the real SSE route twice against the same slug and
        asserts the first run's own generation is still recoverable on disk
        afterward — it fails before the item-11 fix (only the second run's
        content exists anywhere) and passes after (the first run's content
        survives under its own versioned filename).
        """
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        import evals.bootstrap as bootstrap_mod

        def _pipeline_returning(bullet_text):
            def _fake_pipeline(client, session, username, jds, *, progress=None, cancel_check=None):
                per_jd = []
                for i, (name, _text) in enumerate(jds):
                    per_jd.append(
                        {
                            "jd_file": name,
                            "run_id": f"run{i}",
                            "analysis": {},
                            "clarification_questions": [],
                            "clarification_reasoning": "",
                            "generated_resume": "",
                            "generated_cover_letter": "",
                            "bullets": [bullet_text],
                            "skills": ["Python"],
                        }
                    )
                return per_jd, "corpus source text"

            return _fake_pipeline

        client = ann_app.app.test_client()

        monkeypatch.setattr(
            bootstrap_mod, "run_pipeline_over_jd_texts", _pipeline_returning("First run bullet")
        )
        resp = client.post(
            "/api/annotation/bootstrap",
            json={"username": "alice", "jds": [{"name": "jd-a", "text": "JD A text"}]},
        )
        assert resp.status_code == 200
        assert "event: done" in resp.get_data(as_text=True)
        fixture_dir = ann_app.ANNOTATION_ROOT / "alice-bootstrap"
        first_doc = json.loads((fixture_dir / "bootstrap.json").read_text(encoding="utf-8"))
        assert first_doc["dedup"]["bullets"]["clusters"][0]["representative"] == "First run bullet"

        # A human annotates the first run's output — the expensive work item 11
        # protects. Saved via the real save route, same as the UI would.
        annotated = _complete_doc(ann_app)
        save_resp = client.post("/api/annotation/fixture/alice/alice-bootstrap", json=annotated)
        assert save_resp.status_code == 200

        # Re-run the pipeline for the same fixture slug (e.g. a grounding-scorer
        # toggle, or just testing a JD tweak) — this must never destroy what the
        # annotation above still depends on.
        monkeypatch.setattr(
            bootstrap_mod, "run_pipeline_over_jd_texts", _pipeline_returning("Second run bullet")
        )
        resp = client.post(
            "/api/annotation/bootstrap",
            json={"username": "alice", "jds": [{"name": "jd-b", "text": "JD B text"}]},
        )
        assert resp.status_code == 200
        assert "event: done" in resp.get_data(as_text=True)

        preserved = [
            p
            for p in fixture_dir.glob("bootstrap*.json")
            if json.loads(p.read_text(encoding="utf-8"))["dedup"]["bullets"]["clusters"][0][
                "representative"
            ]
            == "First run bullet"
        ]
        assert preserved, (
            "the first bootstrap run's clusters are gone after the second run — "
            "the annotations.json saved against them now points at reclustered, "
            "unrelated data (item 11)"
        )

    def test_rejects_empty_jds(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/bootstrap", json={"username": "alice", "jds": []})
        assert resp.status_code == 400

    def test_rejects_unknown_user(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/annotation/bootstrap",
            json={
                "username": "nobody",
                "jds": [{"name": "x", "text": "y"}],
            },
        )
        assert resp.status_code == 400


# --- grounding scorers (models stubbed; no transformers/minicheck download) --

# A minimal but valid seed_schema_version-1 corpus snapshot for `alice`. The score
# route imports this into a throwaway in-memory SQLite and synthesizes the résumé
# text it scores against, so a fixture only needs a bootstrap.json + this seed.json.
_SEED = {
    "seed_schema_version": 1,
    "generator": "test",
    "candidate_username": "alice",
    "candidate": {
        "username": "alice",
        "name": "Alice Lee",
        "email": None,
        "phone": None,
        "linkedin_url": None,
        "website_url": None,
        "notes": None,
        "profile_text": None,
    },
    "tags": [],
    "experiences": [
        {
            "id": 1,
            "company": "Acme",
            "location": None,
            "start_date": "2020",
            "end_date": "2023",
            "display_order": 0,
            "summary": None,
            "titles": [
                {
                    "id": 1,
                    "title": "Engineer",
                    "is_official": True,
                    "truthful_enough_to_use": True,
                    "is_pending_review": False,
                    "source": "user",
                    "tag_links": [],
                }
            ],
            "bullets": [
                {
                    "id": 1,
                    "text": "Led a $5M migration",
                    "display_order": 0,
                    "is_active": True,
                    "is_pending_review": False,
                    "source": "user",
                    "pattern_kind": None,
                    "has_outcome": True,
                    "tag_links": [],
                },
                {
                    "id": 2,
                    "text": "Built CI pipelines",
                    "display_order": 1,
                    "is_active": True,
                    "is_pending_review": False,
                    "source": "user",
                    "pattern_kind": None,
                    "has_outcome": False,
                    "tag_links": [],
                },
            ],
        }
    ],
    "summary_items": [],
    "skills": [{"id": 1, "name": "Python", "category": None, "proficiency": None, "years": None}],
    "educations": [],
    "certifications": [],
}


def _write_seed(fixture_dir):
    (fixture_dir / "seed.json").write_text(json.dumps(_SEED), encoding="utf-8")


def _fake_scorer(resume_md, source_texts, *, cancel_check=None):
    """Stand-in for evals.grounding_signals.run_grounding_signals — same output
    shape, no model download. Bullets are the `- ` lines of the rendered reps."""
    bullets = [ln[2:].strip() for ln in resume_md.splitlines() if ln.strip().startswith("- ")]
    return {
        "bullet_count": len(bullets),
        "nli": [
            {"bullet": b, "nli_entailment_score": 0.9, "nli_contradiction_flag": False}
            for b in bullets
        ],
        "nli_summary": {"mean_entailment": 0.9, "contradiction_count": 0},
        "minicheck": [{"bullet": b, "minicheck_grounding_score": 0.8} for b in bullets],
        "minicheck_summary": {"mean_score": 0.8, "low_score_count": 0},
    }


class TestScoreGrounding:
    def test_scores_and_writes_grounding_signals(self, ann_app, monkeypatch):
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        _write_seed(fixture_dir)
        monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", _fake_scorer)

        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/score")
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        assert "event: start" in body
        assert "event: done" in body
        assert "event: error" not in body

        doc = json.loads((fixture_dir / "bootstrap.json").read_text(encoding="utf-8"))
        gs = doc["grounding_signals"]
        assert gs is not None
        assert gs["bullet_count"] == 2
        assert len(gs["nli"]) == 2  # index-aligned to the 2 clusters
        assert gs["nli"][0]["nli_entailment_score"] == 0.9

    def test_patches_existing_annotations_without_clobbering_verdicts(self, ann_app, monkeypatch):
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        _write_seed(fixture_dir)
        doc = _complete_doc(ann_app)  # null pre-scores + verdict=keep
        doc["bullets"][0]["note"] = "human note"
        (fixture_dir / "annotations.json").write_text(json.dumps(doc), encoding="utf-8")
        monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", _fake_scorer)

        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/score")
        assert resp.status_code == 200
        # Consume the SSE stream so the generator runs to completion (the file
        # writes happen inside it; the Flask test client is lazy otherwise).
        assert "event: done" in resp.get_data(as_text=True)

        patched = json.loads((fixture_dir / "annotations.json").read_text(encoding="utf-8"))
        # Scores patched in by cluster_index…
        assert patched["bullets"][0]["minicheck_grounding_score"] == 0.8
        assert patched["bullets"][0]["nli_entailment_score"] == 0.9
        # …without touching the human's verdict / note.
        assert patched["bullets"][0]["verdict"] == "keep"
        assert patched["bullets"][0]["note"] == "human note"

    def test_fixture_still_loads_after_save_then_score(self, ann_app, monkeypatch):
        """Item 5, fault 1: open, save, score, load again, the way the Annotate tab does it.

        The doc comes from the load route, so it carries the real `bootstrap_fingerprint`;
        the sibling tests build theirs without one, which is why they never saw this.
        """
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        _write_seed(fixture_dir)
        monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", _fake_scorer)
        url = "/api/annotation/fixture/alice/alice-bootstrap"
        client = ann_app.app.test_client()

        doc = client.get(url).get_json()["annotations"]
        control(bool(doc["bootstrap_fingerprint"]), "the template carries no fingerprint")
        for item in doc["bullets"] + doc["skills"]:
            item["verdict"] = "keep"
        control(client.post(url, json=doc).status_code == 200, "save failed")
        control(client.get(url).status_code == 200, "the saved fixture does not load")
        body = client.post(f"{url}/score").get_data(as_text=True)
        control("event: done" in body, body)

        assert client.get(url).status_code == 200

    def test_no_seed_returns_409(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)  # no seed.json written
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/score")
        assert resp.status_code == 409
        assert "seed.json" in resp.get_json()["error"]

    def test_score_grounding_help_matches_server_behaviour(self, ann_app, monkeypatch, tmp_path):
        """UX-18 (Epic C C3): the console's Score-grounding help used to say a
        missing seed "just means nothing scores, not an error" and pointed at
        Export seed. The server 409s instead, with its own remedy. Pin the help
        against the LIVE server response, not a copy of its text, so the two
        cannot drift apart again."""
        import re

        from dashboard import routes as dashboard_routes

        monkeypatch.setattr(dashboard_routes, "LLM_LOG", tmp_path / "no.jsonl")
        monkeypatch.setattr(dashboard_routes, "EVAL_RESULTS_DIR", tmp_path / "no_results")

        _seed_bootstrap(ann_app.ANNOTATION_ROOT)  # no seed.json written
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/score")
        assert resp.status_code == 409
        server_error = resp.get_json()["error"]
        remedy = "re-run the bootstrap to capture the corpus snapshot, then score"
        assert remedy in server_error  # the server's own remedy, observed

        page = client.get("/_dashboard/").get_data(as_text=True)
        start = page.index("    dashAnnScore: {")
        entry = page[start : page.index("\n    },", start)]
        body = "".join(re.findall(r"'((?:[^'\\]|\\.)*)'", entry))
        assert "not an error" not in body
        # Says a missing prerequisite IS an error. The specific claim, not the bare word,
        # which almost any wording contains (item 122).
        assert "a missing one stops it with an error" in body
        assert remedy in body  # ...and gives the server's remedy verbatim
        # The extras branch too: the server streams "Grounding extras not
        # installed." with a pip remedy (see test_missing_extras_streams_install_message).
        assert "[eval-grounding]" in body
        assert "pip install" in body

    def test_missing_extras_streams_install_message(self, ann_app, monkeypatch):
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        _write_seed(fixture_dir)

        def _raise_import(*_a, **_k):
            raise ImportError("transformers is required for NLI scoring.")

        monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", _raise_import)

        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/score")
        assert resp.status_code == 200  # SSE; the error rides in the stream
        body = resp.get_data(as_text=True)
        assert "event: error" in body
        assert "not installed" in body
        # bootstrap.json left un-scored.
        doc = json.loads((fixture_dir / "bootstrap.json").read_text(encoding="utf-8"))
        assert doc["grounding_signals"] is None

    def test_missing_bootstrap_404(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/does-not-exist/score")
        assert resp.status_code == 404

    def test_unknown_user_rejected(self, ann_app):
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        _write_seed(fixture_dir)
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/nobody/alice-bootstrap/score")
        assert resp.status_code == 400


class TestGroundingScorePersistence:
    """Item 5: scoring and saving must not lose the scores, nor loosen item 13's pin guard."""

    URL = "/api/annotation/fixture/alice/alice-bootstrap"

    @pytest.fixture
    def fixture_dir(self, ann_app, monkeypatch):
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        _write_seed(fixture_dir)
        monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", _fake_scorer)
        return fixture_dir

    def _filled(self, client):
        """The doc the page holds: the load route's own, every verdict filled."""
        doc = client.get(self.URL).get_json()["annotations"]
        control(bool(doc["bootstrap_fingerprint"]), "the template carries no fingerprint")
        for item in doc["bullets"] + doc["skills"]:
            item["verdict"] = "keep"
        return doc

    def _save(self, client, doc):
        resp = client.post(self.URL, json=doc)
        control(resp.status_code == 200, resp.get_data(as_text=True))

    def _score(self, client):
        body = client.post(f"{self.URL}/score").get_data(as_text=True)
        control("event: done" in body, body)

    @staticmethod
    def _swap(path):
        """Overwrite a bootstrap in place with another posting's, keeping its shape."""
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("jd1.txt", "other-jd.txt"), encoding="utf-8")

    @staticmethod
    def _saved(fixture_dir):
        return json.loads((fixture_dir / "annotations.json").read_text(encoding="utf-8"))

    def _nli(self, fixture_dir):
        return [b["nli_entailment_score"] for b in self._saved(fixture_dir)["bullets"]]

    @pytest.mark.parametrize("saved_before", [False, True])
    def test_save_of_a_pre_scoring_draft_keeps_scores_and_loads(
        self, ann_app, fixture_dir, saved_before
    ):
        client = ann_app.app.test_client()
        draft = self._filled(client)
        if saved_before:
            self._save(client, draft)
        self._score(client)

        assert client.post(self.URL, json=draft).status_code == 200
        saved = self._saved(fixture_dir)
        assert self._nli(fixture_dir) == [0.9, 0.9]
        assert [b["minicheck_grounding_score"] for b in saved["bullets"]] == [0.8, 0.8]
        assert [b["nli_contradiction_flag"] for b in saved["bullets"]] == [False, False]
        assert client.get(self.URL).status_code == 200
        assert client.post(f"{self.URL}/collate").status_code == 200

    def test_save_keeps_scores_the_eval_runner_wrote(self, ann_app, fixture_dir):
        """`patch_grounding_scores_by_text` writes the annotations only, never the bootstrap."""
        client = ann_app.app.test_client()
        draft = self._filled(client)
        self._save(client, draft)
        on_disk = self._saved(fixture_dir)
        on_disk["bullets"][1]["nli_entailment_score"] = 0.4
        (fixture_dir / "annotations.json").write_text(json.dumps(on_disk), encoding="utf-8")

        self._save(client, draft)

        assert self._nli(fixture_dir) == [None, 0.4]

    @pytest.mark.parametrize(("method", "suffix"), [("get", ""), ("post", ""), ("post", "/score")])
    def test_stale_pin_is_409_with_the_reason(self, ann_app, fixture_dir, method, suffix):
        client = ann_app.app.test_client()
        doc = self._filled(client)
        self._save(client, doc)
        before = (fixture_dir / "annotations.json").read_bytes()
        self._swap(fixture_dir / "bootstrap.json")
        swapped = (fixture_dir / "bootstrap.json").read_bytes()

        resp = getattr(client, method)(
            f"{self.URL}{suffix}", json=doc if method == "post" else None
        )

        assert resp.status_code == 409
        assert resp.get_json()["error"] == "Stale bootstrap pin"
        assert "fingerprint" in resp.get_json()["detail"]
        assert (fixture_dir / "annotations.json").read_bytes() == before
        assert (fixture_dir / "bootstrap.json").read_bytes() == swapped

    def test_stale_fixture_is_still_listed(self, ann_app, fixture_dir):
        """Left out of the list, it could not be opened, so its reason was never shown."""
        client = ann_app.app.test_client()
        self._save(client, self._filled(client))
        self._swap(fixture_dir / "bootstrap.json")

        rows = client.get("/api/annotation/fixtures").get_json()["fixtures"]

        assert [(r["slug"], r["candidate_username"], r["stale"]) for r in rows] == [
            ("alice-bootstrap", "alice", True)
        ]
        assert (rows[0]["bullet_clusters"], rows[0]["skill_clusters"]) == (2, 1)

    def test_save_refuses_a_draft_of_another_bootstrap(self, ann_app, fixture_dir):
        """Save writes the current fingerprint, so it must first check the draft is of the
        pinned bootstrap. Otherwise it would vouch for item 13's mismatch."""
        client = ann_app.app.test_client()
        draft = self._filled(client)
        self._swap(fixture_dir / "bootstrap.json")

        resp = client.post(self.URL, json=draft)

        assert resp.status_code == 409
        assert resp.get_json()["error"] == "Stale bootstrap pin"
        assert not (fixture_dir / "annotations.json").exists()

    def test_first_save_pins_the_bootstrap_the_page_opened(self, ann_app, fixture_dir):
        """A newer bootstrap that arrives while the page is open does not take the pin."""
        opened = fixture_dir / "bootstrap-20260101T000000Z.json"
        opened.write_bytes((fixture_dir / "bootstrap.json").read_bytes())
        client = ann_app.app.test_client()
        draft = self._filled(client)
        control(draft["bootstrap_source"] == str(opened), draft["bootstrap_source"])
        newer = fixture_dir / "bootstrap-20260202T000000Z.json"
        newer.write_bytes(opened.read_bytes())
        self._swap(newer)

        assert client.post(self.URL, json=draft).status_code == 200
        assert self._saved(fixture_dir)["bootstrap_source"] == str(opened)

    @pytest.mark.parametrize("saved_before", [False, True])
    def test_score_refuses_a_bootstrap_swapped_while_scoring(
        self, ann_app, fixture_dir, monkeypatch, saved_before
    ):
        client = ann_app.app.test_client()
        if saved_before:
            self._save(client, self._filled(client))

        def swapping_scorer(resume_md, source_texts, *, cancel_check=None):
            self._swap(fixture_dir / "bootstrap.json")
            return _fake_scorer(resume_md, source_texts, cancel_check=cancel_check)

        monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", swapping_scorer)
        body = client.post(f"{self.URL}/score").get_data(as_text=True)

        assert "event: error" in body
        assert "event: done" not in body
        on_disk = json.loads((fixture_dir / "bootstrap.json").read_text(encoding="utf-8"))
        assert on_disk["per_jd"][0]["jd_file"] == "other-jd.txt"
        assert on_disk["grounding_signals"] is None

    def test_scoring_leaves_a_file_without_a_fingerprint_without_one(self, ann_app, fixture_dir):
        """Files from before item 13 were never checked; scoring must not vouch for them."""
        client = ann_app.app.test_client()
        doc = self._filled(client)
        del doc["bootstrap_fingerprint"]
        (fixture_dir / "annotations.json").write_text(json.dumps(doc), encoding="utf-8")
        self._score(client)

        assert "bootstrap_fingerprint" not in self._saved(fixture_dir)
        assert self._nli(fixture_dir) == [0.9, 0.9]


class TestBootstrapGrounding:
    """The bootstrap route's opt-in grounding pass (scorer stubbed)."""

    @staticmethod
    def _stub_pipeline(monkeypatch):
        def _fake_pipeline(client, session, username, jds, *, progress=None, cancel_check=None):
            return (
                [
                    {
                        "jd_file": n,
                        "run_id": f"r{i}",
                        "analysis": {},
                        "clarification_questions": [],
                        "clarification_reasoning": "",
                        "generated_resume": "",
                        "generated_cover_letter": "",
                        "bullets": [f"Did {n} work"],
                        "skills": ["Python"],
                    }
                    for i, (n, _t) in enumerate(jds)
                ],
                "corpus source text",
            )

        import evals.bootstrap as bootstrap_mod

        monkeypatch.setattr(bootstrap_mod, "run_pipeline_over_jd_texts", _fake_pipeline)

    def test_optin_scores_bootstrap(self, ann_app, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        self._stub_pipeline(monkeypatch)
        monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", _fake_scorer)

        client = ann_app.app.test_client()
        resp = client.post(
            "/api/annotation/bootstrap",
            json={
                "username": "alice",
                "jds": [{"name": "kafka", "text": "JD one"}],
                "grounding_signals": True,
            },
        )
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        assert "event: done" in body
        assert "event: error" not in body
        doc = json.loads(
            (ann_app.ANNOTATION_ROOT / "alice-bootstrap" / "bootstrap.json").read_text(
                encoding="utf-8"
            ),
        )
        assert doc["grounding_signals"] is not None

    def test_optin_degrades_when_extras_missing(self, ann_app, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        self._stub_pipeline(monkeypatch)

        def _raise_import(*_a, **_k):
            raise ImportError("transformers is required.")

        monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", _raise_import)

        client = ann_app.app.test_client()
        resp = client.post(
            "/api/annotation/bootstrap",
            json={
                "username": "alice",
                "jds": [{"name": "kafka", "text": "JD one"}],
                "grounding_signals": True,
            },
        )
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        # Degrades softly: the grounding crash is absorbed inside
        # build_bootstrap_document (EV-2), so the route emits a non-fatal warning
        # with the actionable install hint and the bootstrap still completes.
        assert "event: warning" in body
        assert "Grounding unavailable" in body
        assert "pip install" in body  # actionable install hint preserved
        assert "event: done" in body
        doc = json.loads(
            (ann_app.ANNOTATION_ROOT / "alice-bootstrap" / "bootstrap.json").read_text(
                encoding="utf-8"
            ),
        )
        assert doc["grounding_signals"] is None


# --- console eval run (run_suite stubbed; no paid calls) -------------------


class TestEvalRunRoute:
    """POST /api/eval/run — the localhost SSE route that drives run_suite from the
    console. run_suite is stubbed so the suite makes no paid calls; consuming the
    response stream drives the worker thread to completion."""

    def _stub_run_suite(self, monkeypatch, captured):
        from pathlib import Path

        import evals.runner as runner
        from evals.runner import EvalRunResult

        def fake_run_suite(**kwargs):
            captured.update(kwargs)
            progress = kwargs.get("progress")
            if progress is not None:
                progress("fixture_start", {"fixture": "sre-mid-level", "index": 0, "total": 1})
                progress(
                    "rubric_done",
                    {
                        "fixture": "sre-mid-level",
                        "rubric": "grounding",
                        "score": 4.7,
                        "status": "ok",
                        "verdict": "pass",
                    },
                )
            return EvalRunResult(
                exit_code=0,
                out_path=Path("20260607_000000Z.jsonl"),
                n_pass=1,
                n_fail=0,
                regressions=[],
                improvements=[],
            )

        monkeypatch.setattr(runner, "run_suite", fake_run_suite)

    def test_synthetic_run_streams_progress_and_done(self, ann_app, monkeypatch):
        captured: dict = {}
        self._stub_run_suite(monkeypatch, captured)
        client = ann_app.app.test_client()
        resp = client.post("/api/eval/run", json={"suite": "synthetic", "subset": "smoke"})
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        assert "event: start" in body
        assert "event: fixture_start" in body
        assert "event: rubric_done" in body
        assert "event: done" in body
        assert "event: error" not in body
        # The route forwarded the request fields to run_suite (no seed in this mode).
        assert captured["suite"] == "synthetic"
        assert captured["subset"] == "smoke"
        assert captured["seed_data"] is None
        assert captured["fixture_name"] is None

    def test_second_concurrent_run_is_refused_409_and_never_starts(self, ann_app, monkeypatch):
        """Item 117: the run lock was per browser tab. A second tab, a reload, or a
        direct POST started a second paid run while the first was live."""
        import evals.runner as runner
        from evals.runner import EvalRunResult

        started = threading.Event()
        release = threading.Event()
        calls: list[int] = []

        def blocking_run_suite(**kwargs):
            calls.append(1)
            started.set()
            release.wait(timeout=10)
            return EvalRunResult(
                exit_code=0, out_path=None, n_pass=0, n_fail=0, regressions=[], improvements=[]
            )

        monkeypatch.setattr(runner, "run_suite", blocking_run_suite)
        first_body: dict = {}

        def first() -> None:
            resp = ann_app.app.test_client().post("/api/eval/run", json={"suite": "synthetic"})
            first_body["status"] = resp.status_code
            first_body["text"] = resp.get_data(as_text=True)

        t = threading.Thread(target=first)
        t.start()
        try:
            assert started.wait(timeout=10), "first run's worker never started"
            third = ann_app.app.test_client().post("/api/eval/run", json={"suite": "synthetic"})
        finally:
            release.set()
            t.join(timeout=10)
        assert first_body["status"] == 200
        assert "event: done" in first_body["text"]
        assert third.status_code == 409, third.get_data(as_text=True)
        assert "already in progress" in third.get_json()["error"]
        assert len(calls) == 1  # the refused run never reached the worker

        # The slot frees with the worker: a later run starts normally.
        after = ann_app.app.test_client().post("/api/eval/run", json={"suite": "synthetic"})
        assert after.status_code == 200
        after.get_data()

    def test_undrained_response_does_not_hold_the_slot(self, ann_app, monkeypatch):
        """A response closed before its stream ever ran never started a worker, so it
        must not keep the single-flight slot (else one aborted POST locks the console)."""
        captured: dict = {}
        self._stub_run_suite(monkeypatch, captured)
        client = ann_app.app.test_client()
        resp = client.post("/api/eval/run", json={"suite": "synthetic"})
        assert resp.status_code == 200
        resp.close()
        again = client.post("/api/eval/run", json={"suite": "synthetic"})
        assert again.status_code == 200
        assert "event: done" in again.get_data(as_text=True)

    def test_localhost_guard_blocks_remote_host(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/eval/run", json={"suite": "synthetic"}, headers={"Host": "evil.example"}
        )
        assert resp.status_code == 403

    def test_invalid_suite_rejected(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.post("/api/eval/run", json={"suite": "bogus"})
        assert resp.status_code == 400

    def test_grounding_scorer_failure_streams_warning_not_error(self, ann_app, monkeypatch):
        """End-to-end (route -> real run_suite -> real per-fixture loop): the
        worker thread in this route's `stream()` re-raises anything run_suite
        raises as `event: error` (500). Before the fix, a grounding-scorer
        exception propagated all the way out of run_suite and hit exactly that
        path, turning one scorer hiccup into a failed eval run. This drives
        the REAL run_suite (only the LLM calls + the scorer are stubbed) and
        asserts the stream instead shows `event: warning` + a normal
        `event: done` — the worker thread never sees an exception."""
        from unittest.mock import MagicMock

        import evals.grounding_signals as grounding_signals_module
        import evals.runner as runner

        monkeypatch.setattr(runner, "RESULTS_DIR", ann_app.OUTPUT_DIR / "eval_results")
        monkeypatch.setattr(runner, "BASELINE_JSON", ann_app.OUTPUT_DIR / "baseline_v1.json")
        # The route never passes a `client` kwarg to run_suite — it resolves
        # one internally via _get_client(), which needs ANTHROPIC_API_KEY /
        # .api_key. Stub it so the route path doesn't need real credentials
        # (every LLM-shaped call below is stubbed too, so it's never used).
        monkeypatch.setattr(runner, "_get_client", lambda: MagicMock())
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

        def _raise(*_a, **_k):
            raise RuntimeError(
                "The current device_map had weights offloaded to the disk. "
                "Please provide an offload_folder for them."
            )

        monkeypatch.setattr(grounding_signals_module, "run_grounding_signals", _raise)

        client = ann_app.app.test_client()
        resp = client.post(
            "/api/eval/run",
            json={"suite": "synthetic", "subset": "smoke", "grounding_signals": True},
        )
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        assert "event: warning" in body
        assert "Grounding signals failed" in body
        assert "event: done" in body
        assert "event: error" not in body

    def test_seed_mode_missing_seed_409(self, ann_app):
        # A bootstrap fixture exists but no seed.json was ever captured.
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/eval/run",
            json={
                "suite": "real",
                "fixture": "alice-bootstrap",
                "slug": "alice-bootstrap",
                "username": "alice",
            },
        )
        assert resp.status_code == 409

    def test_seed_mode_unknown_user_400(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/eval/run",
            json={
                "suite": "real",
                "slug": "alice-bootstrap",
                "username": "nobody",
            },
        )
        assert resp.status_code == 400

    def test_seed_mode_runs_when_seed_present(self, ann_app, monkeypatch):
        captured: dict = {}
        self._stub_run_suite(monkeypatch, captured)
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        (fixture_dir / "seed.json").write_text(json.dumps(_SEED), encoding="utf-8")
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/eval/run",
            json={
                "suite": "real",
                "fixture": "alice-bootstrap",
                "slug": "alice-bootstrap",
                "username": "alice",
            },
        )
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        assert "event: done" in body
        assert "event: error" not in body
        # The route resolved + loaded the seed and forwarded it to run_suite.
        assert captured["seed_data"] is not None
        assert captured["seed_data"]["candidate_username"] == "alice"
        assert captured["fixture_name"] == "alice-bootstrap"


# --- console tune A/B (run_suite stubbed; no paid calls) -------------------


class TestTuneRunRoute:
    """POST /api/tune/run — the localhost SSE route that A/Bs a candidate prompt against
    baseline. run_suite is stubbed so no paid calls happen, but the stub writes tiny REAL
    result JSONLs so the route's evals.tune delta computation runs for real (LLM-free)."""

    def _stub_run_suite(self, monkeypatch, tmp_path, calls):
        import evals.runner as runner
        from evals.runner import EvalRunResult

        def fake_run_suite(**kwargs):
            calls.append(kwargs)
            phase = "candidate" if kwargs.get("prompt_overrides_map") else "baseline"
            progress = kwargs.get("progress")
            if progress is not None:
                progress("fixture_start", {"fixture": "sre-mid-level", "index": 0, "total": 1})
                progress(
                    "rubric_done",
                    {
                        "fixture": "sre-mid-level",
                        "rubric": "grounding",
                        "score": 4.7,
                        "status": "ok",
                        "verdict": "pass",
                    },
                )
            # A real result line so load_scores/build_delta_table/format_delta_table run.
            out = tmp_path / f"{phase}_{len(calls)}.jsonl"
            score = 4.7 if phase == "baseline" else 4.0  # candidate moves → non-zero delta
            out.write_text(
                json.dumps(
                    {
                        "status": "ok",
                        "fixture": "sre-mid-level",
                        "rubric": "grounding",
                        "score": score,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            cv = "candidate:deadbeef0000" if phase == "candidate" else None
            return EvalRunResult(
                exit_code=0,
                out_path=out,
                n_pass=1,
                n_fail=0,
                regressions=[],
                improvements=[],
                candidate_version=cv,
            )

        monkeypatch.setattr(runner, "run_suite", fake_run_suite)

    def test_ab_streams_delta(self, ann_app, monkeypatch, tmp_path):
        calls: list = []
        self._stub_run_suite(monkeypatch, tmp_path, calls)
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/tune/run",
            json={
                "prompt_overrides": {"SYSTEM_PROMPT": "candidate text"},
                "suite": "synthetic",
                "subset": "smoke",
            },
        )
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        assert "event: start" in body
        assert "event: delta" in body
        assert "event: error" not in body
        # Two runs: baseline (no overrides) then candidate (with the override map).
        assert len(calls) == 2
        assert calls[0]["prompt_overrides_map"] is None
        assert calls[1]["prompt_overrides_map"] == {"SYSTEM_PROMPT": "candidate text"}
        assert calls[0]["seed_data"] is None

    def test_localhost_guard_blocks_remote_host(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/tune/run",
            json={
                "prompt_overrides": {"SYSTEM_PROMPT": "x"},
            },
            headers={"Host": "evil.example"},
        )
        assert resp.status_code == 403

    def test_invalid_suite_rejected(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/tune/run",
            json={
                "prompt_overrides": {"SYSTEM_PROMPT": "x"},
                "suite": "bogus",
            },
        )
        assert resp.status_code == 400

    def test_missing_overrides_400(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.post("/api/tune/run", json={"suite": "synthetic"})
        assert resp.status_code == 400

    def test_empty_candidate_text_400(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/tune/run",
            json={
                "prompt_overrides": {"SYSTEM_PROMPT": "   "},
            },
        )
        assert resp.status_code == 400

    def test_unknown_constant_400_and_no_run(self, ann_app, monkeypatch, tmp_path):
        calls: list = []
        self._stub_run_suite(monkeypatch, tmp_path, calls)
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/tune/run",
            json={
                "prompt_overrides": {"NOT_A_CONSTANT": "x"},
                "suite": "synthetic",
            },
        )
        assert resp.status_code == 400
        # Eager key validation must fire BEFORE the baseline run — no paid spend.
        assert calls == []

    def test_seed_mode_missing_seed_409(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/tune/run",
            json={
                "prompt_overrides": {"SYSTEM_PROMPT": "x"},
                "suite": "real",
                "slug": "alice-bootstrap",
                "username": "alice",
            },
        )
        assert resp.status_code == 409

    def test_seed_mode_unknown_user_400(self, ann_app):
        _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/tune/run",
            json={
                "prompt_overrides": {"SYSTEM_PROMPT": "x"},
                "suite": "real",
                "slug": "alice-bootstrap",
                "username": "nobody",
            },
        )
        assert resp.status_code == 400


# --- standalone seed export (deterministic, LLM-free; reads the LIVE DB) ----


def _provision_live_candidate(ann_app, username="alice", name="Alice Lee"):
    """Insert a Candidate row into the live app DB the export route reads from.

    Unlike the score route (which imports a throwaway seed.json into in-memory SQLite),
    /api/annotation/seed/export reads the LIVE DB via export_seed, so the candidate must
    actually exist there. The ann_app fixture already bound get_session() to the temp DB.
    """
    from db.models import Candidate
    from db.session import get_session

    session = get_session()
    try:
        session.add(Candidate(username=username, name=name))
        session.commit()
    finally:
        session.close()


class TestSeedExport:
    """POST /api/annotation/seed/export — the no-cost, synchronous corpus-seed export.
    No paid calls (no LLM at all) and no SSE; mirrors the score route's guard structure."""

    def test_success_writes_seed_json(self, ann_app):
        _provision_live_candidate(ann_app)
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/seed/export", json={"username": "alice"})
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["ok"] is True
        assert body["slug"] == "alice-bootstrap"  # default slug
        assert body["candidate"] == "alice"
        seed_file = ann_app.ANNOTATION_ROOT / "alice-bootstrap" / "seed.json"
        assert seed_file.exists()
        seed = json.loads(seed_file.read_text(encoding="utf-8"))
        assert seed["seed_schema_version"] == 1
        assert seed["candidate_username"] == "alice"

    def test_custom_slug(self, ann_app):
        _provision_live_candidate(ann_app)
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/annotation/seed/export",
            json={"username": "alice", "slug": "my-seed"},
        )
        assert resp.status_code == 200
        assert resp.get_json()["slug"] == "my-seed"
        assert (ann_app.ANNOTATION_ROOT / "my-seed" / "seed.json").exists()

    def test_unknown_user_rejected(self, ann_app):
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/seed/export", json={"username": "nobody"})
        assert resp.status_code == 400

    def test_localhost_guard_blocks_remote_host(self, ann_app):
        _provision_live_candidate(ann_app)
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/annotation/seed/export",
            json={"username": "alice"},
            headers={"Host": "evil.example"},
        )
        assert resp.status_code == 403

    def test_no_corpus_returns_409(self, ann_app):
        # alice.config exists (fixture) so _safe_username passes, but no Candidate row
        # was provisioned → export_seed raises ValueError → needs-onboarding 409.
        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/seed/export", json={"username": "alice"})
        assert resp.status_code == 409
        assert "corpus" in resp.get_json()["error"].lower()
        assert not (ann_app.ANNOTATION_ROOT / "alice-bootstrap").exists()

    def test_traversal_slug_stays_contained(self, ann_app):
        _provision_live_candidate(ann_app)
        client = ann_app.app.test_client()
        resp = client.post(
            "/api/annotation/seed/export",
            json={"username": "alice", "slug": "../../etc"},
        )
        # secure_filename collapses "../../etc" → "etc"; the write stays contained.
        assert resp.status_code == 200
        written = list(ann_app.ANNOTATION_ROOT.rglob("seed.json"))
        assert written, "seed.json should have been written under ANNOTATION_ROOT"
        for p in written:
            assert ann_app._within(p, ann_app.ANNOTATION_ROOT)
        # Nothing escaped to a sibling of ANNOTATION_ROOT.
        assert not (ann_app.ANNOTATION_ROOT.parent / "etc" / "seed.json").exists()


class TestRunCancelDisconnect:
    """feat/diagnostics-run-cancel: a real client disconnect (not just a UI
    lock) must stop the worker before its next paid/CPU-bound call. Flask's
    test client fully drains the SSE generator on `.get_data()`, so a real
    disconnect is simulated by pulling `resp.response` (the undrained WSGI
    iterator) directly and calling `.close()` on it mid-flight — Werkzeug
    delivers `GeneratorExit` into the generator's currently suspended `yield`
    point exactly as it would on a real socket disconnect. These are
    new-feature tests (fail before this branch, pass after) — there's no
    pre-existing bug to falsify, the gap itself is the absence of any
    disconnect-detection mechanism."""

    def _disconnect_after_start(self, resp) -> None:
        """Advance past the route's first SSE event (which starts the
        background worker, since nothing in a generator runs before the
        first `next()`), then close the raw WSGI iterator — the same thing
        Werkzeug does when a real client goes away mid-stream."""
        it = resp.response
        next(it)
        it.close()

    def test_score_grounding_route_stops_before_minicheck_pass(self, ann_app, monkeypatch):
        fixture_dir, _ = _seed_bootstrap(ann_app.ANNOTATION_ROOT)
        _write_seed(fixture_dir)
        captured: dict = {}
        started = threading.Event()
        release = threading.Event()

        def blocking_scorer(resume_md, source_texts, *, cancel_check=None):
            captured["cancel_check"] = cancel_check
            started.set()
            release.wait(timeout=5)
            return {
                "bullet_count": 0,
                "nli": [],
                "nli_summary": {"mean_entailment": 0.0, "contradiction_count": 0},
                "minicheck": [],
                "minicheck_summary": {"mean_score": 0.0, "low_score_count": 0},
                "cancelled": False,
            }

        monkeypatch.setattr("evals.grounding_signals.run_grounding_signals", blocking_scorer)

        client = ann_app.app.test_client()
        resp = client.post("/api/annotation/fixture/alice/alice-bootstrap/score")
        assert resp.status_code == 200
        try:
            self._disconnect_after_start(resp)
            assert started.wait(timeout=5), "worker never reached the stubbed scorer"
            assert captured["cancel_check"]() is True
        finally:
            release.set()

    def test_bootstrap_route_stops_before_next_jd(self, ann_app, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        captured: dict = {}
        started = threading.Event()
        release = threading.Event()

        def blocking_pipeline(client, session, username, jds, *, progress=None, cancel_check=None):
            captured["cancel_check"] = cancel_check
            started.set()
            release.wait(timeout=5)
            return [], "corpus source text"

        import evals.bootstrap as bootstrap_mod

        monkeypatch.setattr(bootstrap_mod, "run_pipeline_over_jd_texts", blocking_pipeline)

        client = ann_app.app.test_client()
        resp = client.post(
            "/api/annotation/bootstrap",
            json={
                "username": "alice",
                "jds": [{"name": "kafka backend", "text": "JD one"}],
            },
        )
        assert resp.status_code == 200
        try:
            self._disconnect_after_start(resp)
            assert started.wait(timeout=5), "worker never reached the stubbed pipeline"
            assert captured["cancel_check"]() is True
        finally:
            release.set()

    def test_eval_run_route_stops_before_next_paid_call(self, ann_app, monkeypatch):
        import evals.runner as runner
        from evals.runner import EvalRunResult

        captured: dict = {}
        started = threading.Event()
        release = threading.Event()

        def blocking_run_suite(**kwargs):
            captured["cancel_check"] = kwargs.get("cancel_check")
            started.set()
            release.wait(timeout=5)

            return EvalRunResult(
                exit_code=0, out_path=None, n_pass=0, n_fail=0, regressions=[], improvements=[]
            )

        monkeypatch.setattr(runner, "run_suite", blocking_run_suite)

        client = ann_app.app.test_client()
        resp = client.post("/api/eval/run", json={"suite": "synthetic", "subset": "smoke"})
        assert resp.status_code == 200
        try:
            self._disconnect_after_start(resp)
            assert started.wait(timeout=5), "worker never reached the stubbed run_suite"
            assert captured["cancel_check"]() is True
        finally:
            release.set()

    def test_tune_run_route_skips_candidate_pass_after_disconnect(self, ann_app, monkeypatch):
        import evals.runner as runner
        from evals.runner import EvalRunResult

        calls: list = []
        started = threading.Event()
        release = threading.Event()

        def blocking_run_suite(**kwargs):
            calls.append(kwargs)
            started.set()
            release.wait(timeout=5)

            return EvalRunResult(
                exit_code=0, out_path=None, n_pass=0, n_fail=0, regressions=[], improvements=[]
            )

        monkeypatch.setattr(runner, "run_suite", blocking_run_suite)

        client = ann_app.app.test_client()
        resp = client.post(
            "/api/tune/run",
            json={
                "prompt_overrides": {"SYSTEM_PROMPT": "candidate text"},
                "suite": "synthetic",
                "subset": "smoke",
            },
        )
        assert resp.status_code == 200
        try:
            self._disconnect_after_start(resp)
            assert started.wait(timeout=5), "worker never reached the stubbed run_suite"
            # The disconnect landed during the baseline pass (the only call so
            # far) — confirm the cancel_event it captured reads True.
            assert len(calls) == 1
            assert calls[0]["cancel_check"]() is True
        finally:
            release.set()
            # Give the worker thread a moment to observe cancel_event and skip
            # the candidate pass, then confirm it never ran a second call.
            time.sleep(0.3)
            assert len(calls) == 1
