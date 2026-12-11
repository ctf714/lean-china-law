# lean-china-law

**Full Central PRC Statutory Law in Pure Lean 4: Mechanized Cross-Tier Verification, Legislation Law (`《立法法》`) Partial-Order Calculus & Machine-Verified Multiplex Citation Network**

[![CI](https://github.com/ctf714/lean-china-law/actions/workflows/ci.yml/badge.svg)](https://github.com/ctf714/lean-china-law/actions/workflows/ci.yml)
![Lean 4.36.0](https://img.shields.io/badge/Lean-4.36.0-blue)
![Zero Sorry](https://img.shields.io/badge/sorry-0-brightgreen)
![STANDARDS.md](https://img.shields.io/badge/awesome--formal--law-STANDARDS%200.1-purple)
![License](https://img.shields.io/badge/License-MIT%20%2F%20CC0--1.0-lightgrey)

`lean-china-law` compiles the **full central statutory corpus of the People's Republic of China**—Constitution, all in-force National Laws, Administrative Regulations, Supervision Regulations, and Supreme People's Court / Procuratorate Judicial Interpretations—from [`lexifina/china-law`](https://github.com/lexifina/china-law) aligned with official [`flk.npc.gov.cn`](https://flk.npc.gov.cn/) status metadata into **pure Lean 4** (zero Mathlib, zero `sorry`, zero `native_decide`, standard axioms only).

Every output strictly conforms to [`lexifina/awesome-formal-law` (`STANDARDS.md` draft 0.1)](https://github.com/lexifina/awesome-formal-law/blob/main/STANDARDS.md): see [`formalisation.json`](formalisation.json), [`results/faults.jsonl`](results/faults.jsonl), [`results/summary.json`](results/summary.json), [`results/checked-sample.csv`](results/checked-sample.csv), and [`REPORT.md`](REPORT.md).

---

## Verified Full Central PRC Baseline (`v0.2`)

| Metric | Verified Value |
| :--- | ---: |
| Central PRC acts compiled (`1,215` in force + `112` officially repealed stubs) | **1,327** |
| Statutory articles (`条`, incl. Criminal Law `之一/之二` extensions) | **55,026** |
| Subdivisions indexed (implicit `款`, explicit `项/目`) | **118,932** |
| Valid cross-references proved live by Lean 4 kernel (`decide`) | **11,252** |
| Kernel-proved faults (`reference` + `logic`) | **165** (`164` structural + `1` logic cliff) |
| Mechanical stale-agency findings (post-2018/2023 institutional reforms) | **485** |
| Stratified sample precision (`results/checked-sample.csv`, 61 audited) | **98.3%** (`95% CI: [91.1%, 99.7%]`) |
| Seeded-fault recall (`tests/test_seeded_recall.py`) | **100.0%** (`6/6`) |
| Lean 4 negative controls (`Logic/Controls.lean`) | **7/7** rejected as expected |
| Forbidden constructs (`sorry` / `native_decide` / custom `axiom`) | **0** |

### Headline Empirical Discoveries (Machine-Proved in Lean 4)

1. **In-Force National Laws Still Citing Repealed Statutes (`refToInactive`, proved)**:
   - `《中华人民共和国中医药法》` Arts. 15 & 60 still cite `《中华人民共和国执业医师法》` (repealed `2022-03-01` by `《医师法》`).
   - `《中华人民共和国保险法》` Art. 42 & `《涉外民事关系法律适用法》` Art. 51 still cite `《中华人民共和国继承法》`; `《石油天然气管道保护法》` Art. 40 cites `《侵权责任法》`; `《母婴保健法》` Art. 10 cites `《婚姻法》` (all repealed `2021-01-01` by `《民法典》`).
   - `《中华人民共和国森林法》` Art. 74, `《航道法》` Art. 44, `《防沙治沙法》` Art. 46 & multiple regulations still cite `《土壤污染防治法》`/`《水污染防治法》`/`《环境保护法》` (superseded by China's 2026 Environmental Code codification).
   - `《高等教育自学考试暂行条例》` Art. 26 still cites `《中华人民共和国学位条例》` (repealed `2025-01-01` by `《学位法》`).
2. **Cross-Tier Article/Paragraph Drift After Parent Law Revisions (`danglingRef`, proved)**:
   - `《中华人民共和国著作权法实施条例》` (Arts. 11, 22, 30, 31, 32) & `《地方志工作条例》` (Art. 15) still cite `《著作权法》` Arts. 16(2), 33(2), 40(3) — which shifted out of bounds after the 2020 Copyright Law revision.
   - `《最高人民法院关于适用〈公司法〉若干问题的规定（四）》` Art. 16 still cites `《公司法》` Art. 71(3) (renumbered after the 2023 Company Law revision).
   - `《最高人民法院关于适用〈民事诉讼法〉的解释》` Art. 497 & `《知识产权民事诉讼证据规定》` Art. 2 still cite `《民事诉讼法》` Arts. 252(2) / 65(2) (shifted after 2021/2023 revisions).
   - `《文物保护法实施条例》` Arts. 24 & 57 & `《审计法实施条例》` Art. 19 similarly exhibit post-revision paragraph drift.
3. **Post-2018/2023 Institutional Reform Stale Organ Names (`staleName`, mechanical — 485 findings)**:
   - Live national laws (`《商标法》`, `《拍卖法》`, `《招标投标法》`, `《烟草专卖法》`, `《水法》`) and State Council regulations still contain `工商行政管理部门` (339×), `工商行政管理机关` (72×), `环境保护行政主管部门` (57×), `质量技术监督部门` (8×), `中国银保监会`/`中国保监会` (5×), `国家旅游局` (3×).
4. **Exact-Integer Statutory Cliff (`Logic/Labor/Severance.lean`, proved)**:
   - Under `《劳动合同法》` Art. 47(1)–(2), for 15 years' tenure (`localAvgWage = ¥10,000`), earning **¥0.01 above 3× average wage** triggers the 12-year cap and drops statutory severance from **¥450,000.00 → ¥360,000.00 (-20%)**.

---

## Core Technical Architecture

1. **PRC Legislation Law (`《立法法》` 2023) Partial-Order Resolution & Escalation Calculus (`Logic/Kernel/Hierarchy.lean`)**:
   - Proves China's normative hierarchy is a **strict partial order (non-total)**: `deptRule` vs. `provincialLocalReg` are mutually incomparable under Art. 106(2); proves **order-invariance (`resolveClash_symm`)** and mandatory adjudication escalation soundness for Arts. 98–110 (including Art. 105 *new general vs. old special* same-organ escalation).
2. **Sharded Direct-Act O(1) Verification (`CnLaw/Generated/S00..S16.lean`)**:
   - 1,327 acts are compiled into 17 self-contained ~80-act Lean shards. Each shard verifies its own target references via `FastAct.checkLiveRef` (proved sound by `CnLaw.FastAct.checkLiveRef_sound`), eliminating monolithic RAM blowups while keeping zero trust in Python index hints.
3. **Zero-Token Chinese Statutory Compiler (`tools/cn_parser.py` → `tools/gen_lean.py`)**:
   - Handles Chinese numerals, mixed amendment filenames (`第133条之一.md`), implicit unnumbered paragraphs (`款`) with attached items (`（一）`), relative citations (`前款` / `前两款` / `本条第X款`), bare-title SPC citations (`民法典第一百四十二条第一款`), chained lists (`第X条、第Y条`), and full-paragraph repeal-clause filtering (`64` explicit `"同时废止"` clauses cleanly excluded).
4. **Low-Token Legal IR Pipeline (`tools/ir_pipeline.py`) & Multiplex Citation Graph (`results/multiplex_graph.{json,graphml}`)**:
   - Zero-token pre-filter + compact JSON Legal IR + dual-model consensus + deterministic Lean grounding (`CnLaw.Generated.all_norms_grounded`), alongside a machine-verified **1,327-node, 2,440-edge** multi-tier citation network (`GraphML` / `JSON`).

---

## Quick Verification

```bash
# 1. Verify all 55,026 articles, 11,252 refs, 165 proved faults & 28 audited theorems
lake build

# 2. Enforce zero sorry, zero native_decide, standard axioms only (#print axioms)
python tools/audit.py

# 3. Run Python parser, IR consensus & STANDARDS.md §5 seeded-fault recall tests
pytest tests/ -v
```

See [REPRODUCE.md](REPRODUCE.md) for full upstream regeneration instructions and [REPORT.md](REPORT.md) for the complete empirical audit report.

## License

- **Code** (`CnLaw/`, `Logic/`, `tools/`, `tests/`): [MIT License](LICENSE)
- **Extracted Datasets & Results** (`results/`): [CC0-1.0](LICENSE)
