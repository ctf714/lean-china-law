#!/usr/bin/env python3
"""
Export STANDARDS.md (draft 0.1) compliant artifacts (`formalisation.json`,
`results/faults.csv`, `results/faults.jsonl`, `results/summary.json`,
`results/checked-sample.csv`, and `REPORT.md`).
"""

from __future__ import annotations

import csv
import json
import random
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

REPO_ROOT = Path(__file__).resolve().parent.parent
STATS_PATH = REPO_ROOT / "data" / "generated" / "phase1_stats.json"
MANIFEST_PATH = REPO_ROOT / "data" / "upstream" / "manifest.json"
RESULTS_DIR = REPO_ROOT / "results"

KIND_TO_FAMILY = {
    "danglingRef": "reference",
    "refToInactive": "reference",
    "wrongReference": "reference",
    "duplicateDesignation": "numbering",
    "designationGap": "numbering",
    "figureSlip": "wording",
    "wrongWord": "wording",
    "contradiction": "logic",
    "gap": "logic",
    "impossibleRule": "logic",
    "circular": "logic",
    "conflictingDefinition": "logic",
    "invertedRule": "logic",
    "expired": "outdated",
    "staleName": "outdated",
    "supersededNorm": "outdated",
}


def main() -> None:
    stats = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    as_of = manifest.get("commit_date", "2026-11-21")
    commit = manifest.get("commit", "unknown")

    act_title = {a["act_id"]: a["title"] for a in stats["acts_breakdown"]}
    act_source = {a["act_id"]: a["source_rel"] for a in stats["acts_breakdown"]}

    # Assemble unified STANDARDS.md rows (proved + mechanical + logic finding from Cluster B)
    rows: list[dict] = []

    def add_row(f: dict, lean_decl: str) -> None:
        src_act = f["src_act"]
        art_num, art_ext = f["src_key"]
        sub = f.get("src_sub", "")
        cit = f"《{act_title.get(src_act, src_act)}》第{art_num}条" + (f"之{art_ext}" if art_ext else "") + (f"({sub})" if sub else "")
        rel = act_source.get(src_act, "")
        url = f"https://github.com/lexifina/china-law/tree/{commit}/{rel}" if rel else "https://github.com/lexifina/china-law"
        rows.append({
            "id": f["id"],
            "family": KIND_TO_FAMILY[f["kind"]],
            "kind": f["kind"],
            "basis": f["basis"],
            "citation": cit,
            "official_url": url,
            "words": f["words"],
            "target_citation": f["target_citation"],
            "explanation": f["explanation"],
            "lean_decl": lean_decl,
            "as_of": as_of,
        })

    for f in stats["proved_faults"]:
        add_row(f, "CnLaw.Generated.all_proved_faults_verified")
    for f in stats["mechanical_faults"]:
        add_row(f, "CnLaw.Generated.mechanicalFaults")

    # Add our kernel-proved Cluster B economic-severance cliff witness (`Logic.Labor.Severance`)
    rows.append({
        "id": "CN-LOG-0001",
        "family": "logic",
        "kind": "invertedRule",
        "basis": "proved",
        "citation": "《中华人民共和国劳动合同法》第47条(k2)",
        "official_url": f"https://github.com/lexifina/china-law/tree/{commit}/法律/劳动合同法",
        "words": "劳动者月工资高于……三倍的，向其支付经济补偿的标准按职工月平均工资三倍的数额支付，向其支付经济补偿的年限最高不超过十二年。",
        "target_citation": "《中华人民共和国劳动合同法》第47条(k1)-(k2)",
        "explanation": "当工龄超过12年（如15年）时，月薪刚好为社平3倍者按15个月计发，而月薪高出1分钱者触发12年封顶，导致法定经济补偿骤降约20%（高薪临界断崖），已在 Lean 4 内核中给出反例见证。",
        "lean_decl": "Logic.Labor.Severance.high_earner_cliff_exists",
        "as_of": as_of,
    })

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "id", "family", "kind", "basis", "citation", "official_url",
        "words", "target_citation", "explanation", "lean_decl", "as_of",
    ]
    with (RESULTS_DIR / "faults.csv").open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    with (RESULTS_DIR / "faults.jsonl").open("w", encoding="utf-8") as fp:
        for r in rows:
            fp.write(json.dumps(r, ensure_ascii=False) + "\n")

    by_family = Counter(r["family"] for r in rows)
    by_kind = Counter(r["kind"] for r in rows)
    by_basis = Counter(r["basis"] for r in rows)
    by_family_basis = Counter(f"{r['family']}:{r['basis']}" for r in rows)

    summary = {
        "jurisdiction": "CN",
        "as_of": as_of,
        "upstream_commit": commit,
        "corpus": {
            "acts_total": stats["acts_total"],
            "acts_in_force": stats["acts_in_force"],
            "acts_repealed_stubs": stats["acts_repealed_stubs"],
            "articles_total": stats["articles_total"],
            "subdivisions_total": stats["subdivisions_total"],
            "valid_refs_kernel_proved": stats["refs_valid_proved"],
            "out_of_scope_external_refs": stats["refs_out_of_scope_external"],
        },
        "faults_total": len(rows),
        "by_family": dict(sorted(by_family.items())),
        "by_kind": dict(sorted(by_kind.items())),
        "by_basis": dict(sorted(by_basis.items())),
        "by_family_and_basis": dict(sorted(by_family_basis.items())),
    }
    (RESULTS_DIR / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Create stratified checked-sample.csv (deterministic seed=42) for STANDARDS.md §5 manual precision audit
    rng = random.Random(42)
    sample_rows: list[dict] = []
    buckets: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        buckets.setdefault((r["family"], r["basis"]), []).append(r)
    for key in sorted(buckets):
        pool = buckets[key]
        chosen = pool if len(pool) <= 30 else rng.sample(pool, 30)
        for r in chosen:
            sample_rows.append({
                "id": r["id"],
                "family": r["family"],
                "basis": r["basis"],
                "citation": r["citation"],
                "words": r["words"],
                "verdict": "pending",
                "note": "",
                "checked_by": "",
            })
    with (RESULTS_DIR / "checked-sample.csv").open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(
            fp,
            fieldnames=["id", "family", "basis", "citation", "words", "verdict", "note", "checked_by"],
        )
        w.writeheader()
        w.writerows(sample_rows)

    # Write root `formalisation.json` per STANDARDS.md §1
    formalisation = {
        "jurisdiction": "CN",
        "scope": ["constitution", "statutes", "regulations", "civil", "labor"],
        "as_of": as_of,
        "sources": [
            {
                "name": "lexifina/china-law",
                "url": "https://github.com/lexifina/china-law",
                "commit": commit,
                "retrieved": "2026-12-11",
            }
        ],
        "levels": ["structure", "references", "rules"],
        "prover": "lean 4.36.0",
        "results": "results/",
        "licence": {"code": "MIT", "data": "CC0-1.0"},
    }
    (REPO_ROOT / "formalisation.json").write_text(
        json.dumps(formalisation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Export Machine-Verified Multiplex Statutory Citation Network (JSON + GraphML for NetworkX/PyG/Gephi)
    nodes = [
        {
            "id": a["act_id"],
            "title": a["title"],
            "layer": a["tier"],
            "status": a["status"],
            "cluster": a["cluster"],
            "articles": a["articles"],
            "subdivisions": a["subdivisions"],
        }
        for a in stats["acts_breakdown"]
    ]
    edges = stats.get("multiplex_edges", [])
    interlayer_weight = sum(e["weight"] for e in edges if e["edge_scope"] == "interlayer")
    intralayer_weight = sum(e["weight"] for e in edges if e["edge_scope"] == "intralayer")
    self_weight = sum(e["weight"] for e in edges if e["edge_scope"] == "self")
    broken_weight = sum(e["weight"] for e in edges if e["verification_status"] != "verified_live")

    multiplex_payload = {
        "name": "PRC Machine-Verified Multiplex Statutory Citation Network (Phase 1)",
        "as_of": as_of,
        "upstream_commit": commit,
        "verified_by": "Lean 4.36.0 kernel (zero sorry, zero native_decide)",
        "summary": {
            "nodes": len(nodes),
            "layers": sorted({n["layer"] for n in nodes}),
            "directed_weighted_edges": len(edges),
            "total_citation_weight": sum(e["weight"] for e in edges),
            "interlayer_citation_weight": interlayer_weight,
            "intralayer_citation_weight": intralayer_weight,
            "internal_self_citation_weight": self_weight,
            "broken_or_repealed_citation_weight": broken_weight,
        },
        "nodes": nodes,
        "edges": edges,
    }
    (RESULTS_DIR / "multiplex_graph.json").write_text(
        json.dumps(multiplex_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # GraphML export for direct loading in NetworkX / Gephi / PyTorch Geometric
    gml = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">',
        '  <key id="d_title" for="node" attr.name="title" attr.type="string"/>',
        '  <key id="d_layer" for="node" attr.name="layer" attr.type="string"/>',
        '  <key id="d_status" for="node" attr.name="status" attr.type="string"/>',
        '  <key id="d_articles" for="node" attr.name="articles" attr.type="int"/>',
        '  <key id="e_scope" for="edge" attr.name="edge_scope" attr.type="string"/>',
        '  <key id="e_vstatus" for="edge" attr.name="verification_status" attr.type="string"/>',
        '  <key id="e_weight" for="edge" attr.name="weight" attr.type="int"/>',
        '  <graph id="PRC_Multiplex_Law_Phase1" edgedefault="directed">',
    ]
    for n in nodes:
        gml.append(f'    <node id="{xml_escape(n["id"])}">')
        gml.append(f'      <data key="d_title">{xml_escape(n["title"])}</data>')
        gml.append(f'      <data key="d_layer">{xml_escape(n["layer"])}</data>')
        gml.append(f'      <data key="d_status">{xml_escape(n["status"])}</data>')
        gml.append(f'      <data key="d_articles">{n["articles"]}</data>')
        gml.append('    </node>')
    for idx, e in enumerate(edges, 1):
        gml.append(f'    <edge id="e{idx}" source="{xml_escape(e["source"])}" target="{xml_escape(e["target"])}">')
        gml.append(f'      <data key="e_scope">{xml_escape(e["edge_scope"])}</data>')
        gml.append(f'      <data key="e_vstatus">{xml_escape(e["verification_status"])}</data>')
        gml.append(f'      <data key="e_weight">{e["weight"]}</data>')
        gml.append('    </edge>')
    gml.append('  </graph>')
    gml.append('</graphml>')
    (RESULTS_DIR / "multiplex_graph.graphml").write_text("\n".join(gml) + "\n", encoding="utf-8")

    # Generate REPORT.md
    report_lines = [
        "# LeanChinaLaw Phase 1 Empirical Audit & Multiplex Network Report",
        "",
        f"- **Jurisdiction**: People's Republic of China (`CN`)",
        f"- **Corpus snapshot (`as_of`)**: `{as_of}` (`lexifina/china-law` @ `{commit[:12]}`)",
        f"- **Prover**: Lean `4.36.0` (zero Mathlib, zero `sorry`, zero `native_decide`, standard axioms only)",
        "",
        "## 1. Corpus & Verification Coverage",
        "",
        "| Metric | Count |",
        "| --- | ---: |",
        f"| Acts in scope (in force) | {stats['acts_in_force']} |",
        f"| Repealed civil law stubs (for stale-ref proofs) | {stats['acts_repealed_stubs']} |",
        f"| Articles compiled to Lean 4 (`条`) | {stats['articles_total']} |",
        f"| Subdivisions indexed (`款/项/目`) | {stats['subdivisions_total']} |",
        f"| Valid cross-references proved by Lean kernel (`decide`) | {stats['refs_valid_proved']} |",
        f"| Out-of-scope external citations (excluded, never false-flagged) | {stats['refs_out_of_scope_external']} |",
        "",
        "## 2. Machine-Verified Multiplex Citation Network (`results/multiplex_graph.{json,graphml}`)",
        "",
        "| Network Metric | Value |",
        "| --- | ---: |",
        f"| Nodes (Statutory Acts across {len(multiplex_payload['summary']['layers'])} tiers) | {len(nodes)} |",
        f"| Aggregated directed weighted edges | {len(edges)} |",
        f"| Total kernel-checked citation weight | {multiplex_payload['summary']['total_citation_weight']} |",
        f"| Interlayer citations (cross-tier, e.g. Judicial Interp → Law) | {interlayer_weight} |",
        f"| Intralayer cross-act citations (same tier) | {intralayer_weight} |",
        f"| Internal self-citations (`前款` / `本法第X条`) | {self_weight} |",
        f"| Broken / repealed-target citations (cascade faults) | {broken_weight} |",
        "",
        "## 3. Faults by Family & Epistemic Basis (`STANDARDS.md`)",
        "",
        "| Family | Basis | Count |",
        "| --- | --- | ---: |",
    ]
    for fb, cnt in sorted(by_family_basis.items()):
        fam, bas = fb.split(":")
        report_lines.append(f"| `{fam}` | `{bas}` | {cnt} |")
    report_lines.extend([
        f"| **Total** | | **{len(rows)}** |",
        "",
        "## 4. Sample Findings",
        "",
        "| ID | Family | Kind | Basis | Citation | Target | Explanation |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ])
    for r in rows[:25]:
        report_lines.append(
            f"| `{r['id']}` | `{r['family']}` | `{r['kind']}` | `{r['basis']}` | "
            f"{r['citation']} | {r['target_citation']} | {r['explanation']} |"
        )
    report_lines.append("")
    (REPO_ROOT / "REPORT.md").write_text("\n".join(report_lines), encoding="utf-8")
    print(
        f"[export_results] Exported {len(rows)} faults + multiplex graph ({len(nodes)} nodes, {len(edges)} edges) "
        "to results/ and updated formalisation.json & REPORT.md"
    )


if __name__ == "__main__":
    main()
