"""BCM 테이블 관계도의 데이터 — SOURCES의 설계 정본에서 칼럼 표를 읽는다(render_tables.py가 씀)."""
import html
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
# 읽을 설계 정본 — 기능이 더해지면 그 기능 문서를 여기에 더한다
SOURCES = ["docs/design/sequences/account.md"]
MD = "\n".join(open(f"{ROOT}/{p}", encoding="utf-8").read() for p in SOURCES)


def section(start, end):
    a = MD.index(start)
    b = MD.index(end, a)
    return MD[a:b]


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
    t = t.replace("(전체 이름은 5.3절 `nm_prfx`)", "(전체 이름은 bulk 묶음 표 `nm_prfx`)")
    t = re.sub(r"\b(FB|DFNS)-[A-Z]+-\d+(·(FB|DFNS)-[A-Z]+-\d+)*", "", t)
    t = re.sub(r",?\s*\d+(\.\d+)?절(\s*`nm_prfx`)?", "", t)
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


SECS = [
    ("### 5.1 ", "### 5.2 "), ("### 5.2 ", "### 5.3 "), ("### 5.3 ", "### 5.4 "),
    ("### 5.4 ", "### 5.5 "), ("### 5.5 ", "### 5.6 "), ("### 5.6 ", "### 5.7 "),
    ("### 5.7 ", "### 5.8 "), ("### 5.8 ", "### 5.9 "), ("### 5.9 ", "### 5.10 "),
    ("### 5.10 ", "### 5.11 "),
]
TABLES = {}
ORDER = []
for s, e in SECS:
    for name, rows in tables_in(section(s, e)):
        TABLES[name] = rows
        ORDER.append(name)

