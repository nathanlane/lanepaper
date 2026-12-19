import os
import re
import subprocess
from pathlib import Path

import pytest

from check_privacy import LOCAL_AGENT_FILE, LOCAL_REPORTS


ROOT = Path(__file__).resolve().parents[1]
ACTIVE_SOURCE_SUFFIXES = (".tex", ".sty", ".sh", ".py")


def run_git(args):
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def tracked_active_source_files():
    result = run_git(["ls-files"])
    for rel_path in result.stdout.splitlines():
        path = ROOT / rel_path
        if rel_path.startswith(("archive/", "docs/archive/")):
            continue
        # FIX (#29): Intentional deletions remain in git ls-files until commit.
        if not path.is_file():
            continue
        if rel_path == "Makefile" or rel_path.endswith(ACTIVE_SOURCE_SUFFIXES):
            yield rel_path, path


def test_no_unresolved_merge_markers_in_active_sources():
    marker_re = re.compile(r"^(<{7}|={7}|>{7})", re.MULTILINE)
    offenders = []
    for rel_path, path in tracked_active_source_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        if marker_re.search(text):
            offenders.append(rel_path)
    assert offenders == []


def test_makefile_exposes_one_target_per_job():
    """Issue #51: the aliases were deleted, not turned into forwarders.

    Four targets used to run the tests and nobody could tell which one CI
    used. The set is asserted exactly, so a convenience alias cannot creep
    back in unnoticed -- adding a genuinely new job means updating this list
    on purpose.
    """
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    declared = set(re.findall(r"^\.PHONY:\s*(\S+)", makefile, re.MULTILINE))
    assert declared == {
        "build",
        "lint",
        "test",
        "clean",
        "install",
        "uninstall",
        "ctan",
        "help",
    }
    # AGENTS.md gates these two by name.
    for target in ("build", "lint"):
        assert re.search(rf"^{target}:", makefile, re.MULTILINE), target


def test_required_shell_harnesses_are_executable():
    rel_paths = [
        "tests/run-tests.sh",
        "tests/test-bibliography.sh",
    ]
    non_executable = [
        rel_path
        for rel_path in rel_paths
        if not os.access(ROOT / rel_path, os.X_OK)
    ]
    assert non_executable == []


@pytest.mark.parametrize("full_run", [False, True])
def test_fixture_harness_requires_fresh_pdf(tmp_path, full_run):
    tests_dir = tmp_path / "tests"
    fixtures = tests_dir / "fixtures"
    output = tests_dir / "visual" / "output"
    logs = tests_dir / "compilation" / "logs"
    for directory in (fixtures, output, logs):
        directory.mkdir(parents=True)
    runner = tests_dir / "run-tests.sh"
    runner.write_bytes((ROOT / "tests" / "run-tests.sh").read_bytes())
    fixture = fixtures / "probe.tex"
    fixture.write_text("\\documentclass{article}\n", encoding="utf-8")
    previous_pdf = output / "probe.pdf"
    previous_pdf.write_bytes(b"stale fixture output")
    other_pdf = output / "removed.pdf"
    other_log = logs / "removed.log"
    for path in (other_pdf, other_log):
        path.write_bytes(b"unrelated generated output")

    # A compiler that reports success without creating a PDF reproduced the
    # false pass before the runner checked the fresh compilation directory.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    compiler = bin_dir / "pdflatex"
    compiler.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    compiler.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = str(bin_dir) + os.pathsep + env["PATH"]
    command = ["bash", str(runner)]
    if not full_run:
        command.append(str(fixture))
    result = subprocess.run(
        command, cwd=tmp_path, env=env, capture_output=True, text=True
    )

    assert result.returncode != 0
    assert "PDF not created" in result.stdout
    assert not previous_pdf.exists()
    assert other_pdf.exists() == (not full_run)
    assert other_log.exists() == (not full_run)


def test_root_changelog_exists():
    assert (ROOT / "CHANGELOG.md").is_file()


