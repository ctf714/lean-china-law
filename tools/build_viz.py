#!/usr/bin/env python3
"""
Build a zero-dependency interactive HTML visualization (`results/multiplex_viz.html`)
for the PRC Machine-Verified Multiplex Statutory Citation Network.

Features:
  1. 5-layer stacked multiplex layout matching 《立法法》 tiers
  2. Node radius proportional to article count; edge thickness proportional to citation weight
  3. Interactive hover tooltips + "Simulate Repeal Shock" click mode showing cascading affected acts
  4. Micro-level sample view (Labor Contract 4-tier article-to-article citation subgraph)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from tools.cn_parser import build_title_index, extract_refs_for_act
from tools.gen_lean import load_phase1_acts

GRAPH_JSON = REPO_ROOT / "results" / "multiplex_graph.json"
OUT_HTML = REPO_ROOT / "results" / "multiplex_viz.html"


def build_labor_micro_subgraph() -> dict:
    """Extract real article-level nodes and edges for Cluster B (Labor 4-tier stack)."""
    acts, _ = load_phase1_acts()
    tidx = build_title_index(acts)
    labor_ids = {
        "cn/law/labor_contract",
        "cn/law/labor",
        "cn/reg/labor_contract_impl",
        "cn/dept/labor_dispatch",
        "cn/ji/labor_dispute_1",
        "cn/ji/labor_dispute_2",
    }
    short_act = {
        "cn/law/labor_contract": "劳动合同法",
        "cn/law/labor": "劳动法",
        "cn/reg/labor_contract_impl": "实施条例",
        "cn/dept/labor_dispatch": "劳务派遣规定",
        "cn/ji/labor_dispute_1": "劳动解释(一)",
        "cn/ji/labor_dispute_2": "劳动解释(二)",
    }
    act_layer = {a.act_id: a.tier for a in acts}

    raw_edges = []
    node_ids = set()
    for a in acts:
        if a.act_id not in labor_ids:
            continue
        for r in extract_refs_for_act(a, tidx):
            if r.dst_act in labor_ids and r.dst_key is not None:
                # Focus on cross-act article citations + key internal refs of labor_contract
                if r.src_act != r.dst_act:
                    src_n = f"{r.src_act}#a{r.src_key[0]}"
                    dst_n = f"{r.dst_act}#a{r.dst_key[0]}"
                    node_ids.add(src_n)
                    node_ids.add(dst_n)
                    raw_edges.append({
                        "source": src_n,
                        "target": dst_n,
                        "quote": r.quote,
                        "syntax": r.syntax,
                    })

    # Deduplicate edges with count
    edge_agg = {}
    for e in raw_edges:
        k = (e["source"], e["target"])
        if k not in edge_agg:
            edge_agg[k] = {"source": k[0], "target": k[1], "weight": 0, "quote": e["quote"]}
        edge_agg[k]["weight"] += 1

    nodes = []
    for nid in sorted(node_ids):
        aid, art_s = nid.split("#a")
        nodes.append({
            "id": nid,
            "label": f"{short_act[aid]} 第{art_s}条",
            "act_id": aid,
            "layer": act_layer[aid],
        })
    return {"nodes": nodes, "edges": list(edge_agg.values())}


def main() -> None:
    graph = json.loads(GRAPH_JSON.read_text(encoding="utf-8"))
    micro = build_labor_micro_subgraph()

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>LeanChinaLaw · 中国多层法律引用复杂网络可视化原型</title>
<style>
  :root {{
    --bg: #0b1020; --panel: #131b31; --border: #243052;
    --text: #e6ecff; --muted: #93a3c7;
    --c-const: #f43f5e; --c-law: #3b82f6; --c-reg: #10b981;
    --c-dept: #f59e0b; --c-ji: #a855f7; --c-rep: #64748b;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--bg); color: var(--text);
  }}
  header {{
    padding: 16px 24px; border-bottom: 1px solid var(--border);
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
    background: linear-gradient(90deg, #0f172a, #17203d);
  }}
  h1 {{ margin: 0; font-size: 19px; letter-spacing: 0.3px; }}
  .subtitle {{ color: var(--muted); font-size: 12.5px; margin-top: 4px; }}
  .tabs {{ display: flex; gap: 8px; }}
  .tab {{
    background: var(--panel); color: var(--text); border: 1px solid var(--border);
    padding: 7px 14px; border-radius: 8px; cursor: pointer; font-size: 13px;
  }}
  .tab.active {{ background: #2563eb; border-color: #3b82f6; font-weight: 600; }}
  .layout {{ display: grid; grid-template-columns: 1fr 330px; min-height: calc(100vh - 76px); }}
  .canvas-wrap {{ position: relative; overflow: auto; padding: 14px; }}
  svg {{ width: 100%; height: 760px; background: #0e1529; border: 1px solid var(--border); border-radius: 12px; display: block; }}
  aside {{
    border-left: 1px solid var(--border); background: var(--panel); padding: 16px;
    display: flex; flex-direction: column; gap: 14px; overflow-y: auto;
  }}
  .card {{ background: #0f162a; border: 1px solid var(--border); border-radius: 10px; padding: 12px; }}
  .card h3 {{ margin: 0 0 8px 0; font-size: 13.5px; color: #93c5fd; }}
  .kpi-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
  .kpi {{ background: #141e38; padding: 8px 10px; border-radius: 8px; }}
  .kpi .v {{ font-size: 19px; font-weight: 700; color: #fff; }}
  .kpi .k {{ font-size: 11px; color: var(--muted); }}
  .legend {{ display: flex; flex-direction: column; gap: 6px; font-size: 12px; }}
  .dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; margin-right: 6px; }}
  .hint {{ font-size: 12px; color: #cbd5e1; line-height: 1.55; }}
  .shock-box {{ font-size: 12.5px; line-height: 1.6; color: #fde68a; }}
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 11px; background: #1e293b; color: #7dd3fc; margin-right: 4px; }}
  .btn-reset {{
    margin-top: 8px; padding: 5px 10px; font-size: 12px; border-radius: 6px;
    border: 1px solid #475569; background: #1e293b; color: #e2e8f0; cursor: pointer;
  }}
  .node-label {{ font-size: 11px; fill: #e2e8f0; pointer-events: none; text-anchor: middle; }}
  .layer-band-label {{ font-size: 12px; font-weight: 600; fill: #94a3b8; }}
  .edge-label {{ font-size: 10px; fill: #93c5fd; pointer-events: none; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>LeanChinaLaw · 中国多层法律引用复杂网络原型 (Phase 1)</h1>
    <div class="subtitle">基于 lexifina/china-law (@{graph['upstream_commit'][:10]}) · Lean 4.36.0 内核确定性验边（零 sorry）</div>
  </div>
  <div class="tabs">
    <button class="tab active" id="btnMacro" onclick="switchView('macro')">宏观 5 层法典网络 (30 节点 / 671 引用)</button>
    <button class="tab" id="btnMicro" onclick="switchView('micro')">微观条文级跨层子图 (劳动合同法四级集群)</button>
  </div>
</header>

<div class="layout">
  <div class="canvas-wrap">
    <svg id="viz" viewBox="0 0 1120 760"></svg>
  </div>
  <aside>
    <div class="card">
      <h3>网络统计摘要 (实测数据)</h3>
      <div class="kpi-grid">
        <div class="kpi"><div class="v">{graph['summary']['nodes']}</div><div class="k">法典节点 (含9部废止旧法)</div></div>
        <div class="kpi"><div class="v">{graph['summary']['total_citation_weight']}</div><div class="k">Lean 验真引用总权重</div></div>
        <div class="kpi"><div class="v">{graph['summary']['interlayer_citation_weight']}</div><div class="k">跨层边权重 (Interlayer)</div></div>
        <div class="kpi"><div class="v">{graph['summary']['internal_self_citation_weight']}</div><div class="k">法典内部条文互引</div></div>
      </div>
    </div>

    <div class="card">
      <h3>交互演示：模拟修法/废止级联冲击</h3>
      <div id="inspector" class="hint">
        点击任意法典节点（例如 <b>中华人民共和国民法典</b> 或 <b>中华人民共和国劳动合同法</b>），模拟对该节点施加“大修/废止移除攻击”，高亮显示受波及的所有下位法/司法解释及级联断链数！
      </div>
      <button class="btn-reset" onclick="resetSelection()">重置高亮</button>
    </div>

    <div class="card">
      <h3>《立法法》层级图例</h3>
      <div class="legend">
        <div><span class="dot" style="background:var(--c-const)"></span>Layer 1 · 宪法 (Constitution)</div>
        <div><span class="dot" style="background:var(--c-law)"></span>Layer 2 · 法律 (NPC / NPCSC Law)</div>
        <div><span class="dot" style="background:var(--c-reg)"></span>Layer 3 · 行政法规 (Admin Regulation)</div>
        <div><span class="dot" style="background:var(--c-dept)"></span>Layer 4 · 部门规章 (Dept Rule)</div>
        <div><span class="dot" style="background:var(--c-ji)"></span>Layer 5 · 司法解释 (SPC Judicial Interp)</div>
        <div><span class="dot" style="background:var(--c-rep)"></span>历史对照层 · 2021 民法典废止 9 部旧法</div>
      </div>
    </div>

    <div class="card">
      <h3>边类型说明</h3>
      <div class="hint">
        <span class="badge" style="color:#34d399">实线箭头</span> 跨层引用边（下位法/司法解释 → 上位法，线宽 ∝ 引用次数）<br/>
        <span class="badge" style="color:#fbbf24">虚线箭头</span> 同层跨法引用边（如 劳动争议解释二 → 解释一）<br/>
        <span class="badge" style="color:#f87171">红色虚线</span> 2021《民法典》第1260条立法废止边（历史移除事件）
      </div>
    </div>
  </aside>
</div>

<script>
const GRAPH = {json.dumps(graph, ensure_ascii=False)};
const MICRO = {json.dumps(micro, ensure_ascii=False)};

const SHORT_NAMES = {{
  "cn/const/1982": "宪法 (143条)",
  "cn/law/legislation": "立法法 (120条)",
  "cn/law/civil_code": "民法典 (1260条)",
  "cn/law/criminal": "刑法 (含修正案)",
  "cn/law/labor_contract": "劳动合同法 (98条)",
  "cn/law/labor": "劳动法 (107条)",
  "cn/law/company": "公司法 (266条)",
  "cn/law/iit": "个税法 (22条)",
  "cn/reg/labor_contract_impl": "劳动合同法实施条例 (38条)",
  "cn/reg/iit_impl": "个税法实施条例 (36条)",
  "cn/dept/labor_dispatch": "劳务派遣暂行规定 (29条)",
  "cn/ji/civil_general": "民法典·总则编解释",
  "cn/ji/civil_property_1": "物权编解释(一)",
  "cn/ji/civil_contract_gen": "合同编通则解释",
  "cn/ji/civil_marriage_1": "婚姻家庭解释(一)",
  "cn/ji/civil_marriage_2": "婚姻家庭解释(二)",
  "cn/ji/civil_succession_1": "继承编解释(一)",
  "cn/ji/civil_tort_1": "侵权责任解释(一)",
  "cn/ji/civil_security": "担保制度解释",
  "cn/ji/civil_temporal": "民法典时间效力",
  "cn/ji/labor_dispute_1": "劳动争议解释(一)",
  "cn/ji/labor_dispute_2": "劳动争议解释(二)",
  "cn/repealed/contract_1999": "旧·合同法(废)",
  "cn/repealed/property_2007": "旧·物权法(废)",
  "cn/repealed/guarantee_1995": "旧·担保法(废)",
  "cn/repealed/marriage_1980": "旧·婚姻法(废)",
  "cn/repealed/tort_2009": "旧·侵权法(废)",
  "cn/repealed/general_provisions_2017": "旧·民法总则(废)",
  "cn/repealed/general_principles_1986": "旧·民法通则(废)",
  "cn/repealed/succession_1985": "旧·继承法(废)",
  "cn/repealed/adoption_1991": "旧·收养法(废)"
}};

const LAYER_META = [
  {{ key: "constitution", y: 78,  label: "Layer 1 · 宪法", color: "#f43f5e" }},
  {{ key: "law",          y: 200, label: "Layer 2 · 法律 (全国人大及常委会)", color: "#3b82f6" }},
  {{ key: "adminReg",     y: 330, label: "Layer 3 · 行政法规 (国务院)", color: "#10b981" }},
  {{ key: "deptRule",     y: 445, label: "Layer 4 · 部门规章 (部委)", color: "#f59e0b" }},
  {{ key: "judicialInterp", y: 565, label: "Layer 5 · 最高法司法解释", color: "#a855f7" }},
  {{ key: "repealed",     y: 685, label: "历史移除层 · 2021 民法典废止 9 部旧法", color: "#64748b" }}
];

let currentView = "macro";
let selectedNode = null;

function mapLayer(node) {{
  if (node.status === "repealed") return "repealed";
  if (node.layer === "npcLaw" || node.layer === "npcscLaw") return "law";
  return node.layer;
}}

function layerColor(lkey) {{
  const f = LAYER_META.find(m => m.key === lkey);
  return f ? f.color : "#94a3b8";
}}

function switchView(v) {{
  currentView = v;
  selectedNode = null;
  document.getElementById("btnMacro").classList.toggle("active", v === "macro");
  document.getElementById("btnMicro").classList.toggle("active", v === "micro");
  render();
}}

function resetSelection() {{
  selectedNode = null;
  document.getElementById("inspector").innerHTML = "点击任意法典节点，模拟大修/废止冲击并高亮受波及的跨层依赖节点。";
  render();
}}

function el(tag, attrs = {{}}, text = null) {{
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== null) e.textContent = text;
  return e;
}}

function render() {{
  const svg = document.getElementById("viz");
  svg.innerHTML = "";

  // Arrow markers
  const defs = el("defs");
  for (const [id, color] of [["arr-inter", "#34d399"], ["arr-intra", "#fbbf24"], ["arr-shock", "#f43f5e"], ["arr-rep", "#ef4444"]]) {{
    const m = el("marker", {{ id, viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "6", markerHeight: "6", orient: "auto-start-reverse" }});
    m.appendChild(el("path", {{ d: "M 0 1 L 10 5 L 0 9 z", fill: color }}));
    defs.appendChild(m);
  }}
  svg.appendChild(defs);

  if (currentView === "macro") renderMacro(svg);
  else renderMicro(svg);
}}

function renderMacro(svg) {{
  const W = 1120;
  // Draw horizontal layer bands
  for (const lm of LAYER_META) {{
    svg.appendChild(el("rect", {{
      x: 16, y: lm.y - 44, width: W - 32, height: 88, rx: 10,
      fill: "#131c33", stroke: "#1f2c4d", "stroke-width": 1
    }}));
    svg.appendChild(el("text", {{ x: 30, y: lm.y - 26, class: "layer-band-label" }}, lm.label));
  }}

  // Group nodes by layer
  const groups = {{}};
  for (const lm of LAYER_META) groups[lm.key] = [];
  for (const n of GRAPH.nodes) groups[mapLayer(n)].push(n);

  const pos = {{}};
  for (const lm of LAYER_META) {{
    const arr = groups[lm.key];
    const padX = 110;
    const span = W - 2 * padX;
    arr.forEach((n, idx) => {{
      const x = arr.length === 1 ? W / 2 : padX + (span * idx) / (arr.length - 1);
      pos[n.id] = {{ x, y: lm.y + 6, node: n, lkey: lm.key }};
    }});
  }}

  // Cross-act citation edges (excluding self-loops from arrow clutter; show self-count in tooltip)
  const crossEdges = GRAPH.edges.filter(e => e.source !== e.target);
  const selfMap = {{}};
  GRAPH.edges.filter(e => e.source === e.target).forEach(e => selfMap[e.source] = e.weight);

  // Compute impacted set if a node is selected (reverse reachability: who cites selectedNode?)
  const impactedNodes = new Set();
  const impactedEdges = new Set();
  if (selectedNode) {{
    impactedNodes.add(selectedNode);
    let changed = true;
    while (changed) {{
      changed = false;
      for (const e of crossEdges) {{
        if (impactedNodes.has(e.target) && !impactedNodes.has(e.source)) {{
          impactedNodes.add(e.source);
          changed = true;
        }}
        if (impactedNodes.has(e.target)) impactedEdges.add(e);
      }}
    }}
  }}

  // Draw historical repeal edges from Civil Code to 9 repealed stubs (dashed red)
  const ccPos = pos["cn/law/civil_code"];
  for (const n of groups["repealed"]) {{
    const p = pos[n.id];
    const dimmed = selectedNode && selectedNode !== "cn/law/civil_code";
    svg.appendChild(el("path", {{
      d: `M ${{ccPos.x}} ${{ccPos.y + 18}} C ${{ccPos.x}} ${{(ccPos.y + p.y)/2}}, ${{p.x}} ${{(ccPos.y + p.y)/2}}, ${{p.x}} ${{p.y - 12}}`,
      fill: "none", stroke: "#ef4444", "stroke-width": 1.1, "stroke-dasharray": "4,4",
      opacity: dimmed ? 0.12 : 0.35, "marker-end": "url(#arr-rep)"
    }}));
  }}

  // Draw verified citation edges
  for (const e of crossEdges) {{
    const s = pos[e.source], t = pos[e.target];
    if (!s || !t) continue;
    const isHit = impactedEdges.has(e);
    const dimmed = selectedNode && !isHit;
    const sw = Math.max(1.4, Math.min(6.5, 1 + Math.log2(e.weight + 1) * 1.15));
    const color = isHit ? "#f43f5e" : (e.edge_scope === "intralayer" ? "#fbbf24" : "#34d399");
    const marker = isHit ? "url(#arr-shock)" : (e.edge_scope === "intralayer" ? "url(#arr-intra)" : "url(#arr-inter)");
    const mx = (s.x + t.x) / 2 + (s.y === t.y ? 0 : (s.x < t.x ? -22 : 22));
    const my = (s.y + t.y) / 2 + (s.y === t.y ? -32 : 0);
    svg.appendChild(el("path", {{
      d: `M ${{s.x}} ${{s.y}} Q ${{mx}} ${{my}} ${{t.x}} ${{t.y}}`,
      fill: "none", stroke: color, "stroke-width": sw,
      "stroke-dasharray": e.edge_scope === "intralayer" ? "5,3" : "none",
      opacity: dimmed ? 0.1 : 0.85, "marker-end": marker
    }}));
    if (!dimmed && e.weight >= 10) {{
      svg.appendChild(el("text", {{ x: mx, y: my, class: "edge-label" }}, `${{e.weight}}`));
    }}
  }}

  // Draw nodes
  for (const [id, p] of Object.entries(pos)) {{
    const n = p.node;
    const r = n.status === "repealed" ? 9 : Math.max(11, Math.min(24, 9 + Math.sqrt(n.articles) * 0.42));
    const dimmed = selectedNode && !impactedNodes.has(id);
    const isSel = selectedNode === id;
    const g = el("g", {{ style: "cursor:pointer", opacity: dimmed ? 0.22 : 1 }});
    g.appendChild(el("circle", {{
      cx: p.x, cy: p.y, r,
      fill: layerColor(p.lkey),
      stroke: isSel ? "#ffffff" : (impactedNodes.has(id) && selectedNode ? "#fda4af" : "#0b1020"),
      "stroke-width": isSel ? 3.5 : 2
    }}));
    g.appendChild(el("text", {{ x: p.x, y: p.y + r + 13, class: "node-label" }}, SHORT_NAMES[id] || n.title));
    g.addEventListener("click", () => {{
      selectedNode = id;
      const incoming = crossEdges.filter(e => e.target === id);
      const outgoing = crossEdges.filter(e => e.source === id);
      const totalIn = incoming.reduce((a, b) => a + b.weight, 0);
      const totalOut = outgoing.reduce((a, b) => a + b.weight, 0);
      const selfW = selfMap[id] || 0;
      const cascadeActs = [...impactedNodes].filter(x => x !== id);
      // Recompute fresh cascade for clicked node
      const hitSet = new Set([id]);
      let ch = true;
      while (ch) {{
        ch = false;
        for (const e of crossEdges) {{
          if (hitSet.has(e.target) && !hitSet.has(e.source)) {{ hitSet.add(e.source); ch = true; }}
        }}
      }}
      const affected = [...hitSet].filter(x => x !== id);
      const brokenW = crossEdges.filter(e => hitSet.has(e.target)).reduce((a, b) => a + b.weight, 0);
      document.getElementById("inspector").innerHTML = `
        <b>${{n.title}}</b><br/>
        层级: <code>${{n.layer}}</code> · 条文数: <b>${{n.articles}}</b> · 内部互引: <b>${{selfW}}</b><br/>
        入度引用权重: <b>${{totalIn}}</b>（来自 ${{incoming.length}} 部下位/配套法规）<br/>
        出度引用权重: <b>${{totalOut}}</b><br/><br/>
        <div class="shock-box">
          <b>模拟大修/移除冲击结果：</b><br/>
          将直接/间接波及 <b>${{affected.length}}</b> 部下位法或司法解释，触发 <b>${{brokenW}}</b> 条跨层引用面临级联修订/断链风险！
        </div>`;
      render();
    }});
    svg.appendChild(g);
  }}
}}

function renderMicro(svg) {{
  const W = 1120;
  const microLayers = [
    {{ key: "npcscLaw", y: 130, label: "Layer 2 · 法律条文（《劳动合同法》被密集引用枢纽条文）", color: "#3b82f6" }},
    {{ key: "adminReg", y: 310, label: "Layer 3 · 行政法规条文（《劳动合同法实施条例》）", color: "#10b981" }},
    {{ key: "deptRule", y: 490, label: "Layer 4 · 部门规章条文（《劳务派遣暂行规定》）", color: "#f59e0b" }},
    {{ key: "judicialInterp", y: 650, label: "Layer 5 · 最高法司法解释条文（劳动争议解释一、二）", color: "#a855f7" }}
  ];
  for (const lm of microLayers) {{
    svg.appendChild(el("rect", {{ x: 16, y: lm.y - 52, width: W - 32, height: 112, rx: 10, fill: "#131c33", stroke: "#1f2c4d" }}));
    svg.appendChild(el("text", {{ x: 30, y: lm.y - 32, class: "layer-band-label" }}, lm.label));
  }}

  const groups = {{}};
  microLayers.forEach(l => groups[l.key] = []);
  MICRO.nodes.forEach(n => {{ if (groups[n.layer]) groups[n.layer].push(n); }});

  const pos = {{}};
  for (const lm of microLayers) {{
    const arr = groups[lm.key];
    const padX = 75, span = W - 2 * padX;
    arr.forEach((n, idx) => {{
      const x = arr.length <= 1 ? W / 2 : padX + (span * idx) / (arr.length - 1);
      const yOffset = (idx % 2 === 0 ? -6 : 16);
      pos[n.id] = {{ x, y: lm.y + yOffset, node: n, color: lm.color }};
    }});
  }}

  for (const e of MICRO.edges) {{
    const s = pos[e.source], t = pos[e.target];
    if (!s || !t) continue;
    const mx = (s.x + t.x) / 2;
    const my = (s.y + t.y) / 2;
    const path = el("path", {{
      d: `M ${{s.x}} ${{s.y}} Q ${{mx}} ${{my}} ${{t.x}} ${{t.y}}`,
      fill: "none", stroke: "#34d399", "stroke-width": Math.min(4, 1.3 + e.weight * 0.7),
      opacity: 0.7, "marker-end": "url(#arr-inter)"
    }});
    svg.appendChild(path);
  }}

  for (const [id, p] of Object.entries(pos)) {{
    const g = el("g", {{ style: "cursor:pointer" }});
    g.appendChild(el("circle", {{ cx: p.x, cy: p.y, r: 7.5, fill: p.color, stroke: "#0b1020", "stroke-width": 1.5 }}));
    g.appendChild(el("text", {{ x: p.x, y: p.y + 18, class: "node-label", style: "font-size:9.5px" }}, p.node.label.replace("劳动合同法 ", "合").replace("实施条例 ", "条").replace("劳务派遣规定 ", "派").replace("劳动解释(一) ", "解一").replace("劳动解释(二) ", "解二")));
    g.addEventListener("click", () => {{
      const rel = MICRO.edges.filter(e => e.source === id || e.target === id);
      const listHtml = rel.slice(0, 6).map(e => `• <code>${{e.source.split('#')[1]}} → ${{e.target.split('#')[1]}}</code>：${{e.quote}}`).join("<br/>");
      document.getElementById("inspector").innerHTML = `<b>${{p.node.label}}</b><br/>关联跨层条文边数: <b>${{rel.length}}</b><br/><br/>${{listHtml}}`;
    }});
    svg.appendChild(g);
  }}
  document.getElementById("inspector").innerHTML = `微观条文级子图：共 <b>${{MICRO.nodes.length}}</b> 个参与跨层互引的具体法条节点、<b>${{MICRO.edges.length}}</b> 条精确到“条”的跨层有向边。点击任意法条圆点可查看原始法条引文！`;
}}

render();
</script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(
        f"[build_viz] Wrote {OUT_HTML.relative_to(REPO_ROOT)} "
        f"(Macro: {len(graph['nodes'])} nodes / {len(graph['edges'])} edges; "
        f"Micro Labor 4-tier: {len(micro['nodes'])} article nodes / {len(micro['edges'])} cross-act article edges)"
    )


if __name__ == "__main__":
    main()
