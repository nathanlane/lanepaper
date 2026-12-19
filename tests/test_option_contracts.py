import re
import subprocess

import pytest

from tex_helpers import ROOT, assert_compiles, compile_latex


REMOVED_OPTIONS = (
    "grid",
    "nogrid",
    "minimal",
    "draft",
    "natbib",
    "nobiblatex",
    "subsectionbarriers",
    "nosubsectionbarriers",
)

# The three v2 entry points a document could load directly. v3 (issue #85)
# leaves \usepackage{lanepaper} as the sole public load path.
REMOVED_ENTRY_POINTS = ("lnpminimal", "lnpgridoverlay", "lnpcompilationfixes")


def probe(tmp_path, name, body, class_options="11pt", options=""):
    """Compile a document that loads the package and runs `body` in it."""
    result, log_text = compile_latex(
        tmp_path,
        name,
        r"""
        \documentclass[%s]{article}
        \usepackage%s{lanepaper}
        \begin{document}
        %s
        Body.
        \end{document}
        """
        % (class_options, options, body),
    )
    assert_compiles(result, log_text)
    return log_text


def probe_names(tmp_path, name, names):
    r"""Report which of `names` a *document* can see after loading the package.

    Each entry is a control sequence spelled without its backslash.
    """
    log_text = probe(
        tmp_path,
        name,
        "\n".join(
            rf"\ifcsname {n}\endcsname\typeout{{LNP_SEE-{n}=yes}}"
            rf"\else\typeout{{LNP_SEE-{n}=no}}\fi"
            for n in names
        ),
    )
    seen = {}
    for n in names:
        match = re.search(rf"LNP_SEE-{re.escape(n)}=(yes|no)", log_text)
        assert match, f"probe {n} missing from log"
        seen[n] = match.group(1) == "yes"
    return seen


def measure_dimens(tmp_path, name, dimens, class_options="11pt"):
    """Compile a probe and return the named registers as floats in points."""
    log_text = probe(
        tmp_path,
        name,
        "\n".join(rf"\typeout{{LNP_DIM-{d}=\the\{d}}}" for d in dimens),
        class_options=class_options,
    )
    out = {}
    for d in dimens:
        match = re.search(rf"LNP_DIM-{d}=(-?[0-9.]+)pt", log_text)
        assert match, f"probe {d} missing from log"
        out[d] = float(match.group(1))
    return out


def test_only_optical_and_nocolor_options_are_accepted(tmp_path):
    """ADR-0006: [optical] and [nocolor] are the whole option surface."""
    log_text = probe(
        tmp_path,
        "retained-options-contract",
        r"\typeout{LNP_RETAINED_OPTIONS_OK}",
        options="[optical,nocolor]",
    )
    assert "LNP_RETAINED_OPTIONS_OK" in log_text
    assert "Unknown option" not in log_text


@pytest.mark.parametrize("option", REMOVED_OPTIONS)
def test_removed_options_are_rejected_without_aliases(tmp_path, option):
    """v3 removes the template modes outright: no alias, no inert acceptance.

    [natbib] and [nobiblatex] were kept declared-but-inert by #48 so existing
    documents got a warning instead of an error. v3 is a deliberate breaking
    contraction, so they now fail like any other unknown option.
    """
    _, log_text = compile_latex(
        tmp_path,
        f"{option}-removed-contract",
        rf"""
        \documentclass[11pt]{{article}}
        \usepackage[{option}]{{lanepaper}}
        \begin{{document}}
        Body.
        \end{{document}}
        """,
    )
    assert f"Unknown option `{option}'" in log_text.replace("\n", "")


@pytest.mark.parametrize("package", REMOVED_ENTRY_POINTS)
def test_removed_entry_points_cannot_be_loaded(tmp_path, package):
    """Issue #85: lanepaper is the sole public load path."""
    _, log_text = compile_latex(
        tmp_path,
        f"{package}-entrypoint-contract",
        rf"""
        \documentclass[11pt]{{article}}
        \usepackage{{{package}}}
        \begin{{document}}
        Body.
        \end{{document}}
        """,
    )
    assert f"File `{package}.sty' not found" in log_text


