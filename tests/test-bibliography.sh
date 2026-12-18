#!/bin/bash
# ==============================================================================
# Bibliography Testing Script
# ==============================================================================
# Purpose: Test full bibliography compilation cycle with biber
# This ensures citations are properly resolved
#
# Usage: ./test-bibliography.sh [tex-file]
# ==============================================================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Directories
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
OUTPUT_DIR="$PROJECT_ROOT/tests/compilation"
LOG_DIR="$OUTPUT_DIR/logs"

# Default test file
TEST_FILE="${1:-$PROJECT_ROOT/tests/fixtures/minimal.tex}"
BASENAME="$(basename "$TEST_FILE" .tex)"
ABS_TEST_FILE="$(cd "$(dirname "$TEST_FILE")" && pwd)/$(basename "$TEST_FILE")"

# Create directories
mkdir -p "$LOG_DIR"

# FIX: the work directory first, so fresh .aux files win; then absolute
# repository paths, so direct runs work from any directory.
# The repository root is left out on purpose: before the first pass the
# work directory has no .aux, .toc or .lof, so LaTeX would read a stale
# same-named file left in the root by a manual build.
export TEXINPUTS=".:$PROJECT_ROOT/lanepaper:$PROJECT_ROOT/demo:${TEXINPUTS:-}"
export BIBINPUTS=".:$PROJECT_ROOT/demo:${BIBINPUTS:-}"

# FIX: compile in a temporary directory removed on exit, so no auxiliary
# file reaches the repository even when a pass fails.
# Resolve to an absolute path: a relative TMPDIR would break the trap.
WORK_DIR="$(cd "$(mktemp -d)" && pwd)"
trap 'rm -rf "$WORK_DIR"' EXIT
cd "$WORK_DIR"

echo -e "${YELLOW}Testing bibliography compilation for: $TEST_FILE${NC}"

# Step 1: First LaTeX compilation
echo "Step 1: Initial LaTeX compilation..."
if pdflatex -interaction=nonstopmode -halt-on-error "$ABS_TEST_FILE" > "$LOG_DIR/${BASENAME}_pass1.log" 2>&1; then
    echo -e "  ${GREEN}✓${NC} First pass successful"
else
    echo -e "  ${RED}✗${NC} First pass failed"
    tail -20 "$LOG_DIR/${BASENAME}_pass1.log"
    exit 1
fi

# Check if .bcf file was created (indicates biblatex is being used)
if [ -f "${BASENAME}.bcf" ]; then
    echo -e "  ${GREEN}✓${NC} Bibliography control file created"
    
    # Step 2: Run biber
    echo "Step 2: Running biber..."
    if biber "$BASENAME" > "$LOG_DIR/${BASENAME}_biber.log" 2>&1; then
        echo -e "  ${GREEN}✓${NC} Biber processing successful"
        
        # Check for biber warnings
        biber_warnings=$(grep -c "WARN" "$LOG_DIR/${BASENAME}_biber.log" || true)
        if [ "$biber_warnings" -gt 0 ]; then
            echo -e "  ${YELLOW}⚠${NC}  Biber warnings: $biber_warnings"
            grep "WARN" "$LOG_DIR/${BASENAME}_biber.log" | head -3 | sed 's/^/    /'
        fi
    else
        echo -e "  ${RED}✗${NC} Biber processing failed"
        tail -20 "$LOG_DIR/${BASENAME}_biber.log"
        exit 1
    fi
else
    echo -e "  ${YELLOW}⚠${NC}  No .bcf file - document may not use biblatex"
fi

# Step 3: Second LaTeX compilation
echo "Step 3: Second LaTeX compilation..."
if pdflatex -interaction=nonstopmode -halt-on-error "$ABS_TEST_FILE" > "$LOG_DIR/${BASENAME}_pass2.log" 2>&1; then
    echo -e "  ${GREEN}✓${NC} Second pass successful"
else
    echo -e "  ${RED}✗${NC} Second pass failed"
    exit 1
fi

# Step 4: Third LaTeX compilation (for final cross-references)
echo "Step 4: Final LaTeX compilation..."
if pdflatex -interaction=nonstopmode -halt-on-error "$ABS_TEST_FILE" > "$LOG_DIR/${BASENAME}_pass3.log" 2>&1; then
    echo -e "  ${GREEN}✓${NC} Final pass successful"
else
    echo -e "  ${RED}✗${NC} Final pass failed"
    exit 1
fi

# Step 5: Check final result
echo -e "\n${YELLOW}Checking final document...${NC}"

# Check for undefined citations
undefined_citations=$(grep -c "Citation.*undefined" "$LOG_DIR/${BASENAME}_pass3.log" || true)
if [ "$undefined_citations" -gt 0 ]; then
    echo -e "  ${RED}✗${NC} Still have undefined citations: $undefined_citations"
    grep "Citation.*undefined" "$LOG_DIR/${BASENAME}_pass3.log" | head -5 | sed 's/^/    /'
    exit 1
else
    echo -e "  ${GREEN}✓${NC} All citations resolved"
fi

# Check for missing references
missing_refs=$(grep -c "Reference.*undefined" "$LOG_DIR/${BASENAME}_pass3.log" || true)
if [ "$missing_refs" -gt 0 ]; then
    echo -e "  ${RED}✗${NC} Undefined references: $missing_refs"
    grep "Reference.*undefined" "$LOG_DIR/${BASENAME}_pass3.log" | head -5 | sed 's/^/    /'
else
    echo -e "  ${GREEN}✓${NC} All references resolved"
fi

# Check page count
if [ -f "${BASENAME}.pdf" ]; then
    # FIX: pdfinfo (poppler) is optional; without it the empty pipeline result
    # tripped `set -e` and the script exited 1 after every check had passed.
    if command -v pdfinfo >/dev/null 2>&1; then
        page_count=$(pdfinfo "${BASENAME}.pdf" 2>/dev/null | grep "Pages:" | awk '{print $2}')
        echo -e "  ${GREEN}✓${NC} PDF created with $page_count pages"
    else
        echo -e "  ${GREEN}✓${NC} PDF created (pdfinfo unavailable, page count skipped)"
    fi

    # Move to output directory
    mv "${BASENAME}.pdf" "$OUTPUT_DIR/"
fi

# Ensure manual biblatex contract emits no package warnings.
if grep -q "Package biblatex Warning" "${LOG_DIR}/${BASENAME}_pass3.log"; then
    echo -e "  ${RED}✗${NC} Manual biblatex contract produced biblatex warnings"
    grep -n "Package biblatex Warning" "${LOG_DIR}/${BASENAME}_pass3.log" | head -5 | sed 's/^/    /'
    exit 1
else
    echo -e "  ${GREEN}✓${NC} Manual biblatex contract is warning-free"
fi

echo -e "\n${GREEN}Bibliography test complete!${NC}"
