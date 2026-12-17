# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`GLOSSARY.md`** at the repo root: defines the canonical terms (`Package`, `Template`, `Demo`, `Module`, `configure-if-loaded`, `Vendoring`, `Baseline grid`, `Quantum`) and the synonyms to avoid.
- **`docs/adr/`**: read ADRs that touch the area you're about to work in (for example `docs/adr/0001-package-first-with-separate-template.md` through `docs/adr/0006-one-public-entry-point-and-a-narrow-v3-interface.md`).

If either does not exist in a checkout, **proceed silently**. Don't flag its absence; don't suggest creating it upfront. The `/domain-modeling` skill creates or updates them lazily when terms or decisions actually get resolved.

## File structure

Single-context repo:

```text
/
├── GLOSSARY.md
├── docs/adr/       ← architecture decision records
├── lanepaper/      ← Package entry point and internal modules
└── demo/           ← Demo document
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the term as defined in `GLOSSARY.md`. Don't drift to synonyms the glossary explicitly avoids.

If the concept you need isn't in the glossary yet, that's a signal: either you're inventing language the project doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts

If your output contradicts an existing ADR, surface it explicitly rather than silently overriding:

> _Contradicts ADR-0006 (narrow v3 interface), but worth reopening because…_
