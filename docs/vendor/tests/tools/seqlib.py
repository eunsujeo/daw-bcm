import os, html, sys, unicodedata

GAP = 130
BOX_W = 110
TOP = 24  # 띠 이름 자리
OFFCHAIN = {"앱", "시험 코드", "Dfns", "Fireblocks", "바깥 relayer", "번들러", "Co-Signer", "콜백 서버", "BCM", "사람 승인자", "승인 프로그램"}


def tw(s, size=12):
    w = 0
    for ch in s:
        if unicodedata.east_asian_width(ch) in "WF":
            w += size * 1.0
        elif ch in "·×—":
            w += size * 0.9
        else:
            w += size * 0.58
    return w


def esc(s):
    return html.escape(s, quote=False)


def seq(actors, steps, label):
    n = len(actors)
    W = n * GAP + 10
    xs = {a: 70 + i * GAP for i, a in enumerate(actors)}
    out = []
    off = [a for a in actors if a in OFFCHAIN]
    if actors[: len(off)] != off:
        sys.exit(f"offchain actors must come first: {actors}")
    y = 42 + TOP
    body = []
    for st in steps:
        kind = st[0]
        if kind in ("msg", "back", "fail"):
            _, a, b, text = st
            y += 40
            x1, x2 = xs[a], xs[b]
            right = x2 > x1
            tip = x2
            end = x2 - 6 if right else x2 + 6
            poly = f"{x2},{y} {x2-10},{y-5} {x2-10},{y+5}" if right else f"{x2},{y} {x2+10},{y-5} {x2+10},{y+5}"
            tx = min(x1, x2) + 6
            w = tw(text)
            if tx + w > W - 6:
                tx = W - 6 - w
            if tw(text) > W:
                sys.exit(f"too long: {text}")
            cls = "msg" if kind == "msg" else f"msg {kind}"
            body.append(
                f'<g class="{cls}"><line x1="{x1}" y1="{y}" x2="{end}" y2="{y}"/>'
                f'<polygon points="{poly}"/><text x="{tx:.0f}" y="{y-8}">{esc(text)}</text></g>'
            )
        elif kind == "sig":
            _, a, lines = st
            right = xs[a] + 55
            width = max(tw(ln) for ln in lines) + 24
            left = right - width
            if left < 8:
                sys.exit(f"sig too long: {lines}")
            h = 14 + 20 * len(lines)
            y += 18
            t = "".join(
                f'<text x="{left+12:.0f}" y="{y+22+20*i}">{esc(ln)}</text>' for i, ln in enumerate(lines)
            )
            body.append(f'<g class="note"><rect x="{left:.0f}" y="{y}" width="{width:.0f}" height="{h}" rx="6"/>{t}</g>')
            y += h - 12
        elif kind == "note":
            _, a, b, lines = st
            xa, xb = xs[a], xs[b]
            left = min(xa, xb) - 55
            right = max(xa, xb) + 55
            h = 14 + 20 * len(lines)
            y += 18
            for ln in lines:
                if tw(ln) > right - left - 20:
                    sys.exit(f"note too long: {ln} ({tw(ln):.0f} > {right-left-20})")
            t = "".join(
                f'<text x="{left+12}" y="{y+22+20*i}">{esc(ln)}</text>' for i, ln in enumerate(lines)
            )
            body.append(f'<g class="note"><rect x="{left}" y="{y}" width="{right-left}" height="{h}" rx="6"/>{t}</g>')
            y += h - 12
    H = y + 30
    k = len(off)
    bands = []
    if k:
        bands.append(("오프체인", 4, (xs[actors[k - 1]] + GAP / 2 - 4) if k < n else W - 4))
    if k < n:
        bands.append(("온체인", (xs[actors[k]] - GAP / 2 + 4) if k else 4, W - 4))
    for name, x0, x1 in bands:
        out.append(
            f'<g class="band"><rect x="{x0:.0f}" y="4" width="{x1-x0:.0f}" height="{H-8}"/>'
            f'<text x="{x0+8:.0f}" y="21">{name}</text></g>'
        )
    for a in actors:
        if tw(a, 13) > BOX_W - 8:
            sys.exit(f"actor too long: {a}")
        x = xs[a]
        out.append(
            f'<g class="actor"><rect x="{x-55}" y="{10+TOP}" width="{BOX_W}" height="32" rx="6"/>'
            f'<text x="{x}" y="{31+TOP}">{esc(a)}</text></g>'
        )
    for a in actors:
        out.append(f'<line class="life" x1="{xs[a]}" y1="{42+TOP}" x2="{xs[a]}" y2="{H-10}"/>')
    out += body
    inner = "\n          ".join(out)
    return (
        f'      <div class="seq">\n'
        f'        <svg viewBox="0 0 {W} {H}" style="--w:{W}px" role="img" aria-label="{esc(label)}">\n'
        f"          {inner}\n"
        f"        </svg>\n      </div>"
    )


