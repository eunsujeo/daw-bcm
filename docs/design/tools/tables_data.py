"""BCM 테이블 관계도의 데이터 — SOURCES의 설계 정본에서 칼럼 표를 읽는다(render_tables.py가 씀)."""
import html
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
# 읽을 설계 정본 — (문서, 표 설계 절 번호). 기능이 더해지면 그 기능 문서를 여기에 더한다
SOURCES = [("docs/design/sequences/account.md", 5), ("docs/design/sequences/ledger.md", 4),
           ("docs/design/sequences/transfer.md", 10), ("docs/design/sequences/events.md", 5)]
DOCS = {p: open(f"{ROOT}/{p}", encoding="utf-8").read() for p, _ in SOURCES}


def design(p, n):
    """문서 p의 n절(표 설계) — '## n. '부터 다음 '## '까지."""
    t = DOCS[p]
    a = t.index(f"\n## {n}. ") + 1
    b = t.find("\n## ", a)
    return t[a: b if b >= 0 else len(t)]


def table_chunks(p, n):
    """n절 안 표 절('### n.k ' 제목에 `bcm_…`가 있는 절이 처음부터 이어진 곳) — [(제목 줄, 본문)]."""
    d = design(p, n)
    hs = list(re.finditer(rf"^### {n}\.\d+ .*$", d, re.M))
    out = []
    for k, m in enumerate(hs):
        if not re.search(r"`bcm_[a-z_]+`", m.group(0)):
            break
        out.append((m.group(0), d[m.start(): hs[k + 1].start() if k + 1 < len(hs) else len(d)]))
    assert out, (p, n, "표 절이 없음")
    return out


DESIGNS = [(p, n, design(p, n)) for p, n in SOURCES]
CHUNKS = [c for p, n in SOURCES for c in table_chunks(p, n)]
MD = "\n".join(body for _, body in CHUNKS)  # 표 절 본문 전부(정본 문서들)


def tables_in(text):
    """(표 이름, [행]) 목록. 표 이름은 표 바로 위 `bcm_...` 줄 또는 절 제목의 첫 표."""
    out = []
    lines = text.split("\n")
    i = 0
    current = None
    m = re.search(r"`(bcm_[a-z_]+)`", lines[0])
    current = m.group(1) if m else None
    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^`(bcm_[a-z_]+)`", ln)
        if m:
            current = m.group(1)
        if ln.startswith("| 칼럼 | 타입 | NULL | 뜻 |"):
            rows = []
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split(" | ")]
                rows.append(cells)
                i += 1
            out.append((current, rows))
            continue
        i += 1
    return out


def clean(t):
    t = re.sub(r"\b(FB|DFNS)-[A-Z]+-\d+(·(FB|DFNS)-[A-Z]+-\d+)*", "", t)
    t = re.sub(r",?\s*\d+절 머리", "", t)  # "5절 머리"는 통째로 — 남으면 "(… 머리)"로 보임
    t = re.sub(r"(?<!벤더별 차이)(?<!벤더별 차이 )(?<![\d.·])(,?\s*)\d+(\.\d+)?절(\s*`nm_prfx`)?", "", t)
    t = t.replace("(common.md)", "")
    t = re.sub(r"\(\s*\)", "", t)
    t = re.sub(r"\(\s+", "(", t)
    t = re.sub(r"\(\s*,\s*", "(", t)
    t = re.sub(r"\s+\)", ")", t)
    t = t.replace("(사용자 2026-11-30) — ", "— ")
    t = re.sub(r"\s{2,}", " ", t).strip()
    return t


def md_inline(t):
    t = html.escape(t)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", t)


TABLES = {}
ORDER = []
for _h, _body in CHUNKS:
    for name, rows in tables_in(_body):
        TABLES[name] = rows
        ORDER.append(name)

