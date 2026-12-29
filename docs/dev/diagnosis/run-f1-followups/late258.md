# Run f1-followups, unit late258

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Item 258, point 2, the generate only. No paid call; no schema, prompt, golden cell or guard changed.

## Observed

At `6c41b661`, in a browser. Analyze, Compose and Template are driven for profile one, Generate is clicked, the request
is held, the run is ended, and then the request is let go. Only the LLM entry points are stubbed.

- **The late answer opens step 6 with the old run's document**, in all three ways a run ends on the page: another
  profile selected, "Start new tailoring", and the wordmark (home, no profile selected). From the `-vv` output, with
  the local folder cut:

  ```text
  E     {'context': '...late_one_258\\context_20261228_232510_iter1.json'} != {'context': ''}
  E     {'step': 6} != {'step': 1}
  E     {'iteration': 1} != {'iteration': 0}
  E     {'generated': '# Late_One_258\n\n## Summary\n\nStubbed positioning summary, ...
  ```

- **A late failure does it too.** With the request answered 400, or cut off, the error window opened over the other
  profile: `Locator expected to be hidden / Actual value: visible` on `#errorModal`.
- The two controls passed before the fix and have to go on passing: a slow generate still lands when nothing changed,
  and when the same profile is selected again.

The reproduction is committed on its own, before the fix: `test_20261228_late_generate_is_dropped.py`.
