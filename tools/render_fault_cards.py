#!/usr/bin/env python3
"""
Render 4 Lexifina-inspired editorial PNG cards (1600x900 @ 2x DPR) for X (Twitter)
and paper presentations, featuring verbatim PRC statutory excerpts, crimson
inline highlights + wavy underlines, red callout annotations, side-by-side
target comparison, and exact Lean 4.36.0 kernel proof footers.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "results" / "cards"
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

BASE_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1200px; height: 675px; overflow: hidden;
    background: #FAF8F3;
    color: #1A1A1A;
    font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  }
  .page {
    width: 1200px; height: 675px;
    padding: 30px 42px 24px 42px;
    display: flex; flex-direction: column; justify-content: space-between;
    position: relative;
    background:
      radial-gradient(circle at 92% 8%, rgba(220, 38, 38, 0.055), transparent 36%),
      linear-gradient(180deg, #FCFBF8 0%, #F6F3EB 100%);
  }
  .topbar {
    display: flex; justify-content: space-between; align-items: center;
    border-bottom: 1.5px solid #E5DFD2; padding-bottom: 11px;
  }
  .brand {
    display: flex; align-items: center; gap: 10px;
    font-size: 13px; font-weight: 700; letter-spacing: 0.9px; color: #374151;
    text-transform: uppercase;
  }
  .brand-dot { width: 9px; height: 9px; border-radius: 50%; background: #DC2626; }
  .tag-row { display: flex; gap: 8px; align-items: center; }
  .pill {
    font-family: Consolas, "JetBrains Mono", monospace;
    font-size: 11.5px; font-weight: 700; padding: 4px 10px; border-radius: 999px;
  }
  .pill-red { background: #FEE2E2; color: #B91C1C; border: 1px solid #FCA5A5; }
  .pill-dark { background: #111827; color: #F9FAFB; }

  .header { margin-top: 10px; margin-bottom: 12px; }
  .headline {
    font-size: 22.5px; font-weight: 800; color: #0F172A; letter-spacing: -0.3px; line-height: 1.25;
  }
  .headline .em { color: #DC2626; }
  .subhead { font-size: 13.5px; color: #4B5563; margin-top: 4px; }

  .stage {
    flex: 1; display: grid; gap: 22px; align-items: stretch; min-height: 0;
  }
  .stage-2col { grid-template-columns: 1.06fr 0.94fr; }
  .stage-2row { grid-template-columns: 1fr; grid-template-rows: 1fr 1fr; gap: 14px; }

  .doc-card {
    background: #FFFFFF;
    border: 1px solid #DFD9CA;
    border-radius: 12px;
    padding: 18px 22px;
    box-shadow: 0 6px 20px rgba(15, 23, 42, 0.045);
    display: flex; flex-direction: column; justify-content: space-between;
    position: relative;
  }
  .doc-card.broken-target {
    border-color: #FCA5A5;
    background: linear-gradient(180deg, #FFFFFF 0%, #FFF8F8 100%);
  }
  .doc-meta {
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 10px; padding-bottom: 8px; border-bottom: 1px dashed #E5E7EB;
  }
  .doc-title {
    font-size: 14px; font-weight: 700; color: #1E293B;
  }
  .doc-badge {
    font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 6px;
    white-space: nowrap;
  }
  .badge-live { background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; }
  .badge-rev  { background: #DBEAFE; color: #1E40AF; border: 1px solid #93C5FD; }
  .badge-dead { background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5; }

  .statute-text {
    font-family: "SimSun", "Songti SC", "Noto Serif SC", Georgia, serif;
    font-size: 16.5px; line-height: 1.85; color: #1F2937;
    text-align: justify;
  }
  .statute-text .art-num {
    font-weight: 700; color: #0F172A; margin-right: 6px;
  }
  .hl-red {
    background: rgba(220, 38, 38, 0.14);
    color: #B91C1C;
    font-weight: 700;
    padding: 1px 5px;
    border-radius: 4px;
    text-decoration: underline wavy #DC2626;
    text-underline-offset: 4px;
    text-decoration-thickness: 1.8px;
  }
  .hl-dim { color: #6B7280; }

  .callout {
    margin-top: 12px;
    background: #FEF2F2;
    border-left: 4px solid #DC2626;
    border-radius: 0 8px 8px 0;
    padding: 9px 13px;
    font-size: 12.8px; line-height: 1.5; color: #7F1D1D;
  }
  .callout b { color: #991B1B; }

  .ghost-box {
    margin-top: 12px;
    border: 2px dashed #DC2626;
    background: rgba(254, 226, 226, 0.55);
    border-radius: 8px;
    padding: 10px 14px;
    color: #991B1B;
    font-size: 13px; font-weight: 700;
    display: flex; align-items: center; gap: 10px;
  }
  .ghost-x {
    width: 24px; height: 24px; border-radius: 50%; background: #DC2626; color: #fff;
    display: inline-flex; align-items: center; justify-content: center;
    font-size: 14px; font-weight: 800; flex-shrink: 0;
  }

  .code-footer {
    margin-top: 14px;
    background: #0F172A;
    color: #E2E8F0;
    border-radius: 10px;
    padding: 10px 16px;
    display: flex; justify-content: space-between; align-items: center; gap: 18px;
    font-family: Consolas, "JetBrains Mono", monospace;
    font-size: 11px;
    white-space: nowrap;
  }
  .code-footer .kw { color: #60A5FA; font-weight: 700; }
  .code-footer .ok { color: #34D399; font-weight: 700; }
  .code-footer .url { color: #94A3B8; font-size: 11px; flex-shrink: 0; white-space: nowrap; }

  /* Card 4 bar chart panel */
  .cliff-box {
    display: flex; flex-direction: column; justify-content: space-between; gap: 12px;
  }
  .bar-row { display: flex; flex-direction: column; gap: 5px; }
  .bar-label {
    display: flex; justify-content: space-between; font-size: 13px; font-weight: 700; color: #1E293B;
  }
  .bar-track {
    width: 100%; height: 34px; background: #F1F5F9; border-radius: 8px; overflow: hidden;
    position: relative;
  }
  .bar-fill {
    height: 100%; display: flex; align-items: center; padding-left: 12px;
    font-family: Consolas, monospace; font-size: 13px; font-weight: 700; color: #fff;
    border-radius: 8px;
  }
  .delta-banner {
    background: #DC2626; color: #fff; border-radius: 10px; padding: 11px 15px;
    display: flex; justify-content: space-between; align-items: center; gap: 12px;
  }
  .delta-big { font-size: 20px; font-weight: 800; font-family: Consolas, monospace; white-space: nowrap; flex-shrink: 0; }
"""


