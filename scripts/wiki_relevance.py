#!/usr/bin/env python3
"""Wiki-relevance classification — the single source of truth for "does this changed
path count toward wiki-staleness drift."

**Why this exists.** `scripts/wiki_freshness.py`'s drift counter and
`hooks/wiki-freshness-reminder.sh`'s post-commit nudge both used to count every
changed file except `docs/wiki/` and `docs-site/` themselves. That silently counted
process/provenance churn — `docs/dev/handoffs/`, `docs/dev/ledger/`,
`docs/dev/work/items/`, `docs/dev/diagnosis/`, `tests/`, `ui_pages/` — none of which a
wiki page ever cites, as real drift. This project's own `docs/wiki/log.md` records the
same false-positive shape tripping the 75-file merge-blocking gate twice before
(`chore/wiki-refresh-v109` 2026-07-30, `feat/context-structure-review-skill`
2026-07-24), each time patched with a one-off manual triage instead of a structural
fix — guaranteeing a third recurrence, which is what surfaced this module
(`docs/dev/diagnosis/wiki-freshness-relevance-classification.md`).

**Design, mirrored from `tests/test_egress_allowlist.py`'s `SANCTIONED_EGRESS_FILES`**
— the only existing precedent in this repo for a maintained classification list that
cannot silently rot: a directory or file matching here is EXPLICITLY accounted for,
and `tests/test_wiki_relevance_classification.py` fails the moment a new top-level
entry appears that isn't (forcing a conscious decision) or a listed entry no longer
exists (forcing cleanup) — never a silent default in either direction for anything
this module doesn't already know about.

**Classification is not exhaustive to the individual-file level everywhere** — most of
the repo falls under a directory-prefix rule. Two directories are known MIXED (mostly
irrelevant, but containing specific files a wiki page genuinely cites): `scripts/`
(dev tooling, but the wiki cites the gate, the docs toolchain and some guards) and
`docs/dev/perf/` (one-off performance investigations, but `PERFORMANCE_HISTORY.md` is
cited). Which files those are is not restated here: `RELEVANT_OVERRIDES` lists them, and a
test derives the same set from the wiki and fails when the two disagree. Everything not
explicitly classified as irrelevant or mixed defaults to relevant — production code
and canonical docs are the common case, not the exception.
"""

from __future__ import annotations

# Directories (repo-relative POSIX, trailing slash) wholesale wiki-irrelevant: never
# a wiki source, by construction — process/provenance/test-infrastructure directories
# that generate many files per branch.
IRRELEVANT_PREFIXES = frozenset(
    {
        "docs/wiki/",  # the artifact itself
        "docs-site/",  # the Fumadocs projection of the wiki
        "docs/dev/handoffs/",  # session handoffs — process record
        "docs/dev/ledger/",  # provenance ledger — process record
        "docs/dev/diagnosis/",  # evidence dossiers — process record
        "docs/dev/blast-radius/",  # C-10 consumer enumerations — process record
        "docs/dev/reviews/",  # review archive — provenance model, never ingested
        "docs/dev/prov/",  # provenance spec — process meta, not wiki-cited
        "docs/dev/work/items/",  # per-item filings — BOARD.md is generated FROM these
        "docs/work/",  # isidium-store governed tracking root (cards + config.toml) — an indexed tier, not curated wiki content (round 7l.5); the store is its only writer
        "docs/dev/archive/",  # archived designs (Epic D D2) — frozen records, never updated
        "docs/dev/flake-rates/",  # CI flake-rate measurement store — process/telemetry
        # record (per-run JSONL shards), never a wiki source; see
        # docs/dev/blast-radius/flake-rate-measurement.md
        "docs/screenshots/",  # image assets, not text a wiki page cites
        "evals/golden/",  # committed eval dataset (cells, fixtures, manifest): data, not a wiki source;
        # about four files per cell would reach the merge-blocking limit on their own.
        # evals/golden_set.py (the code) stays wiki-relevant; see
        # docs/dev/blast-radius/eval-dataset-format.md
        "docs/ux/",  # one-off UX audit / capture-process docs, not wiki-cited
        "tests/",  # the wiki documents production modules, never test files
        "ui_pages/",  # UX test page-object infrastructure
        ".claude/",  # Claude Code local settings
        ".claude-plugin/",  # the sartor plugin manifest
        ".githooks/",
        ".github/",
        "commands/",  # plugin slash-command definitions
        "agents/",  # plugin subagent definitions
        "skills/",  # plugin skill definitions
        "configs/",  # gitignored per-user data (near-empty in git, .gitkeep only)
        "resumes/",  # gitignored per-user data
        "output/",  # gitignored per-user data
        "logs/",  # gitignored telemetry log
    }
)

