#!/usr/bin/env python3
"""
Rigorous Complex Network Analysis & Cascading Failure Robustness Suite
for the Machine-Verified PRC Multiplex Statutory Citation Network (`v0.2`).

Outputs:
  - `results/network_metrics.json`: Full reproducible metrics for paper tables
  - `paper/figures/fig1_interlayer_matrix.png` (300 DPI)
  - `paper/figures/fig2_degree_ccdf.png` (300 DPI)
  - `paper/figures/fig3_robustness_cascade.png` (300 DPI)
  - `paper/figures/fig4_fault_taxonomy.png` (300 DPI)
"""

from __future__ import annotations

import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
GRAPH_JSON = REPO_ROOT / "results" / "multiplex_graph.json"
FAULTS_JSONL = REPO_ROOT / "results" / "faults.jsonl"
OUT_METRICS = REPO_ROOT / "results" / "network_metrics.json"
FIG_DIR = REPO_ROOT / "paper" / "figures"

# Clean English publication style
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 11.5,
    "axes.labelsize": 10.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

LAYER_ORDER = [
    ("L1_Const", "L1: Constitution"),
    ("L2_Law", "L2: National Laws"),
    ("L3_AdminReg", "L3: Admin & Sup. Regs"),
    ("L4_DeptRule", "L4: Dept Rules"),
    ("L5_JudInterp", "L5: Judicial Interps"),
    ("L6_Repealed", "L6: Repealed Stubs"),
]


def map_layer_code(node: dict) -> str:
    if node["status"] != "inForce":
        return "L6_Repealed"
    t = node["layer"]
    if t == "constitution":
        return "L1_Const"
    if t in ("npcLaw", "npcscLaw", "legislativeInterp"):
        return "L2_Law"
    if t in ("adminReg", "supervisionReg"):
        return "L3_AdminReg"
    if t == "deptRule":
        return "L4_DeptRule"
    return "L5_JudInterp"


def gini(values: list[float]) -> float:
    arr = np.sort(np.array(values, dtype=float))
    n = len(arr)
    if n == 0 or arr.sum() == 0:
        return 0.0
    idx = np.arange(1, n + 1)
    return float((2.0 * np.sum(idx * arr)) / (n * np.sum(arr)) - (n + 1.0) / n)


def mle_powerlaw_alpha(values: list[int], k_min: int = 2) -> tuple[float, float, int]:
    """Discrete Clauset-Shalizi-Newman MLE power-law exponent alpha + standard error."""
    tail = [v for v in values if v >= k_min]
    n = len(tail)
    if n < 5:
        return (0.0, 0.0, n)
    s = sum(math.log(v / (k_min - 0.5)) for v in tail)
    alpha = 1.0 + n / s
    sigma = (alpha - 1.0) / math.sqrt(n)
    return (round(alpha, 3), round(sigma, 3), n)


