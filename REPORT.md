# LeanChinaLaw Full Central PRC Statutory Audit Report (`v0.2`)

- **Jurisdiction**: People's Republic of China (`CN`)
- **Corpus snapshot (`as_of`)**: `2026-12-10` (`lexifina/china-law` @ `8cfb75cfc5f3` + official `flk.npc.gov.cn` status index)
- **Prover & Trust Base**: Lean `4.36.0` — zero Mathlib, zero `sorry`, zero `native_decide`, standard axioms only (`propext`, `Classical.choice`, `Quot.sound`)

## 1. Corpus & Verification Coverage

| Metric | Count |
| --- | ---: |
| In-force central PRC acts compiled (`宪法/法律/行政法规/监察法规/两高司法解释`) | 1,215 |
| Officially repealed central law/regulation stubs (`sxx = 1`) | 112 |
| Articles compiled to Lean 4 (`条`) | 55,026 |
| Subdivisions indexed (`款/项/目`) | 118,932 |
| Valid cross-references proved by Lean 4 kernel (`decide`) | 11,252 |
| Explicit repeal/transition clauses excluded (no false positives) | 64 |
| Out-of-scope external citations (counted, never false-flagged) | 130 |

## 2. Faults by Family & Epistemic Basis (`STANDARDS.md` §2–§3)

| Family | Basis | Count |
| --- | --- | ---: |
| `logic` | `proved` | 1 |
| `outdated` | `mechanical` | 485 |
| `reference` | `proved` | 164 |
| **Total** | | **650** |

## 3. Precision Audit (`results/checked-sample.csv`, STANDARDS.md §5)

| Bucket | Sampled | Right | Wrong | Unsure | Precision | 95% Wilson CI |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `logic:proved` | 1 | 1 | 0 | 0 | 100.0% | [20.6%, 100.0%] |
| `outdated:mechanical` | 30 | 30 | 0 | 0 | 100.0% | [88.6%, 100.0%] |
| `reference:proved` | 30 | 28 | 1 | 1 | 96.5% | [82.8%, 99.4%] |
| `overall` | 61 | 59 | 1 | 1 | 98.3% | [91.1%, 99.7%] |

## 4. Machine-Verified Multiplex Citation Network (`results/multiplex_graph.{json,graphml}`)

| Network Metric | Value |
| --- | ---: |
| Nodes (Central PRC acts across 7 normative tiers) | 1,327 |
| Aggregated directed weighted edges | 2,440 |
| Total kernel-checked citation weight | 11,416 |
| Interlayer citations (cross-tier) | 3,856 |
| Intralayer cross-act citations (same tier) | 523 |
| Internal self-citations (`前款` / `本法第X条`) | 7,037 |
| Kernel-proved broken / repealed-target citations | 164 |

## 5. Representative Verified Findings