def test_optical_option_tightens_the_last_line(tmp_path):
    r"""[optical] is reserved for sourced refinements; runt control is the
    first (Hochuli: a last line should reach at least a third of the measure).

    \parfillskip's stretch is the observable: the default keeps LaTeX's
    infinite fil, [optical] caps it at a fraction of \textwidth.
    """
    log_text = probe(
        tmp_path,
        "parfillskip-optical",
        r"\typeout{LNP_PARFILL=\the\parfillskip}"
        "\n"
        r"\typeout{LNP_MEASURE=\the\textwidth}",
        options="[optical]",
    )
    stretch = re.search(r"LNP_PARFILL=(.+)", log_text).group(1).strip()
    measure = float(re.search(r"LNP_MEASURE=([0-9.]+)pt", log_text).group(1))
    # A capped stretch, not LaTeX's infinite fil.
    assert "fil" not in stretch, stretch
    plus = float(re.search(r"plus ([0-9.]+)pt", stretch).group(1))
    assert 0.5 * measure < plus < 0.9 * measure


def test_default_last_line_is_standard_latex(tmp_path):
    """Without [optical] the package leaves \\parfillskip alone."""
    log_text = probe(
        tmp_path,
        "parfillskip-plain",
        r"\typeout{LNP_PARFILL=\the\parfillskip}",
    )
    assert "LNP_PARFILL=0.0pt plus 1.0fil" in log_text, log_text


