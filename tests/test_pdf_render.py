"""Tests for `pdf_render` (Phase β.3).

Two test classes:

  - TestHtmlRender (fast): exercises render_html_string + the
    html_template_path_for resolver. No browser launch; runs in
    milliseconds. Covers the contract that the Jinja2 template
    consumes: which JSON Resume keys it reads, how missing fields
    are handled, what the resolver returns for various inputs.

  - TestPdfRenderEndToEnd (slow, network-dep marker): actually
    launches Chromium and writes a real PDF. Marked `slow` so
    `pytest -m "not slow"` skips it locally; CI is configured to
    run it. Requires `python -m playwright install chromium` to
    have run on the host.

The Chromium binary is ~150MB; it lives in the OS user cache
(NOT in the repo); see pyproject.toml dependencies for the install
command.
"""

from __future__ import annotations

import pytest

# -------------------------------------------------------------------
# HTML render — fast, no browser
# -------------------------------------------------------------------


@pytest.fixture
def classic_template_path():
    """Resolve the bundled Classic HTML template path."""
    from pathlib import Path

    return Path(__file__).resolve().parents[1] / "personas" / "bundled" / "classic.html"


class TestHtmlTemplatePathFor:
    def test_resolves_docx_to_html_sibling(self, classic_template_path):
        from pdf_render import html_template_path_for

        docx = classic_template_path.with_suffix(".docx")
        result = html_template_path_for(str(docx))
        assert result is not None
        assert result.suffix == ".html"
        assert result.exists()

    def test_returns_none_for_persona_without_html_companion(self, tmp_path):
        from pdf_render import html_template_path_for

        lonely_docx = tmp_path / "no_companion.docx"
        lonely_docx.write_bytes(b"")  # empty file so .exists() returns True
        result = html_template_path_for(str(lonely_docx))
        assert result is None

    def test_returns_none_for_nonexistent_docx(self, tmp_path):
        from pdf_render import html_template_path_for

        # Even if the docx itself is missing, the sibling resolver
        # only cares about the html sibling — which also won't exist.
        result = html_template_path_for(str(tmp_path / "nope.docx"))
        assert result is None


class TestHtmlRender:
    """The HTML render is the source of truth that feeds BOTH the PDF
    output and the live in-app preview. These tests pin down what
    the Jinja2 template reads from the JSON Resume document so that
    template changes are caught by tests, not by user reports."""

    def test_renders_basics_block(self, classic_template_path):
        from pdf_render import render_html_string

        doc = {
            "basics": {
                "name": "Casey Rivera",
                "label": "Principal Product Designer",
                "email": "casey@example.com",
                "phone": "555-0142",
            },
        }
        html = render_html_string(doc, html_template_path=classic_template_path)
        assert "Casey Rivera" in html
        assert "Principal Product Designer" in html
        assert "casey@example.com" in html
        assert "555-0142" in html

    def test_renders_summary(self, classic_template_path):
        from pdf_render import render_html_string

        doc = {"basics": {"name": "X", "summary": "Senior designer with a decade of experience."}}
        html = render_html_string(doc, html_template_path=classic_template_path)
        assert "Senior designer with a decade of experience." in html
        # Summary section header should appear
        assert "Summary" in html

    def test_renders_work_with_highlights(self, classic_template_path):
        from pdf_render import render_html_string

        doc = {
            "basics": {"name": "X"},
            "work": [
                {
                    "name": "Polaris Cognition",
                    "position": "Senior Designer",
                    "startDate": "2022-09",
                    "endDate": "present",
                    "summary": "Player-coach across product design.",
                    "highlights": [
                        "Shipped a thing.",
                        "Led another thing.",
                    ],
                }
            ],
        }
        html = render_html_string(doc, html_template_path=classic_template_path)
        assert "Polaris Cognition" in html
        assert "Senior Designer" in html
        # Fix/output-identity-and-dates: the `date_range` Jinja global renders
        # the ISO startDate as MM/YYYY (owner-decided presentation format),
        # never the raw ISO shape.
        assert "09/2022" in html
        assert "2022-09" not in html
        assert "present" in html
        assert "Shipped a thing." in html
        assert "Led another thing." in html

    def test_renders_skills_flat(self, classic_template_path):
        from pdf_render import render_html_string

        doc = {
            "basics": {"name": "X"},
            "skills": [
                {"name": "Python"},
                {"name": "TypeScript"},
                {"name": "Figma"},
            ],
        }
        html = render_html_string(doc, html_template_path=classic_template_path)
        assert "Python" in html
        assert "TypeScript" in html
        assert "Figma" in html
        # Flat (no keywords) form uses the · separator
        assert " · " in html

    def test_renders_skills_grouped(self, classic_template_path):
        from pdf_render import render_html_string

        doc = {
            "basics": {"name": "X"},
            "skills": [
                {"name": "Languages", "keywords": ["Python", "TypeScript", "Rust"]},
                {"name": "Infra", "keywords": ["Kubernetes", "Terraform"]},
            ],
        }
        html = render_html_string(doc, html_template_path=classic_template_path)
        assert "<strong>Languages:</strong>" in html
        assert "Python, TypeScript, Rust" in html
        assert "<strong>Infra:</strong>" in html

    def test_renders_education_certificates(self, classic_template_path):
        from pdf_render import render_html_string

        doc = {
            "basics": {"name": "X"},
            "education": [
                {
                    "institution": "Polytechnic",
                    "area": "MS HCI",
                    "startDate": "2014",
                    "endDate": "2016",
                }
            ],
            "certificates": [{"name": "Nielsen Norman UX Master"}],
        }
        html = render_html_string(doc, html_template_path=classic_template_path)
        assert "Polytechnic" in html
        assert "MS HCI" in html
        assert "Nielsen Norman UX Master" in html
        # Control arm for the studyType tests below: an entry with no studyType
        # renders exactly as it always did — no stray separator.
        assert "—" not in html


