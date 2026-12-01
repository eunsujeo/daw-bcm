#!/usr/bin/env python3
# API 읽기용 화면 생성기 — docs/api/openapi.yaml(정본)을 읽어 docs/api/index.html(생성본)을 만든다.
# 화면은 예전 API 문서(설계 정리본의 API 절) 모양이다: 왼쪽 목차(공통 다음은 엔드포인트마다 메뉴 하나), 엔드포인트마다 한 페이지에 엔드포인트 → 설명 → 요청(예시·필드 표) → 응답(예시·필드 표) → 오류 표.
# 글은 명세의 description을 그대로 옮기고, 생성기가 문구를 지어 넣지 않는다.
# 글꼴·색·표 스타일과 테마·용어 툴팁 스크립트는 docs/api/tools/frame.html의 것을 그대로 가져다 쓴다.
# 읽기 전용(호출 기능 없음), 외부 스크립트 없이 file://로 열린다. 같은 입력이면 같은 바이트를 낸다.
# 생성본 머리(<meta name="openapi-sha256">)에 원본 명세의 SHA-256을 적는다 — 빌드 시험(OpenApiSpecTest)이 지금 명세의 해시와 비교한다.
# 싣는 기능은 기능 상태 정본 docs/api/feature-status.yaml이 정한다 — 완료 준비됨·완료인 기능의 태그만 싣고, 그 파일의 SHA-256도 적는다(사용자 결정 2026-10-22).
# 쓰는 법과 검증한 환경: docs/api/tools/README.md

import hashlib
import html
import json
import math
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
SPEC = ROOT / "docs/api/openapi.yaml"
FRAME = ROOT / "docs/api/tools/frame.html"
OUT = ROOT / "docs/api/index.html"
FLOWS = ROOT / "docs/api/flows.html"  # API 흐름 페이지(생성본) — 정본 docs/api/sequences.yaml
STATUS = ROOT / "docs/api/feature-status.yaml"
SEQS = ROOT / "docs/api/sequences.yaml"
SHARE_TPL = ROOT / "docs/api/tools/share.html"  # 공유 첫 화면 틀 — llms-full.txt 전문을 넣어 docs/share/index.html을 만든다
SHARE = ROOT / "docs/share/index.html"
APIMD = ROOT / "docs/api/api.md"  # API 문서의 마크다운판(생성본) — LLM·사람이 읽는 전체 계약
LLMS = ROOT / "docs/api/llms.txt"  # LLM용 안내(llms.txt 관례, 생성본) — 요약·연동 순서·API 목록·이벤트·링크
LLMS_FULL = ROOT / "docs/api/llms-full.txt"  # llms.txt + api.md 전문(생성본) — 다른 파일 없이 붙여 넣기용
ASYNC = ROOT / "docs/api/asyncapi.yaml"  # 이벤트 명세 — API 문서의 이벤트 페이지(이벤트 처리 확인 태그 바로 앞)

# 기능 상태 — 문서에 싣는 것은 완료 준비됨·완료(우리 쪽 정리·검수가 끝난 기능, 사용자 리뷰는 문서를 보고 한다)
SHOWN = ("완료 준비됨", "완료")
# --all이면 모든 기능, --show=a,b면 그 기능을 상태와 상관없이 싣는다 — 구현 전에 계약을 읽을 때
SHOW_ALL = "--all" in sys.argv[1:]
SHOW_IDS = {i for a in sys.argv[1:] if a.startswith("--show=") for i in a[len("--show="):].split(",") if i}
STATES = ("작업 중",) + SHOWN

METHODS = {"get", "post", "put", "patch", "delete"}


def esc(text):
    return html.escape(str(text), quote=True)


# ─── 아주 작은 마크다운(명세 description이 쓰는 것만) ─────────────────────────
# 문단, 굵게·코드·링크, 중첩 목록·번호 목록, 표, ``` 코드 블록, 굵게만 있는 줄(소제목 h4)

SAFE_HREF = re.compile(r"^(#|\./|\.\./|https?://|[A-Za-z0-9_][A-Za-z0-9_./-]*(#.*)?$)")
TERMS = {}  # 용어 → 풀이(명세 info.x-terms) — render가 채운다
_tips = [0]


def link(m):
    """링크는 문서 안·상대 경로·http(s)만 — 그 밖의 scheme(javascript: 등)은 글자만 남긴다."""
    text, href = m.group(1), m.group(2)
    if not SAFE_HREF.match(href) or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", href) and not href.startswith(("http://", "https://")):
        return text
    return '<a href="' + href + '">' + text + "</a>"


def tooltip(term, note):
    """정리본과 같은 용어 툴팁 — id는 나온 순서로 매겨 출력이 늘 같다."""
    _tips[0] += 1
    tid = "ttip-" + re.sub(r"[^a-z0-9]+", "-", term.lower()).strip("-") + "-" + str(_tips[0])
    return ('<span class="term" tabindex="0" aria-describedby="' + tid + '">' + esc(term) + '<span class="ttip" role="tooltip" id="'
            + tid + '">' + esc(note) + "</span></span>")


def inline(text):
    # 코드 조각을 먼저 자리표로 빼 두고 용어·굵게·링크를 처리한다 — 굵게 안의 코드도 그대로 둔다
    codes = []

    def keep(m):
        codes.append("<code>" + esc(m.group(1)) + "</code>")
        return "\x00" + str(len(codes) - 1) + "\x00"

    s = esc(re.sub(r"`([^`]*)`", keep, text))
    for term, note in TERMS.items():
        s = re.sub(re.escape(esc(term)), lambda m, t=term, n=note: tooltip(t, n), s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, s)
    return re.sub("\x00(\\d+)\x00", lambda m: codes[int(m.group(1))], s)


LIST_ITEM = re.compile(r"^( *)(-|\d+\.) (.*)$")
HEADING = re.compile(r"^\*\*([^*]+)\*\*$")
SUCCESS_ITEM = re.compile(r"^(2\d\d) (.*)$")


def blocks(text):
    """description을 (종류, html) 블록으로 — 종류는 heading·list·table·code·para."""
    lines = (text or "").rstrip("\n").split("\n")
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
        elif stripped.startswith("```"):
            body = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            out.append(("code", '<pre class="code"><code>' + esc("\n".join(body)) + "</code></pre>"))
        elif HEADING.match(stripped):
            out.append(("heading", "<h4>" + inline(HEADING.match(stripped).group(1)) + "</h4>"))
            i += 1
        elif stripped.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append(("table", table(rows)))
        elif LIST_ITEM.match(line):
            items = []
            while i < len(lines) and lines[i].strip() and (LIST_ITEM.match(lines[i]) or lines[i].startswith(" ")):
                items.append(lines[i])
                i += 1
            out.append(("list", listing(items)))
        else:
            para = []
            while (i < len(lines) and lines[i].strip() and not LIST_ITEM.match(lines[i])
                   and not lines[i].strip().startswith(("|", "```")) and not HEADING.match(lines[i].strip())):
                para.append(lines[i].strip())
                i += 1
            out.append(("para", "<p>" + "<br>".join(inline(p) for p in para) + "</p>"))
    return out


def table(rows):
    head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
    th = "".join("<th>" + inline(c) + "</th>" for c in head)
    trs = "".join("<tr>" + "".join("<td>" + cell(c) + "</td>" for c in r) + "</tr>" for r in body)
    return '<div class="tbl"><table><thead><tr>' + th + "</tr></thead><tbody>" + trs + "</tbody></table></div>"


def cell(text):
    return "<br>".join(inline(p) for p in text.split("<br>"))


def field_desc(text):
    # 여러 줄 설명(블록 스칼라)은 문단·목록으로 그린다
    if "\n" not in text.strip():
        return inline(text)
    return "".join(h for _, h in blocks(text))


def item_html(text):
    """목록 항목 — '201 새로 만들었습니다.'처럼 성공 상태로 시작하면 상태 표시를 붙인다."""
    m = SUCCESS_ITEM.match(text)
    if m:
        return '<span class="status s-ok">' + m.group(1) + "</span> " + inline(m.group(2))
    return inline(text)


