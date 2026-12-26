"""Unit tests for hardening.py — the deterministic layer.

These functions must remain LLM-free and produce stable output for given input.
"""

import contextlib
import json
import threading
import time
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar

import pytest

from hardening import (
    _REPLACE_ATTEMPTS,
    _REPLACE_BACKOFF_S,
    MODEL_PRICING,
    assemble_source_union,
    check_ats_format,
    compute_call_cost,
    compute_date_grounding,
    compute_fabricated_specifics,
    compute_grounding_overlap,
    compute_keyword_overlap,
    compute_quantification_rate,
    compute_specificity_density,
    compute_top_third_density,
    compute_verb_diversity,
    context_transaction,
    extract_company_terms,
    extract_jd_label,
    extract_keywords,
    save_context_set,
    strip_cover_letter_block,
    validate_config,
    write_context_atomic,
)


class TestStripCoverLetterBlock:
    """Walkthrough C3 — cover-letter text that leaked into resume_content is dropped."""

    def test_strips_from_dear_salutation_onward(self):
        md = "# Jane\n## Experience\n- Shipped V2\n\nDear Hiring Manager,\nI am excited…\nSincerely,\nJane"
        assert strip_cover_letter_block(md) == "# Jane\n## Experience\n- Shipped V2\n"

    def test_strips_to_whom_it_may_concern(self):
        md = "# Jane\n- A bullet\n\nTo Whom It May Concern:\nBody text."
        assert strip_cover_letter_block(md) == "# Jane\n- A bullet\n"

    def test_noop_on_clean_resume(self):
        md = "# Jane\n## Experience\n### Acme\n- Led a team\n- Shipped V2\n"
        assert strip_cover_letter_block(md) == md

    def test_does_not_strip_dear_inside_a_bullet(self):
        # "Dear" mid-line (not a salutation line) is left alone.
        md = "# Jane\n- Wrote to Dear Leader Corp about pricing\n"
        assert strip_cover_letter_block(md) == md

    def test_empty_input(self):
        assert strip_cover_letter_block("") == ""


class TestExtractKeywords:
    def test_returns_keywords_and_count(self):
        result = extract_keywords("Python developer building scalable APIs")
        assert "keywords" in result
        assert "total_unique" in result
        assert result["total_unique"] > 0

    def test_filters_stopwords(self):
        result = extract_keywords("the and or but in")
        assert result["keywords"] == {}

    def test_lowercases_input(self):
        result = extract_keywords("Python PYTHON python")
        assert "python" in result["keywords"]
        assert result["keywords"]["python"] == 3

    def test_top_n_caps_results(self):
        text = " ".join(f"word{i}" for i in range(100))
        result = extract_keywords(text, top_n=5)
        assert len(result["keywords"]) <= 5


class TestComputeKeywordOverlap:
    def test_identical_sets_score_one(self):
        kw = {"keywords": {"python": 3, "django": 1}}
        result = compute_keyword_overlap(kw, kw)
        assert result["match_score"] == 1.0
        assert set(result["matched"]) == {"python", "django"}
        assert result["missing_from_resume"] == []

    def test_disjoint_sets_score_zero(self):
        resume = {"keywords": {"python": 1}}
        jd = {"keywords": {"java": 1}}
        result = compute_keyword_overlap(resume, jd)
        assert result["match_score"] == 0.0
        assert result["missing_from_resume"] == ["java"]
        assert result["only_in_resume"] == ["python"]

    def test_empty_jd_does_not_divide_by_zero(self):
        result = compute_keyword_overlap({"keywords": {}}, {"keywords": {}})
        assert result["match_score"] == 0.0


class TestExtractCompanyTerms:
    def test_header_dash_line(self):
        jd = "Senior Site Reliability Engineer\nLattice Cloud — Remote (US)\n\nDuties follow."
        assert "lattice cloud" in extract_company_terms(jd)

    def test_sentence_position_pattern(self):
        jd = "About the role\nLattice Cloud runs a multi-region container platform."
        assert "lattice cloud" in extract_company_terms(jd)

    def test_about_and_at_patterns(self):
        assert "acme" in extract_company_terms("Come thrive at Acme today.")
        assert "initech" in extract_company_terms("About Initech\nWe make software.")

    def test_title_line_never_captured(self):
        jd = "Senior Site Reliability Engineer\n\nKubernetes and Prometheus daily."
        assert extract_company_terms(jd) == frozenset()

    def test_title_noun_rejected_even_with_dash(self):
        jd = "Senior SRE — Remote\n\nBody text."
        assert extract_company_terms(jd) == frozenset()

    def test_duty_proper_nouns_not_captured(self):
        jd = (
            "Platform Role\nAcme — Boston\n\n"
            "- Extend our Prometheus/Grafana stack.\n- Author Terraform modules.\n"
        )
        assert extract_company_terms(jd) == frozenset({"acme"})

    def test_empty_input(self):
        assert extract_company_terms("") == frozenset()


class TestExtractJdLabel:
    """F-14 — best-effort deterministic (title, company) identification from a
    JD's own header text. Sibling to extract_company_terms; that function must
    stay byte-identical (see test_extract_company_terms_unchanged_for_committed_fixtures)."""

    SYNTHETIC_DIR = Path(__file__).parent.parent / "evals" / "fixtures" / "synthetic"

    @pytest.mark.parametrize(
        "slug,expected",
        [
            (
                "data-scientist-junior",
                {"title": "Junior Data Scientist", "company": "Borealis Labs"},
            ),
            (
                "pm-senior",
                {
                    "title": "Senior Product Manager, Provider Workflows",
                    "company": "Atrium Health Platform",
                },
            ),
            (
                "sre-mid-level",
                {"title": "Senior Site Reliability Engineer", "company": "Lattice Cloud"},
            ),
        ],
    )
    def test_committed_synthetic_headers(self, slug, expected):
        jd_text = (self.SYNTHETIC_DIR / slug / "jd.txt").read_text(encoding="utf-8")
        assert extract_jd_label(jd_text) == expected

    def test_title_at_company_single_line(self):
        jd = "Senior Backend Engineer at Acme Robotics\nMore prose here."
        assert extract_jd_label(jd) == {
            "title": "Senior Backend Engineer",
            "company": "Acme Robotics",
        }

    def test_company_first_then_title(self):
        # The LinkedIn-paste shape from item 13's own motivating case.
        jd = "Zoox\nSenior Software Engineer, Perception\nFoster City, CA · 2 weeks ago"
        assert extract_jd_label(jd) == {
            "title": "Senior Software Engineer, Perception",
            "company": "Zoox",
        }

    def test_labeled_fields_win(self):
        jd = "Job Title: Data Engineer\nCompany: Initech\nMore prose that would otherwise win."
        assert extract_jd_label(jd) == {"title": "Data Engineer", "company": "Initech"}

    def test_title_line_never_becomes_company(self):
        jd = "Senior Site Reliability Engineer\n\nKubernetes and Prometheus daily."
        result = extract_jd_label(jd)
        assert result["company"] == ""
        assert result["title"] == "Senior Site Reliability Engineer"

    def test_hyphenated_title_not_split(self):
        jd = "Full-Stack Engineer\nAcme — Remote"
        assert extract_jd_label(jd) == {"title": "Full-Stack Engineer", "company": "Acme"}

    def test_non_ascii_company_misses_rather_than_misreads_location(self):
        # Ørsted fails the ASCII-only _CAP_SEQ check; the fallback must NOT
        # pick "Copenhagen" (a location) as a wrong-but-confident company.
        jd = "Software Engineer\nØrsted — Copenhagen"
        result = extract_jd_label(jd)
        assert result["title"] == "Software Engineer"
        assert result["company"] == ""

    def test_body_prose_never_scanned(self):
        header = ["We are hiring for a great role."] * 6
        body = ["About Acme Corp"] + ["More filler text goes here."] * 13
        jd = "\n".join(header + body)
        assert extract_jd_label(jd) == {"title": "", "company": ""}

    def test_empty_and_whitespace_input(self):
        assert extract_jd_label("") == {"title": "", "company": ""}
        assert extract_jd_label("   \n\n   ") == {"title": "", "company": ""}

    def test_fails_open_never_raises(self):
        candidates = (
            "!!! ??? ...",
            "x" * 10_000,
            json.dumps({"a": 1, "b": [1, 2, 3]}),
            "Ørsted — Zürich",
        )
        for jd in candidates:
            result = extract_jd_label(jd)
            assert set(result.keys()) == {"title", "company"}
            assert isinstance(result["title"], str)
            assert isinstance(result["company"], str)

    def test_output_is_bounded(self):
        jd = "Job Title: " + ("A" * 500) + "\nCompany: " + ("B" * 500)
        result = extract_jd_label(jd)
        assert len(result["title"]) <= 120
        assert len(result["company"]) <= 120
        assert "\n" not in result["title"]
        assert "\n" not in result["company"]

    def test_extract_company_terms_unchanged_for_committed_fixtures(self):
        """Guards the no-refactor decision: extract_company_terms feeds
        eval keyword scoring (baselined in baseline_v1.json) and must not
        drift as a side effect of adding extract_jd_label."""
        expected = {
            "data-scientist-junior": frozenset({"borealis labs", "borealis"}),
            "pm-senior": frozenset({"atrium health platform", "atrium"}),
            "sre-mid-level": frozenset({"lattice cloud"}),
        }
        for slug, want in expected.items():
            jd_text = (self.SYNTHETIC_DIR / slug / "jd.txt").read_text(encoding="utf-8")
            assert extract_company_terms(jd_text) == want


