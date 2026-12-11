#!/usr/bin/env python3
"""
Phase 1 Deterministic Compiler: `lexifina/china-law` Markdown -> Lean 4 modules.

Generates:
  - CnLaw/Generated/Acts.lean    (L1: all 30 Phase 1 acts & article/paragraph/item trees)
  - CnLaw/Generated/Refs.lean    (L2: all in-corpus valid cross-references + `decide` proofs)
  - CnLaw/Generated/Faults.lean  (L3: kernel-proved structural faults + mechanical stale-organ faults)
  - CnLaw/Generated/Corpus.lean  (umbrella import + aggregate theorems)
  - data/generated/phase1_stats.json (structured statistics for export_results.py & paper tables)
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from tools.cn_parser import (
    ExtractedRef,
    MechanicalFinding,
    ParsedAct,
    build_title_index,
    extract_refs_for_act,
    parse_act_dir,
    scan_obsolete_organs,
)

UPSTREAM_DIR = REPO_ROOT / "data" / "upstream" / "china-law"
GEN_LEAN_DIR = REPO_ROOT / "CnLaw" / "Generated"
GEN_DATA_DIR = REPO_ROOT / "data" / "generated"

# Curated Phase 1 Registry (Cluster A + Cluster B + core cross-referenced laws)
# Every in-force status is explicitly verified to eliminate repealed-act false positives.
IN_FORCE_SPECS: List[dict] = [
    # Constitutional & Legislation hierarchy anchor
    {
        "act_id": "cn/const/1982",
        "lean_name": "act_constitution",
        "title": "中华人民共和国宪法",
        "aliases": ["宪法"],
        "tier": "constitution",
        "enacted_on": 20180311,
        "rel_dir": "宪法",
        "cluster": "Core",
    },
    {
        "act_id": "cn/law/legislation",
        "lean_name": "act_legislation_law",
        "title": "中华人民共和国立法法",
        "aliases": ["立法法"],
        "tier": "npcLaw",
        "enacted_on": 20230315,
        "rel_dir": "法律/立法法",
        "cluster": "Core",
    },
    # Cluster A: Civil Code + 9 official in-force SPC Civil Code Judicial Interpretations
    {
        "act_id": "cn/law/civil_code",
        "lean_name": "act_civil_code",
        "title": "中华人民共和国民法典",
        "aliases": ["民法典"],
        "tier": "npcLaw",
        "enacted_on": 20210101,
        "rel_dir": "法律/民法典",
        "cluster": "ClusterA",
    },
    {
        "act_id": "cn/ji/civil_general",
        "lean_name": "act_ji_civil_general",
        "title": "最高人民法院关于适用《中华人民共和国民法典》总则编若干问题的解释",
        "aliases": ["民法典总则编司法解释"],
        "tier": "judicialInterp",
        "enacted_on": 20220301,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于适用《中华人民共和国民法典》总则编若干问题的解释",
        "cluster": "ClusterA",
    },
    {
        "act_id": "cn/ji/civil_property_1",
        "lean_name": "act_ji_civil_property_1",
        "title": "最高人民法院关于适用《中华人民共和国民法典》物权编的解释（一）",
        "aliases": ["民法典物权编司法解释（一）"],
        "tier": "judicialInterp",
        "enacted_on": 20210101,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于适用《中华人民共和国民法典》物权编的解释（一）",
        "cluster": "ClusterA",
    },
    {
        "act_id": "cn/ji/civil_contract_gen",
        "lean_name": "act_ji_civil_contract_gen",
        "title": "最高人民法院关于适用《中华人民共和国民法典》合同编通则若干问题的解释",
        "aliases": ["民法典合同编通则司法解释"],
        "tier": "judicialInterp",
        "enacted_on": 20231205,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于适用《中华人民共和国民法典》合同编通则若干问题的解释",
        "cluster": "ClusterA",
    },
    {
        "act_id": "cn/ji/civil_marriage_1",
        "lean_name": "act_ji_civil_marriage_1",
        "title": "最高人民法院关于适用《中华人民共和国民法典》婚姻家庭编的解释（一）",
        "aliases": ["民法典婚姻家庭编司法解释（一）"],
        "tier": "judicialInterp",
        "enacted_on": 20210101,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于适用《中华人民共和国民法典》婚姻家庭编的解释（一）",
        "cluster": "ClusterA",
    },
    {
        "act_id": "cn/ji/civil_marriage_2",
        "lean_name": "act_ji_civil_marriage_2",
        "title": "最高人民法院关于适用《中华人民共和国民法典》婚姻家庭编的解释（二）",
        "aliases": ["民法典婚姻家庭编司法解释（二）"],
        "tier": "judicialInterp",
        "enacted_on": 20250201,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于适用《中华人民共和国民法典》婚姻家庭编的解释（二）",
        "cluster": "ClusterA",
    },
    {
        "act_id": "cn/ji/civil_succession_1",
        "lean_name": "act_ji_civil_succession_1",
        "title": "最高人民法院关于适用《中华人民共和国民法典》继承编的解释（一）",
        "aliases": ["民法典继承编司法解释（一）"],
        "tier": "judicialInterp",
        "enacted_on": 20210101,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于适用《中华人民共和国民法典》继承编的解释（一）",
        "cluster": "ClusterA",
    },
    {
        "act_id": "cn/ji/civil_tort_1",
        "lean_name": "act_ji_civil_tort_1",
        "title": "最高人民法院关于适用《中华人民共和国民法典》侵权责任编的解释（一）",
        "aliases": ["民法典侵权责任编司法解释（一）"],
        "tier": "judicialInterp",
        "enacted_on": 20240927,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于适用《中华人民共和国民法典》侵权责任编的解释（一）",
        "cluster": "ClusterA",
    },
    {
        "act_id": "cn/ji/civil_security",
        "lean_name": "act_ji_civil_security",
        "title": "最高人民法院关于适用《中华人民共和国民法典》有关担保制度的解释",
        "aliases": ["民法典担保制度司法解释"],
        "tier": "judicialInterp",
        "enacted_on": 20210101,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于适用《中华人民共和国民法典》有关担保制度的解释",
        "cluster": "ClusterA",
    },
    {
        "act_id": "cn/ji/civil_temporal",
        "lean_name": "act_ji_civil_temporal",
        "title": "最高人民法院关于适用《中华人民共和国民法典》时间效力的若干规定",
        "aliases": ["民法典时间效力规定"],
        "tier": "judicialInterp",
        "enacted_on": 20210101,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于适用《中华人民共和国民法典》时间效力的若干规定",
        "cluster": "ClusterA",
    },
    # Cluster B: 4-tier Labor Law stack (Law -> AdminReg -> DeptRule -> JudicialInterp)
    {
        "act_id": "cn/law/labor_contract",
        "lean_name": "act_labor_contract",
        "title": "中华人民共和国劳动合同法",
        "aliases": ["劳动合同法"],
        "tier": "npcscLaw",
        "enacted_on": 20130701,
        "rel_dir": "法律/劳动合同法",
        "cluster": "ClusterB",
    },
    {
        "act_id": "cn/law/labor",
        "lean_name": "act_labor",
        "title": "中华人民共和国劳动法",
        "aliases": ["劳动法"],
        "tier": "npcscLaw",
        "enacted_on": 20181229,
        "rel_dir": "法律/劳动法",
        "cluster": "ClusterB",
    },
    {
        "act_id": "cn/reg/labor_contract_impl",
        "lean_name": "act_labor_contract_impl",
        "title": "中华人民共和国劳动合同法实施条例",
        "aliases": ["劳动合同法实施条例"],
        "tier": "adminReg",
        "enacted_on": 20080918,
        "rel_dir": "行政法规/劳动合同法实施条例",
        "cluster": "ClusterB",
    },
    {
        "act_id": "cn/dept/labor_dispatch",
        "lean_name": "act_labor_dispatch",
        "title": "劳务派遣暂行规定",
        "aliases": ["劳务派遣暂行规定"],
        "tier": "deptRule",
        "enacted_on": 20140301,
        "rel_dir": "部门规章/人力资源和社会保障部/劳务派遣暂行规定",
        "cluster": "ClusterB",
    },
    {
        "act_id": "cn/ji/labor_dispute_1",
        "lean_name": "act_ji_labor_dispute_1",
        "title": "最高人民法院关于审理劳动争议案件适用法律问题的解释（一）",
        "aliases": ["劳动争议司法解释（一）"],
        "tier": "judicialInterp",
        "enacted_on": 20210101,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于审理劳动争议案件适用法律问题的解释（一）",
        "cluster": "ClusterB",
    },
    {
        "act_id": "cn/ji/labor_dispute_2",
        "lean_name": "act_ji_labor_dispute_2",
        "title": "最高人民法院关于审理劳动争议案件适用法律问题的解释（二）",
        "aliases": ["劳动争议司法解释（二）"],
        "tier": "judicialInterp",
        "enacted_on": 20250901,
        "rel_dir": "司法解释/最高人民法院/最高人民法院关于审理劳动争议案件适用法律问题的解释（二）",
        "cluster": "ClusterB",
    },
    # Additional high-impact core laws for broader cross-reference coverage
    {
        "act_id": "cn/law/criminal",
        "lean_name": "act_criminal_law",
        "title": "中华人民共和国刑法",
        "aliases": ["刑法"],
        "tier": "npcLaw",
        "enacted_on": 20240301,
        "rel_dir": "法律/刑法",
        "cluster": "Core",
    },
    {
        "act_id": "cn/law/company",
        "lean_name": "act_company_law",
        "title": "中华人民共和国公司法",
        "aliases": ["公司法"],
        "tier": "npcscLaw",
        "enacted_on": 20240701,
        "rel_dir": "法律/公司法",
        "cluster": "Core",
    },
    {
        "act_id": "cn/law/iit",
        "lean_name": "act_iit_law",
        "title": "中华人民共和国个人所得税法",
        "aliases": ["个人所得税法"],
        "tier": "npcscLaw",
        "enacted_on": 20190101,
        "rel_dir": "法律/个人所得税法",
        "cluster": "Core",
    },
    {
        "act_id": "cn/reg/iit_impl",
        "lean_name": "act_iit_impl",
        "title": "中华人民共和国个人所得税法实施条例",
        "aliases": ["个人所得税法实施条例"],
        "tier": "adminReg",
        "enacted_on": 20190101,
        "rel_dir": "行政法规/个人所得税法实施条例",
        "cluster": "Core",
    },
]

# The 9 civil statutes explicitly repealed by Civil Code Art. 1260 on 2021-01-01
REPEALED_CIVIL_STUBS: List[dict] = [
    {"act_id": "cn/repealed/marriage_1980", "lean_name": "stub_marriage_law", "title": "中华人民共和国婚姻法", "aliases": ["婚姻法"], "tier": "npcLaw", "enacted_on": 19810101},
    {"act_id": "cn/repealed/succession_1985", "lean_name": "stub_succession_law", "title": "中华人民共和国继承法", "aliases": ["继承法"], "tier": "npcLaw", "enacted_on": 19851001},
    {"act_id": "cn/repealed/general_principles_1986", "lean_name": "stub_gpcl_1986", "title": "中华人民共和国民法通则", "aliases": ["民法通则"], "tier": "npcLaw", "enacted_on": 19870101},
    {"act_id": "cn/repealed/adoption_1991", "lean_name": "stub_adoption_law", "title": "中华人民共和国收养法", "aliases": ["收养法"], "tier": "npcscLaw", "enacted_on": 19920401},
    {"act_id": "cn/repealed/guarantee_1995", "lean_name": "stub_guarantee_law", "title": "中华人民共和国担保法", "aliases": ["担保法"], "tier": "npcscLaw", "enacted_on": 19951001},
    {"act_id": "cn/repealed/contract_1999", "lean_name": "stub_contract_law", "title": "中华人民共和国合同法", "aliases": ["合同法"], "tier": "npcLaw", "enacted_on": 19991001},
    {"act_id": "cn/repealed/property_2007", "lean_name": "stub_property_law", "title": "中华人民共和国物权法", "aliases": ["物权法"], "tier": "npcLaw", "enacted_on": 20071001},
    {"act_id": "cn/repealed/tort_2009", "lean_name": "stub_tort_law", "title": "中华人民共和国侵权责任法", "aliases": ["侵权责任法"], "tier": "npcscLaw", "enacted_on": 20100701},
    {"act_id": "cn/repealed/general_provisions_2017", "lean_name": "stub_civil_general_2017", "title": "中华人民共和国民法总则", "aliases": ["民法总则"], "tier": "npcLaw", "enacted_on": 20171001},
]


def lean_str(s: str) -> str:
    """Escape a Python string as a valid Lean 4 string literal."""
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "")
    return f'"{s}"'


def load_phase1_acts() -> Tuple[List[ParsedAct], Dict[str, dict]]:
    acts: List[ParsedAct] = []
    meta_map: Dict[str, dict] = {}
    for spec in IN_FORCE_SPECS:
        act_dir = UPSTREAM_DIR / spec["rel_dir"]
        if not act_dir.exists():
            print(f"[warn] Missing directory for {spec['act_id']}: {act_dir}")
            continue
        act = parse_act_dir(
            act_dir=act_dir,
            act_id=spec["act_id"],
            title=spec["title"],
            tier=spec["tier"],
            enacted_on=spec["enacted_on"],
            status="inForce",
            short_aliases=spec["aliases"],
            source_rel=spec["rel_dir"],
        )
        acts.append(act)
        meta_map[spec["act_id"]] = spec

    for stub in REPEALED_CIVIL_STUBS:
        act = ParsedAct(
            act_id=stub["act_id"],
            title=stub["title"],
            short_aliases=[stub["title"]] + stub["aliases"],
            tier=stub["tier"],
            enacted_on=stub["enacted_on"],
            status="repealed",
            source_rel="repealed/civil_code_art1260",
            articles=[],
        )
        acts.append(act)
        meta_map[stub["act_id"]] = stub

    return acts, meta_map


def classify_references(
    acts: List[ParsedAct],
    all_refs: List[ExtractedRef],
) -> Tuple[List[ExtractedRef], List[dict], List[ExtractedRef]]:
    """Split extracted refs into:
    1. valid_refs (in-corpus target exists & is inForce -> Lean `Ref.ok` theorem)
    2. proved_faults (in-corpus target repealed, missing article, or missing paragraph -> Lean `StructuralCert`)
    3. out_of_scope_refs (external act not in Phase 1 registry -> counted transparently, NEVER falsely flagged)
    """
    act_by_id = {a.act_id: a for a in acts}
    art_map: Dict[str, Dict[Tuple[int, int], set[str]]] = {}
    art_status: Dict[str, Dict[Tuple[int, int], str]] = {}
    for a in acts:
        art_map[a.act_id] = {}
        art_status[a.act_id] = {}
        for art in a.articles:
            art_map[a.act_id][art.key] = {s.path for s in art.subs if s.status == "inForce"}
            art_status[a.act_id][art.key] = art.status

    valid_refs: List[ExtractedRef] = []
    proved_faults: List[dict] = []
    out_of_scope: List[ExtractedRef] = []
    fault_seq = 0

    for r in all_refs:
        if r.dst_act is None or r.dst_act not in act_by_id:
            out_of_scope.append(r)
            continue

        dst = act_by_id[r.dst_act]
        # Case 1: Target act is repealed (e.g. pre-2021 civil law stub)
        # Note: Civil Code Art. 1260 explicitly announces the repeal of the 9 old laws,
        # and Civil Code Temporal Effect Provisions (时间效力规定) intentionally govern old vs new transition!
        # We exclude those two statutory repeal/transition clauses from being falsely flagged as faults.
        if dst.status != "inForce":
            if (r.src_act == "cn/law/civil_code" and r.src_key == (1260, 0)) or r.src_act == "cn/ji/civil_temporal":
                # Intentional repeal clause or transitional-effect rule: skip as valid historical reference
                out_of_scope.append(r)
                continue
            fault_seq += 1
            proved_faults.append({
                "id": f"CN-REF-{fault_seq:04d}",
                "kind": "refToInactive",
                "basis": "proved",
                "src_act": r.src_act,
                "src_key": r.src_key,
                "src_sub": r.src_sub,
                "target_citation": f"《{dst.title}》" + (f"第{r.dst_key[0]}条" if r.dst_key else ""),
                "words": r.quote,
                "explanation": f"现行有效条文仍引用已废止法律《{dst.title}》（2021年1月1日随《民法典》第1260条废止）",
                "cert_lean": f"StructuralCert.actInactive {lean_str(r.dst_act)}",
            })
            continue

        # Case 2: Act-level citation to an in-force act -> valid!
        if r.dst_key is None:
            valid_refs.append(r)
            continue

        # Case 3: Target article missing in an in-force act
        if r.dst_key not in art_map[r.dst_act]:
            fault_seq += 1
            proved_faults.append({
                "id": f"CN-REF-{fault_seq:04d}",
                "kind": "danglingRef",
                "basis": "proved",
                "src_act": r.src_act,
                "src_key": r.src_key,
                "src_sub": r.src_sub,
                "target_citation": f"《{dst.title}》第{r.dst_key[0]}条" + (f"之{r.dst_key[1]}" if r.dst_key[1] else ""),
                "words": r.quote,
                "explanation": f"被引用的条文在现行《{dst.title}》结构中不存在",
                "cert_lean": f"StructuralCert.articleMissing {lean_str(r.dst_act)} ({r.dst_key[0]}, {r.dst_key[1]})",
            })
            continue

        # Case 4: Target article exists, check if target article itself is repealed
        if art_status[r.dst_act][r.dst_key] != "inForce":
            fault_seq += 1
            proved_faults.append({
                "id": f"CN-REF-{fault_seq:04d}",
                "kind": "refToInactive",
                "basis": "proved",
                "src_act": r.src_act,
                "src_key": r.src_key,
                "src_sub": r.src_sub,
                "target_citation": f"《{dst.title}》第{r.dst_key[0]}条",
                "words": r.quote,
                "explanation": f"被引用的《{dst.title}》第{r.dst_key[0]}条已标记删除/废止",
                "cert_lean": f"StructuralCert.subMissing {lean_str(r.dst_act)} ({r.dst_key[0]}, {r.dst_key[1]}) {lean_str(r.dst_sub or 'k1')}",
            })
            continue

        # Case 5: Target subdivision (`款`) specified -> check existence
        if r.dst_sub and r.dst_sub not in art_map[r.dst_act][r.dst_key]:
            fault_seq += 1
            proved_faults.append({
                "id": f"CN-REF-{fault_seq:04d}",
                "kind": "danglingRef",
                "basis": "proved",
                "src_act": r.src_act,
                "src_key": r.src_key,
                "src_sub": r.src_sub,
                "target_citation": f"《{dst.title}》第{r.dst_key[0]}条({r.dst_sub})",
                "words": r.quote,
                "explanation": f"被引用的款/项路径 `{r.dst_sub}` 超出《{dst.title}》第{r.dst_key[0]}条实际分段结构",
                "cert_lean": f"StructuralCert.subMissing {lean_str(r.dst_act)} ({r.dst_key[0]}, {r.dst_key[1]}) {lean_str(r.dst_sub)}",
            })
            continue

        valid_refs.append(r)

    return valid_refs, proved_faults, out_of_scope


def emit_acts_lean(acts: List[ParsedAct], meta_map: Dict[str, dict]) -> str:
    lines = [
        "import CnLaw.Kernel.Basic",
        "",
        "/-! Auto-generated L1 Statutory Structure for Phase 1 (`tools/gen_lean.py`). Do not hand-edit. -/",
        "",
        "namespace CnLaw.Generated",
        "",
        "set_option maxRecDepth 200000",
        "set_option maxHeartbeats 2000000",
        "",
    ]
    lean_names: List[str] = []
    for act in acts:
        lname = meta_map[act.act_id]["lean_name"]
        lean_names.append(lname)
        lines.append(f"def {lname} : Act := {{")
        lines.append(f"  id := {lean_str(act.act_id)},")
        lines.append(f"  title := {lean_str(act.title)},")
        lines.append(f"  tier := .{act.tier},")
        lines.append(f"  enactedOn := {act.enacted_on},")
        lines.append(f"  status := .{act.status},")
        lines.append("  articles := [")
        for art in act.articles:
            subs_str = ", ".join(f"({lean_str(s.path)}, .{s.status})" for s in art.subs)
            lines.append(
                f"    {{ num := {art.num}, ext := {art.ext}, label := {lean_str(art.label)}, "
                f"status := .{art.status}, subs := [{subs_str}] }},"
            )
        lines.append("  ]")
        lines.append("}")
        lines.append("")

    lines.append(f"def phase1Corpus : Corpus := [{', '.join(lean_names)}]")
    lines.append("")
    # Add numbering sequentiality checks for non-stub acts
    lines.append("/-- Verify plain-article sequential numbering (1..N) for core codified laws. -/")
    for act in acts:
        if act.status == "inForce" and act.articles:
            plain = [a.num for a in act.articles if a.ext == 0]
            if plain == list(range(1, len(plain) + 1)):
                lname = meta_map[act.act_id]["lean_name"]
                lines.append(
                    f"theorem {lname}_numbering_sequential : {lname}.sequentialNumbering = true := by decide"
                )
    lines.append("")
    lines.append("end CnLaw.Generated")
    return "\n".join(lines) + "\n"


def emit_refs_lean(valid_refs: List[ExtractedRef]) -> str:
    lines = [
        "import CnLaw.Generated.Acts",
        "",
        "/-! Auto-generated L2 Cross-Reference Kernel Proofs (`tools/gen_lean.py`). -/",
        "",
        "namespace CnLaw.Generated",
        "",
        "set_option maxRecDepth 200000",
        "set_option maxHeartbeats 2000000",
        "",
    ]

    # Chunk valid_refs into batches of 40 so Lean's kernel typechecks fast and cleanly
    batch_size = 40
    batch_names: List[str] = []
    for bi in range(0, len(valid_refs), batch_size):
        chunk = valid_refs[bi : bi + batch_size]
        bname = f"validRefs_batch_{bi // batch_size}"
        batch_names.append(bname)
        lines.append(f"def {bname} : List Ref := [")
        for r in chunk:
            dst_k = f"some ({r.dst_key[0]}, {r.dst_key[1]})" if r.dst_key is not None else "none"
            lines.append(
                f"  {{ srcAct := {lean_str(r.src_act)}, srcKey := ({r.src_key[0]}, {r.src_key[1]}), "
                f"srcSub := {lean_str(r.src_sub)}, dstAct := {lean_str(r.dst_act or '')}, "
                f"dstKey := {dst_k}, dstSub := {lean_str(r.dst_sub)}, "
                f"refSyntax := .{r.syntax}, quote := {lean_str(r.quote)} }},"
            )
        lines.append("]")
        lines.append(
            f"theorem {bname}_ok : Ref.allOk phase1Corpus {bname} = true := by decide"
        )
        lines.append("")

    if batch_names:
        concat_expr = " ++ ".join(batch_names)
        lines.append(f"def validRefs : List Ref := {concat_expr}")
        lines.append("")
        lines.append("private theorem allOk_append {c : Corpus} {xs ys : List Ref}")
        lines.append("    (hx : Ref.allOk c xs = true) (hy : Ref.allOk c ys = true) :")
        lines.append("    Ref.allOk c (xs ++ ys) = true := by")
        lines.append("  unfold Ref.allOk at hx hy ⊢")
        lines.append("  simp [List.all_append, hx, hy]")
        lines.append("")
        lines.append("theorem all_valid_refs_ok : Ref.allOk phase1Corpus validRefs = true := by")
        lines.append("  unfold validRefs")
        if len(batch_names) == 1:
            lines.append(f"  exact {batch_names[0]}_ok")
        else:
            # Right-associate or left-associate matching Lean's `++` (right-associative)
            expr = f"{batch_names[-1]}_ok"
            for b in reversed(batch_names[:-1]):
                expr = f"allOk_append {b}_ok ({expr})"
            lines.append(f"  exact {expr}")
    else:
        lines.append("def validRefs : List Ref := []")
        lines.append("theorem all_valid_refs_ok : Ref.allOk phase1Corpus validRefs = true := by decide")

    lines.append("")
    lines.append("end CnLaw.Generated")
    return "\n".join(lines) + "\n"


def emit_faults_lean(proved_faults: List[dict], mech_findings: List[MechanicalFinding]) -> str:
    lines = [
        "import CnLaw.Kernel.Fault",
        "import CnLaw.Generated.Acts",
        "",
        "/-! Auto-generated L3 Proved Structural Fault Certificates & Mechanical Findings (`tools/gen_lean.py`). -/",
        "",
        "namespace CnLaw.Generated",
        "",
        "set_option maxRecDepth 200000",
        "set_option maxHeartbeats 2000000",
        "",
        "def provedFaults : List Fault := [",
    ]
    for f in proved_faults:
        lines.append(
            f"  {{ id := {lean_str(f['id'])}, kind := .{f['kind']}, basis := .proved, "
            f"srcAct := {lean_str(f['src_act'])}, srcKey := ({f['src_key'][0]}, {f['src_key'][1]}), "
            f"srcSub := {lean_str(f['src_sub'])}, targetCitation := {lean_str(f['target_citation'])}, "
            f"words := {lean_str(f['words'])}, explanation := {lean_str(f['explanation'])}, "
            f"cert := some ({f['cert_lean']}) }},"
        )
    lines.append("]")
    lines.append("")
    lines.append(
        "theorem all_proved_faults_verified : allFaultCertsVerified phase1Corpus provedFaults = true := by decide"
    )
    lines.append("")
    lines.append("def mechanicalFaults : List Fault := [")
    for idx, m in enumerate(mech_findings, 1):
        fid = f"CN-MECH-{idx:04d}"
        lines.append(
            f"  {{ id := {lean_str(fid)}, kind := .{m.kind}, basis := .mechanical, "
            f"srcAct := {lean_str(m.src_act)}, srcKey := ({m.src_key[0]}, {m.src_key[1]}), "
            f"srcSub := {lean_str(m.src_sub)}, targetCitation := {lean_str(m.target_citation)}, "
            f"words := {lean_str(m.words)}, explanation := {lean_str(m.explanation)}, cert := none }},"
        )
    lines.append("]")
    lines.append("")
    lines.append("end CnLaw.Generated")
    return "\n".join(lines) + "\n"


def emit_corpus_umbrella() -> str:
    return (
        "import CnLaw.Generated.Acts\n"
        "import CnLaw.Generated.Refs\n"
        "import CnLaw.Generated.Faults\n"
    )


def main() -> None:
    acts, meta_map = load_phase1_acts()
    title_index = build_title_index(acts)

    all_refs: List[ExtractedRef] = []
    mech_findings: List[MechanicalFinding] = []
    numbering_anomalies: List[dict] = []

    for act in acts:
        all_refs.extend(extract_refs_for_act(act, title_index))
        mech_findings.extend(scan_obsolete_organs(act))
        # Check non-sequential article numbering on in-force acts
        if act.status == "inForce" and act.articles:
            plain = [a.num for a in act.articles if a.ext == 0]
            expected = list(range(1, len(plain) + 1))
            if plain != expected:
                numbering_anomalies.append({
                    "id": f"CN-NUM-{len(numbering_anomalies)+1:04d}",
                    "kind": "designationGap",
                    "basis": "proved",
                    "src_act": act.act_id,
                    "src_key": (plain[0] if plain else 0, 0),
                    "src_sub": "",
                    "target_citation": act.title,
                    "words": f"plain article count={len(plain)}, max={max(plain) if plain else 0}",
                    "explanation": f"《{act.title}》条文主序号非严格 1..N 连续序列（含跳号或缺失）",
                    "cert_lean": f"StructuralCert.nonSequential {lean_str(act.act_id)}",
                })

    valid_refs, proved_faults, out_of_scope = classify_references(acts, all_refs)
    proved_faults.extend(numbering_anomalies)

    # Aggregate verified multiplex network edges (act-level weighted directed edges + intralayer/interlayer tag)
    act_tier = {a.act_id: a.tier for a in acts}
    act_status_map = {a.act_id: a.status for a in acts}
    edge_counts: Dict[Tuple[str, str, str], int] = {}
    for r in valid_refs:
        if r.dst_act:
            k = (r.src_act, r.dst_act, "verified_live")
            edge_counts[k] = edge_counts.get(k, 0) + 1
    for f in proved_faults:
        if f["kind"] in ("refToInactive", "danglingRef"):
            # Extract dst act from cert_lean when possible
            for a in acts:
                if f'"{a.act_id}"' in f["cert_lean"]:
                    k = (f["src_act"], a.act_id, f["kind"])
                    edge_counts[k] = edge_counts.get(k, 0) + 1
                    break

    multiplex_edges = [
        {
            "source": src,
            "target": dst,
            "source_layer": act_tier.get(src, "unknown"),
            "target_layer": act_tier.get(dst, "unknown"),
            "edge_scope": "self" if src == dst else ("intralayer" if act_tier.get(src) == act_tier.get(dst) else "interlayer"),
            "verification_status": status_tag,
            "target_act_status": act_status_map.get(dst, "unknown"),
            "weight": w,
        }
        for (src, dst, status_tag), w in sorted(edge_counts.items())
    ]

    GEN_LEAN_DIR.mkdir(parents=True, exist_ok=True)
    GEN_DATA_DIR.mkdir(parents=True, exist_ok=True)

    (GEN_LEAN_DIR / "Acts.lean").write_text(emit_acts_lean(acts, meta_map), encoding="utf-8")
    (GEN_LEAN_DIR / "Refs.lean").write_text(emit_refs_lean(valid_refs), encoding="utf-8")
    (GEN_LEAN_DIR / "Faults.lean").write_text(emit_faults_lean(proved_faults, mech_findings), encoding="utf-8")
    (GEN_LEAN_DIR / "Corpus.lean").write_text(emit_corpus_umbrella(), encoding="utf-8")

    # Save structured JSON for export_results.py
    stats = {
        "acts_total": len(acts),
        "acts_in_force": sum(1 for a in acts if a.status == "inForce"),
        "acts_repealed_stubs": sum(1 for a in acts if a.status != "inForce"),
        "articles_total": sum(len(a.articles) for a in acts),
        "subdivisions_total": sum(len(art.subs) for a in acts for art in a.articles),
        "refs_valid_proved": len(valid_refs),
        "refs_out_of_scope_external": len(out_of_scope),
        "faults_proved": len(proved_faults),
        "faults_mechanical": len(mech_findings),
        "acts_breakdown": [
            {
                "act_id": a.act_id,
                "title": a.title,
                "tier": a.tier,
                "status": a.status,
                "cluster": meta_map[a.act_id].get("cluster", "RepealedStub"),
                "articles": len(a.articles),
                "subdivisions": sum(len(art.subs) for art in a.articles),
                "source_rel": a.source_rel,
            }
            for a in acts
        ],
        "multiplex_edges": multiplex_edges,
        "proved_faults": proved_faults,
        "mechanical_faults": [
            {
                "id": f"CN-MECH-{i:04d}",
                "kind": m.kind,
                "basis": "mechanical",
                "src_act": m.src_act,
                "src_key": list(m.src_key),
                "src_sub": m.src_sub,
                "target_citation": m.target_citation,
                "words": m.words,
                "explanation": m.explanation,
            }
            for i, m in enumerate(mech_findings, 1)
        ],
    }
    (GEN_DATA_DIR / "phase1_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"[gen_lean] Acts={stats['acts_total']} (inForce={stats['acts_in_force']}, stubs={stats['acts_repealed_stubs']}), "
        f"Articles={stats['articles_total']}, Subs={stats['subdivisions_total']}, "
        f"ValidRefs(proved)={stats['refs_valid_proved']}, OutOfScope={stats['refs_out_of_scope_external']}, "
        f"ProvedFaults={stats['faults_proved']}, MechanicalFaults={stats['faults_mechanical']}"
    )


if __name__ == "__main__":
    main()