def section(id_, title, meta, actors, steps, label, results):
    lis = "\n".join(f"        <li>{r}</li>" for r in results)
    return f"""    <section id="{id_}">
      <h2>{esc(title)}</h2>
      <p class="meta">{meta}</p>
{seq(actors, steps, label)}
      <ul>
{lis}
      </ul>
    </section>"""


S = []


# 툴팁은 화면 기준으로 낱말 아래(모자라면 위)에 띄운다 — 표 가로 스크롤 상자에 잘리지 않고, 가로는 본문 칸 안
# (좁은 화면은 CSS가 아래 띠로 고정) — solana-ata·asset-chain 함께 씀
TIP_FIT_JS = """function tipFit(t) {
  var x = t.querySelector(".tip-text");
  x.style.cssText = "";
  if (getComputedStyle(x).position === "fixed") return;
  var vw = document.documentElement.clientWidth, vh = document.documentElement.clientHeight;
  var m = t.closest("main").getBoundingClientRect(), lo = Math.max(m.left, 0), hi = Math.min(m.right, vw);
  var a = t.getBoundingClientRect();
  x.style.cssText = "position: fixed; left: 0; top: 0; right: auto; bottom: auto; z-index: 60";
  var w = x.offsetWidth, h = x.offsetHeight;
  var left = Math.max(lo, Math.min(t.closest(".scroll") ? a.right - w : a.left, hi - w));
  var top = a.bottom + 4;
  if (top + h > vh && (a.top - 4 - h >= 0 || a.top > vh - a.bottom)) top = Math.max(0, a.top - 4 - h);
  x.style.left = Math.round(left) + "px";
  x.style.top = Math.round(top) + "px";
}
document.querySelectorAll(".tip").forEach(function (t) {
  t.addEventListener("mouseenter", function () { tipFit(t); });
  t.addEventListener("focus", function () { tipFit(t); });
});
function tipRefit() { document.querySelectorAll(".tip:hover, .tip:focus").forEach(tipFit); }
window.addEventListener("scroll", tipRefit, true);
window.addEventListener("resize", tipRefit);
"""


# 문서 하나 = 머리(nav·h1) + "설명" 묶음(explain 조각) + "시험" 묶음, 왼쪽 사이드바에 두 묶음 절 목록.
# 설명 조각 explain-<문서>.html(lead 한 줄 + section들)이 원본이고, 같은 폴더에 둔다.

DOCS = [("asset-chain.html", "자산 × 체인"), ("aa.html", "AA 기초"), ("eip7702.html", "EIP-7702"), ("erc4337.html", "ERC-4337"),
        ("erc3009.html", "ERC-3009"), ("erc2612.html", "ERC-2612"), ("token-collection.html", "토큰 서명 방식"),
        ("tx-signing.html", "거래 서명"), ("eip712.html", "EIP-712"),
        ("solana-ata.html", "Solana ATA")]


