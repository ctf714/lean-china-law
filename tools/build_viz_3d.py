#!/usr/bin/env python3
"""
Build a self-contained, zero-CDN, 60fps interactive 3D Multiplex Legal Network
visualization (`results/multiplex_3d.html`) covering ALL 1,327 Central PRC
statutory acts, 2,440 directed weighted citation edges, and 164 kernel-proved
broken/repealed citation beams.

Designed for:
  - Offline interactive exploration (double-click in Chrome/Edge)
  - High-impact X (Twitter) 3D turntable screen recordings & screenshots
  - GitHub Pages public showcase
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
GRAPH_JSON = REPO_ROOT / "results" / "multiplex_graph.json"
FAULTS_JSONL = REPO_ROOT / "results" / "faults.jsonl"
OUT_HTML = REPO_ROOT / "results" / "multiplex_3d.html"


def map_layer_idx(node: dict) -> int:
    """Map each act into 6 stacked 3D horizontal layers (0=top Constitution .. 5=bottom Repealed)."""
    if node.get("status") != "inForce":
        return 5
    layer = node.get("layer", "")
    if layer == "constitution":
        return 0
    if layer in ("npcLaw", "npcscLaw", "legislativeInterp"):
        return 1
    if layer in ("adminReg", "supervisionReg"):
        return 2
    if layer == "deptRule":
        return 3
    return 4  # judicialInterp


def main() -> None:
    graph = json.loads(GRAPH_JSON.read_text(encoding="utf-8"))
    faults = [
        json.loads(line)
        for line in FAULTS_JSONL.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    nodes_raw = graph["nodes"]
    edges_raw = graph["edges"]

    # Compute cross-act degrees so high-hub acts sit closer to each disc's center
    in_deg = defaultdict(int)
    out_deg = defaultdict(int)
    broken_deg = defaultdict(int)
    self_w = defaultdict(int)
    for e in edges_raw:
        if e["source"] == e["target"]:
            self_w[e["source"]] += e["weight"]
        else:
            out_deg[e["source"]] += e["weight"]
            in_deg[e["target"]] += e["weight"]
            if e["verification_status"] != "verified_live":
                broken_deg[e["source"]] += e["weight"]
                broken_deg[e["target"]] += e["weight"]

    # Group nodes by 3D layer and place them on golden-angle Fibonacci discs (hubs near center)
    by_layer: dict[int, list[dict]] = defaultdict(list)
    for n in nodes_raw:
        by_layer[map_layer_idx(n)].append(n)

    LAYER_Y = {
        0: 250.0,   # Constitution
        1: 150.0,   # National Laws
        2: 45.0,    # Admin & Supervision Regs
        3: -50.0,   # Dept Rules
        4: -145.0,  # Judicial Interpretations
        5: -250.0,  # Repealed Stubs
    }
    LAYER_RADIUS = {0: 15.0, 1: 310.0, 2: 360.0, 3: 60.0, 4: 320.0, 5: 250.0}
    GOLDEN_ANGLE = math.pi * (3.0 - math.sqrt(5.0))

    nodes_3d = []
    id_to_idx = {}
    for lidx in range(6):
        group = by_layer[lidx]
        # Sort hubs first (by total cross-act degree + articles) so major laws anchor inner core
        group.sort(
            key=lambda n: (
                -(in_deg[n["id"]] + out_deg[n["id"]] + broken_deg[n["id"]] * 5),
                -n["articles"],
                n["id"],
            )
        )
        m = max(1, len(group))
        rmax = LAYER_RADIUS[lidx]
        y = LAYER_Y[lidx]
        for k, n in enumerate(group):
            if m == 1:
                x, z = 0.0, 0.0
            else:
                frac = (k + 0.5) / m
                rad = rmax * math.sqrt(frac)
                theta = k * GOLDEN_ANGLE + lidx * 0.7
                x = rad * math.cos(theta)
                z = rad * math.sin(theta)
            nid = n["id"]
            idx = len(nodes_3d)
            id_to_idx[nid] = idx
            nodes_3d.append({
                "i": idx,
                "id": nid,
                "t": n["title"],
                "l": lidx,
                "lt": n["layer"],
                "st": n["status"],
                "a": n["articles"],
                "in": in_deg[nid],
                "out": out_deg[nid],
                "sf": self_w[nid],
                "br": broken_deg[nid],
                "x": round(x, 1),
                "y": round(y, 1),
                "z": round(z, 1),
            })

    # Compact cross-act edges (exclude self-loops from 3D arcs; self-count shown in inspector)
    edges_3d = []
    for e in edges_raw:
        if e["source"] == e["target"]:
            continue
        si = id_to_idx.get(e["source"])
        ti = id_to_idx.get(e["target"])
        if si is None or ti is None:
            continue
        # scope code: 0=interlayer live, 1=intralayer live, 2=proved fault (refToInactive/danglingRef/wrongReference)
        if e["verification_status"] != "verified_live":
            kind = 2
        elif e["edge_scope"] == "interlayer":
            kind = 0
        else:
            kind = 1
        edges_3d.append([si, ti, e["weight"], kind, e["verification_status"]])

    # Attach sample proved fault quotes per act title/id for crisp inspector display
    fault_notes: dict[str, list[dict]] = defaultdict(list)
    for f in faults:
        if f["basis"] == "proved":
            fault_notes[f["citation"].split("》")[0].lstrip("《")].append({
                "id": f["id"],
                "kind": f["kind"],
                "cit": f["citation"],
                "tgt": f["target_citation"],
                "exp": f["explanation"],
            })

    payload = {
        "meta": {
            "as_of": graph["as_of"],
            "commit": graph["upstream_commit"][:10],
            "acts": len(nodes_3d),
            "cross_edges": len(edges_3d),
            "total_weight": graph["summary"]["total_citation_weight"],
            "interlayer_weight": graph["summary"]["interlayer_citation_weight"],
            "broken_weight": graph["summary"]["broken_or_repealed_citation_weight"],
        },
        "nodes": nodes_3d,
        "edges": edges_3d,
        "faults": {k: v[:8] for k, v in fault_notes.items()},
    }

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>LeanChinaLaw 3D · 全量中国中央法律体系多层复杂网络 (1,327 部 / 55,026 条)</title>
<style>
  :root {{
    --bg: #050814; --panel: rgba(11, 17, 34, 0.88); --border: rgba(96, 130, 210, 0.28);
    --text: #eef4ff; --muted: #8fa3c8;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden;
    background: radial-gradient(circle at 50% 42%, #0e1938 0%, #060a18 65%, #03050c 100%);
    color: var(--text);
    font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  }}
  canvas {{ display: block; width: 100vw; height: 100vh; cursor: grab; }}
  canvas:active {{ cursor: grabbing; }}
  .hud-top {{
    position: fixed; top: 16px; left: 18px; right: 340px; pointer-events: none;
    display: flex; flex-direction: column; gap: 6px;
  }}
  .title-box {{
    pointer-events: auto; display: inline-block; max-width: 720px;
    background: var(--panel); backdrop-filter: blur(10px);
    border: 1px solid var(--border); border-radius: 12px; padding: 12px 16px;
  }}
  .title-box h1 {{ margin: 0; font-size: 17px; letter-spacing: 0.3px; color: #fff; }}
  .title-box .sub {{ font-size: 12px; color: var(--muted); margin-top: 4px; }}
  .pills {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .pill {{
    font-size: 11px; padding: 3px 9px; border-radius: 999px;
    background: rgba(37, 99, 235, 0.2); border: 1px solid rgba(96, 165, 250, 0.35); color: #bfdbfe;
  }}
  .pill.red {{
    background: rgba(244, 63, 94, 0.2); border-color: rgba(251, 113, 133, 0.45); color: #fecdd3;
  }}
  .hud-right {{
    position: fixed; top: 16px; right: 16px; bottom: 16px; width: 316px;
    background: var(--panel); backdrop-filter: blur(12px);
    border: 1px solid var(--border); border-radius: 14px;
    padding: 14px; display: flex; flex-direction: column; gap: 11px; overflow-y: auto;
  }}
  .section {{
    background: rgba(15, 23, 45, 0.72); border: 1px solid rgba(71, 98, 160, 0.25);
    border-radius: 10px; padding: 10px 11px;
  }}
  .section h3 {{ margin: 0 0 8px 0; font-size: 12.5px; color: #93c5fd; letter-spacing: 0.3px; }}
  .btn-row {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  button {{
    background: #162344; color: #e2ecff; border: 1px solid #2f4578;
    padding: 6px 10px; border-radius: 8px; cursor: pointer; font-size: 12px;
    transition: all 0.15s ease;
  }}
  button:hover {{ background: #1e3260; border-color: #60a5fa; }}
  button.active {{ background: #2563eb; border-color: #93c5fd; font-weight: 600; color: #fff; }}
  button.danger.active {{ background: #e11d48; border-color: #fda4af; }}
  input[type="text"] {{
    width: 100%; padding: 7px 10px; border-radius: 8px;
    border: 1px solid #334a7e; background: #0a1124; color: #fff; font-size: 12.5px;
    outline: none;
  }}
  input[type="text"]:focus {{ border-color: #60a5fa; }}
  .search-results {{ max-height: 120px; overflow-y: auto; margin-top: 6px; display: flex; flex-direction: column; gap: 4px; }}
  .sitem {{
    font-size: 11.5px; padding: 4px 7px; border-radius: 6px; background: #121d3a;
    cursor: pointer; color: #cbd5e1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .sitem:hover {{ background: #1f3363; color: #fff; }}
  .legend {{ display: flex; flex-direction: column; gap: 5px; font-size: 11.5px; color: #cbd5e1; }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; margin-right: 6px; }}
  .insp {{ font-size: 12px; line-height: 1.55; color: #dbeafe; }}
  .fault-item {{
    margin-top: 6px; padding: 6px 8px; border-radius: 7px;
    background: rgba(225, 29, 72, 0.14); border: 1px solid rgba(251, 113, 133, 0.35);
    font-size: 11px; color: #ffe4e6; line-height: 1.45;
  }}
  .footer-hint {{
    position: fixed; left: 18px; bottom: 14px; font-size: 11.5px; color: var(--muted);
    background: rgba(8, 13, 28, 0.72); padding: 6px 11px; border-radius: 8px;
    border: 1px solid rgba(71, 98, 160, 0.25); pointer-events: none;
  }}
</style>
</head>
<body>
<canvas id="c"></canvas>

<div class="hud-top">
  <div class="title-box">
    <h1>LeanChinaLaw 3D · 中国全量中央成文法多层复杂网络</h1>
    <div class="sub">lexifina/china-law (@{payload['meta']['commit']}) + flk.npc.gov.cn 官方状态 · Lean 4.36.0 零 sorry 内核验真</div>
    <div class="pills">
      <span class="pill">1,327 部中央法典</span>
      <span class="pill">55,026 条文 / 118,932 款项</span>
      <span class="pill">11,252 条内核证明引用</span>
      <span class="pill red">164 条内核证明失效/漂移红线</span>
    </div>
  </div>
</div>

<div class="hud-right">
  <div class="section">
    <h3>视图模式 (3D 滤镜)</h3>
    <div class="btn-row">
      <button id="mAll" class="active" onclick="setMode('all')">全量星图 (1,327)</button>
      <button id="mFaults" class="danger" onclick="setMode('faults')">仅看 164 条故障红线</button>
      <button id="mCore" onclick="setMode('core')">高连通骨干网</button>
    </div>
    <div class="btn-row" style="margin-top:7px;">
      <button id="btnOrbit" class="active" onclick="toggleOrbit()">3D 自动环绕: 开</button>
      <button onclick="resetCamera()">重置视角</button>
      <button onclick="clearSelection()">清除选中</button>
    </div>
  </div>

  <div class="section">
    <h3>搜索法典 (点击定位 & 模拟修法冲击)</h3>
    <input id="searchBox" type="text" placeholder="输入关键词，如：民法典 / 著作权 / 公司法 / 中医药" oninput="onSearch()" />
    <div id="searchRes" class="search-results"></div>
  </div>

  <div class="section">
    <h3>节点与级联冲击检视器</h3>
    <div id="inspector" class="insp">
      拖拽鼠标可 <b>360° 旋转 3D 多层网络</b>，滚轮缩放。<br/><br/>
      • 点击 <b>“仅看 164 条故障红线”</b>，可直观看到现行法律/行政法规/司法解释射向已废止旧法或漂移上位法的红色激光弧。<br/>
      • 点击任意发光节点（或上方搜索），高亮其全部上下游跨层依赖与机器证明故障！
    </div>
  </div>

  <div class="section">
    <h3>《立法法》6 层立体图例</h3>
    <div class="legend">
      <div><span class="dot" style="background:#f43f5e"></span>L1 · 宪法 (1 部)</div>
      <div><span class="dot" style="background:#38bdf8"></span>L2 · 法律 (全国人大及常委会)</div>
      <div><span class="dot" style="background:#10b981"></span>L3 · 行政法规 & 监察法规</div>
      <div><span class="dot" style="background:#f59e0b"></span>L4 · 部门规章锚点</div>
      <div><span class="dot" style="background:#c084fc"></span>L5 · 最高法 / 最高检司法解释</div>
      <div><span class="dot" style="background:#fb7185"></span>L6 · 官方已废止旧法对照层 (112 部)</div>
    </div>
  </div>
</div>

<div class="footer-hint">左键拖拽: 3D 旋转 · 滚轮: 缩放 · 单击节点: 高亮级联依赖与故障详情 · 快捷键 Space: 暂停/恢复自动旋转</div>

<script>
const DATA = {json.dumps(payload, ensure_ascii=False)};

const LAYER_COLORS = ["#f43f5e", "#38bdf8", "#10b981", "#f59e0b", "#c084fc", "#94a3b8"];
const LAYER_NAMES = ["L1 宪法", "L2 法律", "L3 行政法规", "L4 部门规章", "L5 司法解释", "L6 已废止旧法 (112)"];
const LAYER_Y = [250, 150, 45, -50, -145, -250];
const LAYER_R = [40, 320, 370, 70, 330, 260];

const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");

let W = window.innerWidth, H = window.innerHeight, DPR = window.devicePixelRatio || 1;
function resize() {{
  W = window.innerWidth; H = window.innerHeight;
  canvas.width = W * DPR; canvas.height = H * DPR;
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
}}
window.addEventListener("resize", resize);
resize();

// 3D Camera State
let yaw = 0.55, pitch = 0.34, dist = 1080;
let autoOrbit = true;
let viewMode = "all"; // 'all' | 'faults' | 'core'
let selectedIdx = null;
let hoveredIdx = null;

// Precompute adjacency for instant cascade highlight
const inAdj = Array.from({{ length: DATA.nodes.length }}, () => []);
const outAdj = Array.from({{ length: DATA.nodes.length }}, () => []);
const brokenNodes = new Set();
const coreNodes = new Set();

for (const e of DATA.edges) {{
  const [s, t, w, kind] = e;
  outAdj[s].push(e);
  inAdj[t].push(e);
  if (kind === 2) {{ brokenNodes.add(s); brokenNodes.add(t); }}
  if (w >= 2 || kind === 2) {{ coreNodes.add(s); coreNodes.add(t); }}
}}
for (const n of DATA.nodes) {{
  if (n.in + n.out >= 6 || n.l === 0) coreNodes.add(n.i);
}}

// Top hub labels always gently shown
const TOP_HUB_IDS = new Set([
  "cn/const/1982", "cn/law/civil_code", "cn/law/criminal", "cn/law/company",
  "cn/law/labor_contract", "cn/law/legislation", "cn/law/iit"
]);
// Also label top 12 highest in-degree & broken-degree nodes dynamically
const sortedByIn = [...DATA.nodes].sort((a, b) => (b.in + b.br * 3) - (a.in + a.br * 3));
for (const n of sortedByIn.slice(0, 14)) TOP_HUB_IDS.add(n.id);

function shortLabel(t) {{
  return t.replace(/^中华人民共和国/, "")
          .replace(/^最高人民法院关于适用《([^》]+)》/, "高法·$1:")
          .replace(/^最高人民法院关于审理/, "高法·")
          .replace(/^最高人民法院关于/, "高法·")
          .slice(0, 16);
}}

function project(x, y, z) {{
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const x1 = x * cy - z * sy;
  const z1 = x * sy + z * cy;
  const y2 = y * cp - z1 * sp;
  const z2 = y * sp + z1 * cp;
  const fov = 920;
  const dz = dist + z2;
  if (dz < 80) return null;
  const scale = fov / dz;
  // Slight left offset to balance right HUD panel
  const cx = (W - 280) * 0.5;
  const cyScreen = H * 0.52;
  return {{ sx: cx + x1 * scale, sy: cyScreen - y2 * scale, scale, depth: z2 }};
}}

let lastProjected = [];
let activeSet = null;
let activeEdgeSet = null;

function recomputeSelection() {{
  if (selectedIdx === null) {{
    activeSet = null; activeEdgeSet = null;
    return;
  }}
  activeSet = new Set([selectedIdx]);
  activeEdgeSet = new Set();
  // Direct incoming & outgoing + 2-hop downstream dependents
  for (const e of outAdj[selectedIdx]) {{ activeSet.add(e[1]); activeEdgeSet.add(e); }}
  for (const e of inAdj[selectedIdx]) {{
    activeSet.add(e[0]); activeEdgeSet.add(e);
    for (const e2 of inAdj[e[0]]) {{ activeSet.add(e2[0]); activeEdgeSet.add(e2); }}
  }}
}}

function setMode(m) {{
  viewMode = m;
  document.getElementById("mAll").classList.toggle("active", m === "all");
  document.getElementById("mFaults").classList.toggle("active", m === "faults");
  document.getElementById("mCore").classList.toggle("active", m === "core");
}}

function toggleOrbit() {{
  autoOrbit = !autoOrbit;
  const b = document.getElementById("btnOrbit");
  b.classList.toggle("active", autoOrbit);
  b.textContent = "3D 自动环绕: " + (autoOrbit ? "开" : "关");
}}

function resetCamera() {{ yaw = 0.55; pitch = 0.34; dist = 1080; }}
function clearSelection() {{
  selectedIdx = null; recomputeSelection();
  document.getElementById("inspector").innerHTML = "已清除选中。点击任意 3D 光点或搜索法典查看跨层依赖与机器证明故障。";
}}

function selectNode(idx) {{
  selectedIdx = idx;
  recomputeSelection();
  const n = DATA.nodes[idx];
  const inc = inAdj[idx], out = outAdj[idx];
  const fList = DATA.faults[n.t] || [];
  let faultHtml = "";
  if (fList.length > 0) {{
    faultHtml = `<div style="margin-top:8px;color:#fda4af;font-weight:600;">Lean 4 内核证明故障 (${{fList.length}}+):</div>` +
      fList.slice(0, 4).map(f => `<div class="fault-item"><b>[${{f.kind}}]</b> ${{f.cit}} → ${{f.tgt}}<br/>${{f.exp}}</div>`).join("");
  }}
  document.getElementById("inspector").innerHTML = `
    <div style="font-weight:700;font-size:13px;color:#fff;">${{n.t}}</div>
    <div style="color:#93c5fd;margin-top:3px;">${{LAYER_NAMES[n.l]}} · 状态: <b>${{n.st}}</b></div>
    <div style="margin-top:6px;">
      条文数: <b>${{n.a}}</b> · 内部互引: <b>${{n.sf}}</b><br/>
      被其他法典引用权重 (入度): <b>${{n.in}}</b>（${{inc.length}} 部）<br/>
      引用其他法典权重 (出度): <b>${{n.out}}</b>（${{out.length}} 部）<br/>
      涉及机器证明故障边权重: <b style="color:#fb7185">${{n.br}}</b>
    </div>
    ${{faultHtml}}
  `;
}}

function onSearch() {{
  const q = document.getElementById("searchBox").value.trim();
  const box = document.getElementById("searchRes");
  box.innerHTML = "";
  if (!q) return;
  const hits = DATA.nodes.filter(n => n.t.includes(q)).slice(0, 12);
  for (const h of hits) {{
    const div = document.createElement("div");
    div.className = "sitem";
    div.textContent = `[${{LAYER_NAMES[h.l].split(" ")[0]}}] ${{h.t}} (${{h.a}}条)`;
    div.onclick = () => {{ selectNode(h.i); }};
    box.appendChild(div);
  }}
}}

// Mouse & Wheel Controls
let dragging = false, lx = 0, ly = 0, movedDist = 0;
canvas.addEventListener("mousedown", e => {{ dragging = true; lx = e.clientX; ly = e.clientY; movedDist = 0; }});
window.addEventListener("mouseup", () => {{ dragging = false; }});
window.addEventListener("mousemove", e => {{
  if (dragging) {{
    const dx = e.clientX - lx, dy = e.clientY - ly;
    movedDist += Math.hypot(dx, dy);
    yaw += dx * 0.0055;
    pitch = Math.max(-1.25, Math.min(1.25, pitch + dy * 0.0055));
    lx = e.clientX; ly = e.clientY;
  }} else {{
    // Hover hit test
    const mx = e.clientX, my = e.clientY;
    let best = null, bestD = 14;
    for (const p of lastProjected) {{
      if (!p.vis) continue;
      const d = Math.hypot(mx - p.sx, my - p.sy);
      if (d < Math.max(8, p.rad + 4) && d < bestD) {{ bestD = d; best = p.n.i; }}
    }}
    hoveredIdx = best;
  }}
}});
canvas.addEventListener("click", e => {{
  if (movedDist > 6) return;
  if (hoveredIdx !== null) selectNode(hoveredIdx);
}});
canvas.addEventListener("wheel", e => {{
  e.preventDefault();
  dist = Math.max(360, Math.min(2200, dist + e.deltaY * 0.75));
}}, {{ passive: false }});
window.addEventListener("keydown", e => {{
  if (e.code === "Space" && document.activeElement.tagName !== "INPUT") {{
    e.preventDefault();
    toggleOrbit();
  }}
}});

function drawLayerDiscs() {{
  for (let li = 0; li < 6; li++) {{
    const y = LAYER_Y[li], R = LAYER_R[li];
    const pts = [];
    const segs = 56;
    for (let s = 0; s <= segs; s++) {{
      const a = (s / segs) * Math.PI * 2;
      const p = project(R * Math.cos(a), y, R * Math.sin(a));
      if (p) pts.push(p);
    }}
    if (pts.length < 3) continue;
    ctx.beginPath();
    ctx.moveTo(pts[0].sx, pts[0].sy);
    for (let k = 1; k < pts.length; k++) ctx.lineTo(pts[k].sx, pts[k].sy);
    ctx.closePath();
    ctx.fillStyle = li === 5 ? "rgba(244, 63, 94, 0.045)" : "rgba(56, 189, 248, 0.032)";
    ctx.fill();
    ctx.strokeStyle = li === 5 ? "rgba(251, 113, 133, 0.24)" : "rgba(125, 165, 240, 0.19)";
    ctx.lineWidth = 1;
    ctx.stroke();

    // Layer label on the right rim
    const lp = project(R + 18, y, 0);
    if (lp) {{
      ctx.font = "600 11px Segoe UI, Microsoft YaHei";
      ctx.fillStyle = LAYER_COLORS[li];
      ctx.globalAlpha = 0.85;
      ctx.fillText(LAYER_NAMES[li], lp.sx + 6, lp.sy + 4);
      ctx.globalAlpha = 1;
    }}
  }}
}}

function render() {{
  if (autoOrbit && !dragging) yaw += 0.0026;
  ctx.clearRect(0, 0, W, H);

  drawLayerDiscs();

  // Project all nodes
  const projMap = new Array(DATA.nodes.length);
  const drawNodes = [];
  for (const n of DATA.nodes) {{
    const p = project(n.x, n.y, n.z);
    if (!p) continue;
    let vis = true;
    if (viewMode === "faults" && !brokenNodes.has(n.i)) vis = false;
    if (viewMode === "core" && !coreNodes.has(n.i)) vis = false;
    const baseR = n.l === 5 ? 2.6 : Math.max(2.0, Math.min(11.5, 1.8 + Math.log2(n.a + 2) * 0.72 + Math.log2(n.in + 1) * 0.85));
    const rad = baseR * p.scale * 1.05;
    const rec = {{ n, sx: p.sx, sy: p.sy, scale: p.scale, depth: p.depth, rad, vis }};
    projMap[n.i] = rec;
    drawNodes.push(rec);
  }}
  lastProjected = drawNodes;

  // Draw 3D curved arcs (live edges first, crimson proved-fault beams on top!)
  for (let pass = 0; pass < 2; pass++) {{
    for (const e of DATA.edges) {{
      const [si, ti, w, kind] = e;
      const isFault = (kind === 2);
      if (pass === 0 && isFault) continue;
      if (pass === 1 && !isFault) continue;

      if (viewMode === "faults" && !isFault) continue;
      if (viewMode === "core" && !isFault && w < 2) continue;

      const ps = projMap[si], pt = projMap[ti];
      if (!ps || !pt) continue;

      let alpha = isFault ? 0.82 : (kind === 0 ? Math.min(0.42, 0.08 + Math.log2(w + 1) * 0.07) : 0.14);
      let lw = isFault ? Math.min(3.2, 1.1 + Math.log2(w + 1) * 0.6) : Math.min(2.6, 0.45 + Math.log2(w + 1) * 0.35);

      if (activeEdgeSet) {{
        if (activeEdgeSet.has(e)) {{
          alpha = isFault ? 0.98 : 0.88;
          lw = Math.max(lw * 1.7, 1.4);
        }} else {{
          alpha = 0.025;
        }}
      }}

      // Midpoint lifted outward for crisp 3D Bezier arch
      const ns = ps.n, nt = pt.n;
      const mx3 = (ns.x + nt.x) * 0.5 * 1.16;
      const my3 = (ns.y + nt.y) * 0.5 + (ns.l === nt.l ? 28 : 0);
      const mz3 = (ns.z + nt.z) * 0.5 * 1.16;
      const pm = project(mx3, my3, mz3);
      if (!pm) continue;

      ctx.beginPath();
      ctx.moveTo(ps.sx, ps.sy);
      ctx.quadraticCurveTo(pm.sx, pm.sy, pt.sx, pt.sy);
      ctx.strokeStyle = isFault
        ? `rgba(251, 70, 108, ${{alpha}})`
        : (kind === 0 ? `rgba(52, 211, 153, ${{alpha}})` : `rgba(251, 191, 36, ${{alpha}})`);
      ctx.lineWidth = lw;
      ctx.stroke();
    }}
  }}

  // Depth-sort nodes back-to-front (painter's algorithm)
  drawNodes.sort((a, b) => b.depth - a.depth);

  for (const rec of drawNodes) {{
    const n = rec.n;
    const isSel = selectedIdx === n.i;
    const isHov = hoveredIdx === n.i;
    const inAct = activeSet ? activeSet.has(n.i) : true;
    const isBroken = brokenNodes.has(n.i);

    let alpha = rec.vis ? (inAct ? 0.94 : 0.09) : 0.05;
    if (isSel || isHov) alpha = 1.0;

    const r = Math.max(1.4, rec.rad * (isSel ? 1.45 : (isHov ? 1.3 : 1.0)));

    // Subtle glow for major hubs or faulted nodes
    if ((isSel || isHov || (rec.vis && (n.in >= 25 || (viewMode === "faults" && isBroken)))) && inAct) {{
      ctx.beginPath();
      ctx.arc(rec.sx, rec.sy, r * 2.5, 0, Math.PI * 2);
      ctx.fillStyle = (isBroken && viewMode === "faults")
        ? `rgba(244, 63, 94, ${{alpha * 0.25}})`
        : `rgba(96, 165, 250, ${{alpha * 0.22}})`;
      ctx.fill();
    }}

    ctx.beginPath();
    ctx.arc(rec.sx, rec.sy, r, 0, Math.PI * 2);
    ctx.fillStyle = (viewMode === "faults" && isBroken && n.l === 5) ? "#f43f5e" : LAYER_COLORS[n.l];
    ctx.globalAlpha = alpha;
    ctx.fill();
    if (isSel || isHov) {{
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2;
      ctx.stroke();
    }}
    ctx.globalAlpha = 1;

    // Labels for key hubs, hovered, selected, or fault-mode main nodes
    const showLbl = isSel || isHov ||
      (rec.vis && inAct && (
        TOP_HUB_IDS.has(n.id) ||
        (viewMode === "faults" && n.br >= 3) ||
        (activeSet && activeSet.size <= 25)
      ));
    if (showLbl) {{
      ctx.font = (isSel || isHov) ? "700 12px Segoe UI, Microsoft YaHei" : "500 10.5px Segoe UI, Microsoft YaHei";
      ctx.fillStyle = (isSel || isHov) ? "#ffffff" : "rgba(226, 236, 255, 0.88)";
      ctx.fillText(shortLabel(n.t), rec.sx + r + 4, rec.sy + 3.5);
    }}
  }}

  requestAnimationFrame(render);
}}

render();
</script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(
        f"[build_viz_3d] Wrote {OUT_HTML.relative_to(REPO_ROOT)} "
        f"({OUT_HTML.stat().st_size / 1024:.1f} KB, {len(nodes_3d)} 3D nodes across 6 layers, {len(edges_3d)} cross-act 3D arcs)"
    )


if __name__ == "__main__":
    main()