def test_active_build_inputs_do_not_use_removed_package_names():
    # Two generations of retired names: the pre-2025 path-based layout, and
    # the package names and the five competing macro prefixes retired by the
    # lanepaper rename (#46). Spelling any of them literally here would make
    # this file match its own pattern.
    # Each fragment is built by concatenation so this file never contains a
    # literal that matches its own pattern.
    legacy_path = "paper/" + "paperstyle"
    legacy_file = "paperstyle" + r"\.sty"
    legacy_pkg = r"\b" + "llt" + r"[a-z]+"
    legacy_prefix = r"\\(" + "llt" + r"|paper|paperstyle)@"
    stale_re = re.compile(
        "|".join([legacy_path, legacy_file, legacy_pkg, legacy_prefix]),
        re.IGNORECASE,
    )
    offenders = []
    for rel_path, path in tracked_active_source_files():
        if rel_path.startswith(("docs/", "archive/")):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if stale_re.search(text):
            offenders.append(rel_path)
    assert offenders == []


def test_every_package_sty_carries_an_lppl_header():
    # CTAN review requires a per-file license statement; LICENSE at the repo
    # root is not sufficient. A new module must not be able to skip this.
    required = (
        "LaTeX Project Public License",
        "maintenance status `maintained'",
        "The Current Maintainer of this work is Nathan Lane.",
    )
    sty_files = sorted((ROOT / "lanepaper").glob("*.sty"))
    assert sty_files, "no .sty files found in lanepaper/"
    offenders = []
    for path in sty_files:
        head = path.read_text(encoding="utf-8")[:1200]
        if not all(phrase in head for phrase in required):
            offenders.append(path.name)
    assert offenders == [], f"missing or incomplete LPPL header: {offenders}"


# A `%` starts a comment unless an odd number of backslashes escapes it:
# `\%` is a literal percent, but `\\%` is a line break followed by a comment.
TEX_COMMENT = re.compile(r"(?<!\\)((?:\\\\)*)%.*")


def _strip_tex_comment(line):
    return TEX_COMMENT.sub(r"\1", line)


def _assert_no_makeat(sty_dir):
    sty_files = sorted(sty_dir.glob("*.sty"))
    assert sty_files, f"no .sty files found in {sty_dir}"
    offenders = []
    for path in sty_files:
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            if re.search(r"\\makeat(?:letter|other)", _strip_tex_comment(line)):
                offenders.append(f"{path.name}:{number}")
    assert offenders == [], f"\\makeatletter/\\makeatother in a .sty: {offenders}"


def test_no_makeatletter_or_makeatother_in_package_sty():
    """CONVENTIONS.md section 6: @ is already a letter in a .sty, so a stray
    \\makeatother revokes it for the rest of the file and breaks \\lnp@."""
    _assert_no_makeat(ROOT / "lanepaper")


# The date and version that build.lua's stamping rewrites; the module
# description after them differs per file and is not compared.
PROVIDES_STAMP = re.compile(
    r"\\ProvidesPackage\s*\{[^}]*\}\s*\[(\d{4}/\d{2}/\d{2})\s+v([\w.\-]+)\s"
)


def _assert_stamps_match(sty_dir):
    sty_files = sorted(sty_dir.glob("*.sty"))
    assert sty_files, f"no .sty files found in {sty_dir}"
    stamps, malformed = set(), []
    for path in sty_files:
        lines = path.read_text(encoding="utf-8").splitlines()
        code = "\n".join(_strip_tex_comment(line) for line in lines)
        found = PROVIDES_STAMP.findall(code)
        if len(found) != 1 or code.count("\\ProvidesPackage") != 1:
            malformed.append(path.name)
        stamps.update(found)
    assert malformed == [], f"need exactly one \\ProvidesPackage stamp: {malformed}"
    assert len(stamps) == 1, f"\\ProvidesPackage stamps disagree: {sorted(stamps)}"


def test_providespackage_stamps_match_across_package():
    """CONVENTIONS.md section 11: every module carries the same date+version."""
    _assert_stamps_match(ROOT / "lanepaper")