def short_en_title(cn_title: str) -> str:
    """Compact English gloss for top statutory hubs in publication charts."""
    mapping = {
        "中华人民共和国民法典": "Civil Code (2020)",
        "中华人民共和国刑法": "Criminal Law",
        "中华人民共和国刑事诉讼法": "Criminal Procedure Law",
        "中华人民共和国民事诉讼法": "Civil Procedure Law",
        "中华人民共和国行政处罚法": "Admin. Penalty Law",
        "中华人民共和国公司法": "Company Law (2023)",
        "中华人民共和国行政诉讼法": "Admin. Litigation Law",
        "中华人民共和国宪法": "Constitution",
        "中华人民共和国劳动合同法": "Labor Contract Law",
        "中华人民共和国劳动法": "Labor Law",
        "中华人民共和国著作权法": "Copyright Law (2020)",
        "中华人民共和国治安管理处罚法": "Public Security Penalty Law",
        "中华人民共和国环境保护法": "Environmental Prot. Law*",
        "中华人民共和国水污染防治法": "Water Pollution Law*",
        "中华人民共和国执业医师法": "Practicing Physicians Law*",
        "中华人民共和国审计法": "Audit Law (2021)",
        "中华人民共和国文物保护法": "Cultural Relics Law (2024)",
        "中华人民共和国行政许可法": "Admin. Licensing Law",
        "中华人民共和国行政复议法": "Admin. Reconsideration Law",
        "中华人民共和国安全生产法": "Work Safety Law",
        "中华人民共和国对外贸易法": "Foreign Trade Law",
        "中华人民共和国海洋环境保护法": "Marine Env. Prot. Law*",
        "中华人民共和国海关法": "Customs Law",
        "中华人民共和国税收征收管理法": "Tax Collection Law",
        "中华人民共和国继承法": "Succession Law*",
        "中华人民共和国固体废物污染环境防治法": "Solid Waste Law*",
        "中华人民共和国放射性污染防治法": "Radioactive Pollution Law*",
        "中华人民共和国婚姻法": "Marriage Law*",
        "中华人民共和国学位条例": "Academic Degrees Reg.*",
        "中华人民共和国土壤污染防治法": "Soil Pollution Law*",
        "中华人民共和国反不正当竞争法": "Anti-Unfair Competition Law",
        "中华人民共和国专利法": "Patent Law (2020)",
        "中华人民共和国企业所得税法": "Enterprise Income Tax Law",
        "中华人民共和国企业破产法": "Enterprise Bankruptcy Law",
    }
    return mapping.get(cn_title, cn_title.replace("中华人民共和国", "")[:16])