# 표마다 손으로 쓴 짧은 설명(정본은 account.md 5절)
INFO = {
    "bcm_acnt_m": dict(
        title="계정", group="계정",
        purpose="고객·은행 계정과 호출자 키(externalAccountId)·용도.",
        without="계정 만들기 멱등과 주소 발급의 계정 확인(404)이 안 된다.",
        keys=["PK `acnt_id`", "UNIQUE `(ext_acnt_id)` — 고객·은행 통틀어 externalAccountId 하나에 계정 하나(다른 종류가 쓰는 값이면 409)",
              "CHECK `char_length(ext_acnt_id) >= 1` — 빈 문자열 막기",
              "만든 뒤 바뀌지 않음 — 행 잠금용으로 `bcm-api`에 `frst_reg_dttm` 한 칼럼만 UPDATE 권한"],
        write="bcm-api", read="bcm-api · bcm-executor · bcm-relay"),
    "bcm_stck_m": dict(
        title="주소 재고", group="주소 재고",
        purpose="계정 하나분 주소 묶음의 상태, bulk 묶음 안 자리(연결된 계정은 계정 주소 표).",
        without="발급이 고를 READY 재고, 재고 하나는 한 번만 연결, 연결 전 입금 판단이 없다.",
        keys=["PK `stck_no`", "UNIQUE `(bat_grp_no, bat_idx)` — 같은 채우기 묶음 안 번호 하나에 재고 하나",
              "`READY → ASSIGNED` 조건부 UPDATE는 재고마다 한 번 — 재고 하나는 계정 하나에만",
              "부분 인덱스 `(prvd_cd, stck_no) WHERE stck_stcd = 'READY'`, `(prvd_cd) WHERE stck_stcd = 'PENDING'`",
              "상태 바꾸기는 모두 조건부 UPDATE, 시퀀스 `bcm_stck_grp_sq`(`USAGE`는 bcm-scheduler)"],
        write="bcm-scheduler · bcm-api · bcm-relay", read="같음"),
    "bcm_acnt_addr_m": dict(
        title="계정 주소", group="주소",
        purpose="계정이 가진 주소(네트워크마다 하나)와 출처 재고.",
        without="발급 응답·입금 계정 귀속·송금 출발 주소를 찾을 곳이 없다.",
        keys=["PK `(acnt_id, ntwk_cd)` — 계정 하나에 네트워크마다 주소 하나", "FK `acnt_id` → `bcm_acnt_m`",
              "UNIQUE `(ntwk_cd, wllt_addr)` — 한 네트워크의 주소 하나는 계정 하나에만, 입금 판단 조회도 이 인덱스",
              "FK `(stck_no, ntwk_cd, wllt_addr)` → `bcm_ntwk_rsrc_m` — 출처 재고의 그 네트워크 주소와 같아야 함",
              "CHECK `wllt_addr !~ '\\s'` — 주소에 공백 없음", "인덱스 `(stck_no)`",
              "쌓기만(INSERT·SELECT) — 연결 때 bcm-api, 새 네트워크 보강 때 bcm-scheduler",
              "계정 하나에 재고 하나는 계정 행 잠금 아래 앱 규칙(따로 제약 없음)"],
        write="bcm-api · bcm-scheduler", read="bcm-api · bcm-scheduler · bcm-relay · bcm-executor"),
    "bcm_stck_cmps_l": dict(
        title="재고 구성(넣을 때 고정)", group="주소 재고",
        purpose="재고 행을 넣을 때의 재고 구성(네트워크·자산).",
        without="채우기 중 설정이나 실행자가 바뀌면 진행 중 묶음의 만들 대상과 READY 판정을 지킬 수 없다.",
        keys=["PK `(stck_no, ntwk_cd, tkn_smbl)`", "FK `stck_no` → `bcm_stck_m`", "재고 행과 같은 트랜잭션, 쌓기만"],
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_stck_bat_m": dict(
        title="bulk 묶음", group="주소 재고",
        purpose="1단계 bulk 요청 하나의 작업 id·이름 접두어.",
        without="응답을 잃은 bulk를 이어받거나 이름으로 결과를 재고에 맞출 수 없다.",
        keys=["PK `bat_id`", "UNIQUE `(bat_grp_no, bat_knd_cd)` — 같은 채우기 묶음에 bulk 종류마다 하나", "UNIQUE `(nm_prfx)` — 접두어는 묶음마다 다름",
              "재고와는 같은 `bat_grp_no`로 이어짐(FK 없음)", "`job_id`는 한 번만 씀(`WHERE job_id IS NULL`)"],
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_acnt_rsrc_m": dict(
        title="계정 자원(vault·키)", group="벤더 자원",
        purpose="재고의 Fireblocks vault, Dfns 키(EVM·Solana).",
        without="2단계를 어느 vault·키로 만들지 모르고, 다른 재고의 키로 만든 지갑이 붙는 것을 DB가 막지 못한다.",
        keys=["PK `rsrc_id`", "FK `stck_no` → `bcm_stck_m`", "UNIQUE `(stck_no, rsrc_knd_cd)` — 재고 하나에 자원 종류마다 하나", "UNIQUE `(vndr_ref)` — 벤더 vault·키 하나는 재고 하나에만",
              "UNIQUE `(rsrc_id, stck_no)` — 네트워크 자원 복합 FK의 대상"],
        write="bcm-scheduler", read="bcm-scheduler · bcm-executor"),
    "bcm_ntwk_rsrc_m": dict(
        title="네트워크 자원(지갑·기본 주소)", group="주소",
        purpose="재고의 네트워크마다 지갑과 그 주소.",
        without="2단계 지갑을 만들 곳, 연결 때 계정 주소로 옮길 주소, 재고 주소로 연결 전 입금 찾기, 주소 중복 막기가 없다.",
        keys=["PK `(stck_no, ntwk_cd)`",
              "FK `(acnt_rsrc_id, stck_no)` → `bcm_acnt_rsrc_m (rsrc_id, stck_no)` — 같은 재고의 vault·키만",
              "UNIQUE `(ntwk_cd, wllt_addr)` — 한 네트워크의 주소 하나는 재고 하나에만(같은 재고의 다른 네트워크는 같은 주소 가능)",
              "부분 UNIQUE `(vndr_ref) WHERE vndr_ref IS NOT NULL` — Dfns 지갑 id 하나는 행 하나에만(Fireblocks는 NULL이라 제약 밖)", "CHECK `wllt_addr !~ '\\s'` — 주소에 공백 없음",
              "UNIQUE `(stck_no, ntwk_cd, wllt_addr)` — 계정 주소 복합 FK의 대상",
              "인덱스 `(acnt_rsrc_id, stck_no)`", "자산 주소는 자산 표 wllt_addr — 지금은 이 주소와 같아야 함(앱 검사)"],
        write="bcm-scheduler", read="bcm-scheduler · bcm-api · bcm-relay · bcm-executor"),
    "bcm_ast_rsrc_m": dict(
        title="자산 자원(자산 주소)", group="주소",
        purpose="재고에 갖춰진 (네트워크, 자산) — Fireblocks는 asset id도.",
        without="READY 판정, 보강할 조합 찾기, 공개 목록 올리기 조건, 발급할 READY 재고 고르기가 없다.",
        keys=["PK `(stck_no, ntwk_cd, tkn_smbl)`", "FK `(stck_no, ntwk_cd)` → `bcm_ntwk_rsrc_m`",
              "UNIQUE `(ntwk_cd, tkn_smbl, wllt_addr)` — 한 네트워크·자산의 주소 하나는 재고 하나에만",
              "계정 쪽은 계정 주소(네트워크 주소)를 씀 — 지금은 자산 주소 = 네트워크 주소 = 계정 주소",
              "CHECK `wllt_addr !~ '\\s'` — 주소에 공백 없음",
              "자산 주소 = 같은 재고·네트워크의 네트워크 자원 주소(앱 검사, 다르면 완료 아님)",
              "인덱스 `(ntwk_cd, tkn_smbl, vndr_ast_id)` — 기동 검사용",
              "기동 때 Fireblocks asset id가 환경별 자산과 다른 행이 있으면 기동 거절(bcm-api · bcm-scheduler)",
              "덮어쓰지 않음(`ON CONFLICT DO NOTHING`)"],
        write="bcm-scheduler", read="bcm-scheduler · bcm-api"),
    "bcm_vndr_call_l": dict(
        title="벤더 호출", group="벤더 호출",
        purpose="보내기 전 커밋한 시도(요청 바이트·멱등 키)와 그 결과.",
        without="bulk 재전송·이어받기, 결과가 빈 시도의 판단, 연결된 재고의 다시 만들기 대상을 알 수 없다.",
        keys=["PK `call_id`", "FK `stck_no` → `bcm_stck_m`, `bat_id` → `bcm_stck_bat_m`, `ref_call_id` → 자기 표",
              "CHECK 호출 종류 네 값 `BULK_START` · `BULK_FIND` · `CREATE` · `EXIST_FIND`, 종류마다 대상 칼럼",
              "부분 UNIQUE `(idmp_key) WHERE idmp_key IS NOT NULL` — 멱등 키 하나는 호출 하나에만(멱등 키 없는 Dfns 호출은 제약 밖)",
              "부분 UNIQUE `(bat_id) WHERE call_knd_cd = 'BULK_START'` — 묶음 하나에 시작 호출 하나(BULK_FIND는 여럿)",
              "인덱스 `(stck_no, ntwk_cd, tkn_smbl, call_id)`, `(bat_id)`, `(ref_call_id)`",
              "요청 칼럼은 바꾸지 않음 — `rslt_dvcd`·`rslt_dttm`만 한 번 씀(`WHERE rslt_dvcd IS NULL`)"],
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_vndr_rsp_l": dict(
        title="벤더 응답", group="벤더 호출",
        purpose="받은 응답 원문(호출 하나에 여럿일 수 있음).",
        without="lease를 잃은 실행자가 받은 작업 id·완료 응답을 되살릴 수 없다.",
        keys=["PK `rsp_id`", "FK `call_id` → `bcm_vndr_call_l`", "인덱스 `(call_id, rsp_id)`", "쌓기만"],
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_pblc_ast_m": dict(
        title="공개 목록", group="기타",
        purpose="GET /assets·고객 발급·송금 접수·입금 관리 여부가 보는 (네트워크, 자산).",
        without="'보강이 다 끝난 뒤 공개'를 지킬 곳이 없다.",
        keys=["PK `(ntwk_cd, tkn_smbl)`",
              "올리기: 빠진 READY·ASSIGNED 보강이 없고, 그 조합을 가진 READY·ASSIGNED 재고가 하나 이상일 때",
              "자릿수·컨트랙트는 저장소 카탈로그 파일에서 읽음"],
        write="bcm-scheduler", read="bcm-scheduler · bcm-api · bcm-relay"),
    "bcm_prvd_bndg_m": dict(
        title="연결 환경·채우기 lease", group="기타",
        purpose="이 DB가 붙은 벤더 연결 환경 다섯 값과 채우기 실행자 하나(lease).",
        without="다른 환경 설정으로 떠 다른 테넌트에 재고를 만들 수 있고, scheduler 둘이 같은 묶음을 보낼 수 있다.",
        keys=["PK `bndg_no`, CHECK `bndg_no = 1` — 행은 하나뿐", "CHECK `(lease_tkn IS NULL) = (lease_expr_dttm IS NULL)` — 토큰과 만료 시각은 함께 있거나 함께 없음",
              "다섯 값은 바꾸지 않음 — lease 두 칼럼만 bcm-scheduler가 UPDATE",
              "선점·해제는 조건부 UPDATE, 결과 반영은 이 행을 `FOR UPDATE`로 잠가 토큰 확인"],
        write="bcm-api · bcm-scheduler(기동 때), lease는 bcm-scheduler", read="같음"),
}
assert set(INFO) == set(TABLES), (set(INFO) ^ set(TABLES))


