# Diagnosis — scroll-flake "mode C": wizard-rail smooth-scroll corrupts an unrelated later baseline

> **Status: FIXED, round 7 (O-19).** `html, body { overflow-anchor: none; }`
> in `static/style.css`, landed after both F-8 JS-timing attempts failed.
> A/B against the REAL target test, same session/machine: fix arm **0/20**
> failures (6-loader saturation) + **0/12** (unsaturated), vs. control arm
> **6/20** failures in the same session (same `dy==dh` signature: `300->369`,
> `369->1368`, `416->485`, `300->306`). Full UX suite shows 1 unrelated
> failure with the fix applied AND 1 unrelated (different) failure on
> baseline with no fix at all — confirmed pre-existing suite-level
> flakiness, not a regression from this change (see O-19 for the full
> attribution trail). Read O-19 for the details; the history below (O-1
> through F-8) remains the evidence record for how this was found and why
> six other framings died first.
>
> **Status: no fix. Read O-9/O-10/O-11 AND O-18 before anything else here.**
>
> **What is observed:** when the corpus list's second-stage layout lands,
> `window.scrollY` shifts by **exactly** the document's height growth —
> `dy == dh`, verified at `+69` and at `+25054` in the same run, with no
> scroll event of any kind. Consistent with Chromium **scroll anchoring**.
>
> **What grows** (O-12, measured not assumed): `#mergeSuggestionsList`
> (24956px). **`#corpusExperienceList` is 1308px and never grows** — which
> is why round 4's fix, placed there, never had a chance.
>
> **What is NOT observed:** what makes it fire. The same growth lands in
> the same window in 5 of 6 control runs and shifts `y` in only 1 (O-10),
> and a probe that forces that ordering on demand does not fire it at all
> (O-13, 0 shifts in 4 armed runs). Growth-in-the-window is necessary, not
> sufficient. **No fix can be honestly measured until this is closed.**
>
> **Round 6, all three synthetic arms NEGATIVE — two fresh wild captures
> (O-18) pinned the actual mechanism — then TWO fix attempts built on that
> mechanism, BOTH FALSIFIED (F-8).** Timing (arm A, O-14), no preceding
> shrink (arm B, O-16), and an active `_restoreScrollY` settle loop (arm C,
> O-17) were each tested singly and refuted (0/31 armed runs combined
> shifted). Capturing more wild failures (O-18) then showed the precise
> mechanism: `refreshCorpus()`'s fire-and-forget `refreshMergeSuggestions()`
> call straggles past its own cycle's exit and lands unprotected. **Both
> attempts to fix that (F-8) made the REAL target test WORSE, not better —
> attempt 2's own measurement: 4 failures in 10 unsaturated runs (40%),
> worse than the original ~1-in-6 rate UNDER saturation.** Both reverted in
> full. **No fix has landed on this defect, ever, on any branch.**
>
> **Six framings are dead — do not rebuild on any of them without a NEW
> mechanism:** `prefers-reduced-motion` (**F-3**, made the real test
> worse), a second/late `_wizardRender()` call (**F-4**, 6/6 runs show
> exactly one, always early), the max-scroll clamp (**F-5**, an artifact of
> the isolated instrument's 1206px page), list-scoped `overflow-anchor:
> none` (**F-6**, refuted against its own pre-registered prediction,
> reverted), the wizard rail itself (**F-7**: the `300 -> 369` signature
> this branch is named after is a `+69`/`+69` height-tracking shift, not a
> scroll to `#panelJD`), and — the newest, read it in full before
> attempting anything here — **protecting `refreshMergeSuggestions()`'s own
> growth, however placed** (**F-8**: closes the straggler window O-18
> found, but widens the overlapping-invocation window instead — a
> genuinely harder problem, not a smaller version of the same one).
>
> **The branch name and this file's title are historical, not
> descriptive.** Every framing that died here was born on an isolated
> instrument and killed by the real test; round 5 is specified to keep
> that ordering.
> **Branch:** `fix/ux-scroll-wizard-rail-flake`

---

## Symptom

`test_corpus_reload_preserves_scroll_position`
(`tests/ux/regression/test_20260708_busy_states_and_chip.py`) is a real
~10-20% flake, `scroll position not preserved: <before> -> <after>`. A prior
branch (`fix/ux-scroll-position-flake`, Chips 0-3) root-caused and fixed
three of its four failure modes (A/B/D) at the `_captureScrollY` /
`_restoreScrollY` layer (`docs/dev/diagnosis/ux-scroll-position-flake.md`).
The fourth, **mode C** — signature `300 -> 369`, the scroll landing just
below the intended 300px baseline — was explicitly scoped out of that branch
as "a separate, unrelated hazard... needs its own diagnosis dossier and
branch," with a measured post-fix rate of ~17% (4/24) under 7-worker CPU
saturation. This dossier is that follow-on.

---

## Observed

### O-1 — an EARLY sync point (scrollIntoView fires, then baseline is set ~60ms later) does NOT reproduce drift

Instrument: `test_wizard_render_smooth_scroll_creeps_explicit_baseline`
(same test file). Loads the app, selects a user (which fires `wizardInit()`
-> `_wizardRender()` -> `#panelJD.scrollIntoView({behavior:'smooth',
block:'start'})`, `app.js:7021`), synchronizes on the scroll spy actually
observing that `scrollIntoView` call, then IMMEDIATELY sets an unrelated
baseline via `window.scrollTo(0, 300)` and reads it back after a 100ms wait.
No `refreshCorpus()` call anywhere in this test — isolates the wizard render
from the (already-fixed) capture/restore primitives entirely.

Captured spy timeline (`SCROLL_SPY_ALWAYS=1`, one representative run):

```
t=945.1   y=0    scrollIntoView  #panelJD  (from _wizardRender, app.js:7021)
t=1006.2  y=0    window.scrollTo [0,300]   (this test's own baseline call)
t=1066.0  y=300  scroll-event
```

`before=300`, `after=300`. **Passed — no drift.** The explicit
`window.scrollTo(0, 300)` call, issued ~61ms after the wizard's smooth
scroll started, cleanly CANCELLED the in-flight animation; nothing moved the
page afterward. 5/5 runs passed at this synchronization point. This
falsifies the *literal* reading of the prior dossier's "residual, still
settling" framing (Inferred §3 there) — an animation that has already
started does not survive a later explicit `scrollTo` in this browser/build.

### O-2 — a scrollIntoView firing AFTER the baseline reliably reproduces the drift

Instrument: `test_wizard_render_firing_after_baseline_creeps_it` (same
file). Reverses O-1's ordering: settle the FIRST (setup) wizard animation
fully (500ms wait after it's observed), THEN set the baseline
(`scrollTo(0,300)`, `before=300`), THEN fire a second `_wizardRender()` call
directly (the real production function — same idiom the prior dossier's
Chip 2 tests used for `_captureScrollY`/`_restoreScrollY`), THEN read
`window.scrollY` again after a wait.

At a 100ms read-delay (matching the real corpus test's own
`page.wait_for_timeout(100)`), this did **not** reproduce in 5/5 tries — the
~69px animation (300 -> `#panelJD`'s ~369) hadn't progressed far enough to
register a different value in a plain 100ms window, even though a
`SCROLL_SPY_ALWAYS=1` dump on one such "passing" run showed the animation
still in flight past the 100ms mark on inspection (a `scroll-event` at
y=306 landed ~318ms after the second `scrollIntoView` call — after the
Python-side `after` value had already been read).

Widening the read-delay to 350ms — still comfortably under the real corpus
test's own total elapsed time once `refreshCorpus()`'s own corpus-card
re-render/settle is counted (this isolated instrument deliberately doesn't
call `refreshCorpus()`, so it has no equivalent margin unless the wait is
widened directly) — reproduces **9/10 runs**, deterministically, with **no
CPU saturation of any kind**. One representative failing run's spy dump:

```
t=841.4   y=0    scrollIntoView  #panelJD  (1st render, setup)
t=1117.9  y=165  scroll-event
t=1207.7  y=306  scroll-event
t=1406.2  y=306  window.scrollTo [0,300]   (this test's own baseline call)
t=1468.3  y=300  scrollIntoView  #panelJD  (2nd render, forced)
t=1475.4  y=300  scroll-event
t=1748.0  y=306  scroll-event               <- animation still moving
```

`before=300`, `after=306`. `AssertionError: ... 300 -> 306`. Every failing
run across the 9/10 shows this same shape — a partial creep toward
`#panelJD`'s target, landing wherever the animation happened to be when the
read fired (never exactly `369`, because a freshly re-triggered ~69px
animation caught mid-flight at an arbitrary point does not land on any one
fixed value — this matches the ORIGINAL dossier's own note that `369` "is a
landing position of an async scroller," not a fixed corrupted read).

### O-3 — mechanism, precisely

The wizard rail's `scrollIntoView({behavior:'smooth', block:'start'})`
(`_wizardRender`, `app.js:7021`) is a native, multi-frame Chromium scroll
animation — not driven by this app's own JS `requestAnimationFrame` loop the
way `_captureScrollY`/`_restoreScrollY` are, so it cannot be forced into a
deterministic ordering via the "register two rAF callbacks in the same
frame batch" trick the prior dossier's Chip 2 falsification tests used. It
CAN be forced into a deterministic *outcome* (O-2) by controlling the wall
clock: fire it after the baseline is set, and read scrollY somewhere inside
its animation window (empirically, needs meaningfully more than 100ms —
but does not need CPU saturation to arrive at that state; it only needs the
render call to happen late relative to the read).

O-1 vs O-2 together mean: the corrupting scrollIntoView call must fire
**at or after** the point the test/user establishes its own baseline read.
A call that has already been running for tens of ms before the baseline is
set does not survive it (O-1). The real corpus test's own timing (baseline
`scrollTo(0,300)` fires only after `select()` + a tab click + a 20-card
settle wait — plenty of time for `wizardInit()`'s single real call to have
already started) means the wild failures are consistent with either (a) an
unusually late-firing single call under CPU load, delaying `onUserSelect`'s
async chain (`app.js:394-441`) past the corpus test's own baseline point, or
(b) some other path re-entering `_wizardRender()` a second time.

### O-4 — the fix (honor `prefers-reduced-motion`) was tried and FALSIFIED by direct A/B on the real target test

A candidate fix (see the now-superseded "Planned approach" this section
used to describe) routed all 5 of `app.js`'s explicit
`behavior:'smooth'` call sites — `:508`, `:2916`, `:5855`, `:5862`, `:7021`
(the mode-C site) — through a shared `_scrollBehavior()` helper returning
`'auto'` when `prefers-reduced-motion: reduce` is set, and emulated that
media feature in the real corpus test
(`page.emulate_media(reduced_motion="reduce")`, the same pattern
`tests/ux/a11y/test_axe_smoke.py:116` uses). **This was evaluated against
the REAL target test, not just the isolated instrument, before being
trusted:**

| condition | runs | failed | rate |
|---|---|---|---|
| control — `static/app.js` at this commit (git-stashed fix), `emulate_media` present but a no-op against the unfixed code | 6 | 2 | ~33% |
| with the fix — `_scrollBehavior()` routing + reduced-motion emulated | 8 | 5 | ~62% |

Small samples (this is exactly the kind of measurement charter C-0/C-7
requires be reported as what it is, not rounded up to a stronger claim),
but the direction is unambiguous and reproduced across TWO separate runs
of the fix condition: **the fix did not reduce the failure rate — it
appears to increase it.**

Re-running O-2's own forced-ordering instrument WITH the fix applied
confirms why, via a 1-second frame-by-frame trace (40 samples,
`requestAnimationFrame`-paced) taken after firing the (now `behavior:
'auto'`) second `_wizardRender()` call:

```
t=25.7    y=306   panelAbsTop=512.1875
t=33.4    y=306   panelAbsTop=512.1875
...  (every one of 40 samples across the full 1000ms window)
t=668.2   y=306   panelAbsTop=512.1875
```

`window.scrollY` lands at **306 and never moves again** — not even one
frame of settling. `#panelJD`'s own true layout position (`panelAbsTop`,
computed from `getBoundingClientRect()`) is a STABLE **512** the entire
time. The scroll never reaches its nominal target at all, with `'auto'` or
`'smooth'`. This viewport is 900px tall (`tests/ux/conftest.py`); this
test's own page content is ~1206px tall (per the O-1/O-2 spy dumps' own
`h` field) — so the document's maximum possible `scrollY` is
`1206 - 900 = 306`, **exactly the observed landing value**. `scrollIntoView`
is being **clamped by the document's own max-scroll bound**, not
completing a partial animation. It was never "still in flight" in O-2
either — O-2's apparent multi-frame "creep" (a `scroll-event` landing at
306 arriving after an earlier sample read a different value) is consistent
with the SAME clamped target being reached over 1-2 frames rather than a
long free-running animation; `'auto'` reaches the same clamped value in
under 2ms.