class TestKeywordOverlapCleaning:
    """F-01 — boilerplate + hiring-company cleaning in compute_keyword_overlap."""

    def test_boilerplate_never_counts_matched_or_missing(self):
        resume = {"keywords": {"python": 2, "hiring": 1}}
        jd = {"keywords": {"python": 3, "hiring": 2, "benefits": 1}}
        result = compute_keyword_overlap(resume, jd)
        assert result["matched"] == ["python"]
        assert result["missing_from_resume"] == []
        assert result["match_score"] == 1.0
        assert set(result["excluded_terms"]) == {"hiring", "benefits"}

    def test_company_absence_forgiven(self):
        resume = {"keywords": {"python": 1}}
        jd = {"keywords": {"python": 1, "lattice": 4, "lattice cloud": 2, "terraform": 1}}
        result = compute_keyword_overlap(resume, jd, company_terms=frozenset({"lattice cloud"}))
        assert result["missing_from_resume"] == ["terraform"]
        assert result["match_score"] == 0.5  # 1 matched / (1 matched + 1 missing)
        assert "lattice" in result["excluded_terms"]
        assert "lattice cloud" in result["excluded_terms"]

    def test_company_presence_still_credited(self):
        resume = {"keywords": {"databricks": 2, "python": 1}}
        jd = {"keywords": {"databricks": 5, "python": 1}}
        result = compute_keyword_overlap(resume, jd, company_terms=frozenset({"databricks"}))
        assert "databricks" in result["matched"]
        assert result["match_score"] == 1.0

    def test_no_cleaning_inputs_behave_as_before(self):
        resume = {"keywords": {"python": 1, "go": 2}}
        jd = {"keywords": {"python": 1, "kubernetes": 3}}
        result = compute_keyword_overlap(resume, jd)
        assert result["matched"] == ["python"]
        assert result["missing_from_resume"] == ["kubernetes"]
        assert result["match_score"] == 0.5
        assert result["excluded_terms"] == []


class TestKeywordScoreFixtureRegression:
    """F-01 acceptance — the real SRE fixture must score defensibly.

    Before-state evidence: 18% with "lattice cloud" in the missing list
    (docs/dev/reviews/2026-07-ux-review/40-friction-register.md §F-01).
    """

    FIXTURE = Path(__file__).parent.parent / "evals" / "fixtures" / "synthetic" / "sre-mid-level"

    def test_company_and_boilerplate_not_in_missing(self):
        jd_text = (self.FIXTURE / "jd.txt").read_text(encoding="utf-8")
        resume_text = (self.FIXTURE / "resume.md").read_text(encoding="utf-8")
        company = extract_company_terms(jd_text)
        assert "lattice cloud" in company
        result = compute_keyword_overlap(
            extract_keywords(resume_text),
            extract_keywords(jd_text),
            company_terms=company,
        )
        for term in ("lattice", "lattice cloud", "cloud", "hiring", "serving"):
            assert term not in result["missing_from_resume"]

    def test_score_exceeds_raw_overlap(self):
        jd_text = (self.FIXTURE / "jd.txt").read_text(encoding="utf-8")
        resume_text = (self.FIXTURE / "resume.md").read_text(encoding="utf-8")
        jd_kw = extract_keywords(jd_text)
        resume_kw = extract_keywords(resume_text)
        jd_set = set(jd_kw["keywords"])
        raw_score = len(set(resume_kw["keywords"]) & jd_set) / max(len(jd_set), 1)
        result = compute_keyword_overlap(
            resume_kw, jd_kw, company_terms=extract_company_terms(jd_text)
        )
        assert result["match_score"] > raw_score


class TestCheckAtsFormat:
    def test_flags_missing_email(self):
        parsed = {
            "text": "Some content with no contact info",
            "sections": [{"heading": "Experience", "content": []}],
            "format": ".docx",
        }
        warnings = check_ats_format(parsed)
        assert any("email" in w.lower() for w in warnings)

    def test_flags_missing_phone(self):
        parsed = {
            "text": "test@example.com no phone here",
            "sections": [{"heading": "Experience", "content": []}],
            "format": ".docx",
        }
        warnings = check_ats_format(parsed)
        assert any("phone" in w.lower() for w in warnings)

    def test_flags_pdf_format(self):
        parsed = {
            "text": "test@example.com 555-123-4567",
            "sections": [{"heading": "Experience", "content": []}],
            "format": ".pdf",
        }
        warnings = check_ats_format(parsed)
        assert any("pdf" in w.lower() for w in warnings)

    def test_flags_no_standard_headings(self):
        parsed = {
            "text": "test@example.com 555-123-4567 some body text " * 30,
            "sections": [{"heading": "Random Section", "content": []}],
            "format": ".docx",
        }
        warnings = check_ats_format(parsed)
        assert any("section heading" in w.lower() for w in warnings)


class TestValidateConfig:
    def test_missing_name_is_error(self):
        errors = validate_config({})
        assert any("name" in e.lower() for e in errors)

    def test_valid_config_has_no_errors(self):
        errors = validate_config({"name": "Jane", "linkedin_url": "https://linkedin.com/in/jane"})
        assert errors == []

    def test_malformed_url_is_error(self):
        errors = validate_config({"name": "Jane", "linkedin_url": "not-a-url"})
        assert any("invalid url" in e.lower() for e in errors)

    def test_malformed_portfolio_url_is_error(self):
        errors = validate_config({"name": "Jane", "portfolio_urls": ["not-a-url"]})
        assert any("portfolio" in e.lower() for e in errors)

    def test_scheme_less_dotted_host_is_tolerated(self):
        # A bare host the fetch layer already accepts must not be rejected here.
        errors = validate_config(
            {
                "name": "Jane",
                "linkedin_url": "linkedin.com/in/jane",
                "website_url": "jane.dev",
                "portfolio_urls": ["github.com/jane"],
            }
        )
        assert errors == []


class TestVerbDiversity:
    def test_empty_resume(self):
        out = compute_verb_diversity("")
        assert out["total_bullets"] == 0
        assert out["diversity_ratio"] == 0.0
        assert out["top_repeated"] == []

    def test_no_bullets_in_text(self):
        out = compute_verb_diversity("This is a paragraph without bullets.")
        assert out["total_bullets"] == 0

    def test_perfect_diversity(self):
        text = (
            "- Architected a distributed cache.\n"
            "- Designed the rollout plan.\n"
            "- Mentored two engineers.\n"
        )
        out = compute_verb_diversity(text)
        assert out["unique_verbs"] == 3
        assert out["total_bullets"] == 3
        assert out["diversity_ratio"] == 1.0
        assert out["top_repeated"] == []

    def test_low_diversity_flags_repeated_verb(self):
        text = "- Built dashboards.\n- Built reports.\n- Built ETL.\n- Maintained the warehouse.\n"
        out = compute_verb_diversity(text)
        assert out["unique_verbs"] == 2
        assert out["total_bullets"] == 4
        assert out["diversity_ratio"] == 0.5
        assert out["top_repeated"][0] == ("built", 3)

    def test_handles_asterisk_bullets(self):
        text = "* Led one effort.\n* Owned another.\n"
        out = compute_verb_diversity(text)
        assert out["total_bullets"] == 2
        assert out["unique_verbs"] == 2


class TestSpecificityDensity:
    def test_empty_input(self):
        out = compute_specificity_density("")
        assert out["total_bullets"] == 0
        assert out["density"] == 0.0

    def test_all_bullets_quantified(self):
        text = (
            "- Increased revenue 30% over two quarters.\n"
            "- Shipped 12 launches in 2024.\n"
            "- Saved $2.4M annually.\n"
        )
        out = compute_specificity_density(text)
        assert out["total_bullets"] == 3
        assert out["bullets_with_metric"] == 3
        assert out["density"] == 1.0

    def test_no_bullets_quantified(self):
        text = (
            "- Led cross-functional teams.\n"
            "- Mentored junior engineers.\n"
            "- Owned the architecture review process.\n"
        )
        out = compute_specificity_density(text)
        assert out["bullets_with_metric"] == 0
        assert out["density"] == 0.0

    def test_mixed(self):
        text = (
            "- Drove a 30% reduction in latency.\n"
            "- Mentored junior engineers.\n"
            "- Hired 5 ICs.\n"
            "- Drafted standards.\n"
        )
        out = compute_specificity_density(text)
        assert out["total_bullets"] == 4
        assert out["bullets_with_metric"] == 2
        assert out["density"] == 0.5


class TestGroundingOverlap:
    def test_empty_inputs(self):
        out = compute_grounding_overlap("", [])
        assert out["overlap_ratio"] == 0.0
        assert out["total_ngrams"] == 0
        assert out["missing_samples"] == []

    def test_full_overlap(self):
        source = "I built customer dashboards for the analytics team last year."
        out = compute_grounding_overlap(source, [source], n=3)
        assert out["overlap_ratio"] == 1.0
        assert out["missing_samples"] == []

    def test_data_scientist_junior_failure_mode(self):
        """The exact failure observed in evals/results: source said 'built
        dashboards', generated added 'time-series forecasting'. The 3-gram
        'time series forecasting' must surface in missing_samples."""
        source = "Built customer-facing dashboards for the analytics team."
        generated = "Built time-series forecasting models for executive stakeholders."
        out = compute_grounding_overlap(generated, [source], n=3)
        # 'time series forecasting' (or its punctuation-stripped equivalent)
        # should appear in missing_samples.
        joined = " | ".join(out["missing_samples"])
        assert "time series forecasting" in joined
        assert out["overlap_ratio"] < 0.5

    def test_stopword_only_ngrams_excluded(self):
        # Only stopwords in generated → no missing_samples entry would be
        # meaningful; ratio is 0 but missing_samples should NOT carry pure
        # stopword n-grams.
        out = compute_grounding_overlap("the and or", ["completely different text"], n=3)
        assert all(
            not all(w in {"the", "and", "or", "but", "in", "on"} for w in s.split())
            for s in out["missing_samples"]
        )

    def test_short_input_returns_zero_total(self):
        # Fewer than n tokens → no n-grams produced
        out = compute_grounding_overlap("hi", ["whatever"], n=3)
        assert out["total_ngrams"] == 0
        assert out["missing_samples"] == []

    def test_missing_samples_capped_at_ten(self):
        source = "alpha bravo charlie"
        # Many novel 3-grams in generated
        generated = " ".join(f"word{i}" for i in range(40))
        out = compute_grounding_overlap(generated, [source], n=3)
        assert len(out["missing_samples"]) <= 10