def table_texts():
    """account.md 5.1~5.10에서 표마다 목적·이 표가 없으면·예 표(제목 줄, 머리, 행)."""
    out = {}
    body = MD[MD.index("### 5.1 "): MD.index("### 5.11 ")]
    lines = body.split("\n")
    cur = None
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^### 5\.\d+ .*?`(bcm_[a-z_]+)`", ln) or re.match(r"^`(bcm_[a-z_]+)`", ln)
        if m:
            cur = m.group(1)
            out.setdefault(cur, {})
        elif ln.startswith("목적: "):
            out[cur]["purpose"] = ln[4:]
        elif ln.startswith("이 표가 없으면: "):
            out[cur]["without"] = ln[len("이 표가 없으면: "):]
        elif ln == "예" or ln.startswith("예("):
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
    assert len(_t["ex"]["rows"]) >= 2, _n
    assert _t["ex"]["hd"] == [r for row in TABLES[_n] for r in re.findall(r"`([a-z_]+)`", row[0])], _n
    INFO[_n].update(purpose=_t["purpose"], without=_t["without"], ex=_t["ex"])
assert all("ex" in INFO[n] for n in INFO)

GROUPS = ["계정", "주소 재고", "벤더 자원", "주소", "벤더 호출", "기타"]


def svg_state():
    return """<svg class="diagram" viewBox="0 0 900 330" role="img" aria-label="재고 상태 그림">
<defs><marker id="arr2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" class="arrowhead"/></marker></defs>
<rect x="30" y="40" width="170" height="60" rx="30" class="st"/><text x="115" y="76" class="stname">PENDING</text>
<rect x="365" y="40" width="170" height="60" rx="30" class="st"/><text x="450" y="76" class="stname">READY</text>
<rect x="700" y="40" width="170" height="60" rx="30" class="st ok"/><text x="785" y="76" class="stname">ASSIGNED</text>
<rect x="250" y="240" width="400" height="60" rx="30" class="st bad"/><text x="450" y="276" class="stname">DISCARDED</text>
<line x1="200" y1="70" x2="363" y2="70" class="edge" marker-end="url(#arr2)"/>
<text x="210" y="58" class="elabel">구성을 다 채움</text>
<line x1="535" y1="70" x2="698" y2="70" class="edge" marker-end="url(#arr2)"/>
<text x="545" y="58" class="elabel">첫 주소 발급 때 연결</text>
<line x1="115" y1="100" x2="330" y2="238" class="edge" marker-end="url(#arr2)"/>
<line x1="450" y1="100" x2="450" y2="238" class="edge" marker-end="url(#arr2)"/>
<text x="40" y="150" class="elabel">연결 전 입금 · 2단계 완료 아님</text>
<text x="40" y="170" class="elabel">· 1단계 멈춤을 운영자가 닫음</text>
<text x="462" y="150" class="elabel">연결 전 입금 · 2단계 완료 아님</text>
<text x="700" y="130" class="elabel">버리지 않음</text>
<text x="700" y="150" class="elabel">보강 실패는 다시 요청</text>
</svg>"""
