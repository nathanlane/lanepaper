# Contributing to lanepaper

This file holds the gates, the test guide and the source style for this
repository.
Package code in `lanepaper/` also follows [CONVENTIONS.md](CONVENTIONS.md);
read it before editing a `.sty` file.
The toolchain and dependencies are in [README.md](README.md#dependencies).

## Repository layout

```text
lanepaper/      the package: lanepaper.sty and six internal lnp*.sty modules
demo/           the demo document (main.tex, preamble, title page, references)
tests/          pytest suite, shell harness and LaTeX fixtures
docs/adr/       architecture decision records
docs/agents/    configuration for agent skills
docs/specs/     specs in progress (if any); each is deleted once its issue is done
licenses/       license texts
```

Keep extra folders to a minimum.

## Gates

Run all three before you commit.
CI runs the same commands in the same order.

```bash
make lint    # ChkTeX over demo/*.tex
make build   # latexmk compiles demo/main.tex to main.pdf at the root
make test    # python3 -m pytest -q, then bash tests/run-tests.sh
```

If a gate fails, fix the cause; do not suppress the check.
`make help` lists every target.

`make build` can report "up-to-date" and leave an older `main.pdf` in place.
Run `make clean` first whenever you compare output.
The build uses the first `pdflatex` and `biber` on your `PATH`; see the
toolchain note in the README.

## Privacy checks

CI scans the proposed Git history for credentials and private data.
Use Gitleaks 8.30.1 locally to match the CI version.
Scan staged changes before committing.

```bash
gitleaks git --staged --redact=100 --no-banner
```

Run the CI privacy checks before pushing.

```bash
gitleaks git --log-opts='HEAD --full-history --diff-merges=first-parent' --redact=100 --no-banner
python3 tests/check_privacy.py
```

Keep real environment values, generated logs, local agent state and private
handoffs out of Git. Use portable paths and GitHub noreply addresses for commits.

For exact-value checks, optionally keep a restricted JSON file outside the
repository containing named lists of private strings, such as email addresses
or research identifiers. Pass it to `python3 tests/check_privacy.py
--private-values /path/to/private-values.json`. CI checks general privacy
categories without access to those private lists.

## Testing

`pytest` is the regression harness.
A shell script compiles the LaTeX fixtures.
l3build's `check` is not used; see
[ADR-0002](docs/adr/0002-l3build-for-packaging-pytest-for-tests.md).

```bash
python3 -m pytest -q                                 # pytest only
bash tests/run-tests.sh                              # every fixture
bash tests/run-tests.sh tests/fixtures/minimal.tex   # one fixture
```

### What runs where

```text
tests/
├── test_infrastructure.py     repository rules and doc-link guards
├── test_option_contracts.py   package and document contracts
├── test_measured_values.py    computed TeX dimensions
├── test_engine_guard.py       the pdfTeX-only guard, incl. xelatex/lualatex
├── tex_helpers.py             shared compile helpers (not collected)
├── test-bibliography.sh       Biber round trip; pytest runs it
├── run-tests.sh               compiles every .tex in fixtures/
├── fixtures/                  one feature per document
├── compilation/logs/          fixture logs (git-ignored)
└── visual/output/             generated fixture PDFs (git-ignored)
```

`run-tests.sh` runs `pdflatex` twice per fixture in a temporary directory.
It never runs Biber; only `test-bibliography.sh` does, so citation behaviour is
tested there. Each run requires a fresh fixture PDF. A full sweep clears old
fixture logs and PDFs, including those from retired fixtures. A targeted run
clears only the selected fixture's previous results.
`test_infrastructure.py` also checks relative Markdown links and documentation
paths in tracked sources, with exceptions for historical records and the
privacy denylist.
Retiring or renaming a doc therefore means updating its citations in code
comments too.

### Accepted warnings

In the demo's `main.log`:

- `LaTeX Warning: Command \showhyphens has changed`
- `Overfull` and `Underfull` boxes whose fix needs a prose or typography change

Remove anything else rather than hide it.

```bash
grep -n "^!" main.log                    # errors
grep -n "Warning" main.log main.blg      # warnings
```

In fixture logs, `run-tests.sh` fails any `Warning` or `Error` line except the
patterns in its own filter: undefined citations and references, empty
bibliographies, rerun requests, changed labels, and `\showhyphens`.

### When a fixture fails

- Read its log in `tests/compilation/logs/<name>.log`.
- Re-run that fixture alone with `bash tests/run-tests.sh tests/fixtures/<name>.tex`.
- "Found warnings in log" means a line got past the filter above; fix the
  fixture or the package.

### Adding a fixture

`run-tests.sh` picks up every `.tex` file in `tests/fixtures/`:

```latex
\documentclass[11pt,letterpaper]{article}
\usepackage{lanepaper}
\begin{document}
\section{Testing one thing}
\textsc{Small caps}
\end{document}
```

Name it for what it covers: `feature-name.tex`, or `issue-123.tex` for a
regression.
Keep each fixture to one feature.

Inputs resolve only through `TEXINPUTS` (`lanepaper/` and `demo/`), because
each fixture compiles in a temporary directory.
Write `\input{preamble.tex}`, not `./` paths.

### Proving a visual change

Fixture PDFs in `tests/visual/output/` are for manual comparison.
To prove that rendering did or did not change, compare page by page:

```bash
pdftoppm -r 150 -png before.pdf a/p
pdftoppm -r 150 -png after.pdf  b/p
ls a | wc -l; ls b | wc -l   # page counts must match
for f in a/*.png; do compare -metric AE "$f" "b/$(basename $f)" null: 2>&1; done
```

Different page counts are a change.
Otherwise, crop and look at every page that differs.
A total alone has passed for "no change" here before, and been wrong.

## Source style

### Document sources (`demo/`, `tests/fixtures/`)

These follow the README's "Writing a paper" rules, plus:

- One sentence per line, for clean diffs.
- Two-space indentation inside environments; no tabs.
- Floats use `[tbp]`, not `[h]`.
- Label prefixes: `sec:`, `subsec:`, `fig:`, `tab:`, `eq:`, `app:`.
- `\textcite{key}` for narrative citations, `\autocite{key}` for
  parenthetical ones, `\autocite[45--48]{key}` for pages.
- `\enquote{...}` for quotation marks, `\ldots` for an ellipsis, `--` for
  ranges and `---` for dashes.
- Write vertical space as an explicit length, such as `\vspace{13.2pt}`.

ChkTeX checks these files through `make lint`.
The suppressed warning classes are listed in CONVENTIONS.md section 10.

### Python and shell

- Python: PEP 8, formatted with Black (line length 88).
- Shell: Google Shell Style Guide.
- Do not commit notebooks.

To re-indent `.tex` files, run `latexindent -l -w demo/*.tex`.
There is no formatting target.

## Pull requests

- One branch per task, with a descriptive name such as `fix/footnote-rule`.
- Commit messages use `type(scope): short summary`, then wrapped bullets that
  say what changed and why.
- Add a `CHANGELOG.md` entry under today's date for any material change.
- Fill in the PR template's test plan.

Do not run `make ctan` while the maintainer's CTAN hold is active.
