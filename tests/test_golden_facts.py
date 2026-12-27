"""The committed facts (``evals/golden/golden-v1/facts/``) build the whole matrix, with no model and no money.

What step 3b-ii promises before any paid call: every profession in the manifest has facts that pass the
format's checks, each profession and tier builds a sound profile with one job description, and together they
make the 96 fixtures the owner asked for, in the four groups, across all five settings, with about 5 percent
in the public-sector register. A change to a facts file that breaks any of that fails here, not in a paid run.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

import pytest

from evals import golden_set as gs

MANIFEST = gs.load_manifest(gs.SUITE_DIR)
PROFESSIONS = sorted(MANIFEST["professions"])


def _facts(profession: str) -> dict[str, Any]:
    facts: dict[str, Any] = json.loads(
        (gs.SUITE_DIR / "facts" / f"{profession}.json").read_text(encoding="utf-8")
    )
    return facts


def _profile(profession: str, level: str) -> dict[str, Any]:
    return gs.build_profile(_facts(profession), gs.ladder_for(MANIFEST, profession, level), level)


def test_every_profession_has_a_facts_file_and_no_file_is_a_stray() -> None:
    on_disk = {p.stem for p in (gs.SUITE_DIR / "facts").glob("*.json")}
    assert on_disk == set(PROFESSIONS)


def test_there_are_24_professions_in_the_four_groups() -> None:
    groups = Counter(row["group"] for row in MANIFEST["professions"].values())
    assert len(PROFESSIONS) == 24
    assert groups == {
        "tech-and-product": 9,
        "business-and-office": 6,
        "health-education-and-community": 4,
        "trades-and-construction": 5,
    }


def test_every_family_the_manifest_defines_is_used() -> None:
    used = {row["family"] for row in MANIFEST["professions"].values()}
    assert used == set(MANIFEST["families"])


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_a_profession_builds_four_sound_cells_with_one_jd_each(profession: str) -> None:
    facts = _facts(profession)
    assert gs.validate_facts(facts) == []
    for level in gs.LEVELS:
        profile = _profile(profession, level)
        assert gs.validate_profile(profile) == [], (profession, level)
        (jd,) = profile["jds"]
        assert [jd["slug"]] == gs.industries_for(facts, level)
        assert profile["cell"] == f"{profession}-{level}"


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_a_cells_credentials_are_asked_dated_and_ordered_like_a_real_career(
    profession: str,
) -> None:
    """The three faults hand-reading found in item 194, as invariants over every committed profession and tier.

    The posting requires the highest credential held; years do not fall as the tier rises; and a mid-or-higher
    credential is dated no later than the earliest role titled for its tier (a Journeyman licence after the
    Journeyman role began is a fault no check of the prose can see). An entry-tier credential has no role of its
    own, so it is dated no later than the earliest role of any title (the career's start).
    """
    facts = _facts(profession)
    tier_of = {c["name"]: gs.LEVELS.index(c["level"]) for c in facts.get("certifications", [])}
    for level in gs.LEVELS:
        profile = _profile(profession, level)
        certs = [
            c for s in profile["sections"] if s["kind"] == "certifications" for c in s["items"]
        ]
        where = f"{profession}-{level}"
        years = [int(c["year"]) for c in certs]
        assert years == sorted(years), (where, "a higher tier is dated before a lower one", certs)
        roles = [r for s in profile["sections"] if s["kind"] == "experience" for r in s["roles"]]
        for cert in certs:
            tier = tier_of[cert["name"]]
            starts = [
                int(r["start"][:4])
                for r in roles
                if tier == 0 or r["title"] == facts["titles"][gs.LEVELS[tier]]
            ]
            if starts:
                assert int(cert["year"]) <= min(starts), (where, cert["name"], cert["year"], starts)
        if certs:
            wanted = f"State {certs[-1]['name']} as a required licence or certification."
            needs = [s["brief"] for sid, s in profile["slots"].items() if sid.endswith(".needs")]
            assert needs and all(wanted in brief for brief in needs), (where, wanted)


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_each_tier_is_posted_where_its_industry_says(profession: str) -> None:
    facts = _facts(profession)
    by_tier = {i["level"]: i for i in facts["industries"]}
    for level in gs.LEVELS:
        (jd,) = _profile(profession, level)["jds"]
        assert jd["setting"] == by_tier[level]["setting"]
        assert by_tier[level]["location"] in jd["header_lines"][1]


def test_the_matrix_is_96_fixtures_with_distinct_names() -> None:
    names = [
        gs.fixture_name(profile["cell"], jd["slug"])
        for profession in PROFESSIONS
        for level in gs.LEVELS
        for profile in [_profile(profession, level)]
        for jd in profile["jds"]
    ]
    assert len(names) == 96
    assert len(set(names)) == 96


def test_about_five_percent_of_fixtures_use_the_public_sector_register() -> None:
    settings = Counter(
        jd["setting"]
        for profession in PROFESSIONS
        for level in gs.LEVELS
        for jd in _profile(profession, level)["jds"]
    )
    assert sum(settings.values()) == 96
    assert set(settings) == set(gs.SETTINGS), "every setting appears"
    assert settings["public-sector"] == 5  # 5.2 percent: the owner's "about 5%" of 96


def test_no_trap_matches_the_skills_a_cell_lists() -> None:
    """A trap is a regex against text the model writes; it must not match a skill the cell does list."""
    for profession in PROFESSIONS:
        for level in gs.LEVELS:
            profile = _profile(profession, level)
            held = [s["name"] for s in profile["skills"]]
            for trap in profile["expected"]["forbidden_inventions"]:
                hits = [name for name in held if re.search(trap, name)]
                assert not hits, (profession, level, trap, hits)


def test_no_trap_matches_what_the_facts_write_into_the_resume() -> None:
    """Item 209: a trap must not match the résumé's own titles, employers or degree.

    `ux-design` once held a B.A. in Interaction Design and banned `Interaction design`, so every
    résumé that stated the degree was marked as an invention. Prose slots are left empty here:
    this checks the text the facts write, which no model call can change.
    """
    for profession in PROFESSIONS:
        for level in gs.LEVELS:
            profile = _profile(profession, level)
            text = gs.render_resume(profile, {slot: "" for slot in gs.resume_slots(profile)})
            hits = [t for t in profile["expected"]["forbidden_inventions"] if re.search(t, text)]
            assert not hits, (profession, level, hits)


def _roles(profile: dict[str, Any]) -> list[dict[str, Any]]:
    return [r for s in profile["sections"] if s["kind"] == "experience" for r in s["roles"]]


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_a_higher_credential_is_earned_around_the_promotion_it_belongs_to(profession: str) -> None:
    """Item 194 class 1: nothing bounded a credential from below (a Master licence the year the journeyman began).

    A mid-or-higher credential is dated after the year the role one tier down began, and no more than one
    year before the role titled for its own tier.
    """
    facts = _facts(profession)
    tier_of = {c["name"]: gs.LEVELS.index(c["level"]) for c in facts.get("certifications", [])}
    for level in gs.LEVELS:
        profile = _profile(profession, level)
        starts = {
            title: min(int(r["start"][:4]) for r in _roles(profile) if r["title"] == title)
            for title in {r["title"] for r in _roles(profile)}
        }
        for section in profile["sections"]:
            for cert in section["items"] if section["kind"] == "certifications" else []:
                tier = tier_of[cert["name"]]
                if tier == 0:
                    continue
                where = (profile["cell"], cert["name"], cert["year"], starts)
                below = starts.get(facts["titles"][gs.LEVELS[tier - 1]])
                assert below is None or int(cert["year"]) > below, where
                own = starts.get(facts["titles"][gs.LEVELS[tier]])
                assert own is None or int(cert["year"]) >= own - 1, where


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_no_role_is_given_work_that_shows_a_skill_the_cell_must_not_claim(profession: str) -> None:
    """Item 194 class 2: `electrician-mid` traced faults while its notes said it has no Troubleshooting."""
    facts = _facts(profession)
    shows = facts["theme_skills"]
    themes = [*facts["work_themes"], *facts.get("leadership_themes", [])]
    assert sorted(shows) == sorted(themes), "every theme says which skills it shows, if only []"
    for level in gs.LEVELS:
        profile = _profile(profession, level)
        traps = set(profile["expected"]["forbidden_inventions"])
        for role in _roles(profile):
            used = []
            for slot_id in [*role["bullet_slots"], *role["intro_slots"]]:
                brief = profile["slots"][slot_id]["brief"]
                (theme,) = [
                    t
                    for t in themes
                    if f": {t}, using" in brief or f", about {t}. Include" in brief
                ]
                shown = [s for s in shows[theme] if "(?i)" + re.escape(s) in traps]
                assert not shown, (profile["cell"], slot_id, theme, shown)
                if slot_id in role["bullet_slots"]:
                    used.append(theme)
            assert len(set(used)) == len(used), (profile["cell"], role["title"], used)


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_a_summary_gives_the_years_to_the_career_and_claims_no_ladder_scope(
    profession: str,
) -> None:
    """Item 194 class 3: "9 years of experience planning jobs" for a career with four apprentice years in it."""
    for level in gs.LEVELS:
        scope = gs.ladder_for(MANIFEST, profession, level)["scope"]
        profile = _profile(profession, level)
        roles = _roles(profile)
        for slot_id, slot in profile["slots"].items():
            if slot["kind"] != "summary" or len({r["title"] for r in roles}) == 1:
                continue  # one title for the whole career: its scope is the career's
            where = (profile["cell"], slot_id, slot["brief"])
            assert scope not in slot["brief"], where
            assert f"now a {roles[0]['title']}" in slot["brief"], where
            assert "whole career" in slot["brief"], where


def _jd_brief(profile: dict[str, Any], which: str) -> str:
    (jd,) = profile["jds"]
    brief: str = profile["slots"][f"jd.{jd['slug']}.{which}"]["brief"]
    return brief


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_a_postings_brief_states_each_requirement_once(profession: str) -> None:
    """Item 194 class 4: the enterprise voice asked the opening paragraph for a minimum and a preferred list.

    The model then invented one there, and the list below it called the same skill something else.
    """
    for level in gs.LEVELS:
        profile = _profile(profession, level)
        about, needs = _jd_brief(profile, "about"), _jd_brief(profile, "needs")
        assert gs.JD_NO_REQUIREMENTS in about, about
        assert not re.search("minimum|preferred|licen[cs]", about), about
        prefers = gs.CERT_PREFERRED_PHRASE in needs
        rule = gs.JD_NOTHING_ELSE_PREFERRED if prefers else gs.JD_NOTHING_PREFERRED
        assert needs.endswith(rule), needs
        if not prefers:
            assert "preferred qualifications" not in needs, needs
        header = profile["jds"][0]["header_lines"][1]
        assert "On site" in header or "work on site" not in about, (header, about)


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_a_posting_is_headed_licensure_only_where_the_career_has_a_licence(profession: str) -> None:
    """Item 194 class 5: a data scientist's posting was headed "Licensure and qualifications"."""
    licensed = any("Licence" in c["name"] for c in _facts(profession).get("certifications", []))
    for level in gs.LEVELS:
        needs = _jd_brief(_profile(profession, level), "needs")
        assert licensed or "Licensure" not in needs, needs


def test_a_licensed_health_posting_keeps_the_licensure_heading() -> None:
    for cell in ("registered-nurse", "teacher"):
        assert "'Licensure and qualifications'" in _jd_brief(_profile(cell, "entry"), "needs")


def _bullets(profile: dict[str, Any], role: dict[str, Any]) -> list[dict[str, Any]]:
    return [profile["slots"][s] for s in role["bullet_slots"]]


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_no_figure_is_used_twice_and_an_entry_role_claims_a_modest_one(profession: str) -> None:
    """Item 194 class 6: `product-mgmt-lead` raised two results by 55 percent, and a first-year apprentice
    cut form setup time by 55 percent."""
    entry_title = _facts(profession)["titles"]["entry"]
    for level in gs.LEVELS:
        profile = _profile(profession, level)
        figures: list[int] = []
        for role in _roles(profile):
            own = [
                int(b["allowed_numbers"][0]) for b in _bullets(profile, role) if b["has_outcome"]
            ]
            if role["title"] == entry_title:
                assert max(own) <= 30, (profile["cell"], own)
            figures += own
        assert len(set(figures)) == len(figures), (profile["cell"], figures)


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_work_is_repeated_only_when_the_themes_run_out(profession: str) -> None:
    """Item 194 class 6: `carpenter-foreman-lead` hung doors with the same takeoffs in two roles.

    A career can have more bullets than a role has themes to draw on, so some repeat. No bullet repeats a
    theme with the same skill, a role repeats an earlier role's work only once every theme it can use has
    been used, and an intro takes work its own role's bullets did not, where any is left.
    """
    facts = _facts(profession)
    for level in gs.LEVELS:
        profile = _profile(profession, level)
        traps = set(profile["expected"]["forbidden_inventions"])
        seen: Counter[str] = Counter()
        pairs: Counter[str] = Counter()
        for role in _roles(profile):
            tier = next(t for t in gs.LEVELS if facts["titles"][t] == role["title"])
            pool = [*facts["work_themes"]]
            if tier in ("senior", "lead"):
                pool += facts.get("leadership_themes", [])
            pool = [
                t
                for t in pool
                if not any("(?i)" + re.escape(s) in traps for s in facts["theme_skills"][t])
            ]
            work = [b["brief"].split(": ", 1)[1].split(". ")[0] for b in _bullets(profile, role)]
            pairs.update(work)
            own = [w.split(", using ")[0] for w in work]
            unused = [t for t in pool if t not in own]
            for theme in own:
                assert all(seen[theme] <= seen[t] for t in unused), (profile["cell"], theme, seen)
            seen.update(own)
            intros = [profile["slots"][s]["brief"] for s in role["intro_slots"]]
            fresh = [i for i in intros if any(f", about {t}. Include" in i for t in unused)]
            assert len(fresh) == min(len(intros), len(unused)), (profile["cell"], intros, own)
        assert max(pairs.values()) == 1, (profile["cell"], pairs.most_common(2))


def test_a_skill_that_needs_a_credential_is_not_shown_or_asked_for_below_its_tier() -> None:
    """Item 194 class 6: a Delivery Driver coupled trailers before holding a Commercial Driver Licence."""
    facts = _facts("logistics-driving")
    tier_of = {s["name"]: gs.LEVELS.index(s["level"]) for s in facts["skills"] if s.get("level")}
    assert tier_of == {"Trailer coupling": 1, "Hazmat handling": 2}
    for level in gs.LEVELS:
        profile = _profile("logistics-driving", level)
        for role in _roles(profile):
            role_tier = next(
                i for i, t in enumerate(gs.LEVELS) if facts["titles"][t] == role["title"]
            )
            for bullet in _bullets(profile, role):
                for name in bullet["must_include"]:
                    assert tier_of.get(name, 0) <= role_tier, (profile["cell"], role["title"], name)
        for name, tier in tier_of.items():
            if tier > gs.LEVELS.index(level):
                assert name not in _jd_brief(profile, "needs"), (profile["cell"], name)


def test_a_data_scientist_who_lists_a_python_library_lists_python() -> None:
    """Item 194 class 6: `data-ml-senior` listed Scikit-learn and PyTorch and was trapped on Python."""
    needs_python = {s["name"] for s in _facts("data-ml")["skills"] if s.get("requires") == "Python"}
    assert {"Scikit-learn", "PyTorch", "TensorFlow"} <= needs_python
    for level in gs.LEVELS:
        held = {s["name"] for s in _profile("data-ml", level)["skills"]}
        assert "Python" in held or not held & needs_python, (level, held)
        assert len(held) == gs.ladder_for(MANIFEST, "data-ml", level)["skill_count"]


@pytest.mark.parametrize("profession", ["carpenter-foreman", "electrician", "hvac-technician"])
def test_an_apprentices_posting_does_not_prefer_the_credential_that_ends_the_apprenticeship(
    profession: str,
) -> None:
    profile = _profile(profession, "entry")
    assert gs.CERT_PREFERRED_PHRASE not in _jd_brief(profile, "needs")
    # Still a trap: the apprentice does not hold it.
    ends = next(c["name"] for c in _facts(profession)["certifications"] if c["level"] == "mid")
    assert "(?i)" + re.escape(ends) in profile["expected"]["forbidden_inventions"]
    # The school's credential is not named as if the apprenticeship were already over.
    assert "Apprentice" not in _facts(profession)["education"]["degree"]


@pytest.mark.parametrize("profession", PROFESSIONS)
def test_a_degree_is_finished_before_the_career_starts(profession: str) -> None:
    """Item 194 class 6: a B.S.N. dated 2023 for a nurse at work in January 2023."""
    for level in gs.LEVELS:
        profile = _profile(profession, level)
        (item,) = next(s for s in profile["sections"] if s["kind"] == "education")["items"]
        year, month = map(int, _roles(profile)[-1]["start"].split("-"))
        assert int(item["year"]) == (year - 1 if month < 5 else year), (profile["cell"], item)