# 표마다 손으로 쓴 짧은 설명(정본은 SOURCES의 표 설계 절)
INFO = {
    "bcm_acnt_m": dict(
        title="계정", group="계정",
        write="bcm-api", read="bcm-api · bcm-executor · bcm-relay"),
    "bcm_stck_m": dict(
        title="계정 지갑 재고", group="재고",
        write="bcm-scheduler · bcm-api · bcm-relay", read="같음"),
    "bcm_acnt_addr_m": dict(
        title="계정 주소", group="계정",
        write="bcm-api · bcm-scheduler", read="bcm-api · bcm-scheduler · bcm-relay · bcm-executor"),
    "bcm_acnt_ast_m": dict(
        title="계정 매핑", group="계정",
        write="bcm-api", read="bcm-api · bcm-relay"),
    "bcm_acnt_ast_l": dict(
        title="매핑 이력", group="계정",
        write="bcm-api", read="지금 없음(운영 조회는 나중)"),
    "bcm_stck_cmps_l": dict(
        title="stock composition", group="재고",
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_stck_rnd_m": dict(
        title="라운드", group="재고",
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_stck_bat_m": dict(
        title="벤더 bulk 요청(job)", group="재고",
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_acnt_rsrc_m": dict(
        title="vault·키 자원", group="벤더 자원",
        write="bcm-scheduler", read="bcm-scheduler · bcm-executor"),
    "bcm_ntwk_rsrc_m": dict(
        title="네트워크 자원(지갑·기본 주소)", group="벤더 자원",
        write="bcm-scheduler", read="bcm-scheduler · bcm-api · bcm-relay · bcm-executor"),
    "bcm_ast_rsrc_m": dict(
        title="자산 자원(준비된 자산)", group="벤더 자원",
        write="bcm-scheduler", read="bcm-scheduler · bcm-api"),
    "bcm_vndr_call_l": dict(
        title="벤더 호출", group="벤더 호출",
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_vndr_rsp_l": dict(
        title="벤더 응답", group="벤더 호출",
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_pblc_ast_m": dict(
        title="public asset 목록", group="기타",
        write="bcm-scheduler", read="bcm-scheduler · bcm-api · bcm-relay"),
    "bcm_prvd_bndg_m": dict(
        title="연결 환경·채우기 lease", group="기타",
        write="bcm-api · bcm-scheduler(기동 때), lease는 bcm-scheduler", read="같음"),
    "bcm_addr_bal_m": dict(
        title="주소별 잔고", group="원장",
        write="bcm-executor · bcm-relay", read="bcm-api · bcm-executor"),
    "bcm_addr_bal_l": dict(
        title="원장 내역", group="원장",
        write="bcm-executor · bcm-relay", read="지금 없음(운영 조회·대사는 나중)"),
    "bcm_trf_m": dict(
        title="송금", group="송금",
        write="bcm-api · bcm-executor · bcm-relay", read="같음"),
    "bcm_trf_leg_l": dict(
        title="송금 이동", group="송금",
        write="bcm-api", read="bcm-api · bcm-executor · bcm-relay"),
    "bcm_trf_atmp_m": dict(
        title="송금 시도", group="송금",
        write="bcm-executor", read="bcm-executor · bcm-api · bcm-relay"),
    "bcm_trf_rsp_l": dict(
        title="송금 벤더 응답", group="송금",
        write="bcm-executor", read="지금 없음(운영 조회는 나중)"),
    "bcm_trf_trns_l": dict(
        title="송금 상태 기록", group="송금",
        write="bcm-executor", read="bcm-executor"),
    "bcm_trf_hlt_m": dict(
        title="비상 정지", group="송금",
        write="bcm-api", read="bcm-api · bcm-executor"),
    "bcm_trf_hlt_l": dict(
        title="정지 이력", group="송금",
        write="bcm-api", read="bcm-api"),
    "bcm_addr_asgn_m": dict(
        title="출금 주소 배정", group="계정",
        write="bcm-api", read="bcm-api"),
    "bcm_evnt_otbx_l": dict(
        title="아웃박스", group="이벤트",
        write="bcm-executor · bcm-relay · bcm-api", read="같음"),
    "bcm_evnt_pbls_m": dict(
        title="발행 작업 lease", group="이벤트",
        write="bcm-relay", read="bcm-relay"),
}
assert set(INFO) == set(TABLES), (set(INFO) ^ set(TABLES))


