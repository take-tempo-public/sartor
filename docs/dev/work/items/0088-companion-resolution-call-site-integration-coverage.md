```toml
schema = 1
id = 88
kind = "item"
title = "Integration coverage for the four companion-resolution call sites (3 preview routes + PDF render)"
status = "closed"
decision_owner = "agent"
branches = ["fix/b1-stale-template-companions", "chore/run-f1-followups"]
refs = [
  "generator.py",
  "pdf_render.py",
  "docx_to_persona_html.py",
  "docs/dev/blast-radius/b1-stale-template-companions.md",
  "docs/dev/diagnosis/run-f1-followups/tests88.md",
]
summary = "The 3 preview routes + _render_pdf_from_json pass the refreshed companion; today only a manual grep verifies it."
resolution = "All four call sites are tested with an absent and a stale companion, in the default pytest; each test fails when its site stops refreshing."
verified_by = [
  "tests/test_live_preview_route.py::TestEveryRenderUsesTheRefreshedCompanion::test_preview_routes",
  "tests/test_live_preview_route.py::TestEveryRenderUsesTheRefreshedCompanion::test_pdf",
]
```

**Origin.** Raised by the `fix/b1-stale-template-companions` Sonnet refuter as
`F2-render-pdf-wiring-untested`, judged CONFIRMED-but-defer by the closer's
orchestrator: the coverage gap is real, but closing it is a test-architecture
decision outside B1a's brief, not an implementation correction.

**The gap, reproduced.** `generator._render_pdf_from_json` calls
`pdf_render.html_template_path_for` at `generator.py:161` and `:219`. Its only
appearance under `tests/` is a docstring mention at
`tests/test_docx_to_persona_html.py:91`; no test drives `generate_resume(...,
output_format=".pdf")` through to a resolved template. The `.pdf` hits in
`tests/test_generate_cover_letter_formats.py:177,212` go through the
cover-letter renderer — a different function — not this path.

**Why this is lower risk than "untested" implies.**
`pdf_render.html_template_path_for` (`pdf_render.py:59-68`) is exactly `return
html if html.exists() else None` — byte-for-byte the same predicate
`resolve_companion_html` uses on its own absent branch (`if not
html_path.exists(): generate`). The `html_template is None` → bundled-Classic
fallback at `generator.py:263-273` is untouched by this branch. The swap is
behavior-preserving by inspection, and the staleness arm it depends on
(`companion_stamp_is_current`) is covered at module level by the tests added
on this branch (`tests/test_docx_to_persona_html.py`).

**Why deferred rather than fixed here.** Real PDF rendering is
Playwright/Chromium, and the existing PDF tests are skipif-gated
(`tests/test_pdf_render.py:369`, `:431`) — a faithful integration test would
skip in the default `pytest` the gate runs, adding no assurance to the gate
that actually blocks a merge. The alternative — monkeypatching a `render_pdf`
seam to assert only the resolved template path — introduces a new test seam
for a call site that is one of four structurally identical ones, and picking
that shape is a design decision, not a fix to what B1a shipped.

**Scope for the eventual fix.** Cover all four companion-resolution call
sites together, not just the PDF one: the three `blueprints/templates.py`
preview routes and `generator._render_pdf_from_json`. Assert each passes the
**refreshed** companion (post-`resolve_companion_html`), not merely a
resolved one — today the wiring is verified only by the blast-radius
dossier's manual `git grep -n html_template_path_for` check
(`docs/dev/blast-radius/b1-stale-template-companions.md`, "Verification"
section), which is a human step, not a gate.

## Updates

### 2026-08-12 — filed during `fix/b1-stale-template-companions` close-out (B1a closer)

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Pull in before the alpha".
- **Run:** D2 ("88's end-to-end template test"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-29 -- all four sites covered, and closed (run `f1-followups`, unit `tests88`)

Ten cases: the three preview routes and both PDF entry points (markdown, and a ready JSON Resume), each with an absent
and a stale companion. They read what was rendered, not which function was called. For the PDF, `pdf_render.render_pdf`
is replaced by the HTML step before Chromium, so nothing is skipped in the gate; no new seam was added.

**Found on the way, not fixed:** the cover letter does not use this step. An uploaded template with no companion gives
the letter the default font until a resume preview has generated one. Pinned as a strict expected failure,
`tests/test_live_preview_route.py::test_cover_letter_uses_the_uploaded_font_before_any_resume_render`, for the owner.
