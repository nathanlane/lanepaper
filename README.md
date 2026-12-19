# lanepaper

`lanepaper` is a LaTeX2e typography package for academic papers.
It sets the typeface, hierarchy, spacing, lists, captions and footnotes of an
ordinary LaTeX document without replacing the document's own structures.

This repository holds the package, a demo document that shows it, and the
tests.

## Status

The package version is v4.0.0.
Lanepaper has one entry point and two options. V4 removes 18 redundant public
exports; the [v3-to-v4 migration guide](MIGRATION_V4.md) lists their replacements.
For older papers, the [v2-to-v3 guide](MIGRATION.md) covers the previous
contraction.

```latex
\usepackage{lanepaper}            % the only load path
\usepackage[optical]{lanepaper}   % sourced optical refinements
\usepackage[nocolor]{lanepaper}   % grayscale palette, same hierarchy
```

Any other option is an error.

Lanepaper is not yet on CTAN.
Install it from this repository until a CTAN release is announced.

## What the package provides

- TeX Gyre Pagella text, harmonized `newpxmath` mathematics, and scaled
  Inconsolata monospace.
- Multiline equations add 6.6pt between rows by default. Authors can override
  `\jot` in the preamble after loading the Package.
- Microtype's shipped Pagella protrusion and default expansion, plus restrained
  small-caps tracking.
- Font-native word spacing at the active size and weight, including headings
  and notes. Explicit document spacing settings survive package loading.
  Existing documents may reflow.
- Styled standard sectioning commands, lists, quotations, figures, tables, and
  footnotes. Notes use hanging text, 12pt leading and extra clearance
  between successive notes. Title notes retain symbol marks.
- Tables use compact ordinary rows and dedicated clearance around booktabs
  rules. Local stretch settings remain available.
- A small title-page family for article title, author, date, abstract, keyword,
  and JEL metadata.
- A 13.2pt internal spacing quantum and 16.32pt body leading, used as
  typographic implementation details rather than a public grid API.
- Optional optical refinements and a grayscale mode, as described above.

The package configures document-owned integrations only where they contribute
to Lanepaper typography.
The document remains responsible for bibliography, language, cross-reference,
appendix, float, table-note, and page-rotation packages.

[API_REFERENCE.md](API_REFERENCE.md) lists every public command, environment
and length, with its values.

## Quick start

A minimal paper:

```latex
\documentclass[11pt]{article}

\usepackage{lanepaper}
\usepackage{csquotes}
\usepackage[backend=biber,style=authoryear]{biblatex}
\usepackage[english]{babel}
\usepackage{hyperref}
\usepackage{cleveref}
\addbibresource{references.bib}

\begin{document}

\section{Introduction}
\sectionopening{A page should make structure easy to see,}
and the rest of the paragraph carries the argument in ordinary prose.

\begin{itemize}
  \item Standard LaTeX structures remain the document's structure.
  \item Lanepaper supplies their typography.
\end{itemize}

\printbibliography
\end{document}
```

The package imposes no load order.
The one rule among the document's own packages is `hyperref` before
`cleveref`.

For a title page, use `\articletitle`, `\articleauthors`, `\articledate`, the
`articleabstract` environment, `\articlekeywords` and `\articlejel`.
Standard and compact titles use 26.4pt and 19.8pt leading respectively,
including titles with acknowledgements.

## Installing

Clone the repository:

```bash
git clone https://github.com/nathanlane/lanepaper.git
```

Then either put its package directory on the TeX search path:

```bash
export TEXINPUTS="/path/to/lanepaper/lanepaper:"
pdflatex paper.tex
```

or run `make install` in the checkout to copy the package into `TEXMFHOME`
(`make uninstall` removes it).

Load only `lanepaper`.
The `lnp*.sty` files are internal modules that `lanepaper.sty` loads itself.

## Supported toolchain

Lanepaper is pdfLaTeX-only.
XeLaTeX and LuaLaTeX stop with a package error, because the font stack is
8-bit: T1 encoding, Type 1 Pagella, `newpxmath`, `mathalfa` and `zi4`.

The format floor is LaTeX2e 2020-10-01.
The tested baseline is TeX Live 2025 with:

- pdfTeX 1.40.28
- latexmk 4.86a
- Biber 2.20
- ChkTeX 1.7.9

Other distributions may work if they provide the same packages.

The build uses the first `pdflatex` and `biber` on your `PATH`.
If you have more than one TeX installation, check `pdflatex --version` and
`biber --version` before trusting a result.

## Dependencies

The package and the demo have separate dependency sets.
A distribution package can bundle several of these files.

### Loaded by `lanepaper`

```text
amsmath amssymb array booktabs caption enumitem etoolbox fancyhdr footmisc
fontenc geometry graphicx iftex mathalfa microtype newpxmath tgpagella
titlesec xcolor zi4
```