def table_texts():
    """정본 문서들의 표 절에서 표마다 목적·이 표가 없으면·예 표(제목 줄, 머리, 행)."""
    out = {}
    lines = MD.split("\n")
    cur = None
    collecting = False
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^### \d+\.\d+ .*?`(bcm_[a-z_]+)`", ln) or re.match(r"^`(bcm_[a-z_]+)`", ln)
        if m:
            cur = m.group(1)
            out.setdefault(cur, {})
        elif ln.startswith("목적: "):
            out[cur]["purpose"] = ln[4:]
            out[cur]["keys"] = []
            out[cur]["vals"] = {}
            collecting = True
        elif collecting and ln.startswith("- ") and not ln.startswith("- 쓰기"):
            out[cur]["keys"].append(clean(ln[2:]))
        elif collecting and re.match(r"^.+\(`[a-z_]+`\):$", ln) and lines[i + 2].startswith("| 값 | 뜻 |"):
            col = re.findall(r"`([a-z_]+)`", ln)[-1]
            j = i + 4
            vrows = []
            while j < len(lines) and lines[j].startswith("|"):
                vrows.append([md_inline(c.strip()) for c in lines[j].strip().strip("|").split(" | ")])
                j += 1
            out[cur]["vals"][col] = vrows
            i = j
            continue
        elif ln.startswith("이 표가 없으면: "):
            out[cur]["without"] = ln[len("이 표가 없으면: "):]
        elif ln == "예" or ln.startswith("예("):
            collecting = False
            j = i + 1
            while not lines[j].startswith("|"):
                j += 1
            hd = [c.strip() for c in lines[j].strip().strip("|").split(" | ")]
            rows = []
            j += 2
            while j < len(lines) and lines[j].startswith("|"):
                rows.append([c.strip() for c in lines[j].strip().strip("|").split(" | ")])
                j += 1
            assert all(len(r) == len(hd) for r in rows), cur
            out[cur]["ex"] = {"cap": ln[1:].strip("()"), "hd": hd, "rows": rows}
            i = j
            continue
        i += 1
    return out


for _n, _t in table_texts().items():
    assert {"purpose", "without", "ex"} <= set(_t), (_n, set(_t))
    # 예는 두 줄 이상. 행이 하나뿐인 표(CHECK … = 1)만 한 줄
    assert len(_t["ex"]["rows"]) >= (1 if _n in ("bcm_prvd_bndg_m", "bcm_trf_hlt_m", "bcm_evnt_pbls_m") else 2), _n
    assert _t["ex"]["hd"] == [r for row in TABLES[_n] for r in re.findall(r"`([a-z_]+)`", row[0])], _n
    assert _t["keys"], (_n, "키·제약 줄이 없음")
    for _c in _t["vals"]:
        assert _c in _t["ex"]["hd"], (_n, _c, "값 표의 칼럼이 표에 없음")
    INFO[_n].update(purpose=_t["purpose"], without=_t["without"], ex=_t["ex"], keys=_t["keys"], vals=_t["vals"])
assert all("ex" in INFO[n] for n in INFO)

# bcm_stck_m 패널 그림 — account.md 5.2절 "세 번호" 그림과 뜻 세 줄이 정본
_s52 = next(b for h, b in CHUNKS if h.startswith("### 5.2 "))
_fs = _s52[_s52.index("\n세 번호"): _s52.index("\n`bcm_stck_cmps_l`")].strip()


def _cell(c):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", md_inline(html.escape(c)))


_blocks = []
for _t, _tb in re.findall(r"(그림 \d — [^\n]+)\n\n((?:\|.*\n)+)", _fs + "\n"):
    _rows = [[c.strip() for c in ln.strip().strip("|").split(" | ")] for ln in _tb.strip().split("\n")]
    _blocks.append({"title": md_inline(html.escape(_t)), "hd": [_cell(c) for c in _rows[0]],
                    "rows": [[_cell(c) for c in r] for r in _rows[2:]]})
assert len(_blocks) == 2, "account.md 5.2절 세 번호 그림 둘(그림 1·2)이 없음"
INFO["bcm_stck_m"]["fig"] = {"cap": clean(_fs.split("\n")[0]).replace("`", ""), "blocks": _blocks,
                             "lines": [md_inline(html.escape(ln[2:])) for ln in _fs.split("\n") if ln.startswith("- ")]}

GROUPS = ["계정", "재고", "벤더 자원", "벤더 호출", "원장", "송금", "이벤트", "기타"]