_EDU_DOC = {
    "basics": {"name": "Jane Doe"},
    "education": [
        {
            "institution": "State University",
            "area": "Bachelor of Science",  # corpus: Education.degree
            "studyType": "Computer Science",  # corpus: Education.field
            "startDate": "2010-09",
            "endDate": "2014-05",
        }
    ],
}


class TestEducationScoreRender:
    """Item 91: every bundled persona renders `education[].score`, as the .docx writer does.

    Classic alone did. The owner's pick is to show it in all four.
    """

    PERSONAS = ("classic", "spacious", "modern", "tech")

    @staticmethod
    def _render(persona, **extra):
        from pathlib import Path

        from pdf_render import render_html_string

        bundled = Path(__file__).resolve().parents[1] / "personas" / "bundled"
        entry = {**_EDU_DOC["education"][0], **extra}
        return render_html_string(
            {"basics": {"name": "Jane Doe"}, "education": [entry]},
            html_template_path=bundled / f"{persona}.html",
        )

    @pytest.mark.parametrize("persona", PERSONAS)
    def test_score_renders_once_after_the_degree(self, persona):
        html = self._render(persona, score="GPA 3.9 / 4.0")
        assert html.count("GPA 3.9 / 4.0") == 1
        assert html.index("Bachelor of Science") < html.index("GPA 3.9 / 4.0")

    @pytest.mark.parametrize("persona", PERSONAS)
    @pytest.mark.parametrize("extra", [{}, {"score": ""}, {"score": None}])
    def test_no_score_leaves_no_element(self, persona, extra):
        html = self._render(persona, **extra)
        assert 'class="score"' not in html
        assert "None" not in html

    def test_docx_download_shows_the_same_score(self, tmp_path):
        """The download and the preview agree when the document carries a score."""
        import docx

        from generator import _write_docx_from_json_resume

        entry = {**_EDU_DOC["education"][0], "score": "GPA 3.9 / 4.0"}
        out = tmp_path / "edu.docx"
        _write_docx_from_json_resume({"basics": {"name": "Jane Doe"}, "education": [entry]}, out)
        assert [x.text for x in docx.Document(str(out)).paragraphs].count("GPA 3.9 / 4.0") == 1