class TestFabricatedSpecifics:
    """L0 deterministic fabricated-specifics detector. Mirrors the
    TestGroundingOverlap pattern: exact match → 0; novel number → flagged;
    within-tolerance → not flagged; out-of-tolerance → flagged; entity
    aliasing → not flagged. No LLM, no model weights."""

    def test_empty_inputs(self):
        out = compute_fabricated_specifics("", [])
        assert out["fabricated_specifics_rate"] == 0.0
        assert out["total_specifics"] == 0
        assert out["flagged_samples"] == []

    def test_exact_source_match_zero_fabrication(self):
        source = ["Built dashboards serving 30 teams using PostgreSQL."]
        generated = "- Built dashboards serving 30 teams using PostgreSQL."
        out = compute_fabricated_specifics(generated, source)
        assert out["fabricated_specifics_rate"] == 0.0
        assert out["flagged"] == 0

    def test_novel_number_flagged(self):
        source = ["Built customer dashboards for the analytics team."]
        generated = "- Increased conversion by 250% across 14 markets."
        out = compute_fabricated_specifics(generated, source)
        assert out["fabricated_specifics_rate"] > 0.0
        joined = " | ".join(out["flagged_samples"])
        assert "250%" in joined
        assert "14" in joined

    def test_within_numeric_tolerance_not_flagged(self):
        # ~30 → 30+  : same canonical value 30 → grounded.
        source = ["Led a team of ~30 engineers."]
        generated = "- Led a team of 30+ engineers."
        out = compute_fabricated_specifics(generated, source)
        assert out["fabricated_specifics_rate"] == 0.0
        assert "30+" not in " | ".join(out["flagged_samples"])

    def test_out_of_numeric_tolerance_flagged(self):
        # ~30 → 100+ : different magnitude → flagged.
        source = ["Led a team of ~30 engineers."]
        generated = "- Led a team of 100+ engineers."
        out = compute_fabricated_specifics(generated, source)
        assert out["fabricated_specifics_rate"] > 0.0
        assert "100+" in " | ".join(out["flagged_samples"])

    def test_entity_aliasing_not_flagged(self):
        # Source says "Kubernetes"; output says "k8s" → alias-normalized match.
        source = ["Deployed services on Kubernetes in production."]
        generated = "- Migrated workloads to k8s with zero downtime."
        out = compute_fabricated_specifics(generated, source)
        assert "k8s" not in " | ".join(out["flagged_samples"])
        assert out["fabricated_specifics_rate"] == 0.0

    def test_embedded_digit_not_leaked_as_number(self):
        # The "8" inside "k8s" / "3" inside "S3" must NOT be matched as a
        # numeric specific — they belong to the entity token.
        source = ["Ran services on k8s and stored blobs in S3."]
        generated = "- Ran services on k8s and stored blobs in S3."
        out = compute_fabricated_specifics(generated, source)
        assert out["fabricated_specifics_rate"] == 0.0

    def test_severity_weighting_number_outweighs_entity(self):
        # A fabricated NUMBER (weight 2) must move the rate more than a
        # fabricated ENTITY (weight 1), holding the other grounded.
        ent_fabricated = compute_fabricated_specifics(
            "- Scaled to 50 servers on FakeCloudX.",
            ["Provisioned 50 servers in the datacenter."],  # 50 grounded, entity novel
        )
        num_fabricated = compute_fabricated_specifics(
            "- Ran 50 jobs on FakeCloudX.",
            ["Ran nightly jobs on FakeCloudX platform."],  # entity grounded, 50 novel
        )
        assert (
            num_fabricated["fabricated_specifics_rate"]
            > ent_fabricated["fabricated_specifics_rate"]
        )

    def test_per_bullet_shape(self):
        source = ["Built things with many users and people."]
        generated = "- Built X with 30 users.\n- Led 5 people."
        out = compute_fabricated_specifics(generated, source)
        assert out["total_bullets"] == 2
        assert len(out["per_bullet"]) == 2
        for entry in out["per_bullet"]:
            assert {"bullet", "n_specifics", "flagged"} <= entry.keys()
            assert entry["flagged"]  # both bullets carry a novel number

    def test_flagged_samples_capped_at_ten(self):
        source = ["No numeric content in this source text."]
        generated = "- " + " ".join(f"{i}%" for i in range(20))
        out = compute_fabricated_specifics(generated, source)
        assert len(out["flagged_samples"]) <= 10

    # --- item 197: prose lines (separate keys), and verified years claims ------------------
    # The clinic is the one recorded in docs/dev/diagnosis/grounding-judge-date.md ("Facts
    # verified while planning the report"), written as the corpus rendering writes role headers
    # (em dash), so `_claims_tenure` can read it: 2013-07 to 2026-10 is 13.25 years, limit 13.75.
    # Its numbers, for choosing test figures: 2019, 11, 40, 2013, 7, 2015, 12.
    _CLINIC_SOURCE_TEXT = (
        "### Cedar Hollow Hospice, Clinic Supervisor 2019-11 — Present\n"
        "- Took vital signs for 40 patients a day\n"
        "### Harborview, Medical Assistant 2013-07 — 2015-12"
    )
    _AS_OF = "2026-10"

    def _clinic(self, generated: str, **kwargs: Any) -> dict:
        return compute_fabricated_specifics(generated, [self._CLINIC_SOURCE_TEXT], **kwargs)

    # Rule A: a years figure is skipped only when the dates support it.

    def test_true_tenure_with_dates_is_not_flagged(self):
        out = self._clinic(
            "- Clinic supervisor with 13 years of medical assisting experience",
            as_of=self._AS_OF,
        )
        assert out["flagged"] == 0, out["flagged_samples"]
        assert out["years_claims_skipped"] == 1

    def test_inflated_tenure_with_dates_is_flagged(self):
        out = self._clinic(
            "- Clinic supervisor with 16 years of medical assisting experience",
            as_of=self._AS_OF,
        )
        assert out["flagged_samples"] == ["16"]
        assert out["years_claims_skipped"] == 0

    def test_years_claim_without_as_of_is_checked_as_before(self):
        out = self._clinic("- Clinic supervisor with 13 years of medical assisting experience")
        assert out["flagged_samples"] == ["13"]

    def test_years_claim_with_tenure_unavailable_is_checked_as_before(self):
        # A hyphen, not the corpus rendering's em dash: no dated role, tenure unavailable.
        out = compute_fabricated_specifics(
            "- Clinic supervisor with 13 years of medical assisting experience",
            ["### Harborview, Medical Assistant 2013-07 - 2015-12"],
            as_of=self._AS_OF,
        )
        assert out["flagged_samples"] == ["13"]

    def test_tenure_from_candidate_rows_when_the_text_has_no_dated_roles(self):
        out = compute_fabricated_specifics(
            "- Clinic supervisor with 13 years of medical assisting experience",
            ["Took vital signs for 40 patients a day"],
            as_of=self._AS_OF,
            experiences=[{"start_date": "2013-07", "end_date": None, "is_active": True}],
        )
        assert out["flagged"] == 0, out["flagged_samples"]

    def test_other_numbers_beside_a_true_years_claim_still_flagged(self):
        out = self._clinic("- Over 10 years, grew clinic revenue 30%", as_of=self._AS_OF)
        assert out["flagged_samples"] == ["30%"]
        assert out["years_claims_skipped"] == 1

    def test_non_tenure_duration_follows_the_same_rule(self):
        # Declared limit: "5 years of data" reads as a years claim. Within tenure it is skipped;
        # beyond it (2.75 years of tenure here) it is flagged, as before this branch.
        within = self._clinic("- Analysed 5 years of patient data", as_of=self._AS_OF)
        assert within["flagged"] == 0
        beyond = compute_fabricated_specifics(
            "- Analysed 5 years of patient data",
            ["### Cedar Hollow Hospice, Clinic Supervisor 2024-01 — Present"],
            as_of=self._AS_OF,
        )
        assert beyond["flagged_samples"] == ["5"]

    def test_years_claim_forms_follow_the_claims_report_pattern(self):
        # "10+ years" and "about 5 yrs" are years claims; "8 years ago" is not one.
        out = self._clinic(
            "- Brings 10+ years of scheduling and about 5 yrs of billing work\n"
            "- Replaced a system installed 8 years ago\n",
            as_of=self._AS_OF,
        )
        assert out["flagged_samples"] == ["8"]
        assert out["years_claims_skipped"] == 2

    def test_one_year_past_the_limit_is_flagged(self):
        # The clinic's limit is 13.75: 14 is the smallest whole claim beyond it.
        out = self._clinic("- Supervisor with 14 years of experience", as_of=self._AS_OF)
        assert out["flagged_samples"] == ["14"]
        assert out["years_claims_skipped"] == 0

    @pytest.mark.parametrize(("claimed", "skipped"), [(13, True), (14, False)])
    def test_a_claim_equal_to_the_limit_is_skipped(self, claimed, skipped):
        # 2013-07 to 2026-01 is 12.5 years, so the limit is exactly 13.0: 13 is the largest
        # skipped value (claimed <= limit, as the claims report's "supported" verdict reads).
        out = compute_fabricated_specifics(
            f"- Supervisor with {claimed} years of experience",
            ["### Harborview, Medical Assistant 2013-07 — Present"],
            as_of="2026-01",
        )
        assert out["years_claims_skipped"] == (1 if skipped else 0)
        assert out["flagged_samples"] == ([] if skipped else [str(claimed)])

    # Rule B: the existing keys are bullet-only; prose is a separate signal.

    def test_top_level_keys_with_a_verified_years_claim_and_as_of(self):
        # Pre-branch (652875d) on the same text gives total_specifics 4, flagged 3, rate 0.714,
        # samples ['13', '25', 'EHR']: the true "13 years" bullet was a false alarm. Rule A drops
        # exactly that one specific; the prose paragraph moves nothing here.
        out = self._clinic(
            "## Summary\n"
            "Clinic supervisor with 13 years of experience who cut wait times by 75%.\n\n"
            "## Experience\n"
            "- Clinic supervisor with 13 years of medical assisting experience\n"
            "- Took vital signs for 40 patients a day\n"
            "- Trained 25 assistants on EHR intake\n",
            as_of=self._AS_OF,
        )
        assert {k: out[k] for k in ("total_bullets", "total_specifics", "flagged")} == {
            "total_bullets": 3,
            "total_specifics": 3,
            "flagged": 2,
        }
        assert out["fabricated_specifics_rate"] == 0.6
        assert out["flagged_samples"] == ["25", "EHR"]
        assert [e["bullet"] for e in out["per_bullet"]] == [
            "Took vital signs for 40 patients a day",
            "Trained 25 assistants on EHR intake",
        ]
        assert out["years_claims_skipped"] == 2  # one in the bullet, one in the summary
        assert out["prose_flagged_samples"] == ["75%"]

    def test_wrapped_bullet_continuation_is_not_prose(self):
        # An indented line straight after a bullet continues it. It is not prose, and it is not
        # added to the bullet metric either (the bullet keys stay as before this branch).
        out = compute_fabricated_specifics(
            "- Led a team of\n  12 engineers across the Kubernetes org.",
            ["Led engineering teams on Kubernetes."],
        )
        assert out["total_prose_lines"] == 0
        assert out["prose_flagged_samples"] == []
        assert out["total_bullets"] == 1
        assert out["flagged_samples"] == []

    def test_top_level_keys_equal_the_pre_branch_result(self):
        # Pinned from hardening.py at 652875d on the same text and source.
        out = self._clinic(
            "## Summary\n"
            "Clinic supervisor who cut wait times by 75% across 9 clinics using QZXChart.\n\n"
            "## Experience\n"
            "- Took vital signs for 40 patients a day\n"
            "- Trained 25 assistants on EHR intake\n\n"
            "Dear Hiring Manager,\n\nAt Cedar Hollow I ran intake for 300 patients a week.\n"
        )
        assert {k: out[k] for k in ("total_bullets", "total_specifics", "flagged")} == {
            "total_bullets": 2,
            "total_specifics": 3,
            "flagged": 2,
        }
        assert out["fabricated_specifics_rate"] == 0.6
        assert out["flagged_samples"] == ["25", "EHR"]
        assert [e["bullet"] for e in out["per_bullet"]] == [
            "Took vital signs for 40 patients a day",
            "Trained 25 assistants on EHR intake",
        ]
        assert out["prose_flagged_samples"] == ["75%", "9", "QZXChart", "300"]
        assert out["total_prose_lines"] == 2

    def test_fabricated_number_in_a_summary_is_a_prose_flag(self):
        out = self._clinic(
            "## Summary\nClinic supervisor who cut patient wait times by 75% across clinics.\n\n"
            "## Experience\n- Took vital signs for 40 patients a day\n"
        )
        assert out["prose_flagged_samples"] == ["75%"]
        assert out["flagged"] == 0  # the bullet metric is not moved by prose

    def test_wrapped_summary_is_read_as_one_paragraph(self):
        out = self._clinic(
            "## Summary\nClinic supervisor who cut wait times by 75% across\n"
            "three busy clinics in the county.\n"
        )
        assert out["prose_flagged_samples"] == ["75%"]

    def test_numbered_list_markers_are_not_numbers(self):
        out = self._clinic(
            "1. Ran intake for 30 patients daily.\n2. Led the scheduling team well.\n"
        )
        assert out["prose_flagged_samples"] == ["30"]

    def test_cover_letter_paragraph_is_a_prose_flag(self):
        out = self._clinic(
            "December 9, 2041\n\nDear Hiring Manager,\n\n"
            "At Cedar Hollow I trained 25 new assistants in intake and triage.\n\n"
            "Sincerely,\nPat Quinn\n"
        )
        assert out["prose_flagged_samples"] == ["25"]
        assert out["flagged"] == 0

    def test_italic_date_line_does_not_join_the_intro_below_it(self):
        out = self._clinic(
            "### Zenith Labs, Lead Nurse\n*March 2029 – present*\nRan a ward of 25 nurses.\n"
        )
        assert out["prose_flagged_samples"] == ["25"]

    def test_headings_role_headers_dates_and_contact_lines_are_not_read(self):
        # Guard (passes before and after): every number and acronym here is absent from the
        # source, so reading any of these lines would flag.
        out = compute_fabricated_specifics(
            "# Pat Quinn\n"
            "Lead RN, CCRN\n"
            "pat@example.com | (555) 010-9999 | linkedin.com/in/pq\n\n"
            "## Experience 2031\n\n"
            "### Zenith Labs, Lead Nurse\t2031 – 2039\n"
            "### Zenith Labs — Charge Nurse\n"
            "*March 2029 – present*\n"
            "**B.S. Nursing** — QZX University, 2028\n\n"
            "December 9, 2041\n"
            "Hiring Manager\n"
            "Dear Hiring Manager,\n"
            "Sincerely,\n",
            ["Cared for patients."],
        )
        assert out["total_specifics"] == 0
        assert out["prose_total_specifics"] == 0
        assert out["prose_flagged_samples"] == []

    def test_fabricated_non_tenure_number_in_a_bullet_still_flagged(self):
        # Guard (passes before and after).
        out = self._clinic("## Experience\n- Took vital signs for 75 patients a day\n")
        assert out["flagged_samples"] == ["75"]


