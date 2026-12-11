# Reproducing LeanChinaLaw (`v0.2` — Full Central PRC Corpus)

Every Lean 4 proof, cross-reference theorem, structural fault certificate,
and multiplex citation network in this repository is deterministically
reproducible from pinned upstream sources.

## Prerequisites

- **Lean 4** (`elan` / `lake`): toolchain pinned in `lean-toolchain` (`leanprover/lean4:v4.36.0`).
- **Python 3.12+** (standard library only for compilation/export; `pytest` for unit & seeded-recall tests).
- **Git 2.30+** (for sparse partial clone of `lexifina/china-law`).

## 1. Verify committed Lean 4 proofs offline (no network needed)

```bash
# Low-RAM sequential shard build (recommended on 8–16 GB machines)
lake build CnLaw.Kernel.Basic CnLaw.Kernel.Fault CnLaw.Kernel.Norm
for i in $(seq -w 0 16); do lake build "CnLaw.Generated.S${i}"; done
lake build

# Zero-trust axiom & forbidden-construct audit
python tools/audit.py

# Unit tests + STANDARDS.md §5 seeded-fault 100% recall benchmark
pytest tests/ -v
```

`tools/audit.py` enforces:
- `0` occurrences of `sorry`, `admit`, `axiom`, `native_decide`, `unsafe`, `@[implemented_by]`;
- `#print axioms` on all core, generated, domain, and negative-control theorems uses only Lean's standard axioms (`propext`, `Classical.choice`, `Quot.sound`).

## 2. Regenerate everything from pinned upstream sources

```bash
python tools/fetch_corpus.py      # Sparse-checkout lexifina/china-law + download flk_list.json (SHA-256 pinned)
python tools/gen_lean.py          # Compile 1,327 central acts (55,026 articles) -> CnLaw/Generated/S00..S16, Refs, Faults
python tools/ir_pipeline.py       # Compile data/ir/labor_contract_seed.json -> CnLaw/Generated/Norms.lean
python tools/export_results.py    # Export formalisation.json, results/faults.{csv,jsonl}, summary.json, REPORT.md, multiplex_graph.{json,graphml}
```
