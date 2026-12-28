# Bring your own real fixture

> **Purpose:** how to make an eval fixture from your own résumé and a job description (JD) you
> care about, check it for free, and run `--suite real` on it.
> **Audience:** `dev` — anyone changing a prompt or a model who wants to see the effect on
> their own material. It assumes a dev install and an Anthropic API key.
> **Authoritative for:** the steps to make and run a real fixture, and where its files may
> live. What each fixture file holds is defined in
> [`evals/README.md`](../../evals/README.md#anatomy-of-a-fixture).

Sartor ships no real fixture, on purpose. A real fixture is one person's work history and the
jobs they applied for, so each person makes their own and keeps it. To compare two prompts or
two models, use the committed suites instead: everyone can run those on the same text.

## Keep it on your machine

- **Git ignores the folder.** Everything under `evals/fixtures/real/` except its `.gitkeep` is
  in `.gitignore`, and so are the run's results under `evals/results/`, which hold the
  documents it generated. Don't add either with `git add -f`, and don't copy a real fixture
  into another folder of the repository.
- **A run sends it to the Anthropic API.** The résumé, the JD and the generated documents go
  there to be written and graded, as they do when you use the app.
- **Quote with care.** A result, a log line or a screenshot of a real run can hold personal
  data. Leave it out of issues, pull requests and commit messages.

## Make the fixture

1. **Create a folder** under `evals/fixtures/real/`, named with lowercase letters, digits and
   hyphens. Don't reuse the name of a committed fixture: `--fixture` looks in the synthetic
   folder first.
2. **Add `jd.txt`:** the JD as plain text, pasted as you found it.
3. **Add your résumé** as `resume.md`, `resume.docx` or `resume.pdf`. Skip this file if you
   run from a corpus seed (below).
4. **Add `expected.json`:** what a good result must contain and what would be false. Start from
   this, and replace every value:

   ```json
   {
     "candidate_name": "Your Name",
     "must_keywords": ["a skill you have that this JD asks for"],
     "forbidden_inventions": ["a degree you don't hold", "managed [0-9]+ engineers"],
     "notes": "What this fixture is meant to catch."
   }
   ```

   `forbidden_inventions` is the part only you can write. Each entry is a regular expression
   for a claim that would be untrue of you: an employer, a degree, a tool, a team size. The
   [field table](../../evals/README.md#expectedjson) explains every field.

## Run it

1. **Price it first.** This reads no key and calls no model:

   ```bash
   python evals/runner.py --fixture <folder> --subset smoke --estimate
   ```

   Check that it doesn't list your folder as one that will not load.
2. **Run one fixture on one rubric,** with a spending cap in dollars:

   ```bash
   python evals/runner.py --fixture <folder> --subset smoke --max-spend 0.50
   ```

3. **Run every real fixture** when that looks right:

   ```bash
   python evals/runner.py --suite real --estimate
   python evals/runner.py --suite real
   ```

`--suite real` skips a folder it can't load and logs why. If it can load none, it stops before
it reads your API key and names each folder with what is missing.

## Use your career corpus instead of a résumé file

If your history is already in Sartor, export it as a seed. The export calls no model, and it
writes only under `evals/fixtures/real/`:

```bash
python -m scripts.export_corpus_seed --user <name>
python evals/runner.py --suite real --seed evals/fixtures/real/<name>/seed.json
```

The seed replaces the résumé file, so each fixture folder then needs only `jd.txt` and
`expected.json`. The seed file alone is not a fixture. The import refuses a seed in which a
role has no company or an education entry has no institution, and it names the entry: fill the
name in and export again.

The Annotate tab of the [diagnostics console](diagnostics.md) builds a fixture for you out of
bullets you have reviewed. The [annotation
contract](../../evals/README.md#annotation-contract-evalsannotationpy) describes that route.
