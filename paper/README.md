# Paper Draft (`StatuteCert-CN` / `lean-china-law`)

This directory contains the submission-ready LaTeX manuscript for **arXiv** preprint upload and **Springer *Artificial Intelligence and Law*** (traditional subscription route = **\$0 APC**).

## Files
- `main.tex`: Full English manuscript (Abstract, 7 Sections, 3 Tables, 4 High-DPI Figures, Lean 4 theorem listings, error analysis, and responsible disclosure).
- `references.bib`: 16 verified BibTeX citations (zero unverified references).
- `figures/`: Four 300-DPI publication figures generated deterministically by `python tools/network_analysis.py`:
  1. `fig1_interlayer_matrix.png` — 6×6 Multiplex Interlayer Citation Weight Matrix
  2. `fig2_degree_ccdf.png` — Log-Log CCDF of In-Degree & In-Strength with MLE Power-Law Fits
  3. `fig3_robustness_cascade.png` — Schneider Attack Robustness ($R$) & 2-Hop Revision Cascades
  4. `fig4_fault_taxonomy.png` — Audited Fault Taxonomy ($N=650$) & Top-10 Statutory Drift Targets

## Compiling Locally or on Overleaf
1. Upload `paper/main.tex`, `paper/references.bib`, and `paper/figures/*.png` to **Overleaf** (or arXiv source upload), or compile locally with:
   ```bash
   pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
   ```
2. Before submission, replace the placeholder `Author Name` / affiliation / email in `main.tex` lines 42–46 with your real author details, and add the required AI-assistance disclosure note per venue guidelines.
