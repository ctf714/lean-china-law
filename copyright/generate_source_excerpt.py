#!/usr/bin/env python3
"""
Generate CPCC (中国版权保护中心) compliant Software Copyright source-code
identification material (`copyright/源程序鉴别材料_60页.txt`):
  - Strictly excludes blank lines and auto-generated raw data blobs
  - Packs all core hand-written Lean 4 kernel/logic modules + Python compiler,
    network analysis, IR pipeline, audit & 3D visualization source code
  - Formats into first 30 pages + last 30 pages (50 lines per page = 3,000 lines
    if total >= 3,000 lines, or full source if < 3,000 lines per CPCC rules)
  - Adds CPCC-standard header (`软件名称 V1.0 | 第 X 页`) on every page.
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = REPO_ROOT / "copyright" / "源程序鉴别材料_60页.txt"

SOFTWARE_HEADER = "基于形式化定理证明的成文法引用一致性检验与多层复杂网络分析系统 V1.0"
LINES_PER_PAGE = 50

# Core original source files (Lean 4 kernels + theories + Python compiler/network/IR/3D viz)
SOURCE_FILES = [
    "CnLaw/Kernel/Basic.lean",
    "CnLaw/Kernel/Fault.lean",
    "CnLaw/Kernel/Norm.lean",
    "Logic/Kernel/Sound.lean",
    "Logic/Kernel/Hierarchy.lean",
    "Logic/Kernel/Grid.lean",
    "Logic/Labor/Probation.lean",
    "Logic/Labor/Severance.lean",
    "Logic/Labor/HierarchyCases.lean",
    "Logic/Controls.lean",
    "tools/fetch_corpus.py",
    "tools/cn_parser.py",
    "tools/gen_lean.py",
    "tools/ir_pipeline.py",
    "tools/export_results.py",
    "tools/network_analysis.py",
    "tools/build_viz.py",
    "tools/build_viz_3d.py",
    "tools/audit.py",
    "tests/test_cn_parser.py",
    "tests/test_ir_and_extensions.py",
    "tests/test_seeded_recall.py",
]


def main() -> None:
    all_lines: list[str] = []
    file_counts: list[tuple[str, int]] = []
    for rel in SOURCE_FILES:
        p = REPO_ROOT / rel
        if not p.exists():
            continue
        raw_lines = p.read_text(encoding="utf-8").splitlines()
        # Strip pure blank lines per CPCC cleanliness guidelines; keep meaningful code lines
        non_blank = [ln.rstrip() for ln in raw_lines if ln.strip()]
        file_counts.append((rel, len(non_blank)))
        all_lines.append(f"// ===== FILE: {rel} =====")
        all_lines.extend(non_blank)

    total_lines = len(all_lines)
    total_pages = (total_lines + LINES_PER_PAGE - 1) // LINES_PER_PAGE

    if total_pages > 60:
        first_30 = all_lines[: 30 * LINES_PER_PAGE]
        last_30 = all_lines[-30 * LINES_PER_PAGE :]
        selected = first_30 + last_30
        mode = f"前30页 + 后30页（共60页，3,000行；总原创核心代码 {total_lines} 行 / {total_pages} 页）"
    else:
        selected = all_lines
        mode = f"全部源程序（共 {total_pages} 页，{total_lines} 行，符合版权中心不足60页全量提交规范）"

    out_chunks: list[str] = []
    num_out_pages = (len(selected) + LINES_PER_PAGE - 1) // LINES_PER_PAGE
    for pg in range(num_out_pages):
        chunk = selected[pg * LINES_PER_PAGE : (pg + 1) * LINES_PER_PAGE]
        out_chunks.append(f"{'='*78}")
        out_chunks.append(f"页眉：{SOFTWARE_HEADER}    第 {pg + 1} 页 / 共 {num_out_pages} 页")
        out_chunks.append(f"{'='*78}")
        out_chunks.extend(chunk)
        out_chunks.append("")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text("\n".join(out_chunks), encoding="utf-8")
    print(f"[copyright] Generated {OUT_PATH.relative_to(REPO_ROOT)}: {mode}")
    print(f"[copyright] Original core files included: {len(file_counts)}, non-blank LOC: {total_lines}")


if __name__ == "__main__":
    main()
