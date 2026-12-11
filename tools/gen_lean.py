#!/usr/bin/env python3
"""
Phase 2 Full-Central-PRC Deterministic Compiler (`v0.2`):
`lexifina/china-law` + official `flk.npc.gov.cn` status index -> ultra-low-RAM
sharded Lean 4 modules (`S00..SXX`, ~80 acts per shard) where EVERY valid
cross-reference is proved inside its target act's own shard via `decide`,
with zero monolithic corpus array and zero `sorry` / `native_decide`.
"""

from __future__ import annotations

import base64
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from tools.cn_parser import (
    ExtractedRef,
    MechanicalFinding,
    ParsedAct,
    build_title_index,
    extract_refs_for_act,
    normalize_title,
    parse_act_dir,
    scan_obsolete_organs,
)

UPSTREAM_DIR = REPO_ROOT / "data" / "upstream" / "china-law"
FLK_INDEX_PATH = REPO_ROOT / "data" / "upstream" / "status_index" / "flk_list.json"
GEN_LEAN_DIR = REPO_ROOT / "CnLaw" / "Generated"
GEN_DATA_DIR = REPO_ROOT / "data" / "generated"

SHARD_SIZE = 80

# Explicit repeal / transitional-effect phrasing checked on the FULL paragraph text
RE_REPEAL_OR_TRANSITION = re.compile(
    r"同时废止|予以废止|相应废止|同时失效|废止[。；]|不再适用|施行前[的，]|"
    r"尚未审结|以前订立|以前发生|之前签订|之前发生|原《|已废止"
)


def lean_str(s: str) -> str:
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "")
    return f'"{s}"'


def flk_official_url(bbbs: Optional[str], fallback_rel: str, commit: str) -> str:
    if bbbs:
        b64 = base64.b64encode(bbbs.encode("utf-8")).decode("ascii")
        return f"https://flk.npc.gov.cn/detail2.html?{b64}"
    if fallback_rel:
        return f"https://github.com/lexifina/china-law/tree/{commit}/{fallback_rel}"
    return "https://github.com/lexifina/china-law"


