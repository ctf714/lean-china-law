#!/usr/bin/env python3
"""
Deterministic parser for Chinese statutory Markdown from `lexifina/china-law`.

Key PRC legislative drafting features handled deterministically (0 LLM tokens):
1. Chinese numerals up to thousands + amendment extensions (`第一百三十三条之一`).
2. Implicit unnumbered paragraphs (`款`) with properly attached explicit items
   (`（一）` -> `x1`) and sub-items (`1.` -> `m1`) so item line breaks do NOT
   falsely increment the paragraph counter (`款`).
3. Relative Chinese citations (`前款`, `前两款`, `本条第X款`, `本法/本条例/本规定/本解释第X条`).
4. Cross-act citations (`《...》第X条第Y款`) with strict closed-world discipline:
   citations to out-of-scope acts are counted separately, NEVER falsely flagged.
5. Post-2018 / post-2023 institutional reform obsolete organ scanner (`mechanical` basis).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

CN_DIGITS = {
    "零": 0, "〇": 0,
    "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}
CN_UNITS = {"十": 10, "百": 100, "千": 1000}


def cn_to_int(s: str) -> Optional[int]:
    """Convert Chinese numeral string (1..9999) or Arabic digits to int."""
    s = s.strip()
    if not s:
        return None
    if s.isdigit():
        return int(s)
    total = 0
    current = 0
    seen_any = False
    for ch in s:
        if ch in CN_DIGITS:
            current = CN_DIGITS[ch]
            seen_any = True
        elif ch in CN_UNITS:
            unit = CN_UNITS[ch]
            if current == 0:
                current = 1
            total += current * unit
            current = 0
            seen_any = True
        else:
            return None
    if not seen_any:
        return None
    return total + current


@dataclass
class ParsedSub:
    path: str          # e.g. "k1", "k1/x1", "k2"
    kind: str          # "paragraph" | "item" | "subitem"
    para_num: int      # 1-based paragraph number (`款`)
    text: str
    status: str = "inForce"


@dataclass
class ParsedArticle:
    num: int
    ext: int
    label: str
    status: str
    raw_text: str
    subs: List[ParsedSub] = field(default_factory=list)
    file_path: str = ""

    @property
    def key(self) -> Tuple[int, int]:
        return (self.num, self.ext)

    @property
    def paragraph_count(self) -> int:
        return sum(1 for s in self.subs if s.kind == "paragraph")


@dataclass
class ParsedAct:
    act_id: str
    title: str
    short_aliases: List[str]
    tier: str          # Lean NormTier constructor name
    enacted_on: int    # YYYYMMDD
    status: str        # "inForce" | "repealed" | ...
    source_rel: str
    articles: List[ParsedArticle] = field(default_factory=list)


@dataclass
class ExtractedRef:
    src_act: str
    src_key: Tuple[int, int]
    src_sub: str
    dst_act: Optional[str]     # None if out-of-scope external act
    dst_title_raw: str
    dst_key: Optional[Tuple[int, int]]
    dst_sub: str
    syntax: str                # internalRelative | internalExplicit | externalExplicit | externalActLevel
    quote: str
    full_para_text: str = ""


@dataclass
class MechanicalFinding:
    kind: str                  # staleName | numberingGap | duplicateDesignation
    src_act: str
    src_key: Tuple[int, int]
    src_sub: str
    target_citation: str
    words: str
    explanation: str


# Regexes for article headings and subdivisions
RE_HEADING = re.compile(
    r"^#+\s*第([一二三四五六七八九十百千零〇0-9]+)条(?:之([一二三四五六七八九十0-9]+))?"
)
RE_FILENAME_ART = re.compile(r"^第(\d+)条(?:之([一二三四五六七八九十0-9]+))?\.md$")
RE_ITEM_LINE = re.compile(r"^[（(]([一二三四五六七八九十百]+)[）)]")
RE_SUBITEM_LINE = re.compile(r"^(\d+)[．.、]")

# Repealed article markers inside an otherwise in-force act
RE_REPEALED_BODY = re.compile(r"^\s*[（(]?(?:已删除|删除|略|废止|已废止)[）)]?。?\s*$")

# Obsolete PRC agencies abolished or renamed in 2018 / 2023 institutional reforms
OBSOLETE_ORGANS: List[Tuple[str, str]] = [
    ("国家工商行政管理总局", "2018年机构改革并入国家市场监督管理总局"),
    ("工商行政管理部门", "2018年机构改革职能划入市场监督管理部门"),
    ("工商行政管理机关", "2018年机构改革职能划入市场监督管理部门"),
    ("国家质量监督检验检疫总局", "2018年机构改革撤销，职能分别划入市场监管总局与海关总署"),
    ("质量技术监督部门", "2018年机构改革职能划入市场监督管理部门"),
    ("中国银行业监督管理委员会", "2018年合并为银保监会，2023年改组为国家金融监督管理总局"),
    ("中国保险监督管理委员会", "2018年合并为银保监会，2023年改组为国家金融监督管理总局"),
    ("中国银行保险监督管理委员会", "2023年机构改革撤销，组建国家金融监督管理总局"),
    ("国家食品药品监督管理总局", "2018年机构改革撤销，组建国家市场监管总局与国家药监局"),
    ("国家卫生和计划生育委员会", "2018年机构改革撤销，组建国家卫生健康委员会"),
    ("卫生计生行政部门", "2018年机构改革调整为卫生健康行政部门"),
    ("国家环境保护总局", "2008年改为环保部，2018年组建生态环境部"),
    ("环境保护行政主管部门", "2018年机构改革调整为生态环境主管部门"),
    ("国土资源行政主管部门", "2018年机构改革职能划入自然资源主管部门"),
    ("国家安全生产监督管理总局", "2018年机构改革撤销，组建应急管理部"),
    ("国家旅游局", "2018年机构改革撤销，组建文化和旅游部"),
]


def parse_article_markdown(md_path: Path) -> Optional[ParsedArticle]:
    """Parse a single `第XXXX条.md` file into structured `ParsedArticle`."""
    raw = md_path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    if not lines:
        return None

    num: Optional[int] = None
    ext: int = 0
    label: str = md_path.stem
    body_start = 0

    m_head = RE_HEADING.match(lines[0].strip())
    if m_head:
        num = cn_to_int(m_head.group(1))
        ext = cn_to_int(m_head.group(2)) if m_head.group(2) else 0
        label = lines[0].lstrip("#").strip()
        body_start = 1
    else:
        m_fn = RE_FILENAME_ART.match(md_path.name)
        if m_fn:
            num = int(m_fn.group(1))
            ext = (cn_to_int(m_fn.group(2)) or 0) if m_fn.group(2) else 0

    if num is None:
        return None

    body_text = "\n".join(lines[body_start:]).strip()
    status = "repealed" if (not body_text or RE_REPEALED_BODY.match(body_text)) else "inForce"

    # Split into blank-line blocks while attaching explicit items/subitems to current `款`
    raw_blocks = [b.strip() for b in re.split(r"\n\s*\n", body_text) if b.strip()]
    subs: List[ParsedSub] = []
    cur_k = 0
    cur_x = 0

    for block in raw_blocks:
        # Handle multi-line block where lines inside may be items
        sub_lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        for idx_ln, ln in enumerate(sub_lines):
            m_item = RE_ITEM_LINE.match(ln)
            m_sub = RE_SUBITEM_LINE.match(ln)
            if m_item and cur_k > 0:
                x_num = cn_to_int(m_item.group(1))
                cur_x = x_num if x_num is not None else (cur_x + 1)
                subs.append(ParsedSub(
                    path=f"k{cur_k}/x{cur_x}",
                    kind="item",
                    para_num=cur_k,
                    text=ln,
                    status=status,
                ))
            elif m_sub and cur_k > 0 and cur_x > 0:
                m_num = int(m_sub.group(1))
                subs.append(ParsedSub(
                    path=f"k{cur_k}/x{cur_x}/m{m_num}",
                    kind="subitem",
                    para_num=cur_k,
                    text=ln,
                    status=status,
                ))
            else:
                # Only the first line of a blank-line-separated block starts a new paragraph,
                # unless it's a continuation line inside the same block.
                if idx_ln == 0:
                    cur_k += 1
                    cur_x = 0
                    subs.append(ParsedSub(
                        path=f"k{cur_k}",
                        kind="paragraph",
                        para_num=cur_k,
                        text=ln,
                        status=status,
                    ))
                else:
                    # Merge continuation line into the previous subdivision
                    if subs:
                        subs[-1].text += "\n" + ln

    return ParsedArticle(
        num=num,
        ext=ext,
        label=label,
        status=status,
        raw_text=body_text,
        subs=subs,
        file_path=str(md_path),
    )


def parse_act_dir(
    act_dir: Path,
    act_id: str,
    title: str,
    tier: str,
    enacted_on: int,
    status: str = "inForce",
    short_aliases: Optional[List[str]] = None,
    source_rel: str = "",
) -> ParsedAct:
    """Parse all `第*条*.md` files inside an act directory."""
    articles: List[ParsedArticle] = []
    if act_dir.exists():
        art_files = sorted(
            [p for p in act_dir.iterdir() if p.is_file() and RE_FILENAME_ART.match(p.name)],
            key=lambda p: (
                int(RE_FILENAME_ART.match(p.name).group(1)),
                (cn_to_int(RE_FILENAME_ART.match(p.name).group(2)) or 0)
                if RE_FILENAME_ART.match(p.name).group(2)
                else 0,
            ),
        )
        for p in art_files:
            parsed = parse_article_markdown(p)
            if parsed is not None:
                if status != "inForce":
                    parsed.status = status
                    for s in parsed.subs:
                        s.status = status
                articles.append(parsed)

    aliases = list(short_aliases or [])
    if title not in aliases:
        aliases.append(title)
    if title.startswith("中华人民共和国"):
        short = title[len("中华人民共和国"):]
        if short not in aliases:
            aliases.append(short)

    return ParsedAct(
        act_id=act_id,
        title=title,
        short_aliases=aliases,
        tier=tier,
        enacted_on=enacted_on,
        status=status,
        source_rel=source_rel,
        articles=articles,
    )


# Citation regex patterns
RE_ART_SPEC = (
    r"第([一二三四五六七八九十百千零〇0-9]+)条"
    r"(?:之([一二三四五六七八九十0-9]+))?"
    r"(?:第([一二三四五六七八九十0-9]+)款)?"
)
RE_ART_CHAIN = re.compile(r"^[、，,及和]*" + RE_ART_SPEC)
RE_EXTERNAL_ART = re.compile(r"《([^《》\n]{2,60})》" + RE_ART_SPEC)
RE_EXTERNAL_ACT_ONLY = re.compile(r"《([^《》\n]{2,60})》")
RE_INTERNAL_EXPLICIT = re.compile(r"(本法|本条例|本规定|本解释|本办法)" + RE_ART_SPEC)
RE_THIS_ART_PARA = re.compile(r"本条第([一二三四五六七八九十0-9]+)款")
RE_PREV_TWO_PARA = re.compile(r"前[两二]款")
RE_PREV_PARA = re.compile(r"(?<!之)前款")
RE_PREV_ART = re.compile(r"本[法条规解办]{1,2}前条")


def _extract_chained_articles(txt: str, pos: int) -> List[Tuple[int, int, Optional[int], int]]:
    """Consume chained `、第Y条(第Z款)` immediately following an initial citation."""
    out: List[Tuple[int, int, Optional[int], int]] = []
    cur = pos
    while cur < len(txt):
        m = re.match(r"^[、及和]" + RE_ART_SPEC, txt[cur:])
        if not m:
            break
        n = cn_to_int(m.group(1))
        e = cn_to_int(m.group(2)) if m.group(2) else 0
        k = cn_to_int(m.group(3)) if m.group(3) else None
        cur += m.end()
        if n is not None:
            out.append((n, e or 0, k, cur))
    return out


def _snippet(text: str, start: int, end: int, pad: int = 24) -> str:
    lo = max(0, start - pad)
    hi = min(len(text), end + pad)
    return text[lo:hi].replace("\n", " ").strip()


def normalize_title(t: str) -> str:
    t = t.strip()
    if t.startswith("中华人民共和国"):
        return t[len("中华人民共和国"):]
    return t


def build_title_index(acts: List[ParsedAct]) -> Dict[str, str]:
    """Map full titles and short aliases to `act_id`."""
    idx: Dict[str, str] = {}
    for a in acts:
        for alias in a.short_aliases:
            idx[alias] = a.act_id
            idx[normalize_title(alias)] = a.act_id
    return idx


def extract_refs_for_act(act: ParsedAct, title_index: Dict[str, str]) -> List[ExtractedRef]:
    """Extract all internal and external statutory citations from an in-force act."""
    if act.status != "inForce":
        return []
    refs: List[ExtractedRef] = []

    bare_aliases = sorted(
        [k for k in title_index.keys() if len(k) >= 3 and k not in ("宪法",)],
        key=len,
        reverse=True,
    )
    re_bare_ext = (
        re.compile(r"(?<!《)(?:" + "|".join(re.escape(a) for a in bare_aliases) + r")" + RE_ART_SPEC)
        if bare_aliases
        else None
    )

    for art in act.articles:
        if art.status != "inForce":
            continue
        for sub in art.subs:
            txt = sub.text
            cur_k = sub.para_num
            covered_spans: List[Tuple[int, int]] = []

            # 1. External explicit with guillemets: 《XX法》第X条(之Y)(第Z款)(、第W条...)
            for m in RE_EXTERNAL_ART.finditer(txt):
                raw_title = m.group(1).strip()
                dst_num = cn_to_int(m.group(2))
                dst_ext = cn_to_int(m.group(3)) if m.group(3) else 0
                dst_k = cn_to_int(m.group(4)) if m.group(4) else None
                if dst_num is None:
                    continue
                dst_id = title_index.get(raw_title) or title_index.get(normalize_title(raw_title))
                end_pos = m.end()
                chained = _extract_chained_articles(txt, end_pos)
                if chained:
                    end_pos = chained[-1][3]
                covered_spans.append((m.start(), end_pos))
                quote = _snippet(txt, m.start(), end_pos)
                refs.append(ExtractedRef(
                    src_act=act.act_id,
                    src_key=art.key,
                    src_sub=sub.path,
                    dst_act=dst_id,
                    dst_title_raw=raw_title,
                    dst_key=(dst_num, dst_ext or 0),
                    dst_sub=f"k{dst_k}" if dst_k else "",
                    syntax="externalExplicit",
                    quote=quote,
                    full_para_text=txt,
                ))
                for cn, ce, ck, _ in chained:
                    refs.append(ExtractedRef(
                        src_act=act.act_id,
                        src_key=art.key,
                        src_sub=sub.path,
                        dst_act=dst_id,
                        dst_title_raw=raw_title,
                        dst_key=(cn, ce),
                        dst_sub=f"k{ck}" if ck else "",
                        syntax="externalExplicit",
                        quote=quote,
                        full_para_text=txt,
                    ))

            # 1b. Bare-title external explicit (very common in SPC judicial interpretations & impl. regs)
            if re_bare_ext is not None:
                for m in re_bare_ext.finditer(txt):
                    if any(s <= m.start() < e for s, e in covered_spans):
                        continue
                    matched_str = m.group(0)
                    art_pos = matched_str.find("第")
                    raw_title = matched_str[:art_pos]
                    dst_num = cn_to_int(m.group(1))
                    dst_ext = cn_to_int(m.group(2)) if m.group(2) else 0
                    dst_k = cn_to_int(m.group(3)) if m.group(3) else None
                    if dst_num is None:
                        continue
                    dst_id = title_index.get(raw_title) or title_index.get(normalize_title(raw_title))
                    if dst_id is None:
                        continue
                    end_pos = m.end()
                    chained = _extract_chained_articles(txt, end_pos)
                    if chained:
                        end_pos = chained[-1][3]
                    covered_spans.append((m.start(), end_pos))
                    quote = _snippet(txt, m.start(), end_pos)
                    refs.append(ExtractedRef(
                        src_act=act.act_id,
                        src_key=art.key,
                        src_sub=sub.path,
                        dst_act=dst_id,
                        dst_title_raw=raw_title,
                        dst_key=(dst_num, dst_ext or 0),
                        dst_sub=f"k{dst_k}" if dst_k else "",
                        syntax="externalExplicit",
                        quote=quote,
                        full_para_text=txt,
                    ))
                    for cn, ce, ck, _ in chained:
                        refs.append(ExtractedRef(
                            src_act=act.act_id,
                            src_key=art.key,
                            src_sub=sub.path,
                            dst_act=dst_id,
                            dst_title_raw=raw_title,
                            dst_key=(cn, ce),
                            dst_sub=f"k{ck}" if ck else "",
                            syntax="externalExplicit",
                            quote=quote,
                            full_para_text=txt,
                        ))

            # 2. External act-level: 《XX法》 (not immediately followed by 第X条)
            for m in RE_EXTERNAL_ACT_ONLY.finditer(txt):
                if any(s <= m.start() < e for s, e in covered_spans):
                    continue
                raw_title = m.group(1).strip()
                dst_id = title_index.get(raw_title) or title_index.get(normalize_title(raw_title))
                if dst_id is not None and dst_id != act.act_id:
                    refs.append(ExtractedRef(
                        src_act=act.act_id,
                        src_key=art.key,
                        src_sub=sub.path,
                        dst_act=dst_id,
                        dst_title_raw=raw_title,
                        dst_key=None,
                        dst_sub="",
                        syntax="externalActLevel",
                        quote=_snippet(txt, m.start(), m.end()),
                        full_para_text=txt,
                    ))

            # 3. Internal explicit: 本法/本条例/本规定/本解释 第X条(第Y款)(、第Z条...)
            for m in RE_INTERNAL_EXPLICIT.finditer(txt):
                dst_num = cn_to_int(m.group(2))
                dst_ext = cn_to_int(m.group(3)) if m.group(3) else 0
                dst_k = cn_to_int(m.group(4)) if m.group(4) else None
                if dst_num is None:
                    continue
                end_pos = m.end()
                chained = _extract_chained_articles(txt, end_pos)
                if chained:
                    end_pos = chained[-1][3]
                quote = _snippet(txt, m.start(), end_pos)
                refs.append(ExtractedRef(
                    src_act=act.act_id,
                    src_key=art.key,
                    src_sub=sub.path,
                    dst_act=act.act_id,
                    dst_title_raw=act.title,
                    dst_key=(dst_num, dst_ext or 0),
                    dst_sub=f"k{dst_k}" if dst_k else "",
                    syntax="internalExplicit",
                    quote=quote,
                ))
                for cn, ce, ck, _ in chained:
                    refs.append(ExtractedRef(
                        src_act=act.act_id,
                        src_key=art.key,
                        src_sub=sub.path,
                        dst_act=act.act_id,
                        dst_title_raw=act.title,
                        dst_key=(cn, ce),
                        dst_sub=f"k{ck}" if ck else "",
                        syntax="internalExplicit",
                        quote=quote,
                    ))

            # 4. Internal relative: 本条第X款
            for m in RE_THIS_ART_PARA.finditer(txt):
                dst_k = cn_to_int(m.group(1))
                if dst_k is None:
                    continue
                refs.append(ExtractedRef(
                    src_act=act.act_id,
                    src_key=art.key,
                    src_sub=sub.path,
                    dst_act=act.act_id,
                    dst_title_raw=act.title,
                    dst_key=art.key,
                    dst_sub=f"k{dst_k}",
                    syntax="internalRelative",
                    quote=_snippet(txt, m.start(), m.end()),
                ))

            # 5. Internal relative: 前两款
            for m in RE_PREV_TWO_PARA.finditer(txt):
                for offset in (2, 1):
                    target_k = cur_k - offset
                    refs.append(ExtractedRef(
                        src_act=act.act_id,
                        src_key=art.key,
                        src_sub=sub.path,
                        dst_act=act.act_id,
                        dst_title_raw=act.title,
                        dst_key=art.key,
                        dst_sub=f"k{target_k}" if target_k >= 1 else "k0_invalid",
                        syntax="internalRelative",
                        quote=_snippet(txt, m.start(), m.end()),
                    ))

            # 6. Internal relative: 前款
            for m in RE_PREV_PARA.finditer(txt):
                target_k = cur_k - 1
                refs.append(ExtractedRef(
                    src_act=act.act_id,
                    src_key=art.key,
                    src_sub=sub.path,
                    dst_act=act.act_id,
                    dst_title_raw=act.title,
                    dst_key=art.key,
                    dst_sub=f"k{target_k}" if target_k >= 1 else "k0_invalid",
                    syntax="internalRelative",
                    quote=_snippet(txt, m.start(), m.end()),
                ))

            # 7. Internal relative: 本法前条
            for m in RE_PREV_ART.finditer(txt):
                refs.append(ExtractedRef(
                    src_act=act.act_id,
                    src_key=art.key,
                    src_sub=sub.path,
                    dst_act=act.act_id,
                    dst_title_raw=act.title,
                    dst_key=(art.num - 1, 0),
                    dst_sub="",
                    syntax="internalRelative",
                    quote=_snippet(txt, m.start(), m.end()),
                ))

    return refs


def scan_obsolete_organs(act: ParsedAct) -> List[MechanicalFinding]:
    """Scan an in-force act for post-2018 / post-2023 abolished agency names."""
    if act.status != "inForce":
        return []
    findings: List[MechanicalFinding] = []
    for art in act.articles:
        if art.status != "inForce":
            continue
        for sub in art.subs:
            for organ, reason in OBSOLETE_ORGANS:
                pos = sub.text.find(organ)
                if pos != -1:
                    findings.append(MechanicalFinding(
                        kind="staleName",
                        src_act=act.act_id,
                        src_key=art.key,
                        src_sub=sub.path,
                        target_citation=organ,
                        words=_snippet(sub.text, pos, pos + len(organ)),
                        explanation=f"现行条文仍使用已撤销/更名机构称谓“{organ}”（{reason}）",
                    ))
    return findings