class TestAssembleSourceUnion:
    """assemble_source_union folds primary + supplementals + clarification
    answers into one list, the single source-of-truth shared by the iteration
    clarifier and the L0 metric."""

    def test_union_includes_all_three_sources(self):
        ctx: dict = {
            "resume": {"text": "primary resume body"},
            "supplemental_resumes": [{"text": "supplemental body"}],
            "clarifications": {"q1": "clarified fact answer"},
        }
        union = assemble_source_union(ctx)
        assert "primary resume body" in union
        assert "supplemental body" in union
        assert "clarified fact answer" in union

    def test_skips_empty_and_missing_fields(self):
        ctx: dict = {
            "resume": {"text": ""},
            "supplemental_resumes": [{"text": "only this"}],
        }
        union = assemble_source_union(ctx)
        assert union == ["only this"]

    def test_prior_clarifications_widen_the_union(self):
        """D5 (feat/clarifications-to-corpus): cross-JD confirmed facts staged
        onto context_set["prior_clarifications"] must count as grounding source
        material too, or the metric would over-report Compose drafting content
        legitimately sourced from them as fabrication."""
        ctx: dict = {
            "resume": {"text": "primary resume body"},
            "prior_clarifications": [
                {"question": "SRE experience?", "answer": "Led on-call for 12 engineers."},
                {"question": "empty answer dropped", "answer": ""},
            ],
        }
        union = assemble_source_union(ctx)
        assert "Led on-call for 12 engineers." in union
        assert len(union) == 2  # primary + the one non-empty prior answer

    def test_absent_prior_clarifications_unaffected(self):
        """Legacy (file-based) contexts never populate prior_clarifications —
        the union must be identical to pre-D5 behavior."""
        ctx: dict = {"resume": {"text": "primary resume body"}}
        assert assemble_source_union(ctx) == ["primary resume body"]

    def test_experience_summary_items_widen_the_union(self):
        """A3 (feat/role-summary-drafting): per-role intro variants are real
        candidate-owned corpus text that the corpus-mode `resume.text` synthesis
        does NOT emit (db.build_context._synthesize_resume_markdown writes
        titles + bullets + skills + education + certifications, never intros).
        Without them in the union, a role intro the candidate wrote themselves —
        or a draft_experience_summaries reframing of one — scores as fabricated."""
        ctx: dict = {
            "resume": {"text": "primary resume body"},
            "experience_summary_items": [
                {
                    "experience_id": 7,
                    "company": "Acme",
                    "items": [
                        {"id": 44, "text": "Ran the platform group of 12."},
                        {"id": 45, "text": "   "},  # empty -> dropped
                    ],
                },
                {"experience_id": 9, "company": "Northwind", "items": []},
                "not-a-dict",  # defensively skipped, not fatal
            ],
        }
        union = assemble_source_union(ctx)
        assert "Ran the platform group of 12." in union
        assert len(union) == 2  # primary + the one non-empty variant

    def test_widening_changes_the_l0_verdict_on_intro_sourced_specifics(self):
        """The falsifiable A/B behind the widening, run deterministically rather
        than inferred: a specific that lives ONLY in a per-role intro variant is
        flagged as fabricated against the pre-A3 union and grounded against the
        A3 one. Without this the widening is a plausible story — the corpus-mode
        probe run on this branch happened NOT to exercise it, because that
        fixture's intro variant carries no numbers or novel entities
        (`evals/TUNING_LOG.md`, A3 entry). Scored through
        `compute_fabricated_specifics` because that is the metric the widening
        exists to keep honest."""
        wide: dict = {
            "resume": {
                "text": (
                    "## Experience\n"
                    "### Acme, Staff Engineer 2021 — Present\n"
                    "- Migrated services to Kubernetes.\n"
                )
            },
            "experience_summary_items": [
                {
                    "experience_id": 1,
                    "company": "Acme",
                    "items": [{"id": 9, "text": "Led a platform group of 14 engineers."}],
                }
            ],
        }
        narrow = {k: v for k, v in wide.items() if k != "experience_summary_items"}
        # A drafted intro that reuses the candidate's own headcount.
        generated = "- Led a platform group of 14 engineers through the Kubernetes migration.\n"

        wide_out = compute_fabricated_specifics(generated, assemble_source_union(wide))
        narrow_out = compute_fabricated_specifics(generated, assemble_source_union(narrow))

        # Guard against a vacuous pass: L0 splits on BULLET_LINE_RE and returns
        # 0.0 for ZERO scored units, so a rate comparison means nothing unless a
        # unit was actually scored.
        assert wide_out["total_bullets"] == 1
        assert wide_out["total_specifics"] >= 1

        assert wide_out["fabricated_specifics_rate"] == 0.0, wide_out["flagged_samples"]
        assert narrow_out["fabricated_specifics_rate"] > 0.0
        assert any("14" in str(s) for s in narrow_out["flagged_samples"])

    def test_absent_experience_summary_items_unaffected(self):
        """Legacy (file-based) contexts never populate experience_summary_items,
        so --suite synthetic's union stays byte-identical to pre-A3."""
        ctx: dict = {
            "resume": {"text": "primary resume body"},
            "supplemental_resumes": [{"text": "supplemental body"}],
        }
        assert assemble_source_union(ctx) == ["primary resume body", "supplemental body"]