def load_full_central_corpus() -> Tuple[List[ParsedAct], Dict[str, dict]]:
    """Load all official in-force central PRC acts from `china-law` aligned with `flk_list.json`."""
    flk_rows = json.loads(FLK_INDEX_PATH.read_text(encoding="utf-8"))["rows"]

    active_by_norm: Dict[str, dict] = {}
    repealed_by_norm: Dict[str, dict] = {}
    for r in flk_rows:
        flxz = r.get("flxz")
        if flxz not in ("宪法", "法律", "行政法规", "监察法规", "司法解释"):
            continue
        title = (r.get("title") or "").strip()
        norm = normalize_title(title)
        sxx = r.get("sxx")
        if sxx == 3:
            prev = active_by_norm.get(norm)
            if not prev or (r.get("sxrq") or "") > (prev.get("sxrq") or ""):
                active_by_norm[norm] = r
        elif sxx == 1:
            prev = repealed_by_norm.get(norm)
            if not prev or (r.get("sxrq") or "") > (prev.get("sxrq") or ""):
                repealed_by_norm[norm] = r

    strict_repealed = {k: v for k, v in repealed_by_norm.items() if k not in active_by_norm}

    acts: List[ParsedAct] = []
    meta_map: Dict[str, dict] = {}

    # 1. Constitution
    const_dir = UPSTREAM_DIR / "宪法"
    if const_dir.exists():
        c_rec = active_by_norm.get("宪法", {})
        c_act = parse_act_dir(
            const_dir, "cn/const/1982", "中华人民共和国宪法", "constitution",
            20180311, "inForce", ["中华人民共和国宪法", "宪法"], "宪法",
        )
        acts.append(c_act)
        meta_map[c_act.act_id] = {
            "bbbs": c_rec.get("bbbs"),
            "flxz": "宪法",
            "sxrq": "2018-03-11",
        }

    CANONICAL_IDS = {
        "民法典": "cn/law/civil_code",
        "刑法": "cn/law/criminal",
        "立法法": "cn/law/legislation",
        "劳动合同法": "cn/law/labor_contract",
        "劳动法": "cn/law/labor",
        "公司法": "cn/law/company",
        "个人所得税法": "cn/law/iit",
        "劳动合同法实施条例": "cn/reg/labor_contract_impl",
        "个人所得税法实施条例": "cn/reg/iit_impl",
        "劳务派遣暂行规定": "cn/dept/labor_dispatch",
        "最高人民法院关于审理劳动争议案件适用法律问题的解释（一）": "cn/ji/labor_dispute_1",
        "最高人民法院关于审理劳动争议案件适用法律问题的解释（二）": "cn/ji/labor_dispute_2",
    }

    seen_ids: set[str] = {a.act_id for a in acts}

    def ingest_folder(base_rel: str, default_tier: str) -> None:
        base = UPSTREAM_DIR / base_rel
        if not base.exists():
            return
        seq = 0
        for d in sorted(base.iterdir()):
            if not d.is_dir():
                continue
            norm = normalize_title(d.name)
            rec = active_by_norm.get(norm)
            if not rec:
                if norm == "劳务派遣暂行规定":
                    rec = {"title": "劳务派遣暂行规定", "flxz": "部门规章", "sxrq": "2014-03-01", "bbbs": None}
                else:
                    continue
            seq += 1
            title = rec["title"]
            flxz = rec.get("flxz", "")
            tier = default_tier
            if flxz == "法律":
                tier = "npcLaw" if rec.get("zdjgName") == "全国人民代表大会" else "npcscLaw"
            sxrq_str = rec.get("sxrq") or "2000-01-01"
            sxrq_int = int(sxrq_str.replace("-", "")[:8]) if sxrq_str[:4].isdigit() else 20000101
            aid = CANONICAL_IDS.get(norm) or f"cn/{tier}/{base_rel.split('/')[-1]}_{seq:04d}"
            if aid in seen_ids:
                continue
            rel = str(d.relative_to(UPSTREAM_DIR)).replace("\\", "/")
            aliases = list(dict.fromkeys([title, d.name, norm]))
            act = parse_act_dir(d, aid, title, tier, sxrq_int, "inForce", aliases, rel)
            if not act.articles:
                continue
            seen_ids.add(aid)
            acts.append(act)
            meta_map[aid] = {
                "bbbs": rec.get("bbbs"),
                "flxz": flxz,
                "sxrq": sxrq_str,
            }

    ingest_folder("法律", "npcscLaw")
    ingest_folder("监察法规", "supervisionReg")
    ingest_folder("部门规章/人力资源和社会保障部", "deptRule")
    ingest_folder("行政法规", "adminReg")
    ingest_folder("司法解释/最高人民法院", "judicialInterp")
    ingest_folder("司法解释/最高人民检察院", "judicialInterp")

    rep_seq = 0
    for norm, rec in sorted(strict_repealed.items()):
        if rec["flxz"] not in ("法律", "行政法规"):
            continue
        if len(norm) < 3:
            continue
        rep_seq += 1
        title = rec["title"]
        tier = "npcLaw" if rec["flxz"] == "法律" else "adminReg"
        aid = f"cn/repealed/{rep_seq:04d}"
        stub = ParsedAct(
            act_id=aid,
            title=title,
            short_aliases=list(dict.fromkeys([title, norm])),
            tier=tier,
            enacted_on=19900101,
            status="repealed",
            source_rel="repealed",
            articles=[],
        )
        acts.append(stub)
        meta_map[aid] = {
            "bbbs": rec.get("bbbs"),
            "flxz": rec["flxz"],
            "sxrq": rec.get("sxrq") or "",
        }

    return acts, meta_map


