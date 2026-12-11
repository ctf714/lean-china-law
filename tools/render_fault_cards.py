#!/usr/bin/env python3
"""
Render 4 minimalist 3:4 portrait PNG cards (1800x2400 @ 2x DPR) featuring:
- Zero outer chrome/headers/footers
- Clean two-column layout separated by a single vertical hairline
- Surrounding & non-focal statutory text dimmed in gray
- Focal offending statutory phrases highlighted in crimson with wavy underline
  and concise inline error annotations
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
    width: 900px; height: 1200px; overflow: hidden;
    background: #FCFBF8;
    color: #111827;
    font-family: "PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif;
  }
  .canvas {
    width: 900px; height: 1200px;
    padding: 56px 44px 52px 44px;
    display: grid;
    grid-template-columns: 1fr 1px 1fr;
    column-gap: 32px;
    background: #FCFBF8;
  }
  .divider {
    width: 1px;
    height: 100%;
    background: #D4D0C8;
  }
  .col {
    display: flex;
    flex-direction: column;
    min-width: 0;
    height: 100%;
    overflow: hidden;
  }
  .col-head {
    padding-bottom: 18px;
    margin-bottom: 28px;
    border-bottom: 1.5px solid #1F2937;
    min-height: 86px;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
  }
  .col-head.red-head {
    border-bottom-color: #DC2626;
  }
  .law-name {
    font-size: 21.5px;
    font-weight: 800;
    color: #111827;
    line-height: 1.35;
    letter-spacing: -0.2px;
  }
  .law-sub {
    margin-top: 6px;
    font-size: 13.5px;
    font-weight: 600;
    color: #6B7280;
    letter-spacing: 0.3px;
  }
  .law-sub.red {
    color: #DC2626;
  }

  .body-flow {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 8px 0 12px 0;
    gap: 24px;
  }

  .excerpt {
    font-family: "SimSun", "Songti SC", "Noto Serif SC", Georgia, serif;
    font-size: 19px;
    line-height: 1.92;
    text-align: justify;
    color: #1F2937;
  }
  .excerpt.dim {
    color: #B4B8C0;
    font-size: 17px;
    line-height: 1.82;
  }
  .excerpt.dim .art {
    color: #A1A6B0;
    font-weight: 700;
    margin-right: 6px;
  }
  .excerpt.fade-top {
    -webkit-mask-image: linear-gradient(180deg, rgba(0,0,0,0.22) 0%, rgba(0,0,0,1) 80%);
    mask-image: linear-gradient(180deg, rgba(0,0,0,0.22) 0%, rgba(0,0,0,1) 80%);
  }
  .excerpt.fade-bot {
    -webkit-mask-image: linear-gradient(180deg, rgba(0,0,0,1) 20%, rgba(0,0,0,0.18) 100%);
    mask-image: linear-gradient(180deg, rgba(0,0,0,1) 20%, rgba(0,0,0,0.18) 100%);
  }

  .focus-block {
    padding: 4px 0;
  }
  .art-main {
    font-weight: 800;
    color: #111827;
    margin-right: 6px;
  }
  .gray {
    color: #8C929D;
  }
  .ink {
    color: #111827;
    font-weight: 600;
  }
  .para-tag {
    font-family: "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: #6B7280;
    margin-right: 4px;
  }

  .hl-red {
    background: rgba(220, 38, 38, 0.13);
    color: #C81E1E;
    font-weight: 700;
    padding: 1px 4px;
    border-radius: 3px;
    text-decoration: underline wavy #DC2626;
    text-underline-offset: 4px;
    text-decoration-thickness: 1.8px;
  }

  .note-red {
    margin-top: 14px;
    padding: 11px 14px;
    border-left: 3.5px solid #DC2626;
    background: rgba(254, 226, 226, 0.55);
    font-family: "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 14.5px;
    line-height: 1.6;
    color: #991B1B;
  }
  .note-red b {
    color: #B91C1C;
    font-weight: 800;
  }

  .missing-box {
    margin-top: 16px;
    border: 2px dashed #DC2626;
    background: rgba(254, 226, 226, 0.45);
    border-radius: 6px;
    padding: 14px 16px;
    font-family: "PingFang SC", "Microsoft YaHei", sans-serif;
  }
  .missing-title {
    font-size: 16.5px;
    font-weight: 800;
    color: #B91C1C;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .missing-desc {
    margin-top: 6px;
    font-size: 14px;
    line-height: 1.6;
    color: #7F1D1D;
  }

  .stamp {
    display: inline-block;
    border: 2px solid #DC2626;
    color: #DC2626;
    font-weight: 800;
    font-size: 14px;
    letter-spacing: 1px;
    padding: 4px 10px;
    border-radius: 4px;
    margin-bottom: 14px;
  }

  /* Card 4 clean counterexample column */
  .cliff-wrap {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 36px;
  }
  .cliff-ctx {
    font-size: 15px;
    color: #6B7280;
    line-height: 1.65;
  }
  .cliff-ctx b {
    color: #111827;
  }
  .case-item {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .case-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
  }
  .case-name {
    font-size: 18px;
    font-weight: 800;
    color: #111827;
  }
  .case-wage {
    font-family: Consolas, "JetBrains Mono", monospace;
    font-size: 17px;
    font-weight: 700;
    color: #374151;
  }
  .case-wage.red {
    color: #DC2626;
  }
  .case-rule {
    font-size: 14.5px;
    color: #6B7280;
    line-height: 1.55;
  }
  .bar-bg {
    width: 100%;
    height: 52px;
    background: #EFECE6;
    border-radius: 6px;
    overflow: hidden;
  }
  .bar-val {
    height: 100%;
    display: flex;
    align-items: center;
    padding-left: 16px;
    font-family: Consolas, "JetBrains Mono", monospace;
    font-size: 18.5px;
    font-weight: 800;
    color: #FFFFFF;
  }
  .bar-ok {
    background: #374151;
    width: 100%;
  }
  .bar-drop {
    background: #DC2626;
    width: 80%;
  }
  .cliff-result {
    margin-top: 8px;
    padding: 24px 20px;
    border-left: 4px solid #DC2626;
    background: rgba(254, 226, 226, 0.55);
  }
  .cliff-num {
    font-family: Consolas, "JetBrains Mono", monospace;
    font-size: 40px;
    font-weight: 800;
    color: #B91C1C;
    letter-spacing: -0.5px;
    line-height: 1.15;
  }
  .cliff-pct {
    font-size: 22px;
    font-weight: 800;
    color: #DC2626;
    margin-left: 6px;
  }
  .cliff-caption {
    margin-top: 10px;
    font-size: 14.5px;
    font-weight: 700;
    color: #7F1D1D;
    line-height: 1.55;
    white-space: nowrap;
  }
"""