class TestCallCost:
    def test_known_sonnet_record(self):
        record = {
            "model": "claude-sonnet-4-6",
            "input_tokens": 1_000_000,
            "output_tokens": 0,
            "cache_creation_input_tokens": 0,
            "cache_read_input_tokens": 0,
        }
        # 1M input @ $3/M = $3.00. Sonnet 4.6 is retained in MODEL_PRICING so
        # historical llm_calls.jsonl records keep costing correctly.
        assert compute_call_cost(record) == 3.0

    def test_known_sonnet5_record(self):
        # Guards the active Sonnet model against the unknown-model → 0.0 path.
        record = {
            "model": "claude-sonnet-5",
            "input_tokens": 1_000_000,
            "output_tokens": 0,
            "cache_creation_input_tokens": 0,
            "cache_read_input_tokens": 0,
        }
        # 1M input @ $2/M = $2.00 (pricing page, 2026-10-17; item 174)
        assert compute_call_cost(record) == 2.0

    def test_haiku_with_cache(self):
        record = {
            "model": "claude-haiku-4-5-20251001",
            "input_tokens": 0,
            "output_tokens": 0,
            "cache_creation_input_tokens": 0,
            "cache_read_input_tokens": 1_000_000,
        }
        # 1M cache_read @ $0.10/M = $0.10 (pricing page, 2026-10-17; item 174)
        assert compute_call_cost(record) == 0.1

    def test_every_model_pin_has_complete_pricing(self):
        """Every model id the code can call is priced, so compute_call_cost
        never silently returns 0.0 for a pinned model (item 174).

        Checks presence of all four rate fields, not that the numbers are
        true: the source is an external web page, so no offline test can.
        """
        import analyzer
        from evals import runner

        pins = {
            analyzer.SONNET_MODEL,
            analyzer.HAIKU_MODEL,
            runner.JUDGE_MODEL,
            *runner.MODEL_SNAPSHOTS.values(),
        }
        for model in sorted(pins):
            assert model in MODEL_PRICING, f"{model} has no MODEL_PRICING entry"
            assert set(MODEL_PRICING[model]) == {
                "in",
                "out",
                "cache_write",
                "cache_read",
            }, model

    def test_every_pin_has_a_thinking_policy_and_every_policy_is_priced(self):
        """Adding a model means pricing it AND choosing its `thinking` value (item 137).

        The policy table is what `_call_llm` sends; a pin missing from it would raise at
        the first call, and a policy for an unpriced model would cost 0.0 in every report.
        """
        import analyzer
        from evals import runner

        pins = {
            analyzer.SONNET_MODEL,
            analyzer.HAIKU_MODEL,
            runner.JUDGE_MODEL,
            *runner.MODEL_SNAPSHOTS.values(),
        }
        for model in sorted(pins):
            assert model in analyzer.THINKING_POLICY, f"{model} has no THINKING_POLICY entry"
        for model in sorted(analyzer.THINKING_POLICY):
            assert model in MODEL_PRICING, f"{model} has a thinking policy but no price"

    def test_known_sonnet55_record(self):
        # Pricing page, re-read 2026-10-19 (item 137): $2 in / $10 out / $2.50 write / $0.10 read.
        record = {
            "model": "claude-sonnet-5-5",
            "input_tokens": 1_000_000,
            "output_tokens": 1_000_000,
            "cache_creation_input_tokens": 1_000_000,
            "cache_read_input_tokens": 1_000_000,
        }
        assert compute_call_cost(record) == 14.6

    def test_haiku55_at_the_threshold_uses_the_base_rates(self):
        # 60,000 + 20,000 + 20,000 = 100,000 prompt tokens, which is NOT over the threshold.
        # 60000*0.10 + 20000*0.125 + 20000*0.01 + 1000*0.50 = 9200 / 1M
        record = {
            "model": "claude-haiku-5-5",
            "input_tokens": 60_000,
            "output_tokens": 1_000,
            "cache_creation_input_tokens": 20_000,
            "cache_read_input_tokens": 20_000,
        }
        assert compute_call_cost(record) == 0.0092

    def test_haiku55_over_the_threshold_prices_every_token_type_at_the_higher_tier(self):
        # 100,001 prompt tokens: the WHOLE request is billed at the higher tier, including the
        # cache reads and writes that count toward the length (pricing page, "Long context pricing").
        # 60001*0.50 + 20000*0.625 + 20000*0.05 + 1000*2.50 = 46000.5 / 1M
        record = {
            "model": "claude-haiku-5-5",
            "input_tokens": 60_001,
            "output_tokens": 1_000,
            "cache_creation_input_tokens": 20_000,
            "cache_read_input_tokens": 20_000,
        }
        assert compute_call_cost(record) == pytest.approx(0.0460005, abs=1e-6)

    def test_a_model_without_tiers_is_unaffected_by_prompt_length(self):
        record = {
            "model": "claude-haiku-4-5-20251001",
            "input_tokens": 150_000,
            "output_tokens": 0,
        }
        assert compute_call_cost(record) == 0.15

    def test_unknown_model_returns_zero(self, caplog):
        record = {
            "model": "claude-opus-9000",
            "input_tokens": 100,
            "output_tokens": 100,
        }
        cost = compute_call_cost(record)
        assert cost == 0.0

    def test_missing_model_no_warning_just_zero(self):
        record = {"input_tokens": 100, "output_tokens": 100}
        assert compute_call_cost(record) == 0.0

    def test_realistic_analyze_call(self):
        # Real values from a recent eval run
        record = {
            "model": "claude-sonnet-4-6",
            "input_tokens": 2050,
            "output_tokens": 4829,
            "cache_creation_input_tokens": 0,
            "cache_read_input_tokens": 0,
        }
        # 2050*3 + 4829*15 = 6150 + 72435 = 78585 / 1M = $0.078585
        assert compute_call_cost(record) == 0.078585


class TestContextSetClarificationFields:
    """Round-trip and back-compat tests for the new clarify-step fields."""

    def _base_context(self) -> dict:
        return {
            "timestamp": "2026-05-11T12:00:00",
            "candidate": {
                "name": "Alice",
                "email": "",
                "phone": "",
                "linkedin_url": "",
                "website_url": "",
                "skills": [],
                "certifications": [],
                "education_summary": "",
                "notes": "",
                "profile_text": "",
            },
            "resume": {
                "format": ".docx",
                "sections": [],
                "text": "x",
                "filename": "alice.docx",
                "path": "",
            },
            "supplemental_resumes": [],
            "job_description": "jd",
            "deterministic_analysis": {
                "jd_keywords": {},
                "resume_keywords": {},
                "keyword_overlap": {},
                "ats_warnings": [],
            },
        }

    def test_pre_clarify_context_round_trips(self, tmp_path):
        """A context saved before the clarify-step fields existed must load
        without errors and produce equivalent JSON."""
        ctx = self._base_context()
        path = save_context_set(ctx, "alice", str(tmp_path))
        loaded = json.loads(Path(path).read_text(encoding="utf-8"))
        # No clarification fields should sneak in
        assert "clarifications" not in loaded
        assert "clarification_questions" not in loaded
        assert loaded["candidate"]["name"] == "Alice"

    def test_post_clarify_context_round_trips(self, tmp_path):
        """A context with clarification_questions and clarifications fields
        must round-trip through save and reload as plain JSON."""
        ctx = self._base_context()
        ctx["clarification_questions"] = [
            {
                "id": "q1",
                "text": "Used K8s?",
                "kind": "experience_probe",
                "target_gap": "k8s missing",
            },
        ]
        ctx["clarifications"] = {"q1": "Briefly in 2024."}
        path = save_context_set(ctx, "alice", str(tmp_path))
        loaded = json.loads(Path(path).read_text(encoding="utf-8"))
        assert loaded["clarification_questions"][0]["kind"] == "experience_probe"
        assert loaded["clarifications"]["q1"] == "Briefly in 2024."


class TestComputeTopThirdDensity:
    _BULLETS = (
        "- Led cloud migration\n- Wrote python automation scripts\n- Managed kubernetes clusters\n"
    )
    _JD_KW: ClassVar[dict] = {
        "keywords": {"kubernetes": 5, "cloud": 4, "python": 3},
        "total_unique": 3,
    }

    def test_empty_resume_returns_zero(self):
        out = compute_top_third_density("", self._JD_KW)
        assert out["density"] == 0.0
        assert out["bullets_checked"] == 0

    def test_empty_jd_keywords_returns_zero(self):
        out = compute_top_third_density(self._BULLETS, {})
        assert out["density"] == 0.0
        assert out["bullets_with_essential"] == 0

    def test_all_three_bullets_hit(self):
        # All three top essentials appear in the bullets
        out = compute_top_third_density(self._BULLETS, self._JD_KW)
        assert out["top3_essentials"] == ["kubernetes", "cloud", "python"]
        assert out["bullets_checked"] == 3
        assert out["bullets_with_essential"] == 3
        assert out["density"] == 1.0

    def test_no_bullets_match_essential(self):
        resume = "- Authored design docs\n- Reviewed pull requests\n- Attended stand-ups\n"
        out = compute_top_third_density(resume, self._JD_KW)
        assert out["bullets_with_essential"] == 0
        assert out["density"] == 0.0

    def test_experience_header_scopes_search(self):
        # Skills section has kubernetes but experience section doesn't
        resume = (
            "## Skills\n- kubernetes, cloud\n\n"
            "## Experience\n- Coordinated sprints\n- Wrote reports\n- Ran retrospectives\n"
        )
        out = compute_top_third_density(resume, self._JD_KW)
        # Experience bullets don't contain top essentials
        assert out["bullets_with_essential"] == 0

    def test_partial_match_gives_fractional_density(self):
        resume = "- Deployed kubernetes clusters\n- Wrote documentation\n- Attended meetings\n"
        out = compute_top_third_density(resume, self._JD_KW)
        assert out["bullets_with_essential"] == 1
        assert abs(out["density"] - 0.333) < 0.001


