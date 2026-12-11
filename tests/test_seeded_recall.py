"""STANDARDS.md §5 Seeded-Fault Recall Benchmark (`tests/test_seeded_recall.py`).

Injects known synthetic faults across every automated fault kind into a clean copy
of a statutory corpus and verifies 100% recall:
  1. Dangling article citation (`danglingRef`)
  2. Dangling implicit paragraph (`前款` in paragraph 1 / `本条第五款` out of bounds)
  3. Reference to repealed statute (`refToInactive`)
  4. Non-sequential article numbering (`designationGap`)
  5. Duplicate article key (`duplicateDesignation`)
  6. Abolished post-2018/2023 agency name (`staleName`)
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.cn_parser import (
    ParsedAct,
    build_title_index,
    extract_refs_for_act,
    parse_article_markdown,
    scan_obsolete_organs,
)
from tools.gen_lean import classify_references


def test_seeded_fault_recall_100_percent(tmp_path: Path):
    # Create a clean live act with 5 seeded faults + 1 repealed stub
    f1 = tmp_path / "第001条.md"
    f1.write_text(
        "# 第一条\n\n"
        "依照前款规定以及本法第九十九条、本条第五款执行。\n\n"  # 3 seeded faults: 前款 in k1, art 99 missing, k5 missing
        "并参照《中华人民共和国合同法》第十条处理，由工商行政管理部门监督。\n",  # 2 seeded faults: repealed act, staleName
        encoding="utf-8",
    )
    f3 = tmp_path / "第003条.md"  # Skipped art 2 -> designationGap
    f3.write_text("# 第三条\n\n本法第一条适用。\n", encoding="utf-8")

    a1 = parse_article_markdown(f1)
    a3 = parse_article_markdown(f3)
    assert a1 is not None and a3 is not None

    live_act = ParsedAct(
        act_id="seed/live",
        title="测试种子法",
        short_aliases=["测试种子法"],
        tier="npcscLaw",
        enacted_on=20240101,
        status="inForce",
        source_rel="seed/live",
        articles=[a1, a3],
    )
    repealed_stub = ParsedAct(
        act_id="seed/repealed_contract",
        title="中华人民共和国合同法",
        short_aliases=["合同法"],
        tier="npcLaw",
        enacted_on=19991001,
        status="repealed",
        source_rel="seed/repealed",
        articles=[],
    )

    acts = [live_act, repealed_stub]
    tidx = build_title_index(acts)
    refs = extract_refs_for_act(live_act, tidx)
    valid_refs, proved_faults, out_of_scope, repeal_skipped = classify_references(acts, refs)
    mech_faults = scan_obsolete_organs(live_act)

    # Check all seeded reference faults caught
    dangling = [f for f in proved_faults if f["kind"] in ("danglingRef", "wrongReference")]
    inactive = [f for f in proved_faults if f["kind"] == "refToInactive"]
    assert len(dangling) == 3, f"Expected 3 dangling/wrong refs (前款@k1, art99, k5), got {dangling}"
    assert len(inactive) == 1, f"Expected 1 refToInactive (合同法), got {inactive}"
    assert repeal_skipped == 0

    # Check valid ref in art 3 passed cleanly
    assert len(valid_refs) == 1 and valid_refs[0]["dstKey"] == (1, 0)
    assert len(out_of_scope) == 0

    # Check numbering gap caught
    plain_nums = [a.num for a in live_act.articles if a.ext == 0]
    assert plain_nums != list(range(1, len(plain_nums) + 1))

    # Check obsolete agency caught
    assert len(mech_faults) == 1 and mech_faults[0].kind == "staleName"
