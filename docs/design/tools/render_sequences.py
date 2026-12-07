#!/usr/bin/env python3
"""설계 시퀀스 보기(BCM 안쪽 흐름) — docs/design/sequences.html을 만든다. 정본은 SOURCES의 설계 문서이고, 그림은 그 안의 mermaid 그대로다.
화면 틀(글꼴·색·테마·목차)과 작은 마크다운 변환은 API 흐름 페이지 생성기(docs/api/tools/render_api_html.py)의 것을 쓴다.
실행: python3 docs/design/tools/render_sequences.py"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True  # 저장소에 __pycache__를 남기지 않게
sys.path.insert(0, str(ROOT / "docs/api/tools"))
from render_api_html import EXTRA_CSS, FLOW_CSS, FRAME, TOC_HOME, TOC_THEME, blocks, esc, frame, inline  # noqa: E402

# 읽을 설계 문서 — 기능이 더해지면 여기에 더한다. 시퀀스 절(1~4절)만 싣고 5절(표 설계)은 tables.html이 맡는다
SOURCES = ["docs/design/sequences/account.md"]
LAST_SECTION = 4
OUT = ROOT / "docs/design/sequences.html"
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@12.4.1/dist/mermaid.min.js"  # 고정 버전(2026-12-04 npm 최신 안정판)

H2 = re.compile(r"^## (\d+)\. (.+)$")
H3 = re.compile(r"^### (\d+\.\d+) (.+)$")
LINK = re.compile(r"\]\(([^)\s#]+)(#[^)\s]*)?\)")


def relink(text, src):
    """문서 안 상대 링크를 이 페이지(docs/design/) 기준으로 바꾼다."""
    base = (ROOT / src).parent

    def one(m):
        href, frag = m.group(1), m.group(2) or ""
        if re.match(r"^[a-z]+://", href):
            return m.group(0)
        return "](" + os.path.relpath(base / href, OUT.parent).replace(os.sep, "/") + frag + ")"

    return LINK.sub(one, text)


H4 = re.compile(r"^#### (.+)$", re.M)


def subs(text):
    """절 안 작은 제목(####) — 목차와 링크 id(seq-<절>-<차례>)용."""
    return H4.findall(text)


def body_html(text, sid=""):
    """절 본문 → HTML. ```mermaid는 그림 상자, ####는 작은 제목(id seq-<절>-<차례>), 나머지는 작은 마크다운."""
    out, k = [], 0
    for i, part in enumerate(re.split(r"```mermaid\n(.*?)```", text, flags=re.S)):
        if i % 2:
            out.append('<div class="sq-box"><pre class="mermaid" data-src="' + esc(part) + '">' + esc(part) + "</pre></div>")
            continue
        for j, piece in enumerate(H4.split(part)):
            if j % 2:
                k += 1
                out.append('<h4 class="sub" id="' + sid + "-" + str(k) + '">' + inline(piece) + "</h4>")
            else:
                out.extend(h for _, h in blocks(piece))
    return "\n".join(out)


def sections(src):
    """(절 번호, 제목, 깊이, 본문) — 1~LAST_SECTION절의 ##·### 절. 머리말은 번호 None."""
    lines = (ROOT / src).read_text(encoding="utf-8").split("\n")
    title = lines[0].lstrip("# ").strip()
    out = [[None, title, 0, []]]
    for ln in lines[1:]:
        m2, m3 = H2.match(ln), H3.match(ln)
        if m2 and int(m2.group(1)) > LAST_SECTION:
            break
        if m2 or m3:
            m = m2 or m3
            out.append([m.group(1), m.group(2), 2 if m2 else 3, []])
        else:
            out[-1][3].append(ln)
    return [(n, t, d, relink("\n".join(b), src)) for n, t, d, b in out]


def short(title):
    """목차 이름 — ' — ' 앞, 괄호 보충·코드 표시 없이."""
    return re.sub(r"\s*\(.*$", "", title.split(" — ")[0]).replace("`", "")


def ids():
    """이 페이지에 있는 절 번호 — tables.html이 덩어리 절 번호를 여기로 잇는다."""
    return {n for src in SOURCES for n, _, _, _ in sections(src) if n}


PAGE_CSS = """<style>
/* 설계 시퀀스(mermaid) — 넓은 그림은 상자 안에서 가로로 민다 */
.sq-box pre.mermaid { margin: 0; background: none; border: 0; padding: 0; color: var(--ink); font-size: 12px; white-space: pre; }
.sq-box pre.mermaid svg { display: block; max-width: none; height: auto; }
main h2 { margin-top: 36px; } main h3 { margin-top: 28px; }
main section[id], main h4.sub { scroll-margin-top: 12px; }
main h4.sub { margin: 24px 0 8px; font-size: 15px; }
nav.toc li.sub a { font-size: 12.5px; padding-left: 14px; color: var(--muted); }
.src { font-size: 13px; color: var(--muted); }
</style>"""

MERMAID_SCRIPT = """<script src="%s"></script>
<script>
(function () {
  // 그림은 테마(라이트·다크)에 맞춰 그리고, 테마를 바꾸면 다시 그린다. 다 그린 뒤 주소의 #절로 다시 맞춘다
  var boxes = Array.prototype.slice.call(document.querySelectorAll('pre.mermaid'));
  function dark() {
    var t = document.documentElement.getAttribute('data-theme');
    return t ? t === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  }
  var cur = null, n = 0, first = true;
  function draw() {
    var d = dark();
    if (cur === d) return;
    cur = d;
    mermaid.initialize({ startOnLoad: false, theme: d ? 'dark' : 'default', securityLevel: 'strict',
      fontFamily: getComputedStyle(document.body).fontFamily, sequence: { useMaxWidth: false }, er: { useMaxWidth: false } });
    Promise.all(boxes.map(function (b) {
      return mermaid.render('sq' + (++n), b.getAttribute('data-src')).then(function (r) { b.innerHTML = r.svg; },
        function (e) { b.textContent = '그림을 그리지 못했다: ' + e; });
    })).then(function () {
      // 그림이 그려지며 높이가 바뀌므로 처음 한 번만 #절로 다시 맞춘다(부드러운 스크롤은 중간에 끊겨 바로 옮김)
      if (!first) return;
      first = false;
      var t = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
      if (!t) return;
      t.scrollIntoView({ behavior: 'instant', block: 'start' });
      if (document.fonts) document.fonts.ready.then(function () { t.scrollIntoView({ behavior: 'instant', block: 'start' }); });
    });
  }
  draw();
  new MutationObserver(draw).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', draw);
})();
</script>""" % MERMAID


def render():
    head_script, fonts, style, theme_script, tooltip_script = frame(FRAME.read_text(encoding="utf-8"))
    toc, body = [], []
    for src in SOURCES:
        secs = sections(src)
        intro = secs[0]
        body.append('<h1>' + esc(intro[1]) + '</h1>\n<p class="src">정본은 <a href="' + os.path.relpath(ROOT / src, OUT.parent)
                    + '">' + esc(src.split("/")[-1]) + "</a>이고, 이 화면은 그것으로 만든 생성본입니다.</p>\n" + body_html(intro[3]))
        group = None
        for n, title, depth, text in secs[1:]:
            sid = "seq-" + n
            tag = "h2" if depth == 2 else "h3"
            body.append('<section id="' + sid + '"><' + tag + ">" + esc(n) + (". " if depth == 2 else " ") + inline(title)
                        + "</" + tag + ">\n" + body_html(text, sid) + "</section>")
            sub = "".join('<li class="sub"><a href="#' + sid + "-" + str(k) + '"><span>' + esc(t) + "</span></a></li>"
                          for k, t in enumerate(subs(text), 1))
            link = ('<li><a href="#' + sid + '"><span>' + esc(n) + " " + esc(short(title)) + "</span></a>"
                    + ("<ol>" + sub + "</ol>" if sub else "") + "</li>")
            if depth == 2:
                group = ['<li class="grp"><a class="grp-title" href="#' + sid + '">' + esc(n) + ". " + esc(short(title)) + "</a><ol>", []]
                toc.append(group)
            else:
                group[1].append(link)
    toc_html = "".join(g[0] + "".join(g[1]) + "</ol></li>" for g in toc)
    return (
        "<!doctype html>\n<html lang=\"ko\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        "<!-- 생성본 — 손으로 고치지 않는다. " + ", ".join(SOURCES) + "을 고친 뒤 docs/design/tools/render_sequences.py로 다시 만든다. -->\n"
        "<title>BCM 설계 시퀀스</title>\n" + head_script + "\n" + fonts + "\n" + style + "\n" + EXTRA_CSS + "\n" + FLOW_CSS + "\n" + PAGE_CSS
        + "\n</head>\n<body class=\"flows\">\n"
        '<div class="wrap">\n<nav class="toc" aria-label="목차">\n' + TOC_HOME + "\n"
        '<div class="brand">BCM · 설계 시퀀스</div>\n' + TOC_THEME + "\n<ol>" + toc_html + "</ol>\n</nav>\n\n<main>\n"
        + "\n\n".join(body)
        + "\n</main>\n</div>\n<script>\n" + theme_script + "\n</script>\n" + tooltip_script + "\n" + MERMAID_SCRIPT + "\n</body>\n</html>\n"
    )


if __name__ == "__main__":
    page = render()
    OUT.write_text(page, encoding="utf-8")
    print(OUT.relative_to(ROOT), len(page.encode("utf-8")), "bytes,", len(ids()), "절")
