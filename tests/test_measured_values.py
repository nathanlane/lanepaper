"""Measured-value regression tests.

These assert the *measured* build values, not the comments — the failure mode
recorded in the adopter defect report of 2026-08-11 (archived in git history),
where comments claimed 13.2pt and the build shipped 16.32pt. If the template
ever makes the 13.2pt grid real (decision (a)), update these expectations
deliberately; they encode decision (b) in
docs/adr/0004-baseline-grid-is-a-spacing-quantum.md.
"""

import re

import pytest

from tex_helpers import assert_compiles, compile_latex


def measure(tmp_path, name, probes, preamble_option=""):
    """Compile a fixture that typeouts the requested register values."""
    lines = "\n".join(f"\\typeout{{LNP_MEASURE-{label}={cmd}}}" for label, cmd in probes)
    result, log_text = compile_latex(
        tmp_path,
        name,
        r"""
        \documentclass[11pt]{article}
        \usepackage%s{lanepaper}
        \begin{document}
        %s
        Text.
        \end{document}
        """
        % (preamble_option, lines),
    )
    assert_compiles(result, log_text)
    out = {}
    for label, _ in probes:
        match = re.search(rf"LNP_MEASURE-{label}=([^\s]+)", log_text)
        assert match, f"probe {label} missing from log"
        out[label] = match.group(1)
    return out


def pt(value):
    return float(value.replace("pt", ""))


def test_measured_baseline_and_body_size(tmp_path):
    values = measure(
        tmp_path,
        "measure-baseline",
        [("BASELINESKIP", r"\the\baselineskip")],
    )
    # size11.clo sets 10.95pt on 13.6pt; \linespread{1.20} scales the 13.6pt.
    assert abs(pt(values["BASELINESKIP"]) - 16.31996) < 0.01


# %% FIX (#88): Pin the \parindent and \parskip defaults issue #87 left
# unchanged; its flush-after-heading and footnote-penalty changes are covered
# separately.
def test_measured_paragraph_defaults_remain_stable(tmp_path):
    values = measure(
        tmp_path,
        "measure-paragraph-lengths",
        [
            ("PARINDENT", r"\the\parindent"),
            ("PARSKIP", r"\the\parskip"),
        ],
    )
    assert abs(pt(values["PARINDENT"]) - 13.2) < 0.01
    assert abs(pt(values["PARSKIP"])) < 0.01


@pytest.mark.parametrize(
    "preamble, spacing",
    [
        ("", ("0.0pt", "0.0pt")),
        (
            r"\spaceskip=4pt plus 2pt minus 1pt "
            r"\xspaceskip=5pt plus 3pt minus 2pt",
            ("4.0pt plus 2.0pt minus 1.0pt", "5.0pt plus 3.0pt minus 2.0pt"),
        ),
    ],
)
def test_word_spacing_uses_font_defaults_or_document_override(
    tmp_path, preamble, spacing
):
    result, log_text = compile_latex(
        tmp_path,
        "measure-word-spacing",
        r"""
        \documentclass[11pt]{article}
        %s
        \usepackage{lanepaper}
        \newcommand{\Probe}[1]{%%
          \typeout{LNP-#1-SPACE=\the\spaceskip}%%
          \typeout{LNP-#1-XSPACE=\the\xspaceskip}}
        \begin{document}
        \titlefootnotesetup
        \articletitlefootnote{A title}{\Probe{TITLE-NOTE}Title note.}
        \clearpage
        \titlefootnotereset
        \section*{\Probe{HEADING}Bold heading}
        \Probe{PROSE}
        Ordinary text.\footnote{\Probe{BODY-NOTE}Body note.}

        \riverlesspar{\Probe{LOCAL}A paragraph with fixed word spacing.}
        \Probe{AFTER}
        Ordinary text again.
        \end{document}
        """
        % preamble,
    )
    assert_compiles(result, log_text)
    for context in ("TITLE-NOTE", "HEADING", "PROSE", "BODY-NOTE", "AFTER"):
        for register, expected in zip(("SPACE", "XSPACE"), spacing):
            assert f"LNP-{context}-{register}={expected}\n" in log_text

    # Fixed local glue at the ordinary article's 10.95pt text size.
    for register, expected in (
        ("SPACE", (3.066, 1.533, 1.095)),
        ("XSPACE", (4.599, 2.2995, 1.533)),
    ):
        match = re.search(
            rf"LNP-LOCAL-{register}=([\d.]+)pt plus ([\d.]+)pt minus ([\d.]+)pt",
            log_text,
        )
        assert match, log_text
        assert tuple(map(float, match.groups())) == pytest.approx(expected, abs=0.01)


def test_multiline_title_leading(tmp_path):
    result, log_text = compile_latex(
        tmp_path,
        "measure-title-leading",
        r"""
        \documentclass[11pt]{article}
        \usepackage{lanepaper}
        \makeatletter
        \newcommand{\ProbeTitle}[1]{%
          \typeout{LNP-#1-LEADING=\the\baselineskip}%
          \typeout{LNP-#1-SIZE=\f@size}%
          \typeout{LNP-#1-SPREAD=\baselinestretch}}
        \begin{document}
        \ProbeTitle{BEFORE}
        \articletitle{\ProbeTitle{STANDARD}First line\\Second line}
        \articletitlecompact{\ProbeTitle{COMPACT}First line\\Second line}
        \ProbeTitle{AFTER}
        Ordinary text.
        \end{document}
        """,
    )
    assert_compiles(result, log_text)
    for mode, leading, size, spread in (
        ("BEFORE", 16.32, 10.95, 1.2),
        ("STANDARD", 26.4, 22, 1),
        ("COMPACT", 19.8, 16, 1),
        ("AFTER", 16.32, 10.95, 1.2),
    ):
        for label, expected in (("LEADING", leading), ("SIZE", size), ("SPREAD", spread)):
            match = re.search(rf"LNP-{mode}-{label}=([\d.]+)", log_text)
            assert match, log_text
            assert float(match.group(1)) == pytest.approx(expected, abs=0.01)