def classify_references(
    acts: List[ParsedAct],
    all_refs: List[ExtractedRef],
    act_lean_names: Optional[Dict[str, str]] = None,
) -> Tuple[List[dict], List[dict], List[ExtractedRef], int]:
    """Classify extracted citations with full-paragraph repeal-clause filtering."""
    act_by_id = {a.act_id: a for a in acts}
    if act_lean_names is None:
        act_lean_names = {a.act_id: f"act_{i:04d}" for i, a in enumerate(acts)}

    art_idx_map: Dict[str, Dict[Tuple[int, int], int]] = {}
    sub_idx_map: Dict[str, Dict[Tuple[int, int], Dict[str, int]]] = {}
    art_status_map: Dict[str, Dict[Tuple[int, int], str]] = {}

    for a in acts:
        art_idx_map[a.act_id] = {}
        sub_idx_map[a.act_id] = {}
        art_status_map[a.act_id] = {}
        for ai, art in enumerate(a.articles):
            if art.key not in art_idx_map[a.act_id]:
                art_idx_map[a.act_id][art.key] = ai
                art_status_map[a.act_id][art.key] = art.status
                sub_idx_map[a.act_id][art.key] = {
                    s.path: si for si, s in enumerate(art.subs) if s.status == "inForce"
                }

    valid_indexed: List[dict] = []
    proved_faults: List[dict] = []
    out_of_scope: List[ExtractedRef] = []
    repeal_skipped = 0
    fault_seq = 0

    for r in all_refs:
        if r.dst_act is None or r.dst_act not in act_by_id:
            out_of_scope.append(r)
            continue

        dst = act_by_id[r.dst_act]
        dst_lean = act_lean_names[r.dst_act]
        src_title = act_by_id[r.src_act].title

        # Case 1: Target act is officially repealed (`sxx == 1`)
        if dst.status != "inForce":
            check_text = r.full_para_text or r.quote
            if RE_REPEAL_OR_TRANSITION.search(check_text) or "时间效力" in src_title:
                repeal_skipped += 1
                continue
            fault_seq += 1
            proved_faults.append({
                "id": f"CN-REF-{fault_seq:04d}",
                "kind": "refToInactive",
                "basis": "proved",
                "src_act": r.src_act,
                "dst_act": r.dst_act,
                "src_key": list(r.src_key),
                "src_sub": r.src_sub,
                "target_citation": f"《{dst.title}》" + (f"第{r.dst_key[0]}条" if r.dst_key else ""),
                "words": r.quote,
                "explanation": f"现行有效条文仍引用国家法律法规数据库标为已废止的《{dst.title}》",
                "check_expr": f"{dst_lean}.checkInactive",
            })
            continue

        # Case 2: Whole-act reference to an in-force act -> valid
        if r.dst_key is None:
            valid_indexed.append({
                "src_act": r.src_act,
                "dst_act": r.dst_act,
                "dst_lean": dst_lean,
                "dstKey": None,
                "dstArtIdx": None,
                "dstSub": "",
                "dstSubIdx": None,
            })
            continue

        # Case 3: Target article missing in an in-force act
        if r.dst_key not in art_idx_map[r.dst_act]:
            fault_seq += 1
            proved_faults.append({
                "id": f"CN-REF-{fault_seq:04d}",
                "kind": "danglingRef",
                "basis": "proved",
                "src_act": r.src_act,
                "dst_act": r.dst_act,
                "src_key": list(r.src_key),
                "src_sub": r.src_sub,
                "target_citation": f"《{dst.title}》第{r.dst_key[0]}条" + (f"之{r.dst_key[1]}" if r.dst_key[1] else ""),
                "words": r.quote,
                "explanation": f"被引用的条文在现行《{dst.title}》中不存在（常见于上位法修订重排条号后下位法未同步调整）",
                "check_expr": f"{dst_lean}.checkArticleMissing ({r.dst_key[0]}, {r.dst_key[1]})",
            })
            continue

        target_art_idx = art_idx_map[r.dst_act][r.dst_key]

        # Case 4: Target article itself is marked deleted/repealed inside an in-force act
        if art_status_map[r.dst_act][r.dst_key] != "inForce":
            fault_seq += 1
            proved_faults.append({
                "id": f"CN-REF-{fault_seq:04d}",
                "kind": "refToInactive",
                "basis": "proved",
                "src_act": r.src_act,
                "dst_act": r.dst_act,
                "src_key": list(r.src_key),
                "src_sub": r.src_sub,
                "target_citation": f"《{dst.title}》第{r.dst_key[0]}条",
                "words": r.quote,
                "explanation": f"被引用的《{dst.title}》第{r.dst_key[0]}条已标记删除/废止",
                "check_expr": f"{dst_lean}.checkArtInactive ({r.dst_key[0]}, {r.dst_key[1]}) {target_art_idx}",
            })
            continue

        # Case 5: Target subdivision (`款`) missing / out-of-bounds
        if r.dst_sub:
            sub_idx = sub_idx_map[r.dst_act][r.dst_key].get(r.dst_sub)
            if sub_idx is None:
                fault_seq += 1
                is_level_slip = r.dst_sub == "k0_invalid" and "/x" in r.src_sub
                kind = "wrongReference" if is_level_slip else "danglingRef"
                expl = (
                    "第一款所属项内使用“前款”但不存在更早款次（疑似误将“前项”写为“前款”）"
                    if is_level_slip
                    else f"被引用的款路径 `{r.dst_sub}` 超出《{dst.title}》第{r.dst_key[0]}条现行分段数（常见于上位法修订后款号漂移）"
                )
                proved_faults.append({
                    "id": f"CN-REF-{fault_seq:04d}",
                    "kind": kind,
                    "basis": "proved",
                    "src_act": r.src_act,
                    "dst_act": r.dst_act,
                    "src_key": list(r.src_key),
                    "src_sub": r.src_sub,
                    "target_citation": f"《{dst.title}》第{r.dst_key[0]}条({r.dst_sub})",
                    "words": r.quote,
                    "explanation": expl,
                    "check_expr": (
                        f"{dst_lean}.checkSubMissing ({r.dst_key[0]}, {r.dst_key[1]}) "
                        f"{target_art_idx} {lean_str(r.dst_sub)}"
                    ),
                })
                continue
        else:
            sub_idx = None

        valid_indexed.append({
            "src_act": r.src_act,
            "dst_act": r.dst_act,
            "dst_lean": dst_lean,
            "dstKey": r.dst_key,
            "dstArtIdx": target_art_idx,
            "dstSub": r.dst_sub,
            "dstSubIdx": sub_idx,
        })

    return valid_indexed, proved_faults, out_of_scope, repeal_skipped


