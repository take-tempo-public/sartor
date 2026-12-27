# Run b-evalprep, unit tiers

Branch `chore/run-b-evalprep`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`. The work: propose which
fixtures make the three tiers (item 194 scope 4), and bring items 184 and 137 up to date. **The membership below is a
proposal. The owner confirms it (`a1-tiers`: "Agent proposes, I confirm here"), and nothing in the code reads it.** No
paid call, no golden cell, prompt or code changed, so no cell went stale here.

## The proposal

Fixture names are directories in `evals/golden/golden-v1/fixtures/`. The sizes are the owner's, 12 / 36 / 132
(2026-12-13). Costs are the 2026-10-31 and 2026-12-10 assemble-mode measurements, one worker, judges included. Run C
regenerates every cell and calibrates again, so its figures replace these.

| Tier | Fixtures | About | Answers |
|---|---|---|---|
| Sentinel | 12 cells | $2 | Is anything broken, and does one level read differently from the others in the same profession? |
| Day to day | 24 cells, 12 pairs | $6 | Did this change help or hurt across fields? |
| Full golden | all 96 cells, all 36 pairs | $21 | Release gates, model swaps, planned comparisons |

### Sentinel, 12

Three professions at all four levels, "one per level in three fields".

- `web-backend-entry--payments-startup`, `web-backend-mid--retail-enterprise`, `web-backend-senior--health-system`,
  `web-backend-lead--freight-startup`
- `accounting-entry--tax-firm`, `accounting-mid--manufacturer`, `accounting-senior--distributor`,
  `accounting-lead--foundation`
- `electrician-entry--family-contractor`, `electrician-mid--residential-electric`,
  `electrician-senior--industrial-contractor`, `electrician-lead--municipal-utility`

**Why these three.** They come from three of the four profession families: the two largest (technology, 9 professions;
business, 7) and the trades, the one least like them. Together they cover all five employer settings, and candidates with
no credential, one or two, and up to four. The family left out is health, education and community, whose main
difference, licences, the electrician cells already exercise.

### Day to day, 24 cells

One per profession, six per level.

- Business and office: `accounting-senior--distributor`, `admin-assistant-lead--community-clinic`,
  `customer-support-entry--subscription-box`, `hr-mid--community-hospital`, `project-mgmt-senior--medical-center`,
  `sales-lead--packaging`
- Health, education and community: `medical-assistant-entry--family-practice`, `registered-nurse-mid--hospital-company`,
  `social-services-senior--youth-alliance`, `teacher-lead--school-network`
- Technology and product: `data-ml-entry--analytics-startup`, `hardware-embedded-mid--device-maker`,
  `mobile-senior--bank-mobile`, `product-mgmt-lead--learning-startup`, `security-entry--credit-union`,
  `sre-ops-mid--cloud-hosting`, `ux-design-senior--telehealth`, `visual-design-lead--branding-agency`,
  `web-backend-entry--payments-startup`
- Trades and construction: `carpenter-foreman-mid--remodeling`, `construction-pm-senior--commercial-builder`,
  `electrician-lead--municipal-utility`, `hvac-technician-entry--family-hvac`, `logistics-driving-mid--freight-carrier`

**The rule.** Sort the professions by group, then name, and give profession `i` (from 0) the level
`[senior, lead, entry, mid][i % 4]`. Sorting by group first keeps levels even inside each group. The 28-fixture sample of
2026-10-31 sorted by name alone and got four entry cells and no lead in the business group. All four starting levels were
compared. This one spreads the employer settings best: enterprise 7, health and nonprofit 6, startup 5, small business 5,
public sector 1. The other three have ten enterprise cells (two of them) or only two startups.

### Day to day, 12 pairs

Six of each kind. The full set has 24 advance and 12 change pairs, so change pairs are over-weighted on purpose: six is
already few to read a kind by.

- Advance (the next level in the same profession), two per step:
  `pair--electrician-entry-to-electrician-mid`, `pair--registered-nurse-entry-to-registered-nurse-mid`,
  `pair--customer-support-mid-to-customer-support-senior`, `pair--sre-ops-mid-to-sre-ops-senior`,
  `pair--carpenter-foreman-senior-to-carpenter-foreman-lead`, `pair--web-backend-senior-to-web-backend-lead`
- Change (a different profession): `pair--web-backend-mid-to-data-ml-mid`, `pair--mobile-lead-to-ux-design-lead`,
  `pair--accounting-senior-to-project-mgmt-mid`, `pair--teacher-mid-to-social-services-mid`,
  `pair--carpenter-foreman-mid-to-construction-pm-mid`, `pair--registered-nurse-mid-to-medical-assistant-mid`

**Why these.** Each kind touches all four profession groups. None is one of the nine pairs `faults-a` found trapping a
skill the résumé shows, so this list does not wait on that open decision.

## What the owner should know before confirming

1. **The sentinel is not inside the day-to-day tier.** They share three cells. One field at four levels and one level per
   field are different shapes, and making them nest would cost the day-to-day tier its breadth.
2. **"Three fields" is read as three professions.** It could mean three groups, with a different profession at each level.
   That reading covers more professions, but a difference between levels could then be the profession instead.
3. **Twelve cases cannot decide a comparison.** The design doc (6.4, "Size tiers") puts the need at about 30 to 40 cases
   when a change flips 15 to 20 percent of them. The day-to-day tier reaches that only if cells and pairs are read
   together.
4. **Pairs carry no iteration scenario**, so the iteration rubric is graded on at most 24 of the 36 day-to-day fixtures.

Moving a fixture between tiers later is free: it changes no cell. Only comparisons with that tier's earlier runs are lost.

## The two items

- **Item 184:** its text now names the single-call evals of `generate` and `generate_cover_letter`, each on a captured
  `context_set`. The design doc's section 9 row 4 already had them (owner, 2026-10-22); the item did not.
- **Item 137:** `depends_on` said 190 and `blocked_on` said 194, 184, 185 and 186. `blocked_on` now names item 190 and the
  whole chain behind it, 194 and 184 to 190. `depends_on` is unchanged, because each step's own `depends_on` leads back to
  194. The owner's pick was "Mark blocked on the evaluation chain" and listed no items; the shorter list was a session's
  reading. The current program puts 187 to 190 and 137 together in run J, which fits the full chain.

## Evidence

A script over the committed manifest, profiles and seeds, at `d4eccdf7`: the fixture names were read from the set, all
12 pair directories exist, and the level, setting and credential counts are its output. The script was not kept; the
rule above is enough to repeat it.

## Not seen

- No tier was run, so the costs are the older measurements times the counts. Generate mode costs more and is unmeasured.
- The text of these cells was not read for this unit. All 96 are stale and run C rewrites them; the names, levels and
  settings do not change with that.
- The design doc's size table (6.4) still shows the older proposal of about 21, about 12 and up to 96. Update it when the
  membership is confirmed.
- **Unenforced:** nothing checks a tier list, because none exists in code. Whoever builds one should fail on an unknown
  fixture name; today a selection that matches nothing exits 0 (the `consumers` entry).

## Stops and refusals

- The item-87 witness paused the first Write; re-run, it went through.
- Free memory at the fast gate's start and the gate's result are in the unit's card (the gate runs after this commit).
