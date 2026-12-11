# LeanChinaLaw Phase 1 Empirical Audit & Multiplex Network Report

- **Jurisdiction**: People's Republic of China (`CN`)
- **Corpus snapshot (`as_of`)**: `2026-12-10` (`lexifina/china-law` @ `8cfb75cfc5f3`)
- **Prover**: Lean `4.36.0` (zero Mathlib, zero `sorry`, zero `native_decide`, standard axioms only)

## 1. Corpus & Verification Coverage

| Metric | Count |
| --- | ---: |
| Acts in scope (in force) | 22 |
| Repealed civil law stubs (for stale-ref proofs) | 9 |
| Articles compiled to Lean 4 (`条`) | 3112 |
| Subdivisions indexed (`款/项/目`) | 6273 |
| Valid cross-references proved by Lean kernel (`decide`) | 1026 |
| Out-of-scope external citations (excluded, never false-flagged) | 15 |

## 2. Machine-Verified Multiplex Citation Network (`results/multiplex_graph.{json,graphml}`)

| Network Metric | Value |
| --- | ---: |
| Nodes (Statutory Acts across 6 tiers) | 31 |
| Aggregated directed weighted edges | 36 |
| Total kernel-checked citation weight | 1026 |
| Interlayer citations (cross-tier, e.g. Judicial Interp → Law) | 319 |
| Intralayer cross-act citations (same tier) | 1 |
| Internal self-citations (`前款` / `本法第X条`) | 706 |
| Broken / repealed-target citations (cascade faults) | 0 |

## 3. Faults by Family & Epistemic Basis (`STANDARDS.md`)

| Family | Basis | Count |
| --- | --- | ---: |
| `logic` | `proved` | 1 |
| **Total** | | **1** |

## 4. Sample Findings

| ID | Family | Kind | Basis | Citation | Target | Explanation |
| --- | --- | --- | --- | --- | --- | --- |
| `CN-LOG-0001` | `logic` | `invertedRule` | `proved` | 《中华人民共和国劳动合同法》第47条(k2) | 《中华人民共和国劳动合同法》第47条(k1)-(k2) | 当工龄超过12年（如15年）时，月薪刚好为社平3倍者按15个月计发，而月薪高出1分钱者触发12年封顶，导致法定经济补偿骤降约20%（高薪临界断崖），已在 Lean 4 内核中给出反例见证。 |
