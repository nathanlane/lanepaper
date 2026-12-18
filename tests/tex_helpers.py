"""Shared compile helpers for the pytest suite.

A plain module, not conftest.py: pytest discourages importing from conftest,
and ``python_files = test_*.py`` keeps this file out of collection.
"""

import os
import subprocess
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def compile_latex(
    tmp_path, name, source, *, engine="pdflatex", halt_on_error=True, timeout=120
):
    """Compile ``source`` as ``name.tex`` in ``tmp_path``; return (result, log)."""
    tex_file = tmp_path / f"{name}.tex"
    tex_file.write_text(textwrap.dedent(source), encoding="utf-8")
    env = os.environ.copy()
    env["TEXINPUTS"] = f".:{ROOT / 'lanepaper'}:{env.get('TEXINPUTS', '')}"
    command = [engine, "-interaction=nonstopmode"]
    if halt_on_error:
        command.append("-halt-on-error")
    result = subprocess.run(
        [*command, tex_file.name],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    log_text = (tmp_path / f"{name}.log").read_text(encoding="utf-8", errors="ignore")
    return result, log_text


def assert_compiles(result, log_text):
    assert result.returncode == 0, result.stdout + result.stderr + log_text