**Reframed mechanism:** mode C is not fundamentally an animation-duration
race. `_wizardRender`'s `scrollIntoView(block:'start')` on `#panelJD`
targets a position the document cannot actually reach once the corpus
card list is tall enough (20 seeded cards > viewport), so the browser
clamps it to `scrollHeight - viewportHeight`. That clamped value is a
property of page height and viewport height, not of the wizard panel's
"real" target — and it happens to land close to (but not exactly at) the
test's own `scrollTo(0, 300)` baseline for this fixture's specific card
count/viewport combination. Making the call INSTANT (this fix) does not
change WHETHER it corrupts a baseline that was already established when
it fires late — it only removes the possibility that a `scrollTo` shortly
after catches it mid-animation and cancels it cleanly (O-1's finding). If
anything, instant landing may make every late-firing occurrence corrupt
deterministically instead of only when the read happens to land inside a
multi-frame window — consistent with the measured rate increasing.

### O-5 — instrumenting the REAL test shows exactly ONE `_wizardRender()` call, and it is EARLY, not late

Instrument: `_WIZARD_RENDER_SPY_JS` (new this round,
`tests/ux/regression/test_20260708_busy_states_and_chip.py`), injected into
the **real** `test_corpus_reload_preserves_scroll_position` in the same
post-load/pre-`select()` window the existing named hooks use. It wraps
`_wizardRender` (a top-level function declaration, so a genuine window
global) and records per invocation: a structural id, `_wizardStep`, the
resolved panel id, that panel's absolute document top (`wantY`), and
`maxScroll` (`scrollHeight - innerHeight`) at call time. Deliberately wider
than the clamp hypothesis it was written to test.

Across **6 runs** (5 pass / 1 fail, no CPU saturation, `--reruns` not in
play), **every single run recorded exactly one `_wizardRender-enter`
event**, `id: 1`, always from the same stack:

```
_wizardRender <- wizardInit (app.js:6906) <- onUserSelect (app.js:441)
```

It fires at t≈1.2-1.4s, **well BEFORE** the test's own
`scrollTo(0, 300)` baseline (t≈1.8-2.9s) in all 6 runs — including the
failing one.

**This resolves O-3's open question in the direction opposite to the one
the last round's fix assumed.** It is (a), not (b): there is no second
`_wizardRender()` call, and the single real call is not "arriving late past
the baseline." The forced-ordering premise of O-2's isolated instrument
(fire a SECOND render after the baseline) **does not occur in the real
test** — it was a synthetic ordering, not the wild one.

### O-6 — the real failure is Chromium SCROLL ANCHORING on late corpus-list growth, not a scroll animation at all

The one failing run of the 6 (`369 -> 25423`) captured this, with the
`h` (documentElement.scrollHeight) field the spy already recorded:

```
t=1806.7  y=0      h=2101   window.scrollTo [0,300]   <- the test's own baseline (page.evaluate)
t=1916.2  y=369    h=2170   scroll-event
   ... no scroll event of any kind in this gap ...
t=2274.9  y=25423  h=27224  refreshCorpus-enter id=2  <- the test's own refreshCorpus() call
```

Two separate corruptions are visible, and the second is the one that fails
the assertion:

1. `before` was read as **369, not 300** — the baseline itself drifted
   between the `scrollTo(0,300)` and the very next `window.scrollY` read
   (two separate CDP round-trips). This is the original "mode C"
   `300 -> 369` signature, and here it lands in `before` rather than
   `after`.
   > **CORRECTION (this section originally asserted "`369` is `#panelJD`'s
   > absolute top"). That was an inference stated as an observation, and
   > O-9 below falsifies it:** across the same window `h` went
   > `2101 -> 2170`, i.e. **+69**, while `y` went `300 -> 369`, i.e.
   > **+69**. The `369` is not a panel position at all — it is the same
   > `dy == dh` relation as corruption #2, at small scale. Both
   > "corruptions" are one mechanism.
2. Then `scrollY` went **369 -> 25423** with **no `scroll-event` recorded
   at all**, while `h` went **2170 -> 27224**. The arithmetic is exact:

   | quantity | delta |
   |---|---|
   | `scrollHeight` 2170 -> 27224 | **+25054** |
   | `scrollY` 369 -> 25423 | **+25054** |

   An identical, silent, event-free shift of `scrollY` by exactly the
   amount the document grew is **scroll anchoring** — Chromium adjusting
   the scroll offset to keep the anchored content visually stable when
   content above it changes size. It is not an animation, not
   `scrollIntoView`, and not any call this app makes (nothing in the spy's
   wrapped set fired).

**Why `_captureScrollY`/`_restoreScrollY` do not save it:** the shift
completes BEFORE the test's `refreshCorpus()` runs. That invocation's
`_captureScrollY` reads `y: 25423` (already corrupted) and its
`_restoreScrollY` faithfully restores **25423**. The capture/restore
primitives worked exactly as designed on an already-wrong value.

> **CORRECTION — the discriminator table that stood here was WRONG, and
> O-10 below is the corrected measurement.** It read `h` only at
> `refreshCorpus#2` entry and inferred from `h = 27224` there that runs
> 2-5 "finished growing before the baseline was set." Re-reading the same
> logs with `h` sampled at BOTH ends shows `h = 2170` at the baseline in
> those runs too: **the growth lands inside the unprotected window in 5 of
> 6 control runs, and the anchoring shift fires in only 1 of them.**
> Growth-in-the-window is therefore **necessary but NOT sufficient**, and
> the "runs 2-5 grew early" explanation was an artifact of sampling one
> end of the interval. Kept visible rather than deleted: it is the same
> single-end-sampling error that produced F-5.

### O-7 — the test's settle gate does not gate on what actually moves

The test's precondition is `expect(corpus_cards).to_have_count(20)`, and it
was satisfied before the baseline in **all 6 runs, including run 1**. Yet
`h` was still `2170` at that point in runs 1 and 6, reaching `27224` only
later. **Card attachment and card layout height are not the same event** —
the count gate proves the former and says nothing about the latter, so the
test proceeds to set its baseline while ~25000px of layout is still
inbound.

### O-8 — O-4's clamp finding is real but does NOT generalize to the real test

O-4 measured `maxScroll = 306` on a **1206px** page — the isolated
instrument, which never clicks the Corpus tab and so never grows the
document. In the real test the document is **27224px** by the time the
baseline is set (`maxScroll` ≈ 26324), and the spy confirms
`_wizardRender`'s own `maxScroll` at call time is 59-379. The clamp is a
genuine property of the *isolated instrument's* short page; it is **not**
the mechanism of the real flake, where nothing is clamped at the moment of
corruption. O-4's reframing was correct about the artifact in front of it
and wrong to be generalized — which is precisely the hazard C-7's "scope
the instrument wider than the hypothesis" exists to catch, here caught by
widening back out to the real test.

### O-9 — `dy == dh` exactly, at BOTH scales: the two "corruptions" are one mechanism

Re-analyzing the captured logs mechanistically (script: sample `y` and `h`
at the test's own baseline `scrollTo`, and again at `refreshCorpus-enter
id=2`) shows the shift is not merely "large and silent" — it is **exactly
equal to the document's growth, every time it occurs, at any size**:

| run | `y` | `h` | `dy` | `dh` |
|---|---|---|---|---|
| control run1, small step | 300 -> 369 | 2101 -> 2170 | **+69** | **+69** |
| control run1, large step | 369 -> 25423 | 2170 -> 27224 | **+25054** | **+25054** |
| fix run4 (whole window) | 300 -> 25423 | 2101 -> 27224 | **+25123** | **+25123** |

This **retires the "two separate corruptions" framing** of O-6: the
`300 -> 369` step (the ORIGINAL mode-C signature, present since the first
dossier) and the large jump are the same relation sampled at two moments.
There is no separate wizard-animation corruption to fix — which is
consistent with O-5 finding no late/second `_wizardRender` call at all.

### O-10 — growth in the unprotected window is NECESSARY but NOT SUFFICIENT

Corrected per-run classification (the measurement the O-6 table got wrong).
Control = `static/app.js`/`style.css` at `3b29716`; fix = `overflow-anchor:
none` on `.corpus-experience-list`. No CPU saturation; `--reruns` not in
play; every run a separate pytest process:

| arm | runs | grew in window | anchoring fired | test failed |
|---|---|---|---|---|
| control | 6 | **5** | **1** | 1 |
| `overflow-anchor: none` on the list | 5 | **4** | **1** | 1 |

In 4 of 6 control runs the document grew by the full `+25054` inside the
unprotected window and `y` did **not** move at all. So the window is a
precondition, not a trigger; what selects the ~1-in-6 runs where anchoring
actually fires is **NOT yet observed** and is the open question.

### O-11 — the list-scoped `overflow-anchor: none` does not suppress the shift

Round 4's pre-registered prediction was: if the `dy == dh` failures persist
unchanged, the fix is refuted and must be reverted. They persisted —
`fix run4` shows a textbook `dy = dh = +25123` shift **with the rule
applied** (verified present in `static/style.css` for that arm). Reverted
in the same session it was written; it is not in the tree.

Sample sizes are small and are reported as counts for that reason: 1/6 vs
1/5 is **not** evidence of improvement, and would not have been evidence of
harm either. The informative signal here is not the rate — it is the single
captured `fix run4` timeline showing the mechanism firing unchanged through
the fix.

### O-12 — the growth is `#mergeSuggestionsList`, NOT the corpus card list

Round 4 placed its fix on `.corpus-experience-list` on the assumption that
the corpus cards were what grew. **That assumption was never measured.**
Round 5 step 0 measured it: a per-frame watcher on
`documentElement.scrollHeight` that, on each change, snapshots every id'd
element over a size floor (`_HEIGHT_ATTRIBUTION_JS`, deliberately given no
pre-named suspect list). Captured at the `+25054` step:

```
height-change from=2170 to=27224 delta=+25054
  tall: [['tab-corpus', 27046], ['panelCorpus', 26958],
         ['mergeSuggestionsSection', 25044], ['mergeSuggestionsList', 24956],
         ['corpusExperienceList', 1308], ...]
```

**`#corpusExperienceList` is 1308px and never grows.** The entire jump is
`#mergeSuggestionsList` (24956px) — the possible-duplicate-roles cards
rendered by `refreshMergeSuggestions()` (`app.js:5212`), fed by
`GET /api/users/<u>/corpus/merge-suggestions`.

Two consequences:

1. **Round 4's fix was placed on an element that does not grow.** F-6
   refuted the placement; O-12 explains why it never had a chance. The
   round-4 conclusion stands, but its post-mortem is now specific.
2. `#mergeSuggestionsSection` sits **above** `#corpusExperienceList` in the
   DOM (`templates/index.html:739` vs `:841`), so ~25000px inflates ABOVE
   the corpus cards — the classic "content inserted above the anchor pushes
   scroll down" shape.

**Efficiency note, filed not fixed (out of scope for this branch):** 20
seeded near-identical companies produce a ~25000px pairwise suggestion
list. The suggestion set appears to grow superlinearly with corpus size and
is rendered in full with no cap or virtualization. That is a real
user-facing cost at a large corpus, independent of this flake.

### O-13 — growth-after-baseline is reproducible on demand, and does NOT by itself cause the shift

Probe: `test_merge_suggestions_growth_shifts_scroll_deterministically`
(round 5 step 1). Settles the corpus tab fully, empties
`#mergeSuggestionsList` back to its pre-render state, sets a `scrollTo(0,
300)` baseline, then re-renders via the REAL `refreshMergeSuggestions()`
and reports `dy` vs `dh`. It carries a self-guard (`dh > 10_000`) so a dead
probe cannot read as a fix.

**Result: 4 runs, 4 armed (`dh = +25054` every time), 0 shifts (`dy = 0`).**
Representative timeline:

```
t=3117.9  y=0    h=2170   window.scrollTo [0,300]   (baseline)
t=3220.5  y=300  h=2170   scroll-event
t=3737.9  y=300  h=27224  height-change delta=+25054   <- y does NOT move
```

The full `+25054`, inserted above the scroll position, moved nothing. This
**independently confirms O-10 from the other direction**: the unprotected
window is a precondition, not a trigger. It also means **round 5 step 1 is
NOT yet achieved** — this probe reproduces the ordering but not the
mechanism, so it cannot yet measure a fix.

**What the probe removes relative to the wild failures** (candidate missing
ingredients, NONE tested — do not fix on these):

- It waits for `scrollHeight` to go stable before setting the baseline. In
  the failing wild run the layout was **still settling**: the `+69` step
  (`h 2101 -> 2170`) landed in the same window as the baseline, and that
  step shifted `y` too. Anchoring may require an anchor established during
  an unsettled layout.
- It empties the list first, causing a `-25054` shrink immediately before
  the test. A shrink may reset the browser's anchor selection.
- In the failing run, `_restoreScrollY`'s rAF settle loop was still ticking
  around the baseline; in the probe it has long since stopped.

### O-14 — growth-timing is NOT the missing ingredient either

Round 6 arm A. O-13 listed three conditions the probe removes relative to
the wild failure; this tested the most suspicious one **singly**, as
specified, by parametrizing the probe on that one variable and nothing
else:

| arm id | when the growth lands after the baseline scroll |
|---|---|
| `settled` | ~620ms — baseline fully settled first (O-13's original) |
| `tight` | as early as the fetch allows: scroll, sample, and kick the render in ONE `page.evaluate`, no round-trips between |

The wild failure's growth landed **~110ms** after its baseline, while it
was still settling — so `tight` reproduces the wild timing and `settled`
does not.

**Result: 11 armed runs (6 `tight`, 5 `settled`), `dy = 0` in every one.**
Timing is therefore **not** what selects the ~1-in-6 firing runs. Two of
O-13's three candidate ingredients remain untested (no preceding shrink;
an active `_restoreScrollY` settle loop), plus whatever is not yet on that
list.

**Probe self-guard earned its keep.** One `settled` run tripped
`PROBE DID NOT ARM` with `dh = +0 (1206 -> 1206)` — the app was on the
tailor tab, so nothing grew. Cause: `select()` only waits for
`#userSelect.value`, so `onUserSelect`'s async chain could still run
`_landingTab()` *after* the probe's tab click and switch the tab back. The
probe now waits for the chain's last observable act before clicking.
**Without the `dh > 10_000` guard this would have been reported as a clean
`dy = 0` — i.e. as evidence, from a probe that never armed.** That is
precisely the "green from a dead instrument" failure this branch's own
`_dump_scroll_spy` liveness checks exist to prevent, reproduced here in a
new instrument written the same session.

### O-15 — CI contradicts O-1, and the drift there is NEGATIVE

First-ever CI exposure of this branch (PR #67; the branch had never been
pushed, so its instruments had never run on Linux/GitHub-hosted Playwright).
The **O-1 instrument** — `test_wizard_render_smooth_scroll_creeps_explicit_baseline`,
which asserts **no** drift at the early sync point and passes locally 5/5 plus
a full local `pytest -m ux` run — **failed on CI reproducibly**, on all three
attempts (initial + both `--reruns 2` retries):

```
attempt 1:  308 -> 294     (dy = -14)
attempt 2:  300 -> 245     (dy = -55)
attempt 3:  300 -> 245     (dy = -55)   <- identical to attempt 2
```

Two things matter here, and neither was visible from local runs:

1. **O-1 does not generalize.** Its finding — "an early sync point does not
   reproduce drift" — is true on this Windows dev machine and **false on CI**.
   Since **F-1 rests entirely on O-1**, F-1 is now in question as stated: it
   may be a local-environment property, not a browser property. This is the
   *third* time on this branch that a conclusion drawn from one environment
   failed to survive a wider one (see F-5, and O-13 vs the wild failures).
   **Pattern worth naming: every framing this branch has lost, it lost by
   being generalized from a narrower environment than the claim.**
2. **The drift is NEGATIVE.** Every local observation on this branch drifted
   *upward* (`+69`, `+25054`). On CI it goes *down*. Under the O-9 `dy == dh`
   relation that implies the document **shrank** at that moment on CI rather
   than growing — plausible on a different OS/font stack where the wizard
   panel's laid-out height differs — but **`h` was not sampled in the O-1
   instrument**, so this is NOT confirmed. It is exactly the both-ends
   sampling omission that produced the corrected O-6 table.

**Do not "fix" this by widening a tolerance or pinning the number.** The
instrument is not wrong; the *claim it was read as supporting* was
over-generalized. If a future round needs O-1's question answered properly,
re-run it with `h` sampled at both ends, on both environments.

**Note the CI mechanics that made this legible:** the `--reruns 2` policy
reported all three attempts, so the fail-fail-fail was visible. Had it been
fail-fail-pass it would have surfaced as a bare `PASSED` with no traceback —
the exact masking charter C-7 warns about.

### O-16 — round 6 arm B (no preceding shrink): NEGATIVE

**Branch:** `chore/scroll-flake-round6-arms-bc` (investigation only, not
`fix/*` — no fix attempted here). Every prior probe (round 5 step 1, round 6
arm A) clears `#mergeSuggestionsList` to empty and re-renders the full set
before measuring — a synthetic `-N` shrink immediately before the growth
that the wild failure never has (one of O-13's three untested candidate
discriminators). `fix/merge-suggestions-render-cap` (ledger item 11, landed
the same session, unrelated to this investigation) incidentally gave this
arm a production-faithful way to test it that didn't exist when O-13 was
written: `refreshMergeSuggestions()` now paginates, so a "Show more" click
appends a second page through the real `_loadMergeSuggestionsPage` path —
pure growth, nothing ever cleared.

Instrument: `test_merge_suggestions_append_with_no_preceding_shrink_shifts_scroll`
(same file as the round 5/6A probe). Seeds 9 near-identical companies
(C(9,2)=36 pairs → page 1 = 25, page 2 = 11), lets page 1 render for the
FIRST time (no prior clear), sets a `scrollTo(0,300)` baseline, then fires
the "Show more" click via `page.evaluate(...).click()` — not Playwright's
`Locator.click()`, which auto-scrolls its target into view before clicking
and was caught contaminating an early version of this probe (`dy=+2995` for
`dh=+1400`, `dy > dh` — impossible under pure anchoring, so the extra
movement had to be Playwright's own scroll-into-view, not the app).

Representative armed run (forced dump, `SCROLL_SPY_ALWAYS=1`):

```
t=1250.5  h=4864              height-change  (page 1 settled: 25 cards)
t=1365.2  y=300               window.scrollTo [0,300]  (this probe's baseline)
t=1440.6  y=300  h=4864->6264 height-change delta=+1400  (page 2 append, 11 cards)
```

`before=300`, `after=300`, `dh=+1400`. **Result: 10/10 runs armed
(`dh` a real, non-trivial page-2 growth every time), 0/10 shifted.** No
`window.scrollTo` or `scroll-event` appears between the baseline and the
growth in the captured timeline — nothing corrected anything; the shift
simply didn't occur. A preceding shrink is not required for anchoring to
fire in general (O-9's `dy==dh` relation is a real browser mechanism), but
its ABSENCE does not cause it to fire here either. Arm B is refuted as the
selector.

### O-17 — round 6 arm C (active `_restoreScrollY` settle loop): NEGATIVE, loop confirmed genuinely active

**Branch:** `chore/scroll-flake-round6-arms-bc`, same session as O-16.
Every prior probe calls `refreshMergeSuggestions()` standalone, so no
`_captureScrollY`/`_restoreScrollY` (`app.js:5601-5630`) settle loop is ever
running while growth lands — O-13 lists the wild failure's active loop as
its third untested candidate.

Instrument: `test_merge_suggestions_growth_during_active_restore_loop_shifts_scroll`
(same file). Otherwise identical to round 5/6A's probe (clear-then-full-
regrow via `refreshMergeSuggestions({ limit: 1000 })`, same ~25000px
magnitude — single-variable arm) except: a Playwright route handler delays
the probe's own merge-suggestions request by 30ms (test-side only, no
production code touched, and only the SECOND request — the initial page
load is undelayed), and the baseline-setting `page.evaluate` calls the real
`_captureScrollY()` + `_restoreScrollY()` (top-level function declarations,
genuine `window` globals) immediately before firing the growth, so the loop
is actually running rather than assumed to be.

**The loop's activity is confirmed by direct instrumentation, not assumed**
(forced dump, `SCROLL_SPY_ALWAYS=1`, one representative run — `t` values
relative to page load):

```
t=1523.6  ordinal=2 scrollGen=2   _captureScrollY          (probe's baseline capture)
t=1531.7                          _restoreScrollY-fired    (loop starts)
t=1531.8  y=300  h=2170           window.scrollTo [0,300]  (tick 1, height unchanged)
t=1586.5  y=300  h=2170           window.scrollTo [0,300]  (tick 2, still unchanged)
t=1670.3  y=300  h=2170           window.scrollTo [0,300]  (tick 3, still unchanged -- ONE tick from the 4-stable exit)
t=1786.4  y=300  h=2170->27224    height-change delta=+25054   <- growth lands mid-loop
t=1786.6  y=300  h=27224          window.scrollTo [0,300]  (tick continues -- detected the change, reset stableTicks)
t=1841.3  y=300  h=27224          window.scrollTo [0,300]
t=1885.8  y=300  h=27224          window.scrollTo [0,300]
t=1927.8  y=300  h=27224          window.scrollTo [0,300]
t=1957.2  y=300  h=27224          window.scrollTo [0,300]
```

Three consecutive stable ticks (`h=2170` unchanged) had already accumulated
when the delayed growth landed — one tick short of `SCROLL_RESTORE_STABLE_TICKS`
(4) exiting the loop. `ordinal`/`scrollGen` still matched (nothing had
invalidated the capture), so the loop correctly detected `currentHeight !==
lastHeight`, reset `stableTicks`, and kept forcibly re-applying
`scrollTo(0,300)` for five more ticks after the growth — and `y` held at
300 throughout, in every one of those post-growth ticks.

**Result: 10/10 runs armed (`dh` a real ~25000px growth every time), 0/10
shifted.** An active settle loop does not fail to catch the shift in this
timing configuration — on this evidence it successfully counteracts it.
Arm C is refuted as the selector, and refuted with unusually direct
supporting evidence (the loop's activity is measured, not inferred).

### O-18 — two fresh wild captures pin the mechanism precisely: a naked fire-and-forget straggler from an EARLIER cycle

**Branch:** `chore/scroll-flake-round6-arms-bc`. With all three round-6 arms
negative, per this file's `## Falsification` plan the next move is capturing
more wild failures with the existing instrumentation. Ran the REAL
`test_corpus_reload_preserves_scroll_position` repeatedly under CPU
saturation (`reference-cpu-saturation-flake-repro`). **First calibration (10
loaders on 8 cores, ~1.6x oversubscription, the established technique's own
number) produced 2 failures in 9 runs — both the pre-existing, unrelated
`#panelCorpus` visibility timeout (O-8), zero mode-C captures.** That
oversubscription level starves the whole tab-switch before mode-C's own
narrower window matters, drowning the signal in unrelated noise. **Dialing
back to 6 loaders (0.75x cores) fixed this**: 14 runs, 0 `#panelCorpus`
timeouts, **2 genuine `300 -> 369` mode-C captures** (runs 11 and 13),
reproducing the ORIGINAL signature this dossier is named after.

Both captures show the **identical mechanism**, precisely:

```
run 11:                                              run 13:
t=1533.9  refreshCorpus-enter id=1                   t=1343.2  refreshCorpus-enter id=1
t=1537.4  _captureScrollY (ordinal=1, scrollGen=1)   t=1347.8  _captureScrollY (ordinal=1, scrollGen=1)
t=1840.9  _restoreScrollY-scheduled (id=1)           t=1699.1  _restoreScrollY-scheduled (id=1)
t=1865.4  refreshCorpus-exit id=1                    t=1721.9  refreshCorpus-exit id=1
  ... id=1's tick() loop runs, ties to ordinal=1/scrollGen=1 ...
t=2001.1  window.scrollTo [0,300]  <- TEST's OWN     t=1744.5  window.scrollTo [0,300]  <- TEST's OWN
          baseline (via app.js's own wrapped                   baseline -- increments _scrollInterruptGen
          window.scrollTo, so THIS increments                  to 2, invalidating id=1's loop (its
          _scrollInterruptGen too -- id=1's loop's             scrollGen=1 no longer matches) even
          scrollGen=1 stops matching from here on)              though id=1 already exited anyway
t=2223.1  height-change delta=+69 (h 2101->2170)     (no separate height-change LOGGED here --
          scroll-event y=369 -- SILENT relative to            see instrument note below)
          any app-driven scrollTo
t=2237.1  refreshCorpus-enter id=2 (TEST's own       t=1841    refreshCorpus-enter id=2 (TEST's own
          2nd call)                                            2nd call)
t=2237.4  _captureScrollY reads y=369 h=2170         t=1852.7  _captureScrollY reads y=369 h=2170
          (ordinal=2, scrollGen=2) -- ALREADY                  (ordinal=2, scrollGen=2) -- ALREADY
          CORRUPTED, id=2 has no way to know                   CORRUPTED
          300 was ever the real baseline
```

**Instrument note (run 13):** no independent `height-change` spy entry was
logged for the `2101 -> 2170` transition — the rAF-polling height-attribution
watcher's own next tick was overtaken by id=2's OWN immediate corpus-list
clear (`2170 -> 959`, part of its normal re-render) before it could sample
the intermediate value. This is a **blind spot in the polling instrument,
not evidence against `dy==dh`** — `_captureScrollY()`'s own synchronous read
at `id=2`'s entry independently pairs `h=2170` with `y=369` at the exact
same instant, from a completely different code path than the poller,
confirming the relation via a second, independent measurement.

**What id=1's straggler actually is.** `refreshCorpus()`
(`app.js:3600-3659`) fires `refreshMergeSuggestions()` **fire-and-forget**
at line 3657 — **before** its own final `_restoreScrollY(_scrollY)` call at
line 3658 — so the function returns (`refreshCorpus-exit`) while
`refreshMergeSuggestions()`'s fetch is still resolving in the background.
`refreshMergeSuggestions()` itself has **no capture/restore call of its
own** (confirmed directly reading `app.js` this session). In both captures,
that orphaned fetch resolves and grows the document (the `+69` step is its
FIRST DOM-visible tick, matching O-9's established scale-independence of
`dy==dh`) in the specific gap between the test's own baseline read and the
test's own SEPARATE, later `refreshCorpus()` call (id=2) — after id=1's own
loop has already exited AND been invalidated by the test's own baseline
`scrollTo` call. **Nothing is protecting this window because nothing owns
it**: id=1's cycle has already fully ended, id=2's cycle hasn't started, and
`refreshMergeSuggestions()` was never anyone's responsibility to protect in
the first place.

**Why none of arms A/B/C reproduced this:** all three deliberately trigger
growth SYNCHRONOUSLY, in a single controlled `page.evaluate()`, as part of
the SAME cycle whose timing the probe controls. The wild failure's growth is
a **residual straggler from an EARLIER, already-exited cycle** (id=1), whose
landing time relative to the test's own subsequent actions is governed by
browser fetch/microtask scheduling under load — not by anything the test
(or any prior probe) directly controls. This is a fourth, previously
untested shape, not a re-run of A, B, or C.

**Still not explained:** why this lands in the vulnerable gap only
sometimes (~1-in-6) rather than every run — that depends on exact
straggler-fetch timing relative to the test's own two `refreshCorpus()`
calls, which two wild captures is too small a sample to characterize
further. But WHAT the straggler is and WHERE it lands is now precise, not
inferred.

**Disposition (owner-decided, 2026-07-24):** marked `xfail(strict=False)`
citing O-15 + F-7 — the same treatment its sibling got for F-4, and for the
same underlying reason: both wizard-render instruments assert properties of a
mechanism F-7 removed from the case. `strict=False` is load-bearing twice
over: the effect is environment-dependent, so **both** outcomes are legal
(it **xpasses locally and xfails on CI** — verified: `13 passed, 1 xfailed,
1 xpassed` locally), and it keeps the test **running** on every CI run so its
xfail/xpass status remains a live signal. That signal is what produced O-15
in the first place, and preserving it is why these were marked rather than
deleted.

**Two instruments neutralized in one close-out is a pattern worth
distrusting**, so the reasoning is recorded here rather than only in the
commit: neither assertion was edited, neither test was removed, both still
execute, and each reason string names the specific finding (F-4, O-15/F-7)
that demoted it. If a later round re-establishes the wizard render as
load-bearing, **remove the markers — do not edit the asserts.**

### O-19 — round 7 (document/`body`-level `overflow-anchor: none`) FIXES the real target test; full attribution trail for the one full-suite failure

**Branch:** `fix/ux-scroll-wizard-rail-flake` (round 7, this session). Per the
round-7 pre-registration above, the untested candidate — `overflow-anchor:
none` at the document/`body` level, not `.corpus-experience-list` (F-6's
wrong subtree) — was implemented (`static/style.css`, right after the
existing `html { color-scheme: dark; }` rule) and A/B'd directly against the
real target test, same machine/session, using the existing
`scratchpad/capture_scroll_phase1b.sh` harness at the O-18 calibration
(6 loaders, 0.75x this machine's 8 logical cores):

| condition | n | failed | shapes seen |
|---|---|---|---|
| control (no fix), 6 loaders | 20 | **6** (30%) | `300->369`, `369->1368`, `416->485`, `300->369` (x2), `300->306` — same `dy≈dh` family as every prior round |
| fix applied, 6 loaders | 20 | **0** | — |
| fix applied, 0 loaders (unsaturated, matching F-8 attempt 2's own methodology) | 12 | **0** | — |

Control armed at a HIGHER rate this session (30%) than O-18's 2/14
calibration run — expected run-to-run variance at this mechanism's known
probabilistic rate, and if anything a stronger self-guard that the
session's calibration was genuinely live (same discipline as O-14's "PROBE
DID NOT ARM" catch, run in the other direction: a *high* control rate is
just as informative a liveness check as a low one, provided the shapes match
history, which they do).

**Full-suite attribution (the one place this needed extra care).** A single
`pytest -m ux` run with the fix applied showed `1 failed, 128 passed, 1
xfailed, 1 xpassed` — the failure was
`test_scroll_spy_attributes_overlapping_refresh_corpus_calls`, a test in the
SAME file, which made it worth checking directly rather than assuming
unrelated (per C-7 — plausibility that it's "probably fine" is not evidence
either way). Attribution sequence, each a separate step so a kill mid-run
couldn't leave the tree in a mixed state:

1. Ran the single failing test 8x in isolation on the FIX tree: **8/8
   passed.**
2. `git stash` the CSS change, ran the same test 8x in isolation on the
   UNFIXED baseline: **8/8 passed.** Not reliably broken by the fix, not
   reliably broken without it either — the single full-suite failure looked
   like ordinary suite-level flakiness, not a targeted regression.
3. To check that directly: ran the FULL `pytest -m ux` suite a second time
   on the UNFIXED baseline (`git stash` the CSS change again, full suite,
   `git stash pop` to restore). Result: `1 failed, 128 passed` again — but a
   COMPLETELY DIFFERENT, unrelated test failed this time:
   `test_surgical_refinement_network_failure_surfaces_error_with_retry`
   (`test_20260708_review_surface_and_flows.py`), a network-failure/retry
   modal test with no connection to scroll, `refreshCorpus`, or anything
   this branch touches.

**Conclusion:** both the fix run and the no-fix-at-all run produced the
exact same shape of result — one single, different, seemingly-unrelated
test failing per full-suite pass — which is the suite's known pre-existing
background flake rate (matching `reference-cpu-saturation-flake-repro`'s own
closing note: "residual CI flakiness... different compose/skills test each
run... the durable answer is a scoped `--reruns`, not more per-test
chasing"), not something round 7's CSS change introduced. This is
structurally expected, not just observed-and-hoped: `overflow-anchor: none`
touches no JavaScript timing, ordering, or capture/restore code at all, so
it has no mechanism by which it could affect an unrelated test's own timing.

**One CSS-safety note for the record, not a blocker:** this fix is
Chromium-only in its guaranteed effect (`tests/ux/conftest.py` launches
`pw.chromium.launch()` — this closes the flake for the test suite
completely). For real users on engines that don't implement scroll
anchoring, the rule is a no-op; on engines that do but handle
`overflow-anchor` differently, this is unverified — out of scope for closing
this flake, worth a line in a future cross-browser pass, not worth blocking
this fix on.

---

## Falsified

**F-1 — "an in-flight smooth scroll survives a later explicit `scrollTo`
call" (would explain the ORIGINAL prior dossier's "residual, still
settling" framing literally).** Falsified by O-1: 5/5 clean cancellations,
zero drift, when the explicit `scrollTo` follows ~61ms after the animation
starts. Whatever "residual" means in the wild, it is not "the exact same
animation instance keeps moving after an explicit scrollTo overrides it."
> **⚠️ F-1 IS ITSELF NOW IN QUESTION (O-15).** It rests entirely on O-1,
> and O-1 **fails on CI** — 3/3 attempts, with *negative* drift
> (`300 -> 245`). So F-1 is established only for this local environment,
> not as a browser property. **Treat F-1 as unsettled**, not as a dead
> theory you may skip re-testing. It is the one entry in this section that
> should NOT be trusted as closed.

**F-2 — "a plain 100ms read-delay (matching the real test's own wait) is
sufficient to catch the drift once the ordering is right."** Falsified by
the first half of O-2: 5/5 passed at 100ms even with the corrected
(baseline-then-render) ordering. The mechanism needed a wider window to
manifest in this isolated instrument, which doesn't have the real test's
extra `refreshCorpus()`-settle elapsed time as a stand-in.

**F-3 — "honoring `prefers-reduced-motion` at the wizard-render call site
fixes mode C."** Falsified by O-4: direct A/B against the REAL target test
(`test_corpus_reload_preserves_scroll_position`, not just the isolated
instrument) shows the fix condition failing at a HIGHER rate (~62%, n=8)
than the unfixed control (~33%, n=6) run in the same session on the same
machine. The animation-timing framing (O-1/O-2/O-3) was a real, correctly
observed phenomenon, but not the primary defect — O-4's frame trace shows
the true defect is a max-scroll clamp, which an instant scroll corrupts
just as surely as (and possibly more reliably than) an animated one.
**Do not re-attempt the reduced-motion fix as scoped here without a new
mechanism.** The `_scrollBehavior()` helper + 5-site a11y fix may still be
worth keeping on its OWN merits (the reduced-motion gap is real regardless
of mode C), but it must not be presented as this bug's fix.

**F-4 — "mode C is caused by a SECOND `_wizardRender()` call, or by the
single real call arriving late (after the baseline)."** This was O-3's
explicitly-open (a)-vs-(b) question, and O-2's whole isolated instrument
was built on forcing case (b) by hand. Falsified by O-5: instrumenting the
REAL test recorded **exactly one** `_wizardRender()` invocation in 6/6
runs, always from `wizardInit <- onUserSelect`, and always ~500ms+ BEFORE
the baseline — in the failing run too. Neither (a) nor (b) happens in the
wild. `test_wizard_render_firing_after_baseline_creeps_it` reproduces a
real browser behavior, but **not the one the real test hits** — it is a
synthetic ordering, and its passing or failing is not evidence about mode
C. Do not use it as the acceptance signal for a fix.

**F-5 — "the max-scroll clamp (O-4) is mode C's mechanism."** Falsified by
O-8: the clamp was measured on the isolated instrument's 1206px page; the
real test's document is 27224px at the moment of corruption, so nothing is
clamped there. O-4's observation stands **for the artifact it was taken
on**; its generalization to the real flake does not.

**F-6 — "`overflow-anchor: none` on `.corpus-experience-list` fixes mode
C."** Falsified by O-11, against its own prediction registered before the
run. **Reverted.** Note the scope of what this kills: it refutes *this
placement*, not scroll anchoring as the mechanism (O-9's exact `dy == dh`
at two independent scales is not something a rival explanation gets for
free). Opting the list subtree out of *providing* anchor nodes does not
help if the anchor node the viewport actually locks onto lives **outside**
that subtree — which is now the leading untested placement, and is
pre-registered as round 5 below rather than smuggled in as a rescue of
round 4.

**F-7 — "the `300 -> 369` step is the wizard's `scrollIntoView` landing on
`#panelJD`'s top."** This is the framing the ENTIRE dossier was built on,
including its title. Falsified by O-9: the same step is `dy = dh = +69`, a
height-tracking shift, and O-5 shows no wizard render fires anywhere near
it. **The wizard rail is not implicated in mode C at all** — the branch
name and this dossier's title are now historical, not descriptive.

**F-8 — "protecting `refreshMergeSuggestions()`'s own growth (either via an
independent capture placed right before its DOM mutation, or via awaiting
it inside `refreshCorpus()` and passing the parent's own capture down)
fixes mode C, with no regression."** Two attempts, both on
`fix/ux-scroll-wizard-rail-flake` (renamed from
`chore/scroll-flake-round6-arms-bc` once O-18 made a fix candidate
concrete), both built on the mechanism O-18 correctly identified, both
falsified by running the REAL target test repeatedly — not by inspection,
not by a single green run:

- **Attempt 1 — independent capture, placed right before the DOM mutation
  inside `_loadMergeSuggestionsPage`, after its own fetch resolves.**
  Passed its own narrow falsification test (a standalone-call scenario) and
  an initial sanity run of the real target test. Broke on the FULL suite:
  3 tests failed, including the target test itself. Root cause, traced via
  a clean isolated timing probe: when this function is called from WITHIN
  an already-open `refreshCorpus()` cycle and its fetch happens to resolve
  QUICKLY (while that cycle's own `_renderCorpusList()` clear/rebuild is
  still mid-flight), the new capture reads a TRANSIENT, mid-mutation
  `scrollY` — and because `_captureScrollY`/`_restoreScrollY` let only the
  MOST RECENT capture's restore ever apply (correct, load-bearing behavior
  for the legitimate "a newer action supersedes a stale one" case —
  `test_restore_scroll_y_ordinal_defers_to_newer_capture` — this is NOT a
  bug to "fix away"), that wrong, transient capture silently outranked and
  defeated its own parent's correct one.
- **Attempt 2 — refreshCorpus() awaits refreshMergeSuggestions() and passes
  its own capture down explicitly (`opts._parentCapture`), so the nested
  call reuses the parent's already-known-correct target instead of
  re-sampling `window.scrollY`.** This DID fix attempt 1's specific
  regression — all 3 previously-broken tests passed again, repeatedly. But
  it introduced a DIFFERENT, worse problem: awaiting merge-suggestions
  makes each `refreshCorpus()` cycle take substantially longer to fully
  exit (a full extra network round-trip), which widens the window during
  which a SECOND action (a fresh `refreshCorpus()` call, an explicit
  baseline `scrollTo`) can land while the FIRST cycle is still active —
  observed directly: `openRC: [1, 2]` in a captured failure, meaning id=1
  had not yet exited when the test's own id=2 began, and the test's own
  baseline read itself came back already corrupted (`369`, not the `300` it
  had just set). **Measured on the REAL target test, no CPU saturation at
  all: 4 failures in 10 runs (40%)** — categorically worse than the
  original defect's ~1-in-6 rate **under** saturation. This is not a
  tradeoff worth taking; it does not net-improve reliability, it shifts
  which race fires and makes the shifted one more frequent.

**Both attempts reverted in full** (`git checkout HEAD --
static/app.js tests/...` back to the O-18 commit) before this branch's
close-out. **Do not rebuild on either shape without a new mechanism for the
overlap problem attempt 2 exposed** — any future fix that makes a
`refreshCorpus()` cycle take meaningfully longer needs to also address (or
measure it does not worsen) the overlapping-invocation window, not just the
straggler-past-exit window O-18 originally found. A fix that only reasons
about ONE cycle in isolation, ignoring what a SECOND, concurrent cycle
might observe mid-flight, is exactly the class of mistake both attempts
made.

---

## Inferred

**Why the corpus list grows in two stages** (h≈2170 with all 20 cards
already attached, then h≈27224) is not yet directly observed. Card
attachment completes first and ~25000px of height arrives later, but which
render pass adds it (a per-card bullet/summary fetch, an expand pass, image
or font layout) has NOT been traced. This matters only for choosing where
a fix attaches, not for the mechanism itself, which O-6 observed directly.

~~**Whether the `before = 369` drift and the anchoring shift are
independent.**~~ **RESOLVED by O-9 — they are the same mechanism**
(`dy == dh` at +69 and at +25054). There is no separate second bug to
chase, and no residual `300 -> 369` flake should be expected to survive a
correct anchoring fix.

**What selects the ~1-in-6 runs where anchoring actually fires** is the
central open question after O-10, and O-18's two wild captures don't
resolve it either — they establish WHAT the corrupting event is (a naked
`refreshMergeSuggestions()` fire-and-forget straggler, O-18) and WHERE it
lands (the gap between the test's own baseline and its own later
`refreshCorpus()` call), but not WHY it lands there only sometimes. That
depends on the straggler fetch's exact timing relative to the test's two
`refreshCorpus()` calls, which two captures can't characterize — it would
need many more wild captures specifically timing the straggler's arrival,
which is out of scope for what this branch set out to do (capture ENOUGH to
discriminate the mechanism, not fully characterize its trigger rate).

**Two speculative ideas from O-13's own list remain literally untested**
("which element the viewport has locked as its anchor at that instant";
"whether the growth is above or below that anchor"), but O-18 makes them
lower priority now: the mechanism is precise enough to reason about a fix
directly (see `## The fix`, candidate #3) rather than needing a fourth
synthetic arm first. **Do not build a fix without A/B'ing it against the
real test** — that is the exact mistake F-3, F-5 and F-6 each already made
on this branch, and O-18 being precise doesn't exempt a fix from that bar.

---

## Falsification

O-1/O-2 satisfied the instrument-first requirement for the (now falsified)
animation-timing framing. O-4 is itself a falsification experiment against
the fix that framing produced, run BEFORE trusting the fix (per C-7,
"green [an isolated instrument] is not evidence" if the real target test
isn't also checked) — and it caught the fix being wrong.

**Round 3 (RUN — this is O-5/O-6/O-7/O-8).** The owner-selected next round
was a clamp test. It was deliberately scoped **wider** than that
hypothesis, per C-7, and instrumented the REAL target test rather than the
isolated one — which is the only reason the clamp framing was caught as
non-generalizing (F-5) and the actual mechanism (scroll anchoring, O-6)
was seen at all. A clamp-only instrument would have confirmed the clamp on
the short isolated page and hidden its rival.

**Round 4 (RUN — REFUTED ITS OWN FIX; this is O-11/F-6).** Predictions
below were registered before the run; the failures persisted; the fix was
reverted the same session. **The measurement design is the reusable part:**
classifying every run by `dy` vs `dh` — not by pass/fail — is what made a
5-run arm informative at a ~17% base rate, and is what caught that the
O-6 discriminator table had sampled only one end of the interval.

**Round 5 step 0 (RUN — this is O-12).** Attributed the growth before
theorizing about it: it is `#mergeSuggestionsList`, not the corpus cards.
This is the step round 4 skipped, and skipping it is what made round 4's
placement unfalsifiable-in-practice rather than merely wrong.

**Round 5 step 1 (RUN — INCONCLUSIVE, this is O-13).** The probe was built
and it arms reliably (`dh = +25054`, 4/4) but does not reproduce the shift
(`dy = 0`, 4/4). **It is therefore not yet usable as the measuring device
step 2 depends on**, and step 2 (the document-level `overflow-anchor` A/B)
is BLOCKED behind fixing that — running it against a probe that never
fires would produce a guaranteed-green result that means nothing. That
trap is the whole reason round 5 was ordered this way.

**Round 6 arm A (RUN — NEGATIVE, this is O-14).** Tested growth-timing
singly, via a `settled`/`tight` parametrization of the probe. 11 armed
runs, `dy = 0` in all of them. Timing is not the selector.

**Round 6 arms B and C (RUN — both NEGATIVE, this is O-16/O-17).** The
remaining two candidates from O-13's list, tested **one at a time** on
`chore/scroll-flake-round6-arms-bc`:

- **B — no preceding shrink.** Tested via `fix/merge-suggestions-render-cap`'s
  (ledger item 11, incidental) pagination "Show more" append — a pure
  growth with no clear beforehand, unlike every prior probe. **10/10 armed,
  0/10 shifted (O-16).** Refuted.
- **C — an active `_restoreScrollY` settle loop.** Tested by starting the
  real production loop directly and confirming via captured timeline that
  it was genuinely still ticking (3 stable ticks accumulated, one short of
  the 4-tick exit) when the growth landed. **10/10 armed, 0/10 shifted
  (O-17).** Refuted — and refuted with direct evidence the loop was active,
  not an assumption.

**All three candidates from O-13's list (timing/arm A, no-shrink/arm B,
active-loop/arm C) are now exhausted — all negative.** Per this section's
own pre-registered plan, the next move was **not** a fourth guess: go back
to capturing more wild failures with the existing instrumentation. **RUN
(this is O-18).** CPU-saturation wild-capture (`chore/scroll-flake-round6-arms-bc`,
same branch) at the established 10-loader/8-core calibration produced only
the pre-existing unrelated `#panelCorpus` timeout (O-8) — that
oversubscription level is too harsh for THIS test's setup phase, drowning
mode-C signal in unrelated noise. Recalibrated to 6 loaders (0.75x cores):
14 runs, **2 genuine mode-C captures**, both showing the identical precise
mechanism (O-18) — a naked `refreshMergeSuggestions()` fire-and-forget
straggler from an earlier, already-exited `refreshCorpus()` cycle. Two
captures pin WHAT and WHERE; WHY it's only ~1-in-6 remains open and was
deliberately not pursued further this branch (would need many more
captures purely to characterize a trigger rate, not to identify a fixable
mechanism — diminishing return once the mechanism itself is precise).
**A fix candidate is now well-targeted (see `## The fix` #3), but not
attempted here** — left for explicit owner direction before implementing,
per this branch's own scope (investigation, not `fix/*`).

**Round 7 (PRE-REGISTERED, not yet run).** All three round-6 arms are
negative and both F-8 shapes (protecting `refreshMergeSuggestions()`'s own
growth via capture/restore timing, either independently-captured or
awaited-and-passed-down) are falsified — that whole class is now a bad bet,
including a third capture-timing variant (early synchronous capture,
paper-traced, not implemented) that would additionally regress the existing
"Loading… placeholder shrink" protection by self-invalidating
`refreshCorpus()`'s own restore via the ordinal most-recent-wins rule
(`app.js:5601-5630`). The one candidate from the original list never
attempted is `overflow-anchor: none` at the document/`body` level (F-6 tried
it on `.corpus-experience-list` only, and failed there specifically because
that element never grows — O-12). **Prediction, stated before running:** if
the real target test's `dy == dh` shifts vanish under an A/B against this
CSS change (n>=20 per arm, 6-loader calibration, same session), scroll
anchoring is confirmed AND suppressed at its source; if they survive
unchanged with the rule verified present in the served file (same
discriminator O-11 used), the fix is refuted and must be reverted, recorded
as F-9. **This goes straight at the REAL target test, not the synthetic
probe** — see the correction below.

**Correction to round 5's own text (superseded, kept for the record but do
not follow it):** the two-step text immediately below says to A/B any
document/`body`-level `overflow-anchor: none` placement against the probe
BEFORE promoting to the real test. That instruction is now known-dead:
O-13, O-14, O-16, and O-17 collectively showed the probe never reproduces a
shift in any arm (0 shifts in 31 armed runs combined) — it arms reliably but
the mechanism it's meant to measure never fires on it, for reasons this
branch never resolved (see `## Inferred`). Testing round 7 against the
probe first would be a guaranteed-green measurement that means nothing,
exactly the trap O-13's own text warns about. Round 7 skips the probe and
goes straight at the real test, the same way both F-8 attempts correctly
did.

**Superseded — round 5's original two-step text follows for the record.**
Two things must happen, in this order, and the first is not optional:

1. **Make the mechanism fire on demand.** At a ~1-in-6 trigger rate no
   arm of any affordable size can measure a fix honestly (round 4's 1/6
   vs 1/5 is the proof). Build a probe that sets a baseline, forces the
   list's second-stage growth, and reads `y` — and that reports `dy` vs
   `dh` rather than pass/fail. **Guard against F-4's lesson:** an isolated
   forced-ordering instrument already misled this branch once. This one is
   only admissible because the ordering it forces is directly observed in
   the wild (control run1, fix run4) — and it is a *measuring device*, not
   an acceptance signal. The real test remains the acceptance bar.
2. **Only then** A/B placements of `overflow-anchor: none` (document/
   `body` level first — the leading untested placement per F-6), each
   against the probe, and promote to the real-test A/B only what moves the
   probe.

Registered prediction for the document-level placement: if `dy == dh`
shifts vanish on the probe, anchoring is confirmed AND locatable; if they
survive a `body`-level opt-out, **scroll anchoring itself is refuted** as
the mechanism (a document-wide opt-out has no remaining hiding place) and
O-6/O-9 need a rival explanation for the exact `dy == dh` relation.

**Superseded — round 4's original text follows for the record.** Scroll
anchoring is a *browser* behavior with a direct off switch
(`overflow-anchor: none`). The falsification is therefore cheap and
sharp: suppress anchoring on the growing container and re-measure the REAL
test. Predictions to state BEFORE running, so the result can falsify:

- If O-6 is the mechanism, the `+25054`-shaped `y`-tracks-`h` failures
  disappear and the measured failure rate drops materially.
- If they persist unchanged, O-6 is wrong (or incomplete) and the
  `overflow-anchor` fix must be reverted, not kept "because it seems
  reasonable" — exactly the F-3 mistake.
- A residual, **differently-shaped** `300 -> 369` failure surviving at a
  lower rate would NOT falsify O-6; it is the separate corruption #1 the
  Inferred section flags, and needs its own round.

**Sample-size bar:** the current baseline is **1/6 failures with no CPU
saturation**. That is far too coarse to detect a rate change honestly —
at n=6 a fix could look perfect by luck. Round 4 must use meaningfully
more runs per side (and/or the CPU-saturation repro that raises the base
rate to ~17%, `reference-cpu-saturation-flake-repro`) before any claim
about the rate is made. Report n and failures as counts, never as a
rounded rate alone.

---

## The fix

**FIXED, round 7 (O-19).** `html, body { overflow-anchor: none; }` in
`static/style.css`. Two attempts based on option #3 below were built first,
tested against the real target test, and BOTH FALSIFIED (F-8) — see that
entry for the full data; that whole class (protecting
`refreshMergeSuggestions()`'s own growth via JS capture/restore timing) is a
dead end. The candidate that landed is option #1 at the document/`body`
scope (F-6 only tried it on the wrong subtree) — see O-19 for the full A/B
and the full-suite attribution trail that cleared it of an apparent,
unrelated full-suite failure.

Candidate shapes, in order of how surgical they seemed BEFORE F-8 —
**#1 landed (O-19); #3 tried and REFUTED (F-8); #2 was never attempted and
is now moot:**

1. `overflow-anchor: none` on the corpus list container — **TRIED,
   FALSIFIED (O-11/F-6), reverted** at that scope. **The document/`body`-level
   placement — TRIED, FIXED (O-19), landed.**
2. **Untested.** Reserve the list's height before the cards' second-stage
   layout lands, so the document does not grow above the anchor at all —
   this is the only remaining candidate from the original list that has
   never been attempted.
3. ~~Protect `refreshMergeSuggestions()`'s own growth (independent capture
   right before its mutation, OR await + pass the parent's capture down).~~
   **TRIED (both shapes), FALSIFIED (F-8), both reverted in full.** O-18
   correctly identified the naked fire-and-forget call as the mechanism;
   protecting it turned out to require reasoning about MULTIPLE concurrent
   `refreshCorpus()` cycles at once, not just the one that spawned the
   straggler — see F-8 for exactly how each attempt failed and what a
   correct fix would need to additionally handle (the overlapping-
   invocation window, not just the straggler-past-exit window).

**Test-side, and separable from the app fix (O-7):** the test's
`to_have_count(20)` settle gate proves attachment, not layout. A gate that
waits for `documentElement.scrollHeight` to stop changing would close the
race in the test regardless of which app fix lands. Whether that is the
right *product* answer is a separate call — a real user scrolling while
the list inflates hits the same anchoring shift, and a test-only gate
would hide that. **Do not land the test-side gate alone and call mode C
fixed**; that would convert an observed product bug into a green test.

---

## Acceptance bar

No fix has passed its own falsification test yet. Any candidate must be
checked the same way O-4 checked the last one, plus what O-5 added:

- A/B against the **REAL** `test_corpus_reload_preserves_scroll_position`,
  both conditions run in the same session on the same machine, with n and
  failure counts reported as counts (see the sample-size bar above).
- The isolated instrument
  (`test_wizard_render_firing_after_baseline_creeps_it`) is **NOT** an
  acceptance signal any more — F-4 showed it reproduces an ordering the
  real test never takes. Keep it as negative-space coverage; do not gate
  on it.
  **It is now marked `xfail(strict=False)`** with F-4 as the stated reason.
  Rationale, so a later session doesn't read this as a silenced failure:
  it was committed asserting the bug (correct at the time, C-7's
  "instrument first"), and F-4 then established its subject is **not** the
  defect — so it was a permanently-red gate entry asserting a non-defect.
  `strict=False` because the underlying effect reproduces ~9/10, so an
  occasional xpass is expected and must not itself go red. **This is not a
  weakened assertion** — the assertion is untouched; only its status as a
  gate signal changed, and only because the evidence changed. If a future
  round re-establishes this ordering as load-bearing, remove the marker
  rather than editing the assert.
- The captured spy timeline of any surviving failure must be inspected for
  shape, not just counted: a `y`-tracks-`h` `+N/+N` failure and a
  `300 -> 369` failure are different bugs (O-6 corruptions #2 and #1) and
  must not be pooled into one rate.

---

## Addendum, 2026-12-13 (item 62, `chore/scroll-creep-xfail-counts`)

Added as a dated entry; nothing above is edited. The full record is on work item 62.

- **The two wizard-render instruments are removed** (`test_wizard_render_smooth_scroll_creeps_explicit_baseline` and `test_wizard_render_firing_after_baseline_creeps_it`). The "Acceptance bar" line "Keep it as negative-space coverage" no longer describes the tree. By December both read a baseline of 194, the page's scroll limit, not 300.
- **O-1 is qualified.** "The explicit `window.scrollTo(0, 300)` ... cleanly CANCELLED the in-flight animation" held in the runs taken then. Measured on 2026-12-13: an explicit scroll made inside an animation-frame callback held in 96 of 96; made from a task queued by that callback it held in 0 of 96.
- **The product now guards that case** (`static/app.js`, beside `_scrollInterruptGen`), and `test_explicit_scroll_during_wizard_smooth_scroll_is_final` covers both positions, strict.
- **Still not observed:** why the first instrument failed on CI. O-15's `308 -> 294` does not fit a page shrink alone.
