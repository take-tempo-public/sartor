"""Tests for the corpus seed importer (evals/seed_import).

LLM-free. The DB cases use the in-memory `db_session` fixture from conftest.py as
the SOURCE corpus; the importer reconstructs it into a fresh in-memory DB. The
seed is produced by the real `scripts.export_corpus_seed.export_seed`, so these
tests exercise the genuine export→import round-trip — the importer must be a
faithful inverse of the exporter, preserving primary keys so the imported session
drives `build_context_set_from_db` exactly like the live corpus.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from evals.seed_import import (
    EDUCATION_SEED_KEYS,
    SUPPORTED_SEED_SCHEMA_VERSIONS,
    import_seed,
    load_seed,
    seeded_session,
    validate_seed,
)
from scripts.export_corpus_seed import export_seed

# A JD with enough signal that extract_keywords + the snapshot scorer have
# something to chew on. Content is irrelevant to the import — only the corpus is.
SAMPLE_JD = (
    "Senior Site Reliability Engineer. You will own Kafka pipelines, cut p99 "
    "latency, run incident response, and improve observability across services. "
    "Python and Kubernetes experience required."
)


def _seed_candidate(session) -> None:
    """Insert a candidate exercising every entity the seed captures, including an
    inactive bullet and tag links across bullet / title / summary item. Mirrors
    the export-test fixture so the round-trip covers the full shape."""
    from db.models import (
        Bullet,
        BulletTag,
        Candidate,
        Certification,
        Education,
        Experience,
        ExperienceSummaryItem,
        ExperienceTitle,
        ExperienceTitleTag,
        Skill,
        SummaryItem,
        SummaryItemTag,
        Tag,
    )

    c = Candidate(
        username="alex",
        name="Alex Chen",
        email="alex@example.com",
        phone="555-0100",
        linkedin_url="https://lnkd.in/alex",
        website_url="https://alex.dev",
        notes="n",
        profile_text="Platform SRE.",
    )
    session.add(c)
    session.flush()

    tag = Tag(candidate_id=c.id, kind="skill", value="kafka", display_value="Kafka")
    session.add(tag)
    session.flush()

    e = Experience(
        candidate_id=c.id,
        company="Polaris",
        location="Remote",
        start_date="2022-09",
        end_date=None,
        display_order=0,
        summary="Backend.",
    )
    session.add(e)
    session.flush()

    title = ExperienceTitle(
        experience_id=e.id,
        title="Senior SRE",
        is_official=1,
        truthful_enough_to_use=1,
        is_pending_review=0,
        source="official",
    )
    session.add(title)
    session.flush()
    session.add(ExperienceTitleTag(experience_title_id=title.id, tag_id=tag.id, confidence=1.0))

    # A3 — per-role intro variants, one live and one retired, so the round-trip
    # covers both the key's presence and its faithful-snapshot flag semantics.
    session.add_all(
        [
            ExperienceSummaryItem(
                experience_id=e.id,
                text="Ran reliability for the streaming platform.",
                label="reliability framing",
                display_order=0,
                is_active=1,
                is_pending_review=0,
                source="manual",
                has_outcome=0,
            ),
            ExperienceSummaryItem(
                experience_id=e.id,
                text="Retired intro.",
                label=None,
                display_order=1,
                is_active=0,
                is_pending_review=0,
                source="imported",
                has_outcome=0,
            ),
        ]
    )
    session.flush()

    active = Bullet(
        experience_id=e.id,
        text="Cut p99 latency 40%.",
        display_order=0,
        is_active=1,
        is_pending_review=0,
        source="primary:r.md",
        pattern_kind="xyz",
        has_outcome=1,
    )
    inactive = Bullet(
        experience_id=e.id,
        text="Retired bullet.",
        display_order=1,
        is_active=0,
        is_pending_review=0,
        source="primary:r.md",
        pattern_kind=None,
        has_outcome=0,
    )
    session.add_all([active, inactive])
    session.flush()
    session.add(BulletTag(bullet_id=active.id, tag_id=tag.id, confidence=0.9))

    summary = SummaryItem(
        candidate_id=c.id,
        text="SRE who ships reliability.",
        label="SRE",
        display_order=0,
        is_active=1,
        is_pending_review=0,
        source="manual",
        has_outcome=0,
    )
    session.add(summary)
    session.flush()
    session.add(SummaryItemTag(summary_item_id=summary.id, tag_id=tag.id, confidence=1.0))

    session.add(
        Skill(
            candidate_id=c.id, name="Python", category="language", proficiency="expert", years=6.0
        )
    )
    session.add(
        Education(
            candidate_id=c.id,
            institution="State U",
            degree="BS",
            field="CS",
            start_date="2014",
            end_date="2018",
            display_order=0,
            is_active=1,
            notes=None,
        )
    )
    session.add(
        Certification(
            candidate_id=c.id,
            name="CKA",
            issuer="CNCF",
            issued="2021",
            expires="2024",
            display_order=0,
            is_active=1,
        )
    )
    session.commit()


def _fresh_session():
    """A second, independent in-memory DB (separate from the db_session fixture)
    with the full schema created. Caller closes the session + disposes engine."""
    from db.models import Base
    from db.session import make_engine, make_session_factory

    engine = make_engine(":memory:")
    Base.metadata.create_all(engine)
    return make_session_factory(engine)(), engine


class TestRoundTrip:
    def test_export_import_export_is_faithful(self, db_session) -> None:
        """import_seed is the exact inverse of export_seed: re-exporting an
        imported seed reproduces every collection (ids and all), modulo the
        volatile exported_at timestamp."""
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")

        with seeded_session(seed) as (fresh, username):
            assert username == "alex"
            seed2 = export_seed(fresh, candidate_username="alex")

        seed_no_ts = {k: v for k, v in seed.items() if k != "exported_at"}
        seed2_no_ts = {k: v for k, v in seed2.items() if k != "exported_at"}
        assert seed2_no_ts == seed_no_ts

    def test_a_skills_review_state_survives(self, db_session) -> None:
        """Item 259 point 4: a pending and a retired skill come back as they were, so
        neither reaches the context a seed builds. An accepted skill's entry carries
        neither key, so seeds written before this are unchanged."""
        from db.build_context import build_context_set_from_db
        from db.models import Candidate, Skill

        _seed_candidate(db_session)
        cid = db_session.query(Candidate).one().id
        db_session.add_all(
            [
                Skill(candidate_id=cid, name="Pending", is_pending_review=1),
                Skill(candidate_id=cid, name="Retired", is_active=0),
            ]
        )
        db_session.commit()
        seed = export_seed(db_session, candidate_username="alex")

        with seeded_session(seed) as (fresh, username):
            state = {s.name: (s.is_active, s.is_pending_review) for s in fresh.query(Skill)}
            ctx, _app, _run = build_context_set_from_db(
                fresh, candidate_username=username, jd_text=SAMPLE_JD, run_id="r1"
            )
        assert state == {"Python": (1, 0), "Pending": (1, 1), "Retired": (0, 0)}
        assert ctx["candidate"]["skills"] == ["Python"]
        accepted = next(s for s in seed["skills"] if s["name"] == "Python")
        assert set(accepted) == {"id", "name", "category", "proficiency", "years"}

    def test_primary_keys_preserved(self, db_session) -> None:
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        src_tag_ids = [t["id"] for t in seed["tags"]]
        src_exp_ids = [e["id"] for e in seed["experiences"]]
        src_bullet_ids = [b["id"] for e in seed["experiences"] for b in e["bullets"]]

        with seeded_session(seed) as (fresh, _username):
            from db.models import Bullet, Experience, Tag

            assert [t.id for t in fresh.query(Tag).order_by(Tag.id).all()] == src_tag_ids
            assert [
                e.id for e in fresh.query(Experience).order_by(Experience.id).all()
            ] == src_exp_ids
            assert sorted(b.id for b in fresh.query(Bullet).all()) == sorted(src_bullet_ids)

    def test_inactive_rows_imported(self, db_session) -> None:
        """Faithful snapshot: the inactive bullet is imported (the active-only
        filtering lives in build_context_set_from_db, NOT the importer), and the
        int flag round-trips as 1/0."""
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        with seeded_session(seed) as (fresh, _username):
            from db.models import Bullet

            flags = {b.text: b.is_active for b in fresh.query(Bullet).all()}
        assert flags == {"Cut p99 latency 40%.": 1, "Retired bullet.": 0}

    def test_experience_summary_items_round_trip(self, db_session) -> None:
        """A3 — per-role intro variants ride the seed, so a corpus-backed eval of
        `analyzer.draft_experience_summaries` sees the same grounding source the
        live product does. Before this branch the seed carried titles + bullets
        + the LEGACY denormalized `experience.summary` column, but not the
        canonical `ExperienceSummaryItem` rows, so every seeded role arrived with
        zero intro variants and that third grounding source was untestable."""
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        intros = seed["experiences"][0]["summary_items"]
        assert [i["text"] for i in intros] == [
            "Ran reliability for the streaming platform.",
            "Retired intro.",
        ]

        with seeded_session(seed) as (fresh, _username):
            from db.models import ExperienceSummaryItem

            rows = fresh.query(ExperienceSummaryItem).order_by(ExperienceSummaryItem.id).all()
            assert [(r.text, r.is_active, r.source) for r in rows] == [
                ("Ran reliability for the streaming platform.", 1, "manual"),
                ("Retired intro.", 0, "imported"),
            ]
            assert rows[0].label == "reliability framing"

    def test_seed_without_summary_items_key_still_imports(self, db_session) -> None:
        """Back-compat, the same rule `experience.is_active` set: a seed exported
        before A3 has no `summary_items` key at all. It must import as a role with
        no intros, NOT raise — which is why SEED_SCHEMA_VERSION stays at 1."""
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        for exp in seed["experiences"]:
            exp.pop("summary_items", None)

        with seeded_session(seed) as (fresh, _username):
            from db.models import ExperienceSummaryItem

            assert fresh.query(ExperienceSummaryItem).count() == 0

    def test_tag_links_round_trip(self, db_session) -> None:
        """The bullet/title/summary tag links resolve to the imported tags with
        confidences preserved — the FK fidelity build_context_set_from_db relies
        on in _bullet_tag_values."""
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        with seeded_session(seed) as (fresh, _username):
            from db.models import BulletTag, Tag

            tag_ids = {t.id for t in fresh.query(Tag).all()}
            links = fresh.query(BulletTag).all()
            assert links, "expected at least one bullet tag link"
            for link in links:
                assert link.tag_id in tag_ids
                assert link.tag is not None and link.tag.value == "kafka"
                assert link.confidence == 0.9


class TestBuildsContextSet:
    def test_imported_session_builds_context_set(self, db_session) -> None:
        """The handoff's core acceptance: round-trip a seed through the importer →
        build_context_set_from_db, and the ContextSet matches the file-based
        contract."""
        from db.build_context import build_context_set_from_db

        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")

        with seeded_session(seed) as (fresh, username):
            context, _app, _run = build_context_set_from_db(
                fresh,
                candidate_username=username,
                jd_text=SAMPLE_JD,
                run_id="abc123def456",
            )

            required = {
                "candidate",
                "resume",
                "supplemental_resumes",
                "job_description",
                "deterministic_analysis",
                "run_id",
                "career_corpus",
            }
            assert required.issubset(context.keys())
            assert context["resume"]["format"] == "md"
            assert context["supplemental_resumes"] == []
            assert context["run_id"] == "abc123def456"
            assert context["candidate"]["name"] == "Alex Chen"

            career = context["career_corpus"]
            assert career, "career_corpus should be non-empty"
            assert {e["id"] for e in career}  # preserved experience ids present
            texts = {b["text"] for e in career for b in e["bullets"]}
            # active bullet surfaces; inactive is filtered DOWNSTREAM, not by the importer
            assert "Cut p99 latency 40%." in texts
            assert "Retired bullet." not in texts

    def test_career_corpus_matches_source_db(self, db_session) -> None:
        """Strongest equivalence: the corpus built off the imported session is
        identical to the corpus built off the source DB."""
        from db.build_context import build_context_set_from_db

        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")

        src_ctx, _a, _r = build_context_set_from_db(
            db_session,
            candidate_username="alex",
            jd_text=SAMPLE_JD,
            run_id="run000000001",
        )
        with seeded_session(seed) as (fresh, username):
            imp_ctx, _a2, _r2 = build_context_set_from_db(
                fresh,
                candidate_username=username,
                jd_text=SAMPLE_JD,
                run_id="run000000002",
            )
            assert imp_ctx["career_corpus"] == src_ctx["career_corpus"]
            assert imp_ctx["resume"]["text"] == src_ctx["resume"]["text"]


class TestValidation:
    def test_supported_versions_is_v1(self) -> None:
        assert 1 in SUPPORTED_SEED_SCHEMA_VERSIONS

    def test_validate_rejects_unsupported_version(self) -> None:
        with pytest.raises(ValueError, match="seed_schema_version"):
            validate_seed(
                {
                    "seed_schema_version": 2,
                    "candidate_username": "x",
                    "candidate": {},
                    "tags": [],
                    "experiences": [],
                    "summary_items": [],
                    "skills": [],
                    "educations": [],
                    "certifications": [],
                }
            )

    def test_validate_rejects_missing_keys(self) -> None:
        with pytest.raises(ValueError, match="missing required keys"):
            validate_seed({"seed_schema_version": 1})

    def test_validate_rejects_non_dict(self) -> None:
        with pytest.raises(ValueError, match="JSON object"):
            validate_seed([1, 2, 3])

    def test_import_rejects_drifted_schema_version(self, db_session) -> None:
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        seed["seed_schema_version"] = 2
        fresh, engine = _fresh_session()
        try:
            with pytest.raises(ValueError, match="seed_schema_version"):
                import_seed(fresh, seed)
        finally:
            fresh.close()
            engine.dispose()


class TestUnknownEducationKeys:
    """Item 192: a seed education key the importer does not read must be refused
    loudly, not dropped. The committed corpus seed used `area` / `study_type`
    where the importer reads `field`, and the discipline vanished without a word."""

    @staticmethod
    def _seed_with_legacy_education_keys(db_session) -> dict:
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        edu = seed["educations"][0]
        edu["area"] = edu.pop("field")
        edu["study_type"] = None
        return seed

    def test_validate_names_every_unknown_education_key(self, db_session) -> None:
        seed = self._seed_with_legacy_education_keys(db_session)
        with pytest.raises(ValueError, match="education") as err:
            validate_seed(seed)
        assert "area" in str(err.value)
        assert "study_type" in str(err.value)

    def test_import_refuses_before_inserting_anything(self, db_session) -> None:
        from db.models import Candidate

        seed = self._seed_with_legacy_education_keys(db_session)
        fresh, engine = _fresh_session()
        try:
            with pytest.raises(ValueError, match="area"):
                import_seed(fresh, seed)
            assert fresh.query(Candidate).count() == 0
        finally:
            fresh.close()
            engine.dispose()

    def test_load_seed_refuses_a_file_carrying_them(self, tmp_path: Path, db_session) -> None:
        seed = self._seed_with_legacy_education_keys(db_session)
        p = tmp_path / "seed.json"
        p.write_text(json.dumps(seed), encoding="utf-8")
        with pytest.raises(ValueError, match="study_type"):
            load_seed(p)

    def test_the_known_keys_are_exactly_what_the_exporter_writes(self, db_session) -> None:
        """The importer's allowed set and the exporter's `_education_row` cannot drift
        apart: a key the exporter gained and the importer does not read would be
        refused here, not lost; a key only the importer allows would never be written."""
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        assert set(seed["educations"][0]) == EDUCATION_SEED_KEYS

    def test_every_allowed_key_lands_on_the_row_with_a_non_default_value(self, db_session) -> None:
        """The allowed set is only honest while the importer reads every key in it.
        Each value below differs from the importer's own default (None, 0 and 1), so
        an importer that stopped reading any one key leaves the row at that default
        and the key-by-key comparison names it. (Before this test, removing the
        `notes` read from the importer failed nothing: every fixture holds the default.)"""
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        sent = {
            "id": 4242,
            "institution": "Northfield Polytechnic",
            "degree": "MSc",
            "field": "Applied Physics",
            "start_date": "2001-09",
            "end_date": "2005-06",
            "display_order": 7,
            "is_active": False,
            "notes": "graduated with honours",
        }
        assert set(sent) == EDUCATION_SEED_KEYS, "give every allowed key a distinct value"
        seed["educations"] = [sent]
        with seeded_session(seed) as (fresh, username):
            (back,) = export_seed(fresh, candidate_username=username)["educations"]
        for key, value in sent.items():
            assert back[key] == value, f"the importer did not read education key {key!r}"

    def test_the_refusal_lists_the_allowed_keys_and_candidate_id_is_not_one(self) -> None:
        """`candidate_id` is an Education column the importer sets itself, so a hand-made
        seed carrying it is refused (decision recorded in the item 192 dossier); the
        message tells the author which keys are allowed."""
        seed = {
            "seed_schema_version": 1,
            "candidate_username": "x",
            "candidate": {},
            "tags": [],
            "experiences": [],
            "summary_items": [],
            "skills": [],
            "educations": [{"id": 1, "institution": "U", "candidate_id": 9}],
            "certifications": [],
        }
        with pytest.raises(ValueError, match="candidate_id") as err:
            validate_seed(seed)
        for allowed in EDUCATION_SEED_KEYS:
            assert allowed in str(err.value)

    def test_the_committed_corpus_seed_keeps_its_education_discipline(self) -> None:
        """The seed the corpus drafting probe loads: its education discipline must
        survive an import (it was dropped before item 192)."""
        from db.models import Education

        path = (
            Path(__file__).resolve().parents[1]
            / "evals"
            / "fixtures"
            / "synthetic"
            / "corpus"
            / "role-summary-drafting"
            / "seed.json"
        )
        with seeded_session(path) as (session, _username):
            rows = session.query(Education).all()
            assert [(r.degree, r.field) for r in rows] == [("BS", "Computer Science")]


class TestEntryNames:
    """Item 90: an education entry with no institution, or a role with no company, comes out of
    `json_resume_to_markdown` as a header its own parser reads back into the wrong fields. The
    app's forms cannot store one; a seed could carry one in, so the import refuses it."""

    @pytest.mark.parametrize("value", [None, "", "   "])
    @pytest.mark.parametrize(
        ("collection", "key", "says"),
        [
            ("educations", "institution", "education entry 1 (id 7) has no institution"),
            ("experiences", "company", "work entry 1 (id 7) has no company"),
        ],
    )
    def test_an_entry_with_a_blank_name_is_refused_and_named(
        self, db_session, collection: str, key: str, says: str, value: str | None
    ) -> None:
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        seed[collection][0].update({"id": 7, key: value})
        with pytest.raises(ValueError) as err:
            validate_seed(seed)
        assert says in str(err.value)

    @pytest.mark.parametrize(
        ("collection", "key"), [("educations", "institution"), ("experiences", "company")]
    )
    def test_an_entry_without_the_key_is_refused_before_anything_is_inserted(
        self, db_session, collection: str, key: str
    ) -> None:
        from db.models import Candidate

        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        del seed[collection][0][key]
        fresh, engine = _fresh_session()
        try:
            with pytest.raises(ValueError, match=f"has no {key}"):
                import_seed(fresh, seed)
            assert fresh.query(Candidate).count() == 0
        finally:
            fresh.close()
            engine.dispose()

    def test_every_nameless_entry_is_in_the_one_message(self, db_session) -> None:
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        school = seed["educations"][0]
        seed["educations"] = [school, {**school, "id": 8, "institution": ""}]
        seed["experiences"][0]["company"] = ""
        with pytest.raises(ValueError) as err:
            validate_seed(seed)
        assert "education entry 2 (id 8) has no institution" in str(err.value)
        assert "education entry 1" not in str(err.value)
        assert "work entry 1" in str(err.value)


class TestLoadSeed:
    def test_load_seed_reads_and_validates(self, tmp_path: Path, db_session) -> None:
        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        p = tmp_path / "seed.json"
        p.write_text(json.dumps(seed), encoding="utf-8")
        loaded = load_seed(p)
        assert loaded["candidate_username"] == "alex"

    def test_load_seed_rejects_drift(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.json"
        p.write_text(json.dumps({"seed_schema_version": 99}), encoding="utf-8")
        with pytest.raises(ValueError, match="seed_schema_version"):
            load_seed(p)

    def test_seeded_session_accepts_path(self, tmp_path: Path, db_session) -> None:
        from db.models import Candidate

        _seed_candidate(db_session)
        seed = export_seed(db_session, candidate_username="alex")
        p = tmp_path / "seed.json"
        p.write_text(json.dumps(seed), encoding="utf-8")
        with seeded_session(p) as (session, username):
            assert username == "alex"
            assert session.query(Candidate).count() == 1
