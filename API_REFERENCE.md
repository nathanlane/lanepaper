# Lanepaper v3 API reference

This file lists every public name the `lanepaper` package defines: its options,
commands, environments, lengths and page styles. A name without the `\lnp@`
prefix is public; the boundary is set in [CONVENTIONS.md](CONVENTIONS.md).
Private `\lnp@` names can change without notice.

Commands not listed here come from standard LaTeX or from a package the
document loads itself. Upgrading a v2 document is covered in
[MIGRATION.md](MIGRATION.md).

## Contents

1. [Loading and options](#loading-and-options)
2. [Title page](#title-page)
3. [Footnotes](#footnotes)
4. [Headings](#headings)
5. [Paragraphs](#paragraphs)
6. [Lists](#lists)
7. [Quotations](#quotations)
8. [Figures and tables](#figures-and-tables)
9. [Page numbers and page styles](#page-numbers-and-page-styles)
10. [Numeric constants](#numeric-constants)
11. [Global settings](#global-settings)
12. [What the document owns](#what-the-document-owns)

## Loading and options

```latex
\documentclass[11pt]{article}
\usepackage[optical,nocolor]{lanepaper}   % both options are optional
```

`\usepackage{lanepaper}` is the only supported load path (ADR-0006). The
`lnp*.sty` files are internal modules; do not load them directly. The package
is designed and tested for the standard `article` class at `11pt`.

The package needs pdfLaTeX and a LaTeX format from 2020/10/01 or later. Under
XeLaTeX or LuaLaTeX it stops with one error naming the problem.

| Option | Default | Effect |
|---|---|---|
| `optical` | off | Runt control: discourages a paragraph's last line from being shorter than about 30% of the measure (Hochuli, *Detail in Typography*). A paragraph that cannot be rebroken pays in word spacing instead. |
| `nocolor` | off | Converts the package palette to greys through xcolor's gray model. Heading levels stay distinct. |

Any other option is an `Unknown option` error. Widow and orphan protection is
on in every document; it is not part of `optical`.

## Title page

The title, author and date commands each end their own paragraph and add the
space below them. `articleabstract` does not end the paragraph, so leave a
blank line after it. `\authorspace` and `\elegantauthor` are inline. The
demo's `demo/titlepage.tex` shows a complete title page.

```latex
\titlefootnotesetup
\begin{center}
\articletitlefootnote{The Title}{We thank the reviewers.}
\articleauthors{Jane Smith\footnote{University.} \authorspace John Doe}
\articledate{\today}
\begin{articleabstract}
This paper ...
\end{articleabstract}

\articlekeywords{typography, LaTeX}
\articlejel{C01, D02}
\end{center}
\clearpage
\titlefootnotereset
```

#### `\articletitle{title}`
Sets the title in 22pt bold on 26.4pt leading in the section-heading colour,
followed by `\titlespacemajor` of space.

#### `\articletitlefootnote{title}{note}`
`\articletitle` with a footnote attached to the end of the title.

#### `\articletitlecompact{title}`
Sets the title in 16pt bold on 19.8pt leading in the text colour, followed by
19.8pt of space.
Use it for long titles or many authors.

#### `\articletitlecompactfootnote{title}{note}`
`\articletitlecompact` with a footnote attached to the end of the title.

#### `\articleauthors{names}`
Sets the author line in 13pt, followed by `\titlespacemajor`. Separate names
with `\authorspace`.

#### `\authorspace`
A horizontal space of `\authorspacer` between author names.

#### `\elegantauthor{name}`
Sets one name in 12pt regular type. It adds no space and ends no paragraph, so
it can sit inside `\articleauthors`.

#### `\articledate{date}`
Prints "This version: *date*", with the label in grey, followed by
`\titlespacemajor`.

#### `articleabstract` environment
A block `\titlepagewidth` wide. It starts with the label "Abstract" in small
caps and sets the text at `\small` with no paragraph indent.

#### `\articlekeywords{keywords}`
A `\titlepagewidth` block: the small-caps label "Keywords:" followed by the
argument as given, at `\small`.

#### `\articlejel{codes}`
The same block with the label "JEL Classification:" and half the space above.

### Title-page lengths

Each length is set once at load time; change it with `\setlength`.

| Length | Default | Used by |
|---|---|---|
| `\titlespacemajor` | 26.4pt | Space after the title, authors and date |
| `\titlespaceminor` | 19.8pt | Space above the keywords (half of it above JEL) |
| `\titlespaceinter` | 13.2pt | Scales the paragraph spacing and label gap in the abstract |
| `\authorspacer` | 4.5% of `\textwidth` | `\authorspace` |
| `\titlepagewidth` | 72% of `\textwidth` | Abstract, keyword and JEL blocks |

## Footnotes

Body footnotes use oldstyle figures as marks. Note text is 8.5pt on a 12pt
baseline, with a 13.2pt hanging indent. Wrapped lines and subsequent
paragraphs align with the beginning of the note text. A 6pt marker is raised
3pt and right-aligned with a 3.3pt gap before the text. The ordinary baseline
interval is 15.3pt between notes, with additional clearance for tall content.
A short black hairline rule fits within the insertion's allocated space, with
a preceding insertion skip of 26.4pt plus 2pt minus 1pt. Notes can split across
pages. `\footnote` keeps LaTeX's optional mark argument, as in
`\footnote[7]{text}`.

The package loads `footmisc`. To pass it options, write
`\PassOptionsToPackage{bottom}{footmisc}` before `\usepackage{lanepaper}`;
loading `footmisc` again afterwards causes an option clash.

#### `\titlefootnotesetup`
Starts title-page notes: resets the footnote counter, switches marks to
symbols (\*, †, ‡), uses a short grey rule and an insertion skip of
13.2pt plus 2pt minus 1pt. It preserves the active note formatter, including
a document override, and includes the final note's depth within the page's
bottom margin.

#### `\titlefootnotereset`
Ends title-page notes: resets the counter and restores the package's body
footnote style. Call it after the title page has been output, for example
after `\clearpage`. Reset restores the original page-depth settings and the
package's own numbering and note formatter, overriding any document-defined
mark or formatter previously in use.

#### `\multiplefootnotes{marks}`
Sets several marks in one superscript with a small kern before them.

## Headings

The package styles the standard sectioning commands with `titlesec` and sets
`secnumdepth` to 3.

| Level | Size | Style |
|---|---|---|
| `\section` | 18pt | Bold, navy |
| `\subsection` | 14pt | Bold, dark blue-grey |
| `\subsubsection` | 12pt | Bold, charcoal |
| `\paragraph` | 11pt | Bold italic, dark grey, run-in |

The first paragraph after a heading is not indented. Use `\section*` for an
unnumbered section, as usual.

### Section spacing presets

Each preset sets the space before and after `\section` only. Subsection and
lower spacing does not change. A preset is an ordinary declaration: it applies
from where it is used, and a group limits it.

| Preset | Before `\section` | After `\section` |
|---|---|---|
| `\spacioussections` | 26.4pt | 13.2pt |
| `\moderatesections` | 19.8pt (default) | 13.2pt |
| `\compactsections` | 13.2pt | 13.2pt |
| `\tightsections` | 13.2pt | 6.6pt |

### Other heading commands

#### `\paragraphsc`
Declaration. Later `\paragraph` headings use bold small caps instead of bold
italic.

#### `\displayparagraph{heading}`
An unnumbered bold small-caps heading with space around it; the text after it
starts unindented. It does not start a new paragraph by itself, so end the
previous paragraph with a blank line.

#### `\safeparagraph{heading}`
An unnumbered bold-italic heading on its own line, followed by an unindented
paragraph. It is a plain alternative to `\paragraph` that does not go through
`titlesec`, so it makes no table-of-contents entry.

## Paragraphs

The body is 10.95pt Pagella on a 16.32pt baseline, with a 13.2pt paragraph
indent and no space between paragraphs. Change them with `\setlength` on
`\parindent` and `\parskip`.

| Command | Effect |
|---|---|
| `\sectionopening{text}` | Sets `text` in small caps at the start of an unindented paragraph. The rest of the paragraph follows in the same paragraph. |
| `\noindentpar` | Starts the next paragraph flush left (`\noindent`). |
| `\forceindent` | Inserts a horizontal space of `\parindent`. |
| `\centeredpar{text}` | Sets `text` as one centred paragraph. |
| `\dialogue{text}` | Sets `text` as its own indented paragraph. |
| `\compactpar` | Legacy. Inserts −3.3pt of vertical space. Prefer `\vspace`. |
| `\loosepars` | Legacy. Inserts 3.3pt of vertical space. Prefer `\vspace`. |

### One-paragraph line-breaking profiles

Each command takes one paragraph as its argument, typesets it with local
settings, and ends it.

| Command | Local settings |
|---|---|
| `\tightpar{text}` | Higher `\tolerance` and some emergency stretch: more permissive than the default. |
| `\loosepar{text}` | Much higher `\tolerance` and emergency stretch: very permissive. |
| `\riverlesspar{text}` | Fixed interword spacing (0.28em) and sentence spacing (0.42em), with stretch and shrink, scoped to the paragraph. The interword space exceeds the native body space. |
| `\balancedpar{text}` | Discourages a last line shorter than a quarter of the measure, and penalises a hyphen on the second-last line. |
| `\nohyphpar{text}` | No hyphenation, including at explicit hyphens. |
| `\techpar{text}` | Allows hyphenation and breaks after math operators and relations more readily. |

## Lists

The package styles `itemize`, `enumerate` and `description` with `enumitem`.
Paragraphs inside a list are not indented.

| Level | `itemize` | `enumerate` |
|---|---|---|
| 1 | Grey bullet | Oldstyle figure and period |
| 2 | Grey en dash | Letter and parenthesis: a) |
| 3 | Smaller grey bullet | Roman numeral and period |

Items are 3.3pt apart. A first-level list has 6.6pt above and below it and a
26.4pt left margin; nested lists add 13.2pt of indent and 3.3pt above and
below. Levels deeper than three compile but keep the class's default labels.

`description` sets its terms in dark-grey small caps with the same margin and
spacing as a first-level list.

For one-off changes use `enumitem`'s own options, for example
`\begin{itemize}[itemsep=0pt]`.

#### `inlineitem` environment
An inline list inside a sentence: items get labels (a), (b), (c) and are
joined by semicolons.

```latex
The colours are \begin{inlineitem} \item red \item green \end{inlineitem}.
```

## Quotations

The package redefines `quote` and `quotation`. Both set 10.5pt dark-grey text
with 26.4pt margins on each side, 13.2pt of space above and below, and 6.6pt
between paragraphs. In `quote` no paragraph is indented; in `quotation`
later paragraphs are indented 13.2pt.

## Figures and tables

Floats are the standard `figure` and `table` environments. The package sets
caption typography and leaves placement to the document.

- Captions are body size, ragged right and full width, with a bold label and
  a period: "Table 1." The spacing assumes table captions above the table and
  figure captions below the figure.
- The package loads `array` and `booktabs`. Use booktabs rules and no vertical rules.
  The default `\arraystretch` is 1.08 for tables and mathematical arrays.
  Booktabs rules have their own clearance. For denser or looser rows, set
  your own stretch inside the float with `\renewcommand{\arraystretch}{...}`.

#### `lanepaperfigurenotes` environment
Notes under a figure, placed after `\caption`. Sets the notes in
`\footnotesize`, flush left and ragged right, with a small gap between
paragraphs.

```latex
\begin{figure}[tbp]
  \centering
  \includegraphics[width=0.8\textwidth]{figure.pdf}
  \caption{A figure}
  \begin{lanepaperfigurenotes}
    \emph{Notes:} What the figure shows.

    \emph{Source:} Where the data come from.
  \end{lanepaperfigurenotes}
\end{figure}
```

Table notes are document-owned: load `threeparttable` and use its own
environments.

## Page numbers and page styles

The package redefines three page styles with `fancyhdr`:

| Page style | Content |
|---|---|
| `plain` | A centred page number in 10pt grey oldstyle figures. No rules. |
| `empty` | Nothing. |
| `firstpage` | Nothing; the same as `empty`. |

At `\begin{document}` the package selects `plain`, unless the document chose
another page style before that point. Select `fancy`, together with any
`\fancyhead` or `\fancyfoot` settings, in the preamble: `plain` and `fancy`
share fancyhdr's settings, so selecting `plain` clears them.

| Command | Effect |
|---|---|
| `\frontmatterpages` | Roman page numbers and `\pagestyle{plain}`. |
| `\mainmatterpages` | Arabic page numbers and `\pagestyle{plain}`. |
| `\unnumberedpage` | `\thispagestyle{empty}` for the current page. |
| `\protectfooter` | Inserts 13.2pt of vertical space. |
| `\fixfooter` | Inserts `\vfill`. |

## Numeric constants

These macros expand to numbers. The package defines them but does not use
them; they remain for documents that do.

| Macro | Value |
|---|---|
| `\goldenratio` | 1.618 |
| `\goldenratioMinor` | 0.618 |
| `\modularscale` | 1.333 |
| `\modularscaleMinor` | 0.75 |
| `\monospacescale` | 0.96 (the monospace font is loaded at this scale, but not by reading this macro) |
| `\mathscale` | 1.0 |

## Global settings

Loading the package also sets the following. None of it needs a command.

- **Page:** a 6in measure centred on whatever paper size the class selects,
  1.25in top and bottom margins. `\geometry{...}` after loading overrides it.
- **Fonts:** TeX Gyre Pagella text in T1 encoding, `newpxmath` mathematics,
  `mathalfa` calligraphic, blackboard and fraktur alphabets, and Inconsolata
  (`zi4`) monospace scaled to 0.96. `amsmath` and `amssymb` are loaded. Text
  and tables use lining figures; oldstyle figures appear only in page numbers,
  first-level `enumerate` labels and body footnote marks.
- **Microtype:** protrusion, expansion and tracking on, with microtype's
  shipped Pagella settings. Pagella small caps get +50 tracking; other text is
  not tracked.
- **Line breaking and pages:** strict widow and orphan penalties,
  `\raggedbottom`, and a stricter hyphenation profile with a list of
  hyphenation exceptions for economics and methods terms.
  Word spacing follows the active font in prose, headings and notes by
  default. The package leaves `\spaceskip` and `\xspaceskip` untouched,
  preserving explicit document settings. Existing documents may reflow.
- **Mathematics:** display-math spacing and multiline row spacing are set from
  the 13.2pt spacing quantum, and math spacing is slightly wider than
  default. Multiline equations add 6.6pt (`\jot`) between rows; the total
  baseline distance also depends on the material in each row. An assignment
  to `\jot` after loading the Package survives into the document.
- **Colour:** headings, title-page text, list markers, quotations and page
  numbers use a small private palette; body text keeps the default black.

The 13.2pt spacing quantum behind most of these values is internal, not a
public length; see
[ADR-0004](docs/adr/0004-baseline-grid-is-a-spacing-quantum.md) and
[ADR-0005](docs/adr/0005-what-the-spacing-quantum-is.md). A document that
wants the same space writes the length, as in `\vspace{13.2pt}`.

## What the document owns

The package does not load these; the document chooses them. Two are
configured if the document loads them (ADR-0003):

- `hyperref`: once both packages are loaded, in either order, the package
  turns on `colorlinks` and sets navy link colours. To use other colours, call
  `\hypersetup` after both.
- `longtable`: captions get the table caption style and full text width.

The rest are not configured at all.

- **Bibliography:** load `biblatex`, `natbib` or another system and pick its
  style. The demo uses `biblatex` with Biber and `style=authoryear`; see
  `demo/preamble.tex`.
- **Cross-references:** load `cleveref` or similar yourself.
- **Language:** load `babel` yourself.
- **Appendices:** use `\appendix` or a package of your choice.
- **Table notes:** load `threeparttable`.
- **Colours:** the palette names are private. Define your own with
  `\definecolor`.

[README.md](README.md) lists the packages `lanepaper` loads and the tested
toolchain.
