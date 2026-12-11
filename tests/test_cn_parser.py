"""Unit tests for tools/cn_parser.py (Chinese numerals, implicit paragraphs, relative & cross-act refs)."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.cn_parser import (
    ParsedAct,
    build_title_index,
    cn_to_int,
    extract_refs_for_act,
    parse_article_markdown,
    scan_obsolete_organs,
)


def test_cn_to_int():
    assert cn_to_int("一") == 1
    assert cn_to_int("十") == 10
    assert cn_to_int("十二") == 12
    assert cn_to_int("二十") == 20
    assert cn_to_int("六十六") == 66
    assert cn_to_int("一百零一") == 101
    assert cn_to_int("一百三十三") == 133
    assert cn_to_int("一千二百六十") == 1260
    assert cn_to_int("47") == 47
    assert cn_to_int("无效") is None


def test_implicit_paragraphs_with_attached_items(tmp_path: Path):
    """Items `（一）`, `（二）` separated by blank lines must attach to `k1` and NOT increment `款`."""
    md = tmp_path / "第039条.md"
    md.write_text(
        "# 第三十九条\n\n"
        "劳动者有下列情形之一的，用人单位可以解除劳动合同：\n\n"
        "（一）在试用期间被证明不符合录用条件的；\n\n"
        "（二）严重违反用人单位的规章制度的；\n\n"
        "前款规定的情形由用人单位负举证责任。\n",
        encoding="utf-8",
    )
    art = parse_article_markdown(md)
    assert art is not None
    assert art.key == (39, 0)
    assert art.paragraph_count == 2
    paths = [s.path for s in art.subs]
    assert paths == ["k1", "k1/x1", "k1/x2", "k2"]

    act = ParsedAct(
        act_id="cn/law/labor_contract",
        title="中华人民共和国劳动合同法",
        short_aliases=["劳动合同法"],
        tier="npcscLaw",
        enacted_on=20130701,
        status="inForce",
        source_rel="法律/劳动合同法",
        articles=[art],
    )
    refs = extract_refs_for_act(act, build_title_index([act]))
    assert len(refs) == 1
    assert refs[0].src_sub == "k2"
    assert refs[0].dst_act == "cn/law/labor_contract"
    assert refs[0].dst_key == (39, 0)
    assert refs[0].dst_sub == "k1"
    assert refs[0].syntax == "internalRelative"


def test_external_repealed_and_out_of_scope_discipline(tmp_path: Path):
    """In-corpus repealed refs are captured; unknown external acts stay out-of-scope (`dst_act=None`)."""
    md = tmp_path / "第001条.md"
    md.write_text(
        "# 第一条\n\n"
        "依据《中华人民共和国合同法》第五十二条和《某个未收录条例》第三条，并参照本法第二条处理。\n",
        encoding="utf-8",
    )
    art = parse_article_markdown(md)
    assert art is not None

    src_act = ParsedAct(
        act_id="cn/ji/sample",
        title="测试司法解释",
        short_aliases=["测试司法解释"],
        tier="judicialInterp",
        enacted_on=20210101,
        status="inForce",
        source_rel="司法解释/测试",
        articles=[art],
    )
    repealed_contract = ParsedAct(
        act_id="cn/law/contract_1999_repealed",
        title="中华人民共和国合同法",
        short_aliases=["合同法"],
        tier="npcLaw",
        enacted_on=19991001,
        status="repealed",
        source_rel="repealed/合同法",
        articles=[],
    )
    tidx = build_title_index([src_act, repealed_contract])
    refs = extract_refs_for_act(src_act, tidx)

    ext_contract = [r for r in refs if r.dst_title_raw == "中华人民共和国合同法"]
    ext_unknown = [r for r in refs if r.dst_title_raw == "某个未收录条例"]
    internal_ref = [r for r in refs if r.syntax == "internalExplicit"]

    assert len(ext_contract) == 1 and ext_contract[0].dst_act == "cn/law/contract_1999_repealed"
    assert len(ext_unknown) == 1 and ext_unknown[0].dst_act is None
    assert len(internal_ref) == 1 and internal_ref[0].dst_key == (2, 0)


def test_obsolete_organ_scanner(tmp_path: Path):
    md = tmp_path / "第010条.md"
    md.write_text(
        "# 第十条\n\n由工商行政管理部门责令改正。\n",
        encoding="utf-8",
    )
    art = parse_article_markdown(md)
    assert art is not None
    act = ParsedAct(
        act_id="cn/law/test",
        title="测试法",
        short_aliases=[],
        tier="npcscLaw",
        enacted_on=20100101,
        status="inForce",
        source_rel="法律/测试法",
        articles=[art],
    )
    findings = scan_obsolete_organs(act)
    assert len(findings) == 1
    assert findings[0].kind == "staleName"
    assert findings[0].target_citation == "工商行政管理部门"