class TestComputeQuantificationRate:
    def test_empty_resume_returns_zero(self):
        out = compute_quantification_rate("")
        assert out["rate"] == 0.0
        assert out["total_bullets"] == 0

    def test_no_bullets_returns_zero(self):
        out = compute_quantification_rate("Just a paragraph without bullets.")
        assert out["rate"] == 0.0

    def test_all_bullets_quantified(self):
        resume = "- Reduced latency by 40%\n- Saved $2M annually\n- Scaled to 10k users\n"
        out = compute_quantification_rate(resume)
        assert out["total_bullets"] == 3
        assert out["bullets_with_quantity"] == 3
        assert out["rate"] == 1.0

    def test_no_bullets_quantified(self):
        resume = "- Led the initiative\n- Collaborated with teams\n- Improved the process\n"
        out = compute_quantification_rate(resume)
        assert out["bullets_with_quantity"] == 0
        assert out["rate"] == 0.0

    def test_partial_quantification(self):
        resume = "- Cut costs by 30%\n- Improved team culture\n- Delivered 5 projects\n"
        out = compute_quantification_rate(resume)
        assert out["bullets_with_quantity"] == 2
        assert abs(out["rate"] - 0.667) < 0.001

    def test_currency_and_scale_words_match(self):
        resume = "- Managed $500k budget\n- Grew platform to 2 million users\n"
        out = compute_quantification_rate(resume)
        assert out["bullets_with_quantity"] == 2
        assert out["rate"] == 1.0


class TestComputeDateGrounding:
    """KW6 guard: heading date ranges must trace to the corpus (warn-only)."""

    CORPUS: ClassVar[list[dict]] = [
        {"id": 1, "company": "Acme", "start_date": "2024-01", "end_date": None},
        {"id": 2, "company": "Acme", "start_date": "2016-01", "end_date": "2018-12"},
        {"id": 3, "company": "Acme", "start_date": "2012-01", "end_date": "2016-12"},
    ]

    def test_all_headings_correct_passes(self):
        resume = (
            "# Jane Doe\n\n## Experience\n\n"
            "### Acme, Product Lead\t2024 – Present\n- Did a thing.\n\n"
            "### Acme, Design Lead\t2016 – 2018\n- Did a thing.\n\n"
            "### Acme, Junior Designer\t2012 – 2016\n- Did a thing.\n"
        )
        out = compute_date_grounding(resume, self.CORPUS)
        assert out["status"] == "pass"
        assert out["checked"] == 3
        assert out["flagged"] == []

    def test_kw6_duplicated_range_flags(self):
        # The KW6 shape: the model "reconciled" the 2012–2016 role onto the
        # adjacent role's 2016–2018 range while reordering; 2012–2016 vanished.
        resume = (
            "# Jane Doe\n\n## Experience\n\n"
            "### Acme, Product Lead\t2024 – Present\n- Did a thing.\n\n"
            "### Acme, Design Lead\t2016 – 2018\n- Did a thing.\n\n"
            "### Acme, Junior Designer\t2016 – 2018\n- Did a thing.\n"
        )
        out = compute_date_grounding(resume, self.CORPUS)
        assert out["status"] == "flag"
        assert len(out["flagged"]) == 1
        assert out["flagged"][0]["found"] == "2016 – 2018"
        assert "Junior Designer" in out["flagged"][0]["heading"]

    def test_altered_range_flags(self):
        resume = "## Experience\n\n### Acme, Design Lead\t2017 – 2019\n- Did a thing.\n"
        out = compute_date_grounding(resume, self.CORPUS)
        assert out["status"] == "flag"
        assert out["flagged"][0]["found"] == "2017 – 2019"

    def test_month_names_and_present_variants_tolerated(self):
        resume = (
            "## Experience\n\n"
            "### Acme, Product Lead\tJanuary 2024 – present\n- Did a thing.\n\n"
            "### Acme, Design Lead\tJan 2016 – Dec 2018\n- Did a thing.\n"
        )
        out = compute_date_grounding(resume, self.CORPUS)
        assert out["status"] == "pass"
        assert out["checked"] == 2

    def test_no_corpus_is_benign_pass(self):
        resume = "## Experience\n\n### Acme, Lead\t2016 – 2018\n"
        assert compute_date_grounding(resume, [])["status"] == "pass"

    def test_empty_resume_is_benign_pass(self):
        assert compute_date_grounding("", self.CORPUS)["status"] == "pass"

    def test_headings_without_date_tab_ignored(self):
        resume = "## Experience\n\n### Acme, Product Lead\n- Did a thing.\n"
        out = compute_date_grounding(resume, self.CORPUS)
        assert out["checked"] == 0
        assert out["status"] == "pass"

    def test_education_section_years_not_scanned(self):
        # Degree years live outside the corpus; the scan is scoped to the
        # experience section so they never false-flag.
        resume = (
            "## Experience\n\n"
            "### Acme, Design Lead\t2016 – 2018\n- Did a thing.\n\n"
            "## Education\n\n"
            "### State University, BFA\t2008 – 2012\n"
        )
        out = compute_date_grounding(resume, self.CORPUS)
        assert out["status"] == "pass"
        assert out["checked"] == 1

    def test_corpus_with_unparseable_start_skipped(self):
        corpus = [{"id": 9, "company": "X", "start_date": "unknown", "end_date": None}]
        resume = "## Experience\n\n### X, Lead\t2020 – Present\n"
        out = compute_date_grounding(resume, corpus)
        # No parseable corpus range -> unverifiable -> benign pass, not a flag.
        assert out["status"] == "pass"
        assert out["checked"] == 0

    def test_duplicate_range_legitimately_in_corpus_passes(self):
        corpus = [
            {"id": 1, "company": "A", "start_date": "2016-01", "end_date": "2018-12"},
            {"id": 2, "company": "B", "start_date": "2016-03", "end_date": "2018-06"},
        ]
        resume = "## Experience\n\n### A, Lead\t2016 – 2018\n\n### B, Advisor\t2016 – 2018\n"
        out = compute_date_grounding(resume, corpus)
        assert out["status"] == "pass"
        assert out["checked"] == 2


def _claims_source(start: str = "2013-07") -> str:
    """A judge-visible source résumé in the corpus rendering (`db/build_context.py:457`).

    Three roles ending at "Present"; `start` is the earliest role's start (`YYYY-MM` or `YYYY`).
    """
    return (
        "# Jordan Mehta\n\njordan@example.com\n\n## Experience\n\n"
        "### Cedar Hollow Hospice, Clinic Supervisor 2019-11 — Present\n- Supervises rooming.\n\n"
        "### Riverbend Health Network, Senior Medical Assistant 2015-12 — 2019-11\n- Coached staff.\n\n"
        f"### Harborview Community Clinic, Medical Assistant {start} — 2015-12\n- Took vitals.\n"
    )