CARDS = [
    (
        "card_01_company_law_drift.png",
        """
        <div class="topbar">
          <div class="brand"><span class="brand-dot"></span>lean-china-law · Formal Statutory Audit (1 / 4)</div>
          <div class="tag-row">
            <span class="pill pill-red">CN-REF-0151 · danglingRef</span>
            <span class="pill pill-dark">PROVED BY LEAN 4 KERNEL</span>
          </div>
        </div>
        <div class="header">
          <div class="headline">Cross-Tier Drift: Supreme Court Rule Cites a <span class="em">Non-Existent Paragraph</span> in 2023 Company Law</div>
          <div class="subhead">跨层漂移实证：现行最高法司法解释引用的《公司法》第71条第3款，在2023年修法后已彻底消失且条文主题剧变</div>
        </div>
        <div class="stage stage-2col">
          <div class="doc-card">
            <div>
              <div class="doc-meta">
                <div class="doc-title">《最高人民法院关于适用〈公司法〉若干问题的规定（四）》</div>
                <span class="doc-badge badge-live">现行有效 · sxx=3</span>
              </div>
              <div class="statute-text">
                <span class="art-num">第十六条</span>有限责任公司的自然人股东因继承发生变化时，其他股东主张依据<span class="hl-red">公司法第七十一条第三款</span>规定行使优先购买权的，人民法院不予支持，但公司章程另有规定或者全体股东另有约定的除外。
              </div>
            </div>
            <div class="callout">
              <b>▲ 机器标红故障：</b>本条援引“公司法第七十一条第三款”（旧公司法关于有限责任公司股权对外转让的优先购买权规则）。但在 2023 年新《公司法》全面重排条号后，该司法解释尚未同步修订。
            </div>
          </div>

          <div class="doc-card broken-target">
            <div>
              <div class="doc-meta">
                <div class="doc-title">《中华人民共和国公司法》（2023年修订 · 现行）</div>
                <span class="doc-badge badge-rev">仅存 2 款 · 主题已变</span>
              </div>
              <div class="statute-text" style="font-size:15.5px;">
                <span class="art-num">第七十一条</span><span class="hl-dim">【第1款】</span>股东会可以决议解任董事，决议作出之日解任生效。<br/><br/>
                <span class="hl-dim">【第2款】</span>无正当理由，在任期届满前解任董事的，该董事可以要求公司予以赔偿。
              </div>
              <div class="ghost-box">
                <span class="ghost-x">×</span>
                <span>第三款 (k3) 不存在！现行第71条已改为“解任董事”，原优先购买权条款已顺移至第84条。</span>
              </div>
            </div>
            <div class="callout" style="margin-top:10px;">
              <b>En:</b> Active Art. 71 now governs <i>director removal</i> and has only 2 paragraphs; equity pre-emption moved to Art. 84 in 2023.
            </div>
          </div>
        </div>
        <div class="code-footer">
          <div><span class="kw">theorem</span> provedFaults_ok : act_company_law.checkSubMissing (71, 0) 70 "k3" = <span class="ok">true</span> := <span class="kw">by decide</span></div>
          <div class="url">✓ Lean 4.36.0 · 0 sorry · github.com/ctf714/lean-china-law</div>
        </div>
        """,
    ),
    (
        "card_02_copyright_drift.png",
        """
        <div class="topbar">
          <div class="brand"><span class="brand-dot"></span>lean-china-law · Formal Statutory Audit (2 / 4)</div>
          <div class="tag-row">
            <span class="pill pill-red">CN-REF-0089 · danglingRef</span>
            <span class="pill pill-dark">PROVED BY LEAN 4 KERNEL</span>
          </div>
        </div>
        <div class="header">
          <div class="headline">Admin Regulation Points to <span class="em">Out-of-Bounds Paragraphs</span> in the Revised 2020 Copyright Law</div>
          <div class="subhead">行政法规滞后实证：现行《著作权法实施条例》共 7 处引用（第11/22/30/31/32条）因2020年上位法修法发生款号越界漂移</div>
        </div>
        <div class="stage stage-2col">
          <div class="doc-card">
            <div>
              <div class="doc-meta">
                <div class="doc-title">《中华人民共和国著作权法实施条例》</div>
                <span class="doc-badge badge-live">现行有效 · 行政法规</span>
              </div>
              <div class="statute-text" style="font-size:15.5px;">
                <span class="art-num">第十一条</span>著作权法第十六条第一款关于职务作品的规定中的“工作任务”，是指公民在该法人或者该组织中应当履行的职责。<br/><br/>
                <span class="hl-red">著作权法第十六条第二款</span>关于职务作品的规定中的“物质技术条件”，是指该法人或者该组织为公民完成创作专门提供的资金、设备或者资料。
              </div>
            </div>
            <div class="callout">
              <b>▲ 机器标红故障：</b>不仅本条（第11条）引用第16条第2款越界，同条例第22、30、31、32条及《著作权集体管理条例》第25条、 《地方志工作条例》第15条共计 <b>13 处</b> 均停留在2020年修法前的旧条款号！
            </div>
          </div>

          <div class="doc-card broken-target">
            <div>
              <div class="doc-meta">
                <div class="doc-title">《中华人民共和国著作权法》（2020年修正 · 现行）</div>
                <span class="doc-badge badge-rev">仅存 1 款 · 主题已变</span>
              </div>
              <div class="statute-text" style="font-size:15.5px;">
                <span class="art-num">第十六条</span><span class="hl-dim">【仅第1款】</span>使用改编、翻译、注释、整理、汇编已有作品而产生的作品进行出版、演出和制作录音录像制品，应当取得该作品的著作权人和原作品的著作权人许可，并支付报酬。
              </div>
              <div class="ghost-box">
                <span class="ghost-x">×</span>
                <span>第二款 (k2) 不存在！现行第16条已变为“演绎作品许可”，原职务作品条款已顺移至第18条。</span>
              </div>
            </div>
            <div class="callout" style="margin-top:10px;">
              <b>En:</b> 2020 Copyright Law Art. 16 has only 1 paragraph (derivative works); "works made for hire" shifted to Art. 18, leaving 13 downstream citations broken.
            </div>
          </div>
        </div>
        <div class="code-footer">
          <div><span class="kw">theorem</span> provedFaults_ok : act_copyright_law.checkSubMissing (16, 0) 15 "k2" = <span class="ok">true</span> := <span class="kw">by decide</span></div>
          <div class="url">✓ Lean 4.36.0 · 0 sorry · github.com/ctf714/lean-china-law</div>
        </div>
        """,
    ),
    (
        "card_03_repealed_statutes.png",
        """
        <div class="topbar">
          <div class="brand"><span class="brand-dot"></span>lean-china-law · Formal Statutory Audit (3 / 4)</div>
          <div class="tag-row">
            <span class="pill pill-red">100 PROVED refToInactive FAULTS</span>
            <span class="pill pill-dark">PROVED BY LEAN 4 KERNEL</span>
          </div>
        </div>
        <div class="header">
          <div class="headline">In-Force National Laws Still Citing <span class="em">Officially Repealed Statutes</span> (Zombie Citations)</div>
          <div class="subhead">废止旧法残留实证：全量中央法典中共内核证明 100 处现行法律/行政法规仍在实质性援引已废止法律（部分废止已逾4–5年）</div>
        </div>
        <div class="stage stage-2row">
          <div class="doc-card">
            <div class="doc-meta" style="margin-bottom:7px;padding-bottom:6px;">
              <div class="doc-title">案例 A · 《中华人民共和国中医药法》第十五条（现行法律 · CN-REF-0001）</div>
              <span class="doc-badge badge-dead">目标已于 2022-03-01 废止</span>
            </div>
            <div class="statute-text" style="font-size:15.5px;line-height:1.7;">
              <span class="art-num">第十五条</span>从事中医医疗活动的人员应当依照<span class="hl-red">《中华人民共和国执业医师法》</span>的规定，通过中医医师资格考试取得中医医师资格，并进行执业注册。中医医师资格考试的内容应当体现中医药特点。
            </div>
            <div class="callout" style="margin-top:8px;padding:7px 12px;">
              <b>▲ 失效说明：</b>《执业医师法》已由《中华人民共和国医师法》第67条于 <b>2022年3月1日</b> 正式废止；同期《中医药法》第60条、《乡村医生从业管理条例》及军队配套办法共 <b>14 处</b> 仍指向该废止法律。
            </div>
          </div>

          <div class="doc-card">
            <div class="doc-meta" style="margin-bottom:7px;padding-bottom:6px;">
              <div class="doc-title">案例 B · 《中华人民共和国保险法》第四十二条（现行法律 · CN-REF-0003）</div>
              <span class="doc-badge badge-dead">目标已于 2021-01-01 废止</span>
            </div>
            <div class="statute-text" style="font-size:15.5px;line-height:1.7;">
              <span class="art-num">第四十二条</span>被保险人死亡后，有下列情形之一的，保险金作为被保险人的遗产，由保险人依照<span class="hl-red">《中华人民共和国继承法》</span>的规定履行给付保险金的义务：（一）没有指定受益人……
            </div>
            <div class="callout" style="margin-top:8px;padding:7px 12px;">
              <b>▲ 失效说明：</b>《继承法》已随《民法典》第1260条于 <b>2021年1月1日</b> 废止；同理现行《母婴保健法》仍引废止《婚姻法》、《油气管道保护法》仍引废止《侵权责任法》、《森林法》仍引2026年废止《土壤污染防治法》。
            </div>
          </div>
        </div>
        <div class="code-footer">
          <div><span class="kw">theorem</span> provedFaults_ok : stub_physicians.checkInactive &amp;&amp; stub_succession.checkInactive = <span class="ok">true</span> := <span class="kw">by decide</span></div>
          <div class="url">✓ Lean 4.36.0 · 0 sorry · github.com/ctf714/lean-china-law</div>
        </div>
        """,
    ),
    (
        "card_04_labor_cliff.png",
        """
        <div class="topbar">
          <div class="brand"><span class="brand-dot"></span>lean-china-law · Formal Statutory Audit (4 / 4)</div>
          <div class="tag-row">
            <span class="pill pill-red">CN-LOG-0001 · Exact-Integer Logic Cliff</span>
            <span class="pill pill-dark">PROVED BY LEAN 4 KERNEL</span>
          </div>
        </div>
        <div class="header">
          <div class="headline">The <span class="em">¥0.01 → -¥90,000 (-20%)</span> Statutory Severance Cliff in China's Labor Contract Law</div>
          <div class="subhead">精确整数逻辑断崖证明（零浮点误差）：工龄15年、月薪比社平3倍多出“1分钱”，法定经济补偿骤降9万元</div>
        </div>
        <div class="stage stage-2col">
          <div class="doc-card">
            <div>
              <div class="doc-meta">
                <div class="doc-title">《中华人民共和国劳动合同法》第四十七条</div>
                <span class="doc-badge badge-live">现行有效 · 法律</span>
              </div>
              <div class="statute-text" style="font-size:15px;line-height:1.72;">
                <span class="art-num">第四十七条</span><span class="hl-dim">【第1款】</span>经济补偿按劳动者在本单位工作的年限，每满一年支付一个月工资的标准向劳动者支付……<br/><br/>
                <span class="hl-dim">【第2款】</span>劳动者月工资<span class="hl-red">高于</span>用人单位所在直辖市、设区的市级人民政府公布的本地区上年度职工月平均工资<span class="hl-red">三倍的</span>，向其支付经济补偿的标准按职工月平均工资三倍的数额支付，向其支付经济补偿的年限<span class="hl-red">最高不超过十二年</span>。
              </div>
            </div>
            <div class="callout">
              <b>▲ 逻辑非单调性缺陷：</b>12年工龄封顶仅在“月工资<b>严格高于</b>社平3倍”时同时触发，导致临界点处出现严重反直觉的负向断崖（多赚1分钱，少赔3个月工资）。
            </div>
          </div>

          <div class="doc-card broken-target cliff-box">
            <div class="doc-meta" style="margin-bottom:0;">
              <div class="doc-title">Lean 4 内核构造的反例见证 (15年工龄 · 社平 ¥10,000)</div>
              <span class="doc-badge badge-dead">Exact Int (分)</span>
            </div>

            <div class="bar-row">
              <div class="bar-label">
                <span>员工 A · 月薪 = ¥30,000.00（恰好 3 倍，适用第1款）</span>
                <span style="color:#059669;">15 年 × ¥30,000</span>
              </div>
              <div class="bar-track">
                <div class="bar-fill" style="width:100%;background:linear-gradient(90deg,#10B981,#059669);">
                  法定补偿 = ¥450,000.00
                </div>
              </div>
            </div>

            <div class="bar-row">
              <div class="bar-label">
                <span>员工 B · 月薪 = ¥30,000.01（<span style="color:#DC2626;">仅高 ¥0.01！</span>触发第2款）</span>
                <span style="color:#DC2626;">封顶 12 年 × ¥30,000</span>
              </div>
              <div class="bar-track">
                <div class="bar-fill" style="width:80%;background:linear-gradient(90deg,#EF4444,#DC2626);">
                  法定补偿 = ¥360,000.00
                </div>
              </div>
            </div>

            <div class="delta-banner">
              <div>
                <div style="font-size:12px;font-weight:700;opacity:0.95;">月薪多 ¥0.01 导致的法定补偿净损失</div>
                <div style="font-size:11.5px;opacity:0.88;">Cliff Drop (+¥0.01 wage → -3 mo. pay)</div>
              </div>
              <div class="delta-big">-¥90,000 (-20%)</div>
            </div>
          </div>
        </div>
        <div class="code-footer">
          <div><span class="kw">theorem</span> high_earner_cliff_exists : ∃ a lo hi m, lo &lt; hi ∧ severance hi &lt; severance lo := <span class="ok">⟨..., by decide⟩</span></div>
          <div class="url">✓ Lean 4.36.0 · 0 sorry · github.com/ctf714/lean-china-law</div>
        </div>
        """,
    ),
]


def render_card(filename: str, body_html: str) -> Path:
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<style>{BASE_CSS}</style>
</head>
<body>
<div class="page">{body_html}</div>
</body>
</html>
"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_png = OUT_DIR / filename
    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html)
        html_path = Path(tf.name)
    try:
        cmd = [
            str(CHROME_EXE),
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=2",
            "--window-size=1200,675",
            f"--screenshot={out_png}",
            html_path.as_uri(),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
    finally:
        html_path.unlink(missing_ok=True)
    print(f"[card] Rendered {out_png.relative_to(REPO_ROOT)} ({out_png.stat().st_size / 1024:.1f} KB)")
    return out_png


def main() -> None:
    for fname, body in CARDS:
        render_card(fname, body)


if __name__ == "__main__":
    main()
