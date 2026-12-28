```toml
schema = 1
id = 68
kind = "item"
title = "The Step-5 lock reason names Compose only — wrong for an empty analyze-time `career_corpus`, where recovery is outside the rail"
status = "closed"
decision_owner = "user"
branches = ["chore/run-d1-correctness"]
refs = [
  "static/app.js",
  "hardening.py",
  "docs/dev/diagnosis/wizard-rail-frozen-composition-gate.md",
]
summary = "Step 5 has two lock causes; the server now says which one it is, and the page names the way out that works."
resolution = "The answers the wizard reads carry composition_lock_reason; an analysis with no active role now sends the user to the Career corpus tab and a new analysis, not to Compose."
verified_by = [
  "tests/test_composition_lock_reason.py::test_detail_and_compose_answers_give_the_reason",
  "tests/test_composition_lock_reason.py::test_both_analyze_routes_give_the_reason",
  "tests/ux/regression/test_20260809_wizard_rail_frozen_gate.py::test_step5_lock_names_the_career_corpus_when_the_analysis_found_no_role",
]
```

**The message.** `_wizardLockReason(5)` says: *"Save your composition in Compose (step 3)
first — Generate builds the documents from exactly what you approved there."* It is the
text on both the refusal toast and the greyed rail button's `title`, and it is a strict
improvement over the generic "Run ANALYZE first (step 1)" it replaced.

**It is right for one of the two ways Step 5 can be locked, and wrong for the other.**
`hardening.frozen_composition_doc` returns `None` on three conditions, which collapse
into two user-visible causes:

1. **No assemblable frozen document** — Compose was skipped, or Save-and-continue
   produced a contentless document. Recovery *is* Compose. The message is correct.
2. **Empty analyze-time `career_corpus`** — the candidate had zero active roles when
   analyze ran, so the snapshot is `[]` however diligently they then work in Compose.
   Recovery is **outside the rail entirely**: open the Career Corpus top tab, add or
   un-retire a role, then re-run analyze (step 1) to take a fresh snapshot. Following the
   message here sends the user to a step that cannot possibly unlock the one they want —
   the worst kind of wrong instruction, because it looks actionable.

Case 2 is not hypothetical: it is the exact scenario item 20's tightened predicate
deliberately locks out (see item 67), and A1b's role-level soft-retire makes "every role
retired" a state a user can reach in a few clicks.

**Why this is not a copy edit.** The client cannot tell the two cases apart. It holds one
boolean, `_compositionFrozen`, sourced from the server's answer to a yes/no question. The
server knows *which* of the three conditions failed and does not say. Distinguishing them
means widening what `/api/applications/<id>` and the `/composition` POST return — a
reason code alongside the boolean — which is a payload-shape change to a shared contract,
with the consumer enumeration (C-10) and the OpenAPI surface that implies. That is why
this was deferred out of the item-20 sprint rather than patched with a guess.

**A cheaper option exists and is not obviously worse** (neither evaluated nor endorsed):
leave the payload alone and widen the message to name both recoveries in one sentence.
It costs nothing and is never actively wrong, but it makes every locked user read a
branch that applies to one of them. Whether the honest-but-noisy message or the
structured reason code is the right trade is a product-voice decision — hence
`decision_owner = "user"`.

## Updates

### 2026-08-09 — filed at `fix/wizard-rail-frozen-composition-gate` close-out (Epic A, item 20 sprint)

Deferred out of the item-20 sprint, which recorded it in the commit message as filed not
fixed. No `epic` pointer set, matching items 63–67.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-68` (round 1, "The owner's picks, 2026-12-18"): "Reason code from the server" (differs). The doc: "A payload change: consumers enumerated first (C-10), run D".
- **Run:** D1 ("68 (consumer list first)"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-28 -- closed on `chore/run-d1-correctness` (run `d1-correctness`, unit `lock68`)

Still true when re-checked. `hardening.composition_lock_reason` gives `empty_corpus` or `not_approved`, built on
`frozen_composition_doc`, whose return is unchanged. Both analyze answers, the application detail and both `/composition`
answers carry it. The consumer list, the choices and what was not seen:
`docs/dev/diagnosis/run-d1-correctness/lock68.md`.