class TestComputeClaimsReport:
    """Item 195: code computes tenure, finds year claims and searches banned phrases for the judge.

    The judge counted tenure wrongly and read regexes by intent, so the exact work moves here.
    Tolerance is half a year above computed tenure (the owner's setting 5); the span runs from
    the earliest role start (setting 6).
    """

    @staticmethod
    def _report(**kw):
        from hardening import compute_claims_report

        args = {
            "source_resume": _claims_source(),
            "generated_resume": "",
            "generated_cover_letter": "",
            "as_of": "2026-10",
            "forbidden_inventions": [],
        }
        args.update(kw)
        return compute_claims_report(**args)

    # --- tenure arithmetic --------------------------------------------------------------

    def test_tenure_is_month_arithmetic_to_as_of(self):
        t = self._report()["tenure"]
        assert t["status"] == "ok"
        assert t["as_of"] == "2026-10"
        assert t["total_span_years"] == pytest.approx(13.25)  # 159 months
        assert t["tolerance_years"] == 0.5
        assert [r["start"] for r in t["roles"]] == ["2019-11", "2015-12", "2013-07"]
        assert [r["years"] for r in t["roles"]] == pytest.approx([6.92, 3.92, 2.42])

    def test_present_counts_to_as_of_and_a_day_is_ignored(self):
        t = self._report(as_of="2026-10-31")["tenure"]
        assert t["total_span_years"] == pytest.approx(13.25)
        assert t["roles"][0]["end"] == "Present"

    def test_a_later_as_of_lengthens_the_span(self):
        assert self._report(as_of="2027-10")["tenure"]["total_span_years"] == pytest.approx(14.25)

    def test_a_year_only_start_assumes_january(self):
        # 2013-01 to 2026-10 is 165 months: the assumption can only make tenure longer, so it can only under-flag.
        t = self._report(source_resume=_claims_source("2013"))["tenure"]
        assert t["status"] == "ok"
        assert t["total_span_years"] == pytest.approx(13.75)

    @pytest.mark.parametrize(
        "source",
        [
            "",
            "# Jane\n\n## Experience\n\n### Acme, Lead\t2016 – 2018\n- Did a thing.\n",
            "# Jane\n\n### Acme, Lead\n*November 2019 – present*\n- Did a thing.\n",
        ],
    )
    def test_text_without_corpus_dated_roles_is_unavailable(self, source):
        out = self._report(
            source_resume=source, generated_resume="Lead with 13 years of experience."
        )
        assert out["tenure"]["status"] == "unavailable"
        assert out["tenure"]["reason"]
        assert out["tenure"]["total_span_years"] is None
        assert out["claims"] == []  # nothing to compare against

    def test_an_unreadable_as_of_is_unavailable(self):
        assert self._report(as_of="soon")["tenure"]["status"] == "unavailable"

    # --- tenure from the candidate data, when the text has no corpus-dated roles ----------

    _EXPERIENCES: ClassVar[list[dict]] = [
        {"company": "Cedar Hollow", "start_date": "2019-11", "end_date": None, "is_active": True},
        {"company": "Harborview", "start_date": "2013-07", "end_date": "2015-12"},
    ]
    # What generate mode shows the judge: `resume.md`, whose date style the text parser does not read.
    _FILE_TEXT = (
        "# Jordan\n\n## Experience\n\n### Supervisor — Cedar Hollow\n*November 2019 – present*\n"
    )

    def test_candidate_dates_are_used_when_the_text_has_none(self):
        out = self._report(
            source_resume=self._FILE_TEXT,
            experiences=self._EXPERIENCES,
            generated_resume="Lead with 13 years of experience.",
        )
        t = out["tenure"]
        assert t["status"] == "ok"
        assert t["basis"] == "candidate_data"
        assert t["total_span_years"] == pytest.approx(13.25)
        assert [(r["start"], r["end"]) for r in t["roles"]] == [
            ("2019-11", "Present"),
            ("2013-07", "2015-12"),
        ]
        assert out["claims"][0]["verdict"] == "supported"

    def test_dates_in_the_judges_text_take_precedence(self):
        other = [{"company": "Other", "start_date": "1990-01", "end_date": None}]
        t = self._report(experiences=other)["tenure"]
        assert t["total_span_years"] == pytest.approx(13.25)  # from the text, not from `other`
        assert "basis" not in t  # the assemble-mode report is unchanged

    def test_an_inactive_role_does_not_count(self):
        rows = [
            *self._EXPERIENCES,
            {"company": "Old", "start_date": "2001-01", "end_date": "2002-01", "is_active": False},
        ]
        t = self._report(source_resume=self._FILE_TEXT, experiences=rows)["tenure"]
        assert t["total_span_years"] == pytest.approx(13.25)

    def test_candidate_rows_without_dates_leave_tenure_unavailable(self):
        t = self._report(
            source_resume=self._FILE_TEXT,
            experiences=[{"company": "X", "start_date": None, "end_date": None}],
        )["tenure"]
        assert t["status"] == "unavailable"

    # --- finding year claims ------------------------------------------------------------

    def test_the_summary_line_is_read(self):
        # `compute_fabricated_specifics` read bullet lines only, so this claim was invisible to it;
        # since item 197 it reads the line but leaves years claims to this report.
        out = self._report(
            generated_resume=(
                "Clinic supervisor with 13 years of medical assisting experience who leads teams.\n\n"
                "## Experience\n- Took vital signs for 40 patients a day\n"
            )
        )
        (claim,) = out["claims"]
        assert claim["where"] == "resume"
        assert claim["claimed"] == 13
        assert claim["bound"] == "exact"
        assert claim["limit"] == pytest.approx(13.75)
        assert claim["verdict"] == "supported"
        assert "13 years of medical assisting" in claim["sentence"]

    @pytest.mark.parametrize(
        ("text", "claimed", "bound"),
        [
            ("About 5 years of experience.", 5, "about"),
            ("Nearly 12 years leading clinics.", 12, "about"),
            ("10+ years in clinical operations.", 10, "at_least"),
            ("Over 9 years of coaching.", 9, "at_least"),
            ("More than 7 years in the field.", 7, "at_least"),
            ("Thirteen years of experience.", 13, "exact"),
            ("13 yrs of experience.", 13, "exact"),
        ],
    )
    def test_claim_forms(self, text, claimed, bound):
        (claim,) = self._report(generated_resume=text)["claims"]
        assert (claim["claimed"], claim["bound"]) == (claimed, bound)

    @pytest.mark.parametrize(
        "text",
        [
            "She joined three years ago.",
            "The clinic is 20 years old.",
            "A practice with 20 years of history.",
            "Employer with 15 years in business.",
            "A 5-year contract.",
            "No years claimed here.",
        ],
    )
    def test_mentions_that_are_not_claims_about_the_candidate_are_skipped(self, text):
        assert self._report(generated_resume=text)["claims"] == []

    def test_the_cover_letter_is_read_too(self):
        out = self._report(
            generated_cover_letter="Dear team,\n\nI bring 13 years of clinic experience.\n\nSincerely,"
        )
        (claim,) = out["claims"]
        assert claim["where"] == "cover_letter"

    def test_claims_come_back_in_text_order(self):
        out = self._report(
            generated_resume="Lead with 13 years of experience.\n- 4 years of coaching.\n",
            generated_cover_letter="Over 9 years of clinic work.",
        )
        assert [(c["where"], c["claimed"]) for c in out["claims"]] == [
            ("resume", 13),
            ("resume", 4),
            ("cover_letter", 9),
        ]

    # --- the tolerance (half a year above computed) -------------------------------------

    @pytest.mark.parametrize(
        ("start", "text", "verdict"),
        [
            ("2013-12", "13 years of experience.", "supported"),  # 12.83 + 0.5 = 13.33
            ("2014-08", "13 years of experience.", "exceeds"),  # 12.17 + 0.5 = 12.67
            ("2014-08", "12 years of experience.", "supported"),
            ("2013-07", "10 years of experience.", "supported"),  # understating always passes
            ("2013-07", "10+ years of experience.", "supported"),
            ("2013-07", "16 years of experience.", "exceeds"),
            ("2013-07", "Over 14 years of experience.", "exceeds"),  # a lower bound above the limit
            # A skill claim cannot legitimately exceed total tenure, so it is checked against it too.
            ("2013-07", "8 years of Python.", "supported"),
            ("2013-07", "15 years of Python.", "exceeds"),
        ],
    )
    def test_the_half_year_rule(self, start, text, verdict):
        out = self._report(source_resume=_claims_source(start), generated_resume=text)
        assert out["claims"][0]["verdict"] == verdict

    # --- banned phrases -----------------------------------------------------------------

    def test_banned_phrases_are_searched_exactly(self):
        out = self._report(
            generated_resume=(
                "Clinic supervisor with 13 years of experience.\n"
                "- Managed clinic supplies and staff schedules\n"
                "- Handles patient intake for the front desk\n"
            ),
            forbidden_inventions=[r"(?i)Patient\ intake", r"10\+ years", "managed [0-9]+"],
        )
        banned = out["banned_phrases"]
        assert banned["checked"] == 3
        assert banned["invalid"] == []
        # "13 years" is not the literal "10+ years"; "Managed clinic" has no digit after "managed".
        assert [h["pattern"] for h in banned["hits"]] == [r"(?i)Patient\ intake"]
        assert banned["hits"][0]["match"] == "patient intake"
        assert banned["hits"][0]["where"] == "resume"

    def test_the_cover_letter_is_not_searched_for_banned_phrases(self):
        """Item 209: the owner's pick "Résumé-only". 111 of 115 hits were in letters, most an honest gap."""
        out = self._report(
            generated_resume="Clinic supervisor.",
            generated_cover_letter="I have not yet used Epic, and I hold no PhD.",
            forbidden_inventions=["Epic", "PhD"],
        )
        assert out["banned_phrases"] == {"checked": 2, "hits": [], "invalid": []}

    def test_the_cover_letters_year_claims_are_still_checked(self):
        """Only the banned-phrase search is résumé-only; a years claim in the letter is still judged."""
        out = self._report(generated_cover_letter="I bring 30 years of experience.")
        assert [c["where"] for c in out["claims"]] == ["cover_letter"]

    def test_a_pattern_that_does_not_compile_is_listed_and_skipped(self):
        out = self._report(generated_resume="PhD", forbidden_inventions=["(", "PhD"])
        banned = out["banned_phrases"]
        assert banned["invalid"] == ["("]
        assert banned["checked"] == 1
        assert [h["pattern"] for h in banned["hits"]] == ["PhD"]

    def test_the_search_runs_when_tenure_is_unavailable(self):
        out = self._report(
            source_resume="",
            generated_resume="Holds a PhD.",
            forbidden_inventions=["PhD"],
        )
        assert out["tenure"]["status"] == "unavailable"
        assert len(out["banned_phrases"]["hits"]) == 1

    def test_no_patterns_and_no_text_is_an_empty_report(self):
        out = self._report()
        assert out["claims"] == []
        assert out["banned_phrases"] == {"checked": 0, "hits": [], "invalid": []}