def listing(block):
    """들여쓰기로 중첩된 목록. 목록 표시가 없는 들여쓴 줄은 앞 항목에 이어 붙인다."""
    items = []  # (깊이, 번호 목록인가, 글)
    for line in block:
        m = LIST_ITEM.match(line)
        if m:
            items.append([len(m.group(1)) // 2, m.group(2) != "-", m.group(3)])
        else:
            items[-1][2] += " " + line.strip()
    out = []
    stack = []  # 열린 목록의 (깊이, 태그)
    for depth, ordered, text in items:
        tag = "ol" if ordered else "ul"
        while stack and stack[-1][0] > depth:
            out.append("</li></" + stack.pop()[1] + ">")
        if stack and stack[-1][0] == depth:
            out.append("</li>")
        else:
            out.append('<ol class="steps">' if ordered else "<ul>")
            stack.append((depth, tag))
        out.append("<li>" + item_html(text))
    while stack:
        out.append("</li></" + stack.pop()[1] + ">")
    return "".join(out)


# ─── 명세 읽기 ──────────────────────────────────────────────────────────────

def resolve(doc, node):
    """`$ref`를 따라간 노드."""
    while isinstance(node, dict) and "$ref" in node:
        ref = node["$ref"]
        assert ref.startswith("#/"), ref
        target = doc
        for part in ref[2:].split("/"):
            target = target[part.replace("~1", "/").replace("~0", "~")]
        node = target
    return node


def first_example(content):
    """응답·요청 본문의 첫 예시 — `example`, 없으면 `examples`의 첫 값."""
    if not content:
        return None
    if "example" in content:
        return content["example"]
    for ex in (content.get("examples") or {}).values():
        return ex.get("value")
    return None


def json_block(value):
    return '<pre class="code"><code>' + esc(json.dumps(value, ensure_ascii=False, indent=2)) + "</code></pre>"


def example_blocks(content):
    """본문 예시 — 단일 `example`은 JSON 하나, 이름 붙은 `examples`는 모두(예시마다 summary를 제목으로, 첫 예시만 펼침)."""
    if not content:
        return ""
    if "example" in content:
        return json_block(content["example"])
    out = []
    for i, (name, ex) in enumerate((content.get("examples") or {}).items()):
        out.append('<details class="ex"' + (" open" if i == 0 else "") + "><summary>" + inline(ex.get("summary") or name)
                   + "</summary>" + json_block(ex.get("value")) + "</details>")
    return "".join(out)


def status_example_blocks(with_ex):
    """예시가 있는 성공 응답이 둘 이상이면 상태 코드마다 — 제목은 `코드 설명`(이름 붙은 예시는 `코드 · summary`), 첫 예시만 펼침."""
    out = []
    for code, r in with_ex:
        content = r["content"]["application/json"]
        if "example" in content:
            items = [(code + " " + (r.get("description") or "").rstrip("."), content["example"])]
        else:
            items = [(code + " · " + (ex.get("summary") or name), ex.get("value"))
                     for name, ex in (content.get("examples") or {}).items()]
        for title, value in items:
            out.append('<details class="ex"' + (" open" if not out else "") + "><summary>" + inline(title)
                       + "</summary>" + json_block(value) + "</details>")
    return "".join(out)


# ─── 기능 상태(docs/api/feature-status.yaml) ─────────────────────────────────
# render_events_board.py도 같은 함수를 쓴다

def features(raw):
    """기능 상태 정본 — 기능마다 id·이름·상태·날짜·openapi 태그·asyncapi kind. 모양이 틀리면 멈춘다."""
    out = []
    for f in (yaml.safe_load(raw) or {}).get("features") or []:
        if not (re.fullmatch(r"[a-z][a-z0-9-]*", str(f.get("id") or "")) and str(f.get("name") or "").strip()
                and f.get("status") in STATES and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(f.get("since") or ""))):
            raise SystemExit("feature-status.yaml 기능의 모양이 틀렸다: " + repr(f) + " — id([a-z][a-z0-9-]*)·name·status("
                             + "/".join(STATES) + ")·since(\"YYYY-MM-DD\")를 둔다")
        out.append(dict(f, since=str(f["since"]), tags=list(f.get("tags") or []), kinds=list(f.get("kinds") or []),
                        shown=SHOW_ALL or (f["id"] in SHOW_IDS if SHOW_IDS else f["status"] in SHOWN)))
    ids = [f["id"] for f in out]
    if not out or len(set(ids)) != len(ids):
        raise SystemExit("feature-status.yaml 기능이 없거나 id가 겹친다: " + str(ids))
    return out


def owners(feats, field, names, what):
    """이름(openapi 태그·asyncapi kind)마다 그 기능 — 모두 정확히 한 기능에 속해야 한다(빠지거나 겹치거나 없는 이름이면 멈춘다)."""
    listed = [n for f in feats for n in f[field]]
    missing = sorted(set(names) - set(listed))
    wrong = sorted({n for n in listed if n not in names or listed.count(n) > 1})
    if missing or wrong:
        raise SystemExit("feature-status.yaml " + field + "가 " + what + "를 정확히 한 기능씩 담지 않는다 — 빠짐 " + str(missing)
                         + ", 없는 이름·겹침 " + str(wrong))
    return {n: f for f in feats for n in f[field]}


# 명세 글 안의 기능 구간 표시 — 그 기능이 실릴 때만 남기고, 아니면 구간째 뺀다. 표시 없는 글은 공통(늘 싣는다).
# 줄 단위: 표시만 있는 줄 `<!-- feature: transfer -->` … `<!-- /feature -->`(그 사이 줄들). 줄 안: 같은 줄에서 열고 닫는다
# (`… <!-- feature: transfer -->· `TRANSFER_CHANGED`<!-- /feature --> …`). 기능 id는 여럿(공백으로 나눔 — 하나라도 실리면 남김)이고,
# `+`로 이으면 모두 실릴 때만(예: 두 기능 글 사이의 쉼표 `<!-- feature: deposit+transfer -->,<!-- /feature -->`). 겹쳐 쓰지 않는다.
_IDS = r"([a-z][a-z0-9-]*(?:\+[a-z][a-z0-9-]*)*(?: [a-z][a-z0-9-]*(?:\+[a-z][a-z0-9-]*)*)*)"
FEATURE_OPEN = re.compile(r"<!-- feature: " + _IDS + r" -->")
FEATURE_CLOSE = "<!-- /feature -->"
FEATURE_INLINE = re.compile(r"<!-- feature: " + _IDS + r" -->(.*?)<!-- /feature -->")


def _feature_shown(ids, visible, known, text):
    """표시의 id 목록이 실리는가 — 공백으로 나눈 것 중 하나라도(`a+b`는 a·b 모두) 실리면 참. 없는 id면 멈춘다."""
    groups = [g.split("+") for g in ids.split()]
    unknown = [i for g in groups for i in g if i not in known]
    if unknown:
        raise SystemExit("명세의 기능 표시에 feature-status.yaml에 없는 id가 있다: " + str(unknown) + " — " + text[:80])
    return any(all(i in visible for i in g) for g in groups)


def strip_features(text, visible, known):
    """글 하나에서 실리지 않는 기능의 구간을 빼고 표시를 지운다. 표시가 짝이 안 맞거나 겹치면 멈춘다."""
    if "<!-- feature" not in text and FEATURE_CLOSE not in text:
        return text
    out, block = [], None  # block: 지금 줄 단위 구간이 실리는가(None이면 구간 밖)
    for line in text.split("\n"):
        bare = line.strip()
        opened = FEATURE_OPEN.fullmatch(bare)
        if opened:
            if block is not None:
                raise SystemExit("명세의 기능 표시가 겹친다(줄 단위 구간 안에 또 구간): " + bare)
            block = _feature_shown(opened.group(1), visible, known, text)
            continue
        if bare == FEATURE_CLOSE:
            if block is None:
                raise SystemExit("명세의 기능 표시가 짝이 맞지 않는다(여는 표시 없이 닫음): " + text[:80])
            block = None
            continue
        if block is False:
            continue
        line = FEATURE_INLINE.sub(lambda m: m.group(2) if _feature_shown(m.group(1), visible, known, text) else "", line)
        if "<!-- feature" in line or FEATURE_CLOSE in line:
            raise SystemExit("명세의 기능 표시가 짝이 맞지 않는다(줄 안 표시는 같은 줄에서 닫고 겹치지 않는다): " + line.strip()[:80])
        out.append(line)
    if block is not None:
        raise SystemExit("명세의 기능 표시가 닫히지 않았다: " + text[:80])
    return "\n".join(out)


def strip_doc(node, feats):
    """명세 전체(설명·예시 등 모든 글)에서 실리지 않는 기능의 구간을 뺀 사본 — 키는 그대로."""
    visible = {f["id"] for f in feats if f["shown"]}
    known = {f["id"] for f in feats}

    def walk(n):
        if isinstance(n, dict):
            return {k: walk(v) for k, v in n.items()}
        if isinstance(n, list):
            return [walk(v) for v in n]
        return strip_features(n, visible, known) if isinstance(n, str) else n

    return walk(node)


def badge(f):
    return '<span class="badge">' + esc(f["status"]) + "</span>"


def feature_note(feats, field, where):
    """공통 절 맨 위 — 실은 기능(상태 배지·날짜)과 아직 공개하지 않은 기능 한 줄. 이 문서에 걸리는 것(field — tags·kinds)이 없는 기능은 뺀다."""
    own = [f for f in feats if f[field]]
    shown = [f for f in own if f["shown"]]
    hidden = [f for f in own if not f["shown"]]
    lines = []
    if shown:
        lines.append("<p>공개한 기능: " + " · ".join(esc(f["name"]) + " " + badge(f) + ' <span class="since">' + esc(f["since"])
                                                   + "</span>" for f in shown) + "</p>")
    if hidden:
        lines.append("<p>아직 공개하지 않은 기능: " + "·".join(esc(f["name"]) for f in hidden) + " — 작업이 끝나면 " + where
                     + "에 나옵니다.</p>")
    return '<div class="feature-note">' + "".join(lines) + "</div>\n"


def feature_meta(feats, status_raw):
    """생성본 머리의 기능 상태 — 정본의 SHA-256(빌드 시험이 비교)과 기능 목록(build_core_board.py가 CHANGES를 거른다)."""
    listed = [{"id": f["id"], "name": f["name"], "status": f["status"], "shown": f["shown"]} for f in feats]
    return ('<meta name="feature-status-sha256" content="' + hashlib.sha256(status_raw).hexdigest() + '">\n'
            '<meta name="bcm-features" content="' + esc(json.dumps(listed, ensure_ascii=False, separators=(",", ":"))) + '">\n')


# ─── 화면 ──────────────────────────────────────────────────────────────────

def operations(doc, tag):
    for path, item in doc["paths"].items():
        for method, op in item.items():  # 명세에 적힌 순서 그대로
            if method in METHODS and tag in op.get("tags", []):
                yield path, method, op


def endpoint(doc, path, method, op):
    """엔드포인트 배지 — 쿼리 파라미터가 있으면 경로 뒤에 이름을 붙인다(예: ?network=&symbol=)."""
    query = [resolve(doc, p)["name"] for p in op.get("parameters", []) if resolve(doc, p)["in"] == "query"]
    shown = path + ("?" + "&".join(q + "=" for q in query) if query else "")
    return ('<div class="endpoint"><span class="method' + (" get" if method == "get" else "") + '">' + method.upper()
            + '</span><span class="path">' + esc(shown) + '</span><span class="note">' + inline(op.get("summary", ""))
            + "</span></div>")


def with_order(op):
    """목록 API의 정렬·커서 기준(`x-pagination.order`)을 요청 영역 설명(`x-requestDescription`) 끝에 한 줄로 — 목록으로 끝나면 그 목록의 항목으로."""
    text = (op.get("x-requestDescription") or "").rstrip("\n")
    order = (op.get("x-pagination") or {}).get("order")
    if not order:
        return text
    fields = ", ".join("`" + f + "`" for f in order)
    line = "정렬: " + fields + " 순. 커서는 이 페이지 마지막 항목의 (" + fields + ") 다음부터 줍니다."
    last = text.split("\n")[-1] if text else ""
    return text + ("\n- " + line if LIST_ITEM.match(last) else "\n\n" + line)


def nullable(doc, prop):
    """null을 받는 필드인가 — `type`에 null이 있거나 oneOf에 null 형식이 있다."""
    target = resolve(doc, prop)
    types = target.get("type")
    if types == "null" or (isinstance(types, list) and "null" in types):
        return True
    return any(nullable(doc, x) for x in target.get("oneOf") or [])


def type_of(doc, prop):
    """칸 표 타입 열 — `$ref`를 풀고 oneOf·anyOf는 ` | `로, 배열은 `array<항목>`, format은 `string(date-time)`·`integer(int64)`처럼,
    enum·const는 `string(enum)`, null을 받으면 끝에 `| null`. 타입을 알 수 없으면 멈춘다."""
    t = resolve(doc, prop)
    alts = t.get("oneOf") or t.get("anyOf")
    if alts:
        parts = [x for a in alts for x in type_of(doc, a).split(" | ")]
    elif "allOf" in t and "type" not in t:
        parts = next((type_of(doc, a).split(" | ") for a in t["allOf"] if "type" in resolve(doc, a)), None)
        if parts is None:
            raise SystemExit("타입을 알 수 없다(allOf): " + json.dumps(t, ensure_ascii=False)[:80])
    else:
        ty = t.get("type")
        if ty is None:
            if "properties" in t:
                ty = "object"
            elif "const" in t or "enum" in t:
                ty = "string"
            else:
                raise SystemExit("타입을 알 수 없다: " + json.dumps(t, ensure_ascii=False)[:80])
        parts = []
        for b in ty if isinstance(ty, list) else [ty]:
            if b == "string" and ("enum" in t or "const" in t):
                parts.append("string(enum)")
            elif b in ("string", "integer", "number") and t.get("format"):
                parts.append(b + "(" + t["format"] + ")")
            elif b == "array":
                parts.append("array<" + type_of(doc, t.get("items") or {}) + ">")
            else:
                parts.append(b)
    seen = []
    for x in parts:
        if x not in seen:
            seen.append(x)
    return " | ".join([x for x in seen if x != "null"] + (["null"] if "null" in seen else []))


def need(required, may_be_null):
    """필수 열의 판정 — 스키마의 required면 '필수', 아니면 '선택'. null을 받으면 뒤에 '(null 가능)'."""
    return ("필수" if required else "선택") + ("(null 가능)" if may_be_null else "")


def field_rows(doc, schema, prefix=""):
    """필드 표의 행 — (이름, 타입, 필수, 한 줄 설명). 설명은 명세 필드의 description 그대로이고, 없으면 멈춘다.
    그 안의 객체·객체 배열은 `a.b`·`a[].b`로 펼친다."""
    rows = []
    target_schema = resolve(doc, schema)
    required = set(target_schema.get("required") or [])
    for name, prop in (target_schema.get("properties") or {}).items():
        text = prop.get("description") if isinstance(prop, dict) else None
        if not text:
            raise SystemExit("필드 설명이 없다: " + prefix + name + " — 명세에 description 한 줄을 넣는다")
        if name == "status" and text.startswith("송금 단계."):  # 송금 조회 status — 전체 보기 팝업 단추
            text = text.replace("송금 단계.", "\u2063STATUSQ\u2063", 1)  # 화면엔 단추만
        rows.append((prefix + name, type_of(doc, prop), need(name in required, nullable(doc, prop)), text))
        target = object_branch(doc, prop)
        if target.get("type") == "array" and "properties" in object_branch(doc, target.get("items", {})):
            rows.extend(field_rows(doc, object_branch(doc, target["items"]), prefix + name + "[]."))
        elif "properties" in target:
            rows.extend(field_rows(doc, target, prefix + name + "."))
    return rows


def object_branch(doc, node):
    """하위 칸을 펼칠 스키마 — oneOf·anyOf에 객체가 하나뿐이면(객체 | null 등) 그 객체, 아니면 그대로."""
    target = resolve(doc, node)
    for key in ("oneOf", "anyOf"):
        objs = [resolve(doc, x) for x in target.get(key) or [] if "properties" in resolve(doc, x)]
        if len(objs) == 1:
            return objs[0]
    return target


def fields_table(head, rows):
    """열: 요청 = 이름·타입·필수(Required/Optional)·설명, 응답·이벤트 = 이름·타입·설명(키가 늘 있으므로 필수 열 없음).
    null을 받는 칸은 타입 열에 `| null`로 보인다."""
    if not rows:
        return ""
    request = head == "요청 필드"  # 응답·이벤트 키가 늘 있는지는 check_keys_present가 본다
    return ('<div class="tbl"><table class="ftbl"><thead><tr><th>' + head + "</th><th>타입</th>"
            + ("<th>필수</th>" if request else "") + "<th>설명</th></tr></thead><tbody>"
            + "".join('<tr><td class="nw"><code>' + esc(n).replace(".", ".<wbr>") + "</code></td>"
                      + '<td class="nw type"><code>' + esc(ty).replace("&lt;", "&lt;<wbr>").replace("(", "<wbr>(") + "</code></td>"
                      + ('<td class="need">' + ("Required" if r.startswith("필수") else "Optional") + "</td>" if request else "")
                      + "<td>" + field_desc(t)
                      + "</td></tr>" for n, ty, r, t in rows)
            + "</tbody></table></div>")


def request_fields(doc, op):
    """요청 필드 — 경로·쿼리 파라미터와 요청 본문의 필드(헤더는 공통에 있다)."""
    rows = []
    for raw in op.get("parameters", []):
        p = resolve(doc, raw)
        if p["in"] in ("path", "query"):
            if not p.get("description"):
                raise SystemExit("파라미터 설명이 없다: " + p["name"])
            rows.append((p["name"], type_of(doc, p.get("schema", {})), need(bool(p.get("required")), nullable(doc, p.get("schema", {}))),
                         p["description"]))
    body = op.get("requestBody")
    if body:
        rows.extend(field_rows(doc, resolve(doc, body)["content"]["application/json"]["schema"]))
    return fields_table("요청 필드", rows)


def response_fields(doc, success):
    """응답 필드 — 성공 응답 본문의 `data`(객체면 그 필드, 배열이면 항목의 필드). `meta`·`pagination`은 공통에 있다."""
    if not success:
        return ""
    data = (resolve(doc, success["content"]["application/json"]["schema"]).get("properties") or {}).get("data")
    if not data:
        return ""
    target = resolve(doc, data)
    if target.get("type") == "array":
        target = target.get("items", {})
    return fields_table("응답 필드", field_rows(doc, target))


# ─── 오류(명세 x-errorCodes·엔드포인트 x-errors) ─────────────────────────────
# 오류 코드 페이지는 x-errorCodes(봉투 설명·코드 표·공통 오류), API마다의 오류 표는 x-errors(code·reason/resource·언제)로 그린다.
# HTTP는 코드 표에서, details 모양은 오류 본문 스키마에서 뽑는다 — x-errors가 responses와 어긋나면 멈춘다(OpenApiSpecTest도 검사).

# 모든 API에 나는 오류 — responses에 있어도 x-errors 행을 두지 않아도 된다(본문·쿼리가 있는 API의 VALIDATION_FAILED는 행을 둔다)
COMMON_CODES = ("VALIDATION_FAILED", "INTERNAL")
COMMON_RESPONSES = ("ValidationFailed", "InternalError")  # 위 두 코드의 공통 응답 — 실린 API가 무엇이든 오류 코드 표에 싣는다
ERROR_PAGE = "api-errors"


def error_codes(doc):
    """x-errorCodes.codes — 코드마다 status·뜻(meaning)·details 설명(선택)·기능(선택). 모양이 틀리면 멈춘다."""
    spec = doc.get("x-errorCodes") or {}
    out = {}
    for c in spec.get("codes") or []:
        if not (re.fullmatch(r"[A-Z][A-Z_]*", str(c.get("code") or "")) and isinstance(c.get("status"), int)
                and str(c.get("meaning") or "").strip()) or c["code"] in out:
            raise SystemExit("x-errorCodes 코드의 모양이 틀렸거나 겹친다: " + repr(c) + " — code·status(정수)·meaning을 둔다")
        out[c["code"]] = c
    enum = resolve(doc, {"$ref": "#/components/schemas/ErrorCode"}).get("enum") or []
    if sorted(out) != sorted(enum) or not str(spec.get("common") or "").strip():
        raise SystemExit("x-errorCodes가 ErrorCode enum과 다르거나 공통 오류 안내(common)가 없다 — 빠짐 "
                         + str(sorted(set(enum) - set(out))) + ", 없는 코드 " + str(sorted(set(out) - set(enum))))
    return out


def response_codes(doc, op):
    """엔드포인트 responses의 오류 — {code: (HTTP, 오류 본문 스키마)}. 본문이 oneOf면 그 안의 코드 모두."""
    out = {}
    for status, raw in op["responses"].items():
        if str(status).startswith("2"):
            continue
        schema = ((resolve(doc, raw).get("content") or {}).get("application/json") or {}).get("schema")
        for body in (schema or {}).get("oneOf") or ([schema] if schema else []):
            body = resolve(doc, body)
            out[body["properties"]["error"]["properties"]["code"]["const"]] = (int(status), body)
    return out


def details_shape(doc, body):
    """오류 본문 details의 모양 — `[{field, reason}]`·`{reason}`·`null`과 선택인가."""
    error = body["properties"]["error"]
    details = error["properties"].get("details")
    details = resolve(doc, details)
    if details.get("type") == "null":
        return "`null`", False
    item = resolve(doc, details["items"]) if details.get("type") == "array" else details
    req = set(item.get("required") or [])
    shape = "{" + ", ".join(k + ("" if k in req else "?") for k in (item.get("properties") or {})) + "}"
    return "`" + ("[" + shape + "]" if details.get("type") == "array" else shape) + "`", "details" not in (error.get("required") or [])


def op_errors(doc, op, codes):
    """엔드포인트 x-errors 행 — (HTTP, code, details, 언제). responses와 같은지, reason·resource 값이 스키마의 enum인지 본다."""
    where = op["operationId"]
    have = response_codes(doc, op)
    rows = []
    for e in op.get("x-errors") or []:
        code = e.get("code")
        if code not in codes or not str(e.get("when") or "").strip():
            raise SystemExit("x-errors 행의 code가 x-errorCodes에 없거나 언제(when)가 없다: " + where + " " + repr(e))
        if code not in have or have[code][0] != codes[code]["status"]:
            raise SystemExit("x-errors의 " + code + "가 responses에 없거나 HTTP가 다르다(" + str(codes[code]["status"]) + "): " + where)
        body = have[code][1]
        shape, optional = details_shape(doc, body)
        keys = [k for k in ("reason", "resource") if k in e]
        if keys:
            enum = ((resolve(doc, body["properties"]["error"]["properties"].get("details") or {}).get("properties") or {})
                    .get(keys[0]) or {}).get("enum") or []
            if len(keys) > 1 or e[keys[0]] not in enum:
                raise SystemExit("x-errors " + where + " " + code + "의 " + "·".join(keys) + " 값이 스키마 enum에 없다: " + repr(e))
            shape = "`" + keys[0] + " = " + e[keys[0]] + "`"
        elif "details" in e:
            shape = e["details"]
        elif optional:
            raise SystemExit("x-errors " + where + " " + code + ": details가 선택인 코드다 — 이 API에서의 모양을 details에 적는다")
        rows.append((codes[code]["status"], code, shape, e["when"]))
    listed = {r[1] for r in rows}
    missing = sorted(set(have) - listed - set(COMMON_CODES))
    if missing:
        raise SystemExit("responses의 오류가 x-errors에 없다: " + where + " " + str(missing))
    takes_input = op.get("requestBody") or any(resolve(doc, p)["in"] == "query" for p in op.get("parameters", []))
    if takes_input and "VALIDATION_FAILED" not in listed:
        raise SystemExit("본문·쿼리를 받는 API는 x-errors에 VALIDATION_FAILED 행을 둔다: " + where)
    return rows


def code_link(code):
    return '<a href="#err-' + code + '"><code>' + code + "</code></a>"


def errors_html(doc, op, codes, visible):
    """엔드포인트 페이지 끝의 오류 — 표(HTTP | code | details | 언제)와 공통 오류 한 줄. 코드는 오류 코드 페이지의 그 행으로 잇는다."""
    rows = op_errors(doc, op, codes)
    hidden = sorted({c for _, c, _, _ in rows if codes[c].get("feature") not in (None, *visible)})
    if hidden:
        raise SystemExit("실리는 API " + op["operationId"] + "의 오류 코드가 오류 코드 페이지에 실리지 않는다: " + str(hidden))
    table_html = ""
    if rows:
        table_html = ('<div class="tbl"><table><thead><tr><th>HTTP</th><th>code</th><th>details</th><th>언제</th></tr></thead><tbody>'
                      + "".join('<tr><td class="nw">' + str(s) + '</td><td class="nw">' + code_link(c) + "</td><td>" + inline(d)
                                + "</td><td>" + inline(w) + "</td></tr>" for s, c, d, w in rows)
                      + "</tbody></table></div>")
    note = "".join(t for _, t in blocks(op.get("x-errorsDescription") or ""))  # 이 API 오류의 공통 규칙(예: 내부 이동의 오류 위치)
    return part("오류", "err", note + table_html + "".join(t for _, t in blocks(doc["x-errorCodes"]["common"])))


def returned_bodies(doc, ops):
    """API들의 responses가 돌려주는 오류 본문 스키마 이름(oneOf 안까지)."""
    out = set()
    for op in ops:
        for raw in op["responses"].values():
            schema = ((resolve(doc, raw).get("content") or {}).get("application/json") or {}).get("schema") or {}
            out |= {b["$ref"].rsplit("/", 1)[-1] for b in schema.get("oneOf") or [schema] if "$ref" in b}
    return out


def error_page_rows(doc, codes, visible, returned):
    """오류 코드 페이지 표의 행 — (code, HTTP, 뜻, details). 실리는 기능의 코드 중 실린 API가 돌려주는 것만,
    details 모양도 실린 API가 돌려주는 본문 스키마로만."""
    shown = [c for c in codes.values() if c.get("feature") in (None, *visible)]
    rows = []
    for c in shown:
        bodies = [b for n, b in (doc["components"]["schemas"]).items() if n in returned
                  and ((b.get("properties") or {}).get("error") or {}).get("properties", {}).get("code", {}).get("const") == c["code"]]
        if not bodies:
            continue
        # 같은 코드라도 API에 따라 details 모양이 다를 수 있다(내부 이동·출금의 ASSET_NOT_SUPPORTED) — 그때는 설명이 둘을 가른다
        shapes = list(dict.fromkeys(details_shape(doc, b)[0] for b in bodies))
        if not shapes or (len(shapes) > 1 and not c.get("details")):
            raise SystemExit("x-errorCodes의 " + c["code"] + " 오류 본문 스키마가 없거나, 모양이 여럿인데 details 설명이 없다: " + str(shapes))
        shape = " 또는 ".join(shapes) + (" — " + c["details"] if c.get("details") else "")
        rows.append((c["code"], c["status"], c["meaning"], shape))
    return rows


def errors_page(doc, codes, visible, returned):
    """오류 코드 페이지 — 설명(봉투·예시), 실리는 코드의 표(code | HTTP | 뜻 | details), 그 뒤 글(notes)."""
    spec = doc["x-errorCodes"]
    rows = ['<tr id="err-' + c + '"><td class="nw"><code>' + c + '</code></td><td class="nw">' + str(st) + "</td><td>"
            + inline(m) + "</td><td>" + inline(sh) + "</td></tr>" for c, st, m, sh in error_page_rows(doc, codes, visible, returned)]
    return ('<section id="' + ERROR_PAGE + '">\n<h2>오류 코드</h2>\n' + "".join(t for _, t in blocks(spec.get("description", "")))
            + '<div class="tbl"><table><thead><tr><th>code</th><th>HTTP</th><th>뜻</th><th>details</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>" + "".join(t for _, t in blocks(spec.get("notes", ""))) + "\n</section>")


def part(title, kind, inner):
    """엔드포인트 페이지의 한 영역(설명·요청·응답·오류) — 짧은 제목과 테두리로 설명과 프로토콜을 나눈다."""
    return '<div class="part part-' + kind + '"><h3 class="part-h">' + title + "</h3>" + inner + "</div>"


def ok_line(code, text):
    """응답 영역의 성공 코드 줄 — 설명이 한 줄이면 코드 옆에, 여러 줄(목록·소제목)이면 코드 줄 아래에 그 글을 그린다."""
    head = '<p class="ok-line"><span class="status s-ok">' + code + "</span>"
    if "\n" not in text.strip():
        return head + " " + inline(text) + "</p>"
    return head + "</p>" + "".join(t for _, t in blocks(text))


def success_body(oks):
    """응답 칸 표를 뽑을 성공 응답 — 본문 스키마가 있는 첫 2xx(예시가 없어도)."""
    return next((r for _, r in oks if ((r.get("content") or {}).get("application/json") or {}).get("schema")), None)


def operation_html(doc, path, method, op):
    """엔드포인트 → 설명 → 요청(예시·필드 표·요청 본문 설명) → 응답(성공 코드·예시·필드 표). 오류 영역은 page가 붙인다."""
    parts = [endpoint(doc, path, method, op)]
    desc = "".join(text for _, text in blocks(op.get("description") or ""))
    if desc:
        parts.append(part("설명", "desc", desc))
    req = []
    body = op.get("requestBody")
    if body:
        req.append(example_blocks(resolve(doc, body)["content"]["application/json"]))
    req.append(request_fields(doc, op))
    if body:
        req.extend(text for _, text in blocks(resolve(doc, body).get("description") or ""))
    req.extend(text for _, text in blocks(with_order(op)))
    parts.append(part("요청", "req", "".join(req) or '<p class="none">요청 칸 없음</p>'))
    oks = [(str(c), resolve(doc, r)) for c, r in op["responses"].items() if str(c).startswith("2")]
    res = [ok_line(c, r.get("description") or "") for c, r in oks]
    with_ex = [(c, r) for c, r in oks if first_example((r.get("content") or {}).get("application/json")) is not None]
    if len(with_ex) == 1:
        res.append(example_blocks(with_ex[0][1]["content"]["application/json"]))
    elif with_ex:
        res.append(status_example_blocks(with_ex))
    res.append(response_fields(doc, success_body(oks)))
    parts.append(part("응답", "res", "".join(res)))
    return "".join(parts)


def frame(src):
    """정리본에서 가져오는 것: 머리의 테마 적용 스크립트, 웹 글꼴 링크, CSS, 테마 전환 스크립트, 용어 툴팁 스크립트. 하나라도 못 찾으면 멈춘다."""
    found = [
        re.search(r"<script>\n/\* 저장된 테마.*?</script>", src, re.S),
        re.search(r'<link rel="preconnect" href="https://fonts\.googleapis\.com">\n.*?display=swap">', src, re.S),
        re.search(r"<style>.*?</style>", src, re.S),
        re.search(r"\(function \(\) \{\n  // 화면 테마.*?\n\}\)\(\);", src, re.S),
        re.search(r"<script>\n/\* 용어 툴팁.*?</script>", src, re.S),
    ]
    if not all(found):
        raise SystemExit("docs/api/tools/frame.html에서 화면 틀(테마·글꼴·CSS·툴팁)을 찾지 못했다 — 생성기의 frame()을 맞춘다")
    return [m.group(0) for m in found]


# ─── 태그 머리의 시퀀스 그림(docs/api/sequences.yaml) ─────────────────────────
# 참여자 다섯의 인라인 SVG — 색은 테마 토큰(CSS)이라 라이트·다크를 따르고, 좌표는 글자 수로 정해 같은 입력이면 같은 바이트다.
# 글은 모두 sequences.yaml의 것이다.
SEQ = {}  # render가 채운다 — {"doc": sequences.yaml, "ops": {(METHOD, 경로): 실린 operationId}}
# 그림 글 속 API 이름(예: POST /transactions/withdrawals) — API 문서의 그 페이지로 잇는다. 줄 나눔에서 떨어지지 않게 사이는 줄바꿈 없는 빈칸으로 둔다
# 글에서 /로 시작하는 낱말과 그 앞 낱말은 늘 API 이름(메서드 경로)으로 읽는다 — 검사(check_apis)와 링크(svg_text)가 같은 것을 쓴다
# 괄호 안에 둔 이름(예: ack(POST /events/{eventId}/ack)를)도 읽게 앞 '('와 뒤 ')'는 경계로 본다
API_NAME = re.compile(r"(?<![^\s(])([^\s(]+)(\s+)(/[^\s)]*)")


def api_names(text):
    """글 속 API 이름들 — (match, 메서드, 경로). 메서드·빈칸 하나·경로 모양이 아니면 None 메서드로 돌려 check_apis가 멈추게 한다."""
    out = []
    for m in API_NAME.finditer(text):
        method, gap, path = m.groups()
        ok = method.lower() in METHODS and method.isupper() and gap in (" ", "\u00a0")
        out.append((m, method if ok else None, path))
    return out
# 참여자 사이 폭은 그 사이 화살표 글 길이에 맞추되(최소 SEQ_GAP) 그림 폭이 SEQ_WMAX(흐름 페이지 본문 폭)를 넘지 않게 줄이고, 화살표보다 긴 글은 줄을 나눈다
SEQ_GAP, SEQ_WMAX, SEQ_EDGE, SEQ_BOX, SEQ_LINE, SEQ_WRAP, SEQ_TOP = 160, 1160, 70, 120, 40, 16, 28
SEQ_KINDS = {"msg", "back", "fail", "event", "evfail"}
SEQ_SPLIT = 420  # 화살표 글이 이 폭보다 길고 ' — '가 있으면 앞은 화살표에, 뒤 설명은 화살표 바로 아래 메모 상자로(글은 그대로)


def text_w(s, size=12.5):
    return sum(size if ord(ch) > 0x2E80 else size * 0.6 for ch in str(s))


# 그림이 꼭 있어야 하는 태그 — 그 태그의 그림 제목들. 참여자는 다섯으로 고정하고 앞 넷이 오프체인이다
# 이벤트는 BCM → Kafka(보냄)와 Kafka → DAW-CORE(받음)로만 그린다 — BCM에서 DAW-CORE로 바로 가는 이벤트 화살표는 없다
SEQ_ACTORS = ["DAW-CORE", "Kafka", "BCM", "벤더", "체인"]
SEQ_EVENT_HOPS = {("BCM", "Kafka"), ("Kafka", "DAW-CORE")}
SEQ_REQUIRED = {"출금": ["정상 흐름", "상태 확인", "예외"]}


class SeqLoader(yaml.SafeLoader):
    """sequences.yaml 전용 — 같은 매핑 키가 두 번 나오면 앞 값을 버리지 않고 멈춘다."""


def _no_dup_mapping(loader, node, deep=False):
    keys = set()
    for k, _ in node.value:
        key = loader.construct_object(k, deep=deep)
        if key in keys:
            raise SystemExit("sequences.yaml " + str(k.start_mark.line + 1) + "행: 키가 겹친다 — " + repr(key))
        keys.add(key)
    return loader.construct_mapping(node, deep=deep)


SeqLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_dup_mapping)



def check_apis(texts, paths, where):
    """그림 글 속 API 이름 — 메서드·빈칸 하나·경로가 통째로 명세(openapi.yaml paths, 기능 거르기 전)에 있어야 한다."""
    for t in texts:
        for m, method, path in api_names(t):
            if not method or method.lower() not in (paths.get(path) or {}):
                raise SystemExit("sequences.yaml " + where + " — 글의 API가 openapi.yaml에 없다: " + repr(m.group(0)))


def check_seqs(d, spec, feature_ids=()):
    """sequences.yaml 모양을 그리기 전에 본다 — 틀리면 어느 그림·단계인지 적고 멈춘다(조용히 빠지는 그림·표가 없게)."""
    def bad(why):
        raise SystemExit("sequences.yaml: " + why)

    def text(v):
        return isinstance(v, str) and v.strip()

    def is_list(v, n=None):
        return isinstance(v, list) and (n is None or len(v) == n)
    if not isinstance(d, dict):
        bad("최상위가 사전이 아니다")
    if d.get("actors") != SEQ_ACTORS or d.get("offchain") != SEQ_ACTORS[:4]:
        bad("actors는 " + repr(SEQ_ACTORS) + ", offchain은 앞 넷이어야 한다")
    if not (is_list(d.get("bands"), 2) and all(map(text, d["bands"]))):
        bad("bands는 이름 둘(오프체인·온체인)이어야 한다")
    if not (isinstance(d.get("legend"), dict) and all(text(d["legend"].get(k)) for k in ("msg", "back", "fail", "event"))):
        bad("legend에 msg·back·fail·event 글이 있어야 한다")
    if not all(text(d.get(k)) for k in ("link", "indexLink", "title", "intro", "unlinkedNote")) or "{apis}" not in d["unlinkedNote"]:
        bad("link·indexLink·title·intro·unlinkedNote({apis} 자리 포함) 글이 있어야 한다")
    tags = d.get("tags")
    if not isinstance(tags, dict) or set(SEQ_REQUIRED) - set(tags):
        bad("tags에 " + repr(sorted(SEQ_REQUIRED)) + "가 있어야 한다")
    paths = spec.get("paths") or {}
    # status 꼬리표 값은 송금 조회 status enum(openapi.yaml components.schemas.Transfer)에 있어야 한다
    statuses = set(((((spec.get("components") or {}).get("schemas") or {}).get("Transfer") or {}).get("properties") or {}).get("status", {}).get("enum") or [])
    if not statuses:
        bad("openapi.yaml components.schemas.Transfer.properties.status.enum을 찾지 못했다")
    spec_tags = {t for item in paths.values() for m, op in item.items() if m in METHODS for t in (op.get("tags") or [])}
    for tag, one in tags.items():
        if not isinstance(tag, str) or tag not in spec_tags:
            bad("태그 " + repr(tag) + " — openapi.yaml에 엔드포인트가 있는 태그가 아니다")
        if not isinstance(one, dict) or not is_list(one.get("diagrams")) or not one["diagrams"]:
            bad(tag + " — diagrams가 비었다")
        for k in ("title", "link", "feature"):
            if k in one and not text(one[k]):
                bad(tag + " — " + k + "는 글이어야 한다")
        if "feature" in one and one["feature"] not in feature_ids:
            bad(tag + " — feature " + repr(one["feature"]) + "가 feature-status.yaml에 없다")
        if "link" in one:
            m = re.search(r"\[[^\]]+\]\(\.\./design/sequences/([a-z0-9-]+\.md)\)", one["link"])
            if not m or not (ROOT / "docs/design/sequences" / m.group(1)).is_file():
                bad(tag + " — link에 있는 파일(docs/design/sequences/….md)로 가는 마크다운 링크가 있어야 한다: " + repr(one["link"]))
        if "also" in one and not (is_list(one["also"]) and all(isinstance(t, str) and t in spec_tags and t not in tags for t in one["also"])):
            bad(tag + " — also는 흐름이 따로 없는 openapi.yaml 태그 목록이어야 한다: " + repr(one["also"]))
        for t in one.get("also") or []:
            other = next((k for k, v in tags.items() if k != tag and isinstance(v, dict) and t in (v.get("also") or [])), None)
            if other:
                bad("also의 태그 " + repr(t) + "가 흐름 " + repr(tag) + "와 " + repr(other) + "에 겹친다")
        for g in one["diagrams"]:
            if not (isinstance(g, dict) and text(g.get("title")) and text(g.get("label")) and is_list(g.get("steps")) and g["steps"]):
                bad(tag + " — 그림마다 title·label·steps가 있어야 한다: " + repr(g)[:80])
            for st in g["steps"]:
                ok = is_list(st) and st and isinstance(st[0], str) and (
                    st[0] in SEQ_KINDS and len(st) == 4 and st[1] in SEQ_ACTORS and st[2] in SEQ_ACTORS and st[1] != st[2] and text(st[3])
                    or st[0] == "note" and len(st) == 4 and st[1] in SEQ_ACTORS and st[2] in SEQ_ACTORS
                    and is_list(st[3]) and st[3] and all(map(text, st[3]))
                    or st[0] == "part" and len(st) == 2 and text(st[1])
                    or st[0] == "status" and len(st) >= 2 and all(isinstance(v, str) and v in statuses for v in st[1:]))
                if not ok:
                    bad(tag + " 「" + g["title"] + "」 단계 모양이 틀렸다: " + repr(st))
                if st[0] in ("event", "evfail") and (st[1], st[2]) not in SEQ_EVENT_HOPS:
                    bad(tag + " 「" + g["title"] + "」 이벤트는 BCM → Kafka 또는 Kafka → DAW-CORE로만 그린다: " + repr(st))
                if st[0] in SEQ_KINDS and api_names(st[3]) and {st[1], st[2]} != {"DAW-CORE", "BCM"}:
                    bad(tag + " 「" + g["title"] + "」 API 호출·응답은 DAW-CORE와 BCM 사이에만 그린다: " + repr(st))
                if st[0] != "status":
                    check_apis(st[3] if st[0] == "note" else [st[-1]], paths, tag + " 「" + g["title"] + "」")
            # 이벤트는 발행(BCM → Kafka) 바로 다음 화살표가 같은 종류의 수신(Kafka → DAW-CORE)인 한 쌍 — 설명·구간 제목은 사이에 와도 된다
            arrows = [st for st in g["steps"] if st[0] in SEQ_KINDS]
            for k, st in enumerate(arrows):
                nxt = arrows[k + 1] if k + 1 < len(arrows) else None
                prev = arrows[k - 1] if k else None
                if st[0] in ("event", "evfail") and st[1] == "BCM" and not (nxt and nxt[0] == st[0] and nxt[1] == "Kafka"):
                    bad(tag + " 「" + g["title"] + "」 발행 다음 화살표는 같은 종류의 Kafka → DAW-CORE 수신이어야 한다: " + repr(st))
                if st[0] in ("event", "evfail") and st[1] == "Kafka" and not (prev and prev[0] == st[0] and prev[1] == "BCM"):
                    bad(tag + " 「" + g["title"] + "」 수신 앞 화살표는 같은 종류의 BCM → Kafka 발행이어야 한다: " + repr(st))
        need = SEQ_REQUIRED.get(tag)
        if need and [g["title"] for g in one["diagrams"]] != need:
            bad(tag + " — 그림은 " + repr(need) + "이어야 한다")


def svg_text(line):
    """그림 글 한 줄 — API 이름(check_seqs가 명세에 있다고 본 것)은 API 문서(index.html)의 그 엔드포인트 페이지 링크. 이 화면에 싣지 않는 API는 글자만 두고 알린다."""
    out, at = [], 0
    for m, method, path in api_names(line):
        out.append(esc(line[at:m.start()]))
        op = SEQ["ops"].get((method, path))
        if not op:
            SEQ.setdefault("unlinked", set()).add(method + " " + path)
        name = esc(method + "\u00a0" + path)
        out.append('<a href="index.html#op-' + op + '"><tspan class="sq-api">' + name + "</tspan></a>" if op else name)
        at = m.end()
    return "".join(out) + esc(line[at:])


def seq_steps(actors, diagram):
    """그림 하나에 그릴 참여자와 단계 — 화살표(와 status 꼬리표의 BCM)에 나오는 참여자만 그린다.
    설명의 끝 참여자가 그리지 않는 참여자면 가장 가까운 그리는 참여자로 옮긴다. 긴 화살표 글은 SEQ_SPLIT대로 화살표 + 메모로 나눈다."""
    used = set()
    for st in diagram["steps"]:
        if st[0] in SEQ_KINDS:
            used |= {st[1], st[2]}
        elif st[0] == "status":
            used.add("BCM")
    if not used:
        used = {a for st in diagram["steps"] if st[0] == "note" for a in st[1:3]}
    shown = [a for a in actors if a in used]

    def near(a):
        if a in used:
            return a
        i = actors.index(a)
        return min(shown, key=lambda b: (abs(actors.index(b) - i), actors.index(b)))
    steps = []
    for st in diagram["steps"]:
        if st[0] in SEQ_KINDS and " — " in st[3] and text_w(st[3]) > SEQ_SPLIT:
            head, tail = st[3].split(" — ", 1)
            steps += [[st[0], st[1], st[2], head], ["note", st[1], st[2], [tail]]]
        elif st[0] == "note":
            steps.append(["note", near(st[1]), near(st[2]), st[3]])
        else:
            steps.append(st)
    return shown, steps


def seq_layout(actors, diagrams):
    """참여자 x 좌표와 그림 폭 — 화살표 글이 한 줄에 들어가는 가장 좁은 배치(참여자 사이 최소 SEQ_GAP).
    화살표 글은 두 참여자 사이 폭 - 16에서 줄을 나누므로(seq_svg) 그 폭이 제약이다. 가장 좁은 배치는 왼쪽부터 각 참여자를
    앞 참여자 + SEQ_GAP과 그 참여자에서 끝나는 화살표들의 (시작 참여자 + 글 폭 + 16) 중 큰 값에 둔다(구간 제약의 최장 경로).
    그래도 SEQ_WMAX를 넘으면 1px씩 줄인다 — 그 칸을 지나는 글 중 이미 폭에 딱 맞거나 모자란 것이 가장 적은 칸부터(같으면 넓은 칸, 앞 칸)."""
    cons = []  # (왼쪽 참여자, 오른쪽 참여자, 필요한 사이 폭)
    for g in diagrams:
        for st in g["steps"]:
            if st[0] in SEQ_KINDS:
                i, j = sorted((actors.index(st[1]), actors.index(st[2])))
                cons.append((i, j, math.ceil(text_w(st[3])) + 16))
    pos = [0]
    for j in range(1, len(actors)):
        pos.append(max([pos[j - 1] + SEQ_GAP] + [pos[i] + need for i, jj, need in cons if jj == j]))
    gaps = [pos[k + 1] - pos[k] for k in range(len(actors) - 1)]
    room = SEQ_WMAX - 2 * SEQ_EDGE
    while sum(gaps) > room:
        cand = [(sum(1 for i, j, need in cons if i <= k < j and sum(gaps[i:j]) <= need), -gaps[k], k)
                for k in range(len(gaps)) if gaps[k] > SEQ_GAP]
        if not cand:
            break
        gaps[min(cand)[2]] -= 1
    xs, x = {}, SEQ_EDGE
    for i, a in enumerate(actors):
        xs[a] = x
        x += gaps[i] if i < len(gaps) else 0
    W = x + SEQ_EDGE
    # 설명·구간 제목이 가장 넓은 것보다 그림이 좁으면 넓히고 참여자를 가운데로 옮긴다
    need = max([text_w(ln) + 32 for g in diagrams for st in g["steps"] if st[0] == "note" for ln in st[3]]
               + [text_w(st[1]) + 60 for g in diagrams for st in g["steps"] if st[0] == "part"] + [W])
    if need > W:
        shift = math.ceil((need - W) / 2)
        xs = {a: v + shift for a, v in xs.items()}
        W = W + 2 * shift
    return xs, W


def wrap(label, room):
    """화살표 위 글을 room 폭에 맞게 띄어쓰기에서 나눈다 — 한 낱말이 더 길면 그 줄만 넘친다(그림 밖은 seq_svg가 막는다)."""
    lines = []
    for word in label.split(" "):
        if lines and text_w(lines[-1] + " " + word) <= room:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def seq_svg(d, diagram, actors, steps, xs, W):
    off = [a for a in d["offchain"] if a in actors]
    where = diagram["title"]
    body, y, part_no = [], SEQ_TOP + 46, 0
    for st in steps:
        kind = st[0]
        if kind in SEQ_KINDS:
            _, a, b, label = st
            x1, x2 = xs[a], xs[b]
            lines = wrap(API_NAME.sub(lambda m: m.group(1) + "\u00a0" + m.group(3), label), abs(x2 - x1) - 16)
            y += SEQ_LINE + SEQ_WRAP * (len(lines) - 1)
            right = x2 > x1
            end = x2 - 7 if right else x2 + 7
            poly = (f"{x2},{y} {x2 - 9},{y - 4} {x2 - 9},{y + 4}" if right else f"{x2},{y} {x2 + 9},{y - 4} {x2 + 9},{y + 4}")
            tx = min(x1, x2) + 8
            w = max(text_w(ln) for ln in lines)
            if tx + w > W - 6:
                tx = W - 6 - w
            if tx < 6:
                raise SystemExit("sequences.yaml 「" + where + "」 글이 그림보다 길다: " + label)
            top = y - 7 - SEQ_WRAP * (len(lines) - 1)
            t = "".join(f'<text x="{tx:.0f}" y="{top + SEQ_WRAP * i}">{svg_text(ln)}</text>' for i, ln in enumerate(lines))
            body.append(f'<g class="sq-{kind}"><line x1="{x1}" y1="{y}" x2="{end}" y2="{y}"/><polygon points="{poly}"/>{t}</g>')
        elif kind == "note":
            _, a, b, lines = st
            left = min(xs[a], xs[b]) - 62
            right = max(xs[a], xs[b]) + 62
            wide = max(text_w(ln) for ln in lines) + 20
            if wide > right - left:  # 한 참여자 위의 짧은 칸은 글 폭만큼 넓히되 그림 안에 둔다
                mid = (left + right) / 2
                left, right = max(6, mid - wide / 2), min(W - 6, mid + wide / 2)
                if right - left < wide:
                    left, right = (6, 6 + wide) if mid < W / 2 else (W - 6 - wide, W - 6)
                if left < 6 or right > W - 6:
                    raise SystemExit("sequences.yaml 「" + where + "」 설명이 그림보다 길다: " + repr(lines))
            y += 14
            h = 10 + 19 * len(lines)
            t = "".join(f'<text x="{left + 10:.0f}" y="{y + 19 + 19 * i}">{svg_text(ln)}</text>' for i, ln in enumerate(lines))
            body.append(f'<g class="sq-note"><rect x="{left:.0f}" y="{y}" width="{right - left:.0f}" height="{h}" rx="5"/>{t}</g>')
            y += h - 8
        elif kind == "status":  # BCM 생명선 위의 송금 조회 status 꼬리표 — 값이 둘 이상이면 그중 하나
            vals = st[1:]
            label = " / ".join(vals)
            tone = ("ok" if vals == ["FINALIZED"] else "bad" if set(vals) <= {"FAILED", "DROPPED"}
                    else "end" if set(vals) <= {"FINALIZED", "FAILED", "DROPPED"} else "run")
            w = text_w(label, 11.5) + 16
            y += 24
            x = xs["BCM"] - w / 2
            body.append(f'<g class="sq-st sq-st-{tone}"><rect x="{x:.0f}" y="{y - 14}" width="{w:.0f}" height="20" rx="10"/>'
                        f'<text x="{xs["BCM"]}" y="{y}">{esc(label)}</text></g>')
            y += 4
        else:  # part — 단계 번호를 단 얇은 구분 띠(모양은 check_seqs가 봤다)
            _, label = st
            part_no += 1
            num = chr(0x2460 + part_no - 1) if part_no <= 20 else str(part_no) + "."
            if text_w(num + " " + label) > W - 20:
                raise SystemExit("sequences.yaml 「" + where + "」 구간 제목이 그림보다 길다: " + label)
            y += 34
            body.append(f'<g class="sq-part"><rect x="6" y="{y - 17}" width="{W - 12}" height="22" rx="4"/>'
                        f'<text x="14" y="{y - 1}">{esc(num)} {svg_text(label)}</text></g>')
            y += 4
    H = y + 26
    out = []
    k = len(off)
    names = d["bands"]
    if 0 < k < len(actors):  # 오프체인·온체인 묶음은 나오는 참여자가 있을 때만
        cut = (xs[actors[k - 1]] + xs[actors[k]]) / 2
        spans = [(names[0], 4, cut - 3), (names[1], cut + 3, W - 4)]
    else:
        spans = [(names[0] if k else names[1], 4, W - 4)]
    for name, a, b in spans:
        out.append(f'<g class="sq-band"><rect x="{a:.0f}" y="4" width="{b - a:.0f}" height="{H - 8}" rx="6"/>'
                   f'<text x="{a + 8:.0f}" y="19">{esc(name)}</text></g>')
    for a in actors:
        if text_w(a, 13) > SEQ_BOX - 10:
            raise SystemExit("sequences.yaml 참여자 이름이 길다: " + a)
        out.append(f'<g class="sq-actor"><rect x="{xs[a] - SEQ_BOX // 2}" y="{SEQ_TOP}" width="{SEQ_BOX}" height="30" rx="6"/>'
                   f'<text x="{xs[a]}" y="{SEQ_TOP + 20}">{esc(a)}</text></g>')
        out.append(f'<line class="sq-life" x1="{xs[a]}" y1="{SEQ_TOP + 30}" x2="{xs[a]}" y2="{H - 10}"/>')
    return (f'<figure class="sq">\n<figcaption>{esc(diagram["title"])}</figcaption>\n'
            f'<div class="sq-box"><svg viewBox="0 0 {W} {H}" style="--w:{W}px" role="img" aria-label="{esc(diagram["label"])}">\n'
            + "\n".join(out + body) + "\n</svg></div>\n</figure>\n")


def flow_id(ops):
    """흐름 절 주소 — 그 태그 첫 엔드포인트의 operationId로(API 문서 페이지 주소 op-…와 짝)."""
    return "flow-" + ops[0][2]["operationId"]


def flow_href(tag):
    """그 태그의 흐름 절 주소 — 흐름이 그 태그에 있거나 다른 흐름의 also에 그 태그가 있을 때. 실린 흐름이 없으면 None."""
    tags = SEQ["doc"].get("tags") or {}
    owner = tag if tag in tags else next((k for k, v in tags.items() if tag in (v.get("also") or [])), None)
    fid = (SEQ.get("fids") or {}).get(owner)
    return "flows.html#" + fid if fid else None


def flow_link(tag, ops):
    """API 문서 태그 머리의 한 줄 — 흐름 페이지의 그 절 링크. 그 태그의 흐름이 없으면 빈 글."""
    href = flow_href(tag)
    if not href:
        return ""
    return '<p class="flow-link"><a href="' + href + '">' + esc(SEQ["doc"]["indexLink"]) + "</a></p>\n"


def flow_section(tag, ops):
    """흐름 페이지의 한 절 — 범례, 시퀀스 그림들, 설계 시퀀스 링크."""
    d = SEQ["doc"]
    one = d["tags"][tag]
    legend = d["legend"]
    api_tags = [t for t in [tag] + list(one.get("also") or []) if t in SEQ["tagops"]]  # 그 흐름의 API 문서 태그(실린 것만)
    kinds = {st[0] for g in one["diagrams"] for st in g["steps"]}  # 범례는 이 흐름에 나오는 모양만
    kinds |= {"fail"} if "evfail" in kinds else set()
    kinds |= {"event"} if "evfail" in kinds else set()
    out = ['<section id="' + flow_id(ops) + '">\n<h2>' + esc(one.get("title") or tag) + "</h2>\n"
           + '<p class="flow-api">API 문서: ' + " · ".join('<a href="index.html#op-' + SEQ["tagops"][t] + '">' + esc(t) + "</a>" for t in api_tags) + "</p>\n"
           + '<div class="sq-legend">' + "".join(
               f'<span><svg width="28" height="8" aria-hidden="true"><line class="sq-key sq-{k}" x1="0" y1="4" x2="28" y2="4"/></svg>'
               + esc(legend[k]) + "</span>" for k in ("msg", "back", "fail", "event") if k in kinds)
           + ('<span><svg width="28" height="14" aria-hidden="true"><rect class="sq-key-st" x="1" y="1" width="26" height="12" rx="6"/></svg>'
              + esc(legend["status"]) + "</span>" if legend.get("status") and "status" in kinds else "") + "</div>\n"]
    for g in one["diagrams"]:  # 그림마다 그 그림에 나오는 참여자만, 가장 좁은 배치로
        shown, steps = seq_steps(d["actors"], g)
        xs, W = seq_layout(shown, [{"steps": steps}])
        out.append(seq_svg(d, g, shown, steps, xs, W))
    out.append("".join(t for _, t in blocks(one.get("link") or d["link"])))
    return "".join(out) + "</section>"


# 엔드포인트마다 한 페이지(공통은 맨 앞 한 페이지) — 왼쪽 목차에서 고른 페이지만 보인다. 주소는 #페이지id(#op-{operationId})이고,
# 페이지 안의 id로 열어도 그 페이지를 연다. 예전 태그 단위 주소(#api-N)는 그 태그의 첫 엔드포인트 페이지(data-was)로 연다. 아래에 이전·다음
# 목차의 화면 테마 버튼 — 이벤트 연동 문서(render_events_board.py)도 같은 것을 쓴다
TOC_HOME = '<a class="home" href="../share/index.html">← DAW-BCM 문서</a>'
TOC_THEME = ('<div class="theme-seg" role="group" aria-label="화면 테마">'
             '<button type="button" data-theme-pick="auto" aria-pressed="false">자동</button>'
             '<button type="button" data-theme-pick="light" aria-pressed="true">라이트</button>'
             '<button type="button" data-theme-pick="dark" aria-pressed="false">다크</button></div>')

PAGES_SCRIPT = """(function () {
  var pages = Array.prototype.slice.call(document.querySelectorAll('main > section'));
  var links = Array.prototype.slice.call(document.querySelectorAll('nav.toc ol a'));
  var pager = document.querySelector('nav.pager');
  // 예전 태그 단위 주소(#api-N)를 지금 페이지 id로 — 그 태그의 첫 엔드포인트 페이지가 data-was에 옛 id를 들고 있다
  function current(id) {
    if (!id || document.getElementById(id)) return id;
    for (var i = 0; i < pages.length; i++) if ((' ' + (pages[i].getAttribute('data-was') || '') + ' ').indexOf(' ' + id + ' ') >= 0) return pages[i].id;
    return id;
  }
  function pageOf(id) {
    var el = id && document.getElementById(id);
    for (var i = 0; i < pages.length; i++) if (el && (pages[i] === el || pages[i].contains(el))) return pages[i];
    return pages[0];
  }
  function label(p) { return p.querySelector('h2').textContent; }
  function link(p, cls, hint) {
    var a = document.createElement('a');
    a.href = '#' + p.id; a.className = cls;
    a.innerHTML = '<small></small>'; a.firstChild.textContent = hint;
    a.appendChild(document.createTextNode(label(p)));
    return a;
  }
  function hashId() {
    try { return decodeURIComponent(location.hash.slice(1)); } catch (e) { return ''; }
  }
  function show(id, moveFocus) {
    var asked = id;
    id = current(id);
    if (id !== asked) { try { history.replaceState(null, '', '#' + encodeURIComponent(id)); } catch (err) { /* srcdoc·file:// — 주소만 못 바꾼다 */ } }
    var page = pageOf(id), at = pages.indexOf(page);
    pages.forEach(function (p) { p.hidden = p !== page; });
    links.forEach(function (a) { a.setAttribute('aria-current', String(a.getAttribute('href') === '#' + page.id)); });
    // 목차가 스크롤되면 선택된 메뉴가 보이게 목차만 굴린다(창은 움직이지 않는다)
    var toc = document.querySelector('nav.toc'), cur = toc.querySelector('a[aria-current="true"]');
    if (cur && (cur.offsetTop < toc.scrollTop || cur.offsetTop + cur.offsetHeight > toc.scrollTop + toc.clientHeight)) {
      toc.scrollTop = Math.max(0, cur.offsetTop - toc.clientHeight / 3);
    }
    pager.innerHTML = '';
    if (at > 0) pager.appendChild(link(pages[at - 1], 'prev', '← 이전'));
    if (at < pages.length - 1) pager.appendChild(link(pages[at + 1], 'next', '다음 →'));
    var target = id && document.getElementById(id);
    var focus = target && target !== page ? target : page.querySelector('h2');
    if (target && target !== page) target.scrollIntoView(); else window.scrollTo(0, 0);
    // 페이지를 바꾸면 키보드 위치를 새 절(또는 그 안의 대상)로 옮긴다 — 누른 이전·다음 링크는 다시 만들어져 사라진다
    if (moveFocus && focus) {
      if (!focus.hasAttribute('tabindex')) focus.setAttribute('tabindex', '-1');
      focus.focus({ preventScroll: true });
    }
  }
  // 목차·이전·다음 링크는 hashchange를 기다리지 않고 바로 연다 — 연동 문서(보드)의 srcdoc iframe 안에서는 주소(#절)를
  // 바꿀 수 없어 hashchange가 오지 않는다. 주소 갱신은 시도만 하고(뒤로 가기용), 막혀도 화면 전환은 그대로
  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a) return;
    var id;
    try { id = current(decodeURIComponent(a.getAttribute('href').slice(1))); } catch (err) { return; }
    if (!id || !document.getElementById(id)) return;
    e.preventDefault();
    if (hashId() !== id) { try { history.pushState(null, '', '#' + encodeURIComponent(id)); } catch (err) { /* srcdoc·file:// — 주소만 못 바꾼다 */ } }
    show(id, true);
  });
  // 주소에 #페이지id(또는 예전 #api-N)로 바로 들어오거나 뒤로·앞으로 갈 때
  window.addEventListener('hashchange', function () { show(hashId(), true); });
  show(hashId(), false);
})();"""

EXTRA_CSS = """<style>
.endpoint { display: flex; flex-wrap: wrap; align-items: baseline; gap: 10px; background: var(--surface); border-radius: 8px; padding: 10px 14px; margin: 18px 0 8px; }
.method { font-family: var(--font-mono); font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 4px; color: var(--surface); background: var(--accent); }
.method.get { background: var(--ok); }
.path { font-family: var(--font-mono); font-size: 14px; word-break: break-all; }
.endpoint .note { color: var(--muted); font-size: 13px; }
.status { font-family: var(--font-mono); font-size: 12.5px; font-weight: 600; }
.s-ok { color: var(--ok); }
td.nw { white-space: nowrap; }
/* 표는 본문 폭 안에 — 이름·필수 열은 내용 폭만, 설명 열이 남은 폭을 쓰고 긴 코드 조각도 칸 안에서 줄바꿈 */
.tbl td:not(.nw) { overflow-wrap: anywhere; }
table.ftbl td:last-child { width: 100%; }
table.ftbl td.need { min-width: 7em; }
/* 타입 열은 넓은 화면에선 한 줄, 좁은 화면에선 `<`·`(` 자리에서도 줄바꿈 */
@media (min-width: 601px) { td.type wbr { display: none; } }
@media (max-width: 600px) { td.nw { white-space: normal; } }
nav.toc .theme-seg { margin: 0 0 14px; }
nav.toc a.home { position: sticky; top: 0; z-index: 1; display: block; background: var(--bg); color: var(--accent); font-weight: 600; padding: 4px 8px 8px; margin-bottom: 6px; border-radius: 0; }
nav.toc a.home:hover { text-decoration: underline; background: var(--bg); }
/* 왼쪽 목차 — 묶음 제목은 메뉴와 다른 종류로(작고 흐린 글씨·위 구분선), 메뉴는 한 단계 들여 세로 안내선 위에.
   마우스 올림은 옅은 배경, 선택은 강조 배경 + 왼쪽 강조색 막대, 키보드 포커스는 테두리로. 색은 모두 테마 토큰 */
nav.toc a { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
nav.toc a:hover { color: var(--ink); background: var(--code-bg); }
nav.toc a:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
nav.toc a[aria-current="true"] { color: var(--accent); background: var(--accent-soft); font-weight: 600; box-shadow: inset 3px 0 0 var(--accent); border-radius: 0 6px 6px 0; }
nav.toc .grp { margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--line); }
nav.toc .grp-title { display: block; font-size: 11.5px; letter-spacing: .1em; color: var(--muted); font-weight: 600; margin: 0 8px 6px; }
nav.toc .grp > ol { margin-left: 10px; padding-left: 6px; border-left: 1px solid var(--line); }
/* 메뉴 오른쪽 HTTP 메서드 배지 — 글자·테두리 색으로 구분(GET 초록·POST 강조색·PUT/PATCH 주의색·DELETE 위험색) */
nav.toc .m { flex: none; font-family: var(--font-mono); font-size: 10px; font-weight: 600; line-height: 1; letter-spacing: .02em; min-width: 3.9em; text-align: center; background: var(--surface); border: 1px solid currentColor; border-radius: 4px; padding: 2px 3px; }
nav.toc .m-get { color: var(--ok); }
nav.toc .m-post { color: var(--accent); }
nav.toc .m-put, nav.toc .m-patch { color: var(--warn); }
nav.toc .m-delete { color: var(--bad); }
/* 메뉴가 화면보다 길다(엔드포인트마다 하나) — 목차 안에서 스크롤한다. 넓은 화면은 목차 폭을 조금 넓혀 긴 이름의 줄바꿈을 줄인다 */
nav.toc { max-height: calc(100vh - 48px); overflow-y: auto; overscroll-behavior: contain; padding-right: 4px; }
@media (min-width: 861px) { .wrap { grid-template-columns: 256px minmax(0, 1fr); } }
@media (max-width: 860px) { nav.toc { position: relative; top: 0; max-height: 45vh; border-bottom: 1px solid var(--line); padding-bottom: 8px; } }
/* 엔드포인트 페이지 머리 — 묶음 · 태그 */
main > section > .crumb { font-size: 12.5px; color: var(--muted); margin: 0 0 4px; }
main > section > .tag-note { font-size: 13px; color: var(--muted); }
main > section > h2 { font-size: 24px; color: var(--ink); letter-spacing: 0; margin: 0 0 12px; }
/* 소제목은 본문보다 분명하게 — 이 화면 전용(정리본 스타일은 그대로) */
main h4 { font-size: 17px; font-weight: 700; color: var(--ink); margin: 30px 0 8px; padding-top: 14px; border-top: 1px solid var(--line); }
main h2 + h4, main h2 + p + h4 { border-top: 0; padding-top: 0; margin-top: 16px; }
/* API 문서 태그 머리의 흐름 링크 한 줄(흐름 페이지 docs/api/flows.html) */
.flow-link { margin: 4px 0 12px; font-size: 13.5px; }
.flow-link a::before { content: "→ "; }
/* 기능 상태 — 공통 절 맨 위 한 줄과 페이지 머리의 배지(docs/api/feature-status.yaml) */
.feature-note { font-size: 13.5px; color: var(--muted); border-bottom: 1px solid var(--line); margin: 0 0 12px; padding-bottom: 4px; }
.feature-note p { margin: 4px 0; }
.badge { display: inline-block; font-size: 11.5px; font-weight: 600; line-height: 1.4; color: var(--ok); border: 1px solid currentColor; border-radius: 999px; padding: 0 8px; vertical-align: 1px; }
.since { font-size: 12px; color: var(--muted); }
/* 엔드포인트 페이지의 영역 — 설명과 프로토콜(요청·응답·오류)을 영역 제목과 사이의 옅은 구분선 한 줄로 나눈다 */
.part { margin: 22px 0 0; }
.part + .part { border-top: 1px solid var(--line); padding-top: 16px; }
.part > h3.part-h { font-size: 15px; font-weight: 700; letter-spacing: .04em; color: var(--ink); margin: 0 0 8px; padding: 0; border: 0; }
.part .none, .part .ok-line { margin: 4px 0 8px; font-size: 14px; }
.part h4 { margin-top: 18px; }
nav.pager { display: flex; justify-content: space-between; gap: 12px; margin-top: 40px; padding-top: 16px; border-top: 1px solid var(--line); }
</style>"""


# 흐름 페이지에만 싣는 CSS — 넓은 본문과 시퀀스 그림(색은 테마 토큰)
FLOW_CSS = """<style>
/* 태그 머리의 시퀀스 그림(docs/api/sequences.yaml) — 색은 테마 토큰. 요청 실선 · 응답 점선 · 오류·실패 위험색 · 이벤트 강조색 */
/* API 흐름 페이지(flows.html) — 본문을 넓게. API 문서 태그 머리의 흐름 링크 한 줄 */
body.flows .wrap { max-width: 1480px; }
body.flows main > section { padding-top: 8px; margin-bottom: 40px; }
.flow-api { font-size: 13px; color: var(--muted); margin: 0 0 8px; }
.sq-api { fill: var(--accent); text-decoration: underline; }
a:hover .sq-api, a:focus .sq-api { text-decoration-thickness: 2px; }
.sq-legend { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 12.5px; color: var(--muted); margin: 8px 0; }
.sq-legend span { display: inline-flex; align-items: center; gap: 6px; }
figure.sq { margin: 10px 0 16px; }
figure.sq figcaption { font-size: 13.5px; font-weight: 600; color: var(--ink); margin: 0 0 6px; }
.sq-box { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 8px; overflow-x: auto; }
.sq-box svg { display: block; width: 100%; max-width: var(--w); height: auto; }
.sq-box text { font-family: var(--font-body); font-size: 12.5px; fill: var(--ink); }
.sq-band rect { fill: var(--code-bg); }
.sq-band text { font-size: 11px; fill: var(--muted); }
.sq-actor rect { fill: var(--surface); stroke: var(--ink); stroke-width: 1.2; }
.sq-actor text { text-anchor: middle; font-weight: 600; font-size: 13px; }
.sq-life { stroke: var(--muted); stroke-width: 1.4; stroke-dasharray: 6 6; }
.sq-msg line, .sq-back line, .sq-key.sq-msg, .sq-key.sq-back { stroke: var(--ink); stroke-width: 1.3; }
.sq-msg polygon, .sq-back polygon { fill: var(--ink); }
.sq-back line, .sq-key.sq-back { stroke-dasharray: 5 4; }
.sq-fail line, .sq-evfail line, .sq-key.sq-fail { stroke: var(--bad); stroke-width: 1.3; stroke-dasharray: 2 3; }
.sq-fail polygon, .sq-evfail polygon { fill: var(--bad); }
.sq-fail text, .sq-evfail text { fill: var(--bad); }
.sq-event line, .sq-evfail line, .sq-key.sq-event { stroke-width: 2; }
.sq-event line, .sq-key.sq-event { stroke: var(--accent); }
.sq-event polygon { fill: var(--accent); }
.sq-event text { fill: var(--accent); font-weight: 600; }
.sq-evfail text { font-weight: 600; }
.sq-note rect { fill: var(--accent-soft); stroke: var(--line); }
.sq-note text { font-size: 12px; }
.sq-part rect { fill: var(--accent-soft); stroke: none; opacity: .7; }
/* 참여자를 건너는 화살표 글이 생명선에 가리지 않게 글자 둘레를 바탕색으로 */
.sq-msg text, .sq-back text, .sq-fail text, .sq-event text, .sq-evfail text { paint-order: stroke; stroke: var(--code-bg); stroke-width: 6px; stroke-linejoin: round; }
.sq-part text { font-size: 12.5px; font-weight: 600; fill: var(--accent); }
/* 송금 조회 status 꼬리표(BCM 생명선 위) — 진행 중은 강조색 테두리, 끝 단계는 확정 초록·실패 위험색·여럿이면 굵은 테두리 */
.sq-st rect, .sq-key-st { fill: var(--surface); stroke: var(--accent); stroke-width: 1.3; }
.sq-st text { font-family: var(--font-mono); font-size: 11.5px; font-weight: 600; text-anchor: middle; fill: var(--accent); }
.sq-st-ok rect { stroke: var(--ok); stroke-width: 2; } .sq-st-ok text { fill: var(--ok); }
.sq-st-bad rect { stroke: var(--bad); stroke-width: 2; } .sq-st-bad text { fill: var(--bad); }
.sq-st-end rect { stroke: var(--ink); stroke-width: 2; } .sq-st-end text { fill: var(--ink); }
</style>"""


OPERATION_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


def label(tag, ops, op):
    """메뉴·페이지 제목 — 엔드포인트의 summary. 태그에 엔드포인트가 하나뿐이면 태그 이름을 쓴다
    (그런 summary는 '발급 (동기, 멱등)'처럼 태그 이름을 앞에 둔 글이라 혼자서는 뜻이 약하다. summary는 페이지의 엔드포인트 줄에 그대로 나온다)."""
    return tag["name"] if len(ops) == 1 else op["summary"]


def page(doc, group, tag, ops, n, was, feat, codes, visible):
    """엔드포인트 한 페이지 — 머리(묶음 · 태그), 제목, 태그 설명(그 태그의 첫 페이지에만, 다른 페이지는 첫 페이지 링크), 엔드포인트.
    `was`는 예전 태그 단위 주소(api-N) — 그 태그의 첫 페이지가 들고, 옛 링크로 들어오면 이 페이지를 연다."""
    path, method, op = ops[n]
    first = ops[0][2]
    head = ('<section id="op-' + op["operationId"] + '"' + (' data-was="' + was + '"' if n == 0 else "") + ">\n"
            + '<p class="crumb">' + esc(group) + " · " + esc(tag["name"]) + " " + badge(feat) + "</p>\n<h2>" + esc(label(tag, ops, op)) + "</h2>\n")
    if tag.get("description"):
        head += ("".join(t for _, t in blocks(tag["description"])) if n == 0
                 else '<p class="tag-note">' + esc(tag["name"]) + ' 설명은 <a href="#op-' + first["operationId"] + '">'
                 + esc(first["summary"]) + "</a> 페이지 머리에 있습니다.</p>")
    if n == 0:
        head += flow_link(tag["name"], ops)
    return head + operation_html(doc, path, method, op) + errors_html(doc, op, codes, visible) + "\n</section>"


def menu(tag, ops, op, method):
    return ('<li><a href="#op-' + op["operationId"] + '"><span>' + esc(label(tag, ops, op)) + '</span><span class="m m-' + method + '">'
            + method.upper() + "</span></a></li>")


def server_html(doc):
    """공통 페이지 맨 위의 서버 접두 한 줄 — 명세 servers에서(경로는 모두 이 아래). 서버가 하나가 아니면 멈춘다."""
    servers = doc.get("servers") or []
    if len(servers) != 1 or not str(servers[0].get("url") or "").strip():
        raise SystemExit("openapi.yaml servers는 url 하나여야 한다: " + repr(servers))
    return '<p class="server">서버: <code>' + esc(servers[0]["url"]) + "</code></p>\n"


EVENT_TAG = "이벤트 처리 확인"  # 이 태그 바로 앞에 이벤트 페이지를 둔다
EVENT_PAGE = "api-events"


# 이벤트 페이지 맨 위 구성도 — BCM → Kafka → DAW-CORE, 처리 확인은 DAW-CORE → BCM. 토픽·키 글은 asyncapi.yaml에서 읽는다
# status 칸의 "전체 보기" — 같은 x-statusTable을 브라우저 기본 <dialog>로 띄운다(Esc·X·바깥 클릭으로 닫힘)
# 이벤트 칸은 <!-- query --> 구간을 빼고, 송금 조회 칸은 그 구간을 넣고 입금 글을 뺀다
QUERY_PART = re.compile(r"<!-- query -->(.*?)<!-- /query -->\n?", re.S)


def status_button(dialog_id):
    return '<button type="button" class="dlg-open" data-dialog="' + dialog_id + '">전체 보기</button>'


def status_dialog(dialog_id, table):
    return ('<dialog id="' + dialog_id + '" class="dlg" aria-labelledby="' + dialog_id + '-h"><div class="dlg-head">'
            '<h4 id="' + dialog_id + '-h"><code>status</code> 전체</h4>'
            '<form method="dialog"><button class="dlg-x" aria-label="닫기">×</button></form></div>' + table + "</dialog>")


def status_table(text, query):
    return "".join(h for _, h in blocks(QUERY_PART.sub((lambda m: m.group(1).lstrip("\n")) if query else "", text or "")))


DIALOG_SCRIPT = """(function () {
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('button.dlg-open');
    if (b) { var d = document.getElementById(b.getAttribute('data-dialog')); if (d && d.showModal) d.showModal(); return; }
    if (e.target.tagName === 'DIALOG' && e.target.open) e.target.close();  // 바깥(배경) 클릭
  });
})();"""
EVENT_CSS = """<style>
/* status 전체 팝업 — 테마 토큰, 좁은 화면에서도 화면 안에 */
button.dlg-open { font: inherit; font-size: 12.5px; color: var(--accent); background: none; border: 1px solid var(--line); border-radius: 6px; padding: 0 6px; cursor: pointer; }
dialog.dlg { width: min(760px, calc(100vw - 24px)); max-height: calc(100vh - 48px); overflow: auto; background: var(--surface); color: var(--ink); border: 1px solid var(--line); border-radius: 10px; padding: 12px 16px 16px; box-sizing: border-box; }
dialog.dlg::backdrop { background: rgba(0, 0, 0, .45); }
dialog.dlg td code { white-space: nowrap; } dialog.dlg th, dialog.dlg td { word-break: keep-all; overflow-wrap: normal; }
@media (max-width: 600px) { dialog.dlg { padding: 10px 8px 12px; } dialog.dlg th, dialog.dlg td { padding: 6px 4px; } dialog.dlg td code { font-size: 11px; } }
dialog.dlg .dlg-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
dialog.dlg .dlg-head h4 { margin: 0; padding: 0; border: 0; }
dialog.dlg .dlg-x { font: inherit; font-size: 20px; line-height: 1; color: var(--muted); background: none; border: 0; cursor: pointer; padding: 2px 6px; }
/* 이벤트 페이지 구성도(인라인 SVG) — 색은 테마 토큰이라 라이트·다크를 따른다 */
.ev-map { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 8px; overflow-x: auto; margin: 8px 0 4px; }
.ev-map svg { display: block; width: 100%; max-width: var(--w); height: auto; }
.ev-map text { font-family: var(--font-body); font-size: 12.5px; fill: var(--ink); }
.ev-map .box rect { fill: var(--code-bg); stroke: var(--ink); stroke-width: 1.2; }
.ev-map .box .name { font-weight: 700; font-size: 14px; text-anchor: middle; }
.ev-map .box .sub { font-size: 12px; fill: var(--muted); text-anchor: middle; }
.ev-map .box .mono { font-family: var(--font-mono); }
.ev-map .flow line, .ev-map .flow path { stroke: var(--accent); stroke-width: 2; fill: none; }
.ev-map .flow polygon { fill: var(--accent); }
.ev-map .flow text { fill: var(--accent); font-weight: 600; text-anchor: middle; }
.ev-map .ack path { stroke: var(--ink); stroke-width: 1.3; fill: none; }
.ev-map .ack polygon { fill: var(--ink); }
.ev-map .ack text { text-anchor: middle; }
.ev-map .ack .api { fill: var(--accent); text-decoration: underline; font-family: var(--font-mono); }
</style>"""


def event_map(topic, key):
    """구성도 SVG — 상자 폭은 글 길이로(같은 입력이면 같은 바이트)."""
    kafka_lines = [("Kafka", "name"), ("토픽 " + topic, "sub mono"), ("파티션 1 · 키 " + key, "sub")]
    core_lines = [("DAW-CORE", "name")]
    gap, top, h = 210, 30, 86
    w_bcm = 120
    w_kafka = max(240, int(text_w("토픽 " + topic, 12)) + 40)
    w_core = 150
    x_bcm, x_kafka = 20, 20 + w_bcm + gap
    x_core = x_kafka + w_kafka + gap
    width = x_core + w_core + 20
    mid, bottom = top + h // 2, top + h + 54

    def box(x, w, lines):
        n = len(lines)
        ys = [mid - (n - 1) * 10 + 20 * i + 5 for i in range(n)]
        return ('<g class="box"><rect x="' + str(x) + '" y="' + str(top) + '" width="' + str(w) + '" height="' + str(h) + '" rx="8"/>'
                + "".join('<text class="' + c + '" x="' + str(x + w // 2) + '" y="' + str(y) + '">' + esc(t) + "</text>" for (t, c), y in zip(lines, ys))
                + "</g>")

    def arrow(x1, x2, label1, label2):
        return ('<g class="flow"><line x1="' + str(x1) + '" y1="' + str(mid) + '" x2="' + str(x2 - 8) + '" y2="' + str(mid) + '"/>'
                + '<polygon points="' + str(x2) + "," + str(mid) + " " + str(x2 - 10) + "," + str(mid - 5) + " " + str(x2 - 10) + "," + str(mid + 5) + '"/>'
                + '<text x="' + str((x1 + x2) // 2) + '" y="' + str(mid - 22) + '">' + esc(label1) + "</text>"
                + ('<text x="' + str((x1 + x2) // 2) + '" y="' + str(mid - 8) + '">' + esc(label2) + "</text>" if label2 else "") + "</g>")

    cx_core, cx_bcm = x_core + w_core // 2, x_bcm + w_bcm // 2
    ack = ('<g class="ack"><path d="M' + str(cx_core) + "," + str(top + h) + " V" + str(bottom) + " H" + str(cx_bcm) + " V" + str(top + h + 8) + '"/>'
           + '<polygon points="' + str(cx_bcm) + "," + str(top + h) + " " + str(cx_bcm - 5) + "," + str(top + h + 10) + " " + str(cx_bcm + 5) + "," + str(top + h + 10) + '"/>'
           + '<text x="' + str((cx_core + cx_bcm) // 2) + '" y="' + str(bottom - 8) + '">처리 확인 <a href="#op-ackEvent"><tspan class="api">POST /events/{eventId}/ack</tspan></a></text></g>')
    svg = ('<div class="ev-map"><svg viewBox="0 0 ' + str(width) + " " + str(bottom + 16) + '" style="--w:' + str(width) + 'px" role="img" aria-label="BCM이 Kafka로 이벤트를 발행하고 DAW-CORE가 가져가며, 처리 확인은 DAW-CORE가 BCM에 보냄">'
           + box(x_bcm, w_bcm, [("BCM", "name")]) + box(x_kafka, w_kafka, kafka_lines) + box(x_core, w_core, core_lines)
           + arrow(x_bcm + w_bcm, x_kafka, "이벤트 발행", "(같은 송금은 단계 순서대로)")
           + arrow(x_kafka + w_kafka, x_core, "CORE가 가져감(poll)", "")
           + ack + "</svg></div>")
    return svg


def id_lines(kinds):
    """메시지 칸 표 위 id 관계 — (깊이, 글) 줄들과 아래 문단. 송금 글은 송금 종류가, 입금 글은 입금이 실릴 때만.
    `tid` 조회 링크는 그 API가 이 화면에 실릴 때만."""
    deposit = "DEPOSIT" in kinds
    if not any(k != "DEPOSIT" for k in kinds):
        return ([(0, "입금 이동(레그) 하나 = `bcTxId` 하나"), (1, "이벤트 여럿(단계 순서대로, 예: `CONFIRMED` → `FINALIZED`)")]
                if deposit else []), None
    lines = [(0, "`tid` (CORE 거래 id) — 송금 여럿" + (" (입금은 `tid` null)" if deposit else "")),
             (1, "송금 하나 = `externalTxId` 하나 = `bcTxId` 하나 (출금 하나, 또는 내부 이동 요청 하나)"),
             (2, "이벤트 여럿(단계 순서대로, 예: `BROADCAST` → `CONFIRMED` → `FINALIZED`)")]
    note = ("이벤트는 송금(`bcTxId`)마다 따로 옵니다. `tid`로 묶인 송금 전체는 [`GET /transactions?tid=`](#op-listTransfersByTid)로 봅니다."
            if "listTransfersByTid" in SEQ["ops"].values() else "이벤트는 송금(`bcTxId`)마다 따로 옵니다.")
    return lines, note


def id_tree(kinds):
    lines, note = id_lines(kinds)
    out, depth = [], -1
    for d, text in lines:
        out.append("</li>" if d == depth else '<ul class="id-tree">' if depth < 0 else "<ul>")
        out.append("<li>" + inline(text))
        depth = d
    out += ["</li></ul>"] * (depth + 1)
    return "".join(out) + ("<p>" + inline(note) + "</p>" if note else "")


def kind_rules(payload, kind):
    """메시지 스키마 allOf에서 그 kind에만 걸린 조건(if가 kind 하나만 보는 것)의 then.properties."""
    out = {}
    for cond in payload.get("allOf") or []:
        props = ((cond.get("if") or {}).get("properties") or {})
        k = props.get("kind") or {}
        if set(props) == {"kind"} and (k.get("const") == kind or kind in (k.get("enum") or [])):
            out.update((cond.get("then") or {}).get("properties") or {})
    return out


def rule_type(rule, name):
    """kind 조건(then.properties)에서 칸 이름(`legs[].from` 꼴)의 type — 조건이 없으면 None."""
    node = {"properties": rule}
    for part in name.split("."):
        node = (node.get("properties") or {}).get(part[:-2] if part.endswith("[]") else part) or {}
        if part.endswith("[]"):
            node = node.get("items") or {}
    return node.get("type")


def event_rows(adoc, payload, kinds):
    """메시지 칸 표의 행 — 실린 kind들의 조건(allOf)으로 null 허용을 좁힌다. 모든 kind가 실리면 스키마 그대로."""
    rows = field_rows(adoc, payload)
    rules = [kind_rules(payload, k) for k in kinds]
    out = []
    for name, ty, need_text, text in rows:
        base = ty[:-len(" | null")] if ty.endswith(" | null") else None
        if base is not None and rules:
            overrides = [rule_type(rule, name) for rule in rules]
            may_null = any(t is None or t == "null" for t in overrides)
            may_value = any(t != "null" for t in overrides)
            ty = base + " | null" if may_null and may_value else base if may_value else "null"
        out.append((name, ty, need_text, text))
    return out


def kind_statuses(payload, kinds):
    """실린 kind들이 쓰는 status — allOf의 kind별 status enum(스키마 enum 순서)."""
    used = set()
    for k in kinds:
        enum = (kind_rules(payload, k).get("status") or {}).get("enum")
        if not enum:
            raise SystemExit("asyncapi.yaml 메시지 allOf에 kind " + k + "의 status enum이 없다")
        used |= set(enum)
    return [v for v in payload["properties"]["status"]["enum"] if v in used]


def event_section(adoc, feats, group):
    """이벤트 페이지 — 머리(asyncapi info.description), 메시지(채널·키, 칸 표, 예시 모두). 글은 asyncapi.yaml의 것."""
    kinds = [k for f in feats if f["shown"] for k in f["kinds"]]
    msg = resolve(adoc, adoc["components"]["messages"]["BctxEvent"])
    payload = resolve(adoc, msg["payload"])
    rows = []
    table = status_table(adoc["info"].get("x-statusTable"), False) if kinds else ""
    for name, ty, need_text, text in event_rows(adoc, payload, kinds):
        if name == "status" and table:
            text = text.replace("단계.", "\u2063STATUS\u2063", 1)  # 화면엔 단추만
        rows.append((name, ty, need_text, text))
    channel = next(iter(adoc["channels"].values()))
    examples = {e["name"]: {"summary": e.get("summary"), "value": e["payload"]} for e in msg.get("examples") or []
                if (e.get("payload") or {}).get("kind") in kinds}
    head = ('<section id="' + EVENT_PAGE + '">\n<p class="crumb">' + esc(group) + " · 이벤트</p>\n<h2>이벤트</h2>\n"
            + '<p class="src">정본은 <a href="asyncapi.yaml">asyncapi.yaml</a>(AsyncAPI ' + esc(adoc["asyncapi"]) + ")입니다.</p>\n")
    desc = "".join(t for _, t in blocks(adoc["info"].get("description") or ""))
    res = ('<p>토픽 <code>' + esc(channel["address"]) + "</code> · 메시지 키 <code>bcTxId</code></p>" + id_tree(kinds)
           + fields_table("메시지 필드", rows).replace("\u2063STATUS\u2063", status_button("status-dialog"))
           + (status_dialog("status-dialog", table) if table else ""))
    key = msg["bindings"]["kafka"]["key"]["$ref"].rsplit("/", 1)[-1]
    key = key[:1].lower() + key[1:]
    return (head + event_map(channel["address"], key) + part("메시지", "res", res)
            + (part("예시", "res", example_blocks({"examples": examples})) if examples else "") + part("설명", "desc", desc) + "\n</section>")


def loose_keys(doc, node, where, seen=None):
    """응답·이벤트 본문에서 required가 아닌 키 — 참조·배열·oneOf/anyOf·allOf의 참조를 따라간다(if/then 조건은 키를 선언하지 않는다)."""
    seen = set() if seen is None else seen
    if isinstance(node, dict) and "$ref" in node:
        if node["$ref"] in seen:
            return []
        seen = seen | {node["$ref"]}
    node = resolve(doc, node)
    if not isinstance(node, dict):
        return []
    out = []
    required = set(node.get("required") or [])
    for name, prop in (node.get("properties") or {}).items():
        if name not in required:
            out.append(where + "." + name)
        out += loose_keys(doc, prop, where + "." + name, seen)
    if isinstance(node.get("items"), dict):
        out += loose_keys(doc, node["items"], where + "[]", seen)
    for key in ("oneOf", "anyOf"):
        for sub in node.get(key) or []:
            out += loose_keys(doc, sub, where, seen)
    for sub in node.get("allOf") or []:
        if "$ref" in sub:
            out += loose_keys(doc, sub, where, seen)
    return out


def check_keys_present(spec, adoc):
    """응답(성공·오류)과 이벤트의 키는 늘 있다(값이 없으면 null) — required가 아닌 키가 있으면 멈춘다. 요청 본문은 보지 않는다."""
    loose = []
    for path, item in spec["paths"].items():
        for method, op in item.items():
            if method not in ("get", "post", "put", "patch", "delete"):
                continue
            for status, res in (op.get("responses") or {}).items():
                body = ((resolve(spec, res).get("content") or {}).get("application/json") or {}).get("schema")
                if body:
                    loose += loose_keys(spec, body, method.upper() + " " + path + " " + str(status))
    loose += loose_keys(adoc, adoc["components"]["messages"]["BctxEvent"]["payload"], "BctxEvent")
    if loose:
        raise SystemExit("응답·이벤트 키는 늘 있어야 한다(값이 없으면 null) — required에 넣는다: " + ", ".join(sorted(set(loose))))


def render(raw, frame_src, status_raw, seq_raw, async_raw):
    feats = features(status_raw)
    adoc = strip_doc(yaml.safe_load(async_raw), feats)
    SEQ.clear()
    spec = yaml.safe_load(raw)
    check_keys_present(spec, yaml.safe_load(async_raw))  # 기능 거르기 전 명세 전체로
    SEQ.update(doc=yaml.load(seq_raw, Loader=SeqLoader) or {}, ops={})
    check_seqs(SEQ["doc"], spec, {f["id"] for f in feats})  # 기능 거르기 전 명세로 — 숨긴 그림의 API도 본다
    doc = strip_doc(yaml.safe_load(raw), feats)
    digest = hashlib.sha256(raw).hexdigest()
    head_script, fonts, style, theme_script, tooltip_script = frame(frame_src)
    info = doc["info"]
    TERMS.clear()
    TERMS.update(info.get("x-terms") or {})
    _tips[0] = 0

    visible = {f["id"] for f in feats if f["shown"]}
    codes = error_codes(doc)
    toc = ['<li><a href="#api-common">공통</a></li>', '<li><a href="#' + ERROR_PAGE + '">오류 코드</a></li>']
    returned = None  # 실린 API가 돌려주는 오류 본문 — 아래에서 태그를 거른 뒤 채운다
    sections = ['<section id="api-common">\n<h2>공통</h2>\n' + server_html(doc) + feature_note(feats, "tags", "이 화면") + "".join(t for _, t in blocks(info.get("description", "")))
                + "\n</section>", None]
    # 목차는 x-tagGroups의 묶음·순서대로 — 절 id(api-N)는 tags 안의 위치라 묶음을 바꿔도 링크는 그대로다
    tags = doc.get("tags", [])
    at = {tag["name"]: n for n, tag in enumerate(tags)}
    groups = [(g["name"], list(g["tags"])) for g in doc.get("x-tagGroups") or []]
    grouped = [name for _, names in groups for name in names]
    if sorted(grouped) != sorted(at) or len(set(grouped)) != len(grouped):
        raise SystemExit("openapi.yaml x-tagGroups가 태그를 정확히 한 번씩 담지 않는다 — 빠짐 "
                         + str(sorted(set(at) - set(grouped))) + ", 없는 태그·겹침 "
                         + str(sorted({g for g in grouped if g not in at or grouped.count(g) > 1})))
    if EVENT_TAG not in at:
        raise SystemExit("이벤트 페이지를 둘 태그 「" + EVENT_TAG + "」가 openapi.yaml에 없다 — 생성기의 EVENT_TAG를 맞춘다")
    # 태그마다 기능 하나 — 완료 준비됨·완료인 기능의 태그만 싣는다(x-tagGroups 검사는 위에서 전체 명세로)
    owner = owners(feats, "tags", list(at), "openapi.yaml 태그")
    unknown = sorted(set((SEQ["doc"].get("tags") or {})) - set(at))
    if unknown:
        raise SystemExit("sequences.yaml에 openapi.yaml에 없는 태그: " + str(unknown))
    # 엔드포인트마다 operationId(페이지 주소)·summary(메뉴 이름)·태그 하나 — 없으면 멈춘다(OpenApiSpecTest도 검사)
    seen = set()
    for path, item in doc["paths"].items():
        for method, op in item.items():
            if method not in METHODS:
                continue
            where = method.upper() + " " + path
            if not OPERATION_ID.match(op.get("operationId") or "") or op["operationId"] in seen:
                raise SystemExit("operationId가 없거나 겹치거나 주소에 못 쓰는 글자다: " + where + " — 명세에 [A-Za-z][A-Za-z0-9_]* 하나를 넣는다")
            if not (op.get("summary") or "").strip():
                raise SystemExit("summary가 없다: " + where + " — 메뉴 이름이 되므로 명세에 한 줄을 넣는다")
            if len(op.get("tags") or []) != 1:
                raise SystemExit("태그가 하나가 아니다: " + where + " — 메뉴 자리가 하나가 되도록 태그 하나를 둔다")
            seen.add(op["operationId"])
            op_errors(doc, op, codes)  # 싣지 않는 API의 오류 표도 명세와 맞는지 본다
    # 흐름 그림의 API 링크는 이 화면에 실린 엔드포인트로만 — 실린 태그를 먼저 모은다
    shown = [(name, list(operations(doc, name))) for _, names in groups for name in names if owner[name]["shown"]]
    returned = returned_bodies(doc, [op for _, ops in shown for _, _, op in ops]) | returned_bodies(
        doc, [{"responses": {"x": {"$ref": "#/components/responses/" + n}}} for n in COMMON_RESPONSES])
    sections[1] = errors_page(doc, codes, visible, returned)
    SEQ["ops"].update({(method.upper(), path): op["operationId"] for _, ops in shown for path, method, op in ops})
    SEQ["tagops"] = {name: ops[0][2]["operationId"] for name, ops in shown if ops}
    # 흐름은 그 태그가 실리고, feature가 있으면 그 기능도 실릴 때만
    flowing = [(name, ops) for name, ops in shown if ops and name in SEQ["doc"]["tags"]
               and SEQ["doc"]["tags"][name].get("feature") in (None, *visible)]
    SEQ["fids"] = {name: flow_id(ops) for name, ops in flowing}
    flows = [(SEQ["doc"]["tags"][name].get("title") or name, flow_id(ops), flow_section(name, ops)) for name, ops in flowing]
    for name in SEQ["doc"]["tags"]:
        if name not in owner or not owner[name]["shown"]:
            print("흐름 「" + name + "」은 그 태그의 기능을 싣지 않아 빠진다", file=sys.stderr)
    for title, names in groups:
        items = []
        for name in names:
            n, tag = at[name], tags[at[name]]
            ops = list(operations(doc, tag["name"]))
            if not ops or not owner[name]["shown"]:
                continue
            if name == EVENT_TAG and any(k for f in feats if f["shown"] for k in f["kinds"]):  # 실린 이벤트 종류가 있을 때만
                items.append('<li><a href="#' + EVENT_PAGE + '"><span>이벤트</span></a></li>')
                sections.append(event_section(adoc, feats, title))
            # 예전 태그 단위 주소 api-N(tags 안의 위치) — 그 태그의 첫 엔드포인트 페이지가 받는다
            was = "api-" + str(n + 1)
            links = "".join(menu(tag, ops, op, method) for _, method, op in ops)
            # 태그 소제목 없이 한 줄로 — 엔드포인트 수에 따라 소제목이 섞이면 어색하다
            items.append(links)
            sections.extend(page(doc, title, tag, ops, k, was, owner[name], codes, visible) for k in range(len(ops)))
        if items:
            toc.append('<li class="grp"><span class="grp-title">' + esc(title) + "</span><ol>" + "".join(items) + "</ol></li>")

    body = "\n\n".join(sections)
    if "\u2063STATUSQ\u2063" in body:  # 송금 조회 status 칸 — 팝업 하나를 절 밖에 두고 여러 칸이 함께 연다
        no_deposit = [dict(f, shown=f["shown"] and f["id"] != "deposit") for f in feats]
        qdoc = strip_doc(yaml.safe_load(async_raw), no_deposit)
        body = (body.replace("\u2063STATUSQ\u2063", status_button("status-dialog-query"))
                + "\n" + status_dialog("status-dialog-query", status_table(qdoc["info"].get("x-statusTable"), True)))
    index = (
        "<!doctype html>\n<html lang=\"ko\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        "<!-- 생성본 — 손으로 고치지 않는다. docs/api/openapi.yaml을 고친 뒤 docs/api/tools/render_api_html.py로 다시 만든다. -->\n"
        '<meta name="openapi-sha256" content="' + digest + '">\n' + feature_meta(feats, status_raw)
        + "<title>BCM API</title>\n" + head_script + "\n" + fonts + "\n" + style + "\n" + EXTRA_CSS + "\n" + EVENT_CSS + "\n</head>\n<body>\n"
        '<div class="wrap">\n<nav class="toc" aria-label="목차">\n' + TOC_HOME + "\n"
        '<div class="brand">BCM · API 문서</div>\n'
        + TOC_THEME + "\n"
        "<ol>" + "".join(toc) + "</ol>\n</nav>\n\n<main>\n"
        '<p class="src">정본은 <a href="openapi.yaml">openapi.yaml</a>(OpenAPI ' + esc(doc["openapi"]) + ")이고, 이 화면은 그것으로 만든 생성본입니다. · LLM용: <a href=\"llms-full.txt\">llms-full.txt</a></p>\n"
        + body
        + '\n\n<nav class="pager" aria-label="이전·다음 절"></nav>\n'
        + "</main>\n</div>\n"
        "<script>\n" + PAGES_SCRIPT + "\n" + DIALOG_SCRIPT + "\n" + theme_script + "\n</script>\n" + tooltip_script + "\n</body>\n</html>\n"
    )
    if SEQ.get("unlinked"):
        print("흐름 그림의 API 중 이 화면에 싣지 않은 것(링크 없이 글자만): " + ", ".join(sorted(SEQ["unlinked"]))
              + " — 그 기능을 --show에 더한다", file=sys.stderr)
    return (index, flows_page(flows, doc, head_script, fonts, style, theme_script, tooltip_script),
            api_md(doc, adoc, async_raw, feats, groups, at, tags, owner, codes, visible, returned), llms_txt(doc, adoc, feats, groups, at, owner))


def flows_page(flows, doc, head_script, fonts, style, theme_script, tooltip_script):
    """API 흐름 페이지(docs/api/flows.html) — 태그마다 한 절, 넓은 본문. 글은 sequences.yaml의 것."""
    d = SEQ["doc"]
    toc = ['<li><a href="index.html">API 문서</a></li>'] + ['<li><a href="#' + fid + '">' + esc(name) + "</a></li>" for name, fid, _ in flows]
    return (
        "<!doctype html>\n<html lang=\"ko\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        "<!-- 생성본 — 손으로 고치지 않는다. docs/api/sequences.yaml을 고친 뒤 docs/api/tools/render_api_html.py로 다시 만든다. -->\n"
        "<title>" + esc(d["title"]) + "</title>\n" + head_script + "\n" + fonts + "\n" + style + "\n" + EXTRA_CSS + "\n" + FLOW_CSS + "\n</head>\n<body class=\"flows\">\n"
        '<div class="wrap">\n<nav class="toc" aria-label="목차">\n' + TOC_HOME + "\n"
        '<div class="brand">' + esc(d["title"]) + "</div>\n" + TOC_THEME + "\n<ol>" + "".join(toc) + "</ol>\n</nav>\n\n<main>\n"
        + "".join(t for _, t in blocks(d["intro"]))
        + ('<p class="flow-api">' + esc(d["unlinkedNote"]).replace("{apis}", esc(", ".join(sorted(SEQ["unlinked"])))) + "</p>" if SEQ.get("unlinked") else "")
        + "\n" + "\n\n".join(f for _, _, f in flows)
        + "\n</main>\n</div>\n<script>\n" + theme_script + "\n</script>\n" + tooltip_script + "\n</body>\n</html>\n"
    )


# ─── LLM·마크다운판(docs/api/api.md · docs/api/llms.txt) ───────────────────────
# index.html과 같은 명세·같은 기능 거르기·같은 순서(x-tagGroups)로 만든다. 글은 명세의 것 그대로(명세 description은 마크다운),
# 화면용 꾸밈(툴팁·팝업·SVG)은 없다. 사람이 쓴 안내는 openapi info.x-llms에서 읽는다.

MD_LINK = re.compile(r"\]\(#([^)\s]+)\)")


def md_text(text):
    """명세 글 → api.md 글. 문서 안 링크(#…)는 API 문서(index.html)의 그 자리로."""
    return MD_LINK.sub(r"](index.html#\1)", (text or "").rstrip("\n")).strip("\n")


def md_cell(text):
    """표 칸 — 여러 줄 설명은 한 줄로(목록 표시 '- '는 '• ', 들여쓴 하위 항목은 '◦ '), 칸 구분 '|'는 '\\|'."""
    out = []
    for ln in md_text(text).split("\n"):
        m = LIST_ITEM.match(ln)
        if m and m.group(2) == "-":
            out.append(("◦ " if m.group(1) else "• ") + m.group(3).strip())
        elif ln.strip():
            out.append(ln.strip())
    return " ".join(out).replace("|", "\\|")


def md_table(head, rows):
    return ("| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n"
            + "".join("| " + " | ".join(r) + " |\n" for r in rows))


def md_json(value):
    return "```json\n" + json.dumps(value, ensure_ascii=False, indent=2) + "\n```\n"


def md_examples(content):
    """본문 예시 — 단일 `example`은 JSON 하나, 이름 붙은 `examples`는 모두(summary를 앞줄에)."""
    if not content:
        return ""
    if "example" in content:
        return md_json(content["example"])
    return "\n".join("예시 — " + md_cell(ex.get("summary") or name) + "\n\n" + md_json(ex.get("value"))
                     for name, ex in (content.get("examples") or {}).items())


def md_headers(doc, response):
    """응답 헤더 — 공통 `X-Request-Id`(공통 절) 밖의 것만, 설명과 형식 제약."""
    out = []
    for name, h in (response.get("headers") or {}).items():
        if name == "X-Request-Id":
            continue
        h = resolve(doc, h)
        rule = rule_text(doc, h.get("schema") or {})
        out.append("- 헤더 `" + name + "` (" + type_of(doc, h.get("schema") or {}) + "): " + md_text(h.get("description") or "")
                   + (" — " + rule if rule else "") + "\n")
    return "".join(out)


def md_status_examples(with_ex):
    out = []
    for code, r in with_ex:
        content = r["content"]["application/json"]
        if "example" in content:
            items = [(code + " " + (r.get("description") or "").rstrip("."), content["example"])]
        else:
            items = [(code + " · " + (ex.get("summary") or name), ex.get("value")) for name, ex in (content.get("examples") or {}).items()]
        out += ["예시 — " + md_cell(t) + "\n\n" + md_json(v) for t, v in items]
    return "\n".join(out)


def lit(v):
    """값 목록의 한 값 — 문자열은 그대로, 그 밖(null·참거짓·수)은 JSON 표기."""
    return v if isinstance(v, str) else json.dumps(v)


def values_rule(name_values):
    return "형식: 값 " + ", ".join("`" + lit(v) + "`" for v in name_values)


def rule_text(doc, prop):
    """칸의 형식 제약 한 줄 — 패턴·길이·개수·범위(배열이면 항목 패턴도). 명세 스키마에서 그대로."""
    def one(node, items=False):
        node = resolve(doc, node)
        alts = node.get("oneOf") or node.get("anyOf") or []
        branches = [resolve(doc, x) for x in alts if resolve(doc, x).get("type") != "null"]
        or_null = len(branches) == 1 and len(alts) > 1  # 값 | null — 값 목록에 null을 더한다
        node = branches[0] if len(branches) == 1 else node
        out = []
        if "pattern" in node:
            out.append(("항목 " if items else "") + "패턴 `" + node["pattern"] + "`")
        if node.get("enum"):
            vals = list(node["enum"]) + ([None] if or_null and None not in node["enum"] else [])
            out.append(("항목 " if items else "") + "값 " + ", ".join("`" + lit(v) + "`" for v in vals))
        if "const" in node:
            out.append(("항목 " if items else "") + "값 `" + lit(node["const"]) + "`")
        neg = node.get("not") or {}
        if neg.get("enum") or "const" in neg:
            out.append(("항목 " if items else "") + "제외 " + ", ".join("`" + str(v) + "`" for v in (neg.get("enum") or [neg.get("const")])))
        if "pattern" in neg:
            out.append(("항목 " if items else "") + "금지 패턴 `" + neg["pattern"] + "`")
        for lo, hi, what in (("minLength", "maxLength", "길이"), ("minItems", "maxItems", "개수"), ("minimum", "maximum", "범위")):
            if lo in node or hi in node:
                span = (str(node[lo]) + "~" + str(node[hi]) if lo in node and hi in node
                        else "≥ " + str(node[lo]) if lo in node else "≤ " + str(node[hi]))
                out.append(("항목 " if items else "") + what + " " + span)
        types = node.get("type") if isinstance(node.get("type"), list) else [node.get("type")]
        if "array" in types and node.get("items") and not items:
            out += one(node["items"], True)
        return out
    parts = one(prop)
    text = "형식: " + " · ".join(parts) if parts else ""
    # 칸 설명이 참조 스키마의 설명을 가린 경우 — 참조 스키마의 설명(값 목록·새 값 처리 등)을 덧붙인다
    own = (prop.get("description") or "").strip() if isinstance(prop, dict) else ""
    ref = prop if isinstance(prop, dict) and "$ref" in prop else next(
        (x for x in (prop.get("oneOf") or prop.get("anyOf") or []) if isinstance(x, dict) and "$ref" in x), None) if isinstance(prop, dict) else None
    target = (resolve(doc, ref).get("description") or "").strip() if ref else ""
    if target and target != own:
        text += (" · " if text else "") + "스키마 설명: " + target
    return text


def rule_map(doc, schema, prefix=""):
    """field_rows와 같은 칸 이름 → 형식 제약 글."""
    out = {}
    target = resolve(doc, schema)
    for name, prop in (target.get("properties") or {}).items():
        out[prefix + name] = rule_text(doc, prop)
        t = object_branch(doc, prop)
        if t.get("type") == "array" and "properties" in object_branch(doc, t.get("items", {})):
            out.update(rule_map(doc, object_branch(doc, t["items"]), prefix + name + "[]."))
        elif "properties" in t:
            out.update(rule_map(doc, t, prefix + name + "."))
    return out


def md_fields(head, rows, rules=None):
    """칸 표 — index.html과 같은 열(요청은 필수 열이 더 있음), 타입은 type_of 그대로."""
    if not rows:
        return ""
    request = head == "요청 필드"
    return md_table([head, "타입"] + (["필수"] if request else []) + ["설명"],
                    [["`" + n + "`", "`" + ty.replace("|", "\\|") + "`"] + (["Required" if r.startswith("필수") else "Optional"] if request else [])
                     + [md_cell(t + (("\n— " + (rules or {})[n]) if (rules or {}).get(n) else ""))] for n, ty, r, t in rows])


def md_status_table(text, query):
    return md_text(QUERY_PART.sub((lambda m: m.group(1).lstrip("\n")) if query else "", text or "")) + "\n"


def md_request_rules(doc, op):
    rules = {}
    for raw in op.get("parameters", []):
        p = resolve(doc, raw)
        if p["in"] in ("path", "query"):
            rules[p["name"]] = rule_text(doc, p.get("schema", {}))
    body = op.get("requestBody")
    if body:
        rules.update(rule_map(doc, resolve(doc, body)["content"]["application/json"]["schema"]))
    return rules


def md_request_rows(doc, op):
    rows = []
    for raw in op.get("parameters", []):
        p = resolve(doc, raw)
        if p["in"] in ("path", "query"):
            rows.append((p["name"], type_of(doc, p.get("schema", {})), need(bool(p.get("required")), nullable(doc, p.get("schema", {}))),
                         p["description"]))
    body = op.get("requestBody")
    if body:
        rows.extend(field_rows(doc, resolve(doc, body)["content"]["application/json"]["schema"]))
    return rows


def response_data(doc, success):
    """성공 응답 본문 `data`의 칸 스키마(배열이면 항목) — 없으면 None."""
    if not success:
        return None
    data = (resolve(doc, success["content"]["application/json"]["schema"]).get("properties") or {}).get("data")
    if not data:
        return None
    target = resolve(doc, data)
    return target.get("items", {}) if target.get("type") == "array" else target


def md_response_rows(doc, success):
    target = response_data(doc, success)
    return field_rows(doc, target) if target is not None else []


def md_operation(doc, path, method, op, tag, ops, n, codes, qtable, shared):
    """엔드포인트 하나 — index.html 페이지와 같은 순서(태그 설명·흐름 링크·엔드포인트·설명·요청·응답·오류)."""
    query = [resolve(doc, p)["name"] for p in op.get("parameters", []) if resolve(doc, p)["in"] == "query"]
    out = ["### " + label(tag, ops, op) + "\n\n`" + method.upper() + " " + path + ("?" + "&".join(q + "=" for q in query) if query else "")
           + "` — " + op["summary"] + "\n"]
    if tag.get("description"):
        out.append(md_text(tag["description"]) + "\n" if n == 0 else tag["name"] + " 설명은 [" + ops[0][2]["summary"] + "](index.html#op-" + ops[0][2]["operationId"] + ") 머리에 있습니다.\n")
    if n == 0 and flow_href(tag["name"]):
        out.append("[" + SEQ["doc"]["indexLink"] + "](" + flow_href(tag["name"]) + ")\n")
    if (op.get("description") or "").strip():
        out.append("#### 설명\n\n" + md_text(op["description"]) + "\n")
    req = []
    body = op.get("requestBody")
    if body:
        req.append(md_examples(resolve(doc, body)["content"]["application/json"]))
    req.append(md_fields("요청 필드", md_request_rows(doc, op), md_request_rules(doc, op)))
    if body and (resolve(doc, body).get("description") or "").strip():
        req.append(md_text(resolve(doc, body)["description"]) + "\n")
    if with_order(op).strip():
        req.append(md_text(with_order(op)) + "\n")
    req = [x for x in req if x]
    out.append("#### 요청\n\n" + ("\n".join(req) if req else "요청 칸 없음\n"))
    oks = [(str(c), resolve(doc, r)) for c, r in op["responses"].items() if str(c).startswith("2")]
    res = [c + " " + md_text(r.get("description") or "") + "\n" for c, r in oks]
    with_ex = [(c, r) for c, r in oks if first_example((r.get("content") or {}).get("application/json")) is not None]
    if len(with_ex) == 1:
        res.append(md_examples(with_ex[0][1]["content"]["application/json"]))
    elif with_ex:
        res.append(md_status_examples(with_ex))
    rows = md_response_rows(doc, success_body(oks))
    marked = any("⁣STATUSQ⁣" in t for _, _, _, t in rows)  # 송금 조회 status — index.html은 전체 보기 팝업
    target = response_data(doc, success_body(oks))
    res.append(md_fields("응답 필드", [(nm, ty, nd, t.replace("⁣STATUSQ⁣", "송금 단계.")) for nm, ty, nd, t in rows],
                         rule_map(doc, target) if target is not None else None)
               + (cond_lines(doc, target, title="값에 따른 조건") if target is not None else ""))
    if marked:
        res.append("`status` 전체\n\n" + qtable)
    out.append("#### 응답\n\n" + "\n".join(x for x in res if x))
    errs = op_errors(doc, op, codes)
    err = [md_text(op.get("x-errorsDescription") or "") + "\n" if (op.get("x-errorsDescription") or "").strip() else ""]
    if errs:
        err.append(md_table(["HTTP", "code", "details", "언제"],
                            [[str(s), "[`" + c + "`](index.html#err-" + c + ")", md_cell(d), md_cell(w)] for s, c, d, w in errs]))
    # 오류 응답 예시 — 이 API에만 있는 응답은 여기, 공통 응답(components.responses)은 오류 코드 절에 한 번(shared에 모음)
    for status, raw in op["responses"].items():
        if str(status).startswith("2"):
            continue
        if "$ref" in raw:
            shared.setdefault(raw["$ref"].rsplit("/", 1)[-1], str(status))
            continue
        content = (raw.get("content") or {}).get("application/json")
        if content and first_example(content) is not None:
            err.append(md_status_examples([(str(status), raw)]))
        if md_headers(doc, raw):
            err.append(str(status) + " 응답 헤더\n\n" + md_headers(doc, raw))
    err.append(md_text(doc["x-errorCodes"]["common"]) + "\n")
    out.append("#### 오류\n\n" + "\n".join(x for x in err if x))
    return "\n".join(out)


def md_events(adoc, feats):
    """이벤트 — index.html 이벤트 페이지와 같은 글(토픽·키, id 관계, 칸 표, status 표, 예시, 설명)."""
    kinds = [k for f in feats if f["shown"] for k in f["kinds"]]
    msg = resolve(adoc, adoc["components"]["messages"]["BctxEvent"])
    channel = next(iter(adoc["channels"].values()))
    key = msg["bindings"]["kafka"]["key"]["$ref"].rsplit("/", 1)[-1]
    key = key[:1].lower() + key[1:]
    lines, note = id_lines(kinds)
    payload = resolve(adoc, msg["payload"])
    rows = event_rows(adoc, payload, kinds)
    null_only = {n for n, ty, _, _ in rows if ty == "null"}  # 실린 종류에선 늘 null — 값 형식은 싣지 않는다
    out = ["### 이벤트\n\n정본은 [asyncapi.yaml](asyncapi.yaml)(AsyncAPI " + str(adoc["asyncapi"]) + ")입니다.\n",
           "토픽 `" + channel["address"] + "` · 메시지 키 `" + key + "`\n",
           "".join("  " * d + "- " + t + "\n" for d, t in lines), md_text(note) + "\n" if note else "",
           "#### 메시지\n\n" + md_fields("메시지 필드", rows, event_rules(adoc, payload, rows, kinds, null_only))
           + cond_lines(adoc, payload, kinds)]
    if kinds:
        out.append("`status` 전체\n\n" + md_status_table(adoc["info"].get("x-statusTable"), False))
    examples = {e["name"]: {"summary": e.get("summary"), "value": e["payload"]} for e in msg.get("examples") or []
                if (e.get("payload") or {}).get("kind") in kinds}
    if examples:
        out.append("#### 예시\n\n" + md_examples({"examples": examples}))
    out.append("#### 설명\n\n" + md_text(adoc["info"].get("description") or "") + "\n")
    return "\n".join(out)


def event_rules(adoc, payload, rows, kinds, null_only):
    """메시지 칸의 형식 — kind·status 값은 실린 종류의 것만, 실린 종류에서 null을 받지 않는 칸은 값 목록의 null을 뺀다."""
    rules = {n: t for n, t in rule_map(adoc, payload).items() if n not in null_only}
    rules["kind"] = values_rule(kinds)
    rules["status"] = values_rule(kind_statuses(payload, kinds))
    for n, ty, _, _ in rows:
        if n in rules and "null" not in ty.split(" | "):
            rules[n] = rules[n].replace(", `null`", "").replace("`null`, ", "")
    return rules


def cond_words(node):
    """조건의 한 칸 제약 — 타입·값·패턴·개수(명세 그대로)."""
    out = []
    t = node.get("type")
    if t:
        out.append("null" if t == "null" else "타입 " + (t if isinstance(t, str) else " | ".join(t)))
    if "const" in node:
        out.append("= `" + str(node["const"]) + "`")
    if node.get("enum"):
        out.append("∈ " + ", ".join("`" + str(v) + "`" for v in node["enum"]))
    if "const" in (node.get("not") or {}):
        out.append("≠ `" + str(node["not"]["const"]) + "`")
    if "pattern" in node:
        out.append("패턴 `" + node["pattern"] + "`")
    if "minItems" in node:
        out.append("개수 ≥ " + str(node["minItems"]))
    if "maxItems" in node:
        out.append("개수 ≤ " + str(node["maxItems"]))
    return out


def cond_lines(doc, schema, kinds=None, prefix="", title="종류·단계별 조건"):
    """스키마 allOf의 if/then 조건 — 조건마다 한 줄(if의 값 → then의 타입·값·패턴·개수, 명세 그대로). 하위 객체·배열 항목의
    allOf도 칸 이름(`legs[].…`)을 붙여 모은다. kinds가 있으면 `kind` 조건은 그 값들만(이벤트)."""
    def walk(props, pre):
        out = []
        for name, node in props.items():
            words = cond_words(node)
            if words:
                out.append("`" + pre + name + "` " + " ".join(words))
            if (node.get("items") or {}).get("properties"):
                out += walk(node["items"]["properties"], pre + name + "[].")
        return out

    def values(node):
        return [node["const"]] if "const" in node else list(node.get("enum") or [])

    def collect(node, pre, seen):
        node = object_branch(doc, node)
        if id(node) in seen:
            return []
        seen = seen | {id(node)}
        lines = []
        for cond in node.get("allOf") or []:
            when = (cond.get("if") or {}).get("properties") or {}
            heads = []
            for key, v in when.items():
                vals = values(v)
                if key == "kind" and kinds is not None:
                    vals = [x for x in vals if x in kinds]
                    if not vals:
                        break
                heads.append("`" + pre + key + "` = " + "·".join("`" + str(x) + "`" for x in vals))
            else:
                lines.append("- " + ", ".join(heads) + ": " + "; ".join(walk((cond.get("then") or {}).get("properties") or {}, pre)) + "\n")
        for name, prop in (node.get("properties") or {}).items():
            t = object_branch(doc, prop)
            if "array" in (t.get("type") if isinstance(t.get("type"), list) else [t.get("type")]) and t.get("items"):
                lines += collect(t["items"], pre + name + "[].", seen)
            elif "properties" in t:
                lines += collect(t, pre + name + ".", seen)
        return lines

    lines = collect(schema, prefix, frozenset())
    return ("\n**" + title + "**(스키마 allOf)\n\n" + "".join(lines)) if lines else ""


def md_error_details(doc, codes, visible, used=None, bodies=None):
    """오류 본문 스키마마다 `details`의 칸 — 타입·필수·설명·형식(실리는 코드만). details가 null뿐인 본문은 뺀다."""
    out = []
    shown = {c for c, _, _, _ in error_page_rows(doc, codes, visible, bodies if bodies is not None else set(doc["components"]["schemas"]))}
    for name, body in doc["components"]["schemas"].items():
        code = ((((body.get("properties") or {}).get("error") or {}).get("properties") or {}).get("code") or {}).get("const")
        if code not in shown or (bodies is not None and name not in bodies):
            continue
        details = resolve(doc, body["properties"]["error"]["properties"].get("details") or {})
        if details.get("type") == "null" or not details:
            continue
        arr = details.get("type") == "array"
        item = resolve(doc, details["items"]) if arr else details
        pre = "details[]." if arr else "details."
        req = set(item.get("required") or [])
        rows = [("details", type_of(doc, details), "", md_text(body.get("description") or "") or codes[code]["meaning"])] + [
            (pre + k, type_of(doc, v), need(k in req, nullable(doc, v)), ("필수" if k in req else "선택") + ((". " + v["description"]) if v.get("description") else ""))
            for k, v in (item.get("properties") or {}).items()]  # details 칸은 설명이 없을 수 있다 — 필수 여부를 글로
        rules = {"details": rule_text(doc, details)}
        rules.update(rule_map(doc, item, pre))
        for key in ("reason", "resource"):  # 공용 본문의 사유 값 — 실린 API의 x-errors에 나오는 값만
            vals = (used or {}).get((code, key))
            enum = ((item.get("properties") or {}).get(key) or {}).get("enum")
            if enum and vals is not None:
                rules[pre + key] = values_rule([v for v in enum if v in vals])
        out.append("`" + name + "` (`" + code + "`)\n\n" + md_fields("칸", rows, rules))
    return ("\n**오류 `details` 칸**\n\n" + "\n".join(out)) if out else ""


def api_md(doc, adoc, async_raw, feats, groups, at, tags, owner, codes, visible, returned):
    """docs/api/api.md — 전체 계약의 마크다운판. 순서·묶음은 index.html 목차와 같다."""
    info = doc["info"]
    out = ["# " + info["title"] + "\n\n정본은 [openapi.yaml](openapi.yaml)(OpenAPI " + str(doc["openapi"])
           + ")이고, 이 문서는 그것으로 만든 생성본입니다. 손으로 고치지 않습니다.\n",
           "## 공통\n\n서버: `" + doc["servers"][0]["url"] + "`\n\n" + md_text(info.get("description") or "") + "\n"]
    if info.get("x-terms"):
        out.append("**용어**\n\n" + "".join("- " + t + ": " + md_text(n) + "\n" for t, n in info["x-terms"].items()))
    spec = doc["x-errorCodes"]
    errors_at = len(out)
    no_deposit = [dict(f, shown=f["shown"] and f["id"] != "deposit") for f in feats]
    qtable = md_status_table(strip_doc(yaml.safe_load(async_raw), no_deposit)["info"].get("x-statusTable"), True)
    shared = {}
    used = {}  # (code, reason|resource) → 실린 API의 x-errors에 나오는 값
    bodies = returned  # 실린 API가 돌려주는 오류 본문 스키마 이름
    for _, names in groups:
        for name in names:
            if owner[name]["shown"]:
                for _, _, op in operations(doc, name):
                    for e in op.get("x-errors") or []:
                        for key in ("reason", "resource"):
                            if key in e:
                                used.setdefault((e["code"], key), set()).add(e[key])
    for title, names in groups:
        items = []
        for name in names:
            tag = tags[at[name]]
            ops = list(operations(doc, name))
            if not ops or not owner[name]["shown"]:
                continue
            if name == EVENT_TAG and any(k for f in feats if f["shown"] for k in f["kinds"]):
                items.append(md_events(adoc, feats))
            items += [md_operation(doc, path, method, op, tag, ops, k, codes, qtable, shared) for k, (path, method, op) in enumerate(ops)]
        if items:
            out.append("## " + title + "\n\n" + "\n".join(items))
    # 오류 코드 절 — 표, 글, 실린 API가 쓰는 공통 오류 응답의 예시(처음 쓰인 순서)
    examples = []
    for name, st in shared.items():
        resp = resolve(doc, {"$ref": "#/components/responses/" + name})
        if first_example((resp.get("content") or {}).get("application/json")) is not None:
            examples.append(md_status_examples([(st + " `" + name + "`", resp)]))
        if md_headers(doc, resp):
            examples.append(st + " `" + name + "` 응답 헤더\n\n" + md_headers(doc, resp))
    out.insert(errors_at, "## 오류 코드\n\n" + md_text(spec.get("description") or "") + "\n\n"
               + md_table(["code", "HTTP", "뜻", "details"], [["`" + c + "`", str(st), md_cell(m), md_cell(sh)]
                                                          for c, st, m, sh in error_page_rows(doc, codes, visible, returned)])
               + ("\n" + md_text(spec.get("notes")) + "\n" if (spec.get("notes") or "").strip() else "")
               + md_error_details(doc, codes, visible, used, bodies)
               + ("\n**공통 오류 응답 예시**\n\n" + "\n".join(examples) if examples else ""))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).rstrip("\n") + "\n"


def llms_txt(doc, adoc, feats, groups, at, owner):
    """docs/api/llms.txt — llms.txt 관례(# 제목, > 요약, 절·링크). 안내 글은 info.x-llms, 목록은 명세에서."""
    x = doc["info"].get("x-llms") or {}
    for k in ("summary", "order", "docs"):
        if not x.get(k):
            raise SystemExit("openapi.yaml info.x-llms." + k + "가 없다 — llms.txt의 요약·연동 순서·문서 링크 설명을 둔다")
    out = ["# " + doc["info"]["title"] + "\n", "> " + x["summary"].strip() + "\n", "## 연동 순서\n", x["order"].strip() + "\n",
           "## 문서\n", "".join("- [" + f + "](" + f + "): " + t + "\n" for f, t in x["docs"].items())]
    flows = [(SEQ["doc"]["tags"][k].get("title") or k, fid) for k, fid in (SEQ.get("fids") or {}).items()]  # 흐름 페이지와 같은 순서
    if flows:
        out.append("## 흐름\n\n" + "".join("- [" + t + "](flows.html#" + f + ")\n" for t, f in flows))
    out.append("## API\n")
    for title, names in groups:
        lines = ["- `" + method.upper() + " " + path + "` — " + op["summary"] + "\n"
                 for name in names if owner[name]["shown"] for path, method, op in operations(doc, name)]
        if lines:
            out.append("### " + title + "\n\n" + "".join(lines))
    kinds = [k for f in feats if f["shown"] for k in f["kinds"]]
    if kinds and owner[EVENT_TAG]["shown"]:  # api.md에 이벤트 절이 실릴 때만(처리 확인 태그가 실리고 이벤트 종류가 있음) — status는 그 종류들이 쓰는 단계
        payload = resolve(adoc, resolve(adoc, adoc["components"]["messages"]["BctxEvent"])["payload"])
        channel = next(iter(adoc["channels"].values()))
        out.append("## 이벤트\n\n- 토픽: `" + channel["address"] + "`\n- `kind`: " + ", ".join("`" + k + "`" for k in kinds)
                   + "\n- `status`: " + ", ".join("`" + v + "`" for v in kind_statuses(payload, kinds)) + "\n")
    return "\n".join(out).rstrip("\n") + "\n"


def main():
    # --out=DIR이면 생성본을 그 폴더에 쓴다(빌드 검사가 저장소의 생성본과 비교 — 작업 트리는 바꾸지 않는다)
    out_dir = next((Path(a[len("--out="):]) for a in sys.argv[1:] if a.startswith("--out=")), None)
    targets = [out_dir / t.name if out_dir else t for t in (OUT, FLOWS, APIMD, LLMS)]
    targets += [out_dir / LLMS_FULL.name if out_dir else LLMS_FULL, out_dir / "share-index.html" if out_dir else SHARE]
    out, flows_out = targets[:2]
    raw = SPEC.read_bytes()
    made = render(raw, FRAME.read_text(encoding="utf-8"), STATUS.read_bytes(), SEQS.read_bytes(), ASYNC.read_bytes())
    full = made[3].rstrip("\n") + "\n\n---\n\n아래는 api.md 전문(전체 계약)입니다.\n\n" + made[2]
    # 첫 화면의 복사·내려받기는 file://에서도 되게 llms-full.txt 전문을 페이지에 넣는다(숨은 textarea, 첫 줄바꿈은 HTML이 버린다)
    made = (*made, full, SHARE_TPL.read_text(encoding="utf-8").replace("{{LLMS_TEXT}}", html.escape(full, quote=False)))
    for path, text in zip(targets, made):
        path.write_text(text, encoding="utf-8")
    page, flows = made[:2]
    print(flows_out, len(flows.encode("utf-8")), "bytes")
    print(out, len(page.encode("utf-8")), "bytes, openapi.yaml sha256", hashlib.sha256(raw).hexdigest()[:16])


if __name__ == "__main__":
    sys.exit(main())
