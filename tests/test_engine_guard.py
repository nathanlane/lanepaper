"""The package is pdfLaTeX-only and must say so in one message (issue #54).

Two levels of assertion. The static tests pin the guard's presence and shape so
it cannot be dropped by a refactor. The functional tests actually run XeLaTeX
and LuaLaTeX, because the thing worth protecting is not that the source
contains a guard but that a wrong-engine run emits one clear package-owned
message and stops before producing a PDF. Engine setup may fail earlier too.
"""

import shutil

import pytest

from tex_helpers import ROOT, compile_latex

# The one surface a user is told to load. v3 (issue #85) deleted the other
# two entry points, so the guard has exactly one place to be. Every other .sty
# is an internal module reached only through lanepaper.
ENTRY_POINTS = ("lanepaper",)

OTHER_ENGINES = ("xelatex", "lualatex")


def _source(package):
    return (ROOT / "lanepaper" / f"{package}.sty").read_text(encoding="utf-8")


@pytest.mark.parametrize("package", ENTRY_POINTS)
def test_entry_point_declares_the_engine_guard(package):
    source = _source(package)
    assert "\\RequirePackage{iftex}" in source
    assert "\\ifpdftex\\else" in source
    # \PackageError is what names the package. iftex's own \RequirePDFTeX
    # prints "pdfTeX is required to compile this document" without saying
    # which package wanted it, which is the whole point of the message.
    assert f"\\PackageError{{{package}}}" in source


def test_main_package_declares_the_format():
    assert "\\NeedsTeXFormat{LaTeX2e}" in _source("lanepaper")


def _run(engine, tmp_path, package):
    # FIX: no -halt-on-error, so a wrong-engine run proves the guard itself
    # stops compilation rather than the command-line flag.
    _, log_text = compile_latex(
        tmp_path,
        "guard",
        rf"""
        \documentclass[11pt]{{article}}
        \usepackage{{{package}}}
        \begin{{document}}
        ok
        \end{{document}}
        """,
        engine=engine,
        halt_on_error=False,
        timeout=180,
    )
    return log_text


@pytest.mark.parametrize("engine", OTHER_ENGINES)
@pytest.mark.parametrize("package", ENTRY_POINTS)
def test_non_pdftex_engines_fail_with_clear_package_message(engine, tmp_path, package):
    if shutil.which(engine) is None:
        pytest.skip(f"{engine} not installed")
    log_text = _run(engine, tmp_path, package)
    errors = [line for line in log_text.splitlines() if line.startswith("! ")]
    # FIX: engine/font setup can fail before package loading; assert only the
    # Lanepaper-owned error, not the global error count. No PDF proves that the
    # package error is a hard stop rather than a recoverable warning cascade.
    package_errors = [line for line in errors if f"Package {package} Error" in line]
    assert len(package_errors) == 1, f"expected one package error, got {errors}"
    assert "pdfTeX is required" in package_errors[0]
    assert not (tmp_path / "guard.pdf").exists()


@pytest.mark.parametrize("package", ENTRY_POINTS)
def test_pdflatex_is_unaffected_by_the_guard(tmp_path, package):
    log_text = _run("pdflatex", tmp_path, package)
    errors = [line for line in log_text.splitlines() if line.startswith("! ")]
    assert errors == []
    assert (tmp_path / "guard.pdf").exists()