`mathalfa` also selects the **boondox** fonts
(`\RequirePackage[cal=boondoxo,bb=boondox,frak=boondox]{mathalfa}` in
`lnpfonts.sty`).
TeX Live ships `mathalfa` in a package named `mathalpha`.

### Added by the demo

```text
babel babel-english biblatex cleveref csquotes hyperref
```

`babel-english` supplies the English definitions behind
`\usepackage[english]{babel}`.
The demo's bibliography needs the Biber program.

### Repository tools

`make`, Python 3 with `pytest`, `latexmk`, `pdflatex`, Biber, ChkTeX, Git and
Gitleaks.

### Installing with `tlmgr`

On TeX Live or MacTeX, the distribution names are:
`latex`, `amsmath`, `amsfonts`, `tools`, `graphics`, `booktabs`, `boondox`,
`caption`, `enumitem`, `etoolbox`, `fancyhdr`, `footmisc`, `geometry`, `iftex`,
`mathalpha`, `microtype`, `newpx`, `tex-gyre`, `titlesec`, `xcolor`,
`inconsolata`, `babel`, `babel-english`, `biblatex`, `cleveref`, `csquotes`,
`hyperref` and `biber`.

## Document ownership

The package does not load every package a paper might need.
Load these in the document when you want them:

| Need | Document-owned package or structure |
| --- | --- |
| Bibliography | `biblatex` and Biber, or another backend you choose |
| Language and hyphenation | `babel` with the paper's languages |
| Hyperlinks | `hyperref` |
| Smart cross-references | `cleveref` |
| Table notes | `threeparttable` |
| Wide-page rotation | `pdflscape` and its `landscape` environment |
| Appendices | Standard `\appendix` and ordinary sectioning |

When `hyperref` or `longtable` is loaded, the package styles it.
[CONVENTIONS.md](CONVENTIONS.md) section 9 states this configure-if-loaded rule.

## Writing a paper

Use standard LaTeX structures:

```latex
\begin{table}[tbp]
  \caption{A table caption goes above the table.}
  \centering
  \begin{tabular}{@{}lr@{}}
    \toprule
    Measure & Value \\
    \midrule
    Example & 1.0 \\
    \bottomrule
  \end{tabular}
\end{table}

\begin{figure}[tbp]
  \centering
  \includegraphics[width=.7\textwidth]{figures/example}
  \caption{A figure caption goes below the figure.}
\end{figure}
```

- Tables use `booktabs` rules and no vertical lines.
- Table captions go above the table; figure captions go below the figure.
- `lanepaperfigurenotes` sets a note block under a figure.
- Mathematics uses `amsmath` and standard notation such as `\mathbb{R}` and
  `\DeclareMathOperator`.
- Private `\lnp@...` names are not a document interface.

## Troubleshooting

**Errors after switching TeX Live versions.**
Auxiliary files from another release break the next run, often with
`Undefined control sequence` or `Paragraph ended before \@firstoffive`.
Delete the `.aux`, `.out` and `.bbl` files (`make clean` in this repository)
and compile again.

**"pdfTeX is required".**
The package stops under XeLaTeX and LuaLaTeX.
Compile with `pdflatex`.

**Undefined command after upgrading.**
Find the removed name and its replacement in the [v2-to-v3 guide](MIGRATION.md)
or the [v3-to-v4 guide](MIGRATION_V4.md).

**Biber exits with status 2 and an empty error log.**
If the output contains `Unicode::UCD: failed to find unicore/version`, macOS
has purged part of Biber's unpacked cache.
Delete the `par-*` directories under your temporary directory
(`/var/folders/<xx>/<id>/T/par-*`) and run Biber again.
Remove only the `par-*` entries.
The failure can return after a later purge.

**`babel` cannot find `english.ldf`.**
Install `babel-english`.
The document chooses its language; the package selects none.

**`Package microtype Info:` lines in the log.**
These are expected: every build reports microtype's protrusion, expansion and
tracking settings.
Do not add `verbose=silent`; it also hides real microtype warnings, such as a
font with no protrusion settings.

**A result changed although the source did not.**
Check which `pdflatex` and `biber` ran (see [Supported toolchain](#supported-toolchain)).

## Contributing

Gates, tests and source style are in [CONTRIBUTING.md](CONTRIBUTING.md).
Run the [privacy checks](CONTRIBUTING.md#privacy-checks) before pushing changes.
CI runs Gitleaks and the repository's private-data check.
Package code follows [CONVENTIONS.md](CONVENTIONS.md).

## Licensing

The files in `lanepaper/` are under LPPL 1.3c.
The other original repository files are MIT, under
[`licenses/LICENSE-MIT.txt`](licenses/LICENSE-MIT.txt).