def test_measured_table_defaults_and_local_row_stretch(tmp_path):
    result, log_text = compile_latex(
        tmp_path,
        "measure-table-spacing",
        r"""
        \documentclass[11pt]{article}
        \usepackage{lanepaper}
        \newcommand{\ProbeRow}[1]{%
          \setbox0=\hbox{\begin{tabular}{c}\relax\end{tabular}}%
          \typeout{LNP-#1-ROW=\the\dimexpr\ht0+\dp0\relax}%
          \typeout{LNP-#1-STRETCH=\arraystretch}}
        \begin{document}
        \typeout{LNP-EXTRA=\the\extrarowheight}
        \typeout{LNP-ABOVE=\the\aboverulesep}
        \typeout{LNP-BELOW=\the\belowrulesep}
        \ProbeRow{DEFAULT}
        {\renewcommand{\arraystretch}{0.9}\ProbeRow{LOCAL}}
        \ProbeRow{AFTER}
        Text.
        \end{document}
        """,
    )
    assert_compiles(result, log_text)
    for label, expected in (
        ("EXTRA", 0.0),
        ("ABOVE", 3.96),
        ("BELOW", 4.62),
        ("DEFAULT-ROW", 17.63),
        ("LOCAL-ROW", 14.69),
        ("AFTER-ROW", 17.63),
    ):
        match = re.search(rf"LNP-{label}=([\d.]+)pt", log_text)
        assert match, log_text
        assert float(match.group(1)) == pytest.approx(expected, abs=0.01)
    for label, expected in (("DEFAULT", "1.08"), ("LOCAL", "0.9"), ("AFTER", "1.08")):
        assert f"LNP-{label}-STRETCH={expected}\n" in log_text


def test_measured_footnotes_in_body_title_and_reset(tmp_path):
    result, log_text = compile_latex(
        tmp_path,
        "measure-footnotes",
        r"""
        \documentclass[11pt]{article}
        \usepackage{lanepaper}
        \makeatletter
        \newcommand{\ProbeNote}[1]{%
          \typeout{LNP-#1-SIZE=\f@size}%
          \typeout{LNP-#1-LEADING=\the\baselineskip}%
          \typeout{LNP-#1-LEFT=\the\leftskip}%
          \typeout{LNP-#1-INDENT=\the\parindent}%
          \typeout{LNP-#1-FLOOR=\the\footnotesep}%
          \typeout{LNP-#1-COUNT=\arabic{footnote}}}
        \newcommand{\ProbeRule}[1]{%
          \setbox0=\vbox{\footnoterule}%
          \typeout{LNP-#1-RULE=\the\dimexpr\ht0+\dp0\relax}%
          \typeout{LNP-#1-SKIP=\the\skip\footins}}
        \begin{document}
        \ProbeRule{BODY}
        Body.\footnote{\ProbeNote{BODY}Body note.}
        \clearpage
        \titlefootnotesetup
        \ProbeRule{TITLE}
        Title.\footnote{\ProbeNote{TITLE}Title note.}
        \clearpage
        \titlefootnotereset
        \ProbeRule{RESET}
        Body.\footnote{\ProbeNote{RESET}Body note.}
        \end{document}
        """,
    )
    assert_compiles(result, log_text)
    for mode in ("BODY", "TITLE", "RESET"):
        for label, expected in (
            ("SIZE", 8.5),
            ("LEADING", 12.0),
            ("LEFT", 13.2),
            ("INDENT", 0.0),
            ("FLOOR", 11.7),
            ("RULE", 0.0),
            ("COUNT", 1),
        ):
            match = re.search(rf"LNP-{mode}-{label}=(-?[\d.]+)", log_text)
            assert match, log_text
            assert float(match.group(1)) == pytest.approx(expected, abs=0.01)
        skip = 13.2 if mode == "TITLE" else 26.4
        assert f"LNP-{mode}-SKIP={skip}pt plus 2.0pt minus 1.0pt" in log_text


def test_measured_penalties_are_canonical(tmp_path):
    values = measure(
        tmp_path,
        "measure-penalties",
        [
            ("CLUB", r"\the\clubpenalty"),
            ("WIDOW", r"\the\widowpenalty"),
            ("DISPWIDOW", r"\the\displaywidowpenalty"),
            ("BROKEN", r"\the\brokenpenalty"),
            ("POSTDISP", r"\the\postdisplaypenalty"),
        ],
    )
    assert values["CLUB"] == "10000"
    assert values["WIDOW"] == "10000"
    assert values["DISPWIDOW"] == "10000"
    assert values["BROKEN"] == "2000"
    assert values["POSTDISP"] == "2000"


def test_measured_scriptscript_size_fires(tmp_path):
    # \DeclareMathSizes is keyed to 10.95pt; before the fix it never fired and
    # scriptscript shipped as 6.1pt instead of the declared 6pt.
    result, log_text = compile_latex(
        tmp_path,
        "measure-mathsizes",
        r"""
        \documentclass[11pt]{article}
        \usepackage{lanepaper}
        \begin{document}
        $a_{b_{c}}$
        \makeatletter
        \typeout{LNP_MEASURE-SSFONT=\the\scriptscriptfont0}
        \makeatother
        \end{document}
        """,
    )
    assert_compiles(result, log_text)
    match = re.search(r"LNP_MEASURE-SSFONT=.*n/(\d+(?:\.\d+)?)", log_text)
    assert match, log_text
    assert abs(float(match.group(1)) - 6.0) < 0.001
