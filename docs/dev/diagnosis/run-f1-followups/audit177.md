# Run f1-followups, unit audit177

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Item 177, point 12, audited; the item stays open. No product code, test, prompt, metric or guard changed. No paid call.

## What was done

- `docs/dev/diagnosis/context-reads-outside-the-lock.md`: every read of a context file, whether the lock covers it, what
  the value is used for, and what a person would see. It names every pattern searched, with those that found nothing.
- Item 177 has a dated update. No register lists diagnosis files, so the document needed no other entry.

**Wider than the brief,** which asked for a list from the code: a scratch test also refused chosen reads through seven
real routes, because "could be seen by a person" was otherwise a guess. Its output is quoted in the document.

## Found, not fixed, for the close-out to carry to run E

1. **Six reads answer as if the file were empty when the read is refused.** Seen with a refusal made on purpose: Compose
   opens without the saved choices, the résumé preview shows a bullet the person left out, and Resume opens an older
   iteration. Read only: Compose may then draft a new summary, a paid call, over the person's own.
2. Six more reads answer a bare 500, before any paid call.
3. Five places decide something from the early read and can act on an old copy. First: a typed edit saved while Generate
   runs stays in the old file. All read, none seen.

**The refusal was not seen to happen by itself:** 0 of 683 requests beside a constant writer. It is known from item
156's tight-loop probe, and only on Windows.

## Stops and refusals

- The item-87 witness paused the first Write once; it was sent again.

## Not seen

- Anything in a browser: what the page shows is read from `static/app.js`.
- The other routes' answers to a refused read: the other thirteen 400s share one shape and were only read.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