class TestEducationStudyTypeRender:
    """Every bundled persona renders BOTH `area` and `studyType`.

    Before `fix/b1-education-render`, Classic and Spacious dropped the field of
    study entirely while Modern and Tech showed it
    (`docs/dev/diagnosis/b1-education-render.md` O-1/O-2/O-3). This is the
    exact-set check the enumeration promised: all four personas, asserted here,
    so a fifth added later without `studyType` is visibly uncovered.
    """

    @staticmethod
    def _persona(name):
        from pathlib import Path

        return Path(__file__).resolve().parents[1] / "personas" / "bundled" / f"{name}.html"

    @pytest.mark.parametrize("persona", ["classic", "spacious", "modern", "tech"])
    def test_renders_both_area_and_study_type(self, persona):
        from pdf_render import render_html_string

        html = render_html_string(_EDU_DOC, html_template_path=self._persona(persona))
        assert "Bachelor of Science" in html
        assert "Computer Science" in html

    @pytest.mark.parametrize("persona", ["classic", "spacious", "modern", "tech"])
    def test_never_flips_the_pair(self, persona):
        """`area` must precede `studyType` in document order — render both, never flip."""
        from pdf_render import render_html_string

        html = render_html_string(_EDU_DOC, html_template_path=self._persona(persona))
        assert html.index("Bachelor of Science") < html.index("Computer Science")

    @pytest.mark.parametrize("persona", ["classic", "spacious"])
    def test_area_alone_renders_unchanged(self, persona):
        """No studyType ⇒ no separator: the existing common case is untouched."""
        from pdf_render import render_html_string

        entry = {k: v for k, v in _EDU_DOC["education"][0].items() if k != "studyType"}
        html = render_html_string(
            {"basics": {"name": "Jane Doe"}, "education": [entry]},
            html_template_path=self._persona(persona),
        )
        assert "Bachelor of Science" in html
        assert "—" not in html

    @pytest.mark.parametrize("persona", ["classic", "spacious"])
    def test_study_type_alone_renders_without_a_dangling_separator(self, persona):
        """Institution + field, no degree — reachable (`Education.degree` is nullable)."""
        from pdf_render import render_html_string

        html = render_html_string(
            {
                "basics": {"name": "Jane Doe"},
                "education": [{"institution": "State University", "studyType": "Computer Science"}],
            },
            html_template_path=self._persona(persona),
        )
        assert "State University" in html
        assert "Computer Science" in html
        assert "—" not in html

    @pytest.mark.parametrize("persona", ["classic", "spacious", "modern", "tech"])
    @pytest.mark.parametrize(
        "area, study_type",
        [
            # Doubled: the degree already names the field (item 202).
            ("B.S. in Computer Science", "computer science"),
            # Distinct: both still render.
            ("Bachelor of Science", "Computer Science"),
        ],
    )
    def test_field_shown_exactly_when_the_joiner_shows_it(self, persona, area, study_type):
        """Each persona shows the field iff `json_resume.education_position_text` does.

        The joiner is the canonical rule (.docx, .md, the corpus résumé text); the templates
        read the same rule through the `education_study_type` Jinja global, so the preview,
        the PDF and the downloads print the same text.
        """
        from json_resume import EDUCATION_FIELD_SEPARATOR, education_position_text
        from pdf_render import render_html_string

        entry = {"institution": "State University", "area": area, "studyType": study_type}
        html = render_html_string(
            {"basics": {"name": "Jane Doe"}, "education": [entry]},
            html_template_path=self._persona(persona),
        )
        joined = education_position_text(entry)
        assert area in html
        field_shown = EDUCATION_FIELD_SEPARATOR in joined
        expected = area.casefold().count("computer science") + (1 if field_shown else 0)
        assert html.casefold().count("computer science") == expected

    @pytest.mark.parametrize("persona", ["classic", "spacious", "modern", "tech"])
    def test_doubled_field_renders_once(self, persona):
        """Item 202: "B.S. in Computer Science" with field "Computer Science" shows it once."""
        from pdf_render import render_html_string

        entry = {
            "institution": "State University",
            "area": "B.S. in Computer Science",
            "studyType": "Computer Science",
        }
        html = render_html_string(
            {"basics": {"name": "Jane Doe"}, "education": [entry]},
            html_template_path=self._persona(persona),
        )
        assert "B.S. in Computer Science" in html
        assert html.count("Computer Science") == 1
        assert "—" not in html

    def test_handles_missing_sections_gracefully(self, classic_template_path):
        from pdf_render import render_html_string

        doc = {"basics": {"name": "Just a Name"}}
        html = render_html_string(doc, html_template_path=classic_template_path)
        assert "Just a Name" in html
        # No work section should render
        assert "Experience" not in html
        # No skills section
        assert "Skills" not in html

    def test_raises_when_template_missing(self, tmp_path):
        from pdf_render import render_html_string

        with pytest.raises(FileNotFoundError):
            render_html_string(
                {"basics": {"name": "X"}}, html_template_path=tmp_path / "missing.html"
            )


# -------------------------------------------------------------------
# Cover-letter render — fast, no browser (v1.0.5 Step 6 redesign)
# -------------------------------------------------------------------