| ID | Family | Kind | Basis | Citation | Target | Explanation |
| --- | --- | --- | --- | --- | --- | --- |
| `CN-REF-0001` | `reference` | `refToInactive` | `proved` | 《中华人民共和国中医药法》第15条(k1) | 《中华人民共和国执业医师法》 | 现行有效条文仍引用国家法律法规数据库标为已废止的《中华人民共和国执业医师法》 |
| `CN-REF-0002` | `reference` | `refToInactive` | `proved` | 《中华人民共和国中医药法》第60条(k1) | 《中华人民共和国执业医师法》 | 现行有效条文仍引用国家法律法规数据库标为已废止的《中华人民共和国执业医师法》 |
| `CN-REF-0003` | `reference` | `refToInactive` | `proved` | 《中华人民共和国保险法》第42条(k1) | 《中华人民共和国继承法》 | 现行有效条文仍引用国家法律法规数据库标为已废止的《中华人民共和国继承法》 |
| `CN-REF-0004` | `reference` | `refToInactive` | `proved` | 《中华人民共和国外商投资法》第42条(k2) | 《中华人民共和国中外合资经营企业法》 | 现行有效条文仍引用国家法律法规数据库标为已废止的《中华人民共和国中外合资经营企业法》 |
| `CN-REF-0005` | `reference` | `refToInactive` | `proved` | 《中华人民共和国外商投资法》第42条(k2) | 《中华人民共和国外资企业法》 | 现行有效条文仍引用国家法律法规数据库标为已废止的《中华人民共和国外资企业法》 |
| `CN-REF-0006` | `reference` | `refToInactive` | `proved` | 《中华人民共和国外商投资法》第42条(k2) | 《中华人民共和国中外合作经营企业法》 | 现行有效条文仍引用国家法律法规数据库标为已废止的《中华人民共和国中外合作经营企业法》 |
| `CN-REF-0048` | `reference` | `danglingRef` | `proved` | 《地方志工作条例》第15条(k1) | 《中华人民共和国著作权法》第16条(k2) | 被引用的款路径 `k2` 超出《中华人民共和国著作权法》第16条现行分段数（常见于上位法修订后款号漂移） |
| `CN-REF-0057` | `reference` | `danglingRef` | `proved` | 《中华人民共和国审计法实施条例》第19条(k2) | 《中华人民共和国审计法》第18条(k2) | 被引用的款路径 `k2` 超出《中华人民共和国审计法》第18条现行分段数（常见于上位法修订后款号漂移） |
| `CN-REF-0073` | `reference` | `danglingRef` | `proved` | 《中华人民共和国文物保护法实施条例》第24条(k2) | 《中华人民共和国文物保护法》第30条(k2) | 被引用的款路径 `k2` 超出《中华人民共和国文物保护法》第30条现行分段数（常见于上位法修订后款号漂移） |
| `CN-REF-0074` | `reference` | `danglingRef` | `proved` | 《中华人民共和国文物保护法实施条例》第57条(k1) | 《中华人民共和国文物保护法》第66条(k2) | 被引用的款路径 `k2` 超出《中华人民共和国文物保护法》第66条现行分段数（常见于上位法修订后款号漂移） |
| `CN-REF-0089` | `reference` | `danglingRef` | `proved` | 《中华人民共和国著作权法实施条例》第11条(k2) | 《中华人民共和国著作权法》第16条(k2) | 被引用的款路径 `k2` 超出《中华人民共和国著作权法》第16条现行分段数（常见于上位法修订后款号漂移） |
| `CN-REF-0090` | `reference` | `danglingRef` | `proved` | 《中华人民共和国著作权法实施条例》第22条(k1) | 《中华人民共和国著作权法》第33条(k2) | 被引用的款路径 `k2` 超出《中华人民共和国著作权法》第33条现行分段数（常见于上位法修订后款号漂移） |
| `CN-REF-0053` | `reference` | `wrongReference` | `proved` | 《中华人民共和国外国籍船舶航行长江水域管理规定》第7条(k1/x3) | 《中华人民共和国外国籍船舶航行长江水域管理规定》第7条(k0_invalid) | 第一款所属项内使用“前款”但不存在更早款次（疑似误将“前项”写为“前款”） |
| `CN-LOG-0001` | `logic` | `invertedRule` | `proved` | 《中华人民共和国劳动合同法》第47条(k2) | 《中华人民共和国劳动合同法》第47条(k1)-(k2) | 当工龄超过12年（如15年）时，月薪刚好为社平3倍者按15个月计发，而月薪高出1分钱者触发12年封顶，导致法定经济补偿骤降20%（高薪临界断崖），已在 Lean 4 内核中给出整数反例见证。 |
| `CN-MECH-0001` | `outdated` | `staleName` | `mechanical` | 《中华人民共和国价格法》第40条(k1) | 工商行政管理机关 | 现行条文仍使用已撤销/更名机构称谓“工商行政管理机关”（2018年机构改革职能划入市场监督管理部门） |
| `CN-MECH-0002` | `outdated` | `staleName` | `mechanical` | 《中华人民共和国促进科技成果转化法》第48条(k1) | 工商行政管理部门 | 现行条文仍使用已撤销/更名机构称谓“工商行政管理部门”（2018年机构改革职能划入市场监督管理部门） |
| `CN-MECH-0003` | `outdated` | `staleName` | `mechanical` | 《中华人民共和国保险法》第77条(k1) | 工商行政管理机关 | 现行条文仍使用已撤销/更名机构称谓“工商行政管理机关”（2018年机构改革职能划入市场监督管理部门） |
| `CN-MECH-0004` | `outdated` | `staleName` | `mechanical` | 《中华人民共和国保险法》第78条(k1) | 工商行政管理机关 | 现行条文仍使用已撤销/更名机构称谓“工商行政管理机关”（2018年机构改革职能划入市场监督管理部门） |
| `CN-MECH-0005` | `outdated` | `staleName` | `mechanical` | 《中华人民共和国农业法》第27条(k2) | 工商行政管理部门 | 现行条文仍使用已撤销/更名机构称谓“工商行政管理部门”（2018年机构改革职能划入市场监督管理部门） |
| `CN-MECH-0006` | `outdated` | `staleName` | `mechanical` | 《中华人民共和国农业法》第66条(k1) | 环境保护行政主管部门 | 现行条文仍使用已撤销/更名机构称谓“环境保护行政主管部门”（2018年机构改革调整为生态环境主管部门） |
