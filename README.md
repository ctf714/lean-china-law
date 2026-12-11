# lean-china-law

**Mechanized Formal Verification & Machine-Verified Multiplex Citation Network for the Statutory Law of the People's Republic of China (in Pure Lean 4)**

[![CI](https://github.com/ctf714/lean-china-law/actions/workflows/ci.yml/badge.svg)](https://github.com/ctf714/lean-china-law/actions/workflows/ci.yml)
![Lean 4.36.0](https://img.shields.io/badge/Lean-4.36.0-blue)
![Zero Sorry](https://img.shields.io/badge/sorry-0-brightgreen)
![STANDARDS.md](https://img.shields.io/badge/awesome--formal--law-STANDARDS%200.1-purple)
![License](https://img.shields.io/badge/License-MIT%20%2F%20CC0--1.0-lightgrey)

`lean-china-law` compiles PRC statutory corpora from [`lexifina/china-law`](https://github.com/lexifina/china-law) into **pure Lean 4** (zero Mathlib, zero `sorry`, zero `native_decide`, standard axioms only) to mechanically verify cross-tier references, formalize China's non-total statutory hierarchy under the **PRC Legislation Law (`《中华人民共和国立法法》`, 2023)**, verify exact-integer numerical rules, and export a **machine-verified multiplex statutory citation network** compliant with [`lexifina/awesome-formal-law` (`STANDARDS.md` draft 0.1)](https://github.com/lexifina/awesome-formal-law).

---

## Key Highlights (`v0.1` Verified Baseline)

| Metric | Verified Value |
| :--- | ---: |
| Statutory acts modeled (in force + 9 repealed civil stubs) | **31** (22 in force + 9 stubs) |
| Statutory articles (`条`, incl. Criminal Law `之一/之二` extensions) | **3,112** |
| Subdivisions indexed (implicit `款`, explicit `项/目`) | **6,273** |
| Cross-references proved live by Lean 4 kernel (`decide`) | **1,026** |
| Core & domain mechanized theorems audited via `#print axioms` | **21+** |
| Forbidden escape hatches (`sorry` / `native_decide` / custom `axiom`) | **0** |

### Core Technical Contributions

1. **PRC Legislation Law (`《立法法》` 2023) Partial-Order Resolution & Escalation Calculus (`Logic/Kernel/Hierarchy.lean`)**:
   - Strictly generalizes total-order rank canons: proves that China's normative hierarchy is a **strict partial order (non-total)** (`deptRule` vs. `provincialLocalReg` are mutually incomparable under Art. 106(2)), and proves **order-invariance (`resolveClash_symm`)** and **mandatory institutional adjudication soundness** for Arts. 98–110 (including Art. 105 same-organ *new general vs. old special* escalation).
2. **Deterministic Chinese Statutory Compiler (`tools/cn_parser.py` → `tools/gen_lean.py`)**:
   - Handles PRC-specific drafting syntax with **0 LLM tokens**: Chinese numerals + amendment extensions (`第133条之一.md`), **unnumbered implicit paragraphs (`款`) with attached explicit items (`（一）`)**, relative citations (`前款` / `前两款` / `本条第X款`), bare-title citations common in SPC judicial interpretations (`民法典第一百四十二条第一款`), and chained lists (`第X条、第Y条`).
   - Enforces strict **closed-world discipline**: out-of-scope external acts are counted transparently rather than falsely flagged as dangling citations.
3. **Exact-Integer Numerical & Grid Soundness Verification (`Logic/Labor/`)**:
   - **Art. 19 Probation Grid (`Logic/Labor/Probation.lean`)**: Exhaustive finite-grid soundness proof (`gridSound`) across all statutory boundary points (`<3m`, `3–12m`, `12–36m`, `≥36m`, open-ended, task-based).
   - **Art. 47 High-Earner Statutory Cliff (`Logic/Labor/Severance.lean`)**: Machine-proved exact-integer counterexample showing that at 15 years tenure (`localAvgWage = 10,000 RMB`), earning **¥0.01 above 3× average wage** triggers Art. 47(2)'s 12-year cap and drops statutory severance from **¥450,000.00 → ¥360,000.00 (-20%)**.
4. **Low-Token Neuro-Symbolic Legal IR Pipeline (`tools/ir_pipeline.py`)**:
   - Zero-token rule pre-filter + compact JSON Legal IR schema + OpenAI-compatible client (DeepSeek / Qwen / Gemini Flash / Ollama) + dual-model consensus merging (`consensus_merge`) + deterministic Lean 4 compilation with kernel-checked grounding (`CnLaw.Generated.all_norms_grounded`).
5. **Machine-Verified Multiplex Citation Network (`results/multiplex_graph.{json,graphml}` & `results/multiplex_viz.html`)**:
   - Exports a kernel-verified multi-tier directed weighted network ready for NetworkX / PyTorch Geometric / Gephi, plus a zero-dependency interactive HTML visualization with simulated repeal-shock cascade inspection.

---

## Repository Layout

```text
├── CnLaw/
│   ├── Kernel/{Basic,Fault,Norm}.lean      # PRC statutory AST, STANDARDS.md faults, deontic norms
│   └── Generated/{Acts,Refs,Faults,Norms,Corpus}.lean
├── Logic/
│   ├── Kernel/{Sound,Hierarchy,Grid}.lean  # Sound-law theory, 《立法法》 partial-order calculus, finite grid
│   └── Labor/{Probation,Severance,HierarchyCases}.lean
├── tools/
│   ├── fetch_corpus.py                     # Sparse-checkout pinned lexifina/china-law snapshot
│   ├── cn_parser.py                        # Zero-token Chinese statutory parser & citation extractor
│   ├── gen_lean.py                         # Deterministic Lean 4 module generator
│   ├── ir_pipeline.py                      # Low-token JSON Legal IR extractor & Lean compiler
│   ├── export_results.py                   # STANDARDS.md faults + multiplex GraphML/JSON exporter
│   ├── build_viz.py                        # Zero-dependency interactive HTML network visualization
│   └── audit.py                            # Zero-sorry / zero-native_decide / #print axioms auditor
├── results/
│   ├── faults.{csv,jsonl}                  # STANDARDS.md §4 fault tables
│   ├── summary.json                        # Counts by family, kind, and epistemic basis
│   ├── checked-sample.csv                  # Stratified manual precision audit template (§5)
│   ├── multiplex_graph.{json,graphml}      # Machine-verified multiplex statutory network
│   └── multiplex_viz.html                  # Interactive browser visualization (double-click to open)
├── formalisation.json                      # STANDARDS.md §1 project descriptor
├── REPORT.md                               # Auto-generated empirical audit & network report
└── REPRODUCE.md                            # Step-by-step build & regeneration guide
```

---

## Quick Verification

```bash
# 1. Build all Lean 4 proofs (zero Mathlib, ~40s on first run)
lake build

# 2. Verify zero sorry, zero native_decide, standard axioms only
python tools/audit.py

# 3. Run Python parser & IR pipeline unit tests
pytest tests/ -v
```

See [REPRODUCE.md](REPRODUCE.md) for full upstream corpus regeneration instructions, and [REPORT.md](REPORT.md) for complete Phase 1 verification metrics.

## License

- **Code** (`CnLaw/`, `Logic/`, `tools/`, `tests/`): [MIT License](LICENSE)
- **Extracted Datasets & Results** (`results/`): [CC0-1.0](LICENSE)