@pytest.fixture
def cover_letter_template_path():
    """Resolve the shared business-letter cover-letter template path."""
    from pathlib import Path

    return Path(__file__).resolve().parents[1] / "personas" / "cover_letter.html"


@pytest.fixture
def bundled_css_dir():
    from pathlib import Path

    return Path(__file__).resolve().parents[1] / "personas" / "bundled"


class TestPersonaFontFamily:
    """`persona_font_family` extracts the base body font from a persona CSS so
    the cover-letter preview can match the résumé (plainly)."""

    def test_extracts_single_line_stack(self, bundled_css_dir):
        from pdf_render import persona_font_family

        value = persona_font_family(bundled_css_dir / "classic.css")
        assert "Helvetica Neue" in value
        assert value.endswith("sans-serif")
        assert "\n" not in value

    def test_collapses_multiline_value(self, bundled_css_dir):
        # modern.css and spacious.css wrap the font-family value across lines.
        from pdf_render import persona_font_family

        modern = persona_font_family(bundled_css_dir / "modern.css")
        assert "Roboto" in modern
        assert "Liberation Sans" in modern
        assert modern.endswith("sans-serif")
        assert "\n" not in modern  # newline collapsed

        spacious = persona_font_family(bundled_css_dir / "spacious.css")
        assert "Georgia" in spacious
        assert spacious.endswith("serif")
        assert "\n" not in spacious

    def test_falls_back_when_none(self):
        from pdf_render import _DEFAULT_COVER_LETTER_FONT, persona_font_family

        assert persona_font_family(None) == _DEFAULT_COVER_LETTER_FONT

    def test_falls_back_when_missing_file(self, tmp_path):
        from pdf_render import _DEFAULT_COVER_LETTER_FONT, persona_font_family

        assert persona_font_family(tmp_path / "nope.css") == _DEFAULT_COVER_LETTER_FONT

    def test_falls_back_when_no_rule(self, tmp_path):
        from pdf_render import _DEFAULT_COVER_LETTER_FONT, persona_font_family

        css = tmp_path / "blank.css"
        css.write_text("body { color: #111; }", encoding="utf-8")
        assert persona_font_family(css) == _DEFAULT_COVER_LETTER_FONT


class TestCoverLetterRender:
    """`render_cover_letter_html` renders generated cover-letter text into a
    styled business-letter HTML string. Deterministic — no LLM, no browser."""

    def test_renders_body_text(self, cover_letter_template_path):
        from pdf_render import render_cover_letter_html

        md = (
            "June 4, 2026\n"
            "Hiring Manager, Acme Corp\n\n"
            "Dear Hiring Manager,\n\n"
            "I rebuilt three distributed systems after scaling a platform to 4M users.\n\n"
            "Sincerely,\nPriya Patel"
        )
        html = render_cover_letter_html(
            md,
            font_family='"Helvetica Neue", Helvetica, sans-serif',
            template_path=cover_letter_template_path,
        )
        assert "Hiring Manager, Acme Corp" in html
        assert "distributed systems" in html
        assert "Priya Patel" in html

    def test_injects_font_family_unescaped(self, cover_letter_template_path):
        # The font stack carries double-quotes; they must survive into the
        # <style> block (autoescaping them to &#34; would break the CSS).
        from pdf_render import render_cover_letter_html

        html = render_cover_letter_html(
            "Hello.",
            font_family='"Helvetica Neue", Helvetica, sans-serif',
            template_path=cover_letter_template_path,
        )
        assert '"Helvetica Neue", Helvetica, sans-serif' in html
        assert "&#34;Helvetica Neue&#34;" not in html
        assert "&quot;Helvetica Neue&quot;" not in html

    def test_addressee_lines_break_inline(self, cover_letter_template_path):
        # Single newlines in the header block become <br> (nl2br) so the date /
        # addressee / salutation flow inline with the body — not a styled block.
        from pdf_render import render_cover_letter_html

        md = "June 4, 2026\nHiring Manager\nAcme Corp\n\nDear Hiring Manager,"
        html = render_cover_letter_html(
            md,
            font_family="serif",
            template_path=cover_letter_template_path,
        )
        assert "<br" in html  # nl2br emitted line breaks within the block

    def test_blank_lines_make_paragraphs(self, cover_letter_template_path):
        from pdf_render import render_cover_letter_html

        md = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
        html = render_cover_letter_html(
            md,
            font_family="serif",
            template_path=cover_letter_template_path,
        )
        assert html.count("<p>") >= 3

    def test_empty_markdown_does_not_crash(self, cover_letter_template_path):
        from pdf_render import render_cover_letter_html

        html = render_cover_letter_html(
            "",
            font_family="serif",
            template_path=cover_letter_template_path,
        )
        # Shell still renders; the cover-letter container is present.
        assert "cover-letter" in html

    def test_raises_when_template_missing(self, tmp_path):
        from pdf_render import render_cover_letter_html

        with pytest.raises(FileNotFoundError):
            render_cover_letter_html(
                "Hi.",
                font_family="serif",
                template_path=tmp_path / "missing.html",
            )


