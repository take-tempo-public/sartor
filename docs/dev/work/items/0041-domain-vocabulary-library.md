```toml
schema = 1
id = 41
kind = "item"
title = "Domain-vocabulary library for Compose drafting"
status = "blocked"
decision_owner = "user"
blocked_on = "a paid before-and-after of the three drafting prompts: needs the owner's spend approval"
branches = ["chore/run-b-evalprep"]
refs = ["docs/dev/RELEASE_ARC.md", "analyzer.py", "evals/field_vocabulary.py", "docs/dev/diagnosis/run-b-evalprep/vocab41.md"]
summary = "Field-vocabulary instruction and eval-only score built; the effect is not measured."
```

Owner-captured 2026-08-03 during Final March planning: a library of domain
vocabularies and practices the Compose drafting calls can leverage so resumes use
the language of the JD's domain. Two hard constraints from the owner: no research
at compose time — (1) latency, (2) the product claim that the only thing leaving
the system is the LLM requests. So this is local, curated data shipped with or
imported into the product, consulted at prompt-assembly time.

## Updates

### 2026-08-04 — filed during chore/v11-march-kickoff

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Pull in before the alpha".
- Scope (owner, chat, "The owner's go-ahead on the scope recommendations, 2026-12-18"): "the recommendation was to reconsider pulling it in. That is not read as an answer; it is asked again in round 3 (`a3-41`)."
- `a3-41` (round 3, "Round 3 picks, 2026-12-18"): "Keep it in: draft a design for me first". Note: "the goal here is not to match the job description language too closely, but to match industry standard language for the job field and title. present ideas as to how to approach this efficiently with defferred as a remaining option".
- `a4-41` (round 4, "Round 4 picks and the PyPI project compared, 2026-12-18"): "(a) and (c) together" (the doc: "the prompt instruction in run B, and a measure of field-standard language").
- **Run:** B ("the field-vocabulary instruction and its measure (41)"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-26 -- the instruction and the score built (run `b-evalprep`, unit `vocab41`)

The pick `a4-41` overrides the deferral to 1.1.x. Built: one shared rule in the summary, gap-fill and suggest-skills
prompts (`analyzer.py`, `_FIELD_VOCABULARY_RULE`, `PROMPT_VERSION` `2026-12-27.1`), and
`evals/field_vocabulary.py`, which counts a profession's golden skill names in a drafted text. The curated library in
the first paragraph above was not picked and not built. **The prompt change was not measured:** the run allowed no paid
call here. Details and what to run next: `docs/dev/diagnosis/run-b-evalprep/vocab41.md`.
