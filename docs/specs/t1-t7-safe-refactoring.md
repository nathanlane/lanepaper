# Draft Specification: `lanepaper` Safe Refactoring & Public-Readiness Pass (T1–T7)

- **Status:** Draft (revised after 2026-12-17 review; ready for implementation)
- **Repository:** `nathanlane/lanepaper`
- **Baseline revision:** `8941681` (`chore: clean .lof and .lot after each fixture (#105)`, post-`v3.0.0` tag `1150f21`)
- **Date:** 2026-12-17 (rev 2)
- **Target format & toolchain:** LaTeX2e `2020/10/01`+, pdfTeX-only, TeX Live 2025 (`/usr/local/texlive/2025/bin/universal-darwin/pdflatex`, `1.40.28`; matching `README.md` and `.github/workflows/ci.yml`), plus `latexmk`, `biber`, `chktex`, `python3 -m pytest`, `pdftoppm`, and ImageMagick `compare` (7.1.x) for raster proofs

## 1. Objective & Scope

Prepare the public `v3.0.0` codebase cleanly while open architectural, API, and visual decisions are resolved separately (see sibling follow-up tickets `tickets/D01-*.md` through `tickets/D12-*.md`). Every task **T1–T7** meets four entry conditions:

1. **Zero open design questions** — one unambiguous, convention-compliant target state.
2. **Zero public-API break** — every public command, length, environment, page style, and package option of `v3.0.0` remains defined with its existing signature.
3. **Zero visual change on repository builds (with four narrow edge-case behavior changes documented for `CHANGELOG.md`)** — rendered output of `demo/main.tex` (`main.pdf`) and every existing fixture stays pixel-identical (`AE=0`). Four narrow behavioral changes are accepted and must be listed in `CHANGELOG.md`:
   - `T1`: `\jot`, `\hyphenpenalty`, and `\exhyphenpenalty` set by a document preamble or a later package *after* `\usepackage{lanepaper}` now win instead of being overwritten/incremented at `\begin{document}`.
   - `T2`: `\titlefootnotesetup` no longer overwrites `\@makefntext` (it uses whatever `\@makefntext` is currently in force; identical unless a document redefined `\@makefntext`, and `\titlefootnotereset` still restores `lanepaper`'s main footnote style).
   - `T3`: the undocumented, unprefixed global `\oldfootnote` is removed from the public namespace (renamed to `\lnp@oldfootnote`).
   - `T3`: `\paragraphsc` no longer emits a stray `3.59302pt` space (measured) when called in horizontal mode.
4. **Minimal throwaway risk** — package changes remain valid regardless of whether `lnp*.sty` modules are later collapsed (`D01`) or public exports are removed (`D02`–`D04`, `D09`). **Exception (`T6` shell scripts):** hardening `tests/run-tests.sh` and `tests/test-bibliography.sh` is throwaway work *if* `D10` later chooses Option A (deleting both scripts); that bounded cost is accepted because `run-tests.sh` currently leaves stale auxiliary files in the repository root on compile failure today while `D10` awaits an ADR-0002 decision.

### Explicitly Out of Scope (Deferred)

Do not expand T1–T7 to include any of the following; each has a dedicated decision ticket in `tickets/`:

- `D01` — Collapsing `lanepaper/lnp*.sty` into 1 file or 3–4 balanced modules (overlaps open issue `#92`).
- `D02` — Removing or wiring dead/shallow public exports (`\monospacescale`, `\mathscale`, `\goldenratio*`, `\modularscale*`, `firstpage`, `\compactpar`, `\loosepars`, `\noindentpar`, `\forceindent`, `\centeredpar`, `\dialogue`, `\protectfooter`, `\fixfooter`, `\frontmatterpages`, `\mainmatterpages`, `\unnumberedpage`, `\tightpar`, `\loosepar`, `\riverlesspar`, `\balancedpar`, `\nohyphpar`, `\techpar`).
- `D03` — Replacing `\titlefootnotesetup` / `\titlefootnotereset` with a scoped environment.
- `D04` — Prefixing remaining public macros (`CONVENTIONS.md:137-141`).
- `D05` — Changing `hyperref` override precedence when the user passes options or calls `\hypersetup`.
- `D06` — Changing shipped `listparindent` (`0pt` vs. `13.2pt`), `quotation`'s `\lnp@gridunit` horizontal indent, or `\exhyphenpenalty` (`2000` vs. `1000`).
- `D07` — Dropping `footmisc`, the `\footnote` `\nobreak` wrapper, or `fancyhdr`.
- `D08` — Replacing `ROBUSTNESS (#55)` with `\NewDocumentCommand` or `\DeclareRobustCommand`.
- `D09` — `\displayparagraph` / `\safeparagraph` fixes (`\selectfont`, `\nobreak`, `\@afterheading`, `\vspace` after `\par`, `18pt`/`6pt` literals) or removal.
- `D10` — Folding `tests/run-tests.sh` and `tests/test-bibliography.sh` into `pytest` (ADR-0002). *(May be decided independently of `T6`'s shell edits.)*
- `D11` — Bulk-trimming `API_REFERENCE.md` and adding an exported-symbol drift guard.
- `D12` — Moving `make build` output to `build/` or pruning the 5 legacy `test_*.tex` fixtures.
- **Other items intentionally excluded (cut during review):** trimming the 5 already-gray `\colorlet` calls in `[nocolor]` (`lanepaper/lnpcolors.sty` keeps full-palette conversion intentionally), reordering `babel` before `csquotes`/`biblatex` (optional per `biblatex` manual and warning-free today), adding `main.lof/.lot/.hd` to `Makefile` `clean` (`demo/` emits none and `latexmk -C` already runs), and batching `tests/test_measured_values.py` probes into a module-scoped fixture (separate optional speedup).

## 2. Shared Repository Constraints

Every task must obey the repository's settled rules:

- **C1 (No visual drift — `AGENTS.md` Rule 1):** Preserve margins, fonts, colors, spacing, numbering schemes, and float placement defaults.
- **C2 (Minimal diff — `AGENTS.md` Rule 2):** Make the smallest change needed; keep all 7 `.sty` files in `lanepaper/` and do not reorder unrelated code.
- **C3 (`%% FIX:` rationale — `AGENTS.md` Rule 3, `CONVENTIONS.md` §7):** Annotate every non-obvious fix in `.sty` files with `%% FIX:` and a one-line rationale; preserve existing `%% FIX:` comments that guard live code.
- **C4 (Classic LaTeX2e — `CONVENTIONS.md` §1, §3, §6, §9):** Do not introduce `\ExplSyntaxOn`, `l3keys`, `l3msg`, `xparse`, `\makeatletter`/`\makeatother`, or `\AtBeginDocument` in `lanepaper/*.sty`. Prefix all new internal macros with `\lnp@`. Never omit a leading coefficient before `\lnp@gridunit` when assigning glue (`CONVENTIONS.md:179-184`).
- **C5 (Format floor & package hooks):** Keep `\NeedsTeXFormat{LaTeX2e}[2020/10/01]`. Use only features present in LaTeX2e `2020/10/01`+ (e.g., `\AddToHook`, `\NewCommandCopy`, built-in UTF-8 and `textcomp`).
- **C6 (Shell harness retention — ADR-0002):** Keep `tests/run-tests.sh` and `tests/test-bibliography.sh` present and executable (`+x`); `tests/test_infrastructure.py:70-80` asserts this.
- **C7 (Python & Shell style — `AGENTS.md` §4):** Python follows PEP 8 / Black (line length 88); shell follows Google Bash Style Guide (`set -euo pipefail`, quoted expansions).
- **C8 (Docs & changelog — `AGENTS.md` Rule 5):** Add a concise `CHANGELOG.md` entry under the merge date for each material change (or once for the stacked release), explicitly listing the four narrow edge-case behavior changes from §1 condition 3. Keep `README.md` and `CONVENTIONS.md` aligned where dependencies or status change (explicitly enumerated in T4 and T5).
- **C9 (No stray repo files):** Do not add temporary scratch files or new root-level folders, and do not modify `Makefile` in this stack. (Pre-existing untracked local artifacts observed at `8941681` — `compat-*.aux`, `compat-*.log`, `compat-*.pdf`, `text-symbols.*` — are gitignored/untracked; remove them manually outside git commits if desired.)
- **C10 (One branch/PR per task — `AGENTS.md` §5):** Use conventional commit format `type(scope): short summary` with 72-char wrapped bullets.

## 3. Execution Order & Dependency Graph

```text
Single serial stack (helper extraction first, so T1 and T3 import tests/tex_helpers.py directly):
  T6 (shell isolation + tex_helpers.py)
    ──► T1 (dead/duplicate removal)
    ──► T2 (deduplicate internals)
    ──► T3 (macro hygiene)
    ──► T4 (drop inputenc/textcomp)
    ──► T5 (factual comments, metadata, and stale_re re.IGNORECASE)
    ──► T7 (new invariant & runtime contract tests)
```

### Ordering Notes

- **Why strictly serial:** `T1`, `T3`, `T6`, and `T7` all edit `tests/test_option_contracts.py` (and `T1` and `T6` both edit `tests/test_measured_values.py`), while `T1`–`T5` all edit `lanepaper/lanepaper.sty`. Running `T6` first establishes `tests/tex_helpers.py` and isolated shell runs before any package edit or new test lands; landing `T7` last avoids rebasing its `test_option_contracts.py` / `test_infrastructure.py` edits across `T1`, `T3`, and `T5`.
- **`re.IGNORECASE` lives inside `T5`:** `T5` replaces `% END OF PAPERSTYLE.STY` and adds `re.IGNORECASE` to `stale_re` in the same PR, so there is no cross-PR ordering hazard.
- **Fastest public-readiness subset:** If shipping only the highest-visibility polish first, run `T6 → T3 → T4 → T5` (or omit `T6` if keeping `T3`'s new test on the existing inline `compile_latex`).
- **Local baseline capture before `T1` (`bash`/`zsh`):** Confirm TeX Live 2025 is first on `PATH` (not a secondary TinyTeX binary in `/usr/local/bin/pdflatex`), record the exact binary, and capture `main.pdf` plus every fixture PDF into a fresh directory:
  ```bash
  export PATH="/usr/local/texlive/2025/bin/universal-darwin:$PATH"
  rm -rf /tmp/lanepaper-baseline && mkdir -p /tmp/lanepaper-baseline
  { command -v pdflatex; pdflatex --version | head -n 1; } > /tmp/lanepaper-baseline/toolchain.txt
  cat /tmp/lanepaper-baseline/toolchain.txt
  make clean && make build
  cp main.pdf /tmp/lanepaper-baseline/main.pdf
  rm -f tests/visual/output/*.pdf
  bash tests/run-tests.sh
  cp tests/visual/output/*.pdf /tmp/lanepaper-baseline/
  ```

### Standard Shared Verification Gate

Every task **T1–T7** must pass the three CI gates (`.github/workflows/ci.yml:40-50`): `make lint`, `make build`, and `make test`.

For every task touching `lanepaper/` or `demo/` (**T1–T5**), run `make lint && compare_all_pdfs` in `bash`/`zsh` (rebuilds cleanly via `make clean && make build` so `latexmk` cannot return a stale `main.pdf`, regenerates fixture PDFs via `make test`, checks the same `pdflatex` binary was used, and compares `main.pdf` plus **every** PDF in `/tmp/lanepaper-baseline/`):

```bash
compare_pdf() {
  local before="$1" after="$2" d f ae rc=0
  d="$(mktemp -d)"
  mkdir -p "$d/a" "$d/b"
  pdftoppm -r 150 -png "$before" "$d/a/p" || { rm -rf "$d"; return 1; }
  pdftoppm -r 150 -png "$after"  "$d/b/p" || { rm -rf "$d"; return 1; }
  diff -q <(ls "$d/a") <(ls "$d/b") || rc=1
  for f in "$d"/a/*.png; do
    [ -f "$d/b/${f##*/}" ] || { echo "MISSING ${after##*/} ${f##*/}"; rc=1; continue; }
    ae="$(compare -metric AE "$f" "$d/b/${f##*/}" null: 2>&1 || true)"
    ae="${ae%% *}"
    [ "$ae" = 0 ] || { echo "DIFF ${after##*/} ${f##*/}: AE=$ae"; rc=1; }
  done
  rm -rf "$d"
  return "$rc"
}

compare_all_pdfs() {
  local rc=0 f
  diff -u /tmp/lanepaper-baseline/toolchain.txt <(command -v pdflatex; pdflatex --version | head -n 1) || return 1
  rm -f tests/visual/output/*.pdf
  make clean && make build && make test || return 1
  compare_pdf /tmp/lanepaper-baseline/main.pdf main.pdf || rc=1
  for f in /tmp/lanepaper-baseline/*.pdf; do
    [ "${f##*/}" = "main.pdf" ] && continue
    compare_pdf "$f" "tests/visual/output/${f##*/}" || rc=1
  done
  return "$rc"
}
```

*(Note: ImageMagick 7.1.x prints `0 (0)` on stderr for identical images, so `${ae%% *}` extracts the integer pixel count before comparing to `0`; `rc` accumulates page-count and pixel failures so `rm -rf "$d"` cannot mask a non-zero status when `set -e` is off. Requires `bash` or `zsh` for `<(...)` process substitution.)*

---

## 4. Detailed Task Specifications

> **Line-anchor convention:** All line numbers in this section refer to baseline commit `8941681` and will shift as earlier PRs in the serial stack merge. Locate every edit target by symbol name or quoted content rather than line number. Acceptance criteria and verification checks are anchored by content, not line numbers.

### T1 — Remove inert `\@afterindentfalse` hooks and duplicate/deferred assignments

**Goal:** Remove verified no-op hooks and silently overwritten or unnecessarily deferred assignments while keeping every currently shipped TeX register value unchanged.

**Target files:**
- `lanepaper/lanepaper.sty`
- `lanepaper/lnpdimensions.sty`
- `lanepaper/lnplists.sty`
- `lanepaper/lnpheadings.sty`
- `tests/test_measured_values.py`
- `tests/test_option_contracts.py` (add preamble-override check)

**Exact edits:**

1. **Inert `\@afterindentfalse` / `\lnp@noindent` hooks (13 callsites + 1 helper):**
   - `lanepaper/lanepaper.sty:349-358`: Delete `\newcommand{\lnp@noindent}{\@afterindentfalse}` and the five `\AtEndEnvironment` lines (`quote`, `verbatim`, `figure`, `table`, `quotation`) plus their comments. **Keep** lines 344–347 (`\AtBeginEnvironment{quote/verbatim/figure/table}{\parindent=0pt}`).
   - `lanepaper/lnpdimensions.sty:114` and `136`: Delete `\@afterindentfalse%` inside the end-blocks of `quote` and `quotation`.
   - `lanepaper/lnplists.sty:208-210`: Replace `{\parindent=0pt\@afterindentfalse}` with `{\parindent=0pt}` for `itemize`, `enumerate`, and `description`. **Keep** `\parindent=0pt` intact (do not change `listparindent` behavior; see `D06`).
   - `lanepaper/lnplists.sty:212-215`: Delete the three `\AtEndEnvironment` lines (`itemize`, `enumerate`, `description`) and their comment.
   - *Rationale verified at `8941681`:* `\@afterindentfalse` is a local `\let` inside the environment's group and has no effect outside `\@afterheading`; `\pdfsavepos` confirmed paragraphs after a blank line following `quote`/`figure`/`itemize` — and after `figure` even without a blank line — all start at `6785433 sp` (indented), identical to normal paragraphs (vs. `5920358 sp` flush left).

2. **Duplicate `\@secpenalty`:**
   - `lanepaper/lanepaper.sty:315-316`: Delete `\@secpenalty=-1000` and its comment; keep the single canonical copy in `lanepaper/lnpheadings.sty:193-194`.

3. **Duplicate `\titlespacing*{\section}`:**
   - `lanepaper/lnpheadings.sty:102-105`: Delete the `\titlespacing*{\section}` block. Line 206 calls `\moderatesections` (lines 69–74), which executes the character-for-character identical `\titlespacing*{\section}{0pt}{1.5\lnp@gridunit plus 0.25\lnp@gridunit minus 0.25\lnp@gridunit}{1\lnp@gridunit plus 0.125\lnp@gridunit minus 0pt}`.

4. **Duplicate display-math skips:**
   - `lanepaper/lanepaper.sty:996-999`: Delete `\abovedisplayskip`, `\belowdisplayskip`, `\abovedisplayshortskip`, and `\belowdisplayshortskip`. Keep the rationale comment (lines 990–995) alongside the surviving `\g@addto@macro\normalsize` block at lines 1060–1065 (or add a `%% FIX:` noting lines 996–999 were unconditionally overwritten when `\normalsize` runs at `\begin{document}`).

5. **Deferred `\jot` addition:**
   - `lanepaper/lanepaper.sty:1005`: Change `\jot=0.5\lnp@gridunit` to `\jot=0.75\lnp@gridunit` (update lines 1002–1005 comment with `%% FIX:` noting it preserves `9.9pt` directly without mutating a user's preamble `\setlength{\jot}`).
   - `lanepaper/lanepaper.sty:1014-1018`: Delete `\AddToHook{begindocument}{\addtolength{\jot}{0.25\lnp@gridunit}}` and its comment.
   - `tests/test_measured_values.py:77`: Update comment to `# 0.75 * 13.2pt (9.9pt) set directly at package load.`
   - *Rounding check:* `0.5 * 865075 + 0.25 * 865075 = 648805 sp` vs. `0.75 * 865075 = 648806 sp` (`1 sp ≈ 1.5e-5 pt`), well within `test_measured_jot_is_9pt9`'s `0.01pt` tolerance and invisible on rasterized pages.

6. **Misplaced `begindocument` hyphenation hook:**
   - `lanepaper/lanepaper.sty:788-799`: Delete the `\AddToHook{begindocument}` block setting `\hyphenpenalty=1000` (duplicates line 1106) and `\exhyphenpenalty=2000` (wrongly commented as footnote-scoped and "Maximum 2 consecutive hyphens").
   - `lanepaper/lanepaper.sty:1107`: Change `\exhyphenpenalty=1000` to `\exhyphenpenalty=2000` with a `%% FIX:` comment stating `2000` is the value previously enforced at `begindocument` (kept to preserve rendering; whether to switch to `1000` is deferred).
   - *Note:* If a document (or a later package) explicitly sets `\hyphenpenalty`, `\exhyphenpenalty`, or `\jot` *after* `\usepackage{lanepaper}`, that override now takes effect instead of being silently clobbered at `\begin{document}`.

7. **Inline bibliography detection log noise:**
   - `lanepaper/lanepaper.sty:124-142`: Delete the `\@ifpackageloaded{biblatex}` / `natbib` `\PackageInfo` block (it logs `No bibliography package loaded` whenever `biblatex` is loaded after `lanepaper`, including `demo/preamble.tex:32,55`). Keep a one-line comment pointing to `docs/adr/0003-configure-if-loaded-dependency-policy.md`.

8. **Regression test (in `tests/test_option_contracts.py`, using `tests/tex_helpers.py`):**
   - Add a test confirming that setting `\hyphenpenalty=400`, `\exhyphenpenalty=500`, and `\setlength{\jot}{4pt}` in the preamble after `\usepackage{lanepaper}` yields `400`, `500`, and `4.0pt` inside `\begin{document}`, while default values without overrides yield `1000`, `2000`, and `9.9pt`.

**Acceptance criteria:**
- [ ] `T1-AC1:` Zero occurrences of `\lnp@noindent` remain anywhere in tracked files, and zero occurrences of `\@afterindentfalse` remain in non-comment lines of `lanepaper/*.sty` (the historical `indentfirst` comment in `lanepaper/lnpdimensions.sty` is kept).
- [ ] `T1-AC2:` Each of `\@secpenalty`, `\hyphenpenalty` (outside `\nohyphpar`/`\techpar`), `\exhyphenpenalty` (outside `\nohyphpar`), `\jot`, and the four display-skip registers appears in exactly one default assignment site across `lanepaper/*.sty`.
- [ ] `T1-AC3:` Zero `\AddToHook{begindocument}` calls remain in `lanepaper/*.sty` (only `package/longtable/after` and `package/hyperref/after` remain).
- [ ] `T1-AC4:` With no preamble overrides, `\hyphenpenalty` measures `1000`, `\exhyphenpenalty` measures `2000`, `\jot` measures `9.9pt` (within `0.01pt`), and `\abovedisplayskip` measures `19.8pt plus 3.3pt minus 3.3pt` inside `\begin{document}`.
- [ ] `T1-AC5:` Setting `\hyphenpenalty=400`, `\exhyphenpenalty=500`, and `\setlength{\jot}{4pt}` after `\usepackage{lanepaper}` preserves `400`, `500`, and `4.0pt` inside `\begin{document}`.
- [ ] `T1-AC6:` `lanepaper/lanepaper.sty` does not emit `No bibliography package loaded`, `biblatex detected`, or `natbib detected`.
- [ ] `T1-AC7:` `make lint && compare_all_pdfs` exits `0` (`AE=0` on every page of `main.pdf` and every baseline fixture PDF).

**Verification:**
| Case / evidence path | Criteria | Expected result |
|---|---|---|
| `grep -rn 'lnp@noindent' lanepaper/ demo/ tests/` | T1-AC1 | Exit `1` (0 matches). |
| `grep -rn '^[^%]*afterindentfalse' lanepaper/` | T1-AC1 | Exit `1` (0 matches). |
| `git grep -nE -e '^[^%]*\\@secpenalty' -e '^[^%]*\\hyphenpenalty' -e '^[^%]*\\exhyphenpenalty' -e '^[^%]*\\jot' -e '^[^%]*\\abovedisplay(short)?skip' -e '^[^%]*\\belowdisplay(short)?skip' -e '^[^%]*AddToHook\{begindocument\}' -- lanepaper/` | T1-AC2, T1-AC3 | One default site each; 0 `begindocument` hooks (only `\nohyphpar`/`\techpar` local overrides remain). |
| `python3 -m pytest -q tests/test_measured_values.py tests/test_option_contracts.py` | T1-AC4, T1-AC5 | Exit `0`; new preamble-override test passes; defaults are `1000`, `2000`, and `9.9pt`; overrides stay `400`, `500`, and `4.0pt`. |
| `grep -rnF -e 'bibliography package loaded' -e 'biblatex detected' -e 'natbib detected' lanepaper/` | T1-AC6 | Exit `1` (0 matches). |
| `make lint && compare_all_pdfs` | T1-AC7 | Exit `0`; zero `DIFF` or `MISSING` lines across `main.pdf` and all baseline fixture PDFs. |

---

### T2 — Deduplicate internal TeX blocks

**Goal:** Eliminate verbatim internal duplication across footnotes, title-page commands, block quotes, and list configurations without altering any public macro signature or rendered output.

**Target files:**
- `lanepaper/lanepaper.sty`
- `lanepaper/lnpdimensions.sty`
- `lanepaper/lnplists.sty`

**Exact edits:**

1. **Main footnote helper (`lanepaper/lanepaper.sty`):**
   - Define `\lnp@setmainfootnotes` in Section VIII (replacing lines 724–773 inline body, then invoking `\lnp@setmainfootnotes` immediately after definition):
     ```latex
     %% FIX: Single owner for main-document footnote layout, shared with \titlefootnotereset.
     \newcommand{\lnp@setmainfootnotes}{%
       \renewcommand{\@makefntext}[1]{%
         \setlength{\parindent}{11.5pt}%
         \noindent
         \makebox[11.5pt][l]{%
           \fontsize{6}{7}\selectfont
           \@thefnmark
         }%
         \fontsize{8.5}{10}\selectfont
         \spaceskip=0.35em plus 0.175em minus 0.14em
         ##1%
       }%
       \setlength{\skip\footins}{2\lnp@gridunit}%
       \addtolength{\skip\footins}{0pt plus 2pt minus 1pt}%
       \setlength{\footnotesep}{0.25\lnp@gridunit}%
       \renewcommand{\footnoterule}{%
         \vspace*{-3pt}%
         \textcolor{lnp@textblack}{\hrule width 0.33\textwidth height 0.4pt}%
         \vspace*{\lnp@gridunit}%
       }%
       \renewcommand{\thefootnote}{\oldstylenums{\arabic{footnote}}}%
     }
     \lnp@setmainfootnotes
     ```
     *(Preserve the key `%% FIX:` explanations about the `11.5pt` box, `12pt` scaled footnote leading, and inert `3.3pt` `\footnotesep` right above or inside `\lnp@setmainfootnotes`.)*
     *(Placement note: defining `\lnp@setmainfootnotes` after `\titlefootnotereset` is valid in TeX because `\titlefootnotereset` is only expanded when called in a document; moving `\lnp@setmainfootnotes` to Section VIII right beside `\RequirePackage{footmisc}` keeps locality tight and avoids reordering Section VII vs. VIII.)*
   - Replace `\titlefootnotereset` body (lines 651–679) with:
     ```latex
     \newcommand{\titlefootnotereset}{%
       \setcounter{footnote}{0}%
       \lnp@setmainfootnotes
     }
     ```
   - Simplify `\titlefootnotesetup` (baseline lines 619–645) by removing the redundant `\renewcommand{\@makefntext}[1]{...}` block (baseline lines 627–638); retain `\setcounter{footnote}{0}`, `\renewcommand{\thefootnote}{\fnsymbol{footnote}}`, `\skip\footins`, `\footnotesep`, and the gray `2in` `\footnoterule` (adding trailing `%` where missing on `\addtolength`, `\setlength`, and the closing `}` of `\footnoterule`). *(Note: if a document redefined `\@makefntext` before calling `\titlefootnotesetup`, title-page notes now use that `\@makefntext` until `\titlefootnotereset` runs; see §1 condition 3.)*
   - *Note:* `tests/test_option_contracts.py:555` searches `lanepaper.sty` for `\\makebox\[([0-9.]+)pt\]`; the single `\makebox[11.5pt][l]` satisfies it (`assert boxes`).

2. **Title-page commands (`lanepaper/lanepaper.sty:536-561`, `600-615`):**
   - Replace `\articletitlefootnote` (lines 545–549) with:
     ```latex
     \newcommand{\articletitlefootnote}[2]{\articletitle{#1\footnote{#2}}}
     ```
   - Replace `\articletitlecompactfootnote` (lines 558–561) with:
     ```latex
     \newcommand{\articletitlecompactfootnote}[2]{\articletitlecompact{#1\footnote{#2}}}
     ```
   - Replace `\articlekeywords` and `\articlejel` (lines 600–615) with one private helper plus two callers:
     ```latex
     \newcommand{\lnp@titlemeta}[3]{%
       \vspace{#1}%
       \begin{minipage}{\titlepagewidth}%
         \setlength{\baselineskip}{1.3\baselineskip}%
         {\small\color{lnp@subsubcolor}\lnp@titlesc{#2}\kern0.5em\color{lnp@textblack} #3\par}%
       \end{minipage}\par%
     }
     \newcommand{\articlekeywords}[1]{\lnp@titlemeta{\titlespaceminor}{Keywords:}{#1}}
     \newcommand{\articlejel}[1]{\lnp@titlemeta{0.5\titlespaceminor}{JEL Classification:}{#1}}
     ```

3. **Block quotations (`lanepaper/lnpdimensions.sty:97-137`):**
   - Factor shared body into `\lnp@beginquote` and `\lnp@endquote` (assuming T1 already removed `\@afterindentfalse`):
     ```latex
     \newcommand{\lnp@beginquote}[1]{%
       \vspace{\lnp@gridunit}%
       \list{}{%
         \setlength{\leftmargin}{2\lnp@gridunit}%
         \setlength{\rightmargin}{2\lnp@gridunit}%
         \setlength{\topsep}{0pt}%
         \setlength{\partopsep}{0pt}%
         \setlength{\parsep}{0.5\lnp@gridunit}%
         \setlength{\itemsep}{0pt}%
         \setlength{\listparindent}{#1}%
         \fontsize{10.5}{13.2}\selectfont%
         \color{lnp@quotegray}%
       }%
       \item\relax
     }
     \newcommand{\lnp@endquote}{%
       \endlist
       \vspace{\lnp@gridunit}%
     }
     \renewenvironment{quote}{\lnp@beginquote{\parindent}}{\lnp@endquote}
     \renewenvironment{quotation}{\lnp@beginquote{\lnp@gridunit}}{\lnp@endquote}
     ```
     *(Keep `\parindent` for `quote` and `\lnp@gridunit` for `quotation` unchanged so rendering matches; see `D06`.)*

4. **List configurations (`lanepaper/lnplists.sty:94-189`):**
   - Factor repeated `enumitem` keys while preserving exact scope. **Important:** in `enumitem`, unstarred `\setlist[name,level]` *replaces* earlier keys for the same `(name,level)` (and unstarred `\setlist[description]` replaces `\setlist[itemize,enumerate,description]`), so the 7 per-list calls below **must use `\setlist*`** to append rather than wipe the shared keys. Keep `description` scoped to all nesting levels (not level 1 only):
     ```latex
     \setlist[itemize,enumerate,description]{%
       labelindent=0pt,
       labelsep=\lnp@listlabelsep,
       itemsep=\lnp@listquarterquantum,
       parsep=0pt,
       partopsep=0pt
     }
     \setlist[itemize,enumerate,1]{%
       align=left,
       leftmargin=\lnp@listhangindent,
       topsep=\lnp@listhalfquantum,
       itemindent=0pt,
       listparindent=\parindent,
       before={\vspace{-\parskip}},
       after={\vspace{-\parskip}}
     }
     \setlist[itemize,enumerate,2,3]{%
       leftmargin=\lnp@listnestedindent,
       topsep=\lnp@listquarterquantum
     }
     \setlist*[itemize,1]{label=\lnp@bulletmark}
     \setlist*[itemize,2]{label=\lnp@refineddash}
     \setlist*[itemize,3]{label=\lnp@refinedbullet}
     \setlist*[enumerate,1]{label=\oldstylenums{\arabic*.},widest=99}
     \setlist*[enumerate,2]{label=\alph*)}
     \setlist*[enumerate,3]{label=\roman*.}
     \setlist*[description]{%
       font=\normalfont\scshape\color{lnp@paragraphcolor},
       leftmargin=\lnp@listhangindent,
       topsep=\lnp@listhalfquantum,
       before={\vspace{-\parskip}},
       after={\vspace{-\parskip}}
     }
     ```
     *(Verified at `8941681` with `pdflatex` TL2025: `\setlist*` matches every baseline list metric across `itemize` 1–4, `enumerate` 1–4, and `description` 1–2.)*
   - Leave `inlineitem` (lines 192–200) and the 5 `\lnp@list*` lengths (lines 56–67) untouched.

**Acceptance criteria:**
- [ ] `T2-AC1:` `\@makefntext` is defined exactly once across `lanepaper/*.sty`, and `\\makebox\[11\.5pt\]` appears exactly once in `lanepaper/lanepaper.sty`.
- [ ] `T2-AC2:` Calling `\titlefootnotesetup`, typesetting a footnote, and calling `\titlefootnotereset` restores `\thefootnote` to `\oldstylenums{\arabic{footnote}}`, `\skip\footins` to `26.4pt plus 2.0pt minus 1.0pt`, `\footnotesep` to `3.3pt`, resets the `footnote` counter to `0`, and restores the `lnp@textblack` `0.33\textwidth` rule.
- [ ] `T2-AC3:` `\articletitlefootnote` delegates to `\articletitle`, `\articletitlecompactfootnote` delegates to `\articletitlecompact`, and `\articlekeywords` and `\articlejel` share `\lnp@titlemeta`.
- [ ] `T2-AC4:` `quote` and `quotation` share `\lnp@beginquote` and `\lnp@endquote`, with `quote` still measuring `listparindent=0.0pt` (via `\AtBeginEnvironment`) and `quotation` measuring `13.2pt`.
- [ ] `T2-AC5:` `lanepaper/lnplists.sty` defines `labelindent=0pt`, `labelsep=\lnp@listlabelsep`, and `parsep=0pt` once via shared `\setlist[itemize,enumerate,description]`, uses `\setlist*` for all 7 per-list extensions, preserves baseline metrics for `itemize` 1–4, `enumerate` 1–4, and `description` 1–2, and leaves `inlineitem` unchanged.
- [ ] `T2-AC6:` All new helpers use the `\lnp@` prefix and are not added to `ROBUSTNESS` blocks.
- [ ] `T2-AC7:` `make lint && compare_all_pdfs` exits `0` (`AE=0` on every page of `main.pdf` and every baseline fixture PDF).

**Verification:**
| Case / evidence path | Criteria | Expected result |
|---|---|---|
| `grep -rnF -e '@makefntext' -e '\makebox[' lanepaper/` | T2-AC1 | One non-comment `\@makefntext` definition and one `\makebox[11.5pt][l]`. |
| Compile scratch probe invoking `\titlefootnotesetup` → `\footnote{a}` → `\titlefootnotereset` and printing `\the\value{footnote}`, `\the\skip\footins`, `\the\footnotesep`, `\meaning\thefootnote` | T2-AC2 | Counter `0`, `26.4pt plus 2.0pt minus 1.0pt`, `3.3pt`, `\oldstylenums{\arabic{footnote}}`. |
| Inspect `lanepaper/lanepaper.sty` title block and `lanepaper/lnpdimensions.sty` quote block; probe `\the\listparindent` in `quote` and `quotation` | T2-AC3, T2-AC4, T2-AC6 | Single-line delegators; `quote` `0.0pt`, `quotation` `13.2pt`; only `\lnp@` helpers added. |
| `grep -nF -e 'labelindent' -e 'parsep' -e '\setlist*' lanepaper/lnplists.sty` + probe list metrics across `itemize` 1–4, `enumerate` 1–4, and `description` 1–2 | T2-AC5 | `labelindent` and `parsep` appear once each; 7 `\setlist*` calls; all metrics match baseline (`leftmargin=26.4pt` / `topsep=6.6pt` at level 1 and nested `description`, `13.2pt` at levels 2–3). |
| `make lint && compare_all_pdfs` | T2-AC7 | Exit `0`; zero `DIFF` or `MISSING` lines across `main.pdf` and all baseline fixture PDFs. |

---

### T3 — Fix unambiguous macro-hygiene bugs

**Goal:** Fix three direct LaTeX2e / `CONVENTIONS.md` hygiene bugs without altering the repo's overall `\robustify` convention or touching `\displayparagraph`/`\safeparagraph` (owned by `D09`).

**Target files:**
- `lanepaper/lanepaper.sty`
- `lanepaper/lnpfonts.sty`
- `lanepaper/lnpheadings.sty`
- `tests/test_option_contracts.py`

**Exact edits:**

1. **Stop `\robustify`-ing `\arraystretch`, numeric constants, and private `\lnp@titlesc`:**
   - `lanepaper/lanepaper.sty:1445`: Delete `\ifdefmacro{\arraystretch}{\robustify{\arraystretch}}{}` and add a `%% FIX:` comment (matching lines 1440–1442 for `\thefootnote`) noting `\arraystretch` must stay expandable in `\protected@edef` and key-value/table helpers.
   - `lanepaper/lanepaper.sty:1419`: Delete `\ifdefmacro{\lnp@titlesc}{\robustify{\lnp@titlesc}}{}` (`\lnp@titlesc` is private and used only in front-matter blocks, not moving arguments).
   - `lanepaper/lnpfonts.sty:65-74`: Delete the `ROBUSTNESS (#55)` block wrapping `\monospacescale` and `\mathscale` (numeric constants), adding a brief `%% FIX:` comment explaining why numeric factor macros stay un-protected.
   - `lanepaper/lnpfonts.sty:25`: Delete `\RequirePackage{etoolbox} % for \robustify (#55)` (no remaining `etoolbox` usage in `lnpfonts.sty`; `lanepaper.sty:168` still loads it).

2. **Rename leaked `\oldfootnote` and use `\NewCommandCopy` (`lanepaper/lanepaper.sty:776-786`):**
   - Replace `\let\oldfootnote\footnote` with `\NewCommandCopy{\lnp@oldfootnote}{\footnote}` (with a `%% FIX:` comment citing `CONVENTIONS.md` §3 for the `\lnp@` prefix; `\let` works today after `footmisc` alone, while `\NewCommandCopy` from LaTeX2e `2020/10/01` also preserves robust/optional-argument definitions if another package redefines `\footnote` first).
   - Replace `\oldfootnote` with `\lnp@oldfootnote` in both branches of `\renewcommand{\footnote}[2][]`.

3. **Fix spurious space in `\paragraphsc` (`lanepaper/lnpheadings.sty`):**
   - At `\newcommand{\paragraphsc}{` (baseline line 154): add a trailing `%` (`\newcommand{\paragraphsc}{%`). *(Verified at `8941681`: this alone cuts `\settowidth{\lnptestw}{\paragraphsc}` from `3.59302pt` to `0.0pt`; the spaces after `{0.75em}` on baseline line 167 are consumed by `titlesec`'s optional-argument lookahead and are left untouched. `\displayparagraph` is left entirely to `D09`.)*

4. **Regression tests (in `tests/test_option_contracts.py`, using `tests/tex_helpers.py`):**
   - Assert `\protected@edef\lnptest@as{\arraystretch}` expands to `macro:->1.2` (not `\arraystretch`).
   - Assert `\oldfootnote` is absent (`probe_names(["oldfootnote"])` is `{"oldfootnote": False}`).
   - Assert `\footnote{Body}` and `\footnote[3]{Custom}` compile cleanly both when `hyperref` is loaded before `lanepaper` and when `hyperref` is loaded after `lanepaper` (and without `hyperref`).
   - Assert `\newlength{\lnptestw}\settowidth{\lnptestw}{\paragraphsc}` measures `0.0pt` (no stray space emitted).

**Acceptance criteria:**
- [ ] `T3-AC1:` Inside `\begin{document}`, `\protected@edef\foo{\arraystretch}` produces `macro:->1.2` (and `\monospacescale`/`\mathscale` are likewise not `\protected`).
- [ ] `T3-AC2:` Zero occurrences of `\oldfootnote` remain in `lanepaper/`; `\lnp@oldfootnote` is created via `\NewCommandCopy`, and `\ifcsname oldfootnote\endcsname` is false in document code.
- [ ] `T3-AC3:` `\footnote{...}` and `\footnote[3]{...}` compile with exit `0` and zero `!` errors without `hyperref`, with `hyperref` before `lanepaper`, and with `hyperref` after `lanepaper`.
- [ ] `T3-AC4:` `\lnp@titlesc` is not in the `ROBUSTNESS` block, and `lanepaper/lnpfonts.sty` does not load `etoolbox`.
- [ ] `T3-AC5:` `\newcommand{\paragraphsc}` ends its opening brace line with `%` and `\settowidth` of `\paragraphsc` equals `0.0pt`; `\displayparagraph` is unchanged.
- [ ] `T3-AC6:` `make lint && compare_all_pdfs` exits `0` (`AE=0` on every page of `main.pdf` and every baseline fixture PDF).

**Verification:**
| Case / evidence path | Criteria | Expected result |
|---|---|---|
| `python3 -m pytest -q tests/test_option_contracts.py` (new regression tests) | T3-AC1, T3-AC2, T3-AC3, T3-AC5 | Exit `0`; `\arraystretch` expands to `1.2`, `oldfootnote` absent, `\footnote` + `\footnote[3]` pass in all 3 `hyperref` orders, `\paragraphsc` width is `0.0pt`. |
| `grep -rnF -e 'oldfootnote' -e '\robustify{\arraystretch}' -e '\robustify{\lnp@titlesc}' -e '\robustify{\monospacescale}' -e '\robustify{\mathscale}' lanepaper/` | T3-AC1, T3-AC2, T3-AC4 | Only `\lnp@oldfootnote` (3 lines) matches; zero of the 4 `\robustify` lines remain. |
| `grep -n 'etoolbox' lanepaper/lnpfonts.sty` and `grep -nF '\newcommand{\paragraphsc}' lanepaper/lnpheadings.sty` and `git diff lanepaper/lnpheadings.sty` | T3-AC4, T3-AC5 | Exit `1` on `etoolbox`; `\newcommand{\paragraphsc}{%` present; diff touches only `\newcommand{\paragraphsc}{` (not `\displayparagraph`). |
| `make lint && compare_all_pdfs` | T3-AC6 | Exit `0`; zero `DIFF` or `MISSING` lines across `main.pdf` and all baseline fixture PDFs. |

---

### T4 — Drop obsolete `inputenc` and `textcomp` loads

**Goal:** Remove `inputenc` and `textcomp` (both built into the LaTeX2e kernel before the declared `2020/10/01` floor), eliminating the spurious `Package biblatex Warning: Load 'inputenc' before biblatex.` warning when a document loads `biblatex` before `lanepaper`.

**Target files (complete list recounted at `8941681` via `git ls-files` grep over active non-changelog, non-ADR files — 9 `inputenc` matches, 3 `textcomp` matches):**
- `lanepaper/lnpfonts.sty` (lines 30, 51)
- `lanepaper/lanepaper.sty` (lines 69, 79)
- `tests/fixtures/biblatex-manual-contract.tex` (lines 2–4)
- `CONVENTIONS.md` (lines 38, 109)
- `README.md` (lines 144, 172–173)

**Exact edits:**
1. `lanepaper/lnpfonts.sty:30`: Delete `\RequirePackage[utf8]{inputenc}` and line 51 `\RequirePackage{textcomp}` (plus lines 47–50, leaving a one-line `%% FIX:` noting UTF-8 input and TS1 symbols are provided by the LaTeX2e kernel since `2018-04-01` and `2020-02-02`, below the `2020/10/01` floor).
2. `tests/fixtures/biblatex-manual-contract.tex:2-4`: Delete the `%% FIX:` comment and `\usepackage[utf8]{inputenc}` workaround so the fixture tests loading `biblatex` directly before `lanepaper` with no manual `inputenc` load.
3. `lanepaper/lanepaper.sty:69` and `79`: Remove `utf8 inputenc, ` from the engine-guard comment and `\PackageError` help text (keeping `T1 fontenc, newpxmath, mathalfa, zi4` and `Type1 tgpagella`).
4. `CONVENTIONS.md:38`: Remove `` `utf8` `inputenc`, ``.
5. `CONVENTIONS.md:109`: Remove `inputenc, ` and `textcomp, ` from the `lnpfonts.sty` row (also remove nothing else; note `etoolbox` is already not listed in that row).
6. `README.md:144`: Remove `` `inputenc`, ``.
7. `README.md:172-173`: Remove `inputenc` and `textcomp` from the "Loaded by `lanepaper`" package block (keep alphabetical order and line wrapping tidy).

*(Leave historical entries in `CHANGELOG.md` and accepted `docs/adr/*.md` untouched.)*

**Acceptance criteria:**
- [ ] `T4-AC1:` Zero occurrences of `inputenc` or `textcomp` remain in tracked files outside `CHANGELOG.md` and `docs/adr/`.
- [ ] `T4-AC2:` `tests/fixtures/biblatex-manual-contract.tex` loads `biblatex` before `lanepaper` without `\usepackage[utf8]{inputenc}`, and `pdflatex` emits no `Load 'inputenc' before biblatex` or `Package biblatex Warning` (verified by `bash tests/test-bibliography.sh tests/fixtures/biblatex-manual-contract.tex` exiting `0`).
- [ ] `T4-AC3:` Standard TS1/kernel symbols (`\textcopyright`, `\textregistered`, `\textdegree`, `\textendash`, `\textemdash`, `\textbullet`) still compile with exit `0` and zero `!` errors under `\usepackage{lanepaper}`.
- [ ] `T4-AC4:` `make lint && compare_all_pdfs` exits `0` (`AE=0` on every page of `main.pdf` and every baseline fixture PDF).

**Verification:**
| Case / evidence path | Criteria | Expected result |
|---|---|---|
| `git grep -nw -e 'inputenc' -e 'textcomp' -- ':!CHANGELOG.md' ':!docs/adr/*'` | T4-AC1 | Exit `1` (0 matches). |
| `bash tests/test-bibliography.sh tests/fixtures/biblatex-manual-contract.tex` | T4-AC2 | Exit `0`; prints `Manual biblatex contract is warning-free`. |
| Compile scratch probe with `\usepackage{lanepaper}` rendering `\textcopyright`, `\textregistered`, `\textdegree`, `\textendash`, `\textemdash`, `\textbullet` | T4-AC3 | Exit `0`; zero `!` lines or missing-character warnings. |
| `make lint && compare_all_pdfs` | T4-AC4 | Exit `0`; zero `DIFF` or `MISSING` lines across `main.pdf` and all baseline fixture PDFs. |

---

### T5 — Fix factually wrong comments, stale metadata/doc drift, and case-insensitive retired-name guard

**Goal:** Correct verified factual misstatements in comments, stale version/file/flag counts, minor `demo/main.tex` inline-math delimiter drift, and make `stale_re` case-insensitive in the same PR that removes `% END OF PAPERSTYLE.STY` — without rewriting `API_REFERENCE.md`, changing package load order, or stripping live `%% FIX:` notes.

**Target files:**
- `lanepaper/lanepaper.sty`
- `lanepaper/lnpfonts.sty`
- `build.lua`
- `CONVENTIONS.md`
- `README.md`
- `demo/preamble.tex`
- `demo/main.tex`
- `tests/test_infrastructure.py`

**Exact edits:**
1. `lanepaper/lanepaper.sty`:
   - Baseline lines 382 & 813: Prefix `VI. ` to `PROFESSIONAL CAPTION AND FLOAT SYSTEM` and renumber `VIII. MODULAR SCALE TYPOGRAPHY SYSTEM` from `VIII.` to `IX.` (eliminating duplicate section `VIII.`).
   - Baseline lines 391–392: Replace `10pt from 11pt base` and `hanging indents` with `normalsize (10.95pt) for table and figure captions` and `plain format (no hanging indent)`.
   - Baseline lines 1039–1041: Replace `FRACTION RULE WEIGHT` / `Match fraction rule to Pagella's weight` with `FRAME BOX RULE WEIGHT` / `Default border thickness for \fbox and \framebox (does not affect math fraction rules)`.
   - Baseline lines 1234–1235: Replace `% Tight paragraph for difficult text` with `% Slightly relaxed paragraph breaking for difficult text (looser than package default tolerance=800, emergencystretch=1em)`.
   - Baseline lines 1397 & 1408: Change `% END OF PAPERSTYLE.STY` to `% END OF LANEPAPER.STY`, and remove the stale hardcoded `% Version: 1.3 (2025-07-02)` line (authoritative version lives in `\ProvidesPackage`, managed by `l3build tag`).
2. `lanepaper/lnpfonts.sty` (baseline lines 60–61, above `\monospacescale`/`\mathscale`): Replace `% These can be customized before loading lanepaper` with `% Informational constants (not read by zi4 or newpxmath above; retained for v3 compatibility)`.
3. `build.lua` (baseline line 16, `sourcefiles` comment): Change `11 plain, hand-written .sty files` to `plain, hand-written .sty files` (removes the stale hardcoded count so it cannot drift if `D01` changes the file count later).
4. `CONVENTIONS.md` (baseline lines 27–28, §1 options paragraph): Delete the stale parenthetical `(The file holds 7 \`\newif\` in total; the other 5 are internal state, not options.)` (only 2 `\newif` declarations exist).
5. `README.md` (baseline line 13, Status and scope): Change `The current work is the v3 development line.` to `The current release is v3.0.0.` (keep the paragraph noting CTAN is still pending).
6. `demo/preamble.tex` (baseline lines 9 and 14, header): Change `% Version: 3.0.0-dev` to `% Version: 3.0.0`, and `%   \input{demo/preamble.tex}` to `%   \input{preamble.tex}` (matching `demo/main.tex`).
7. `demo/main.tex` (baseline line 200): Change `\(H\), rhythm \(R\), and distraction \(D\).` to `$H$, rhythm $R$, and distraction $D$.` (matching `CONTRIBUTING.md` §5; ChkTeX `-n46` is suppressed).
8. `tests/test_infrastructure.py` (baseline lines 98–100, inside `test_active_build_inputs_do_not_use_removed_package_names`): Pass `re.IGNORECASE` to `re.compile("|".join([...]), re.IGNORECASE)` so uppercase legacy names like `PAPERSTYLE.STY` are caught going forward.

*(Leave `tests/fixtures/robustness-test.tex` baseline line 6 for `T7`, and leave `babel`/`csquotes`/`biblatex` load order unchanged in `demo/preamble.tex`, `README.md`, and `CONTRIBUTING.md`.)*

**Acceptance criteria:**
- [ ] `T5-AC1:` `lanepaper/lanepaper.sty` contains zero occurrences of `PAPERSTYLE` (case-insensitive), strictly increasing section numbers `I.` through `XII.` with no duplicate `VIII.`, no `Version: 1.3`, no `fraction rule` claim on `\fboxrule`, no `hanging indents` claim on `format=plain`, and no claim that `\tightpar` is tighter than default `tolerance=800`.
- [ ] `T5-AC2:` The comment above `\monospacescale` and `\mathscale` in `lanepaper/lnpfonts.sty` does not claim they can be customized before loading `lanepaper`.
- [ ] `T5-AC3:` The `sourcefiles` comment in `build.lua` does not contain `11 plain`, `CONVENTIONS.md` §1 does not contain `7 \newif`, `README.md` says `v3.0.0` instead of `v3 development line`, and `demo/preamble.tex`'s header reads `Version: 3.0.0` and `\input{preamble.tex}`.
- [ ] `T5-AC4:` `demo/*.tex` contains zero `\(` or `\)` inline math delimiters.
- [ ] `T5-AC5:` `stale_re` in `tests/test_infrastructure.py` is compiled with `re.IGNORECASE` and `test_active_build_inputs_do_not_use_removed_package_names` passes on the clean tree (and fails if `% END OF PAPERSTYLE.STY` is reintroduced).
- [ ] `T5-AC6:` `make lint && compare_all_pdfs` exits `0` (`AE=0` on every page of `main.pdf` and every baseline fixture PDF).

**Verification:**
| Case / evidence path | Criteria | Expected result |
|---|---|---|
| `git grep -niE -e 'PAPERSTYLE\.STY' -e 'Version:[[:space:]]*1\.3' -e 'fraction rule' -e '3\.0\.0-dev' -e 'development line' -e '7.*\\newif' -e '11 plain' -- ':!CHANGELOG.md' ':!docs/adr/*'` | T5-AC1, T5-AC3 | Exit `1` (0 matches). |
| `grep -nE '^% [IVX]+\.' lanepaper/lanepaper.sty` | T5-AC1 | Strictly increasing `I.` through `XII.` with no duplicate `VIII.`. |
| Inspect caption/fboxrule/`\tightpar` comments in `lanepaper/lanepaper.sty`, the scaling-factors comment in `lanepaper/lnpfonts.sty`, and the `USAGE` block in `demo/preamble.tex` | T5-AC1, T5-AC2, T5-AC3 | Each matches the target wording above. |
| `git grep -nF -e '\(' -e '\)' -- 'demo/*.tex'` | T5-AC4 | Exit `1` (0 matches). |
| `grep -nF 're.IGNORECASE' tests/test_infrastructure.py` + `python3 -m pytest -q tests/test_infrastructure.py -k removed_package_names` | T5-AC5 | `re.IGNORECASE` present on `stale_re`; pytest exits `0`. |
| `make lint && compare_all_pdfs` | T5-AC6 | Exit `0`; zero `DIFF` or `MISSING` lines across `main.pdf` and all baseline fixture PDFs. |

---

### T6 — Isolate shell test runs in `mktemp -d` and extract `tests/tex_helpers.py`

**Goal:** Stop `tests/run-tests.sh` and `tests/test-bibliography.sh` from writing auxiliary files into the repository root, fix bash hygiene issues, eliminate duplicated Python compile helpers into one plain module (`tests/tex_helpers.py`), and remove dead `ACTIVE_SCAN_ROOTS` — while keeping ADR-0002's two-harness architecture intact.

**Target files:**
- `tests/run-tests.sh`
- `tests/test-bibliography.sh`
- `tests/tex_helpers.py` (new)
- `tests/test_option_contracts.py`
- `tests/test_measured_values.py`
- `tests/test_engine_guard.py`
- `tests/test_infrastructure.py`

**Exact edits:**

1. **`tests/run-tests.sh`:**
   - Create one parent temp directory in `main()` via `WORK_DIR="$(mktemp -d)"` with `trap 'rm -rf "$WORK_DIR"' EXIT`.
   - Before `cd`-ing into a per-fixture subdirectory `run_dir="$(mktemp -d "$WORK_DIR/run.XXXXXX")"`, resolve `tex_file` to an absolute path: `abs_tex="$(cd "$(dirname "$tex_file")" && pwd)/$(basename "$tex_file")"`.
   - Export absolute `TEXINPUTS="$PROJECT_ROOT:$PROJECT_ROOT/lanepaper:$PROJECT_ROOT/demo:${TEXINPUTS:-}"` and `BIBINPUTS="$PROJECT_ROOT:$PROJECT_ROOT/demo:${BIBINPUTS:-}"` once in `main()` (avoiding repeated prepending across iterations).
   - Run both `pdflatex` passes inside `"$run_dir"` (no `-output-directory` quirk needed, and `cd "$PROJECT_ROOT"` is not mutated in the parent if using `(cd "$run_dir" && pdflatex ...)`). On success, move `"$run_dir/${basename}.pdf"` to `"$pdf_output"`.
   - Delete the 20 hardcoded `source_*` / `root_*` aux-file variables (lines 49–71) and the manual `rm -f` block (lines 136–142). (Also remove the unused `SKIPPED=0` at line 26.)
   - Change `((PASSED++))` (baseline line 31) to `PASSED=$((PASSED + 1))` and `((FAILED++))` (baseline line 36) to `FAILED=$((FAILED + 1))`. *(Latent defect: `((0))` returns exit status `1`, currently masked because `test_latex_file "$fixture" || true` at baseline line 185 disables `set -e` inside the function; this prevents breakage if `|| true` is removed.)*
   - Deduplicate the 8-line `grep -v` pipeline (lines 105–124) by capturing filtered output once:
     ```bash
     local warnings
     warnings="$(grep -E '(Warning|Error)' "$log_file" \
       | grep -v -E 'Citation.*undefined|Empty bibliography|There were undefined references|File.*out.*has changed|Please.*re.*run.*Biber|Command \\showhyphens|Reference.*undefined|Label.*may have changed' \
       || true)"
     if [ -n "$warnings" ]; then
       log_fail "  Found warnings in log"
       echo "    Warnings:"
       printf '%s\n' "$warnings" | head -5 | sed 's/^/    /'
     else
       log_pass "  No unexpected warnings found"
     fi
     ```
     *(Double-check escaping of `Command \\showhyphens` against a real `main`/fixture log so it still suppresses `LaTeX Warning: Command \showhyphens   has changed.`.)*
   - Keep `chmod +x tests/run-tests.sh` and preserve the CLI contract (`bash tests/run-tests.sh [fixture ...]`, PDFs in `tests/visual/output/`, logs in `tests/compilation/logs/`).

2. **`tests/test-bibliography.sh`:**
   - Resolve `SCRIPT_DIR`, `PROJECT_ROOT`, absolute `ABS_TEST_FILE`, absolute `OUTPUT_DIR="$PROJECT_ROOT/tests/compilation"`, and `LOG_DIR="$OUTPUT_DIR/logs"`.
   - Create `WORK_DIR="$(mktemp -d)"` with `trap 'rm -rf "$WORK_DIR"' EXIT`.
   - Export absolute `TEXINPUTS="$PROJECT_ROOT:$PROJECT_ROOT/lanepaper:$PROJECT_ROOT/demo:${TEXINPUTS:-}"` and `BIBINPUTS="$PROJECT_ROOT:$PROJECT_ROOT/demo:${BIBINPUTS:-}"`.
   - `cd "$WORK_DIR"` and run all 3 `pdflatex` passes + `biber "$BASENAME"` against `"$ABS_TEST_FILE"` there; move `"${BASENAME}.pdf"` to `"$OUTPUT_DIR/"`; remove the manual `rm -f` cleanup (lines 132–134).
   - Keep `chmod +x tests/test-bibliography.sh` and preserve `Usage: ./test-bibliography.sh [tex-file]` (even when invoked from outside repo root).

3. **`tests/tex_helpers.py` (new) + deduplicate Python test helpers:**
   - Create plain module `tests/tex_helpers.py` (ignored by `python_files = test_*.py` in `pytest.ini:3`; avoids pytest's discouraged `from conftest import` pattern). Export only what callers need: `ROOT`, `compile_latex(tmp_path, name, source, *, engine="pdflatex", halt_on_error=True, timeout=120)`, and `assert_compiles(result, log_text)` (build `TEXINPUTS` inline inside `compile_latex`).
   - `tests/test_option_contracts.py`: remove local `ROOT`, `compile_latex`, and `assert_compiles` definitions and import them from `tex_helpers`.
   - `tests/test_measured_values.py`: import `assert_compiles` and `compile_latex` from `tex_helpers` instead of `test_option_contracts`.
   - `tests/test_engine_guard.py`: remove local `ROOT` and replace `_run` (baseline lines 47–69) with `compile_latex(..., engine=engine, halt_on_error=False, timeout=180)`. **Crucial:** keep `halt_on_error=False` so `test_non_pdftex_engines_fail_with_clear_package_message` still proves the guard's `\batchmode\@@end` halts compilation without `-halt-on-error`.

4. **`tests/test_infrastructure.py`:**
   - Delete unused `ACTIVE_SCAN_ROOTS` (baseline line 9).

**Acceptance criteria:**
- [ ] `T6-AC1:` Running `bash tests/run-tests.sh` (full suite and single relative-path fixture) and `bash tests/run-tests.sh /tmp/failing.tex` (with an intentional `\undefinedmacro`) leaves zero new `.aux`, `.log`, `.out`, `.toc`, `.bcf`, `.run.xml`, `.hd`, `.lof`, `.lot`, or `.pdf` files in the repository root or `tests/fixtures/`, and exits `1` on the failing fixture.
- [ ] `T6-AC2:` Running `bash tests/test-bibliography.sh tests/fixtures/biblatex-manual-contract.tex` from the repository root (and from `tests/`) leaves zero aux/PDF files in the repository root and writes `tests/compilation/biblatex-manual-contract.pdf`.
- [ ] `T6-AC3:` Neither `tests/run-tests.sh` nor `tests/test-bibliography.sh` contains `((PASSED++))`, `((FAILED++))`, `SKIPPED=0`, or hardcoded `root_aux`/`source_aux` lists; both remain executable (`test -x`).
- [ ] `T6-AC4:` `compile_latex` and `TEXINPUTS` setup are defined once, in `tests/tex_helpers.py`; `test_engine_guard.py` invokes `compile_latex` with `halt_on_error=False`; `test_measured_values.py` does not import from `test_option_contracts`.
- [ ] `T6-AC5:` `ACTIVE_SCAN_ROOTS` is absent from `tests/test_infrastructure.py`, and `Makefile` is unmodified.
- [ ] `T6-AC6:` `make lint && make build && make test` exits `0`.

**Verification:**
| Case / evidence path | Criteria | Expected result |
|---|---|---|
| Snapshot `ls -1a` of repo root before/after `bash tests/run-tests.sh tests/fixtures/robustness-test.tex` and `bash tests/run-tests.sh` on a temp file containing `\undefinedcmd` | T6-AC1 | First exits `0`, second exits `1`; repo-root file list is unchanged in both runs; PDF written to `tests/visual/output/robustness-test.pdf`. |
| Snapshot repo root before/after `bash tests/test-bibliography.sh tests/fixtures/biblatex-manual-contract.tex` (from repo root and from `tests/` using `../tests/fixtures/biblatex-manual-contract.tex`) | T6-AC2 | Exit `0`; repo-root and `tests/` file lists unchanged; `tests/compilation/biblatex-manual-contract.pdf` updated. |
| `grep -nF -e 'PASSED++' -e 'FAILED++' -e 'SKIPPED=' -e 'source_aux' -e 'root_aux' tests/*.sh` and `test -x tests/run-tests.sh && test -x tests/test-bibliography.sh` | T6-AC3 | `grep` exits `1`; both `test -x` succeed. |
| `grep -rn 'TEXINPUTS' tests/*.py` and inspect `tests/test_engine_guard.py` | T6-AC4 | Single `TEXINPUTS` assignment in `tests/tex_helpers.py`; `halt_on_error=False` in `test_engine_guard.py`. |
| `grep -nF 'ACTIVE_SCAN_ROOTS' tests/test_infrastructure.py` and `git diff --name-only Makefile` | T6-AC5 | `grep` exits `1`; empty diff for `Makefile`. |
| `make lint && make build && make test` | T6-AC6 | Exit `0` (including `tests/test_engine_guard.py`). |

---

### T7 — Add missing invariant & runtime contract tests

**Goal:** Close blind spots in existing documented contracts (`\makeatletter` ban, `\ProvidesPackage` version sync, `[nocolor]`, `longtable`, `hyperref`) without refactoring existing passing tests in `tests/test_measured_values.py`.

**Target files:**
- `tests/test_infrastructure.py`
- `tests/test_option_contracts.py`
- `tests/fixtures/robustness-test.tex`

**Exact edits:**

1. **Static convention guards (`tests/test_infrastructure.py`):**
   - `test_no_makeatletter_or_makeatother_in_package_sty()`: iterate `sorted((ROOT / "lanepaper").glob("*.sty"))`, strip inline `%` comments via `re.split(r"(?<!\\)%", line, maxsplit=1)[0]`, and fail if `\makeatletter` or `\makeatother` appears on any non-comment segment. Assert `sty_files` is non-empty so it cannot pass vacuously. (Enforces `CONVENTIONS.md:159`.)
   - `test_providespackage_stamps_match_across_package()`: extract `\ProvidesPackage{<pkg>}[<YYYY/MM/DD> v<ver>...]` from the non-comment lines of every `lanepaper/*.sty`. Assert every file yields exactly one match, `len(stamps) == len(sty_files) >= 1`, and `len(set(stamps)) == 1`. (Enforces `CONVENTIONS.md:290-300`.)

2. **Runtime contract tests (`tests/test_option_contracts.py`):**
   - `test_nocolor_converts_rgb_palette_to_distinct_grays(tmp_path)`: compile with `\usepackage[nocolor]{lanepaper}`; under `\makeatletter`, run `\extractcolorspec` on `lnp@sectioncolor`, `lnp@subsectioncolor`, and `lnp@linknavy` and `\typeout` each. Assert each matches `^\{gray\}\{([0-9.]+)\}$` and the three parsed floats are pairwise distinct (`len(set(values)) == 3`; observed at `8941681`: `0.17963`, `0.16333`, `0.21602`).
   - `test_longtable_hook_sets_caption_width_in_either_order(tmp_path, order)` (`@pytest.mark.parametrize("order", ("before", "after"))`): load `longtable` before or after `lanepaper`, typeset a minimal `longtable` with `\caption{T}\\`, `\typeout` `\the\LTcapwidth` and `\the\textwidth`, and assert `abs(ltcap - tw) < 0.01`.
   - `test_hyperref_hook_applies_default_link_colors_in_either_order(tmp_path, order)` (`@pytest.mark.parametrize("order", ("before", "after"))`): load plain `\usepackage{hyperref}` (no options, no user `\hypersetup`) before or after `lanepaper`, assert `\ifHy@colorlinks true\else false\fi` prints `true` and `\@linkcolor` prints `lnp@linknavy`. *(Do **not** assert user-option override precedence here; that contract is deferred to `D05`.)*

3. **Remove stale comment (`tests/fixtures/robustness-test.tex`, baseline line 6):**
   - Remove `and the package's \pdfstringdefDisableCommands bookmark degradation` (that block was deleted in `#85`, per `CONVENTIONS.md:211-212`).

**Acceptance criteria:**
- [ ] `T7-AC1:` `test_no_makeatletter_or_makeatother_in_package_sty` fails when a non-comment `\makeatother` is injected and ignores `% \makeatother` in comments.
- [ ] `T7-AC2:` `test_providespackage_stamps_match_across_package` asserts one stamp per `.sty` file in `lanepaper/` (failing if a file is missing `\ProvidesPackage` or has a mismatched date/version).
- [ ] `T7-AC3:` `[nocolor]` test verifies all three RGB palette entries (`lnp@sectioncolor`, `lnp@subsectioncolor`, `lnp@linknavy`) resolve to the `gray` model with 3 distinct numeric values.
- [ ] `T7-AC4:` `longtable` and `hyperref` tests each run for both load orders (`before` and `after` `lanepaper`) and assert the observable TeX values (`\LTcapwidth == \textwidth`; `colorlinks == true` and `\@linkcolor == lnp@linknavy`), without testing undecided user-override precedence.
- [ ] `T7-AC5:` `tests/fixtures/robustness-test.tex` contains zero occurrences of `pdfstringdefDisableCommands`.
- [ ] `T7-AC6:` `make lint && make build && make test` exits `0`.

**Verification:**
| Case / evidence path | Criteria | Expected result |
|---|---|---|
| `python3 -m pytest -v tests/test_infrastructure.py` (plus temporary check or helper test with commented vs. uncommented `\makeatother` and mismatched version) | T7-AC1, T7-AC2 | Exit `0` on clean tree; fails on uncommented `\makeatother` and on mismatched/missing `\ProvidesPackage`. |
| `python3 -m pytest -v tests/test_option_contracts.py -k 'nocolor or longtable or hyperref'` | T7-AC3, T7-AC4 | Exit `0`; 5 test cases pass (`nocolor` + 2 `longtable` + 2 `hyperref`). |
| `grep -n 'pdfstringdefDisableCommands' tests/fixtures/robustness-test.tex` | T7-AC5 | Exit `1` (0 matches). |
| `make lint && make build && make test` | T7-AC6 | Exit `0`. |

---

## 5. Risks, Rollback & Known Caveats

- **Toolchain drift (TL2025 vs. TinyTeX TL2024):** Both `/usr/local/texlive/2025/bin/universal-darwin/pdflatex` (TeX Live 2025) and `/usr/local/bin/pdflatex` (TinyTeX TeX Live 2024) exist on this machine depending on shell `PATH`. `compare_all_pdfs` diffs the active `pdflatex` binary and version line against `/tmp/lanepaper-baseline/toolchain.txt` so a `PATH` mismatch fails loudly instead of producing spurious pixel diffs.
- **Biber PAR-cache on macOS:** If `biber` exits `2` or `255` with an empty/PAR error on macOS (e.g., `Unicode::UCD: failed to find unicore/version`), follow `TROUBLESHOOTING.md` ("Biber PAR-cache failure on macOS") before attributing failure to `T4` or `T6`.
- **`tests/tex_helpers.py` import path:** Pytest runs with `testpaths = tests` (`pytest.ini:2`) and default `prepend` import mode (matching the existing `from test_option_contracts import ...` at baseline `tests/test_measured_values.py:13`). Verify under plain `python3 -m pytest -q` (as run by `Makefile:43` and CI).
- **Sibling draft tickets requiring minor sync before publishing:** Because `T3` no longer touches `\displayparagraph` and `D10` no longer waits on `T6`, update the `D09` draft ticket (remove the note that `T3` adds `\selectfont` to `\displayparagraph`) and the `D10` draft ticket (drop `T6`'s shell edits as a prerequisite so `D10` can be decided independently), then re-run `validate_ticket.py`.
- **Per-task rollback:** Each task `T6`, `T1`–`T5`, `T7` is a single independent commit/PR with no migration or schema state; reverting any one commit restores the prior behavior cleanly (provided no later commit in the serial stack depends on `tests/tex_helpers.py` from `T6` when reverting `T6`).
