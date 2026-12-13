# Makefile for LaTeX paper compilation
# Isocolon and comparative construal

# Configuration
LATEX = xelatex
BIBER = biber
MAIN = isocolon-and-comparative-construal
OUTDIR = .

# Targets
.PHONY: all clean distclean view rst-signal-app rst-signal-judgments antithesis-app antithesis-codes round2-codes policy-check install-hooks help

# Default target: build the PDF
all: $(MAIN).pdf

# Full build sequence with bibliography
$(MAIN).pdf: $(MAIN).tex references.bib
	@echo "==> First LaTeX pass..."
	$(LATEX) -output-directory=$(OUTDIR) $(MAIN).tex
	@echo "==> Running Biber..."
	$(BIBER) $(MAIN)
	@echo "==> Second LaTeX pass..."
	$(LATEX) -output-directory=$(OUTDIR) $(MAIN).tex
	@echo "==> Third LaTeX pass (finalizing)..."
	$(LATEX) -output-directory=$(OUTDIR) $(MAIN).tex
	@echo "==> Build complete: $(MAIN).pdf"

# Quick build (single pass, no bibliography update)
quick: $(MAIN).tex
	@echo "==> Quick build (single pass)..."
	$(LATEX) -output-directory=$(OUTDIR) $(MAIN).tex

# Use LuaLaTeX instead of XeLaTeX (not recommended - breaks PDF text layer)
lualatex: LATEX = lualatex
lualatex: all

# Clean build artifacts (keep PDF)
clean:
	@echo "==> Cleaning build artifacts..."
	rm -f $(MAIN).aux $(MAIN).bbl $(MAIN).bcf $(MAIN).blg $(MAIN).log
	rm -f $(MAIN).out $(MAIN).run.xml $(MAIN).toc $(MAIN).fdb_latexmk
	rm -f $(MAIN).fls $(MAIN).synctex.gz
	@echo "==> Clean complete"

# Clean everything including PDF
distclean: clean
	@echo "==> Removing PDF..."
	rm -f $(MAIN).pdf
	@echo "==> Deep clean complete"

# Open PDF viewer (macOS)
view: $(MAIN).pdf
	@echo "==> Opening PDF..."
	open $(MAIN).pdf

# Build the offline RST-SC signal-label judgment interface
rst-signal-app:
	@echo "==> Building RST-SC signal-crosswalk app..."
	python3 scripts/build_rst_signal_judgment_app.py

# Merge downloaded RST-SC signal-label judgment responses
rst-signal-judgments:
	@echo "==> Ingesting RST-SC signal-crosswalk responses..."
	python3 scripts/ingest_rst_signal_judgments.py

# Build the antithesis calibration coding page from the public GUM/GENTLE release
antithesis-app:
	@echo "==> Building antithesis coding page..."
	python3 scripts/build_antithesis_coding_app.py

# Merge pasted antithesis coding returns saved in rater_app/responses/antithesis/
antithesis-codes:
	@echo "==> Ingesting antithesis coding returns..."
	python3 scripts/ingest_antithesis_codes.py

# Validate and merge round-2 coding returns saved in rater_app/responses/round2/
# (reads only item ids and batches from the key; joins nothing to labels or scores)
round2-codes:
	@echo "==> Validating round-2 coding returns..."
	python3 scripts/ingest_round2_codes.py

# Check that tracked and unignored files do not contain likely restricted data
policy-check:
	@echo "==> Checking restricted-data policy..."
	python3 scripts/check_restricted_data.py

# Install local git hooks for this checkout
install-hooks:
	@echo "==> Installing git hooks..."
	mkdir -p .git/hooks
	cp .githooks/pre-commit .git/hooks/pre-commit
	chmod +x .git/hooks/pre-commit
	@echo "==> Hooks installed"

# Show available targets
help:
	@echo "Available targets:"
	@echo "  make          - Build PDF with full bibliography (default)"
	@echo "  make quick    - Quick build (single pass, no bib update)"
	@echo "  make lualatex - Build using LuaLaTeX (not recommended)"
	@echo "  make clean    - Remove build artifacts (keep PDF)"
	@echo "  make distclean- Remove everything including PDF"
	@echo "  make view     - Open PDF (macOS only)"
	@echo "  make rst-signal-app - Build offline RST-SC signal-crosswalk app"
	@echo "  make rst-signal-judgments - Merge downloaded signal-crosswalk responses"
	@echo "  make antithesis-app - Build antithesis calibration coding page"
	@echo "  make antithesis-codes - Merge pasted antithesis coding returns"
	@echo "  make round2-codes - Validate and merge round-2 coding returns"
	@echo "  make policy-check - Check for restricted-data leakage"
	@echo "  make install-hooks - Install local git hooks"
	@echo "  make help     - Show this help message"
