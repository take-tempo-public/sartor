```toml
schema = 1
id = 206
kind = "item"
title = "There is no way to correct a record without rewriting it"
status = "open"
decision_owner = "user"
branches = ["chore/board-picks-2026-12"]
refs = [
  "docs/dev/docs-ia-design.md",
  "docs/dev/moved-paths.json",
  "docs/dev/work/items/0129-personal-framing-in-frozen-records.md",
]
summary = "Records are never rewritten, yet item 129 needed a correction and got a one-time edit. Owner wants a standing way."
```

Filed on 2026-12-11 at the owner's direction: "we should note this in the git record that we changed this before
release but should have a way of addressing this in the future."

**The problem.** `docs/dev/docs-ia-design.md` §3 rule 1 says "Records are never rewritten" and has no exception
clause. Item 129 found two records carrying wording the owner wanted gone. The only choices were to leave it or to
break the rule. The owner chose a one-time edit because the project is pre-release (commit `b0ad4384`), and asked
whether a correction could be carried without losing the original. Today it cannot.

**What the repo already does in two neighbouring cases** (both read on this branch)

- **A side file the checker reads.** §3 rule 3 of the same design keeps record links unedited and resolves a moved
  target through `docs/dev/moved-paths.json`. The record stays byte-identical; the correction lives beside it.
- **A dated erratum in place.** `docs/dev/RELEASE_ARC.md` carries "*[Erratum 2026-10-18: ...]*" after a sentence that
  was found false, and leaves the sentence. `RELEASE_ARC.md` is a live doc, not a record, so this is a pattern, not a
  precedent for records.

**Candidates, none designed or chosen**

| Option | Gain | Risk |
|---|---|---|
| A. An errata side file: record path, line, what is wrong, dated reason | Records stay byte-identical; one place lists every known correction | A reader of the record alone never sees it unless something surfaces it |
| B. A doc lint that bans named terms in live docs, with listed exceptions for records | Fails closed if the wording comes back; the exceptions list is the machine-readable "known" | Covers wording only, not a false statement of fact |
| C. An appended erratum block allowed in a record | The correction travels with the record | It is a rewrite of the file, so the rule needs an exception clause and a way to tell an erratum from an edit |
| D. Leave the rule absolute, decide each case | No new machinery | The next case is decided the way this one was |

**Not verified:** whether `scripts/doc_lints.py` can take a banned-term rule without new machinery (it has reviewed
exceptions with reason text, by an agent's report); how many records would need an entry today.

## Updates

### 2026-12-11 -- filed on `chore/board-picks-2026-12`