CARDS = [
    (
        "card_01_company_law_drift.png",
        """
        <div class="col">
          <div class="col-head">
            <div class="law-name">《最高人民法院关于适用〈公司法〉若干问题的规定（四）》</div>
            <div class="law-sub">现行有效 · 司法解释</div>
          </div>
          <div class="body-flow">
            <div class="excerpt dim fade-top">
              <span class="art">第十五条</span>股东未提交载明具体分配方案的股东会或者股东大会决议，请求公司分配利润的，人民法院应当驳回其诉讼请求，但违反法律规定滥用股东权利导致公司不分配利润，给其他股东造成损失的除外。
            </div>

            <div class="focus-block">
              <div class="excerpt">
                <span class="art-main">第十六条</span><span class="gray">有限责任公司的自然人股东因继承发生变化时，其他股东主张依据</span><span class="hl-red">公司法第七十一条第三款</span><span class="gray">规定行使</span><span class="ink">优先购买权</span><span class="gray">的，人民法院不予支持，但公司章程另有规定或者全体股东另有约定的除外。</span>
              </div>
              <div class="note-red">
                <b>错误标注：</b>该款号对应 2018 旧《公司法》；2023 年新《公司法》全面重排条号后，此处引用已悬空失效。
              </div>
            </div>

            <div class="excerpt dim fade-bot">
              <span class="art">第十七条</span>有限责任公司的股东向股东以外的人转让股权，应就其股权转让事项以书面或者其他能够确认收悉的合理方式通知其他股东征求同意。其他股东半数以上不同意转让，不同意的股东不购买的，人民法院应当认定视为同意转让。
            </div>
          </div>
        </div>

        <div class="divider"></div>

        <div class="col">
          <div class="col-head red-head">
            <div class="law-name">《中华人民共和国公司法》</div>
            <div class="law-sub red">2023 年修订 · 现行第 71 条仅存 2 款</div>
          </div>
          <div class="body-flow">
            <div class="excerpt dim fade-top">
              <span class="art">第七十条</span>董事任期由公司章程规定，但每届任期不得超过三年。董事任期届满，连选可以连任。董事辞任的，应当以书面形式通知公司，公司收到通知之日辞任生效……
            </div>

            <div class="focus-block">
              <div class="excerpt">
                <span class="art-main">第七十一条</span><span class="para-tag">〔第1款〕</span><span class="ink">股东会可以决议解任董事</span><span class="gray">，决议作出之日解任生效。</span><br/><br/>
                <span class="para-tag">〔第2款〕</span><span class="gray">无正当理由，在任期届满前解任董事的，该董事可以要求公司予以赔偿。</span>
              </div>
              <div class="missing-box">
                <div class="missing-title">× 第三款不存在</div>
                <div class="missing-desc">现行第 71 条仅 2 款，且主题已变为<b>“解任董事”</b>；原“优先购买权”条款已顺移至<b>第 84 条</b>。</div>
              </div>
            </div>

            <div class="excerpt dim fade-bot">
              <span class="art">第七十二条</span>董事会会议由董事长召集和主持；董事长不能履行职务或者不履行职务的，由副董事长召集和主持；副董事长不能履行职务或者不履行职务的，由过半数的董事共同推举一名董事召集和主持。
            </div>
          </div>
        </div>
        """,
    ),
    (
        "card_02_copyright_drift.png",
        """
        <div class="col">
          <div class="col-head">
            <div class="law-name">《中华人民共和国著作权法实施条例》</div>
            <div class="law-sub">现行有效 · 行政法规</div>
          </div>
          <div class="body-flow">
            <div class="excerpt dim fade-top">
              <span class="art">第十条</span>著作权人许可他人将其作品摄制成电影作品和以类似摄制电影的方法创作的作品的，视为已同意对其作品进行必要的改动，但是这种改动不得歪曲篡改原作品。
            </div>

            <div class="focus-block">
              <div class="excerpt">
                <span class="art-main">第十一条</span><span class="gray">著作权法第十六条第一款关于职务作品的规定中的“工作任务”，是指公民在该法人或者该组织中应当履行的职责。</span><br/><br/>
                <span class="hl-red">著作权法第十六条第二款</span><span class="gray">关于</span><span class="ink">职务作品</span><span class="gray">的规定中的“物质技术条件”，是指该法人或者该组织为公民完成创作专门提供的资金、设备或者资料。</span>
              </div>
              <div class="note-red">
                <b>错误标注：</b>款号越界漂移。同条例第 11、22、30、31、32 条及关联行政法规共有 <b>13 处</b>停留在 2020 修法前旧条号。
              </div>
            </div>

            <div class="excerpt dim fade-bot">
              <span class="art">第十二条</span>职务作品完成两年内，经单位同意，作者许可第三人以与单位使用的相同方式使用作品所获报酬，由作者与单位按约定的比例分配。作品完成两年的期限，自作者向单位交付作品之日起计算。
            </div>
          </div>
        </div>

        <div class="divider"></div>

        <div class="col">
          <div class="col-head red-head">
            <div class="law-name">《中华人民共和国著作权法》</div>
            <div class="law-sub red">2020 年修正 · 现行第 16 条仅存 1 款</div>
          </div>
          <div class="body-flow">
            <div class="excerpt dim fade-top">
              <span class="art">第十五条</span>汇编若干作品、作品的片段或者不构成作品的数据或者其他材料，对其内容的选择或者编排体现独创性的作品，为汇编作品，其著作权由汇编人享有，但行使著作权时，不得侵犯原作品的著作权。
            </div>

            <div class="focus-block">
              <div class="excerpt">
                <span class="art-main">第十六条</span><span class="para-tag">〔仅第1款〕</span><span class="ink">使用改编、翻译、注释、整理、汇编已有作品而产生的作品</span><span class="gray">进行出版、演出和制作录音录像制品，应当取得该作品的著作权人和原作品的著作权人许可，并支付报酬。</span>
              </div>
              <div class="missing-box">
                <div class="missing-title">× 第二款不存在</div>
                <div class="missing-desc">现行第 16 条仅 1 款，且主题已变为<b>“演绎作品许可”</b>；原“职务作品”条款已顺移至<b>第 18 条</b>。</div>
              </div>
            </div>

            <div class="excerpt dim fade-bot">
              <span class="art">第十七条</span>视听作品中的电影作品、电视剧作品的著作权由制作者享有，但编剧、导演、摄影、作词、作曲等作者享有署名权，并有权按照与制作者签订的合同获得报酬。
            </div>
          </div>
        </div>
        """,
    ),
    (
        "card_03_repealed_statutes.png",
        """
        <div class="col">
          <div class="col-head">
            <div class="law-name">《中华人民共和国中医药法》</div>
            <div class="law-sub">现行有效 · 全国人大常委会法律</div>
          </div>
          <div class="body-flow">
            <div class="excerpt dim fade-top">
              <span class="art">第十四条</span>举办中医医疗机构应当按照国家有关医疗机构管理的规定办理审批手续，并遵守医疗机构管理的有关规定。举办中医诊所的，将诊所的名称、地址、诊疗范围、人员配备情况等报所在地县级人民政府中医药主管部门备案后即可开展执业活动……
            </div>

            <div class="focus-block">
              <div class="excerpt">
                <span class="art-main">第十五条</span><span class="gray">从事中医医疗活动的人员应当依照</span><span class="hl-red">《中华人民共和国执业医师法》</span><span class="gray">的规定，通过中医医师资格考试取得中医医师资格，并进行执业注册。中医医师资格考试的内容应当体现中医药特点。</span><br/><br/>
                <span class="gray" style="font-size:15.5px;color:#B4B8C0;">以师承方式学习中医或者经多年实践，医术确有专长的人员，由至少两名中医医师推荐……</span>
              </div>
              <div class="note-red">
                <b>错误标注：</b>现行法律仍在实质援引已废止旧法。同期《中医药法》第 60 条、《乡村医生从业管理条例》等共 <b>14 处</b>未更新。
              </div>
            </div>

            <div class="excerpt dim fade-bot">
              <span class="art">第十六条</span>中医医疗机构配备医务人员应当以中医药专业技术人员为主，主要提供中医药服务；经考试取得医师资格的中医医师按照国家有关规定，经培训、考核合格后，可以在执业活动中采用与其专业相关的现代科学技术方法。
            </div>
          </div>
        </div>

        <div class="divider"></div>

        <div class="col">
          <div class="col-head red-head">
            <div class="law-name">《中华人民共和国医师法》</div>
            <div class="law-sub red">2022 年 3 月 1 日施行 · 废止旧法依据</div>
          </div>
          <div class="body-flow">
            <div class="excerpt dim fade-top">
              <span class="art">第六十六条</span>境外人员参加医师资格考试、申请注册、执业或者从事临床示教、临床研究、临床学术交流等活动的具体管理办法，由国务院卫生健康主管部门制定。
            </div>

            <div class="focus-block">
              <div class="stamp">目标法律已废止 · 2022.03.01</div>
              <div class="excerpt">
                <span class="art-main">第六十七条</span><span class="ink">本法自2022年3月1日起施行。</span><br/>
                <span style="font-size:17.5px;white-space:nowrap;"><span class="hl-red">《中华人民共和国执业医师法》同时废止</span><span class="ink">。</span></span>
              </div>
              <div class="missing-box">
                <div class="missing-title">× 援引失效法律（全库共 100 处）</div>
                <div class="missing-desc">同类残留还包括：现行《保险法》第 42 条仍引已废止<b>《继承法》</b>、现行《母婴保健法》仍引已废止<b>《婚姻法》</b>、现行《森林法》仍引 2026 年废止<b>《土壤污染防治法》</b>。</div>
              </div>
            </div>

            <div class="excerpt dim fade-bot" style="font-size:15px;">
              （《中华人民共和国医师法》附则完）
            </div>
          </div>
        </div>
        """,
    ),
    (
        "card_04_labor_cliff.png",
        """
        <div class="col">
          <div class="col-head">
            <div class="law-name">《中华人民共和国劳动合同法》</div>
            <div class="law-sub">现行有效 · 全国人大常委会法律</div>
          </div>
          <div class="body-flow">
            <div class="excerpt dim fade-top">
              <span class="art">第四十六条</span>有下列情形之一的，用人单位应当向劳动者支付经济补偿：（一）劳动者依照本法第三十八条规定解除劳动合同的；（二）用人单位依照本法第三十六条规定向劳动者提出解除劳动合同并与劳动者协商一致解除劳动合同的……
            </div>

            <div class="focus-block">
              <div class="excerpt">
                <span class="art-main">第四十七条</span><span class="gray">经济补偿按劳动者在本单位工作的年限，每满一年支付一个月工资的标准向劳动者支付。六个月以上不满一年的，按一年计算；不满六个月的，向劳动者支付半个月工资的经济补偿。</span><br/><br/>
                <span class="gray">劳动者月工资</span><span class="hl-red">高于</span><span class="gray">用人单位所在直辖市、设区的市级人民政府公布的本地区上年度职工月平均工资</span><span class="hl-red">三倍的</span><span class="gray">，向其支付经济补偿的标准按职工月平均工资三倍的数额支付，向其支付经济补偿的年限</span><span class="hl-red">最高不超过十二年</span><span class="gray">。</span>
              </div>
              <div class="note-red">
                <b>逻辑漏洞：</b>“12 年年限封顶”仅在月薪<b>严格高于</b>社平 3 倍时触发，导致临界点处出现严重负向断崖。
              </div>
            </div>

            <div class="excerpt dim fade-bot">
              本条所称月工资是指劳动者在劳动合同解除或者终止前十二个月的平均工资。
            </div>
          </div>
        </div>

        <div class="divider"></div>

        <div class="col">
          <div class="col-head red-head">
            <div class="law-name">精确数值反例</div>
            <div class="law-sub red">工龄 15 年 · 当地社平月薪 ¥10,000（3 倍 = ¥30,000）</div>
          </div>
          <div class="body-flow">
            <div class="cliff-wrap">
              <div class="case-item">
                <div class="case-head">
                  <span class="case-name">员工 A</span>
                  <span class="case-wage">月薪 ¥30,000.00</span>
                </div>
                <div class="case-rule">恰好等于 3 倍 → 适用第 1 款，不触发 12 年封顶（15 年 × ¥30,000）</div>
                <div class="bar-bg">
                  <div class="bar-val bar-ok">法定补偿 ¥450,000.00</div>
                </div>
              </div>

              <div class="case-item">
                <div class="case-head">
                  <span class="case-name">员工 B</span>
                  <span class="case-wage red">月薪 ¥30,000.01（+¥0.01）</span>
                </div>
                <div class="case-rule">严格高于 3 倍 → 触发第 2 款，工龄封顶 12 年（12 年 × ¥30,000）</div>
                <div class="bar-bg">
                  <div class="bar-val bar-drop">法定补偿 ¥360,000.00</div>
                </div>
              </div>

              <div class="cliff-result">
                <div class="cliff-num">-¥90,000<span class="cliff-pct">(-20%)</span></div>
                <div class="cliff-caption">月薪多赚 1 分钱，法定经济补偿骤降 3 个月工资</div>
              </div>
            </div>
          </div>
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
<div class="canvas">{body_html}</div>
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
            "--window-size=900,1200",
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
