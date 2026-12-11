#!/usr/bin/env python3
"""
Low-Token Neuro-Symbolic Legal IR Pipeline (`tools/ir_pipeline.py`).

Implements the cost-efficient, auditable L4 formalization workflow:
  1. Zero-token rule pre-filter (`prefilter_article`): skips declarative/open-texture
     provisions before calling any LLM (~50-70% token reduction).
  2. Compact JSON Legal IR extraction (`extract_ir_openai_compat`): calls any low-cost
     OpenAI-compatible endpoint (DeepSeek / Qwen / Gemini Flash / local Ollama) with
     compact schema (~150 output tokens/article).
  3. Dual-Model Cross-Verification (`consensus_merge`): compares outputs from two
     independent cheap models; only disagreements or Lean-flagged anomalies escalate.
  4. Deterministic IR -> Lean 4 compiler (`compile_ir_to_lean`): generates
     `CnLaw/Generated/Norms.lean` with a kernel-checked grounding theorem.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
SEED_IR_PATH = REPO_ROOT / "data" / "ir" / "labor_contract_seed.json"
OUT_LEAN_NORMS = REPO_ROOT / "CnLaw" / "Generated" / "Norms.lean"

DEONTIC_KEYWORDS = ("应当", "必须", "不得", "禁止", "可以", "有权", "除外", "是指", "处以", "赔偿", "补偿")
OPEN_TEXTURE_MARKERS = ("情节严重", "合理期限", "适当", "必要时", "严重违反", "重大损害", "公平原则")
NUMERIC_RE = re.compile(r"[0-9０-９]+|[一二三四五六七八九十百千]+(?:日|月|个月|年|倍|%|元|万元)")

SYSTEM_PROMPT = """你是中国成文法形式化抽取器。请将给定法条的每一条核心规范抽取为紧凑 JSON 数组，严禁输出多余解释。
每条对象字段：
- "sub": 款路径（如 "k1", "k2"）
- "modality": 仅限 "obligation"|"prohibition"|"permission"|"power"|"exemption"|"definition"|"sanction"|"delegation"
- "subject": 主体（简短，如 "用人单位"、"劳动者"）
- "action": 规范行为摘要（≤30字）
- "open_texture": 布尔值（是否含“情节严重/合理期限”等裁量词）
- "quote": 原文精确摘录（≤40字）
仅输出合法 JSON 数组。"""


@dataclass
class IRNorm:
    id: str
    act_id: str
    art_num: int
    art_ext: int
    sub: str
    modality: str
    subject: str
    action: str
    open_texture: bool
    quote: str


def prefilter_article(text: str) -> Tuple[bool, str]:
    """Zero-token pre-filter deciding whether an article warrants LLM IR extraction."""
    has_deontic = any(k in text for k in DEONTIC_KEYWORDS)
    has_numeric = bool(NUMERIC_RE.search(text))
    if not has_deontic and not has_numeric:
        return False, "declarative_or_structural_skip"
    return True, "numeric_and_deontic" if (has_deontic and has_numeric) else "deontic_only"


def extract_ir_openai_compat(
    act_id: str,
    art_num: int,
    art_text: str,
    *,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> Tuple[List[IRNorm], Dict[str, int]]:
    """Call any OpenAI-compatible cheap LLM endpoint (DeepSeek/Qwen/Flash/Ollama)."""
    base_url = (base_url or os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")).rstrip("/")
    api_key = api_key or os.getenv("LLM_API_KEY", "")
    model = model or os.getenv("LLM_MODEL", "deepseek-chat")
    if not api_key and "localhost" not in base_url and "127.0.0.1" not in base_url:
        raise RuntimeError("Set LLM_API_KEY (or use a local Ollama endpoint) to run live extraction.")

    payload = {
        "model": model,
        "temperature": 0.0,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"法规ID: {act_id}\n第{art_num}条原文:\n{art_text}"},
        ],
    }
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    content = data["choices"][0]["message"]["content"].strip()
    usage = data.get("usage", {})
    # Strip optional markdown code fences
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.DOTALL).strip()
    raw_items = json.loads(content)
    norms: List[IRNorm] = []
    for idx, item in enumerate(raw_items, 1):
        norms.append(IRNorm(
            id=f"{act_id}#a{art_num}.{idx}",
            act_id=act_id,
            art_num=art_num,
            art_ext=0,
            sub=str(item.get("sub", "k1")),
            modality=str(item["modality"]),
            subject=str(item["subject"]),
            action=str(item["action"]),
            open_texture=bool(item.get("open_texture", False)),
            quote=str(item["quote"]),
        ))
    return norms, {
        "prompt_tokens": int(usage.get("prompt_tokens", 0)),
        "completion_tokens": int(usage.get("completion_tokens", 0)),
    }


def consensus_merge(
    norms_a: List[IRNorm],
    norms_b: List[IRNorm],
) -> Tuple[List[IRNorm], List[Tuple[IRNorm, Optional[IRNorm]]]]:
    """Cross-verify two cheap models' IR extractions by `(act_id, art_num, sub, modality)`.
    Agreed norms pass directly to Lean compilation; disagreements escalate for audit."""
    key_fn = lambda n: (n.act_id, n.art_num, n.art_ext, n.sub, n.modality)
    map_b: Dict[tuple, IRNorm] = {key_fn(n): n for n in norms_b}
    agreed: List[IRNorm] = []
    escalate: List[Tuple[IRNorm, Optional[IRNorm]]] = []
    seen_b: set[tuple] = set()

    for na in norms_a:
        k = key_fn(na)
        if k in map_b:
            nb = map_b[k]
            seen_b.add(k)
            if na.open_texture == nb.open_texture:
                agreed.append(na)
            else:
                escalate.append((na, nb))
        else:
            escalate.append((na, None))

    for nb in norms_b:
        k = key_fn(nb)
        if k not in seen_b:
            escalate.append((nb, None))

    return agreed, escalate


def _lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def compile_ir_to_lean(norms: List[IRNorm], out_path: Path = OUT_LEAN_NORMS) -> None:
    """Deterministically compile JSON IR norms into `CnLaw/Generated/Norms.lean`
    with direct-act O(1) grounding checks (imports only target shards)."""
    stats_path = REPO_ROOT / "data" / "generated" / "phase2_stats.json"
    st = json.loads(stats_path.read_text(encoding="utf-8")) if stats_path.exists() else {}
    act_lean_names = st.get("act_lean_names", {})
    act_shard_map = st.get("act_shard_map", {})
    needed_shards = sorted({act_shard_map[n.act_id] for n in norms if n.act_id in act_shard_map})

    lines = [
        "import CnLaw.Kernel.Norm",
    ] + [f"import CnLaw.Generated.{s}" for s in needed_shards] + [
        "",
        "/-! Auto-generated L4 Typed Normative Rules compiled from Legal JSON IR (`tools/ir_pipeline.py`). -/",
        "",
        "namespace CnLaw.Generated",
        "",
        "def extractedNorms : List NormEntry := [",
    ]
    for n in norms:
        ot = "true" if n.open_texture else "false"
        lines.append(
            f"  {{ id := {_lean_str(n.id)}, actId := {_lean_str(n.act_id)}, "
            f"artKey := ({n.art_num}, {n.art_ext}), sub := {_lean_str(n.sub)}, "
            f"modality := .{n.modality}, subject := {_lean_str(n.subject)}, "
            f"action := {_lean_str(n.action)}, openTexture := {ot}, quote := {_lean_str(n.quote)} }},"
        )
    lines.append("]")
    lines.append("")
    checks = []
    for n in norms:
        lname = act_lean_names.get(n.act_id, "act_0000")
        checks.append(
            f"({lname}.id == {_lean_str(n.act_id)} && {lname}.status == .inForce && "
            f"match {lname}.findArticle ({n.art_num}, {n.art_ext}) with | some a => a.liveSub {_lean_str(n.sub)} | none => false)"
        )
    lines.append("def extractedNormsGrounded : Bool :=")
    lines.append("  " + " &&\n  ".join(checks) if checks else "  true")
    lines.append("")
    lines.append("theorem all_norms_grounded : extractedNormsGrounded = true := by decide")
    lines.append("")
    lines.append("end CnLaw.Generated")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[ir_pipeline] Compiled {len(norms)} IR norms into {out_path.relative_to(REPO_ROOT)}")


def load_ir_file(path: Path) -> List[IRNorm]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [IRNorm(**item) for item in raw]


if __name__ == "__main__":
    if SEED_IR_PATH.exists():
        seed_norms = load_ir_file(SEED_IR_PATH)
        compile_ir_to_lean(seed_norms)
    else:
        print(f"[warn] Seed IR not found at {SEED_IR_PATH}")