# -------------------------------------------------------------------
# End-to-end PDF render — slow, requires Chromium installed
# -------------------------------------------------------------------


def _chromium_available() -> bool:
    """Detect whether the Playwright browser binary is installed."""
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch()
            browser.close()
        return True
    except Exception:
        return False


@pytest.mark.slow
@pytest.mark.skipif(
    not _chromium_available(),
    reason="Chromium not installed — run `python -m playwright install chromium`",
)
class TestPdfRenderEndToEnd:
    def test_writes_real_pdf(self, classic_template_path, tmp_path):
        from pdf_render import render_pdf

        doc = {
            "basics": {
                "name": "Test Resume",
                "label": "Engineer",
                "email": "test@example.com",
            },
            "work": [
                {
                    "name": "Acme Cloud",
                    "position": "SRE",
                    "startDate": "2023",
                    "endDate": "present",
                    "highlights": ["Built something deterministic."],
                }
            ],
        }

        output = tmp_path / "out.pdf"
        result = render_pdf(doc, html_template_path=classic_template_path, output_pdf_path=output)
        assert result.exists()
        assert result.stat().st_size > 1000  # something more than an empty PDF
        # Verify the PDF magic bytes
        assert result.read_bytes()[:4] == b"%PDF"

    def test_pdf_contains_resume_text(self, classic_template_path, tmp_path):
        """Round-trip: render PDF, re-extract text via pdfplumber,
        verify the candidate name + a highlight are in the rendered text."""
        import pdfplumber

        from pdf_render import render_pdf

        doc = {
            "basics": {"name": "Roundtrip Candidate", "label": "Engineer"},
            "work": [
                {
                    "name": "Test Co",
                    "position": "SRE",
                    "startDate": "2023",
                    "endDate": "present",
                    "highlights": ["Stamped this exact sentence into a PDF."],
                }
            ],
        }
        output = tmp_path / "rt.pdf"
        render_pdf(doc, html_template_path=classic_template_path, output_pdf_path=output)

        with pdfplumber.open(str(output)) as pdf:
            full_text = "\n".join((page.extract_text() or "") for page in pdf.pages)

        assert "Roundtrip Candidate" in full_text
        assert "Stamped this exact sentence into a PDF." in full_text


@pytest.mark.slow
@pytest.mark.skipif(
    not _chromium_available(),
    reason="Chromium not installed — run `python -m playwright install chromium`",
)
class TestCoverLetterPdfRenderEndToEnd:
    """The cover-letter `.pdf` output (feat/cover-letter-formats). Renders
    through the SAME `personas/cover_letter.html` shell that feeds the Step-6
    preview, so the download is byte-faithful to what the user previewed."""

    def test_writes_real_pdf(self, cover_letter_template_path, tmp_path):
        from pdf_render import render_cover_letter_pdf

        md = (
            "June 4, 2026\n"
            "Hiring Manager, Acme Corp\n\n"
            "Dear Hiring Manager,\n\n"
            "I rebuilt three distributed systems after scaling a platform to 4M users.\n\n"
            "Sincerely,\nPriya Patel"
        )
        output = tmp_path / "cover.pdf"
        result = render_cover_letter_pdf(
            md,
            font_family='"Helvetica Neue", Helvetica, sans-serif',
            template_path=cover_letter_template_path,
            output_pdf_path=output,
        )
        assert result.exists()
        assert result.stat().st_size > 1000
        assert result.read_bytes()[:4] == b"%PDF"

    def test_pdf_contains_cover_letter_text(self, cover_letter_template_path, tmp_path):
        """Round-trip: render, re-extract via pdfplumber, verify the addressee
        and a body sentence survived into the rendered PDF."""
        import pdfplumber

        from pdf_render import render_cover_letter_pdf

        md = (
            "June 4, 2026\n"
            "Hiring Manager, Test Co\n\n"
            "Dear Hiring Manager,\n\n"
            "Stamped this exact cover-letter sentence into a PDF.\n\n"
            "Sincerely,\nRoundtrip Candidate"
        )
        output = tmp_path / "cover_rt.pdf"
        render_cover_letter_pdf(
            md,
            font_family="serif",
            template_path=cover_letter_template_path,
            output_pdf_path=output,
        )

        with pdfplumber.open(str(output)) as pdf:
            full_text = "\n".join((page.extract_text() or "") for page in pdf.pages)

        assert "Hiring Manager, Test Co" in full_text
        assert "Stamped this exact cover-letter sentence into a PDF." in full_text
        assert "Roundtrip Candidate" in full_text