# 이름 붙은 시퀀스 — 정본 문서마다 표 설계 절 머리 "시퀀스" 표가 정본(check_tables가 tables.html과 대조)
def seqs():
    out = []
    for _p, _n, d in DESIGNS:
        lines = d[: d.index("기능별 표 — ")].split("\n")
        if any(ln.startswith("시퀀스: 이름 붙은 시퀀스 없음") for ln in lines):
            continue
        i = next(k for k, ln in enumerate(lines) if ln.startswith("| 시퀀스 | 쓰는 칼럼"))
        got = []
        for ln in lines[i + 2:]:
            if not ln.startswith("|"):
                break
            c = [x.strip() for x in ln.strip().strip("|").split(" | ")]
            got.append({"id": re.findall(r"`([a-z_]+)`", c[0])[0], "cols": re.findall(r"`([a-z_]+\.[a-z_]+)`", c[1]),
                        "who": clean(c[2]), "perm": clean(c[3])})
        assert got, (_p, "시퀀스 표가 비었음")
        out += got
    return out


SEQS = seqs()


# (자식, 부모, 자식 FK 칼럼, 소유=실선, 라벨, 부모 쪽 행 수, 자식 쪽 행 수, 뜻·근거)
# 행 수: 부모 행 하나에 자식이 몇(자식 쪽), 자식 행 하나에 부모가 몇(부모 쪽) — 1 · 0..1 · N(1 이상) · 0..N
# N은 정본 문서에 같은 트랜잭션·늘 짝 규칙이 적힌 곳만, 그 밖은 제약대로(0이 될 수 있으면 0..)
EDGES = [
    ("bcm_acnt_addr_m", "bcm_acnt_m", ["acnt_id"], True, "acnt_id", "1", "0..N",
     "계정 하나에 네트워크마다 주소 하나, 발급 전 0 — PK (acnt_id, ntwk_cd)"),
    ("bcm_acnt_addr_m", "bcm_ntwk_rsrc_m", ["stck_no", "ntwk_cd", "wllt_addr"], False, "출처(stck_no, ntwk_cd, wllt_addr)", "1", "0..1",
     "재고의 네트워크 주소 하나는 계정 주소 하나에만, 연결 전 0 — UNIQUE (ntwk_cd, wllt_addr)"),
    ("bcm_acnt_ast_m", "bcm_acnt_addr_m", ["acnt_id", "ntwk_cd"], True, "(acnt_id, ntwk_cd)", "1", "0..N",
     "계정 주소(네트워크) 하나에 매핑했던 자산 여럿(뺀 것은 UNMAPPED), 매핑 전 0 — PK (acnt_id, ntwk_cd, tkn_smbl)"),
    ("bcm_acnt_ast_l", "bcm_acnt_m", ["acnt_id"], True, "acnt_id", "1", "0..N",
     "계정 하나에 매핑 바뀜 여럿, 매핑 전 0 — 쌓기만"),
    ("bcm_stck_cmps_l", "bcm_stck_m", ["stck_no"], True, "stck_no", "1", "N",
     "재고 하나에 stock composition 여러 줄(첫 배포 설정 composition이면 5줄) — 재고와 같은 트랜잭션에 넣음, 설정 composition이 0개면 기동 거절(벤더 종류와 상관없이)"),
    ("bcm_acnt_rsrc_m", "bcm_stck_m", ["stck_no"], True, "stck_no", "1", "0..N",
     "재고 하나에 자원 종류마다 하나, 1단계 결과 전 0 — UNIQUE (stck_no, rsrc_knd_cd)"),
    ("bcm_ntwk_rsrc_m", "bcm_acnt_rsrc_m", ["acnt_rsrc_id", "stck_no"], True, "(acnt_rsrc_id, stck_no)", "1", "0..N",
     "vault·키 하나로 만든 네트워크 지갑 여럿(EVM 키 → Ethereum·Base) — PK (stck_no, ntwk_cd). 지금 흐름은 같은 트랜잭션에 함께 저장하지만 그 규칙 문장이 없어 제약대로 0..N"),
    ("bcm_ast_rsrc_m", "bcm_ntwk_rsrc_m", ["stck_no", "ntwk_cd"], True, "(stck_no, ntwk_cd)", "1", "0..N",
     "네트워크 지갑 하나에 자산 행 여럿, 자산 행이 아직 없는 재고(Fireblocks 토큰 wallet 전 등)는 0 — PK (stck_no, ntwk_cd, tkn_smbl)"),
    ("bcm_vndr_rsp_l", "bcm_vndr_call_l", ["call_id"], True, "call_id", "1", "0..N",
     "호출 하나에 응답 여럿(목록 페이지마다·같은 요청 재전송), 아직 없으면 0"),
    ("bcm_vndr_call_l", "bcm_stck_m", ["stck_no"], False, "stck_no — 2단계 호출 대상(자원이 생기기 전 기록)", "0..1", "0..N",
     "2단계 호출 대상(자원이 생기기 전 기록) — CREATE·EXIST_FIND는 재고 하나, bulk 호출은 재고 없음(stck_no NULL, CHECK)"),
    ("bcm_vndr_call_l", "bcm_stck_bat_m", ["bat_id"], False, "bat_id", "0..1", "0..N",
     "bulk 호출만 job 하나 — job 하나에 BULK_START 하나(부분 UNIQUE)·BULK_FIND 여럿, bat_id NULL 허용"),
    ("bcm_vndr_call_l", "bcm_vndr_call_l", ["ref_call_id"], False, "ref_call_id", "0..1", "0..N",
     "BULK_FIND는 BULK_START를, EXIST_FIND는 CREATE를 가리킴 — ref_call_id NULL 허용"),
    ("bcm_stck_m", "bcm_stck_rnd_m", ["rnd_no"], False, "rnd_no", "1", "N",
     "라운드 하나에 재고 1개 이상 — 라운드 행과 같은 트랜잭션에 넣음, UNIQUE (rnd_no, rnd_seq). 점선: 재고는 연결 뒤에도 따로 쓰이고 라운드는 만들 때의 묶음"),
    ("bcm_stck_bat_m", "bcm_stck_rnd_m", ["rnd_no"], True, "rnd_no", "1", "N",
     "라운드 하나에 bulk 요청 1개 이상(종류마다 하나) — 라운드 행과 같은 트랜잭션에 넣음, UNIQUE (rnd_no, bat_knd_cd)"),
    ("bcm_addr_bal_m", "bcm_acnt_addr_m", ["ntwk_cd", "wllt_addr"], True, "(ntwk_cd, wllt_addr)", "1", "0..N",
     "계정 주소 하나에 자산마다 잔고 하나, 첫 확정 전 0 — PK (ntwk_cd, wllt_addr, tkn_smbl), 부모 쪽은 UNIQUE (ntwk_cd, wllt_addr)"),
    ("bcm_addr_bal_l", "bcm_addr_bal_m", ["ntwk_cd", "wllt_addr", "tkn_smbl"], True, "(ntwk_cd, wllt_addr, tkn_smbl)", "1", "N",
     "잔고 하나에 내역 1줄 이상 — 잔고 행은 첫 내역 줄과 같은 트랜잭션에 생김, 쌓기만"),
    ("bcm_trf_m", "bcm_acnt_addr_m", ["ntwk_cd", "src_addr"], False, "보내는 주소(ntwk_cd, src_addr)", "1", "0..N",
     "계정 주소 하나에서 나간 송금 여럿, 없으면 0 — 부모 쪽은 UNIQUE (ntwk_cd, wllt_addr). 점선: 송금은 주소에 딸린 것이 아님"),
    ("bcm_trf_leg_l", "bcm_trf_m", ["trf_id"], True, "trf_id", "1", "N",
     "송금 하나에 이동 1~10개 — 송금 행과 같은 트랜잭션에 넣음, PK (trf_id, leg_no)"),
    ("bcm_trf_atmp_m", "bcm_trf_m", ["trf_id"], True, "trf_id", "1", "0..N",
     "송금 하나에 시도 여럿(지금은 1), 제출 기록 전 0 — PK (trf_id, atmp_no)"),
    ("bcm_trf_rsp_l", "bcm_trf_atmp_m", ["trf_id", "atmp_no"], True, "(trf_id, atmp_no)", "1", "0..N",
     "시도 하나에 응답 여럿(제출·찾기·바뀐 상태 확인), 응답이 없으면 0"),
    ("bcm_trf_trns_l", "bcm_trf_m", ["trf_id"], True, "trf_id", "1", "0..N",
     "송금 하나에 상태 바뀜 여럿, 접수만 됐으면 0 — PK (trf_id, trns_no), 쌓기만"),
    ("bcm_addr_asgn_m", "bcm_acnt_addr_m", ["ntwk_cd", "wllt_addr"], True, "(ntwk_cd, wllt_addr)", "1", "0..1",
     "출금 Pool 주소 하나에 배정 행 하나, 배정 전 0 — PK (ntwk_cd, wllt_addr)"),
]
