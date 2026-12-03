#!/usr/bin/env python3
"""BCM 테이블 관계도(끌어 옮기기·강조·거르기·MD 내보내기) — docs/design/tables.html을 만든다. BCM 전체에 하나, 기능이 더해지면 여기에 더한다.
실행: python3 docs/design/tools/render_tables.py  ·  대조: python3 docs/design/tools/check_tables.py"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tables_data import INFO, MD, ORDER, ROOT, TABLES, clean  # noqa: E402

KO = {
    "bcm_acnt_m": "계정기본", "bcm_acnt_addr_m": "계정주소기본", "bcm_stck_m": "주소재고기본",
    "bcm_stck_cmps_l": "재고구성내역", "bcm_stck_bat_m": "bulk묶음기본", "bcm_acnt_rsrc_m": "계정자원기본",
    "bcm_ntwk_rsrc_m": "네트워크자원기본", "bcm_ast_rsrc_m": "자산자원기본", "bcm_vndr_call_l": "벤더호출내역",
    "bcm_vndr_rsp_l": "벤더응답내역", "bcm_pblc_ast_m": "공개자산기본", "bcm_prvd_bndg_m": "연결환경기본",
}
GROUP_KEY = {"계정": "acct", "주소 재고": "stock", "벤더 자원": "rsrc", "주소": "addr", "벤더 호출": "call", "기타": "etc"}
PK = {
    "bcm_acnt_m": ["acnt_id"], "bcm_acnt_addr_m": ["acnt_id", "ntwk_cd"], "bcm_stck_m": ["stck_no"], "bcm_stck_cmps_l": ["stck_no", "ntwk_cd", "tkn_smbl"],
    "bcm_stck_bat_m": ["bat_id"], "bcm_acnt_rsrc_m": ["rsrc_id"], "bcm_ntwk_rsrc_m": ["stck_no", "ntwk_cd"],
    "bcm_ast_rsrc_m": ["stck_no", "ntwk_cd", "tkn_smbl"], "bcm_vndr_call_l": ["call_id"], "bcm_vndr_rsp_l": ["rsp_id"],
    "bcm_pblc_ast_m": ["ntwk_cd", "tkn_smbl"],
    "bcm_prvd_bndg_m": ["bndg_no"],
}
# (자식, 부모, 자식 FK 칼럼, 소유=실선, 라벨)
EDGES = [
    ("bcm_acnt_addr_m", "bcm_acnt_m", ["acnt_id"], True, "acnt_id"),
    ("bcm_acnt_addr_m", "bcm_ntwk_rsrc_m", ["stck_no", "ntwk_cd", "wllt_addr"], False, "출처(stck_no, ntwk_cd, wllt_addr)"),
    ("bcm_stck_cmps_l", "bcm_stck_m", ["stck_no"], True, "stck_no"),
    ("bcm_acnt_rsrc_m", "bcm_stck_m", ["stck_no"], True, "stck_no"),
    ("bcm_ntwk_rsrc_m", "bcm_acnt_rsrc_m", ["acnt_rsrc_id", "stck_no"], True, "(acnt_rsrc_id, stck_no)"),
    ("bcm_ast_rsrc_m", "bcm_ntwk_rsrc_m", ["stck_no", "ntwk_cd"], True, "(stck_no, ntwk_cd)"),
    ("bcm_vndr_rsp_l", "bcm_vndr_call_l", ["call_id"], True, "call_id"),
    ("bcm_vndr_call_l", "bcm_stck_m", ["stck_no"], False, "stck_no"),
    ("bcm_vndr_call_l", "bcm_stck_bat_m", ["bat_id"], False, "bat_id"),
    ("bcm_vndr_call_l", "bcm_vndr_call_l", ["ref_call_id"], False, "ref_call_id"),
    ("bcm_stck_bat_m", "bcm_stck_m", [], False, "같은 bat_grp_no(FK 없음)"),
]
POS = {
    "bcm_acnt_m": (40, 70), "bcm_pblc_ast_m": (40, 290), "bcm_prvd_bndg_m": (40, 440),
    "bcm_stck_m": (350, 70), "bcm_stck_cmps_l": (350, 340), "bcm_stck_bat_m": (350, 490),
    "bcm_acnt_rsrc_m": (660, 70), "bcm_ntwk_rsrc_m": (660, 260), "bcm_ast_rsrc_m": (660, 460), "bcm_acnt_addr_m": (660, 660),
    "bcm_vndr_call_l": (970, 70), "bcm_vndr_rsp_l": (970, 400),
}
APPS = ["bcm-api", "bcm-scheduler", "bcm-relay", "bcm-executor"]


def apps_of(n):
    i = INFO[n]
    txt = i["write"] + " " + (i["write"] if i["read"] == "같음" else i["read"])
    return [a for a in APPS if a in txt]


def short(m):
    s = clean(m)
    s = re.sub(r"^PK(\(\d\))?(,\s*)?", "", s)
    s = re.sub(r",?\s*FK `?bcm_[a-z_]+`?", "", s)
    s = re.sub(r",\s*PK$", "", s)
    s = re.split(r" — |\. |\(", s)[0].strip(" ,")
    s = re.sub(r",\s*PK$", "", s)
    s = s.replace("`", "")
    return s[:26] + ("…" if len(s) > 26 else "")


def fk_cols(n):
    cs = set()
    for c, p, cols, _o, _l in EDGES:
        if c == n:
            cs.update(cols)
    return cs


data = []
for n in ORDER:
    rows = []
    for r in TABLES[n]:
        names = re.findall(r"`([a-z_]+)`", r[0])
        for nm in names:
            rows.append({"n": nm, "t": re.sub(r"`", "", r[1]), "null": r[2],
                         "s": short(r[3]), "m": clean(r[3]).replace("`", ""),
                         "pk": nm in PK[n], "fk": nm in fk_cols(n)})
    i = INFO[n]
    data.append({
        "id": n, "ko": KO[n], "title": i["title"], "g": GROUP_KEY[i["group"]], "gname": i["group"],
        "x": POS[n][0], "y": POS[n][1], "cols": rows,
        "purpose": clean(i["purpose"]).replace("`", ""), "without": clean(i["without"]).replace("`", ""), "keys": [k.replace("`", "") for k in i["keys"]],
        "write": i["write"], "read": i["read"], "apps": apps_of(n),
        "ex": {"cap": clean(i["ex"]["cap"]).replace("`", ""), "hd": i["ex"]["hd"], "rows": [[x.replace("`", "") for x in r] for r in i["ex"]["rows"]]},
    })
edges = [{"c": c, "p": p, "own": o, "label": l} for c, p, _cols, o, l in EDGES]

# 기능별 표 — account.md 5절 "기능별 표" 표가 정본
FEAT_DESC = {
    "계정 만들기": "DAW-CORE 요청으로 고객·은행 계정을 하나 만든다. 같은 요청은 같은 계정을 돌려준다.",
    "주소 발급(고객·은행)": "계정에 미리 만들어 둔 재고 하나를 연결하고 그 주소를 돌려준다. 벤더는 부르지 않는다.",
    "재고 채우기": "scheduler가 벤더에 지갑을 미리 만들어 재고를 목표 수까지 채운다.",
    "새 체인·자산 더하기": "구성에 새 네트워크·자산을 넣으면 READY·ASSIGNED 재고에 빠진 자원을 보강하고, 준비된 조합마다 공개 목록에 올린다.",
    "자산 목록 조회": "DAW-CORE가 쓸 수 있는 (네트워크, 자산) 목록을 본다.",
}
_acc = MD
_ft = _acc[_acc.index("기능별 표 — "):]
_fl = _ft[_ft.index("\n\n흐름 — ") + 2: _ft.index("\n### 5.1 ")]
_ft = _ft[: _ft.index("\n\n흐름 — ")]
FEATS = []
for ln in _ft.splitlines():
    m = re.match(r"\| ([^|`]+?) \| (`.+`) \|$", ln)
    if m:
        ts = re.findall(r"`(bcm_[a-z_]+)`", m.group(2))
        assert all(t in KO for t in ts), ts
        FEATS.append({"name": m.group(1), "desc": FEAT_DESC[m.group(1)], "tables": ts})
assert [f["name"] for f in FEATS] == list(FEAT_DESC), FEATS


def flow_html(t):
    """단계 한 줄 → HTML. 그 기능의 표 이름은 표 상세로 가는 링크."""
    t = html.escape(t)
    return re.sub(r"`([^`]+)`", lambda m: (f'<a href="#" data-pick="{m.group(1)}"><code>{m.group(1)}</code></a>'
                                           if m.group(1) in KO else f"<code>{m.group(1)}</code>"), t)


def step_html(t):
    """단계 한 줄(하는 일 → 쓰거나 읽는 표)을 제목 줄과 내용 줄로. 글자는 그대로 두고 첫 화살표에서만 나눈다."""
    head, sep, body = t.partition(" → ")
    if not sep:
        return f'<span class="det">{flow_html(t)}</span>'
    m = re.match(r"^([^(]+)(\(.+\))$", head)
    title, note = (m.group(1), m.group(2)) if m else (head, "")
    return (f'<b class="act">{flow_html(title)}</b>' + (f'<span class="cond">{flow_html(note)}</span>' if note else "")
            + f'<span class="det">{flow_html(body)}</span>')


# 흐름 — account.md "흐름 —" 아래 기능마다 번호 단계와 갈림(정본은 account.md 하나)
_byname = {f["name"]: f for f in FEATS}
_cur = None
for ln in _fl.splitlines()[1:]:
    m = re.match(r"^(\S.*?) — (.+)$", ln)
    if m and m.group(1) in _byname:
        _cur = _byname[m.group(1)]
        _cur.update(src=flow_html(m.group(2)), steps=[], forks=[], first={}, chunks=[], what="", why="", ex="")
        continue
    m = re.match(r"^- (무엇|왜|예)(\(.*?\))?: (.+)$", ln)
    if m:
        _cur[{"무엇": "what", "왜": "why", "예": "ex"}[m.group(1)]] = flow_html((m.group(2) or "") + " " + m.group(3)).strip()
        continue
    if ln.startswith("| 덩어리 |") or ln.startswith("|---") or ln == "세부 단계":
        continue
    m = re.match(r"^\| (([①-⑨]) .+?) \| (.+?) \| (.+?) \| (.+?) \|$", ln)
    if m:
        _cur["chunks"].append({"name": html.escape(m.group(1)), "do": flow_html(m.group(3)),
                               "tables": [flow_html(x) for x in m.group(4).split("<br>")], "steps": m.group(5)})
        _cur["chunk_tables"] = _cur.get("chunk_tables", []) + [(m.group(2), m.group(5), re.findall(r"`(bcm_[a-z_]+)`", m.group(4)))]
        continue
    m = re.match(r"^(\d+)\. (.+)$", ln)
    if m:
        assert _cur and int(m.group(1)) == len(_cur["steps"]) + 1, ln
        _cur["steps"].append(step_html(m.group(2)))
        _cur["step_tables"] = _cur.get("step_tables", []) + [re.findall(r"`(bcm_[a-z_]+)`", m.group(2))]
        continue
    m = re.match(r"^- 갈림: (.+)$", ln)
    if m:
        _cur["forks"].append(flow_html(m.group(1)))
        continue
    assert not ln.strip(), ln
for f in FEATS:
    assert f.get("steps") and f["chunks"] and f["what"] and f["why"], f["name"]
    # 배지 = 그 표가 처음 나오는 세부 단계의 덩어리. 덩어리 표 칸은 그 덩어리 세부 단계의 표와 같아야 한다
    covered = []
    for mark, rng, tbs in f.pop("chunk_tables"):
        a, _, b = rng.partition("~")
        nums = range(int(a), int(b or a) + 1)
        covered += nums
        used = {t for i in nums for t in f["step_tables"][i - 1] if t in f["tables"]}
        assert used == set(tbs), (f["name"], mark, "세부에만", used - set(tbs), "덩어리에만", set(tbs) - used)
        for i in nums:
            for t in f["step_tables"][i - 1]:
                if t in f["tables"] and (t not in f["first"] or f["first"][t][1] > i):
                    f["first"][t] = (mark, i)
    assert covered == list(range(1, len(f["steps"]) + 1)), (f["name"], covered)
    assert set(f["first"]) == set(f["tables"]), (f["name"], set(f["tables"]) - set(f["first"]))
    f["first"] = {t: v[0] for t, v in f["first"].items()}
    del f["step_tables"]

GROUPS = [("acct", "계정"), ("stock", "주소 재고"), ("rsrc", "벤더 자원"), ("addr", "주소"), ("call", "벤더 호출"), ("etc", "기타")]

CSS = r"""
:root{--bg:#ffffff;--fg:#1f2328;--muted:#59636e;--line:#d1d9e0;--panel:#f6f8fa;--node:#ffffff;--code:#eff1f3;--accent:#0969da;--edge:#8c959f;--hl:#bf3989;
--acct:#0969da;--acct-bg:#ddf4ff;--stock:#1a7f37;--stock-bg:#dafbe1;--rsrc:#8250df;--rsrc-bg:#fbefff;--addr:#1b7c83;--addr-bg:#d8f3f6;--call:#bc4c00;--call-bg:#fff1e5;--etc:#59636e;--etc-bg:#f6f8fa}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0d1117;--fg:#e6edf3;--muted:#9198a1;--line:#3d444d;--panel:#151b23;--node:#0d1117;--code:#262c36;--accent:#4493f8;--edge:#6e7681;--hl:#db61a2;
--acct:#4493f8;--acct-bg:#0c2d6b55;--stock:#3fb950;--stock-bg:#0f3a1a55;--rsrc:#ab7df8;--rsrc-bg:#3c1e7055;--addr:#39c5cf;--addr-bg:#0b3a3f55;--call:#f0883e;--call-bg:#5a1e0255;--etc:#9198a1;--etc-bg:#21262d88}}
:root[data-theme="dark"]{--bg:#0d1117;--fg:#e6edf3;--muted:#9198a1;--line:#3d444d;--panel:#151b23;--node:#0d1117;--code:#262c36;--accent:#4493f8;--edge:#6e7681;--hl:#db61a2;
--acct:#4493f8;--acct-bg:#0c2d6b55;--stock:#3fb950;--stock-bg:#0f3a1a55;--rsrc:#ab7df8;--rsrc-bg:#3c1e7055;--addr:#39c5cf;--addr-bg:#0b3a3f55;--call:#f0883e;--call-bg:#5a1e0255;--etc:#9198a1;--etc-bg:#21262d88}
*{box-sizing:border-box}
html,body{height:100%}body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;display:flex;flex-direction:column;overflow:hidden}
header{flex:none;background:var(--bg);border-bottom:1px solid var(--line);padding:8px 16px}.view{flex:1;min-height:0;position:relative}
.tabs{display:flex;flex-wrap:wrap;gap:4px;margin-top:8px;border-top:1px solid var(--line);padding-top:8px}
button.tab{border-radius:6px}button.tab.on{background:var(--fg);border-color:var(--fg);color:var(--bg)}button.tab.todo{border-color:var(--hl);color:var(--hl);font-weight:700}button.tab.todo.on{background:var(--hl);color:#fff}
.pane{position:absolute;inset:0;overflow:auto}.pane[hidden],.main[hidden]{display:none}.pane .fold{max-width:1100px;margin:0 auto;padding:12px 20px 40px}.pane h2{font-size:18px}
.top{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px}.top a.home{color:var(--accent);font-weight:600;text-decoration:none;white-space:nowrap}.top a.home:hover{text-decoration:underline}
h1{font:700 16px ui-monospace,SFMono-Regular,Menlo,monospace;margin:0;color:var(--accent)}
.canon,.legend{color:var(--muted);font-size:12px}
.legend i{display:inline-block;width:26px;border-top:2px solid var(--edge);vertical-align:middle;margin:0 4px}
.legend i.d{border-top-style:dashed}.row2{margin-top:4px}
.btns{margin-left:auto;display:flex;gap:6px;align-items:center;flex-wrap:wrap}.theme-seg{display:inline-flex;gap:2px;background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:3px}.theme-seg button{font:inherit;font-size:12.5px;border:0;border-radius:6px;padding:3px 10px;background:none;color:var(--muted);cursor:pointer}.theme-seg button[aria-pressed="true"]{background:var(--accent);color:var(--bg);font-weight:600}.theme-seg button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
button{font:inherit;font-size:12px;color:var(--fg);background:var(--panel);border:1px solid var(--line);border-radius:999px;padding:3px 12px;cursor:pointer}
button.on{background:var(--accent);border-color:var(--accent);color:#fff}
.row{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-top:8px}
.row>span{color:var(--muted);font-size:12px;width:40px}
.main{position:absolute;inset:0;display:grid;grid-template-columns:minmax(0,1fr) 6px var(--pw,clamp(480px,38vw,60vw))}
.grip{cursor:col-resize;background:var(--line)}.grip:hover{background:var(--accent)}
.zoom{position:absolute;right:12px;bottom:12px;z-index:3;display:flex;gap:4px}.zoom button{border-radius:6px;padding:3px 10px;background:var(--bg)}
.stage{position:relative;overflow:hidden;cursor:move;touch-action:none}
.canvas{position:absolute;left:0;top:0;transform-origin:0 0}
svg.edges{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;overflow:visible}
.gbox{position:absolute;border:1px dashed var(--line);border-radius:12px}
.gbox b{position:absolute;top:-11px;left:12px;font-size:11px;padding:1px 8px;border-radius:999px;color:#fff}
.node{position:absolute;width:270px;background:var(--node);border:1.5px solid var(--line);border-radius:8px;cursor:grab;user-select:none;box-shadow:0 1px 3px #0001;touch-action:none}
.node .hd{padding:6px 10px;border-radius:7px 7px 0 0;display:flex;justify-content:space-between;align-items:center}
.node .nm{font:700 12.5px ui-monospace,SFMono-Regular,Menlo,monospace;flex:1;min-width:0}
.node .sfx{font:11px ui-monospace,monospace;color:var(--muted)}
.node .ko{padding:4px 10px 2px;font-weight:700;font-size:12.5px}
.node .ko small{color:var(--muted);font-weight:400}
.node ul{list-style:none;margin:0;padding:2px 10px 8px}
.node li{display:grid;grid-template-columns:44px 1fr auto;gap:4px;font-size:11.5px;line-height:18px;white-space:nowrap}
.node li .c{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;overflow:hidden;text-overflow:ellipsis}
.node li .k{display:flex;gap:2px}
.node li .s{color:var(--muted);font-size:10.5px;overflow:hidden;text-overflow:ellipsis;max-width:120px}
.tag{font:700 9px/14px sans-serif;padding:0 3px;border-radius:3px;color:#fff}
.tag.pk{background:#bf8700}.tag.fk{background:var(--accent)}
.node.acct{border-color:var(--acct)}.node.acct .hd{background:var(--acct-bg)}
.node.stock{border-color:var(--stock)}.node.stock .hd{background:var(--stock-bg)}
.node.rsrc{border-color:var(--rsrc)}.node.rsrc .hd{background:var(--rsrc-bg)}
.node.addr{border-color:var(--addr)}.node.addr .hd{background:var(--addr-bg)}
.node.call{border-color:var(--call)}.node.call .hd{background:var(--call-bg)}
.node.etc{border-color:var(--etc)}.node.etc .hd{background:var(--etc-bg)}
.node.sel{outline:3px solid var(--hl);outline-offset:1px}
.node.dim,.edge.dim{opacity:.18}
.node.hide,.gbox.hide{display:none}
.edge{stroke:var(--edge);stroke-width:1.5;fill:none}.edge.ref{stroke-dasharray:6 4}
.edge.hl{stroke:var(--hl);stroke-width:2.4}
.hit{stroke:transparent;stroke-width:12;fill:none;pointer-events:stroke;cursor:help}.elab{display:none;font-size:11.5px;fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4px;font-weight:600}.eg:hover .elab{display:block}.eg:hover .edge{stroke:var(--hl);stroke-width:2.4}
.elab.hl{fill:var(--hl)}
.arrow{fill:var(--edge)}
.node .step{display:inline-flex;align-items:center;justify-content:center;min-width:20px;height:20px;padding:0 5px;margin-right:6px;border-radius:999px;background:var(--hl);color:var(--node);font-size:11.5px;font-weight:700}.node .step[hidden]{display:none}
aside a{color:var(--accent);text-decoration:none}aside a:hover{text-decoration:underline}
aside a[data-pick] code{color:var(--fg);border-bottom:1px dashed var(--muted)}aside a[data-pick]:hover{text-decoration:none}aside a[data-pick]:hover code{color:var(--accent);border-bottom-color:var(--accent)}
aside table.chunks{width:100%;border-collapse:collapse;margin:10px 0;font-size:12.5px}aside table.chunks th,aside table.chunks td{border:1px solid var(--line);padding:5px 7px;vertical-align:top;text-align:left;font-family:inherit;white-space:normal}aside table.chunks th{background:var(--bg);color:var(--muted)}aside table.chunks td:first-child,aside table.chunks td:nth-child(3){white-space:nowrap;overflow-wrap:normal}aside table.chunks code{overflow-wrap:normal}aside table.chunks .sn{color:var(--muted);font-size:11.5px;font-weight:400}aside p.fw{margin:6px 0;line-height:1.65}aside details.flowd{margin:10px 0;border:1px solid var(--line);border-radius:6px;padding:6px 10px;background:var(--bg)}aside details.flowd summary{cursor:pointer;font-weight:600}
aside ol.flow{list-style:none;counter-reset:st;padding:0;margin:8px 0}
aside ol.flow li{counter-increment:st;position:relative;margin:0;padding:10px 0 10px 34px;border-top:1px solid var(--line);line-height:1.7}aside ol.flow li:first-child{border-top:0}
aside ol.flow li::before{content:counter(st);position:absolute;left:0;top:11px;min-width:22px;height:22px;border-radius:999px;background:var(--code);color:var(--muted);font:700 11.5px/22px ui-monospace,monospace;text-align:center}
aside ol.flow .act{font-size:13.5px}aside ol.flow .cond{color:var(--muted);margin-left:4px}aside ol.flow .det{display:block;margin-top:2px}
aside ul.forks li{margin-bottom:8px;line-height:1.7;color:var(--muted)}aside .fsrc{color:var(--muted);font-size:12.5px;margin:-4px 0 4px}
aside{padding:14px 18px;background:var(--panel);overflow:auto;min-width:0}
.todobox{border:2px solid var(--hl);border-radius:8px;padding:8px 12px;margin:8px 0 14px;background:var(--bg)}.todobox h3{color:var(--hl)!important;margin-top:0!important}
.tlist{list-style:none;padding:0!important}.tlist li{padding:3px 0;border-bottom:1px solid var(--line)}.tlist a{color:var(--accent);text-decoration:none}
aside .empty{color:var(--muted);text-align:center;margin-top:120px}
aside h2{font:700 15px ui-monospace,monospace;margin:0}
aside h3{font-size:12px;color:var(--muted);margin:14px 0 4px;text-transform:none}
aside p,aside li{font-size:13px;margin:2px 0}
aside ul{padding-left:18px;margin:4px 0}
aside table{width:100%;border-collapse:collapse;font-size:12px}
aside td{border-bottom:1px solid var(--line);padding:3px 4px;vertical-align:top}
aside td:first-child{font-family:ui-monospace,monospace;white-space:nowrap}aside td:nth-child(2){white-space:nowrap;font-family:ui-monospace,monospace;font-size:11.5px}aside td:nth-child(3){overflow-wrap:anywhere}
aside .exw{overflow-x:auto;max-width:100%;border:1px solid var(--line);border-radius:6px;background:var(--bg)}
aside table.ex{width:auto;border-collapse:collapse;font:11.5px ui-monospace,SFMono-Regular,Menlo,monospace}
aside table.ex th,aside table.ex td{white-space:nowrap;padding:3px 8px;border-bottom:1px solid var(--line);text-align:left;font-family:inherit;font-size:inherit;overflow-wrap:normal}
aside table.ex th{background:var(--panel);color:var(--muted)}
code{background:var(--code);padding:1px 4px;border-radius:4px;font-size:.92em;overflow-wrap:anywhere}
.tw{overflow-x:auto}
.fold table{border-collapse:collapse;width:100%;font-size:13px;min-width:560px}
.fold th,.fold td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
.fold th{background:var(--panel)}
.diagram{width:100%;min-width:640px;height:auto}
.st{fill:var(--bg);stroke:var(--accent);stroke-width:1.6}.st.ok{stroke:var(--stock)}.st.bad{stroke:#cf222e}
.stname{fill:var(--fg);font-size:15px;font-weight:700;text-anchor:middle}
.fold .edge{stroke:var(--edge)}.fold .elabel{fill:var(--muted);font-size:11px}.arrowhead{fill:var(--edge)}
@media (max-width:900px){body{overflow:auto;height:auto;display:block}.main{position:static;display:block}.grip{display:none}.stage{height:62vh}aside{border-top:1px solid var(--line)}.pane{position:static}.btns{margin-left:0}}
"""

JS = r"""
const T=__DATA__, E=__EDGES__, GN=__GROUPS__, F=__FEATS__; let ff=null;
const cv=document.getElementById('canvas'), sv=document.getElementById('edges'), side=document.getElementById('side');
const st=document.getElementById('stage'), main=document.getElementById('main');
const el={}; let sel=null; const gf=new Set(), af=new Set(); let z=1,tx=0,ty=0,cw=1200,ch=800;
function apply(){cv.style.transform='translate('+tx+'px,'+ty+'px) scale('+z+')';}
function fit(){const W=st.clientWidth,H=st.clientHeight;if(!W||!H)return;z=Math.min(W/cw,H/ch,1.25);tx=(W-cw*z)/2;ty=8;apply();}
function zoomAt(f,px,py){const nz=Math.min(2.5,Math.max(.25,z*f));tx=px-(px-tx)*nz/z;ty=py-(py-ty)*nz/z;z=nz;apply();}
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function build(){
  GN.forEach(([k,n])=>{const g=document.createElement('div');g.className='gbox';g.id='g-'+k;g.innerHTML='<b style="background:var(--'+k+')">'+n+'</b>';cv.appendChild(g);});
  T.forEach(t=>{const d=document.createElement('div');d.className='node '+t.g;d.id='n-'+t.id;d.style.left=t.x+'px';d.style.top=t.y+'px';
    d.innerHTML='<div class="hd"><span class="step" hidden></span><span class="nm">'+t.id+'</span><span class="sfx">'+t.id.slice(-2)+'</span></div><div class="ko">'+esc(t.ko)+' <small>· '+t.cols.length+'칼럼</small></div><ul>'+
    t.cols.map(c=>'<li title="'+esc(c.n+' '+c.t+' '+c.null+' — '+c.m)+'"><span class="k">'+(c.pk?'<i class="tag pk">PK</i>':'')+(c.fk?'<i class="tag fk">FK</i>':'')+'</span><span class="c">'+c.n+'</span><span class="s">'+esc(c.s)+'</span></li>').join('')+'</ul>';
    cv.appendChild(d);el[t.id]=d;drag(d,t);});
  layout();fit();
}
function rect(id){const d=el[id];return{x:d.offsetLeft,y:d.offsetTop,w:d.offsetWidth,h:d.offsetHeight};}
function side_pt(a,b){const ca={x:a.x+a.w/2,y:a.y+a.h/2},cb={x:b.x+b.w/2,y:b.y+b.h/2};
  if(Math.abs(cb.x-ca.x)>Math.abs(cb.y-ca.y)*1.2)return cb.x>ca.x?{x:a.x+a.w,y:Math.min(Math.max(cb.y,a.y+24),a.y+a.h-12)}:{x:a.x,y:Math.min(Math.max(cb.y,a.y+24),a.y+a.h-12)};
  return cb.y>ca.y?{x:Math.min(Math.max(cb.x,a.x+20),a.x+a.w-20),y:a.y+a.h}:{x:Math.min(Math.max(cb.x,a.x+20),a.x+a.w-20),y:a.y};}
function layout(){
  GN.forEach(([k])=>{const ns=T.filter(t=>t.g===k&&!el[t.id].classList.contains('hide'));const g=document.getElementById('g-'+k);
    if(!ns.length){g.classList.add('hide');return;}g.classList.remove('hide');
    const rs=ns.map(t=>rect(t.id));const x=Math.min(...rs.map(r=>r.x))-14,y=Math.min(...rs.map(r=>r.y))-20,X=Math.max(...rs.map(r=>r.x+r.w))+14,Y=Math.max(...rs.map(r=>r.y+r.h))+14;
    Object.assign(g.style,{left:x+'px',top:y+'px',width:(X-x)+'px',height:(Y-y)+'px'});});
  const rs=T.filter(t=>!el[t.id].classList.contains('hide')).map(t=>rect(t.id));if(rs.length){cw=Math.max(...rs.map(r=>r.x+r.w))+60;ch=Math.max(...rs.map(r=>r.y+r.h))+40;}cv.style.width=cw+'px';cv.style.height=ch+'px';
  let s='<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" class="arrow"/></marker><marker id="arh" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="var(--hl)"/></marker></defs>';
  E.forEach((e,i)=>{const hidden=el[e.c].classList.contains('hide')||el[e.p].classList.contains('hide');if(hidden)return;
    const FS=ff!==null?new Set(F[ff].tables):null;
    const on=sel&&(e.c===sel||e.p===sel), dim=sel?!on:(FS?!(FS.has(e.c)&&FS.has(e.p)):false);const cls='edge'+(e.own?'':' ref')+(on?' hl':'')+(dim?' dim':'');
    let d,lx,ly;
    if(e.c===e.p){const r=rect(e.c);const x=r.x+r.w,y=r.y+r.h-40;d='M'+x+','+y+' c40,0 40,30 0,30';lx=x+8;ly=y+48;}
    else{const a=rect(e.c),b=rect(e.p),p1=side_pt(a,b),p2=side_pt(b,a);
      const h=Math.abs(p2.x-p1.x)>Math.abs(p2.y-p1.y);
      d=h?'M'+p1.x+','+p1.y+' C'+(p1.x+p2.x)/2+','+p1.y+' '+(p1.x+p2.x)/2+','+p2.y+' '+p2.x+','+p2.y:'M'+p1.x+','+p1.y+' C'+p1.x+','+(p1.y+p2.y)/2+' '+p2.x+','+(p1.y+p2.y)/2+' '+p2.x+','+p2.y;
      lx=(p1.x+p2.x)/2+4;ly=(p1.y+p2.y)/2-4;}
    s+='<g class="eg"><path class="hit" d="'+d+'"/><path class="'+cls+'" d="'+d+'" marker-end="url(#'+(on?'arh':'ar')+')"/><text class="elab'+(on?' hl':'')+'" x="'+lx+'" y="'+ly+'">'+esc(e.c+' → '+e.p+' : '+e.label)+'</text></g>';});
  sv.innerHTML=s;
}
function drag(d,t){let sx,sy,ox,oy,moved;
  d.addEventListener('pointerdown',ev=>{ev.stopPropagation();sx=ev.clientX;sy=ev.clientY;ox=d.offsetLeft;oy=d.offsetTop;moved=false;d.setPointerCapture(ev.pointerId);d.style.cursor='grabbing';});
  d.addEventListener('pointermove',ev=>{if(!d.hasPointerCapture(ev.pointerId))return;const dx=(ev.clientX-sx)/z,dy=(ev.clientY-sy)/z;if(Math.abs(dx)+Math.abs(dy)>3)moved=true;
    if(moved){d.style.left=Math.max(0,ox+dx)+'px';d.style.top=Math.max(0,oy+dy)+'px';layout();}});
  d.addEventListener('pointerup',ev=>{d.releasePointerCapture(ev.pointerId);d.style.cursor='';if(!moved)pick(t.id);});}
function linked(id){const s=new Set([id]);E.forEach(e=>{if(e.c===id)s.add(e.p);if(e.p===id)s.add(e.c);});return s;}
function feat(i){ff=(ff===i)?null:i;sel=null;const FS=ff!==null?new Set(F[ff].tables):null;
  document.querySelectorAll('[data-f]').forEach(b=>b.classList.toggle('on',+b.dataset.f===ff));
  T.forEach(t=>{el[t.id].classList.remove('sel');el[t.id].classList.toggle('dim',!!FS&&!FS.has(t.id));
    const b=el[t.id].querySelector('.step'),n=ff!==null?F[ff].first[t.id]:null;b.textContent=n||'';b.title=n?'덩어리 '+n+'에서 처음':'';b.hidden=!n;});layout();panel();side.scrollTop=0;}
function go(id){pick(id);if(sel&&matchMedia('(max-width:900px)').matches)side.scrollIntoView({block:'start'});}
function pick(id){sel=(sel===id)?null:id;const L=sel?linked(sel):(ff!==null?new Set(F[ff].tables):null);
  T.forEach(t=>{el[t.id].classList.toggle('sel',t.id===sel);el[t.id].classList.toggle('dim',!!L&&!L.has(t.id));});layout();panel();}
function panel(){if(!sel&&ff!==null){const f=F[ff];side.innerHTML='<h2>'+esc(f.name)+'</h2><div class="fsrc">'+f.src+'</div><p class="fw"><b>무엇</b> '+f.what+'</p><p class="fw"><b>왜</b> '+f.why+'</p>'+
  '<table class="chunks"><tr><th>덩어리</th><th>하는 일</th><th>표</th></tr>'+f.chunks.map(c=>'<tr><td><b>'+c.name+'</b><br><span class="sn">세부 '+esc(c.steps)+'</span></td><td>'+c.do+'</td><td>'+c.tables.join('<br>')+'</td></tr>').join('')+'</table>'+
  (f.ex?'<p class="fw"><b>예</b> '+f.ex+'</p>':'')+
  '<details class="flowd"><summary>세부 단계 '+f.steps.length+'개'+(f.forks.length?' · 갈림 '+f.forks.length+'개':'')+'</summary><ol class="flow">'+
  f.steps.map(s=>'<li>'+s+'</li>').join('')+'</ol>'+(f.forks.length?'<h3>갈림</h3><ul class="forks">'+f.forks.map(s=>'<li>'+s+'</li>').join('')+'</ul>':'')+'</details>'+
  '<h3>읽거나 쓰는 테이블 '+f.tables.length+'개</h3><ul class="tlist">'+
  f.tables.map(id=>{const t=T.find(x=>x.id===id);return '<li><a href="#" data-pick="'+id+'"><code>'+id+'</code></a> '+esc(t.ko)+'</li>';}).join('')+'</ul>';
  side.querySelectorAll('[data-pick]').forEach(a=>a.onclick=ev=>{ev.preventDefault();go(a.dataset.pick);});return;}
  if(!sel){side.innerHTML='<p style="color:var(--muted)">테이블을 누르면 설명이 나옵니다.</p><h3>테이블 '+T.length+'개</h3><ul class="tlist">'+
  T.map(t=>'<li><a href="#" data-pick="'+t.id+'"><code>'+t.id+'</code></a> '+esc(t.ko)+' <span style="color:var(--muted)">· '+esc(t.gname)+'</span></li>').join('')+'</ul>';
  side.querySelectorAll('[data-pick]').forEach(a=>a.onclick=ev=>{ev.preventDefault();go(a.dataset.pick);});return;}
  const t=T.find(x=>x.id===sel);const rel=E.filter(e=>e.c===sel||e.p===sel).map(e=>e.c===sel?(e.own?'소유 → ':'참조 → ')+e.p+' ('+e.label+')':(e.own?'소유 ← ':'참조 ← ')+e.c+' ('+e.label+')');
  side.innerHTML=(ff!==null?'<p><a href="#" id="back">← '+esc(F[ff].name)+' 목록으로</a></p>':'')+'<h2>'+t.id+'</h2><div style="color:var(--muted)">'+esc(t.ko)+' · '+esc(t.gname)+'</div>'+
  '<h3>목적</h3><p>'+esc(t.purpose)+'</p><h3>이 테이블이 없으면</h3><p>'+esc(t.without)+'</p>'+
  '<h3>키·제약·인덱스</h3><ul>'+t.keys.map(k=>'<li>'+esc(k)+'</li>').join('')+'</ul>'+
  '<h3>연결</h3><ul>'+(rel.length?rel.map(r=>'<li>'+esc(r)+'</li>').join(''):'<li>다른 테이블과 FK 없음</li>')+'</ul>'+
  '<h3>앱</h3><p><b>쓰기</b> '+esc(t.write)+'<br><b>읽기</b> '+esc(t.read)+'</p>'+
  '<h3>칼럼</h3><table>'+t.cols.map(c=>'<tr><td>'+c.n+'</td><td>'+esc(c.t)+'<br><span style="color:var(--muted)">'+c.null+'</span></td><td>'+esc(c.m)+'</td></tr>').join('')+'</table>'+
  '<h3>예'+(t.ex.cap?' — '+esc(t.ex.cap):'')+'</h3><div class="exw"><table class="ex"><tr>'+t.ex.hd.map(h=>'<th>'+h+'</th>').join('')+'</tr>'+
  t.ex.rows.map(r=>'<tr>'+r.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</table></div>';
  side.scrollTop=0;const bk=document.getElementById('back');if(bk)bk.onclick=ev=>{ev.preventDefault();pick(sel);};}
function filt(){T.forEach(t=>{const ok=(!gf.size||gf.has(t.g))&&(!af.size||t.apps.some(a=>af.has(a)));el[t.id].classList.toggle('hide',!ok);});
  if(sel&&el[sel].classList.contains('hide'))pick(sel);layout();}
document.querySelectorAll('[data-g]').forEach(b=>b.onclick=()=>{const k=b.dataset.g;gf.has(k)?gf.delete(k):gf.add(k);b.classList.toggle('on');filt();});
document.querySelectorAll('[data-a]').forEach(b=>b.onclick=()=>{const k=b.dataset.a;af.has(k)?af.delete(k):af.add(k);b.classList.toggle('on');filt();});
document.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>feat(+b.dataset.f));
document.getElementById('all').onclick=()=>{if(ff!==null)feat(ff);gf.clear();af.clear();document.querySelectorAll('[data-g],[data-a]').forEach(b=>b.classList.remove('on'));
  T.forEach(t=>{el[t.id].style.left=t.x+'px';el[t.id].style.top=t.y+'px';});if(sel)pick(sel);filt();fit();};
document.getElementById('zin').onclick=()=>zoomAt(1.2,st.clientWidth/2,st.clientHeight/2);document.getElementById('zout').onclick=()=>zoomAt(1/1.2,st.clientWidth/2,st.clientHeight/2);document.getElementById('zfit').onclick=fit;
st.addEventListener('wheel',ev=>{ev.preventDefault();const r=st.getBoundingClientRect();zoomAt(ev.deltaY<0?1.1:1/1.1,ev.clientX-r.left,ev.clientY-r.top);},{passive:false});
let pan=null;st.addEventListener('pointerdown',ev=>{if(ev.target.closest('.node,.zoom'))return;pan={x:ev.clientX,y:ev.clientY,tx,ty};st.setPointerCapture(ev.pointerId);});
st.addEventListener('pointermove',ev=>{if(!pan)return;tx=pan.tx+ev.clientX-pan.x;ty=pan.ty+ev.clientY-pan.y;apply();});st.addEventListener('pointerup',()=>pan=null);
const grip=document.getElementById('grip');grip.addEventListener('pointerdown',ev=>{grip.setPointerCapture(ev.pointerId);});
grip.addEventListener('pointermove',ev=>{if(!grip.hasPointerCapture(ev.pointerId))return;const w=Math.min(Math.max(360,main.getBoundingClientRect().right-ev.clientX),main.clientWidth-300);main.style.setProperty('--pw',w+'px');});
grip.addEventListener('pointerup',()=>fit());
window.addEventListener('resize',fit);
document.getElementById('md').onclick=()=>{let m='# BCM 테이블 — 테이블·칼럼\n\n정본: account.md 5절\n';
  m+='\n## 기능별 표\n\n| 기능 | 하는 일 | 표 |\n|---|---|---|\n'+F.map(f=>'| '+f.name+' | '+f.desc+' | '+f.tables.map(x=>'`'+x+'`').join('<br>')+' |').join('\n')+'\n';
  T.forEach(t=>{m+='\n## '+t.id+' — '+t.ko+'\n\n목적: '+t.purpose+'\n\n이 표가 없으면: '+t.without+'\n\n| 칼럼 | 타입 | NULL | 키 | 뜻 |\n|---|---|---|---|---|\n'+
    t.cols.map(c=>'| `'+c.n+'` | '+c.t+' | '+c.null+' | '+[c.pk?'PK':'',c.fk?'FK':''].filter(Boolean).join('·')+' | '+c.m.replace(/\|/g,'\\|')+' |').join('\n')+'\n'+
    '\n예'+(t.ex.cap?' — '+t.ex.cap:'')+'\n\n| '+t.ex.hd.join(' | ')+' |\n|'+t.ex.hd.map(()=>'---|').join('')+'\n'+t.ex.rows.map(r=>'| '+r.map(x=>x.replace(/\|/g,'\\|')).join(' | ')+' |').join('\n')+'\n';});
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([m],{type:'text/markdown'}));a.download='tables.md';a.click();};
build();panel();
const qs=new URLSearchParams(location.search),q=qs.get('sel');if(q&&el[q])pick(q);
"""

gbtn = "".join(f'<button data-g="{k}">{n}</button>' for k, n in GROUPS)
fbtn = "".join(f'<button data-f="{i}" title="{html.escape(f["desc"])}">{html.escape(f["name"])}</button>' for i, f in enumerate(FEATS))
abtn = "".join(f'<button data-a="{a}">{a}</button>' for a in APPS)
doc = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>테이블 관계도</title>
<script>
/* 기본은 라이트 — '자동'을 고른 경우에만 OS 설정을 따른다. 다른 BCM 문서와 같은 저장 키를 쓴다. */
(function(){{var t=null;try{{t=localStorage.getItem('bcm-theme');}}catch(e){{}}
if(t!=='auto')document.documentElement.setAttribute('data-theme',t==='dark'?'dark':'light');}})();
</script>
<style>{CSS}</style></head>
<body>
<header><div class="top"><a class="home" href="../share/index.html">← DAW-BCM 문서</a><h1>BCM 테이블 관계도</h1>
<span class="canon">정본: account.md 5절 · 확정(사용자 2026-12-03)</span>
<span class="btns"><span class="theme-seg" role="group" aria-label="화면 테마"><button type="button" data-theme-pick="auto" aria-pressed="false">자동</button><button type="button" data-theme-pick="light" aria-pressed="true">라이트</button><button type="button" data-theme-pick="dark" aria-pressed="false">다크</button></span><button id="md">MD 내보내기</button><button id="all">전체 보기</button></span></div>
<div class="legend row2">상자를 끌어 옮기고, 누르면 연결된 테이블을 강조하고 옆에 설명을 띄웁니다. 빈 곳을 끌면 화면 이동, 휠로 확대·축소. 선에 마우스를 올리면 FK 이름이 보입니다.</div>
<div class="legend row2"><i></i>실선: 소유(부모 없으면 자식 무의미) &nbsp; <i class="d"></i>점선: 참조 &nbsp; <b class="tag pk">PK</b> <b class="tag fk">FK</b></div>
<div class="row"><span>묶음</span>{gbtn}</div>
<div class="row"><span>앱</span>{abtn}</div>
<div class="row"><span>기능</span>{fbtn}</div></header>
<div class="view"><div class="main" id="main"><div class="stage" id="stage"><div class="canvas" id="canvas"><svg class="edges" id="edges"></svg></div>
<div class="zoom"><button id="zout" title="축소">−</button><button id="zin" title="확대">+</button><button id="zfit">화면에 맞춤</button></div></div>
<div class="grip" id="grip" title="끌어서 설명 폭 조절"></div><aside id="side"></aside></div></div>
<script>{JS.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__EDGES__", json.dumps(edges, ensure_ascii=False)).replace("__GROUPS__", json.dumps(GROUPS, ensure_ascii=False)).replace("__FEATS__", json.dumps(FEATS, ensure_ascii=False))}</script>
<script>
/* 화면 테마 — 자동(OS 설정)·라이트·다크, 다른 BCM 문서와 같은 저장 키 */
(function(){{var KEY='bcm-theme',root=document.documentElement,bs=[].slice.call(document.querySelectorAll('.theme-seg button'));
function apply(p){{if(p==='light'||p==='dark')root.setAttribute('data-theme',p);else root.removeAttribute('data-theme');
bs.forEach(function(b){{b.setAttribute('aria-pressed',String(b.getAttribute('data-theme-pick')===p));}});}}
bs.forEach(function(b){{b.addEventListener('click',function(){{var p=b.getAttribute('data-theme-pick');apply(p);try{{localStorage.setItem(KEY,p);}}catch(e){{}}}});}});
var saved=null;try{{saved=localStorage.getItem(KEY);}}catch(e){{}}apply(saved==='auto'||saved==='dark'?saved:'light');}})();
</script>
</body></html>
"""
open(f"{ROOT}/docs/design/tables.html", "w", encoding="utf-8").write(doc)
print("feats", [(f["name"], len(f["tables"])) for f in FEATS])
print("tables", len(data), "columns", sum(len(t["cols"]) for t in data))