# Specific files (repo-relative POSIX) wholesale irrelevant despite not falling under
# an IRRELEVANT_PREFIXES directory.
IRRELEVANT_FILES = frozenset(
    {
        "docs/dev/work/BOARD.md",  # generated FROM docs/dev/work/items/ — not itself a source
        "CHANGELOG.md",  # release notes, not a wiki source
        "CHANGELOG-archive.md",
        "docs/bundled_templates_LICENSE.md",
        # dev-process errata for one epic's execution method — same process-record
        # character as the study above and as docs/dev/diagnosis/; never cited by a
        # wiki page. Consumer enumeration:
        # docs/dev/blast-radius/epic-a-chain-design-corrections.md
        "docs/dev/epic-a-chain-design-corrections.md",
        # contract/runbook for the N=1 baseline pipeline (item 84) — agent
        # orchestration tooling, same character as the hooks/ / commands/ /
        # agents/ / .claude/ prefixes above ("agent tooling, not product");
        # zero validated runs at classification time. Revisit on the first
        # authorized run. Consumer enumeration:
        # docs/dev/blast-radius/n1-baseline-pipeline.md
        "docs/dev/n1-baseline-pipeline.md",
        # screenshot-capture runbook, moved from docs/ux/ (an irrelevant prefix) by Epic D
        # D2 — keeps the classification it had there. docs/dev/blast-radius/docs-split.md
        "docs/dev/screenshot-capture.md",
        # maintainer how-to for adding a route and keeping the typing/docstring floors green
        # (item 7) — a runbook of the same character as the two entries above, never cited by
        # a wiki page. Consumer enumeration: docs/dev/blast-radius/chore-memory-consolidation.md
        "docs/dev/engineering-recipes.md",
        # how-to for making and running your own real eval fixture (item 16) — a runbook of the
        # same character, never cited by a wiki page; the harness it drives (evals/) stays
        # relevant. Consumer enumeration: docs/dev/blast-radius/run-d1-correctness.md
        "docs/dev/real-fixtures.md",
        # machine-read old -> new path map written by scripts/docs_move.py (Epic D D2)
        "docs/dev/moved-paths.json",
    }
)

# Directories that are MOSTLY irrelevant (dev tooling / one-off investigation docs)
# but contain specific files a wiki page genuinely cites — default irrelevant, the
# RELEVANT_OVERRIDES entries below are the exception.
MIXED_PREFIXES = frozenset({"scripts/", "docs/dev/perf/"})

# Files inside a MIXED_PREFIXES directory that DO count toward drift: exactly the ones a
# wiki page cites. `test_relevant_overrides_equal_wiki_cited_mixed_files` derives that set
# from docs/wiki/ and fails, in both directions, the moment this list disagrees with it —
# so a new wiki cite of a scripts/ file is a gate failure here, not silent under-counting.
#
# Explicit on purpose, not derived at call time (item 153, owner's choice 2026-10-06):
# deriving would read every wiki page in each process that classifies a scripts/ path —
# measured 85-200 ms warm against a 7 ms import of this module — and the post-commit
# reminder hook classifies on every `git commit`. The test pays that cost once, in the
# gate, instead. docs/dev/diagnosis/wiki-relevance-cited-scripts.md has the measurements.
RELEVANT_OVERRIDES = frozenset(
    {
        "docs/dev/perf/PERFORMANCE_HISTORY.md",
        "scripts/build_vector_index.py",
        "scripts/capture_screenshots.py",
        "scripts/check_doc_frontmatter.py",
        "scripts/check_doc_links.py",
        "scripts/check_doc_single_home.py",
        "scripts/check_docs_projection_fresh.py",
        "scripts/check_docs_site_mermaid.py",
        "scripts/ci_wait.py",
        "scripts/doc_corpus.py",
        "scripts/doc_lints.py",
        "scripts/doc_registry.py",
        "scripts/docs_move.py",
        "scripts/enforcement/adapters/claude_dispatcher.py",
        "scripts/enforcement/adapters/git_hook.py",
        "scripts/enforcement/adapters/hook.py",
        "scripts/enforcement/ci_backstop.py",
        "scripts/enforcement/guards/block_subagent_git_stash.py",
        "scripts/enforcement/guards/route_security_lint.py",
        "scripts/enforcement/path_rules.py",
        "scripts/gate.py",
        "scripts/generate_openapi_spec.py",
        "scripts/prompt_lock.py",
        "scripts/project_docs_to_mdx.py",
        "scripts/release_version.py",
        "scripts/verify_doc_template.py",
        "scripts/wiki_cites.py",
        "scripts/wiki_freshness.py",
        "scripts/work_items.py",
    }
)