def _sty_dir(tmp_path, files):
    """Write `files` (name -> source) into a fresh dir; never touch lanepaper/."""
    for name, source in files.items():
        (tmp_path / name).write_text(source, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize(
    "files",
    (
        {},
        {"a.sty": "\\makeatletter\n"},
        {"a.sty": "\\relax\n", "b.sty": "  \\makeatother\n"},
        {"a.sty": "\\% \\makeatother\n"},
    ),
    ids=("empty", "makeatletter", "makeatother", "escaped-percent"),
)
def test_makeat_guard_fires_on_live_code(tmp_path, files):
    with pytest.raises(AssertionError):
        _assert_no_makeat(_sty_dir(tmp_path, files))


@pytest.mark.parametrize(
    "line",
    ("% \\makeatother", "\\relax % \\makeatother", "\\\\% \\makeatother"),
    ids=("full-line", "inline", "after-linebreak"),
)
def test_makeat_guard_ignores_comments(tmp_path, line):
    _assert_no_makeat(_sty_dir(tmp_path, {"a.sty": line + "\n"}))


def _provides(name, date="2026/08/31", version="3.0.0"):
    return f"\\ProvidesPackage{{{name}}}[{date} v{version} Module {name}]\n"


@pytest.mark.parametrize(
    "files",
    (
        {},
        {"a.sty": _provides("a"), "b.sty": "\\relax\n"},
        {"a.sty": _provides("a"), "b.sty": _provides("b") + _provides("b")},
        {"a.sty": _provides("a"), "b.sty": _provides("b", date="2026/09/01")},
        {"a.sty": _provides("a"), "b.sty": _provides("b", version="3.0.1")},
    ),
    ids=("empty", "missing", "twice", "date-mismatch", "version-mismatch"),
)
def test_stamp_guard_fires_on_drift(tmp_path, files):
    with pytest.raises(AssertionError):
        _assert_stamps_match(_sty_dir(tmp_path, files))


def test_stamp_guard_ignores_commented_stamps(tmp_path):
    old = "% " + _provides("b", date="2020/01/01", version="0.1.0")
    files = {"a.sty": _provides("a"), "b.sty": old + _provides("b")}
    _assert_stamps_match(_sty_dir(tmp_path, files))


def test_package_uses_the_latex2e_hook_system_not_atbegindocument():
    """#56: hooks, not \\AtBeginDocument.

    \\AtBeginDocument runs its callbacks in registration order, which made
    precedence an accident of file layout. That bit once for real: deferring the
    cleveref block in #48 inverted a \\crefname precedence that had held for a
    year, and only raster comparison caught it. Package hooks remove the class
    of bug -- they fire when the package loads, in either order, and never fire
    if it is absent.
    """
    offenders = []
    for path in sorted((ROOT / "lanepaper").glob("*.sty")):
        for number, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            stripped = line.lstrip()
            if stripped.startswith("%"):
                continue
            if "\\AtBegin" + "Document{" in stripped:
                offenders.append(f"{path.name}:{number}")
    assert offenders == [], (
        "use \\AddToHook{begindocument} or a package hook instead: " f"{offenders}"
    )


def test_configure_if_loaded_uses_package_hooks():
    """The configure-if-loaded packages are wired to their load hooks.

    A package hook fires whether the document loads the package before or after
    this one, and not at all when it is absent -- which is exactly the
    configure-if-loaded contract from ADR-0003.

    v3 drops cleveref, appendix, and biblatex from this set: their behavior is
    fully document-owned (ADR-0003 rule 3).
    """
    source = (ROOT / "lanepaper" / "lanepaper.sty").read_text(encoding="utf-8")
    for package in ("hyperref", "longtable"):
        assert f"\\AddToHook{{package/{package}/after}}" in source, package
    for package in ("cleveref", "appendix", "biblatex"):
        assert f"\\AddToHook{{package/{package}/after}}" not in source, package


def test_entry_points_require_a_format_new_enough_for_hooks():
    """\\AddToHook is format-native from 2020-10-01; the floor must say so."""
    source = (ROOT / "lanepaper" / "lanepaper.sty").read_text(encoding="utf-8")
    assert "\\NeedsTeXFormat{LaTeX2e}[2020/10/01]" in source


def test_build_lua_declares_no_test_files():
    """ADR-0002: l3build packages, pytest tests. Nothing declares test files.

    This is the one part of build.lua that is easy to undo by accident -- an
    l3build default, or a copied config, quietly reintroduces log-diffing and
    the `ctan` target starts gating releases on `.tlg` files that do not exist.
    """
    source = (ROOT / "build.lua").read_text(encoding="utf-8")
    for name in ("checkfiles", "checkengines", "typesetfiles", "unpackfiles"):
        assert re.search(rf"^{name}\s*=\s*\{{\s*\}}\s*$", source, re.M), name


def test_build_lua_stamps_versions_where_the_package_keeps_them():
    """`l3build tag` is only useful if it rewrites the real version strings.

    Every version in the package lives in a \\ProvidesPackage optional
    argument and nowhere else, so tagfiles must reach the .sty files and
    update_tag must target that macro.
    """
    source = (ROOT / "build.lua").read_text(encoding="utf-8")
    assert re.search(r"^tagfiles\s*=\s*\{\"\*\.sty\"\}", source, re.M)
    assert "\\\\ProvidesPackage" in source


def test_every_relative_markdown_link_resolves():
    """Issue #52: consolidation deletes documents other documents link to.

    `CHANGELOG.md` is exempt because its entries are a historical record --
    several point at files that have since been deleted, and rewriting past
    entries to keep the links green would falsify the record. `docs/handoff/`
    and `docs/archive/` are working and historical material, not published
    documentation.

    Link targets inside code fences and inline code are skipped: LaTeX like
    `\\mathcal{L}[f](s)` reads as a markdown link otherwise.
    """
    link = re.compile(r"\[[^\]]*\]\(([^)\s#]+)(?:#[^)]*)?\)")
    fence = re.compile(r"^\s*(```|~~~)")
    broken = []
    for rel in run_git(["ls-files", "*.md"]).stdout.split():
        if rel == "CHANGELOG.md" or rel.startswith(("docs/handoff/", "docs/archive/")):
            continue
        path = ROOT / rel
        # %% FIX (#88): Deleted tracked Markdown files must not block pre-commit checks.
        if not path.is_file():
            continue
        in_fence = False
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if fence.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for target in link.findall(re.sub(r"`[^`]*`", "", line)):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                if not (path.parent / target).resolve().exists():
                    broken.append(f"{rel}:{number} -> {target}")
    assert broken == []


def test_every_referenced_documentation_path_exists():
    """Any file that names a .md path must name one that exists.

    The link guard above only sees markdown link syntax, and it strips inline
    code first so that LaTeX like `\\mathcal{L}[f](s)` is not read as a link.
    That leaves two blind spots, and issue #52's consolidation walked into
    both: documentation paths written inside backticks rather than as links,
    and paths named in `.sty`, `.py`, `.sh` and `.tex` comments. Eighteen dead
    references survived the consolidation because nothing checked them.

    `docs/adr/` is exempt for the same reason as `CHANGELOG.md`: an accepted
    ADR is a record, and two of them deliberately cite files that issue #52
    deleted, annotated as such.

    The privacy check names forbidden documentation files whose absence is
    required. Exempt only those exact denylist entries in that checker.

    A path resolves if it is found relative to the citing file or to the
    repository root -- code comments use repo-relative paths, markdown mostly
    uses file-relative ones.
    """
    # Bare word ending in .md, allowing directories. Excludes globs (*.md),
    # URLs, and escaped LaTeX underscores.
    reference = re.compile(r"(?<![\w*/.-])((?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.md)\b")
    skip_suffixes = (".md",) + ACTIVE_SOURCE_SUFFIXES
    missing = []
    for rel in run_git(["ls-files"]).stdout.splitlines():
        if not rel.endswith(skip_suffixes):
            continue
        # Historical records legitimately name files that were later deleted.
        if rel == "CHANGELOG.md" or rel.startswith(("docs/handoff/", "docs/adr/")):
            continue
        path = ROOT / rel
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if "http://" in line or "https://" in line:
                continue
            # LaTeX escapes underscores, so API\_REFERENCE.md must be unescaped
            # before it can be matched against a real filename.
            line = line.replace("\\_", "_")
            for target in reference.findall(line):
                if rel == "tests/check_privacy.py" and target.encode() in (
                    LOCAL_REPORTS | {LOCAL_AGENT_FILE}
                ):
                    continue
                if (path.parent / target).exists() or (ROOT / target).exists():
                    continue
                missing.append(f"{rel}:{number} -> {target}")
    assert missing == []


def _api_reference_duplicates(text):
    """Issue #74: commands in API_REFERENCE.md live either under a `####`
    heading or in a table row, never both and never twice. Returns the
    duplicated command names, counting both representations as one pool.
    Adjacent rows of one table may repeat a name -- those are argument
    variants of a single entry (\\textcite{key} / \\textcite[45]{key}).
    Code fences are skipped so example markdown cannot register commands.
    """
    heading = re.compile(r"^####\s+`(\\[a-zA-Z]+)")
    row = re.compile(r"^\|\s*`(\\[a-zA-Z]+)")
    fence = re.compile(r"^\s*(```|~~~)")
    seen, duplicates = {}, []
    in_fence = False
    table_id = 0
    in_table = False
    for line in text.splitlines():
        if fence.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        is_row = line.lstrip().startswith("|")
        if is_row and not in_table:
            table_id += 1
        in_table = is_row
        m = heading.match(line) or row.match(line)
        if m:
            name = m.group(1)
            where = table_id if is_row else None
            if name in seen and not (is_row and seen[name] == where):
                duplicates.append(name)
            seen[name] = where
    return duplicates


def test_api_reference_documents_each_command_once():
    """Issue #74: the #52 fold deduplicated on `####` headings only, so four
    commands documented in table rows were appended again as headings."""
    text = (ROOT / "API_REFERENCE.md").read_text(encoding="utf-8")
    assert _api_reference_duplicates(text) == []


def test_api_reference_duplicate_guard_sees_both_representations():
    """Issue #74 mutation check: the guard must fire when a known-good entry
    is duplicated as a second heading, in a second table, or across the two
    representations -- the blind spot that let #52's duplicates in. Variant
    rows inside one table are a single entry and must not fire."""
    twice_as_headings = "#### `\\emdash`\ntext\n#### `\\emdash`\n"
    same_table_variants = "| `\\emdash{a}` | x |\n| `\\emdash[b]{a}` | y |\n"
    separate_tables = "| `\\emdash` | x |\n\ntext\n\n| `\\emdash` | y |\n"
    across = "#### `\\emdash`\ntext\n| `\\emdash` | x |\n"
    fenced = "#### `\\emdash`\n```\n#### `\\emdash`\n```\n"
    assert _api_reference_duplicates(twice_as_headings) == ["\\emdash"]
    assert _api_reference_duplicates(same_table_variants) == []
    assert _api_reference_duplicates(separate_tables) == ["\\emdash"]
    assert _api_reference_duplicates(across) == ["\\emdash"]
    assert _api_reference_duplicates(fenced) == []


def test_api_reference_heading_text_is_unique():
    """Issue #74: five module documents folded into API_REFERENCE.md carried
    generic subheadings ("Basic Usage" x4); markdown auto-anchors collide and
    resolve position-dependently, so any repeat silently breaks links."""
    fence = re.compile(r"^\s*(```|~~~)")
    seen, repeats = set(), []
    in_fence = False
    for line in (ROOT / "API_REFERENCE.md").read_text(encoding="utf-8").splitlines():
        if fence.match(line):
            in_fence = not in_fence
            continue
        if in_fence or not line.startswith("#### "):
            continue
        text = line[5:].strip()
        if text in seen:
            repeats.append(text)
        seen.add(text)
    assert repeats == []
