"""Unit tests for amendment extension filenames (`第133条之一.md`) and low-token IR pipeline."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.cn_parser import parse_act_dir
from tools.ir_pipeline import IRNorm, consensus_merge, load_ir_file, prefilter_article


def test_criminal_extension_filename_parsing(tmp_path: Path):
    (tmp_path / "第133条.md").write_text("# 第一百三十三条\n\n违反交通运输管理法规。\n", encoding="utf-8")
    (tmp_path / "第133条之一.md").write_text("# 第一百三十三条之一\n\n在道路上驾驶机动车追逐竞驶。\n", encoding="utf-8")
    (tmp_path / "第133条之二.md").write_text("# 第一百三十三条之二\n\n对行驶中的公共交通工具的驾驶人员使用暴力。\n", encoding="utf-8")

    act = parse_act_dir(tmp_path, "cn/law/criminal", "中华人民共和国刑法", "npcLaw", 20240301)
    assert [a.key for a in act.articles] == [(133, 0), (133, 1), (133, 2)]


def test_ir_prefilter_and_dual_model_consensus():
    keep, reason = prefilter_article("劳动合同期限一年以上不满三年的，试用期不得超过二个月。")
    assert keep is True and reason == "numeric_and_deontic"

    skip, reason2 = prefilter_article("为了保护民事主体的合法权益，制定本法。")
    assert skip is False and reason2 == "declarative_or_structural_skip"

    n1 = IRNorm("id1", "cn/law/labor_contract", 19, 0, "k1", "prohibition", "用人单位", "试用期上限", False, "不得超过二个月")
    n2 = IRNorm("id2", "cn/law/labor_contract", 19, 0, "k1", "prohibition", "用人单位", "试用期上限", False, "不得超过二个月")
    n3 = IRNorm("id3", "cn/law/labor_contract", 19, 0, "k2", "obligation", "用人单位", "其他义务", False, "仅一次")

    agreed, escalate = consensus_merge([n1, n3], [n2])
    assert len(agreed) == 1 and agreed[0].sub == "k1"
    assert len(escalate) == 1 and escalate[0][0].sub == "k2"


def test_seed_ir_loads_cleanly():
    seed = load_ir_file(Path(__file__).resolve().parent.parent / "data" / "ir" / "labor_contract_seed.json")
    assert len(seed) == 10
    assert all(n.act_id.startswith("cn/") for n in seed)