# Top-level entries (repo root, `docs/`'s immediate children, `docs/dev/`'s immediate
# children) this module has consciously classified as RELEVANT — i.e. not itself an
# irrelevant/mixed prefix, but explicitly acknowledged rather than an unreviewed gap.
# `test_wiki_relevance_classification.py` asserts every CURRENT top-level entry at
# these three levels is in this set OR accounted for by one of the frozensets above —
# never silently defaulted without a decision having been made.
KNOWN_RELEVANT_TOP_LEVEL = frozenset(
    {
        # repo root — production code
        "app.py",
        "analyzer.py",
        "call_identity.py",
        "config.py",
        "corpus_to_json_resume.py",
        "demo_fixtures.py",
        "docx_to_persona_html.py",
        "generator.py",
        "hardening.py",
        "instance.py",
        "json_resume.py",
        "parser.py",
        "pdf_render.py",
        "preflight.py",
        "sartor_home.py",
        "save_key.py",
        "scraper.py",
        "db",
        "dashboard",
        "recall",
        "blueprints",
        "onboarding",
        "web_infra",
        "starters",
        "static",
        "templates",
        "personas",
        "evals",
        # repo root — canonical docs / project-identity files
        "AGENTS.md",
        "CLAUDE.md",
        "README.md",
        "SECURITY.md",
        "CONTRIBUTING.md",
        "vision.md",
        "alembic.ini",
        "pyproject.toml",
        "llms.txt",
        # repo root — config/meta files, low-volume, safe to count by default
        "ACCESSIBILITY.md",
        "CODE_OF_CONDUCT.md",
        "LICENSE",
        "LICENSES",
        "REUSE.toml",
        ".dockerignore",
        ".editorconfig",
        ".gitattributes",
        ".gitignore",
        ".git-blame-ignore-revs",
        "Dockerfile",
        "image-constraints.lock",  # the image's exact package versions (item 255)
        "promptfooconfig.yaml",
        # container directories (their own children are classified individually below/
        # elsewhere; the container itself still needs an explicit acknowledgment so the
        # audit's top-level enumeration has no unreviewed gap)
        "docs",
        "docs/dev",
        "docs/dev/work",  # SCHEMA.md defaults relevant; items/ and BOARD.md carved out separately
        # docs/ immediate children
        "docs/user",  # user-tier docs (Epic D D2); files below default relevant
        "docs/governance",
        # docs/dev/ immediate children (subdirectories not already in the prefix sets,
        # and every loose top-level docs/dev/*.md file)
        "docs/dev/excellence-walk",  # the wiki's excellence-walk pages are built FROM this
        "docs/dev/AGENT_FAILURE_PATTERNS.md",
        "docs/dev/AGENT_HANDOFF_TEMPLATE.md",
        "docs/dev/PRODUCT_SHAPE.md",  # moved from docs/ (Epic D D2)
        "docs/dev/README.md",  # dev front door (Epic D D2)
        "docs/dev/architecture.md",  # moved from docs/ (Epic D D2)
        "docs/dev/system-model.md",  # moved from docs/ (Epic D D2)
        "docs/dev/EXTRACTION.md",
        "docs/dev/GROUNDING_METRIC.md",
        "docs/dev/RELEASE_ARC.md",
        "docs/dev/RELEASE_CHECKLIST.md",
        "docs/dev/decisions.md",
        "docs/dev/doc-style-guide.md",
        "docs/dev/docs-ia-design.md",
        "docs/dev/docs-site-deploy.md",
        "docs/dev/documentation-architecture.md",
        "docs/dev/eval-redesign-design.md",
        "docs/dev/handoff-integrity-design.md",
        "docs/dev/keep-ledger.md",
        "docs/dev/memory-architecture.md",
        "docs/dev/nursery.md",
        "docs/dev/bundled-templates.md",  # maintainer half of docs/user/templates.md (Epic D D3)
        "docs/dev/releasing.md",  # maintainer publishing runbook, out of install.md (Epic D D3)
        "docs/dev/starters.md",  # the install scripts' contract (item 145, run k1-install)
        "docs/dev/maintainer-lane.md",  # owner session protocol, split out of AGENTS.md (O-2, D3)
        "docs/dev/diagnostics.md",  # per-tab diagnostics console reference (Epic D D3)
        "docs/dev/tooling.md",  # hooks/guards/commands/subagents/skills roster (Epic D D3)
        "docs/dev/unattended-runs.md",  # the unattended-run method (item 221, 2026-12-14)
        "docs/dev/record-errata.md",  # corrections to records, never rewrites (item 206, 2026-12-14)
        "docs/dev/run-unit-orientation.md",  # what each unit of a long run reads first (feat/run-queue-loop)
    }
)


def is_wiki_relevant(path: str) -> bool:
    """True if a repo-relative POSIX path should count toward wiki-staleness drift."""
    if path in IRRELEVANT_FILES:
        return False
    if path in RELEVANT_OVERRIDES:
        return True
    if any(path.startswith(prefix) for prefix in IRRELEVANT_PREFIXES):
        return False
    # Mixed prefix and not in RELEVANT_OVERRIDES (checked above) -> irrelevant;
    # otherwise default: relevant (production code, canonical docs, etc.).
    return not any(path.startswith(prefix) for prefix in MIXED_PREFIXES)


def filter_relevant(paths: list[str]) -> list[str]:
    """The subset of `paths` that count toward wiki-staleness drift."""
    return [p for p in paths if is_wiki_relevant(p)]