def add_nav(page, current, explain=None, result=None, explain_html=None):
    import os
    import re

    def one(pat, text, what):
        m = list(re.finditer(pat, text, re.S))
        if len(m) != 1:
            sys.exit("자리 없음: " + what)
        return m[0]

    def toc(label, html, pid):
        secs = re.findall(r'<section id="([^"]+)">\s*<h2>(.*?)</h2>', html, re.S)
        items = "".join(f'\n      <li><a href="#{i}">{re.sub(r"<[^>]+>", "", t)}</a></li>' for i, t in secs)
        return (f'\n    <div class="side-group" data-part="{pid}">\n    <p>{label}</p>\n    <ul>{items}\n    </ul>\n    </div>'
                if secs else "")

    # 머리: h1·title에서 " 시험"을 떼고, h1 뒤 문단(시험 날짜·환경)은 "시험" 묶음 앞으로 옮긴다.
    h = one(r"(<h1>)(.*?)( 시험)?(</h1>)(.*?)(\n  </header>)", page, "h1")
    title = h.group(2)
    test_lead = h.group(5).strip()
    page = page[:h.start()] + f"<h1>{title}</h1>" + h.group(6) + page[h.end():]
    page = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", page, count=1)

    m = one(r"(  <main>\n)(.*?)(  </main>)", page, "main")
    tests = m.group(2)
    parts = []
    if explain or explain_html:
        frag = explain_html or open(os.path.join(os.path.dirname(os.path.abspath(__file__)), explain)).read()
        lead = one(r'^<p class="lead">(.*?)</p>\n', frag, "lead")
        parts.append(("설명", "part-explain", f"<p>{lead.group(1)}</p>", frag[lead.end():]))
    if result:
        # result = (결과 묶음 본문, 시험 자세히 머리): 머리 문단은 결과 묶음 위로, 순서는 결과 · 시험 자세히 · 설명
        body, detail_lead = result
        parts = [("결과", "part-result", test_lead, body), ("시험 자세히", "part-test", detail_lead, tests)] + parts
    elif tests.strip():
        parts.append(("시험", "part-test", test_lead, tests))
    main = ""
    for label, pid, lead_html, body in parts:
        lead_html = "\n      ".join(x.strip() for x in lead_html.split("\n"))
        lead_div = f'    <div class="part-lead">\n      {lead_html}\n    </div>\n' if lead_html.strip() not in ("", "<p></p>") else ""
        tab = f' role="tabpanel" aria-labelledby="tab-{pid}"' if len(parts) > 1 else ""
        main += f'  <div class="part" id="{pid}"{tab}>\n    <p class="part-title">{label}</p>\n{lead_div}{body}  </div>\n'
    page = page[:m.start()] + m.group(1) + main + m.group(3) + page[m.end():]

    ids = re.findall(r'\bid="([^"]+)"', page)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        sys.exit(f"id 겹침: {dup}")

    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui_assets.py")).read(), globals())
    links = "".join(
        f'\n      <a href="{f}"' + (' aria-current="page"' if f == current else "") + f">{n}</a>"
        for f, n in [("index.html", "목차")] + DOCS
    )
    tools = f'<div class="tools">\n    <a class="home" href="../../share/index.html">← DAW-BCM 문서</a>\n    <nav class="nav" aria-label="문서">{links}\n    </nav>\n    </div>\n    <div class="eyebrow">daw-bcm · 체인 기술 검토</div>'
    if 'class="seq"' in page:
        h1 = one(r"<h1>.*?</h1>", page, "h1").group(0)
        legend = ('\n    <div class="legend" aria-label="그림 읽는 법">'
                  '<span><i class="swatch"></i>왼쪽 띠 오프체인 · 오른쪽 띠 온체인</span>'
                  '<span><i class="line-swatch"></i>요청·제출</span>'
                  '<span><i class="line-swatch back"></i>응답·결과</span>'
                  '<span><i class="line-swatch fail"></i>실패</span></div>')
        page = page.replace(h1, h1 + legend, 1)
    if len(parts) > 1:
        # 탭: 스크립트가 켜질 때만 보이고(.has-tabs), 꺼지면 모든 묶음이 보인다. 첫 탭이 처음 열림
        h1 = one(r"<h1>.*?</h1>", page, "h1").group(0)
        btns = "".join(f'<button type="button" role="tab" id="tab-{pid}" aria-controls="{pid}" '
                       + ('aria-selected="true">' if i == 0 else 'aria-selected="false" tabindex="-1">') + f"{label}</button>"
                       for i, (label, pid, _, _) in enumerate(parts))
        tabs = f'\n    <div class="tabs" role="tablist" aria-label="{"·".join(p[0] for p in parts)}">{btns}</div>'
        page = page.replace(h1, h1 + tabs, 1)
    # 절 머리: h2(와 바로 뒤 p.meta)를 sec-head로 묶는다
    page = re.sub(r'(<section id="[^"]+">\n)(\s*)(<h2>.*?</h2>)(\n\s*<p class="meta">.*?</p>)?',
                  lambda m: m.group(1) + m.group(2) + '<div class="sec-head">' + m.group(3) + (m.group(4) or "") + "</div>",
                  page, flags=re.S)
    nav = "".join(toc(label, body, pid) for label, pid, _, body in parts)
    side = f'</header>\n  <nav class="side" aria-label="이 문서">{nav}\n  </nav>\n  <main>'
    for old, new in (('<p><a href="index.html">목차</a></p>', tools), ('</header>\n  <main>', side),
                     ('<html lang="ko">', '<html lang="ko" data-theme="light">'),
                     ('<link rel="stylesheet" href="style.css">', UI_HEAD + '\n<link rel="stylesheet" href="style.css">'),
                     ('</body>', UI_BODY + '\n</body>')):
        if page.count(old) != 1:
            sys.exit("자리 없음: " + old)
        page = page.replace(old, new)
    return page