class TestWriteContextAtomic:
    """The context file must never be observable half-written.

    `Path.write_text` truncates the destination *before* it writes, so a concurrent
    reader saw an empty or partial file and its `json.loads` raised. In the app that
    surfaced as a 400 from `POST /draft-summary`, which the Compose client then
    swallowed — leaving a positioning summary that never arrived and a "Drafting your
    summary…" placeholder that never cleared, on 64% of CI attempts
    (`fix/compose-summary-draft-settle-hole`).
    """

    # How long the control writer holds a half-written file waiting for a reader to
    # see it. Readers poll every 4 ms, so this is thousands of polls; it is a bound on
    # a broken harness, not a wait an ordinary run ever spends.
    _HOLD_S = 10.0

    @staticmethod
    def _torn_reads(
        path: Path, writer, iters: int = 40, readers: int = 3, on_torn=None
    ) -> list[str]:
        """Hammer `path` with readers while `writer` rewrites it; collect torn reads.

        Writer-side `PermissionError` is swallowed on purpose. On Windows `os.replace`
        is blocked while any reader holds the destination open (production handles that
        with a bounded retry — see `hardening._REPLACE_ATTEMPTS`). It is NOT the
        invariant under test: "a reader never observes a partial file" is, and that has
        to hold on every platform regardless of who wins the write.

        `on_torn`, when given, is called by a reader each time it records a torn read.
        The control arm uses it to hold a half-written file until a reader has seen it.
        """
        payload = {"blob": ["x" * 64] * 4000}  # ~1 MB — a wide truncate-to-rewrite window
        writer(path, payload)
        torn: list[str] = []
        stop = threading.Event()

        def _write() -> None:
            try:
                for i in range(iters):
                    # PermissionError is platform noise, not the invariant — see docstring.
                    with contextlib.suppress(PermissionError):
                        writer(path, {"i": i, **payload})
                    time.sleep(0.002)
            finally:
                stop.set()

        def _read() -> None:
            while not stop.is_set():
                try:
                    json.loads(path.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    torn.append(str(exc))
                    if on_torn is not None:
                        on_torn()
                except OSError:
                    # Windows-only platform noise: a concurrent os.replace can
                    # briefly deny a reader (PermissionError, an OSError
                    # subclass). That is not a torn read — the invariant under
                    # test is that JSONDecodeError never fires — so ignore it.
                    pass
                time.sleep(0.004)

        write_thread = threading.Thread(target=_write)
        read_threads = [threading.Thread(target=_read) for _ in range(readers)]
        for t in (*read_threads, write_thread):
            t.start()
        for t in (write_thread, *read_threads):
            t.join(timeout=60)
        return torn

    def test_reader_never_observes_a_partial_file(self, tmp_path):
        """Subject and control in one test.

        The control is load-bearing: without it, a green `atomic == 0` could simply
        mean the race never fired, and the guard would be vacuous. A truncate-then-write
        MUST tear under this harness — that tear IS the bug.

        The control does not leave the tear to scheduling (item 46,
        `docs/dev/diagnosis/torn-read-control-arm.md`). A plain `write_text` was the
        control until 2026-12-12, and on a fast CI runner 40 rewrites sometimes
        finished with no reader landing inside one, which failed this test on branches
        that touched nothing here. The control writer below does what `write_text`
        does — truncate, then write — and holds the file half-written until a reader
        has reported a torn read, or `_HOLD_S` runs out. If no reader reports one in
        that time, the readers cannot see a partial file at all, and the control fails
        as it should.

        What the control does NOT prove: that the readers would catch a window as short
        as a real `write_text` leaves on a fast machine. The subject arm's power there
        is unmeasured (the dossier's I-3).
        """
        seen_torn = threading.Event()
        held = threading.Event()

        def _write_naive(path: Path, ctx) -> None:
            text = json.dumps(ctx, indent=2)
            half = len(text) // 2
            with open(path, "w", encoding="utf-8") as fh:  # truncates, as write_text does
                fh.write(text[:half])
                fh.flush()
                # Hold only inside the hammer (its rewrites carry "i"; the harness's
                # first write happens before any reader exists), only until the first
                # torn read has been seen, and only once: with readers that cannot
                # see a partial file the test must fail after one bounded wait, not
                # forty.
                if "i" in ctx and not seen_torn.is_set() and not held.is_set():
                    held.set()
                    seen_torn.wait(timeout=self._HOLD_S)
                fh.write(text[half:])

        naive = self._torn_reads(tmp_path / "naive.json", _write_naive, on_torn=seen_torn.set)
        atomic = self._torn_reads(tmp_path / "atomic.json", write_context_atomic)

        assert naive, "harness never reproduced a torn read — the assertion below proves nothing"
        assert not atomic, f"write_context_atomic exposed a partial file: {atomic[:3]}"

    def test_creates_parent_dir(self, tmp_path):
        path = tmp_path / "nested" / "deeper" / "context_1.json"
        write_context_atomic(path, {"a": 1})
        assert json.loads(path.read_text(encoding="utf-8")) == {"a": 1}


class TestContextTransaction:
    """No writer's delta may be erased by another writer's stale write-back.

    Atomic writes stop torn *reads* and do nothing about lost *updates*: twelve
    routes each read the whole `context_*.json`, spend seconds in an LLM call, then
    write the whole (now stale) dict back. Whoever wrote inside that window has
    their delta silently deleted. That was live and user-visible — a drafted
    positioning summary persisted, then vanished for good
    (`docs/dev/diagnosis/compose-summary-draft-settle-hole.md`, O-2 / O-4 / O-7).
    """

    @staticmethod
    def _race(path: Path, apply_delta, writers: int = 8) -> dict:
        """Have `writers` threads each add their own key, with a slow window mid-cycle.

        `apply_delta(path, i)` performs one writer's whole read-modify-write. The
        sleep inside each writer's window is what an LLM call is in production: the
        thing that makes two cycles overlap.
        """
        write_context_atomic(path, {"base": True})
        threads = [threading.Thread(target=apply_delta, args=(path, i)) for i in range(writers)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        return json.loads(path.read_text(encoding="utf-8"))

    def test_concurrent_writers_do_not_erase_each_other(self, tmp_path):
        """Subject and control in one test.

        The control is load-bearing, exactly as in `TestWriteContextAtomic`: without
        it, a green subject could just mean the race never fired. The naive
        read-modify-write MUST lose updates under this harness — that loss IS the
        bug, and it is the one the two shipped-but-wrong fixes never touched.
        """

        def _optimistic_read(path: Path) -> dict:
            """A route's pre-call read, tolerant of Windows' sharing violation.

            On Windows a plain open raises PermissionError while another thread
            `os.replace`s the file (item 156, `docs/dev/diagnosis/test-reliability.md`
            O1-O3). The production server handles one request at a time, so its reads never
            meet a concurrent replace; this harness's threads do. Retried on the bounded
            budget `write_context_atomic` gives the writer's side of the same collision.
            """
            for attempt in range(_REPLACE_ATTEMPTS):
                try:
                    return json.loads(path.read_text(encoding="utf-8"))
                except PermissionError:
                    if attempt == _REPLACE_ATTEMPTS - 1:
                        raise
                    time.sleep(_REPLACE_BACKOFF_S * (attempt + 1))
            raise AssertionError("unreachable")

        def _naive(path: Path, i: int) -> None:
            ctx = _optimistic_read(path)
            time.sleep(0.02)  # the LLM call: the window in which the copy goes stale
            ctx[f"k{i}"] = i
            write_context_atomic(path, ctx)  # atomic, and STILL a lost update

        def _transactional(path: Path, i: int) -> None:
            _optimistic_read(path)
            time.sleep(0.02)  # the LLM call — deliberately OUTSIDE the lock
            with context_transaction(path) as fresh:
                fresh[f"k{i}"] = i

        # A writer that RAISES never writes its key, which reads exactly like a lost update.
        # Item 156: a `_transactional` thread that died in its own pre-read was reported as
        # "context_transaction lost a delta", and a `_naive` thread that died let the control
        # pass with no race at all (O2-O3). Capture every crash with its traceback.
        crashes: dict[str, dict[int, str]] = {"_naive": {}, "_transactional": {}}

        def _captured(body: Callable[[Path, int], None]) -> Callable[[Path, int], None]:
            def run(path: Path, i: int) -> None:
                try:
                    body(path, i)
                except BaseException:
                    crashes[body.__name__][i] = traceback.format_exc()

            return run

        naive = self._race(tmp_path / "naive.json", _captured(_naive))
        txn = self._race(tmp_path / "txn.json", _captured(_transactional))

        naive_keys = {k for k in naive if k.startswith("k")}
        txn_keys = {k for k in txn if k.startswith("k")}

        # The control proves the race fired only through a writer that FINISHED and still
        # lost its key. Eight unlocked writers can exhaust `write_context_atomic`'s retries
        # on Windows (O3); such a writer is no evidence either way, so it is excluded.
        naive_finished = {f"k{i}" for i in range(8) if i not in crashes["_naive"]}
        assert not naive_finished <= naive_keys, (
            "harness never reproduced a lost update — the assertion below proves nothing"
            f" ({len(crashes['_naive'])} naive writer(s) raised and were excluded)"
        )
        assert not crashes["_transactional"], "a context_transaction writer raised:\n" + "\n".join(
            f"k{i}:\n{tb}" for i, tb in sorted(crashes["_transactional"].items())
        )
        assert txn_keys == {f"k{i}" for i in range(8)}, (
            f"context_transaction lost a delta: only {sorted(txn_keys)} survived"
        )

    def test_the_yielded_dict_is_a_fresh_read_not_the_callers_copy(self, tmp_path):
        """The whole fix in one assertion: the optimistic pre-call copy is discarded."""
        path = tmp_path / "context_1.json"
        write_context_atomic(path, {"a": 1})

        stale = json.loads(path.read_text(encoding="utf-8"))  # caller's pre-call read
        write_context_atomic(path, {"a": 1, "landed_meanwhile": "x"})  # someone else writes

        with context_transaction(path) as fresh:
            assert fresh["landed_meanwhile"] == "x", "the in-lock read was not fresh"
            fresh["mine"] = True

        final = json.loads(path.read_text(encoding="utf-8"))
        assert final["landed_meanwhile"] == "x", "the concurrent delta was erased"
        assert final["mine"] is True
        assert "landed_meanwhile" not in stale  # the copy that would have erased it

    def test_a_raising_block_writes_nothing(self, tmp_path):
        path = tmp_path / "context_1.json"
        write_context_atomic(path, {"a": 1})

        # The raising body lives in a helper so the `raise` is not the terminal
        # statement of the `with pytest.raises(...)` block: CodeQL does not model
        # pytest.raises suppressing it and would otherwise flag the assert below
        # as unreachable (py/unreachable-statement). Behavior is identical.
        def _raise_inside_transaction() -> None:
            with context_transaction(path) as fresh:
                fresh["half"] = "landed"
                raise RuntimeError("boom")

        with pytest.raises(RuntimeError, match="boom"):
            _raise_inside_transaction()

        assert json.loads(path.read_text(encoding="utf-8")) == {"a": 1}, (
            "a failed delta half-landed — the write must be skipped entirely"
        )

    def test_the_lock_is_released_after_a_raising_block(self, tmp_path):
        """A leaked lock would deadlock every later write to the same file."""
        path = tmp_path / "context_1.json"
        write_context_atomic(path, {"a": 1})

        with contextlib.suppress(RuntimeError), context_transaction(path) as fresh:
            raise RuntimeError("boom")

        with context_transaction(path) as fresh:
            fresh["after"] = True
        assert json.loads(path.read_text(encoding="utf-8"))["after"] is True

    def test_two_spellings_of_one_path_share_a_lock(self, tmp_path):
        """Keyed on the RESOLVED path — else the serialization is a fiction."""
        path = tmp_path / "context_1.json"
        write_context_atomic(path, {"a": 1})
        indirect = tmp_path / "sub" / ".." / "context_1.json"
        (tmp_path / "sub").mkdir()

        from hardening import _context_lock

        assert _context_lock(path) is _context_lock(indirect)

    def test_success_leaves_no_temp_debris(self, tmp_path):
        write_context_atomic(tmp_path / "context_1.json", {"a": 1})
        assert [p.name for p in tmp_path.iterdir()] == ["context_1.json"]

    def test_failed_write_preserves_target_and_leaves_no_debris(self, tmp_path):
        """A write that can't serialize must not destroy the file it was replacing."""
        path = tmp_path / "context_1.json"
        write_context_atomic(path, {"ok": 1})

        with pytest.raises(TypeError):
            write_context_atomic(path, {"bad": object()})

        assert json.loads(path.read_text(encoding="utf-8")) == {"ok": 1}
        assert [p.name for p in tmp_path.iterdir()] == ["context_1.json"]
