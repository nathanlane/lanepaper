#!/bin/bash
# Simple LaTeX testing framework
# Designed for ease of use by both newbies and advanced users

set -euo pipefail

# Colors for output (works on most terminals)
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Directories
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
FIXTURES_DIR="$SCRIPT_DIR/fixtures"
LOGS_DIR="$SCRIPT_DIR/compilation/logs"
OUTPUT_DIR="$SCRIPT_DIR/visual/output"

# Create necessary directories
mkdir -p "$LOGS_DIR" "$OUTPUT_DIR"

# Test results
PASSED=0
FAILED=0

# Simple logging
log_pass() {
    echo -e "${GREEN}✓${NC} $1"
    PASSED=$((PASSED + 1))
}

log_fail() {
    echo -e "${RED}✗${NC} $1"
    FAILED=$((FAILED + 1))
}

log_info() {
    echo -e "${YELLOW}→${NC} $1"
}

# Test a single LaTeX file
test_latex_file() {
    local tex_file="$1"
    local basename
    basename="$(basename "$tex_file" .tex)"
    local log_file="$LOGS_DIR/${basename}.log"
    local pdf_output="$OUTPUT_DIR/${basename}.pdf"
    local abs_tex
    abs_tex="$(cd "$(dirname "$tex_file")" && pwd)/$(basename "$tex_file")"
    # FIX: compile in a fresh directory so auxiliary files never reach the
    # repository; main() removes WORK_DIR on exit, even after a failure.
    local run_dir
    run_dir="$(mktemp -d "$WORK_DIR/run.XXXXXX")"

    log_info "Testing $basename..."

    # FIX: a failed or empty compilation must never leave a previous result
    # looking like the output from this run.
    if ! rm -f -- "$pdf_output"; then
        log_fail "  Could not remove previous PDF"
        return 1
    fi

    # Test 1: Basic compilation
    if (cd "$run_dir" && pdflatex -interaction=nonstopmode -halt-on-error \
        "$abs_tex") > "$log_file" 2>&1; then
        # FIX: Run a second pass so hyperref/rerunfilecheck warnings settle.
        if ! (cd "$run_dir" && pdflatex -interaction=nonstopmode \
            -halt-on-error "$abs_tex") > "$log_file" 2>&1; then
            log_fail "  Compilation failed on second pass (see $log_file)"
            return 1
        fi
        log_pass "  Compilation successful"

    else
        log_fail "  Compilation failed (see $log_file)"
        return 1
    fi

    # Test 2: Check for warnings (excluding expected ones)
    # FIX: filter once instead of repeating the exclusion pipeline.
    local warnings
    warnings="$(grep -E "(Warning|Error)" "$log_file" \
        | grep -v -E 'Citation.*undefined|Empty bibliography|There were undefined references|File.*out.*has changed|Please.*re.*run.*Biber|Command \\showhyphens|Reference.*undefined|Label.*may have changed' \
        || true)"
    if [ -n "$warnings" ]; then
        log_fail "  Found warnings in log"
        echo "    Warnings:"
        printf '%s\n' "$warnings" | head -5 | sed 's/^/    /'
    else
        log_pass "  No unexpected warnings found"
    fi

    # Test 3: Require a new PDF before publishing the fixture output.
    if [ -f "$run_dir/${basename}.pdf" ] &&
        mv -- "$run_dir/${basename}.pdf" "$pdf_output"; then
        log_pass "  PDF created successfully"
    else
        log_fail "  PDF not created or could not be moved from this compilation"
    fi

    return 0
}

# Main test runner
main() {
    echo "🧪 LaTeX Testing Framework"
    echo "========================="
    echo
    
    # Check for pdflatex
    if ! command -v pdflatex &> /dev/null; then
        echo -e "${RED}Error: pdflatex not found. Please install a TeX distribution.${NC}"
        exit 1
    fi

    # FIX: export search paths once: the run directory first, so fresh .aux
    # files win, then absolute repository paths for the package and demo.
    # The repository root is left out on purpose: before the first pass the
    # work directory has no .aux, .toc or .lof, so LaTeX would read a stale
    # same-named file left in the root by a manual build.
    export TEXINPUTS=".:$PROJECT_ROOT/lanepaper:$PROJECT_ROOT/demo:${TEXINPUTS:-}"
    export BIBINPUTS=".:$PROJECT_ROOT/demo:${BIBINPUTS:-}"

    WORK_DIR="$(mktemp -d)"
    trap 'rm -rf "$WORK_DIR"' EXIT

    # FIX: Honor explicit fixture arguments for quick regression runs.
    local fixtures=()
    if [ "$#" -gt 0 ]; then
        for fixture_arg in "$@"; do
            if [ ! -f "$fixture_arg" ]; then
                echo -e "${RED}Error: fixture not found: $fixture_arg${NC}"
                exit 1
            fi
            fixtures+=("$fixture_arg")
        done
    else
        while IFS= read -r fixture; do
            fixtures+=("$fixture")
        done < <(find "$FIXTURES_DIR" -name "*.tex" -type f | sort)
    fi

    if [ ${#fixtures[@]} -eq 0 ]; then
        echo -e "${YELLOW}No test fixtures found in $FIXTURES_DIR${NC}"
        exit 0
    fi

    # A full sweep discards generated outputs from fixtures that no longer
    # exist. A targeted run leaves other fixtures' output available.
    if [ "$#" -eq 0 ]; then
        rm -f -- "$LOGS_DIR"/*.log "$OUTPUT_DIR"/*.pdf
    fi
    
    echo "Found ${#fixtures[@]} test files"
    echo
    
    # Test each fixture
    for fixture in "${fixtures[@]}"; do
        test_latex_file "$fixture" || true
        echo
    done

    # Summary
    echo "Test Summary"
    echo "============"
    echo -e "Passed: ${GREEN}$PASSED${NC}"
    echo -e "Failed: ${RED}$FAILED${NC}"
    
    if [ $FAILED -gt 0 ]; then
        echo
        echo -e "${RED}Some tests failed. Check the log files in:${NC}"
        echo "  $LOGS_DIR"
        exit 1
    else
        echo
        echo -e "${GREEN}All tests passed! 🎉${NC}"
        echo
        echo "Visual outputs available in:"
        echo "  $OUTPUT_DIR"
    fi
}

# Run tests
main "$@"