# -------------------------------------------------------------------
# Item 49: render_pdf must leave nothing in the template's folder
# -------------------------------------------------------------------


class _ListingBrowserFake:
    """A stand-in for ``sync_playwright()`` that records the template folder's
    listing at every browser step, so a file that exists there only DURING a
    render (and is cleaned up afterwards) is still seen. Item 49: a render that
    was killed mid-way left ``personas/bundled/tmp*.html`` behind."""

    def __init__(self, folder):
        self.folder = folder
        self.listings: list[tuple[str, list[str]]] = []

    def _snap(self, step):
        self.listings.append((step, sorted(p.name for p in self.folder.iterdir())))

    def __call__(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    @property
    def chromium(self):
        return self

    def launch(self, args=None):
        return self

    def new_page(self):
        return self

    def close(self):
        pass

    def goto(self, url, wait_until=None):
        self._snap("goto")

    def set_content(self, html, wait_until=None):
        self._snap("set_content")

    def pdf(self, path, **kwargs):
        self._snap("pdf")
        from pathlib import Path

        Path(path).write_bytes(b"%PDF-fake")


class TestRenderPdfLeavesTemplateFolderAlone:
    def test_no_file_appears_in_the_bundled_folder_during_a_render(
        self, classic_template_path, tmp_path, monkeypatch
    ):
        import playwright.sync_api

        from pdf_render import render_pdf

        folder = classic_template_path.parent
        before = sorted(p.name for p in folder.iterdir())
        fake = _ListingBrowserFake(folder)
        monkeypatch.setattr(playwright.sync_api, "sync_playwright", fake)

        render_pdf(
            {"basics": {"name": "Item Fortynine"}},
            html_template_path=classic_template_path,
            output_pdf_path=tmp_path / "out.pdf",
        )

        assert fake.listings, "the fake browser was never driven; nothing was checked"
        for step, listing in fake.listings:
            assert listing == before, (
                f"a file appeared in {folder} at the browser's {step!r} step: "
                f"{sorted(set(listing) - set(before))}"
            )
        assert sorted(p.name for p in folder.iterdir()) == before


@pytest.mark.slow
@pytest.mark.skipif(
    not _chromium_available(),
    reason="Chromium not installed — run `python -m playwright install chromium`",
)
class TestRenderPdfStillAppliesTheTemplatesCss:
    def test_relative_stylesheet_is_applied(self, tmp_path):
        """The template's ``<link href="x.css">`` resolves against the
        template's own folder. The marker text exists only in the CSS, so it
        reaches the PDF only if the stylesheet loaded."""
        import pdfplumber

        from pdf_render import render_pdf

        folder = tmp_path / "persona"
        folder.mkdir()
        (folder / "x.css").write_text(
            'body::after { content: "CSSMARKERFORTYNINE"; }\n', encoding="utf-8"
        )
        html = folder / "x.html"
        html.write_text(
            '<!doctype html><html><head><link rel="stylesheet" href="x.css"></head>'
            "<body><p>{{ basics.name }}</p></body></html>\n",
            encoding="utf-8",
        )
        output = tmp_path / "out.pdf"
        render_pdf(
            {"basics": {"name": "Item Fortynine"}},
            html_template_path=html,
            output_pdf_path=output,
        )
        with pdfplumber.open(str(output)) as pdf:
            text = "\n".join((page.extract_text() or "") for page in pdf.pages)
        assert "Item Fortynine" in text
        assert "CSSMARKERFORTYNINE" in text
        assert sorted(p.name for p in folder.iterdir()) == ["x.css", "x.html"]