def simulate_attack_curve(G_undir: nx.Graph, order: list[str], steps: int = 80) -> tuple[list[float], list[float], float]:
    """Compute relative LCC size S(q) along removal order and Schneider robustness R."""
    n = G_undir.number_of_nodes()
    if n == 0:
        return ([0.0], [0.0], 0.0)
    H = G_undir.copy()
    lcc_sizes = []
    # Evaluate LCC size across full removal for exact Schneider R, sample curve points
    max_steps = min(n, len(order))
    R_sum = 0.0
    qs, ss = [0.0], [len(max(nx.connected_components(H), key=len)) / n if H.number_of_nodes() else 0.0]
    for k in range(1, max_steps + 1):
        u = order[k - 1]
        if u in H:
            H.remove_node(u)
        if H.number_of_nodes() == 0:
            s_val = 0.0
        else:
            s_val = len(max(nx.connected_components(H), key=len)) / n
        R_sum += s_val
        if k <= 300 and (k <= 30 or k % 5 == 0):
            qs.append(k / n)
            ss.append(s_val)
    R = R_sum / n
    return (qs, ss, round(R, 4))


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    graph = json.loads(GRAPH_JSON.read_text(encoding="utf-8"))
    faults = [json.loads(ln) for ln in FAULTS_JSONL.read_text(encoding="utf-8").splitlines() if ln.strip()]

    nodes = graph["nodes"]
    edges = graph["edges"]
    node_map = {n["id"]: n for n in nodes}

    # Build directed weighted cross-act graph (all acts + live-only subgraph)
    G = nx.DiGraph()
    for n in nodes:
        G.add_node(n["id"], layer_code=map_layer_code(n), **n)

    self_citation_weight = 0
    for e in edges:
        if e["source"] == e["target"]:
            self_citation_weight += e["weight"]
            continue
        u, v, w = e["source"], e["target"], e["weight"]
        if G.has_edge(u, v):
            G[u][v]["weight"] += w
            if e["verification_status"] != "verified_live":
                G[u][v]["broken_weight"] += w
        else:
            G.add_edge(
                u, v,
                weight=w,
                broken_weight=w if e["verification_status"] != "verified_live" else 0,
                edge_scope=e["edge_scope"],
            )

    live_ids = [n["id"] for n in nodes if n["status"] == "inForce"]
    G_live = G.subgraph(live_ids).copy()
    G_live_undir = G_live.to_undirected()
    # Active connected core (nodes with degree >= 1 in G_live)
    active_conn_nodes = [u for u in G_live.nodes() if G_live.degree(u) > 0]
    G_conn_undir = G_live_undir.subgraph(active_conn_nodes).copy()

    # 1. Global & Per-Layer Topology
    in_degs = [G.in_degree(u) for u in G.nodes()]
    in_strengths = [G.in_degree(u, weight="weight") for u in G.nodes()]
    out_degs = [G.out_degree(u) for u in G.nodes()]
    out_strengths = [G.out_degree(u, weight="weight") for u in G.nodes()]

    alpha_in, se_in, n_tail_in = mle_powerlaw_alpha(in_degs, k_min=2)
    alpha_str, se_str, n_tail_str = mle_powerlaw_alpha(in_strengths, k_min=5)

    wccs = sorted([len(c) for c in nx.weakly_connected_components(G)], reverse=True)
    sccs = sorted([len(c) for c in nx.strongly_connected_components(G)], reverse=True)

    # Layer-level statistics
    layer_codes = [c for c, _ in LAYER_ORDER]
    layer_stats = {}
    for lc, lname in LAYER_ORDER:
        l_nodes = [u for u, d in G.nodes(data=True) if d["layer_code"] == lc]
        layer_stats[lc] = {
            "label": lname,
            "nodes": len(l_nodes),
            "articles": sum(node_map[u]["articles"] for u in l_nodes),
            "mean_in_deg": round(float(np.mean([G.in_degree(u) for u in l_nodes])) if l_nodes else 0.0, 3),
            "mean_out_deg": round(float(np.mean([G.out_degree(u) for u in l_nodes])) if l_nodes else 0.0, 3),
            "total_in_weight": int(sum(G.in_degree(u, weight="weight") for u in l_nodes)),
            "total_out_weight": int(sum(G.out_degree(u, weight="weight") for u in l_nodes)),
        }

    # 2. 6x6 Interlayer Coupling Matrix (citation weight + distinct edge count)
    mat_weight = np.zeros((6, 6), dtype=int)
    mat_edges = np.zeros((6, 6), dtype=int)
    mat_broken = np.zeros((6, 6), dtype=int)
    code_to_idx = {c: i for i, (c, _) in enumerate(LAYER_ORDER)}
    for u, v, d in G.edges(data=True):
        i = code_to_idx[G.nodes[u]["layer_code"]]
        j = code_to_idx[G.nodes[v]["layer_code"]]
        mat_weight[i, j] += d["weight"]
        mat_edges[i, j] += 1
        mat_broken[i, j] += d["broken_weight"]

    # 3. Centrality & Top Hubs
    pr = nx.pagerank(G, alpha=0.85, weight="weight")
    btw = nx.betweenness_centrality(G, normalized=True)
    # Count kernel-proved faults pointing to each target act
    target_fault_counts = Counter()
    for e in edges:
        if e["verification_status"] != "verified_live" and e["source"] != e["target"]:
            target_fault_counts[e["target"]] += e["weight"]

    top_hubs = []
    for u in sorted(G.nodes(), key=lambda x: (-G.in_degree(x, weight="weight"), -G.in_degree(x)))[:15]:
        n = node_map[u]
        top_hubs.append({
            "id": u,
            "title": n["title"],
            "en_title": short_en_title(n["title"]),
            "layer": G.nodes[u]["layer_code"],
            "status": n["status"],
            "articles": n["articles"],
            "in_deg": G.in_degree(u),
            "in_strength": int(G.in_degree(u, weight="weight")),
            "out_deg": G.out_degree(u),
            "pagerank": round(pr[u], 5),
            "betweenness": round(btw[u], 5),
            "downstream_proved_faults": int(target_fault_counts[u]),
        })

    # 4. Attack Robustness Simulation on connected in-force backbone (G_conn_undir)
    conn_in_order = sorted(G_conn_undir.nodes(), key=lambda u: (-G_live.in_degree(u, weight="weight"), -G_live.in_degree(u)))
    conn_pr_order = sorted(G_conn_undir.nodes(), key=lambda u: -pr[u])
    conn_art_order = sorted(G_conn_undir.nodes(), key=lambda u: -node_map[u]["articles"])

    q_in, s_in, R_in = simulate_attack_curve(G_conn_undir, conn_in_order)
    q_pr, s_pr, R_pr = simulate_attack_curve(G_conn_undir, conn_pr_order)
    q_art, s_art, R_art = simulate_attack_curve(G_conn_undir, conn_art_order)

    # Random attack baseline averaged over 30 seeds
    rng = random.Random(42)
    rand_Rs = []
    rand_ss_accum = None
    rand_q = None
    conn_list = list(G_conn_undir.nodes())
    for _ in range(30):
        perm = conn_list[:]
        rng.shuffle(perm)
        qr, sr, Rr = simulate_attack_curve(G_conn_undir, perm)
        rand_Rs.append(Rr)
        if rand_ss_accum is None:
            rand_q = qr
            rand_ss_accum = np.array(sr, dtype=float)
        else:
            rand_ss_accum += np.array(sr, dtype=float)
    s_rand = (rand_ss_accum / 30.0).tolist()
    R_rand = round(float(np.mean(rand_Rs)), 4)

    # 5. Cascading Broken-Reference Load when top-k mother laws are revised/repealed
    live_laws_ranked = sorted(
        [u for u in G_live.nodes() if G.nodes[u]["layer_code"] == "L2_Law"],
        key=lambda u: (-G_live.in_degree(u), -G_live.in_degree(u, weight="weight")),
    )
    cascade_curve = []
    total_live_cross_weight = sum(d["weight"] for _, _, d in G_live.edges(data=True))
    for k in [1, 2, 3, 5, 10, 15, 20, 30, 50]:
        shocked = set(live_laws_ranked[:k])
        # Direct + 2-hop reverse reachability (acts citing shocked laws, and acts citing those acts)
        impacted = set()
        broken_w = 0
        for u, v, d in G_live.edges(data=True):
            if v in shocked and u not in shocked:
                impacted.add(u)
                broken_w += d["weight"]
        hop2 = set()
        for u, v, d in G_live.edges(data=True):
            if v in impacted and u not in shocked and u not in impacted:
                hop2.add(u)
        total_imp = len(impacted | hop2)
        cascade_curve.append({
            "top_k_laws": k,
            "direct_impacted_acts": len(impacted),
            "total_2hop_impacted_acts": total_imp,
            "pct_of_connected_live_acts": round(100.0 * total_imp / max(1, len(active_conn_nodes)), 2),
            "broken_citation_weight": int(broken_w),
            "pct_of_live_cross_weight": round(100.0 * broken_w / max(1, total_live_cross_weight), 2),
        })

    # 6. Greedy Minimum Coordinated Amendment Schedule for the 164 real proved reference faults
    # Which downstream acts hold the most proved faults? How fast can NPC Recording & Review clear 50%/80%/95%?
    faults_by_src = Counter()
    for f in faults:
        if f["family"] == "reference" and f["basis"] == "proved":
            src_title = f["citation"].split("》")[0].lstrip("《")
            faults_by_src[src_title] += 1
    sorted_faulty_acts = faults_by_src.most_common()
    total_ref_faults = sum(faults_by_src.values())
    cum = 0
    greedy_milestones = {}
    for idx_m, (_, cnt) in enumerate(sorted_faulty_acts, 1):
        cum += cnt
        pct = cum / max(1, total_ref_faults)
        for thresh in (0.5, 0.8, 0.9, 1.0):
            tkey = f"acts_for_{int(thresh*100)}pct"
            if tkey not in greedy_milestones and pct >= thresh:
                greedy_milestones[tkey] = idx_m

    # Top-10 target acts causing the most proved downstream faults (for Fig 4b)
    top_drift_targets = []
    for tid, cnt in target_fault_counts.most_common(10):
        n = node_map[tid]
        top_drift_targets.append({
            "id": tid,
            "title": n["title"],
            "en_title": short_en_title(n["title"]),
            "status": n["status"],
            "fault_count": int(cnt),
        })

    # Save full reproducible JSON metrics
    metrics = {
        "global": {
            "nodes_total": G.number_of_nodes(),
            "nodes_in_force": G_live.number_of_nodes(),
            "nodes_connected_in_force": len(active_conn_nodes),
            "cross_act_directed_edges": G.number_of_edges(),
            "cross_act_citation_weight": int(sum(d["weight"] for _, _, d in G.edges(data=True))),
            "internal_self_citation_weight": int(self_citation_weight),
            "density": round(nx.density(G), 6),
            "reciprocity": round(nx.reciprocity(G), 4),
            "largest_wcc_size": wccs[0] if wccs else 0,
            "largest_wcc_pct": round(100.0 * wccs[0] / G.number_of_nodes(), 2) if wccs else 0.0,
            "largest_scc_size": sccs[0] if sccs else 0,
            "gini_in_degree": round(gini(in_degs), 4),
            "gini_in_strength": round(gini(in_strengths), 4),
            "powerlaw_in_degree_alpha": alpha_in,
            "powerlaw_in_degree_se": se_in,
            "powerlaw_in_degree_tail_n": n_tail_in,
            "powerlaw_in_strength_alpha": alpha_str,
            "powerlaw_in_strength_se": se_str,
            "powerlaw_in_strength_tail_n": n_tail_str,
        },
        "layer_stats": layer_stats,
        "interlayer_matrix_weight": mat_weight.tolist(),
        "interlayer_matrix_edges": mat_edges.tolist(),
        "interlayer_matrix_broken": mat_broken.tolist(),
        "top_hubs": top_hubs,
        "robustness": {
            "schneider_R_random": R_rand,
            "schneider_R_article_size": R_art,
            "schneider_R_pagerank": R_pr,
            "schneider_R_in_degree": R_in,
            "vulnerability_ratio_rand_over_indeg": round(R_rand / max(1e-6, R_in), 2),
        },
        "cascade_curve": cascade_curve,
        "coordinated_amendment_schedule": {
            "total_proved_ref_faults": total_ref_faults,
            "distinct_faulty_downstream_acts": len(sorted_faulty_acts),
            "milestones": greedy_milestones,
            "top_5_faulty_downstream_acts": sorted_faulty_acts[:5],
        },
        "top_drift_targets": top_drift_targets,
    }
    OUT_METRICS.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ==================== GENERATE 4 PUBLICATION FIGURES ====================

    # Figure 1: 6x6 Interlayer Coupling Matrix Heatmap
    fig, ax = plt.subplots(figsize=(7.2, 5.6))
    log_mat = np.log10(mat_weight + 1.0)
    im = ax.imshow(log_mat, cmap="YlGnBu", aspect="auto")
    short_labels = ["L1: Const.", "L2: Laws", "L3: Admin Regs", "L4: Dept Rule", "L5: Jud. Interps", "L6: Repealed*"]
    ax.set_xticks(range(6))
    ax.set_yticks(range(6))
    ax.set_xticklabels(short_labels, rotation=28, ha="right")
    ax.set_yticklabels(short_labels)
    ax.set_xlabel("Cited Target Layer (Destination)")
    ax.set_ylabel("Citing Source Layer (Origin)")
    ax.set_title("Multiplex Interlayer Citation Weight Matrix (Central PRC Corpus, N = 1,327)")
    for i in range(6):
        for j in range(6):
            w = mat_weight[i, j]
            b = mat_broken[i, j]
            if w > 0:
                txt = f"{w}\n({b} fault)" if b > 0 else f"{w}"
                color = "white" if log_mat[i, j] > 2.0 else "#111827"
                ax.text(j, i, txt, ha="center", va="center", fontsize=8.5, fontweight="bold" if b > 0 else "normal", color=color)
            else:
                ax.text(j, i, "0", ha="center", va="center", fontsize=8, color="#9ca3af")
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label(r"$\log_{10}(\mathrm{Citation\ Weight} + 1)$")
    fig.savefig(FIG_DIR / "fig1_interlayer_matrix.png")
    plt.close(fig)

    # Figure 2: Log-Log CCDF of In-Degree & Weighted In-Strength
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.0))
    for ax, vals, title, xlabel, alpha_v, se_v, g_v, col in [
        (axes[0], [v for v in in_degs if v >= 1], "Unweighted In-Degree CCDF", "In-Degree $k_{\\mathrm{in}}$ (citing acts)", alpha_in, se_in, gini(in_degs), "#2563eb"),
        (axes[1], [v for v in in_strengths if v >= 1], "Weighted In-Strength CCDF", "Weighted In-Strength $s_{\\mathrm{in}}$ (citations)", alpha_str, se_str, gini(in_strengths), "#059669"),
    ]:
        xs = np.sort(np.unique(vals))
        ccdf = [sum(1 for v in vals if v >= x) / len(vals) for x in xs]
        ax.loglog(xs, ccdf, "o", markersize=4.5, color=col, alpha=0.85, label="Empirical CCDF")
        # Reference power-law slope line
        x_ref = np.linspace(max(2, xs[0]), xs[-1], 50)
        y_ref = (x_ref / x_ref[0]) ** (-(alpha_v - 1.0)) * ccdf[np.searchsorted(xs, x_ref[0])]
        ax.loglog(x_ref, y_ref, "--", color="#dc2626", lw=1.6, label=rf"MLE fit $\alpha={alpha_v:.2f}\pm{se_v:.2f}$")
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(r"$P(X \geq x)$")
        ax.grid(True, which="both", ls=":", alpha=0.45)
        ax.text(0.05, 0.12, f"Gini = {g_v:.3f}\nNon-zero acts = {len(vals)}", transform=ax.transAxes,
                fontsize=8.8, bbox=dict(boxstyle="round,pad=0.35", facecolor="#f8fafc", edgecolor="#cbd5e1"))
        ax.legend(loc="upper right", frameon=True)
    fig.suptitle("Heavy-Tail Concentration of Statutory Authority in China's Central Legal Network", y=1.02, fontweight="bold")
    fig.savefig(FIG_DIR / "fig2_degree_ccdf.png")
    plt.close(fig)

    # Figure 3: Attack Robustness & Cascading Broken-Reference Impact
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.2))
    ax0, ax1 = axes
    ax0.plot(rand_q, s_rand, "-", color="#64748b", lw=2.0, label=f"Random removal (R = {R_rand:.3f})")
    ax0.plot(q_art, s_art, "-.", color="#f59e0b", lw=1.8, label=f"By article count (R = {R_art:.3f})")
    ax0.plot(q_pr, s_pr, "--", color="#7c3aed", lw=2.0, label=f"Targeted PageRank (R = {R_pr:.3f})")
    ax0.plot(q_in, s_in, "-", color="#e11d48", lw=2.3, label=f"Targeted In-Strength (R = {R_in:.3f})")
    ax0.set_xlim(0, 0.25)
    ax0.set_ylim(0, 1.02)
    ax0.set_xlabel("Fraction of Removed Nodes $q$")
    ax0.set_ylabel("Relative Largest Component Size $S(q)$")
    ax0.set_title("(a) Structural Attack Robustness (Connected Backbone)")
    ax0.grid(True, ls=":", alpha=0.5)
    ax0.legend(loc="upper right", frameon=True, fontsize=8.3)

    ks = [c["top_k_laws"] for c in cascade_curve]
    pct_acts = [c["pct_of_connected_live_acts"] for c in cascade_curve]
    pct_w = [c["pct_of_live_cross_weight"] for c in cascade_curve]
    ax1.plot(ks, pct_acts, "o-", color="#2563eb", lw=2.1, label="% Connected Live Acts Impacted (2-hop)")
    ax1.plot(ks, pct_w, "s--", color="#e11d48", lw=2.1, label="% Live Cross-Act Citations Broken")
    ax1.set_xlabel("Top-$k$ Mother Laws Revised Without Downstream Sync")
    ax1.set_ylabel("Cascading Impact (%)")
    ax1.set_title("(b) Simulated Legislative Revision Cascade")
    ax1.grid(True, ls=":", alpha=0.5)
    ax1.legend(loc="lower right", frameon=True, fontsize=8.3)
    fig.savefig(FIG_DIR / "fig3_robustness_cascade.png")
    plt.close(fig)

    # Figure 4: Empirical Audit Breakdown & Top Statutory Drift Targets
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3))
    # Panel (a): Fault taxonomy
    cats = ["Stale Agency Name\n(outdated:mechanical)", "Ref. to Repealed Law\n(reference:proved)", "Dangling Art./Para.\n(reference:proved)", "Level-Word & Logic\n(proved)"]
    c_stale = sum(1 for f in faults if f["kind"] == "staleName")
    c_inact = sum(1 for f in faults if f["kind"] == "refToInactive")
    c_dang = sum(1 for f in faults if f["kind"] == "danglingRef")
    c_other = len(faults) - c_stale - c_inact - c_dang
    vals_a = [c_stale, c_inact, c_dang, c_other]
    cols_a = ["#f59e0b", "#e11d48", "#2563eb", "#7c3aed"]
    bars = axes[0].bar(cats, vals_a, color=cols_a, width=0.58)
    axes[0].set_ylabel("Fault Count")
    axes[0].set_title("(a) Audited Faults by Family & Basis (N = 650)")
    axes[0].tick_params(axis="x", labelsize=8.2)
    axes[0].grid(axis="y", ls=":", alpha=0.5)
    for bar, v in zip(bars, vals_a):
        axes[0].text(bar.get_x() + bar.get_width() / 2, v + 8, str(v), ha="center", va="bottom", fontweight="bold", fontsize=9)
    axes[0].set_ylim(0, max(vals_a) * 1.15)

    # Panel (b): Top-10 target statutes triggering downstream proved faults
    t_names = [x["en_title"] for x in reversed(top_drift_targets)]
    t_vals = [x["fault_count"] for x in reversed(top_drift_targets)]
    t_cols = ["#e11d48" if x["status"] != "inForce" else "#2563eb" for x in reversed(top_drift_targets)]
    axes[1].barh(t_names, t_vals, color=t_cols, height=0.65)
    axes[1].set_xlabel("Downstream Kernel-Proved Faults")
    axes[1].set_title("(b) Top-10 Statutory Targets Driving Drift (*Repealed)")
    axes[1].grid(axis="x", ls=":", alpha=0.5)
    for yi, v in enumerate(t_vals):
        axes[1].text(v + 0.4, yi, str(v), va="center", fontsize=8.5, fontweight="bold")
    axes[1].set_xlim(0, max(t_vals) * 1.18)

    fig.savefig(FIG_DIR / "fig4_fault_taxonomy.png")
    plt.close(fig)

    print("[network_analysis] Wrote results/network_metrics.json and 4 300-DPI figures in paper/figures/")
    print("  Global:", json.dumps(metrics["global"], ensure_ascii=False))
    print("  Robustness:", json.dumps(metrics["robustness"], ensure_ascii=False))
    print("  Cascade (k=1,5,10,20):", [c for c in cascade_curve if c["top_k_laws"] in (1, 5, 10, 20)])
    print("  Coordinated Amendment Milestones:", metrics["coordinated_amendment_schedule"]["milestones"])
    print("  Top 8 Hubs:", [(h["title"], h["in_deg"], h["in_strength"], h["downstream_proved_faults"]) for h in top_hubs[:8]])


if __name__ == "__main__":
    main()
