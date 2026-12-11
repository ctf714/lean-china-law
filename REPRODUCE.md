# Reproducing LeanChinaLaw (`v0.1`)

Every Lean 4 proof, cross-reference theorem, fault certificate, and multiplex
citation graph in this repository is 100% deterministically reproducible from
pinned upstream sources.

## Prerequisites

- **Lean 4** (`elan` / `lake`): toolchain pinned in `lean-toolchain` (`leanprover/lean4:v4.36.0`).
- **Python 3.12+** (only standard library required for compilation/export; `pytest` for unit tests).
- **Git 2.30+** (for sparse partial clone of `lexifina/china-law`).

## 1. Verify committed Lean 4 proofs offline (no network needed)

```bash
lake build
python tools/audit.py
pytest tests/ -v
```

`tools/audit.py` enforces:
- `0` occurrences of `sorry`, `admit`, `axiom`, `native_decide`, `unsafe`, `@[implemented_by]`;
- `#print axioms` on all core, generated, and domain theorems uses only Lean's standard axioms (`propext`, `Classical.choice`, `Quot.sound`).

## 2. Regenerate everything from upstream `lexifina/china-law`

```bash
python tools/fetch_corpus.py      # Sparse-checkout pinned upstream commit into data/upstream/china-law
python tools/gen_lean.py          # Compile Markdown articles -> CnLaw/Generated/{Acts,Refs,Faults,Corpus}.lean
python tools/ir_pipeline.py       # Compile data/ir/labor_contract_seed.json -> CnLaw/Generated/Norms.lean
python tools/export_results.py    # Export STANDARDS.md faults.{csv,jsonl}, summary.json, formalisation.json, multiplex_graph.{json,graphml}
python tools/build_viz.py         # Build zero-dependency interactive HTML visualization results/multiplex_viz.html
lake build
python tools/audit.py
```

## 3. Optional: Low-token LLM Legal IR extraction

`tools/ir_pipeline.py` includes an OpenAI-compatible client (`extract_ir_openai_compat`)
and dual-model cross-verification (`consensus_merge`) that works with any low-cost
endpoint (DeepSeek, Qwen, Gemini Flash, or local Ollama) without requiring API keys
for offline builds:

```bash
export LLM_BASE_URL="https://api.deepseek.com/v1"
export LLM_API_KEY="your-key"
export LLM_MODEL="deepseek-chat"
```
