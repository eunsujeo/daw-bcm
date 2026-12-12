#!/usr/bin/env python3
"""BCM 테이블 관계도(끌어 옮기기·강조·거르기·MD 내보내기) — docs/design/tables.html을 만든다. BCM 전체에 하나, 기능이 더해지면 여기에 더한다.
실행: python3 docs/design/tools/render_tables.py  ·  대조: python3 docs/design/tools/check_tables.py"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tables_data import DESIGNS, EDGES, INFO, ORDER, ROOT, SEQS, TABLES, clean  # noqa: E402
from render_sequences import MERMAID, ids as seq_ids  # noqa: E402

SEQ_IDS = seq_ids()  # 설계 시퀀스 페이지(sequences.html)에 있는 절 번호 — 덩어리 절 번호를 그 절로 잇는다

KO = {
    "bcm_acnt_m": "계정기본", "bcm_acnt_addr_m": "계정주소기본", "bcm_acnt_ast_m": "계정자산매핑기본", "bcm_acnt_ast_l": "계정자산매핑이력", "bcm_stck_m": "계정지갑재고기본",
    "bcm_stck_cmps_l": "재고구성내역", "bcm_stck_rnd_m": "재고라운드기본", "bcm_stck_bat_m": "벤더bulk작업기본", "bcm_acnt_rsrc_m": "vault·키자원기본",
    "bcm_ntwk_rsrc_m": "네트워크자원기본", "bcm_ast_rsrc_m": "자산자원기본", "bcm_vndr_call_l": "벤더호출내역",
    "bcm_vndr_rsp_l": "벤더응답내역", "bcm_pblc_ast_m": "서비스자산기본", "bcm_prvd_bndg_m": "연결환경기본",
    "bcm_addr_bal_m": "주소잔고기본", "bcm_addr_bal_l": "주소잔고내역",
    "bcm_trf_m": "송금기본", "bcm_trf_leg_l": "송금이동내역", "bcm_trf_atmp_m": "송금시도기본", "bcm_trf_rsp_l": "송금벤더응답내역",
    "bcm_trf_trns_l": "송금상태내역", "bcm_trf_hlt_m": "송금정지기본", "bcm_trf_hlt_l": "송금정지내역", "bcm_addr_asgn_m": "출금주소배정기본",
    "bcm_evnt_otbx_l": "이벤트아웃박스내역", "bcm_evnt_pbls_m": "이벤트발행기본",
}
GROUP_KEY = {"계정": "acct", "재고": "stock", "벤더 자원": "rsrc", "벤더 호출": "call", "원장": "ldgr", "송금": "trf", "이벤트": "evnt", "기타": "etc"}
PK = {
    "bcm_acnt_m": ["acnt_id"], "bcm_acnt_addr_m": ["acnt_id", "ntwk_cd"], "bcm_acnt_ast_m": ["acnt_id", "ntwk_cd", "tkn_smbl"], "bcm_acnt_ast_l": ["hist_no"], "bcm_stck_m": ["stck_no"], "bcm_stck_cmps_l": ["stck_no", "ntwk_cd", "tkn_smbl"], "bcm_stck_rnd_m": ["rnd_no"],
    "bcm_stck_bat_m": ["bat_id"], "bcm_acnt_rsrc_m": ["rsrc_id"], "bcm_ntwk_rsrc_m": ["stck_no", "ntwk_cd"],
    "bcm_ast_rsrc_m": ["stck_no", "ntwk_cd", "tkn_smbl"], "bcm_vndr_call_l": ["call_id"], "bcm_vndr_rsp_l": ["rsp_id"],
    "bcm_pblc_ast_m": ["ntwk_cd", "tkn_smbl"],
    "bcm_prvd_bndg_m": ["bndg_no"],
    "bcm_addr_bal_m": ["ntwk_cd", "wllt_addr", "tkn_smbl"], "bcm_addr_bal_l": ["bctx_id", "leg_no", "rsn_cd"],
    "bcm_trf_m": ["trf_id"], "bcm_trf_leg_l": ["trf_id", "leg_no"], "bcm_trf_atmp_m": ["trf_id", "atmp_no"], "bcm_trf_rsp_l": ["rsp_id"],
    "bcm_trf_trns_l": ["trns_id"], "bcm_trf_hlt_m": ["hlt_no"], "bcm_trf_hlt_l": ["ver_no"], "bcm_addr_asgn_m": ["ntwk_cd", "wllt_addr"],
    "bcm_evnt_otbx_l": ["evnt_id"], "bcm_evnt_pbls_m": ["pbls_no"],
}
# 배치 — 열마다 위에서부터 실제 상자 높이로 쌓는다(브라우저가 잰 높이). "|"는 묶음이 바뀌는 곳(간격을 더 둠),
# "seq:"는 시퀀스 상자, align은 그 표의 위쪽 높이에서 시작
LAYOUT = [
    {"x": 40, "items": ["bcm_evnt_otbx_l", "bcm_evnt_pbls_m"]},
    {"x": 350, "items": ["bcm_trf_rsp_l", "|", "bcm_trf_hlt_m", "bcm_trf_hlt_l"]},
    {"x": 660, "items": ["bcm_trf_atmp_m", "bcm_trf_trns_l"]},
    {"x": 970, "items": ["bcm_trf_m", "bcm_trf_leg_l"]},
    {"x": 1280, "items": ["bcm_addr_bal_m", "bcm_addr_bal_l"]},
    {"x": 1590, "items": ["bcm_acnt_ast_l", "bcm_acnt_m", "bcm_acnt_addr_m", "bcm_acnt_ast_m", "bcm_addr_asgn_m", "|", "bcm_pblc_ast_m", "bcm_prvd_bndg_m"]},
    {"x": 1900, "items": ["bcm_stck_m", "bcm_stck_cmps_l"]},
    {"x": 2250, "items": ["bcm_stck_rnd_m", "bcm_stck_bat_m"]},
    {"x": 2560, "items": ["bcm_acnt_rsrc_m", "bcm_ntwk_rsrc_m", "bcm_ast_rsrc_m"]},
    {"x": 2870, "items": ["bcm_vndr_call_l", "bcm_vndr_rsp_l"]},
]
_laid = [i for c in LAYOUT for i in c["items"] if i != "|"]
assert sorted(i for i in _laid if not i.startswith("seq:")) == sorted(ORDER), "LAYOUT에 표가 빠지거나 겹침"
POS = {i: (c["x"], 70) for c in LAYOUT for i in c["items"] if i != "|" and not i.startswith("seq:")}
APPS = ["bcm-api", "bcm-scheduler", "bcm-relay", "bcm-executor"]
SEQ_POS = {i[4:]: (c["x"], 70) for c in LAYOUT for i in c["items"] if i.startswith("seq:")}
SEQ_DESC = {}  # 이름 붙은 시퀀스 설명 — 지금 없음(SOURCES의 표 설계 절 머리)


def apps_of(n):
    i = INFO[n]
    txt = i["write"] + " " + (i["write"] if i["read"] == "같음" else i["read"])
    return [a for a in APPS if a in txt]


def short(m):
    s = clean(m)
    s = re.sub(r"^PK(\(\d\))?(,\s*)?", "", s)
    s = re.sub(r"(,| —)?\s*FK `?bcm_[a-z_]+`?", "", s)
    s = re.sub(r",\s*PK$", "", s)
    s = re.split(r" — |\. |\(", s)[0].strip(" ,")
    s = re.sub(r",\s*PK$", "", s)
    s = s.replace("`", "")
    return s[:26] + ("…" if len(s) > 26 else "")


def fk_cols(n):
    cs = set()
    for c, p, cols, *_ in EDGES:
        if c == n:
            cs.update(cols)
    return cs


data = []
for n in ORDER:
    rows = []
    for r in TABLES[n]:
        names = re.findall(r"`([a-z_]+)`", r[0])
        # 뜻 칸이 키 표시(PK·FK)만이면 그림·상세에 뜻이 안 보인다
        assert short(r[3]), (n, r[0], "뜻 칸에 키 표시 말고 글이 없음")
        assert ("TIMESTAMPTZ" in r[1]) == ("(UTC" in r[3]), (n, r[0], "시각 칼럼 뜻에 (UTC) — account.md 5절 머리")
        w = clean(r[4]).replace("`", "") if len(r) > 4 else ""  # 없으면 칸(그 칼럼이 없으면 지금 무엇이 잘못되나) — 있는 문서만
        for nm in names:
            rows.append({"n": nm, "t": re.sub(r"`", "", r[1]), "null": r[2],
                         "s": short(r[3]), "m": clean(r[3]).replace("`", ""),
                         "pk": nm in PK[n], "fk": nm in fk_cols(n), "utc": "(UTC" in r[3], "w": w})
    i = INFO[n]
    data.append({
        "id": n, "ko": KO[n], "title": i["title"], "g": GROUP_KEY[i["group"]], "gname": i["group"],
        "x": POS[n][0], "y": POS[n][1], "cols": rows,
        "purpose": clean(i["purpose"]).replace("`", ""), "p1": re.split(r"(?<=\.) ", clean(i["purpose"]).replace("`", ""))[0], "without": clean(i["without"]).replace("`", ""), "keys": [k.replace("`", "") for k in i["keys"]],
        "write": i["write"], "read": i["read"], "apps": apps_of(n),
        "fig": i.get("fig"), "vals": i.get("vals", {}),
        "ex": {"cap": clean(i["ex"]["cap"]).replace("`", ""), "hd": i["ex"]["hd"], "rows": [[x.replace("`", "") for x in r] for r in i["ex"]["rows"]]},
    })
seq_cols = {}
for q in SEQS:
    assert q["id"] in SEQ_POS, q["id"]
    for tc in q["cols"]:
        tn, cn = tc.split(".")
        assert tn in TABLES and any(f"`{cn}`" in row[0] for row in TABLES[tn]), ("시퀀스 칼럼이 표에 없음", tc)
        seq_cols.setdefault(tn, {})[cn] = q["id"]
for t in data:
    for c in t["cols"]:
        c["sq"] = seq_cols.get(t["id"], {}).get(c["n"], "")
seqs = [{"id": q["id"], "desc": SEQ_DESC[q["id"]], "cols": q["cols"], "who": q["who"].replace("`", ""), "perm": q["perm"].replace("`", ""),
         "x": SEQ_POS[q["id"]][0], "y": SEQ_POS[q["id"]][1]} for q in SEQS]
# 곧은 선이 다른 표를 지나 겹치는 관계는 표 가장자리 밖으로 돌린다(같은 묶음 안 세로로 쌓인 표)
ROUTE = {}  # 예: {(자식, 부모): "upleft"} — 옆 칸 아래 표 → 위 표: 위로 올라가 오른쪽 옆으로 들어감(꺾임 하나)
edges = [{"c": c, "p": p, "own": o, "label": l, "pc": pc, "cc": cc, "why": why, "route": ROUTE.get((c, p), "")}
         for c, p, _cols, o, l, pc, cc, why in EDGES]

# 기능별 표 — 정본 문서마다 표 설계 절의 "기능별 표" 표가 정본
FEAT_DESC = {
    "계정 만들기": "DAW-CORE 요청으로 고객·은행 계정을 하나 만든다. 같은 요청은 같은 계정을 돌려준다.",
    "주소 발급(고객·은행)": "계정에 미리 만들어 둔 재고 하나를 연결하고(처음만), 요청한 (네트워크, 자산)을 계정에 매핑해 그 주소를 돌려준다. 벤더는 부르지 않는다.",
    "매핑 빼기(고객·은행)": "DAW-CORE 요청으로 계정에 매핑한 (네트워크, 자산)을 뺀다. 주소·재고는 그대로 둔다.",
    "재고 채우기": "scheduler가 벤더에 지갑을 미리 만들어 재고를 목표 수까지 채운다.",
    "backfill(새 체인·자산 더하기)": "설정 composition에 새 네트워크·자산을 넣으면 `READY`·`ASSIGNED` 재고에 빠진 자원을 backfill하고, 준비된 조합마다 서비스 목록에 올린다.",
    "자산 목록 조회": "DAW-CORE가 쓸 수 있는 (네트워크, 자산) 목록을 본다.",
    "원장 쓰기(확정 때)": "출금·내부 이동·집금·입금이 확정될 때 그 트랜잭션 안에서 주소별 잔고를 더하고 내역 줄을 쌓는다.",
    "주소 잔고 읽기": "출금 주소 고르기·제출 전 확인이 한 주소의 확정 잔고를 읽는다.",
    "풀 잔고 조회": "DAW-CORE가 풀·네트워크·자산별 잔고를 본다.",
    "출금 접수": "DAW-CORE 출금 요청을 받아 출금 Pool에서 보내는 주소를 고르고 송금 한 건을 남긴다. 같은 요청은 같은 송금을 돌려준다.",
    "내부 이동 접수": "DAW-CORE 내부 이동 요청 하나를 송금 한 건과 이동들로 남긴다.",
    "송금 선점": "executor가 다음 실행 시각이 지난 열린 송금 하나에 자기 토큰을 쓰고, 처리 뒤 비운다.",
    "제출": "시도와 제출 기록을 커밋한 뒤 벤더에 송금을 만들고 결과를 반영한다.",
    "상태 확인": "벤더 송금 상태를 읽어 송금 상태·이벤트·원장에 반영한다.",
    "벤더 송금 조회": "벤더에 생겼는지 모르는 송금을 같은 벤더 요청 키로 찾는다.",
    "송금 재확인 요청": "입금 처리가 웹훅을 받으면 그 송금의 다음 실행 시각을 지금으로 당긴다.",
    "내부 이동 도착 확인": "BCM 주소 사이 이동이 BCM이 낸 내부 이동인지 찾는다.",
    "비상 정지": "DAW-CORE 요청으로 송금 정지를 켜고 끄고 이력을 남긴다.",
    "송금 조회(DAW-CORE)": "DAW-CORE가 externalTxId나 tid로 출금·내부 이동을 본다.",
    "이벤트 발행": "relay가 BCTX마다 안 보낸 가장 앞 이벤트를 Kafka로 보낸다.",
    "처리 확인 받기": "DAW-CORE가 이벤트 처리 확인을 보내면 처음 확인 시각을 남긴다.",
    "확인 없는 이벤트 점검": "확인 기한이 지나도록 처리 확인이 없는 이벤트를 세어 경보한다.",
}
FEATS = []
_FLOWS = []  # (흐름 본문, 그 기능들) — 정본 문서마다
for _p, _n, _d in DESIGNS:
    _ft = _d[_d.index("기능별 표 — "):]
    _FLOWS.append(_ft[_ft.index("\n\n흐름 — ") + 2: _ft.index(f"\n### {_n}.1 ")])
    for ln in _ft[: _ft.index("\n\n흐름 — ")].splitlines():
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


# 흐름 — 정본 문서마다 "흐름 —" 아래 기능마다 무엇·왜와 덩어리 줄
_byname = {f["name"]: f for f in FEATS}
_cur = None
for ln in [x for _fl in _FLOWS for x in _fl.splitlines()[1:]]:
    m = re.match(r"^(\S.*?) — (.+)$", ln)
    if m and m.group(1) in _byname:
        _cur = _byname[m.group(1)]
        _cur.update(src=flow_html(m.group(2)), chunks=[], first={}, what="", why="", core="", seqs=[])
        continue
    m = re.match(r"^- (무엇|왜|핵심): (.+)$", ln)
    if m:
        _cur[{"무엇": "what", "왜": "why", "핵심": "core"}[m.group(1)]] = flow_html(m.group(2))
        continue
    m = re.match(r"^([①-⑨]) (.+?) — (.+)$", ln)
    if m:
        _src = re.sub(r"(?<![\d.])(\d+\.\d+)(?![\d.])", lambda x: (f'<a href="sequences.html#seq-{x.group(1)}" target="_blank" rel="noopener">{x.group(1)}</a>'
                                                   if x.group(1) in SEQ_IDS else x.group(1)), flow_html(m.group(3)))
        _cur["chunks"].append({"num": str(ord(m.group(1)) - ord("①") + 1), "name": html.escape(m.group(2)), "src": _src, "lines": []})
        continue
    m = re.match(r"^- \*\*(.+?):\*\* (.+)$", ln)
    if m:
        _cur["chunks"][-1]["lines"].append({"name": flow_html(m.group(1)), "body": flow_html(m.group(2)), "t": [], "sq": [], "acts": []})
        continue
    # 시퀀스 동작 줄 — 그 단계가 이름 붙은 시퀀스를 쓴다(강조·DB 흐름에 시퀀스가 나옴)
    m = re.match(r"^  - (시퀀스) `(bcm_[a-z_]+)` — (.+)$", ln)
    if m:
        assert m.group(2) in {q["id"] for q in SEQS}, ("정본 문서의 시퀀스 표에 없는 시퀀스", ln)
        line = _cur["chunks"][-1]["lines"][-1]
        d, _, rr = m.group(3).partition(" → ")
        line.setdefault("sq", [])
        if m.group(2) not in line["sq"]:
            line["sq"].append(m.group(2))
        line["acts"].append({"k": "시퀀스", "t": m.group(2), "d": d, "r": rr})
        _cur.setdefault("seqs", [])
        if m.group(2) not in _cur["seqs"]:
            _cur["seqs"].append(m.group(2))
        continue
    # 단계 아래 실행 순서대로의 동작 줄 — 조회·저장(표 하나, → 뒤는 돌아오는 것)·벤더(보냄 → 돌아옴)·커밋
    m = (re.match(r"^  - (조회|저장) `(bcm_[a-z_]+)` — (.+)$", ln) or re.match(r"^  - (벤더)()  ?— (.+)$", ln)
         or re.match(r"^  - (커밋)()(?: — (.+))?$", ln) or re.match(r"^  - (메모)() — (.+)$", ln))
    if m:
        c = _cur["chunks"][-1]
        line = c["lines"][-1]
        k, t, rest = m.group(1), m.group(2), m.group(3) or ""
        d, _, r = (rest, "", "") if k == "메모" else rest.partition(" → ")
        assert "bcm_" not in rest, ("동작 줄의 설명에 표 이름 — 표는 줄 앞 칸에만", ln)
        if t:
            assert t in KO, ln
            if t not in line["t"]:
                line["t"].append(t)
            _cur["first"].setdefault(t, c["num"])
        line["acts"].append({"k": k, "t": t, "d": d, "r": r})
        continue
    assert not ln.strip(), ln
for f in FEATS:
    assert f.get("chunks") and f["what"] and f["why"] and all(c["lines"] for c in f["chunks"]), f["name"]
    assert all(ln["t"] for c in f["chunks"] for ln in c["lines"]), (f["name"], "조회·저장 동작 줄이 없는 단계")
    assert not any("bcm_" in ln["body"] for c in f["chunks"] for ln in c["lines"]), (f["name"], "표 이름은 단계 문장이 아니라 아래 동작 줄에")
    for c in f["chunks"]:
        for ln in c["lines"]:
            # 패널의 표 칩 — 동작 줄을 표마다 모은다(조회만 읽기, 저장만 쓰기, 둘 다 읽기·쓰기)
            ln["roles"] = []
            for t in ln["t"]:
                ks = {a["k"] for a in ln["acts"] if a["t"] == t}
                rw = "읽기·쓰기" if ks == {"조회", "저장"} else ("읽기" if ks == {"조회"} else "쓰기")
                d = " · ".join(a["k"] + " " + a["d"] + (" → " + a["r"] if a["r"] else "") for a in ln["acts"] if a["t"] == t)
                ln["roles"].append({"t": t, "rw": rw, "d": html.escape(d)})
    # 배지 = 그 표가 처음 나오는 덩어리. 덩어리 줄에 나온 표 = 기능별 표 목록
    assert set(f["first"]) == set(f["tables"]), (f["name"], "목록에만", set(f["tables"]) - set(f["first"]), "덩어리에만", set(f["first"]) - set(f["tables"]))

GROUPS = [("acct", "계정"), ("stock", "재고"), ("rsrc", "벤더 자원"), ("call", "벤더 호출"), ("ldgr", "원장"), ("trf", "송금"), ("evnt", "이벤트"), ("etc", "기타")]

CSS = r"""
:root{--bg:#ffffff;--fg:#1f2328;--muted:#59636e;--line:#d1d9e0;--panel:#f6f8fa;--node:#ffffff;--code:#eff1f3;--accent:#0969da;--edge:#8c959f;--hl:#bf3989;
--acct:#0969da;--acct-bg:#ddf4ff;--stock:#1a7f37;--stock-bg:#dafbe1;--rsrc:#8250df;--rsrc-bg:#fbefff;--call:#bc4c00;--call-bg:#fff1e5;--ldgr:#0e7c86;--ldgr-bg:#d8f3f1;--trf:#bf3989;--trf-bg:#ffeff7;--evnt:#9a6700;--evnt-bg:#fff8c5;--etc:#59636e;--etc-bg:#f6f8fa}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0d1117;--fg:#e6edf3;--muted:#9198a1;--line:#3d444d;--panel:#151b23;--node:#0d1117;--code:#262c36;--accent:#4493f8;--edge:#8b949e;--hl:#db61a2;
--acct:#4493f8;--acct-bg:#0c2d6b55;--stock:#3fb950;--stock-bg:#0f3a1a55;--rsrc:#ab7df8;--rsrc-bg:#3c1e7055;--call:#f0883e;--call-bg:#5a1e0255;--ldgr:#39c5cf;--ldgr-bg:#0b3a3d55;--trf:#db61a2;--trf-bg:#5a1e3d55;--evnt:#d29922;--evnt-bg:#4b390055;--etc:#9198a1;--etc-bg:#21262d88}}
:root[data-theme="dark"]{--bg:#0d1117;--fg:#e6edf3;--muted:#9198a1;--line:#3d444d;--panel:#151b23;--node:#0d1117;--code:#262c36;--accent:#4493f8;--edge:#8b949e;--hl:#db61a2;
--acct:#4493f8;--acct-bg:#0c2d6b55;--stock:#3fb950;--stock-bg:#0f3a1a55;--rsrc:#ab7df8;--rsrc-bg:#3c1e7055;--call:#f0883e;--call-bg:#5a1e0255;--ldgr:#39c5cf;--ldgr-bg:#0b3a3d55;--trf:#db61a2;--trf-bg:#5a1e3d55;--evnt:#d29922;--evnt-bg:#4b390055;--etc:#9198a1;--etc-bg:#21262d88}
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
.node li{display:grid;grid-template-columns:44px max-content minmax(0,1fr);gap:4px;font-size:11.5px;line-height:18px;white-space:nowrap}
.node li .c{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;overflow:hidden;text-overflow:ellipsis}
.node li .k{display:flex;gap:2px}
.node li .s{color:var(--muted);font-size:10.5px;overflow:hidden;text-overflow:ellipsis;text-align:right}
.tag{font:700 9px/14px sans-serif;padding:0 3px;border-radius:3px;color:#fff}
.tag.pk{background:#bf8700}.tag.fk{background:var(--accent)}.tag.utc{background:var(--muted)}.tag.sq{background:#8250df}
.seqbox{position:absolute;width:250px;background:var(--node);border:1.5px dashed var(--etc);border-radius:8px;font-size:12px;padding:0 0 6px}
.seqbox .hd{display:flex;justify-content:space-between;padding:6px 10px;font:700 12.5px ui-monospace,SFMono-Regular,Menlo,monospace;border-bottom:1px dashed var(--line)}
.seqbox .sfx{color:var(--muted);font:11px sans-serif}.seqbox .sd{margin:4px 10px 0;font-size:11.5px;color:var(--fg);white-space:normal;line-height:1.45}.seqbox a{color:var(--accent)}
.edge.seq{stroke:var(--etc);stroke-dasharray:3 3;stroke-width:1.4}.seqbox ul{list-style:none;margin:4px 0 0;padding:0 10px}.seqbox li{font:11.5px/18px ui-monospace,SFMono-Regular,Menlo,monospace}
.node.acct{border-color:var(--acct)}.node.acct .hd{background:var(--acct-bg)}
.node.stock{border-color:var(--stock)}.node.stock .hd{background:var(--stock-bg)}
.node.rsrc{border-color:var(--rsrc)}.node.rsrc .hd{background:var(--rsrc-bg)}
.node.call{border-color:var(--call)}.node.call .hd{background:var(--call-bg)}
.node.ldgr{border-color:var(--ldgr)}.node.ldgr .hd{background:var(--ldgr-bg)}
.node.trf{border-color:var(--trf)}.node.trf .hd{background:var(--trf-bg)}
.node.evnt{border-color:var(--evnt)}.node.evnt .hd{background:var(--evnt-bg)}
.node.etc{border-color:var(--etc)}.node.etc .hd{background:var(--etc-bg)}
.node.sel{outline:3px solid var(--hl);outline-offset:1px}
.node.dim,.edge.dim,.seqbox.dim{opacity:.18}.seqbox.hide{display:none}
.node.hide,.gbox.hide{display:none}
.edge{stroke:var(--edge);stroke-width:1.5;fill:none}.edge.ref{stroke-dasharray:6 4}
.edge.hl{stroke:var(--hl);stroke-width:2.4}
.hit{stroke:transparent;stroke-width:12;fill:none;pointer-events:stroke;cursor:help}.elab{display:none;font-size:11.5px;fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4px;font-weight:600}.eg:hover .elab{display:block}.eg:hover .edge{stroke:var(--hl);stroke-width:2.4}
.elab.hl{fill:var(--hl)}
.arrow{fill:var(--edge)}.card{font-size:11.5px;font-weight:800;fill:var(--fg)}.pill rect{fill:var(--panel);stroke:var(--edge);stroke-width:1}.pill.hl rect{stroke:var(--hl)}.pill.hl .card{fill:var(--hl)}
.bdg{display:inline-flex;align-items:center;justify-content:center;min-width:24px;height:24px;padding:0 6px;border-radius:999px;background:#bf3989;color:#fff;font:700 14px/1 -apple-system,BlinkMacSystemFont,sans-serif;box-shadow:0 0 0 2px var(--bg);flex:none}.node .step{margin-right:7px}.node .step[hidden]{display:none}
aside a{color:var(--accent);text-decoration:none}aside a:hover{text-decoration:underline}
aside a[data-pick] code{color:var(--fg);border-bottom:1px dashed var(--muted)}aside a[data-pick]:hover{text-decoration:none}aside a[data-pick]:hover code{color:var(--accent);border-bottom-color:var(--accent)}
aside .chunk h3{display:flex;align-items:center;gap:8px;margin:18px 0 6px;font-size:16px;font-weight:700;color:var(--fg)}aside .chunk .csrc{color:var(--muted);font-weight:400;font-size:12px}aside ul.cl{padding-left:18px;margin:4px 0}aside ul.cl li{margin-bottom:6px;line-height:1.65}aside p.fw{margin:6px 0;line-height:1.65}aside .fsrc{color:var(--muted);font-size:12.5px;margin:-4px 0 4px}
aside{padding:14px 18px;background:var(--panel);overflow:auto;min-width:0}
#tip{position:fixed;z-index:50;max-width:360px;padding:6px 10px;border-radius:6px;background:var(--fg);color:var(--bg);font-size:12.5px;line-height:1.5;pointer-events:none;box-shadow:0 4px 12px #0004}#tip b{display:block;font-size:13px}#tip[hidden]{display:none}
aside .chunk h3[data-c],aside ul.cl li[data-c]{cursor:pointer;border-radius:6px}aside ul.cl li[data-c]{padding:2px 6px;margin-left:-6px}aside .chunk h3[data-c]{padding:2px 6px;margin-left:-6px}
aside .chunk h3[data-c]:hover,aside ul.cl li[data-c]:hover{background:var(--code)}
aside .chunk.on h3,aside ul.cl li.on{background:var(--acct-bg);box-shadow:inset 3px 0 0 var(--hl)}
aside .dbb{font-size:11px;padding:1px 7px;margin-left:4px;border-radius:5px;vertical-align:1px}
dialog#dbdlg{width:fit-content;min-width:min(640px,94vw);max-width:96vw;max-height:92vh;overflow:hidden;display:none;flex-direction:column;padding:0;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--fg)}dialog#dbdlg::backdrop{background:#0006}
#dbdlg .dh{position:sticky;top:0;display:flex;justify-content:space-between;align-items:center;gap:12px;padding:10px 14px;border-bottom:1px solid var(--line);background:var(--panel)}#dbdlg .dh span{display:flex;gap:6px}
dialog#dbdlg[open]{display:flex}#dbbody{padding:12px;overflow:auto;min-height:0;flex:1}#dbbody svg{display:block;max-width:none;height:auto}#dbbody .dbt{cursor:pointer}#dbbody .dbt:hover{fill:var(--accent)!important}.dbn{margin:0;padding:6px 14px 12px;font-size:12px;color:var(--muted)}.dbsrc{white-space:pre-wrap;font-size:12px}
aside ul.tr{list-style:none;padding:0;margin:3px 0 2px 2px;font-size:12.5px;line-height:1.55;color:var(--muted)}aside ul.tr li{margin:2px 0}aside ul.tr code{font-size:12px}
aside .rw{display:inline-block;font-size:11px;font-weight:700;padding:0 5px;border-radius:4px;margin:0 2px;line-height:17px}aside .rwr{color:var(--acct);background:var(--acct-bg)}aside .rww{color:var(--call);background:var(--call-bg)}aside .rwrw{color:var(--rsrc);background:var(--rsrc-bg)}
aside .snav{display:flex;align-items:center;gap:8px;margin:12px 0 4px;position:sticky;top:-14px;background:var(--panel);padding:6px 0;z-index:1}aside .snav span{flex:1;text-align:center;color:var(--muted);font-size:12.5px}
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
aside table.vals{margin:4px 0 0;border-collapse:collapse;font-size:11.5px;width:100%}aside table.vals td{border:0;border-top:1px dashed var(--line);padding:2px 4px;white-space:normal;font-family:inherit}aside table.vals td:first-child{white-space:nowrap;font-family:ui-monospace,monospace}
aside details.fd{margin:8px 0 4px;border:1px solid var(--line);border-radius:6px;padding:4px 2px;background:var(--panel)}aside details.fd>summary,aside details.fd>p,aside details.fd>ul{margin-left:6px;margin-right:6px}aside details.fd code{padding:0 1px}aside details.fd>summary{cursor:pointer;font-weight:600;font-size:12.5px;color:var(--accent)}aside details.fd[open]{background:var(--bg)}aside details.fd.in{margin:4px 0 0}aside details.fd>ul{padding-left:18px}aside details.fd>table.vals,aside details.fd>.exw{margin:4px 6px 4px;width:auto;max-width:calc(100% - 12px)}aside .figcap{margin:6px 0 0;color:var(--muted);font-size:12px}
aside .fig{overflow-x:auto;border:1px solid var(--line);border-radius:6px;background:var(--bg);margin:4px 0 10px}aside .figt{margin:8px 0 2px;font-weight:600;font-size:12.5px}
aside table.grid{border-collapse:collapse;width:100%;font-size:11px;line-height:1.35}aside table.grid th,aside table.grid td{border:1px solid var(--line);padding:3px 4px;text-align:center;vertical-align:middle;overflow-wrap:anywhere}
aside table.grid td,aside table.grid td:first-child,aside table.grid td:nth-child(2),aside table.grid td:nth-child(3){white-space:normal;font-family:inherit;font-size:inherit;overflow-wrap:anywhere}
aside table.grid th{background:var(--panel);color:var(--fg);font-weight:600}aside table.grid tr>th:first-child{text-align:left;white-space:normal}aside table.grid b{color:var(--hl)}aside table.grid code{font-size:10px;padding:0 1px}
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
const T=__DATA__, E=__EDGES__, GN=__GROUPS__, F=__FEATS__, S=__SEQS__, LO=__LAYOUT__; let ff=null, fs=null;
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
    d.innerHTML='<div class="hd" data-tip="'+t.id+'"><span class="step bdg" hidden></span><span class="nm">'+t.id+'</span><span class="sfx">'+t.id.slice(-2)+'</span></div><div class="ko">'+esc(t.ko)+' <small>· '+t.cols.length+'칼럼</small></div><ul>'+
    t.cols.map(c=>'<li title="'+esc(c.n+' '+c.t+' '+c.null+' — '+c.m)+'"><span class="k">'+(c.pk?'<i class="tag pk">PK</i>':'')+(c.fk?'<i class="tag fk">FK</i>':'')+(c.utc?'<i class="tag utc">UTC</i>':'')+(c.sq?'<i class="tag sq" title="시퀀스 '+c.sq+'">SQ</i>':'')+'</span><span class="c">'+c.n+'</span><span class="s">'+esc(c.s)+'</span></li>').join('')+'</ul>';
    cv.appendChild(d);el[t.id]=d;drag(d,t);});
  S.forEach(q=>{const d=document.createElement('div');d.className='seqbox';d.id='s-'+q.id;d.style.left=q.x+'px';d.style.top=q.y+'px';
    d.title=q.who+' · '+q.perm;d.innerHTML='<div class="hd"><span class="nm">'+q.id+'</span><span class="sfx">시퀀스</span></div><p class="sd">'+esc(q.desc)+'</p><ul>'+q.cols.map(c=>'<li><a href="#" data-pick="'+c.split('.')[0]+'">'+c+'</a></li>').join('')+'</ul>';
    d.querySelectorAll('[data-pick]').forEach(a=>a.onclick=ev=>{ev.preventDefault();go(a.dataset.pick);});cv.appendChild(d);});
  stack();layout();fit();
}
// 열마다 실제 높이로 쌓기 — 상자끼리 겹치지 않게(고정 좌표 대신)
function stack(){const GAP=58,GGAP=96,top={};
  LO.forEach(c=>{let y=c.align&&top[c.align]!==undefined?top[c.align]:70;
    c.items.forEach(it=>{if(it==='|'){y+=GGAP-GAP;return;}
      const sq=it.startsWith('seq:'),d=sq?document.getElementById('s-'+it.slice(4)):el[it],o=sq?S.find(q=>q.id===it.slice(4)):T.find(t=>t.id===it);
      d.style.left=c.x+'px';d.style.top=y+'px';o.x=c.x;o.y=y;top[it]=y;y+=d.offsetHeight+GAP;});});}
// 켜진 집합 S — 표를 고르면 그 표와 바로 이어진 표(+그 표가 쓰는 시퀀스), 기능·덩어리·단계를 고르면 그 동작 줄의 표·시퀀스, 아니면 전부(null)
function curSet(){if(sel){const L=linked(sel);S.forEach(q=>{if(q.cols.some(c=>c.split('.')[0]===sel))L.add(q.id);});return L;}
  if(ff!==null){const L=focus();(focusSeq()||new Set()).forEach(x=>L.add(x));return L;}return null;}
function rect(id){const d=el[id];return{x:d.offsetLeft,y:d.offsetTop,w:d.offsetWidth,h:d.offsetHeight};}
function side_pt(a,b){const ca={x:a.x+a.w/2,y:a.y+a.h/2},cb={x:b.x+b.w/2,y:b.y+b.h/2};
  if(Math.abs(cb.x-ca.x)>Math.abs(cb.y-ca.y)*1.2)return cb.x>ca.x?{x:a.x+a.w,y:Math.min(Math.max(cb.y,a.y+24),a.y+a.h-12)}:{x:a.x,y:Math.min(Math.max(cb.y,a.y+24),a.y+a.h-12)};
  return cb.y>ca.y?{x:Math.min(Math.max(cb.x,a.x+20),a.x+a.w-20),y:a.y+a.h}:{x:Math.min(Math.max(cb.x,a.x+20),a.x+a.w-20),y:a.y};}
// 선 끝 행 수 — 배경 있는 꼬리표(라이트·다크 모두 읽히게)
function pill(c,t,on){const w=t.length*6.3+7,h=16,x=c.a==='end'?c.x-w+4:c.x-4,y=c.y-11.5;
  return '<g class="pill'+(on?' hl':'')+'"><rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="8"/><text class="card" x="'+(x+w/2)+'" y="'+(y+12)+'" text-anchor="middle">'+t+'</text></g>';}
function layout(){
  GN.forEach(([k])=>{const ns=T.filter(t=>t.g===k&&!el[t.id].classList.contains('hide'));const g=document.getElementById('g-'+k);
    if(!ns.length){g.classList.add('hide');return;}g.classList.remove('hide');
    const rs=ns.map(t=>rect(t.id));const x=Math.min(...rs.map(r=>r.x))-14,y=Math.min(...rs.map(r=>r.y))-20,X=Math.max(...rs.map(r=>r.x+r.w))+14,Y=Math.max(...rs.map(r=>r.y+r.h))+14;
    Object.assign(g.style,{left:x+'px',top:y+'px',width:(X-x)+'px',height:(Y-y)+'px'});});
  const rs=T.filter(t=>!el[t.id].classList.contains('hide')).map(t=>rect(t.id)).concat(S.map(q=>{const d=document.getElementById('s-'+q.id);return{x:d.offsetLeft,y:d.offsetTop,w:d.offsetWidth,h:d.offsetHeight};}));if(rs.length){cw=Math.max(...rs.map(r=>r.x+r.w))+60;ch=Math.max(...rs.map(r=>r.y+r.h))+40;}cv.style.width=cw+'px';cv.style.height=ch+'px';
  let s='<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" class="arrow"/></marker><marker id="arh" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="var(--hl)"/></marker></defs>';
  const placed=[],SS=curSet();
  E.forEach((e,i)=>{const hidden=el[e.c].classList.contains('hide')||el[e.p].classList.contains('hide');if(hidden)return;
    // 선은 양 끝이 켜진 집합 S에 있을 때만(표를 고르면 그 표에 닿은 선만) — 꼬리표·FK 이름도 선을 따른다
    const touch=!sel||e.c===sel||e.p===sel,lit=(!SS||(SS.has(e.c)&&SS.has(e.p)))&&touch;
    const on=!!sel&&lit, dim=!lit;const cls='edge'+(e.own?'':' ref')+(on?' hl':'')+(dim?' dim':'');
    let d,lx,ly;
    let c1,c2;const nb=(p,q,o)=>{const dx=q.x-p.x,dy=q.y-p.y;if(Math.abs(dx)>Math.abs(dy)){const sg=dx<0?-1:1;return {x:p.x+sg*5,y:p.y-6,a:sg<0?'end':'start'};}const sg=dy<0?-1:1;return {x:p.x+(o?-6:6),y:p.y+(sg<0?-7:18),a:o?'end':'start'};};
    if(e.route==='right'){const a=rect(e.c),b=rect(e.p),x0=Math.max(a.x+a.w,b.x+b.w)+14,p1={x:a.x+a.w,y:a.y+22},p2={x:b.x+b.w,y:b.y+b.h-22};
      d='M'+p1.x+','+p1.y+' H'+x0+' V'+p2.y+' H'+p2.x;lx=x0+4;ly=(p1.y+p2.y)/2;c1={x:p1.x+4,y:p1.y+16,a:'start'};c2={x:p2.x+4,y:p2.y-6,a:'start'};
      [c1,c2].forEach(c=>{while(placed.some(q=>Math.abs(q.x-c.x)<34&&Math.abs(q.y-c.y)<18))c.y+=18;placed.push(c);});}
    else if(e.route==='upleft'){const a=rect(e.c),b=rect(e.p),p1={x:a.x+40,y:a.y},p2={x:b.x+b.w,y:b.y+b.h-24};
      d='M'+p1.x+','+p1.y+' V'+p2.y+' H'+p2.x;lx=p1.x+6;ly=(p1.y+p2.y)/2;c1={x:p1.x+6,y:p1.y-7,a:'start'};c2={x:p2.x+6,y:p2.y-6,a:'start'};
      [c1,c2].forEach(c=>{while(placed.some(q=>Math.abs(q.x-c.x)<34&&Math.abs(q.y-c.y)<18))c.x+=30;placed.push(c);});}
    else if(e.c===e.p){const r=rect(e.c);const x=r.x+r.w,y=r.y+r.h-40;d='M'+x+','+y+' c40,0 40,30 0,30';lx=x+8;ly=y+48;c1={x:x+6,y:y-6,a:'start'};c2={x:x+6,y:y+44,a:'start'};}
    else{const a=rect(e.c),b=rect(e.p),p1=side_pt(a,b),p2=side_pt(b,a);c1=nb(p1,p2,0);c2=nb(p2,p1,1);[c1,c2].forEach(c=>{while(placed.some(q=>Math.abs(q.x-c.x)<34&&Math.abs(q.y-c.y)<18))c.x+=(c.a==='end'?-30:30);placed.push(c);});
      const h=Math.abs(p2.x-p1.x)>Math.abs(p2.y-p1.y);
      d=h?'M'+p1.x+','+p1.y+' C'+(p1.x+p2.x)/2+','+p1.y+' '+(p1.x+p2.x)/2+','+p2.y+' '+p2.x+','+p2.y:'M'+p1.x+','+p1.y+' C'+p1.x+','+(p1.y+p2.y)/2+' '+p2.x+','+(p1.y+p2.y)/2+' '+p2.x+','+p2.y;
      lx=(p1.x+p2.x)/2+4;ly=(p1.y+p2.y)/2-4;}
    s+='<g class="eg" data-c="'+e.c+'" data-p="'+e.p+'">'+(dim?'':'<path class="hit" d="'+d+'"/>')+'<path class="'+cls+'" d="'+d+'" marker-end="url(#'+(on?'arh':'ar')+')"/>'+(dim?'':'<text class="elab'+(on?' hl':'')+'" x="'+lx+'" y="'+ly+'">'+esc(e.c+' → '+e.p+' : '+e.label)+'</text>'+pill(c1,e.cc,on)+pill(c2,e.pc,on))+'</g>';});
  // 시퀀스 → 쓰는 칼럼: 재고 묶음 왼쪽 가장자리 밖으로 돌려 그 칼럼 줄 높이에서 표로
  const cr=cv.getBoundingClientRect();
  S.forEach(q=>{const b=document.getElementById('s-'+q.id);if(!b||b.classList.contains('hide'))return;const sx=b.offsetLeft;
    q.cols.forEach((tc,k)=>{const sy=b.offsetTop+16+k*10;const [tn,cn]=tc.split('.');const n=el[tn];if(!n||n.classList.contains('hide'))return;
      const li=[...n.querySelectorAll('li')].find(x=>x.querySelector('.c').textContent===cn);if(!li)return;
      const ly=(li.getBoundingClientRect().top+li.getBoundingClientRect().height/2-cr.top)/z,gx=Math.min(sx,n.offsetLeft)-10-k*7;
      s+='<path class="edge seq'+((SS&&!(SS.has(q.id)&&SS.has(tn)&&(!sel||tn===sel)))?' dim':'')+'" data-t="'+tn+'" d="M'+sx+','+sy+' H'+gx+' V'+ly+' H'+n.offsetLeft+'" marker-end="url(#ar)"/>';});});
  sv.innerHTML=s;
}
function drag(d,t){let sx,sy,ox,oy,moved;
  d.addEventListener('pointerdown',ev=>{ev.stopPropagation();sx=ev.clientX;sy=ev.clientY;ox=d.offsetLeft;oy=d.offsetTop;moved=false;d.setPointerCapture(ev.pointerId);d.style.cursor='grabbing';});
  d.addEventListener('pointermove',ev=>{if(!d.hasPointerCapture(ev.pointerId))return;const dx=(ev.clientX-sx)/z,dy=(ev.clientY-sy)/z;if(Math.abs(dx)+Math.abs(dy)>3)moved=true;
    if(moved){d.style.left=Math.max(0,ox+dx)+'px';d.style.top=Math.max(0,oy+dy)+'px';layout();}});
  d.addEventListener('pointerup',ev=>{d.releasePointerCapture(ev.pointerId);d.style.cursor='';if(!moved)pick(t.id);});}
function linked(id){const s=new Set([id]);E.forEach(e=>{if(e.c===id)s.add(e.p);if(e.p===id)s.add(e.c);});return s;}
function feat(i){ff=(ff===i)?null:i;sel=null;fs=null;const FS=ff!==null?new Set(F[ff].tables):null;
  document.querySelectorAll('[data-f]').forEach(b=>b.classList.toggle('on',+b.dataset.f===ff));
  T.forEach(t=>{el[t.id].classList.remove('sel');el[t.id].classList.toggle('dim',!!FS&&!FS.has(t.id));if(t===T[T.length-1])seqDim();
    const b=el[t.id].querySelector('.step'),n=ff!==null?F[ff].first[t.id]:null;b.textContent=n||'';b.hidden=!n;});layout();panel();side.scrollTop=0;}
function go(id){pick(id);if(sel&&matchMedia('(max-width:900px)').matches)side.scrollIntoView({block:'start'});}
// 기능 안에서 고른 덩어리(줄)의 표만 켠다. fs={c,l}, l===null이면 덩어리 전체
function focus(){if(ff===null)return null;const f=F[ff];if(!fs)return new Set(f.tables);const c=f.chunks[fs.c];
  return new Set(fs.l===null?c.lines.flatMap(l=>l.t):c.lines[fs.l].t);}
function steps(){return F[ff].chunks.flatMap((c,ci)=>c.lines.map((_l,li)=>({c:ci,l:li})));}
function step(c,l){fs=(fs&&fs.c===c&&fs.l===l)?null:{c,l};sel=null;pick(null);}
function nav(d){const S=steps();let i=fs&&fs.l!==null?S.findIndex(x=>x.c===fs.c&&x.l===fs.l):-1;
  if(i<0)i=fs?S.findIndex(x=>x.c===fs.c)-(d>0?1:0):(d>0?-1:S.length);i=Math.min(S.length-1,Math.max(0,i+d));fs=S[i];sel=null;pick(null);}
function pick(id){sel=(id!==null&&sel===id)?null:id;const L=sel?linked(sel):focus();
  T.forEach(t=>{el[t.id].classList.toggle('sel',t.id===sel);el[t.id].classList.toggle('dim',!!L&&!L.has(t.id));});seqDim();layout();panel();}
// 시퀀스 상자 강조 — 단계·덩어리·기능을 고르면 그 동작 줄에 나온 시퀀스만, 표를 고르면 그 표가 쓰는 시퀀스만
function focusSeq(){if(ff===null)return null;const f=F[ff];if(!fs)return new Set(f.seqs||[]);const c=f.chunks[fs.c];
  return new Set((fs.l===null?c.lines:[c.lines[fs.l]]).flatMap(l=>l.sq||[]));}
function seqDim(){const Q=sel?null:focusSeq();S.forEach(q=>{const on=sel?q.cols.some(c=>c.split('.')[0]===sel):(Q?Q.has(q.id):true);
  document.getElementById('s-'+q.id).classList.toggle('dim',!on);});}
// 단계마다 DB 흐름(모달) — 동작 줄을 작은 시퀀스 그림으로. 참여자 BCM · 나온 표(순서대로) · 벤더(나올 때만), 커밋 구간은 회색 묶음
const dlg=document.getElementById('dbdlg');let dbAt=null,dbN=0;
function dbDark(){const t=document.documentElement.getAttribute('data-theme');return t?t==='dark':matchMedia('(prefers-color-scheme: dark)').matches;}
// 앞 단계에서 연 트랜잭션(잠금 뒤 커밋 없이 끝난 단계)이 이 단계까지 이어지는지 — 주소 발급처럼 여러 단계에 걸친 것
function dbOpenTx(c,l){let open=false;for(const x of steps()){if(x.c===c&&x.l===l)break;F[ff].chunks[x.c].lines[x.l].acts.forEach(a=>{if(a.k==='커밋')open=false;else if((a.d||'').includes('FOR UPDATE'))open=true;});}return open;}
// 긴 글은 낱말 경계에서 약 30자마다 줄을 나눈다(" / "로 나눈 곳은 그 자리에서)
const dbWrap=(s,n=30)=>s.split(' / ').map(p=>{const ls=[];let cur='';p.split(' ').forEach(w=>{if(cur&&(cur+' '+w).length>n){ls.push(cur);cur=w;}else cur=cur?cur+' '+w:w;});if(cur)ls.push(cur);return ls.join('<br/>');}).join('<br/>');
function dbText(l,open){const ts=l.t.concat(l.sq||[]),cl=x=>dbWrap(String(x).replace(/[;#]/g,' ').replace(/`/g,'')),out=['sequenceDiagram','  participant B as BCM'];
  ts.forEach((t,i)=>out.push('  participant T'+i+' as '+t));if(l.acts.some(a=>a.k==='벤더'))out.push('  participant V as 벤더');
  // 회색 묶음 = 앞 경계(단계 처음·벤더·커밋) 뒤 첫 잠금(FOR UPDATE) 줄부터, 잠금 줄이 없으면 경계부터 커밋까지
  let buf=[];const flush=()=>{buf.forEach(x=>out.push(...x.m));buf=[];};
  const msg=a=>{const v=a.k==='벤더',id=v?'V':'T'+ts.indexOf(a.t);
    const r=['  B->>'+id+': '+(v?'':a.k+' — ')+cl(a.d)];if(a.r)r.push('  '+id+'-->>B: '+cl(a.r));return r;};
  l.acts.forEach(a=>{if(a.k==='커밋'){let s=open===true?0:buf.findIndex(x=>x.a.d.includes('FOR UPDATE'));if(s<0)s=0;open=false;
      const pre=buf.slice(0,s),grp=buf.slice(s),hi=Math.max(-1,...grp.map(x=>ts.indexOf(x.a.t)));
      const note='  note over B,'+(hi>=0?'T'+hi:'B')+': 커밋'+(a.d?' — '+cl(a.d):'');
      pre.forEach(x=>out.push(...x.m));
      if(grp.length){out.push('  rect rgba(127, 127, 127, 0.15)');grp.forEach(x=>out.push(...x.m));out.push(note,'  end');}else out.push(note);buf=[];}
    else if(a.k==='메모'){buf.push({a:{k:'메모',d:'',t:''},m:['  note over B,'+(l.acts.some(x=>x.k==='벤더')?'V':'T'+(ts.length-1))+': '+cl(a.d)]});}
    else if(a.k==='벤더'){flush();out.push(...msg(a));}else{if((a.d||'').includes('FOR UPDATE'))open=open||'here';buf.push({a,m:msg(a)});}});
  if(open&&buf.length){let s=open==='here'?buf.findIndex(x=>x.a.d.includes('FOR UPDATE')):0;if(s<0)s=0;
    const pre=buf.slice(0,s),grp=buf.slice(s),hi=Math.max(-1,...grp.map(x=>ts.indexOf(x.a.t)));pre.forEach(x=>out.push(...x.m));
    out.push('  rect rgba(127, 127, 127, 0.15)');grp.forEach(x=>out.push(...x.m));out.push('  note over B,'+(hi>=0?'T'+hi:'B')+': 같은 트랜잭션 계속 — 커밋은 뒤 단계','  end');buf=[];}
  flush();return out.join('\n');}
function dbOpen(c,l){dbAt={c,l};fs={c,l};sel=null;pick(null);const f=F[ff],ch=f.chunks[c],ln=ch.lines[l],S=steps(),i=S.findIndex(x=>x.c===c&&x.l===l);
  const tmp=document.createElement('div');tmp.innerHTML=ln.name;
  const cn=document.createElement('div');cn.innerHTML=ch.name;
  document.getElementById('dbt').textContent=f.name+' · '+String.fromCharCode(0x2460+(+ch.num)-1)+' '+cn.textContent+' · '+tmp.textContent+' ('+(i+1)+'/'+S.length+')';
  document.getElementById('dbprev').disabled=i<=0;document.getElementById('dbnext').disabled=i>=S.length-1;
  const body=document.getElementById('dbbody'),src=dbText(ln,dbOpenTx(c,l));
  if(!dlg.open)dlg.showModal();
  body.innerHTML='';const my=++dbN;
  if(!window.mermaid){body.innerHTML='<pre class="dbsrc">'+esc(src)+'</pre>';return;}
  mermaid.initialize({startOnLoad:false,theme:dbDark()?'dark':'default',securityLevel:'strict',sequence:{useMaxWidth:false,mirrorActors:false,width:110,actorMargin:20}});
  mermaid.render('dbsq'+my,src).then(r=>{if(my!==dbN)return;body.innerHTML=r.svg;
    // 표가 많아 모달보다 넓으면 70%까지는 줄여 맞추고, 더 넓으면 가로로 밀어 본다
    const sv=body.querySelector('svg'),sw=sv.getBoundingClientRect().width,cw=body.clientWidth-24;if(sw>cw&&cw/sw>=0.7)sv.style.width=cw+'px';
    body.querySelectorAll('text').forEach(x=>{const t=x.textContent.trim();if(ln.t.includes(t)){x.classList.add('dbt');x.addEventListener('click',()=>{dlg.close();go(t);});}});},
    e=>{if(my===dbN)body.innerHTML='<pre class="dbsrc">'+esc(src)+'</pre>';});}
document.getElementById('dbprev').onclick=()=>{const S=steps(),i=S.findIndex(x=>x.c===dbAt.c&&x.l===dbAt.l);if(i>0)dbOpen(S[i-1].c,S[i-1].l);};
document.getElementById('dbnext').onclick=()=>{const S=steps(),i=S.findIndex(x=>x.c===dbAt.c&&x.l===dbAt.l);if(i<S.length-1)dbOpen(S[i+1].c,S[i+1].l);};
document.getElementById('dbx').onclick=()=>dlg.close();
dlg.addEventListener('click',ev=>{if(ev.target===dlg)dlg.close();});
function panel(){if(!sel&&ff!==null){const f=F[ff];side.innerHTML='<h2>'+esc(f.name)+'</h2><div class="fsrc">'+f.src+'</div><p class="fw"><b>무엇</b> '+f.what+'</p><p class="fw"><b>왜</b> '+f.why+'</p>'+(f.core?'<p class="fw"><b>핵심</b> '+f.core+'</p>':'')+
  (()=>{const S=steps(),i=fs&&fs.l!==null?S.findIndex(x=>x.c===fs.c&&x.l===fs.l):-1;
    return '<div class="snav"><button data-nav="-1">◀ 이전</button><span>'+(fs?(fs.l===null?'덩어리 '+F[ff].chunks[fs.c].num+' 전체':(i+1)+' / '+S.length):'단계 '+S.length+'개 — 덩어리·줄을 누르면 그 표만')+'</span><button data-nav="1">다음 ▶</button></div>';})()+
  f.chunks.map((c,ci)=>'<div class="chunk'+(fs&&fs.c===ci&&fs.l===null?' on':'')+'"><h3 data-c="'+ci+'"><span class="bdg">'+c.num+'</span>'+c.name+' <span class="csrc">'+c.src+'</span></h3><ul class="cl">'+
    c.lines.map((l,li)=>'<li data-c="'+ci+'" data-l="'+li+'"'+(fs&&fs.c===ci&&fs.l===li?' class="on"':'')+'><b>'+l.name+':</b> '+l.body+' <button class="dbb" data-db="'+ci+','+li+'" title="이 단계의 조회·저장 순서">DB 흐름 보기</button><ul class="tr">'+l.roles.map(r=>'<li><a href="#" data-pick="'+r.t+'"><code>'+r.t+'</code></a> <span class="rw rw'+(r.rw==='쓰기'?'w':r.rw==='읽기'?'r':'rw')+'">'+r.rw+'</span> '+r.d+'</li>').join('')+'</ul></li>').join('')+'</ul></div>').join('')+
  '<h3>읽거나 쓰는 테이블 '+f.tables.length+'개</h3><ul class="tlist">'+
  f.tables.map(id=>{const t=T.find(x=>x.id===id);return '<li><a href="#" data-pick="'+id+'"><code>'+id+'</code></a> '+esc(t.ko)+'</li>';}).join('')+'</ul>';
  side.querySelectorAll('[data-pick]').forEach(a=>a.onclick=ev=>{ev.preventDefault();ev.stopPropagation();go(a.dataset.pick);});
  side.querySelectorAll('.csrc a').forEach(a=>a.addEventListener('click',ev=>ev.stopPropagation()));
  side.querySelectorAll('.dbb').forEach(x=>x.onclick=ev=>{ev.stopPropagation();const [c,l]=x.dataset.db.split(',').map(Number);dbOpen(c,l);});
  side.querySelectorAll('[data-c]').forEach(x=>x.onclick=()=>step(+x.dataset.c,x.dataset.l===undefined?null:+x.dataset.l));
  side.querySelectorAll('[data-nav]').forEach(x=>x.onclick=()=>nav(+x.dataset.nav));
  const on=side.querySelector('.chunk.on h3,li.on');if(on)on.scrollIntoView({block:'nearest'});return;}
  if(!sel){side.innerHTML='<p style="color:var(--muted)">테이블을 누르면 설명이 나옵니다.</p><h3>테이블 '+T.length+'개</h3><ul class="tlist">'+
  T.map(t=>'<li><a href="#" data-pick="'+t.id+'"><code>'+t.id+'</code></a> '+esc(t.ko)+' <span style="color:var(--muted)">· '+esc(t.gname)+'</span></li>').join('')+'</ul>';
  side.querySelectorAll('[data-pick]').forEach(a=>a.onclick=ev=>{ev.preventDefault();go(a.dataset.pick);});return;}
  const t=T.find(x=>x.id===sel);const rel=E.filter(e=>e.c===sel||e.p===sel).map(e=>e.p+' '+e.pc+' — '+e.cc+' '+e.c+(e.c===e.p?' (자기 참조)':'')+' · '+(e.own?'소유':'참조')+' '+e.label+' — '+e.why);
  side.innerHTML=(ff!==null?'<p><a href="#" id="back">← '+esc(F[ff].name)+' 목록으로</a></p>':'')+'<h2 data-tip="'+t.id+'">'+t.id+'</h2><div style="color:var(--muted)">'+esc(t.ko)+' · '+esc(t.gname)+'</div>'+
  '<h3>목적</h3><p>'+esc(t.purpose)+'</p><h3>이 테이블이 없으면</h3><p>'+esc(t.without)+'</p>'+
  '<h3>키·제약·인덱스</h3><ul>'+t.keys.slice(0,t.keys.length>6?5:6).map(k=>'<li>'+esc(k)+'</li>').join('')+'</ul>'+
  (t.keys.length>6?'<details class="fd"><summary>나머지 '+(t.keys.length-5)+'줄 보기</summary><ul>'+t.keys.slice(5).map(k=>'<li>'+esc(k)+'</li>').join('')+'</ul></details>':'')+
  '<h3>관계(부모 행 수 — 자식 행 수)</h3><ul>'+(rel.length?rel.map(r=>'<li>'+esc(r)+'</li>').join(''):'<li>다른 테이블과 FK 없음</li>')+'</ul>'+
  (()=>{const qs=S.filter(q=>q.cols.some(c=>c.split('.')[0]===t.id));return qs.length?'<h3>시퀀스</h3><ul>'+qs.map(q=>'<li><code>'+q.id+'</code> → '+q.cols.map(esc).join(' · ')+' — '+esc(q.who)+' · '+esc(q.perm)+'</li>').join('')+'</ul>':'';})()+
  '<h3>앱</h3><p><b>쓰기</b> '+esc(t.write)+'<br><b>읽기</b> '+esc(t.read)+'</p>'+
  '<h3>칼럼</h3><table>'+t.cols.map(c=>'<tr><td>'+c.n+'</td><td>'+esc(c.t)+'<br><span style="color:var(--muted)">'+c.null+'</span></td><td>'+esc(c.m)+(c.w?'<br><span style="color:var(--muted)">없으면: '+esc(c.w)+'</span>':'')+
    (t.vals[c.n]?'<details class="fd in"><summary>값 '+t.vals[c.n].length+'개 보기</summary><table class="vals">'+t.vals[c.n].map(v=>'<tr><td>'+v[0]+'</td><td>'+v[1]+'</td></tr>').join('')+'</table></details>':'')+'</td></tr>').join('')+'</table>'+
  // 세 번호 그림 — 칼럼 표 바로 아래, 기본 접기(누르면 펼침)
  (t.fig?'<details class="fd figd"><summary>세 번호 그림 보기(stck_no·rnd_no·rnd_seq)</summary><p class="figcap">'+esc(t.fig.cap)+'</p>'+t.fig.blocks.map((b,i)=>'<p class="figt">'+b.title+'</p><div class="fig" id="fig'+i+'"><table class="grid"><tr>'+b.hd.map(h=>'<th>'+h+'</th>').join('')+'</tr>'+
    b.rows.map(r=>'<tr>'+r.map((x,j)=>j?'<td>'+x+'</td>':'<th>'+x+'</th>').join('')+'</tr>').join('')+'</table></div>').join('')+'<ul>'+t.fig.lines.map(x=>'<li>'+x+'</li>').join('')+'</ul></details>':'')+
  '<details class="fd"><summary>예 보기('+t.ex.rows.length+'행)</summary>'+(t.ex.cap?'<p class="figcap">'+esc(t.ex.cap)+'</p>':'')+'<div class="exw"><table class="ex"><tr>'+t.ex.hd.map(h=>'<th>'+h+'</th>').join('')+'</tr>'+
  t.ex.rows.map(r=>'<tr>'+r.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</table></div></details>';
  side.scrollTop=0;const bk=document.getElementById('back');if(bk)bk.onclick=ev=>{ev.preventDefault();pick(sel);};}
function filt(){T.forEach(t=>{const ok=(!gf.size||gf.has(t.g))&&(!af.size||t.apps.some(a=>af.has(a)));el[t.id].classList.toggle('hide',!ok);});
  S.forEach(q=>document.getElementById('s-'+q.id).classList.toggle('hide',!q.cols.some(c=>!el[c.split('.')[0]].classList.contains('hide'))));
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
// 표 이름 말풍선: 한글 이름 — 제목, 목적 첫 문장(마우스만, 터치는 누르면 상세)
const tip=document.createElement('div');tip.id='tip';tip.hidden=true;document.body.appendChild(tip);let tipAt=null;
document.addEventListener('pointerover',ev=>{if(ev.pointerType!=='mouse')return;const a=ev.target.closest('[data-tip],[data-pick]');if(!a||a===tipAt)return;
  const t=T.find(x=>x.id===(a.dataset.tip||a.dataset.pick));if(!t)return;tipAt=a;tip.innerHTML='<b>'+esc(t.ko)+' — '+esc(t.title)+'</b>'+esc(t.p1);tip.hidden=false;
  const r=a.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;let x=Math.min(Math.max(8,r.left),innerWidth-w-8),y=r.bottom+6;if(y+h>innerHeight-8)y=Math.max(8,r.top-h-6);
  tip.style.left=x+'px';tip.style.top=y+'px';});
document.addEventListener('pointerout',ev=>{if(tipAt&&!(ev.relatedTarget&&tipAt.contains(ev.relatedTarget))&&ev.target.closest('[data-tip],[data-pick]')===tipAt){tip.hidden=true;tipAt=null;}});
['pointerdown','wheel','scroll'].forEach(k=>document.addEventListener(k,()=>{tip.hidden=true;tipAt=null;},{capture:true,passive:true}));
// 값 표 칸(HTML) → MD 글자: 태그를 지우고 엔티티를 글자로
const txt=h=>{const d=document.createElement('div');d.innerHTML=h;return d.textContent;};
document.getElementById('md').onclick=()=>{let m='# BCM 테이블 — 테이블·칼럼\n\n정본: account.md 5절 · ledger.md 4절(확정) · transfer.md 10절 · events.md 5절(확정)\n';
  if(S.length)m+='\n## 시퀀스\n\n| 시퀀스 | 쓰는 칼럼 | 누가 받나 | 권한 |\n|---|---|---|---|\n'+S.map(q=>'| `'+q.id+'` | '+q.cols.map(c=>'`'+c+'`').join('<br>')+' | '+q.who+' | '+q.perm+' |').join('\n')+'\n';
  m+='\n## 기능별 표\n\n| 기능 | 하는 일 | 표 |\n|---|---|---|\n'+F.map(f=>'| '+f.name+' | '+f.desc+' | '+f.tables.map(x=>'`'+x+'`').join('<br>')+' |').join('\n')+'\n';
  T.forEach(t=>{m+='\n## '+t.id+' — '+t.ko+'\n\n목적: '+t.purpose+'\n\n이 표가 없으면: '+t.without+'\n\n| 칼럼 | 타입 | NULL | 키 | 뜻 |\n|---|---|---|---|---|\n'+
    t.cols.map(c=>'| `'+c.n+'` | '+c.t+' | '+c.null+' | '+[c.pk?'PK':'',c.fk?'FK':''].filter(Boolean).join('·')+' | '+c.m.replace(/\|/g,'\\|')+(c.w?' — 없으면: '+c.w.replace(/\|/g,'\\|'):'')+(t.vals[c.n]?' — '+t.vals[c.n].map(v=>txt(v[0])+' '+txt(v[1])).join(' · '):'')+' |').join('\n')+'\n'+
    '\n예'+(t.ex.cap?' — '+t.ex.cap:'')+'\n\n| '+t.ex.hd.join(' | ')+' |\n|'+t.ex.hd.map(()=>'---|').join('')+'\n'+t.ex.rows.map(r=>'| '+r.map(x=>x.replace(/\|/g,'\\|')).join(' | ')+' |').join('\n')+'\n';});
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([m],{type:'text/markdown'}));a.download='tables.md';a.click();};
build();panel();
const qs=new URLSearchParams(location.search),q=qs.get('sel');if(q&&el[q])pick(q);
"""

SQ_LEGEND = ' <b class="tag sq">SQ</b>(이름 붙은 시퀀스가 채우는 칼럼 — 점선 상자와 가는 점선)' if seqs else ""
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
<span class="canon">정본: account.md 5절(확정 — 사용자 2026-12-03) · ledger.md 4절(확정 — 사용자 2026-12-11) · transfer.md 10절·events.md 5절(확정 — 사용자 2026-12-12)</span>
<span class="btns"><span class="theme-seg" role="group" aria-label="화면 테마"><button type="button" data-theme-pick="auto" aria-pressed="false">자동</button><button type="button" data-theme-pick="light" aria-pressed="true">라이트</button><button type="button" data-theme-pick="dark" aria-pressed="false">다크</button></span><button id="md">MD 내보내기</button><button id="all">전체 보기</button></span></div>
<div class="legend row2">상자를 끌어 옮기고, 누르면 연결된 테이블을 강조하고 옆에 설명을 띄웁니다. 빈 곳을 끌면 화면 이동, 휠로 확대·축소. 선에 마우스를 올리면 FK 이름, 표 이름에 올리면 표 설명이 보입니다. 예 표의 시각은 UTC(<code>Z</code>, 한국 시각 = UTC + 9시간)입니다.</div>
<div class="legend row2"><i></i>실선: 소유(부모 없으면 자식 무의미) &nbsp; <i class="d"></i>점선: 참조 &nbsp; <b class="tag pk">PK</b> <b class="tag fk">FK</b> <b class="tag utc">UTC</b>(시각 칼럼 — UTC){SQ_LEGEND} &nbsp; 선 끝 숫자 = 그 표 쪽 행 수(1 · 0..1 · N · 0..N, N = 1 이상)</div>
<div class="row"><span>묶음</span>{gbtn}</div>
<div class="row"><span>앱</span>{abtn}</div>
<div class="row"><span>기능</span>{fbtn}</div></header>
<div class="view"><div class="main" id="main"><div class="stage" id="stage"><div class="canvas" id="canvas"><svg class="edges" id="edges"></svg></div>
<div class="zoom"><button id="zout" title="축소">−</button><button id="zin" title="확대">+</button><button id="zfit">화면에 맞춤</button></div></div>
<div class="grip" id="grip" title="끌어서 설명 폭 조절"></div><aside id="side"></aside></div></div>
<dialog id="dbdlg" aria-label="DB 흐름"><div class="dh"><b id="dbt"></b><span><button id="dbprev">◀ 이전 단계</button><button id="dbnext">다음 단계 ▶</button><button id="dbx">닫기</button></span></div><div id="dbbody"></div><p class="dbn">표 이름을 누르면 표 설명으로 갑니다. 회색 묶음은 한 트랜잭션(커밋까지).</p></dialog>
<script src="{MERMAID}"></script>
<script>{JS.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__EDGES__", json.dumps(edges, ensure_ascii=False)).replace("__GROUPS__", json.dumps(GROUPS, ensure_ascii=False)).replace("__FEATS__", json.dumps(FEATS, ensure_ascii=False)).replace("__SEQS__", json.dumps(seqs, ensure_ascii=False)).replace("__LAYOUT__", json.dumps(LAYOUT, ensure_ascii=False))}</script>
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