# %% FIX (#88): Keep this wrapper because run-tests.sh does not invoke the
# manual bibliography script; the two removed wrappers only reran run-tests.sh.
def test_manual_biblatex_contract_passes():
    result = subprocess.run(
        [
            "bash",
            "tests/test-bibliography.sh",
            "tests/fixtures/biblatex-manual-contract.tex",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr


# %% FIX (#88): Compare rendered line starts to protect flush-left first paragraphs.
def test_first_paragraph_after_heading_is_flush_left(tmp_path):
    result, log_text = compile_latex(
        tmp_path,
        "first-paragraph-after-heading",
        r"""
        \documentclass[11pt]{article}
        \usepackage{lanepaper}
        \begin{document}
        \section{Heading}
        \leavevmode\pdfsavepos
        \write-1{LNP_FIRST_PARAGRAPH_X=\the\pdflastxpos}
        First paragraph after the heading.
        \par
        \leavevmode\pdfsavepos
        \write-1{LNP_SECOND_PARAGRAPH_X=\the\pdflastxpos}
        Second paragraph after an ordinary paragraph break.
        \par
        \noindent
        \leavevmode\pdfsavepos
        \write-1{LNP_EXPLICIT_NOINDENT_X=\the\pdflastxpos}
        Third paragraph with an explicit noindent command.
        \end{document}
        """,
    )

    assert_compiles(result, log_text)
    first = re.search(r"LNP_FIRST_PARAGRAPH_X=(\d+)", log_text)
    second = re.search(r"LNP_SECOND_PARAGRAPH_X=(\d+)", log_text)
    explicit_noindent = re.search(r"LNP_EXPLICIT_NOINDENT_X=(\d+)", log_text)
    assert first and second and explicit_noindent, log_text
    first_x = int(first.group(1))
    second_x = int(second.group(1))
    explicit_noindent_x = int(explicit_noindent.group(1))
    gap = second_x - first_x
    assert first_x == explicit_noindent_x, log_text
    assert first_x < second_x, log_text
    # 13.2pt expressed in TeX scaled points (sp).
    assert abs(gap - 865075) <= 2, log_text


# %% FIX (#88): Keep these retired public names undefined; this guards the API
# surface independently of the internal module layout.
def test_removed_paragraph_mode_switchers_are_undefined(tmp_path):
    seen = probe_names(
        tmp_path,
        "removed-paragraph-mode-switchers",
        ["classicalparagraphs", "modernparagraphs", "hybridparagraphs"],
    )
    assert [name for name, visible in seen.items() if visible] == []


def test_v4_redundant_exports_are_removed(tmp_path):
    removed = [
        "goldenratio",
        "goldenratioMinor",
        "modularscale",
        "modularscaleMinor",
        "monospacescale",
        "mathscale",
        "noindentpar",
        "forceindent",
        "centeredpar",
        "dialogue",
        "compactpar",
        "loosepars",
        "ps@firstpage",
        "protectfooter",
        "fixfooter",
        "frontmatterpages",
        "mainmatterpages",
        "unnumberedpage",
    ]
    retained = [
        "tightpar",
        "loosepar",
        "riverlesspar",
        "balancedpar",
        "nohyphpar",
        "techpar",
        "ps@plain",
        "ps@empty",
    ]
    seen = probe_names(tmp_path, "v4-public-surface", removed + retained)
    assert [name for name in removed if seen[name]] == []
    assert [name for name in retained if not seen[name]] == []


def test_spacing_quantum_is_private_and_grid_helpers_are_gone(tmp_path):
    """ADR-0006: the 13.2pt quantum is an implementation value, not an API.

    Only the absence of the public names is asserted. What the quantum is
    called internally, and what it measures, are implementation details this
    suite deliberately does not reach for; the spacing it produces is covered
    by the measured-value tests.
    """
    seen = probe_names(
        tmp_path,
        "private-quantum-contract",
        [
            "gridunit",
            "halfgridunit",
            "quartergridunit",
            "threequartergridunit",
            "onehalfgridunit",
            "doublegridunit",
            "triplegridunit",
            "gridmult",
            "gridmath",
            "gridspace",
            "halfbaselinespace",
            "fullbaselinespace",
            "roundtogrid",
            "gridincludegraphics",
            "imagegridspace",
            "standardgrid",
            "compactgrid",
            "spaciousgrid",
            "customgrid",
            "showgrid",
            "hidegrid",
            "quartergridparagraphs",
            "thirdgridparagraphs",
            # Environments: \newenvironment defines a control sequence of the
            # same name, so the same probe answers for them.
            "grideqnarray",
            "gridgather",
        ],
    )
    assert [name for name, visible in seen.items() if visible] == []


@pytest.mark.parametrize(
    "class_options,paper_width",
    [("11pt", 614.295), ("11pt,a4paper", 597.50787)],
)
def test_class_paper_is_honored_with_a_centered_six_inch_measure(
    tmp_path, class_options, paper_width
):
    """Issue #85: the class picks the sheet; the package picks the measure.

    v2 forced letterpaper in \\geometry, so [a4paper] silently produced a
    Letter page. The six-inch text block and its centering are the invariant.
    """
    dims = measure_dimens(
        tmp_path,
        "paper-" + class_options.replace(",", "-"),
        ["paperwidth", "textwidth", "oddsidemargin"],
        class_options=class_options,
    )
    assert abs(dims["paperwidth"] - paper_width) < 0.01
    # 6in at 72.27pt/in.
    assert abs(dims["textwidth"] - 433.62) < 0.01
    # \oddsidemargin is measured from a 1in reference, so a centered block
    # sits at (paperwidth - textwidth)/2 - 1in.
    expected = (dims["paperwidth"] - dims["textwidth"]) / 2 - 72.26999
    assert abs(dims["oddsidemargin"] - expected) < 0.02


def test_no_bibliography_package_is_loaded(tmp_path):
    """#48: the bibliography belongs to the document (ADR-0003 rule 2).

    The package used to load biblatex with its own option set, which fixed the
    backend, style and sorting for every document using it.
    """
    result, log_text = compile_latex(
        tmp_path,
        "no-bibliography-contract",
        r"""
        \documentclass[11pt]{article}
        \usepackage{lanepaper}
        \begin{document}
        The document owns its bibliography.
        \end{document}
        """,
    )
    assert_compiles(result, log_text)
    assert "biblatex.sty" not in log_text
    assert "natbib.sty" not in log_text


def test_removed_document_structures_are_gone(tmp_path):
    """Issue #86: documents own orchestration; Lanepaper owns typography."""
    removed = (
        "epigraph",
        "emphasisquote",
        "quoteattribution",
        "openingparagraph",
        "academicdropcap",
        "firstlinesc",
        "sectionsep",
        "spacebreak",
        "majorsectionspace",
        "thinrulebreak",
        "paragraphsep",
        "abstractopening",
        "sidenote",
        "softfloatbarrier",
        "hardfloatbarrier",
        "sectionendfloatbarrier",
        "tryherefigure",
        "forceherefigure",
        "herefloat",
        "showfloatstats",
        "floatwarning",
        "balancefloatpage",
        "compensatetopfloat",
        "captionsource",
        "captioncontinued",
        "regressiontable",
        "tablenotes",
        "tabnote",
        "tablenote",
        "tabsource",
        "tabstars",
        "tabdaggers",
        "fignotes",
        "fignote",
        "figurenote",
        "figsource",
        "tabsample",
        "tabvars",
        "tabmethod",
        "tabcluster",
        "panellabel",
        "panelnote",
        "startappendices",
        "finishappendices",
        "documentAppendices",
        "lanepaperdiagnostics",
        "lanepaperinfo",
        "academicitem",
        "compactitem",
        "displayitem",
        "readableitem",
        "bulletmark",
        "dashmark",
        "refinedbullet",
        "diamondmark",
        "squaremark",
        "trianglemark",
        "subtlebullet",
        "refineddash",
        "itembullet",
        "itemdash",
        "itemdiamond",
        "itemsquare",
        "itemtriangle",
        "tightlists",
        "normallists",
        "spaciouslists",
        "dashbullets",
        "trianglebullets",
        "defaultbullets",
        "listhalfquantum",
        "listquarterquantum",
        "listquantum",
        "listhalfbaseline",
        "listquarterbaseline",
        "listbaselineskip",
        "listhangindent",
        "listnestedindent",
        "listlabelsep",
    )
    seen = probe_names(tmp_path, "removed-document-structures", removed)
    assert [name for name, visible in seen.items() if visible] == []


def test_sectionopening_is_one_inline_paragraph(tmp_path):
    """The one-argument opening styles text without ending the paragraph."""
    log_text = probe(
        tmp_path,
        "inline-section-opening",
        r"""
        \newcount\lnptestparagraphs
        \everypar{\global\advance\lnptestparagraphs by 1}
        \sectionopening{Opening text} continues in the same paragraph.\par
        \typeout{LNP_PARAGRAPHS=\the\lnptestparagraphs}
        """,
    )
    assert "LNP_PARAGRAPHS=1" in log_text


def test_threeparttable_owns_tablenotes(tmp_path):
    """Issue #86: Lanepaper neither loads nor redefines threeparttable APIs."""
    result, log_text = compile_latex(
        tmp_path,
        "threeparttable-contract",
        r"""
        \documentclass[11pt]{article}
        \usepackage{threeparttable}
        \usepackage{lanepaper}
        \begin{document}
        \begin{table}[tbp]
          \caption{Document-owned table notes}
          \centering
          \begin{threeparttable}
            \begin{tabular}{@{}lc@{}}
              \toprule
              Item & Value \\
              \midrule
              A & 1 \\
              \bottomrule
            \end{tabular}
            \begin{tablenotes}
              \item Notes are owned by threeparttable.
            \end{tablenotes}
          \end{threeparttable}
        \end{table}
        \end{document}
        """,
    )
    assert_compiles(result, log_text)
    assert "Command \\tablenotes already defined" not in log_text


def test_plain_ref_does_not_emit_package_warning(tmp_path):
    result, log_text = compile_latex(
        tmp_path,
        "plain-ref-contract",
        r"""
        \documentclass[11pt]{article}
        \usepackage{lanepaper}
        \begin{document}
        \section{Target}\label{sec:target}
        Plain reference: \ref{sec:target}.
        \end{document}
        """,
    )
    assert_compiles(result, log_text)
    assert "Direct \\ref usage detected" not in log_text


def test_footmisc_option_passthrough_no_clash(tmp_path):
    result, log_text = compile_latex(
        tmp_path,
        "footmisc-passthrough-contract",
        r"""
        \documentclass[11pt]{article}
        \PassOptionsToPackage{bottom}{footmisc}
        \usepackage{lanepaper}
        \begin{document}
        Text with a note.\footnote{A footnote.}
        \end{document}
        """,
    )
    assert_compiles(result, log_text)
    assert "Option clash for package footmisc" not in log_text


def test_title_footnotes_preserve_custom_formatter_and_restore_body(tmp_path):
    log_text = probe(
        tmp_path,
        "title-note-formatter",
        r"""
        \makeatletter
        \let\bodyformatter\@makefntext
        \let\bodymark\thefootnote
        \renewcommand{\@makefntext}[1]{%
          \typeout{LNP-CUSTOM-FORMATTER}Custom: #1}
        \renewcommand{\thefootnote}{\roman{footnote}}
        \setcounter{footnote}{7}
        \maxdepth=2pt
        \@maxdepth=3pt
        \titlefootnotesetup
        \typeout{LNP-TITLE-DEPTH=\the\maxdepth,\the\@maxdepth}
        \newcommand{\symbolmark}{\fnsymbol{footnote}}
        \ifx\thefootnote\symbolmark\typeout{LNP-TITLE-SYMBOLS}\fi
        Title.\footnote{Title acknowledgment with descenders.}
        \clearpage
        \titlefootnotereset
        \typeout{LNP-RESET-DEPTH=\the\maxdepth,\the\@maxdepth}
        \ifx\@makefntext\bodyformatter\typeout{LNP-BODY-FORMATTER}\fi
        \ifx\thefootnote\bodymark\typeout{LNP-BODY-MARKS}\fi
        Body.\footnote{Body note.}
        \makeatother
        """,
    )
    assert log_text.count("LNP-CUSTOM-FORMATTER") == 1
    assert "LNP-TITLE-SYMBOLS" in log_text
    assert "LNP-BODY-FORMATTER" in log_text
    assert "LNP-BODY-MARKS" in log_text
    assert "LNP-TITLE-DEPTH=0.0pt,0.0pt" in log_text
    assert "LNP-RESET-DEPTH=2.0pt,3.0pt" in log_text


def test_footnote_marker_box_fits_three_digits(tmp_path):
    # Measure the widest marker (\oldstylenums{999}) at the marker's exact
    # spec (6pt, native spacing) and assert it fits the \@makefntext box.
    # (An earlier overfull-hbox assertion passed even pre-fix because
    # \hfuzz=0.2pt hid the 0.2pt two-digit overflow.)
    result, log_text = compile_latex(
        tmp_path,
        "footnote-marker-width-contract",
        r"""
        \documentclass[11pt]{article}
        \usepackage{lanepaper}
        \newlength{\markwidth}
        \begin{document}
        \makeatletter
        \settowidth{\markwidth}{\fontsize{6}{7}\selectfont
          \oldstylenums{999}}
        \typeout{LNP_MARK999=\the\markwidth}
        \makeatother
        Text.\footnote{A footnote.}
        \end{document}
        """,
    )
    assert_compiles(result, log_text)
    match = re.search(r"LNP_MARK999=([0-9.]+)pt", log_text)
    assert match, log_text
    # Compare against the actual \@makefntext box width in the package, not a
    # hardcoded number, so the test fails if the box is shrunk again.
    sty = (ROOT / "lanepaper" / "lanepaper.sty").read_text(encoding="utf-8")
    boxes = re.findall(r"\\makebox\[([0-9.]+)pt\]", sty)
    assert boxes, "no footnote marker box found in lanepaper.sty"
    assert float(match.group(1)) <= min(float(b) for b in boxes)


def measure_hyphenation_and_jot(tmp_path, name, preamble=""):
    r"""Typeout \hyphenpenalty, \exhyphenpenalty, \jot and \abovedisplayskip."""
    result, log_text = compile_latex(
        tmp_path,
        name,
        r"""
        \documentclass[11pt]{article}
        \usepackage{lanepaper}
        %s
        \begin{document}
        \typeout{LNP_REG-HYPH=\the\hyphenpenalty}
        \typeout{LNP_REG-EXHYPH=\the\exhyphenpenalty}
        \typeout{LNP_REG-JOT=\the\jot}
        \typeout{LNP_REG-ADS=\the\abovedisplayskip}
        Body.
        \end{document}
        """
        % preamble,
    )
    assert_compiles(result, log_text)
    return {
        label: re.search(rf"LNP_REG-{label}=([^\n]+)", log_text).group(1).strip()
        for label in ("HYPH", "EXHYPH", "JOT", "ADS")
    }


def test_hyphenation_and_jot_defaults_hold_in_document(tmp_path):
    values = measure_hyphenation_and_jot(tmp_path, "register-defaults")
    assert values["HYPH"] == "1000"
    assert values["EXHYPH"] == "2000"
    assert abs(float(values["JOT"].removesuffix("pt")) - 6.6) < 0.01
    glue = re.fullmatch(
        r"([0-9.]+)pt plus ([0-9.]+)pt minus ([0-9.]+)pt", values["ADS"]
    )
    assert glue, values["ADS"]
    for got, want in zip(map(float, glue.groups()), (19.8, 3.3, 3.3)):
        assert abs(got - want) < 0.01, values["ADS"]


def test_preamble_overrides_survive_begin_document(tmp_path):
    # %% FIX (#109): no begindocument hook clobbers these overrides any more.
    values = measure_hyphenation_and_jot(
        tmp_path,
        "register-overrides",
        r"\hyphenpenalty=400 \exhyphenpenalty=500 \setlength{\jot}{4pt}",
    )
    assert values["HYPH"] == "400"
    assert values["EXHYPH"] == "500"
    assert values["JOT"] == "4.0pt"


def test_arraystretch_stays_expandable(tmp_path):
    # %% FIX (#111): \arraystretch must expand to its value in \protected@edef.
    log_text = probe(
        tmp_path,
        "arraystretch-expandable",
        r"""
        \makeatletter
        \protected@edef\lnpprobe{\arraystretch}
        \typeout{LNP_AS=\meaning\lnpprobe}
        \makeatother
        """,
    )
    assert "LNP_AS=macro:->1.08\n" in log_text


def test_saved_footnote_is_private(tmp_path):
    assert probe_names(tmp_path, "saved-footnote-private", ["oldfootnote"]) == {
        "oldfootnote": False
    }


FOOTNOTE_PREAMBLES = {
    "no-hyperref": r"\usepackage{lanepaper}",
    "hyperref-before": r"\usepackage{hyperref}" "\n" r"\usepackage{lanepaper}",
    "hyperref-after": r"\usepackage{lanepaper}" "\n" r"\usepackage{hyperref}",
    # A footnote redefined with an optional argument before lanepaper: the
    # saved copy must keep it (\NewCommandCopy, not \let).
    "optional-arg-redefined": r"""
        \usepackage{footmisc}
        \makeatletter
        \let\lnpkernelfootnote\footnote
        \renewcommand{\footnote}[2][]{%
          \if\relax\detokenize{#1}\relax\lnpkernelfootnote{#2}%
          \else\lnpkernelfootnote[#1]{#2}\fi}
        \makeatother
        \usepackage{lanepaper}""",
}


@pytest.mark.parametrize("case", FOOTNOTE_PREAMBLES)
def test_footnote_with_and_without_mark_compiles(tmp_path, case):
    result, log_text = compile_latex(
        tmp_path,
        f"footnote-{case}",
        r"""
        \documentclass[11pt]{article}
        %s
        \begin{document}
        Text.\footnote{Body} More.\footnote[3]{Custom}
        \end{document}
        """
        % FOOTNOTE_PREAMBLES[case],
    )
    assert_compiles(result, log_text)
    assert not re.search(r"^! ", log_text, re.MULTILINE), log_text


def test_paragraphsc_emits_no_stray_space(tmp_path):
    log_text = probe(
        tmp_path,
        "paragraphsc-width",
        r"""
        \newlength{\lnpprobewidth}
        \settowidth{\lnpprobewidth}{\paragraphsc}
        \typeout{LNP_PSC=\the\lnpprobewidth}
        """,
    )
    assert "LNP_PSC=0.0pt\n" in log_text


def test_nocolor_converts_rgb_palette_to_distinct_grays(tmp_path):
    """[nocolor] turns each RGB palette entry into its own gray, so section,
    subsection, and link colours stay distinguishable in print."""
    names = ("lnp@sectioncolor", "lnp@subsectioncolor", "lnp@linknavy")
    log_text = probe(
        tmp_path,
        "nocolor-palette",
        "\\makeatletter\n"
        + "\n".join(
            rf"\extractcolorspec{{{n}}}\@tempa\typeout{{LNP_COLOR-{n}=\@tempa}}"
            for n in names
        ),
        options="[nocolor]",
    )
    values = []
    for n in names:
        match = re.search(rf"LNP_COLOR-{n}=\{{gray\}}\{{([0-9.]+)\}}$", log_text, re.M)
        assert match, f"{n} is not a gray colour"
        values.append(float(match.group(1)))
    assert len(set(values)) == 3, values


def compile_with_package(tmp_path, name, package, order, body):
    """Compile a document loading plain `package` before or after lanepaper."""
    loads = [r"\usepackage{lanepaper}"]
    loads.insert(0 if order == "before" else 1, rf"\usepackage{{{package}}}")
    result, log_text = compile_latex(
        tmp_path,
        name,
        "\\documentclass[11pt]{article}\n%s\n\\begin{document}\n%s\n\\end{document}\n"
        % ("\n".join(loads), body),
    )
    assert_compiles(result, log_text)
    return log_text


@pytest.mark.parametrize("order", ("before", "after"))
def test_longtable_hook_sets_caption_width_in_either_order(tmp_path, order):
    """ADR-0003 rule 2: the longtable load hook fires in either load order."""
    log_text = compile_with_package(
        tmp_path,
        f"longtable-{order}",
        "longtable",
        order,
        r"""
        \begin{longtable}{l}
        \caption{T}\\
        Cell\\
        \end{longtable}
        \typeout{LNP_DIM-LTcapwidth=\the\LTcapwidth}
        \typeout{LNP_DIM-textwidth=\the\textwidth}
        """,
    )
    width = {}
    for d in ("LTcapwidth", "textwidth"):
        match = re.search(rf"LNP_DIM-{d}=(-?[0-9.]+)pt", log_text)
        assert match, f"probe {d} missing from log"
        width[d] = float(match.group(1))
    assert abs(width["LTcapwidth"] - width["textwidth"]) < 0.01, width


@pytest.mark.parametrize("order", ("before", "after"))
def test_hyperref_hook_applies_default_link_colors_in_either_order(tmp_path, order):
    """ADR-0003 rule 2: plain hyperref gets the navy link colours in either
    load order. User-option precedence is undecided (D05) and not tested."""
    log_text = compile_with_package(
        tmp_path,
        f"hyperref-{order}",
        "hyperref",
        order,
        r"""
        \makeatletter
        \typeout{LNP_COLORLINKS=\ifHy@colorlinks true\else false\fi}
        \typeout{LNP_LINKCOLOR=\@linkcolor}
        """,
    )
    assert "LNP_COLORLINKS=true\n" in log_text
    assert "LNP_LINKCOLOR=lnp@linknavy\n" in log_text


FOOTER_PROBE = (
    r"\makeatletter"
    r"\typeout{LNP_FOOT=\meaning\@oddfoot}"
    r"\typeout{LNP_CFOOT=\meaning\f@nch@ocf}"
    r"\typeout{LNP_RULE=\headrulewidth}"
    r"\typeout{LNP_WIDTHS=\the\headwidth/\the\textwidth}"
)


def footer_probe(tmp_path, name, preamble="", before=""):
    """Compile with `before` and `preamble` around the Package; return the probe."""
    result, log_text = compile_latex(
        tmp_path,
        name,
        r"""
        \documentclass[11pt]{article}
        %s
        \usepackage{lanepaper}
        %s
        \begin{document}
        %s
        Body.
        \end{document}
        """
        % (before, preamble, FOOTER_PROBE),
    )
    assert_compiles(result, log_text)
    values = dict(re.findall(r"^LNP_(\w+)=(.*)$", log_text, re.M))
    assert set(values) >= {"FOOT", "CFOOT", "RULE", "WIDTHS"}, values
    return values


@pytest.mark.parametrize(
    "before",
    ["", r"\usepackage{fancyhdr}\fancypagestyle{plain}{\fancyhf{}}"],
    ids=["class-plain", "earlier-fancyhdr-plain"],
)
def test_package_page_number_is_the_default_footer(tmp_path, before):
    """The Package's plain style is active without the document selecting it."""
    values = footer_probe(tmp_path, "default-page-style", before=before)
    assert "f@nch" in values["FOOT"], values
    assert "lnp@pagenumber" in values["CFOOT"], values


def test_default_footer_follows_preamble_geometry(tmp_path):
    """A preamble \\geometry change still sets the footer width."""
    values = footer_probe(
        tmp_path, "geometry-page-style", r"\geometry{textwidth=7in,hcentering}"
    )
    headwidth, textwidth = values["WIDTHS"].split("/")
    assert headwidth == textwidth == "505.89pt", values


def test_default_footer_stays_centred_after_newgeometry(tmp_path):
    """Changing the centred text width must not move the page number."""
    result, log_text = compile_latex(
        tmp_path,
        "newgeometry-page-style",
        r"""
        \documentclass[11pt]{article}
        \usepackage{lanepaper}
        \DeclareRobustCommand{\footerposition}{%
          \pdfsavepos\write-1{LNP_FOOTER_X=\the\pdflastxpos}1}
        \renewcommand{\thepage}{\footerposition}
        \begin{document}
        Body.
        \newgeometry{textwidth=4in,hcentering}
        Body.
        \end{document}
        """,
    )
    assert_compiles(result, log_text)
    positions = re.findall(r"^LNP_FOOTER_X=(\d+)$", log_text, re.M)
    assert len(positions) == 2, log_text
    assert abs(int(positions[0]) - int(positions[1])) <= 2, positions


@pytest.mark.parametrize("style", ["empty", "fancy"])
def test_document_page_style_in_preamble_still_wins(tmp_path, style):
    """A preamble \\pagestyle choice is not overridden by the Package default."""
    values = footer_probe(tmp_path, f"preamble-{style}", rf"\pagestyle{{{style}}}")
    assert "lnp@pagenumber" not in values["CFOOT"], values
    if style == "fancy":
        assert values["RULE"] == "0.4pt", values


def test_page_style_chosen_before_the_package_still_wins(tmp_path):
    """\\pagestyle{empty} before \\usepackage keeps the page unnumbered."""
    values = footer_probe(tmp_path, "early-empty", before=r"\pagestyle{empty}")
    assert values["FOOT"] == r"macro:->", values


def test_custom_style_with_plain_footer_still_wins(tmp_path):
    """A style that keeps the class's plain footer but adds a head is kept."""
    values = footer_probe(
        tmp_path,
        "custom-running-head",
        before=r"\makeatletter\def\ps@running{\def\@oddhead{Running}}"
        r"\makeatother\pagestyle{running}",
    )
    assert "f@nch" not in values["FOOT"], values


def test_earlier_fancyhdr_plain_is_not_run_at_load(tmp_path):
    """A fancyhdr plain defined before the Package does not fix the width early."""
    values = footer_probe(
        tmp_path,
        "early-fancyhdr-plain",
        preamble=r"\geometry{textwidth=7in,hcentering}\pagestyle{plain}",
        before=r"\usepackage{fancyhdr}\fancypagestyle{plain}{\fancyhf{}}",
    )
    assert values["WIDTHS"] == "505.89pt/505.89pt", values


def test_earlier_selected_fancyhdr_plain_still_wins(tmp_path):
    """Selecting the earlier fancyhdr plain preserves its settings."""
    values = footer_probe(
        tmp_path,
        "early-selected-fancyhdr-plain",
        before=r"\usepackage{fancyhdr}\fancypagestyle{plain}{\fancyhf{}}"
        r"\pagestyle{plain}",
    )
    assert "lnp@pagenumber" not in values["CFOOT"], values