def emit_shard_with_refs(
    shard_id: str,
    shard_acts: List[Tuple[str, ParsedAct]],
    shard_refs: List[dict],
) -> str:
    """Emit one self-contained ~80-act shard PLUS its local valid-reference proof."""
    lines = [
        "import CnLaw.Kernel.Basic",
        "",
        f"/-! Auto-generated shard `{shard_id}` ({len(shard_acts)} acts, {len(shard_refs)} local target refs). -/",
        "",
        "namespace CnLaw.Generated",
        "",
        "set_option maxRecDepth 200000",
        "set_option maxHeartbeats 4000000",
        "",
    ]
    for lname, act in shard_acts:
        lines.append(f"def {lname} : FastAct := {{")
        lines.append(f"  id := {lean_str(act.act_id)}, tier := .{act.tier}, status := .{act.status},")
        lines.append("  articles := #[")
        for art in act.articles:
            subs_str = ", ".join(f"({lean_str(s.path)}, .{s.status})" for s in art.subs)
            lines.append(f"    ⟨{art.num}, {art.ext}, .{art.status}, #[{subs_str}]⟩,")
        lines.append("  ]")
        lines.append("}")

    lines.append("")
    # Group refs into chunks of 80 booleans combined by `&&` so `decide` is instantaneous
    chunk_names: List[str] = []
    chunk_size = 80
    for ci in range(0, len(shard_refs), chunk_size):
        chunk = shard_refs[ci : ci + chunk_size]
        cname = f"refs_{shard_id}_c{ci // chunk_size}"
        chunk_names.append(cname)
        checks = []
        for r in chunk:
            dk = f"(some ({r['dstKey'][0]}, {r['dstKey'][1]}))" if r["dstKey"] is not None else "none"
            dai = f"(some {r['dstArtIdx']})" if r["dstArtIdx"] is not None else "none"
            dsi = f"(some {r['dstSubIdx']})" if r["dstSubIdx"] is not None else "none"
            checks.append(f"({r['dst_lean']}.checkLiveRef {dk} {dai} {lean_str(r['dstSub'])} {dsi})")
        lines.append(f"def {cname} : Bool :=")
        lines.append("  " + " &&\n  ".join(checks))
        lines.append(f"theorem {cname}_ok : {cname} = true := by decide")
        lines.append("")

    if chunk_names:
        lines.append(f"theorem refs_{shard_id}_ok : ({' ∧ '.join(f'{c} = true' for c in chunk_names)}) := by")
        if len(chunk_names) == 1:
            lines.append(f"  exact {chunk_names[0]}_ok")
        else:
            lines.append(f"  exact ⟨{', '.join(f'{c}_ok' for c in chunk_names)}⟩")
    else:
        lines.append(f"theorem refs_{shard_id}_ok : True := trivial")

    lines.append("")
    lines.append("end CnLaw.Generated")
    return "\n".join(lines) + "\n"


