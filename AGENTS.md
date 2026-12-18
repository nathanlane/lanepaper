# AGENTS.md

Mission: keep the `lanepaper` Package compiling cleanly on the tested toolchain,
with every change small, reviewed and reproducible.
Terms such as Package, Demo and Module are defined in [GLOSSARY.md](GLOSSARY.md).

## Rules

1. Rendered output stays pixel-identical. Change margins, fonts, colours,
   spacing, numbering or float placement only when a ticket or spec explicitly
   calls for it, and prove the change by raster comparison (CONTRIBUTING.md,
   "Proving a visual change"). Exception: a bug fix that makes output match
   documented behaviour needs neither a spec nor a raster proof.
2. Make the smallest change that passes the gates.
3. Package code in `lanepaper/` follows [CONVENTIONS.md](CONVENTIONS.md). Read it
   before editing a `.sty` file. Mark deliberate, non-obvious decisions with
   `%% FIX:` (section 7).
4. Update `CHANGELOG.md`, and any doc the change makes false, in the same PR.

## Gates

Run `make lint`, `make build` and `make test`, in that order; each must exit 0.
CI runs the same three. [CONTRIBUTING.md](CONTRIBUTING.md) explains what each
covers, the accepted warnings, the test layout and the commit format.

## Done means

- All three gates exit 0 and `main.pdf` is rebuilt from clean.
- A `CHANGELOG.md` entry sits under today's date.
- Any visual change has a raster comparison and a ticket or spec that asked
  for it.

## Specs

`docs/specs/` holds only specs whose issue is still open.
Delete a spec once its issue is implemented; the issue keeps the record.

## Agent skills

### Issue tracker

Issues and specs live in GitHub Issues on `nathanlane/lanepaper` (managed via `gh`; PRs are not a triage surface). See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` and `docs/adr/` at the repo root). See `docs/agents/domain.md`.