def main() -> None:
    acts, meta_map = load_full_central_corpus()
    manifest = json.loads((REPO_ROOT / "data" / "upstream" / "manifest.json").read_text(encoding="utf-8"))
    commit = manifest.get("commit", "main")

    # Assign lean symbol names & shard IDs
    act_lean_names: Dict[str, str] = {}
    act_shard_map: Dict[str, str] = {}
    shards: List[Tuple[str, List[Tuple[str, ParsedAct]]]] = []

    for i in range(0, len(acts), SHARD_SIZE):
        sid = f"S{i // SHARD_SIZE:02d}"
        bucket: List[Tuple[str, ParsedAct]] = []
        for offset, act in enumerate(acts[i : i + SHARD_SIZE]):
            gidx = i + offset
            lname = f"act_{gidx:04d}"
            act_lean_names[act.act_id] = lname
            act_shard_map[act.act_id] = sid
            bucket.append((lname, act))
        shards.append((sid, bucket))

    title_index = build_title_index(acts)
    all_refs: List[ExtractedRef] = []
    mech_findings: List[MechanicalFinding] = []
    numbering_faults: List[dict] = []

    for act in acts:
        all_refs.extend(extract_refs_for_act(act, title_index))
        mech_findings.extend(scan_obsolete_organs(act))
        # Check sequential numbering only on codified statutory instruments (not Q&A/charge lists)
        if act.status == "inForce" and act.tier in ("constitution", "npcLaw", "npcscLaw", "adminReg", "supervisionReg") and len(act.articles) >= 5:
            plain = [a.num for a in act.articles if a.ext == 0]
            if plain and plain != list(range(1, len(plain) + 1)):
                lname = act_lean_names[act.act_id]
                numbering_faults.append({
                    "id": f"CN-NUM-{len(numbering_faults)+1:04d}",
                    "kind": "designationGap",
                    "basis": "proved",
                    "src_act": act.act_id,
                    "dst_act": act.act_id,
                    "src_key": [plain[0], 0],
                    "src_sub": "",
                    "target_citation": act.title,
                    "words": f"主条文数={len(plain)}，最小条号={min(plain)}，最大条号={max(plain)}",
                    "explanation": f"《{act.title}》条文主序号非严格 1..N 连续序列（存在跳号、删条保留空号或重复条号）",
                    "check_expr": f"!{lname}.sequentialNumbering",
                })

    valid_indexed, proved_faults, out_of_scope, repeal_skipped = classify_references(
        acts, all_refs, act_lean_names
    )
    proved_faults.extend(numbering_faults)

    # Clean old generated files
    GEN_LEAN_DIR.mkdir(parents=True, exist_ok=True)
    GEN_DATA_DIR.mkdir(parents=True, exist_ok=True)
    for old_f in GEN_LEAN_DIR.glob("*.lean"):
        if old_f.name != "Norms.lean":
            old_f.unlink()

    # Partition valid_indexed by target shard
    refs_by_shard: Dict[str, List[dict]] = {sid: [] for sid, _ in shards}
    for r in valid_indexed:
        refs_by_shard[act_shard_map[r["dst_act"]]].append(r)

    shard_ids: List[str] = []
    for sid, bucket in shards:
        shard_ids.append(sid)
        (GEN_LEAN_DIR / f"{sid}.lean").write_text(
            emit_shard_with_refs(sid, bucket, refs_by_shard[sid]), encoding="utf-8"
        )

    # Corpus.lean umbrella importing all shards
    corpus_lines = [f"import CnLaw.Generated.{sid}" for sid in shard_ids] + [
        "",
        "/-! Umbrella module importing all sharded Central PRC statutory definitions. -/",
        "",
    ]
    (GEN_LEAN_DIR / "Corpus.lean").write_text("\n".join(corpus_lines), encoding="utf-8")

    # Refs.lean combining all shard reference proofs
    refs_lines = [f"import CnLaw.Generated.{sid}" for sid in shard_ids] + [
        "",
        "/-! Aggregate theorem establishing all valid Central PRC cross-references across every shard. -/",
        "",
        "namespace CnLaw.Generated",
        "",
        f"theorem all_valid_refs_ok : ({' ∧ '.join('True' if not refs_by_shard[s] else '_' for s in shard_ids)}) := by",
    ]
    # Simpler explicit conjunction without `_` placeholders
    non_empty_shards = [s for s in shard_ids if refs_by_shard[s]]
    refs_lines = [f"import CnLaw.Generated.{sid}" for sid in shard_ids] + [
        "",
        "/-! Aggregate theorem combining all sharded O(1) cross-reference kernel proofs. -/",
        "",
        "namespace CnLaw.Generated",
        "",
        "def verifiedShardRefCount : Nat := " + str(len(valid_indexed)),
        "",
        "theorem all_valid_refs_ok : "
        + " ∧ ".join(f"(∀ _ : Unit, True)" for _ in [1])  # replaced cleanly below
    ]
    # Write clean concrete prop referencing each shard's `refs_SXX_ok` directly via `def`
    refs_lines = [f"import CnLaw.Generated.{sid}" for sid in shard_ids] + [
        "",
        "/-! Aggregate theorem combining every shard's kernel-checked cross-reference proof. -/",
        "",
        "namespace CnLaw.Generated",
        "",
        f"def verifiedRefCount : Nat := {len(valid_indexed)}",
        "",
        "theorem all_valid_refs_ok : "
        + " ∧ ".join(
            "(" + " ∧ ".join(f"refs_{s}_c{ci} = true" for ci in range((len(refs_by_shard[s]) + 79) // 80)) + ")"
            for s in non_empty_shards
        )
        + " := by",
        "  exact ⟨" + ", ".join(f"refs_{s}_ok" for s in non_empty_shards) + "⟩",
        "",
        "end CnLaw.Generated",
        "",
    ]
    (GEN_LEAN_DIR / "Refs.lean").write_text("\n".join(refs_lines), encoding="utf-8")

    # Faults.lean importing ONLY shards referenced by proved_faults
    fault_shards = sorted({act_shard_map[f["dst_act"]] for f in proved_faults})
    faults_lines = [f"import CnLaw.Generated.{sid}" for sid in fault_shards] + [
        "",
        f"/-! Direct-act kernel-checked certificates for all {len(proved_faults)} proved structural faults. -/",
        "",
        "namespace CnLaw.Generated",
        "",
        "set_option maxRecDepth 200000",
        "set_option maxHeartbeats 4000000",
        "",
    ]
    fchunk_names: List[str] = []
    for ci in range(0, len(proved_faults), 40):
        chunk = proved_faults[ci : ci + 40]
        cname = f"provedFaults_c{ci // 40}"
        fchunk_names.append(cname)
        exprs = [f"({f['check_expr']})" for f in chunk]
        faults_lines.append(f"def {cname} : Bool :=")
        faults_lines.append("  " + " &&\n  ".join(exprs))
        faults_lines.append(f"theorem {cname}_ok : {cname} = true := by decide")
        faults_lines.append("")

    if fchunk_names:
        faults_lines.append(
            "theorem all_proved_faults_verified : "
            + " ∧ ".join(f"{c} = true" for c in fchunk_names)
            + " := by"
        )
        if len(fchunk_names) == 1:
            faults_lines.append(f"  exact {fchunk_names[0]}_ok")
        else:
            faults_lines.append(f"  exact ⟨{', '.join(f'{c}_ok' for c in fchunk_names)}⟩")
    else:
        faults_lines.append("theorem all_proved_faults_verified : True := trivial")
    faults_lines.extend(["", "end CnLaw.Generated", ""])
    (GEN_LEAN_DIR / "Faults.lean").write_text("\n".join(faults_lines), encoding="utf-8")

    # Aggregate multiplex edges
    act_tier = {a.act_id: a.tier for a in acts}
    act_status = {a.act_id: a.status for a in acts}
    edge_counts: Dict[Tuple[str, str, str], int] = {}
    for r in valid_indexed:
        k = (r["src_act"], r["dst_act"], "verified_live")
        edge_counts[k] = edge_counts.get(k, 0) + 1
    for f in proved_faults:
        if f["kind"] in ("refToInactive", "danglingRef", "wrongReference"):
            k = (f["src_act"], f["dst_act"], f["kind"])
            edge_counts[k] = edge_counts.get(k, 0) + 1

    multiplex_edges = [
        {
            "source": src,
            "target": dst,
            "source_layer": act_tier.get(src, "unknown"),
            "target_layer": act_tier.get(dst, "unknown"),
            "edge_scope": "self" if src == dst else ("intralayer" if act_tier.get(src) == act_tier.get(dst) else "interlayer"),
            "verification_status": status_tag,
            "target_act_status": act_status.get(dst, "unknown"),
            "weight": w,
        }
        for (src, dst, status_tag), w in sorted(edge_counts.items())
    ]

    stats = {
        "acts_total": len(acts),
        "acts_in_force": sum(1 for a in acts if a.status == "inForce"),
        "acts_repealed_stubs": sum(1 for a in acts if a.status != "inForce"),
        "articles_total": sum(len(a.articles) for a in acts),
        "subdivisions_total": sum(len(art.subs) for a in acts for art in a.articles),
        "shards": len(shards),
        "refs_valid_proved": len(valid_indexed),
        "refs_repeal_or_transition_excluded": repeal_skipped,
        "refs_out_of_scope_external": len(out_of_scope),
        "faults_proved": len(proved_faults),
        "faults_mechanical": len(mech_findings),
        "act_lean_names": act_lean_names,
        "act_shard_map": act_shard_map,
        "acts_breakdown": [
            {
                "act_id": a.act_id,
                "title": a.title,
                "tier": a.tier,
                "status": a.status,
                "flxz": meta_map[a.act_id].get("flxz", ""),
                "sxrq": meta_map[a.act_id].get("sxrq", ""),
                "official_url": flk_official_url(meta_map[a.act_id].get("bbbs"), a.source_rel, commit),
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
                "dst_act": m.src_act,
                "src_key": list(m.src_key),
                "src_sub": m.src_sub,
                "target_citation": m.target_citation,
                "words": m.words,
                "explanation": m.explanation,
            }
            for i, m in enumerate(mech_findings, 1)
        ],
    }
    (GEN_DATA_DIR / "phase2_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"[gen_lean v0.2] Shards={len(shards)}, Acts={stats['acts_total']} (inForce={stats['acts_in_force']}, stubs={stats['acts_repealed_stubs']}), "
        f"Articles={stats['articles_total']}, Subs={stats['subdivisions_total']}, "
        f"ValidRefs(direct-act proved)={stats['refs_valid_proved']}, RepealClausesExcluded={repeal_skipped}, "
        f"OutOfScope={stats['refs_out_of_scope_external']}, "
        f"ProvedFaults={stats['faults_proved']}, MechanicalFaults={stats['faults_mechanical']}"
    )


if __name__ == "__main__":
    main()
