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
        title="계정 지갑 재고", group="재고",
        purpose="계정 하나에 연결할, 미리 만든 지갑 묶음(주소의 출처)과 그 상태, 채우기 라운드와 라운드 안 순번(주소는 네트워크 자원, 연결된 계정은 계정 주소 표).",
        without="발급이 고를 `READY` 재고, 재고 하나는 한 번만 연결, 연결 전 입금 판단이 없다.",
        keys=["PK `stck_no`", "UNIQUE `(rnd_no, rnd_seq)` — 같은 채우기 라운드 안 순번 하나에 재고 하나",
              "`READY → ASSIGNED` 조건부 UPDATE는 재고마다 한 번 — 재고 하나는 계정 하나에만",
              "부분 인덱스 `(prvd_cd, stck_no) WHERE stck_stcd = 'READY'`, `(prvd_cd) WHERE stck_stcd = 'PENDING'`",
              "상태 바꾸기는 모두 조건부 UPDATE, 시퀀스 `bcm_stck_rnd_sq`(`USAGE`는 bcm-scheduler)"],
        write="bcm-scheduler · bcm-api · bcm-relay", read="같음"),
    "bcm_acnt_addr_m": dict(
        title="계정 주소", group="계정",
        purpose="계정이 가진 주소(네트워크마다 하나)와 출처 재고.",
        without="발급 응답·입금 계정 귀속·송금 출발 주소를 찾을 곳이 없다.",
        keys=["PK `(acnt_id, ntwk_cd)` — 계정 하나에 네트워크마다 주소 하나", "FK `acnt_id` → `bcm_acnt_m`",
              "UNIQUE `(ntwk_cd, wllt_addr)` — 한 네트워크의 주소 하나는 계정 하나에만, 입금 판단 조회도 이 인덱스",
              "FK `(stck_no, ntwk_cd, wllt_addr)` → `bcm_ntwk_rsrc_m` — 출처 재고의 그 네트워크 주소와 같아야 함",
              "CHECK `wllt_addr !~ '\\s'` — 주소에 공백 없음", "인덱스 `(stck_no)`",
              "쌓기만(INSERT·SELECT) — 연결 때 bcm-api, 새 네트워크 backfill 때 bcm-scheduler",
              "계정 하나에 재고 하나는 계정 행 잠금 아래 앱 규칙(따로 제약 없음)"],
        write="bcm-api · bcm-scheduler", read="bcm-api · bcm-scheduler · bcm-relay · bcm-executor"),
    "bcm_acnt_ast_m": dict(
        title="계정 매핑", group="계정",
        purpose="계정마다 DAW-CORE가 요청한 (네트워크, 자산).",
        without="계정마다 다른 자산을 열 수 없다.",
        keys=["PK `(acnt_id, ntwk_cd, tkn_smbl)` — 계정 하나에 조합마다 한 행",
              "FK `(acnt_id, ntwk_cd)` → `bcm_acnt_addr_m` — 계정 주소가 있는 네트워크만 매핑",
              "public asset인지는 앱이 넣기 전에 봄(FK 없음)",
              "해지는 상태로(`map_stcd` MAPPED·UNMAPPED, 앱 검사) — 더하기 `INSERT … ON CONFLICT DO UPDATE … WHERE map_stcd = 'UNMAPPED'`, 빼기 `MAPPED`일 때만 `UNMAPPED`로, 바뀐 행만 같은 문장으로 이력 표에", "지금 매핑 읽기는 모두 `map_stcd = 'MAPPED'`",
              "더하기·빼기는 계정 행 잠금 아래, bcm-api에 INSERT·SELECT·`map_stcd` UPDATE(DELETE 없음), bcm-relay에 SELECT만"],
        write="bcm-api", read="bcm-api · bcm-relay"),
    "bcm_acnt_ast_l": dict(
        title="매핑 이력", group="계정",
        purpose="계정 매핑의 더하기·빼기마다 한 줄(관리용).",
        without="언제 매핑·해지됐는지 답할 수 없다.",
        keys=["PK `hist_no`", "FK `acnt_id` → `bcm_acnt_m`", "`act_cd`는 CHECK 없음(두 문장의 상수뿐)",
              "인덱스 `(acnt_id)`", "같은 계정 안 순서는 `hist_no`(`act_dttm`은 순서에 안 씀)",
              "실제로 바뀐 것만, 계정 매핑 변경과 같은 문장", "쌓기만 — bcm-api에 INSERT만"],
        write="bcm-api", read="지금 없음(운영 조회는 나중)"),
    "bcm_stck_cmps_l": dict(
        title="stock composition", group="재고",
        purpose="재고를 넣을 때 그 stock composition — 설정 stock composition이 바뀌어도 이 재고는 stock composition대로 만들고 `READY` 재고를 판정한다.",
        without="채우기 중 설정이나 실행자가 바뀌면 `PENDING` 재고의 만들 대상과 `READY` 재고 판정을 지킬 수 없다.",
        keys=["PK `(stck_no, ntwk_cd, tkn_smbl)`", "FK `stck_no` → `bcm_stck_m`", "재고 행과 같은 트랜잭션, 쌓기만"],
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_stck_bat_m": dict(
        title="벤더 bulk 요청(job)", group="재고",
        purpose="1단계 벤더 bulk job 하나의 job id·이름 접두어.",
        without="응답을 잃은 bulk를 이어받거나 이름으로 결과를 재고에 맞출 수 없다.",
        keys=["PK `bat_id`", "UNIQUE `(rnd_no, bat_knd_cd)` — 같은 채우기 라운드에 bulk 종류마다 하나", "UNIQUE `(nm_prfx)` — 접두어는 job마다 다름",
              "재고와는 같은 `rnd_no`로 이어짐(FK 없음)", "`vndr_job_id`는 한 번만 씀(`WHERE vndr_job_id IS NULL`)"],
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_acnt_rsrc_m": dict(
        title="vault·키 자원", group="벤더 자원",
        purpose="재고의 벤더 vault·키(무엇인지는 벤더별 차이 문서 2.10절).",
        without="2단계를 어느 vault·키로 만들지 모르고, 다른 재고의 키로 만든 지갑이 저장되는 것을 DB가 막지 못한다.",
        keys=["PK `rsrc_id`", "FK `stck_no` → `bcm_stck_m`", "UNIQUE `(stck_no, rsrc_knd_cd)` — 재고 하나에 자원 종류마다 하나", "UNIQUE `(vndr_ref)` — 벤더 vault·키 하나는 재고 하나에만",
              "UNIQUE `(rsrc_id, stck_no)` — 네트워크 자원 복합 FK의 대상"],
        write="bcm-scheduler", read="bcm-scheduler · bcm-executor"),
    "bcm_ntwk_rsrc_m": dict(
        title="네트워크 자원(지갑·기본 주소)", group="벤더 자원",
        purpose="재고의 네트워크마다 지갑과 그 주소.",
        without="2단계 지갑을 만들 곳, 연결 때 계정 주소로 옮길 주소, 재고 주소로 연결 전 입금 찾기, 주소 중복 막기가 없다.",
        keys=["PK `(stck_no, ntwk_cd)`",
              "FK `(acnt_rsrc_id, stck_no)` → `bcm_acnt_rsrc_m (rsrc_id, stck_no)` — 같은 재고의 vault·키만",
              "UNIQUE `(ntwk_cd, wllt_addr)` — 한 네트워크의 주소 하나는 재고 하나에만(같은 재고의 다른 네트워크는 같은 주소 가능)",
              "부분 UNIQUE `(vndr_ref) WHERE vndr_ref IS NOT NULL` — 벤더 지갑 id 하나는 행 하나에만(NULL은 제약 밖)", "CHECK `wllt_addr !~ '\\s'` — 주소에 공백 없음",
              "UNIQUE `(stck_no, ntwk_cd, wllt_addr)` — 계정 주소 복합 FK의 대상",
              "인덱스 `(acnt_rsrc_id, stck_no)`", "재고 주소는 이 표 한 곳(자산 자원은 주소 없음) — 자산 지갑 주소를 따로 돌려주는 벤더는 그 주소가 이와 같아야 완료(앱이 검사)"],
        write="bcm-scheduler", read="bcm-scheduler · bcm-api · bcm-relay · bcm-executor"),
    "bcm_ast_rsrc_m": dict(
        title="자산 자원(준비된 자산)", group="벤더 자원",
        purpose="재고에 준비된 (네트워크, 자산) — 벤더 자산 id를 쓰는 벤더는 그것도.",
        without="`READY` 재고 판정, backfill할 조합 찾기, public asset으로 올리기 조건, 발급할 `READY` 재고 고르기가 없다.",
        keys=["PK `(stck_no, ntwk_cd, tkn_smbl)`", "FK `(stck_no, ntwk_cd)` → `bcm_ntwk_rsrc_m`",
              "주소 칸 없음 — 재고 주소는 네트워크 자원, 계정 쪽은 계정 주소",
              "자산 지갑 주소를 따로 돌려주는 벤더는 그 주소를 저장하지 않고 같은 재고·네트워크의 네트워크 자원 주소와 대조(다르면 `FAILED`)",
              "인덱스 `(ntwk_cd, tkn_smbl, vndr_ast_id)` — 기동 검사용",
              "기동 때 벤더 자산 id가 환경별 자산과 다른 행이 있으면 기동 거절(bcm-api · bcm-scheduler, 쓰는 벤더만)",
              "덮어쓰지 않음(`ON CONFLICT DO NOTHING`)"],
        write="bcm-scheduler", read="bcm-scheduler · bcm-api"),
    "bcm_vndr_call_l": dict(
        title="벤더 호출", group="벤더 호출",
        purpose="보내기 전 call 기록(요청 바이트·멱등 키)과 그 결과.",
        without="bulk 재전송·takeover, 결과 없는 call 기록의 판단, 연결된 재고의 다시 만들기 대상을 알 수 없다.",
        keys=["PK `call_id`", "FK `stck_no` → `bcm_stck_m`, `bat_id` → `bcm_stck_bat_m`, `ref_call_id` → 자기 표",
              "CHECK 호출 종류 네 값 `BULK_START` · `BULK_FIND` · `CREATE` · `EXIST_FIND`, 종류마다 대상 칼럼",
              "부분 UNIQUE `(idmp_key) WHERE idmp_key IS NOT NULL` — 멱등 키 하나는 호출 하나에만(멱등 키 없는 호출은 제약 밖)",
              "부분 UNIQUE `(bat_id) WHERE call_knd_cd = 'BULK_START'` — job 하나에 `BULK_START` 호출 하나(BULK_FIND는 여럿)",
              "인덱스 `(stck_no, ntwk_cd, tkn_smbl, call_id)`, `(bat_id)`, `(ref_call_id)`",
              "요청 칼럼은 바꾸지 않음 — `rslt_dvcd`·`rslt_dttm`만 한 번 씀(`WHERE rslt_dvcd IS NULL`)"],
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_vndr_rsp_l": dict(
        title="벤더 응답", group="벤더 호출",
        purpose="받은 응답 원문(호출 하나에 여럿일 수 있음).",
        without="lease를 잃은 실행자가 받은 job id·완료 응답을 되살릴 수 없다.",
        keys=["PK `rsp_id`", "FK `call_id` → `bcm_vndr_call_l`", "인덱스 `(call_id, rsp_id)`", "쌓기만"],
        write="bcm-scheduler", read="bcm-scheduler"),
    "bcm_pblc_ast_m": dict(
        title="public asset 목록", group="기타",
        purpose="DAW-CORE가 계정에 매핑할 수 있는 (네트워크, 자산) — GET /assets·발급·송금 접수·입금 관리 여부가 봄.",
        without="'backfill이 다 끝난 뒤 public asset으로 올림'을 지킬 곳이 없다.",
        keys=["PK `(ntwk_cd, tkn_smbl)`",
              "올리기: 빠진 `READY`·`ASSIGNED` 재고 backfill이 없고, 그 조합을 가진 `READY`·`ASSIGNED` 재고가 하나 이상일 때",
              "자릿수·토큰 주소(contract — EVM 컨트랙트, Solana mint)는 저장소 카탈로그 파일에서 읽음"],
        write="bcm-scheduler", read="bcm-scheduler · bcm-api · bcm-relay"),
    "bcm_prvd_bndg_m": dict(
        title="연결 환경·채우기 lease", group="기타",
        purpose="이 DB가 붙은 벤더 연결 환경 네 값과 채우기 실행자 하나(lease).",
        without="다른 환경 설정으로 떠 다른 테넌트에 재고를 만들 수 있고, scheduler 둘이 같은 bulk job을 보낼 수 있다.",
        keys=["PK `bndg_no`, CHECK `bndg_no = 1` — 행은 하나뿐", "CHECK `(lease_tkn IS NULL) = (lease_expr_dttm IS NULL)` — 토큰과 만료 시각은 함께 있거나 함께 없음",
              "네 값은 바꾸지 않음 — lease 두 칼럼만 bcm-scheduler가 UPDATE",
              "lease 잡기·놓기는 조건부 UPDATE, 결과 반영은 이 행을 `FOR UPDATE`로 잠가 토큰 확인"],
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
    # 예는 두 줄 이상. 행이 하나뿐인 표(CHECK bndg_no = 1)만 한 줄
    assert len(_t["ex"]["rows"]) >= (1 if _n == "bcm_prvd_bndg_m" else 2), _n
    assert _t["ex"]["hd"] == [r for row in TABLES[_n] for r in re.findall(r"`([a-z_]+)`", row[0])], _n
    INFO[_n].update(purpose=_t["purpose"], without=_t["without"], ex=_t["ex"])
assert all("ex" in INFO[n] for n in INFO)

# bcm_stck_m 패널 그림 — account.md 5.2절 "세 번호" 그림과 뜻 세 줄이 정본
_s52 = section("### 5.2 ", "### 5.3 ")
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

GROUPS = ["계정", "재고", "벤더 자원", "벤더 호출", "기타"]

# 이름 붙은 시퀀스 — account.md 5절 머리 "시퀀스" 표가 정본(check_tables가 tables.html과 대조)
def seqs():
    head = MD[MD.index("## 5. "): MD.index("기능별 표 — ")]
    lines = head.split("\n")
    i = next(k for k, ln in enumerate(lines) if ln.startswith("| 시퀀스 | 쓰는 칼럼"))
    out = []
    for ln in lines[i + 2:]:
        if not ln.startswith("|"):
            break
        c = [x.strip() for x in ln.strip().strip("|").split(" | ")]
        out.append({"id": re.findall(r"`([a-z_]+)`", c[0])[0], "cols": re.findall(r"`([a-z_]+\.[a-z_]+)`", c[1]),
                    "who": clean(c[2]), "perm": clean(c[3])})
    assert out, "account.md 5절 시퀀스 표가 비었음"
    return out


SEQS = seqs()


# (자식, 부모, 자식 FK 칼럼, 소유=실선, 라벨, 부모 쪽 행 수, 자식 쪽 행 수, 뜻·근거)
# 행 수: 부모 행 하나에 자식이 몇(자식 쪽), 자식 행 하나에 부모가 몇(부모 쪽) — 1 · 0..1 · N(1 이상) · 0..N
# N은 account.md에 같은 트랜잭션·늘 짝 규칙이 적힌 곳만, 그 밖은 제약대로(0이 될 수 있으면 0..)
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
     "재고 하나에 stock composition 여러 줄(첫 배포 설정 composition이면 5줄) — 재고와 같은 트랜잭션에 넣음(account.md 3.1절), 설정 composition이 0개면 기동 거절(common.md 1절 — 벤더 종류와 상관없이)"),
    ("bcm_acnt_rsrc_m", "bcm_stck_m", ["stck_no"], True, "stck_no", "1", "0..N",
     "재고 하나에 자원 종류마다 하나, 1단계 결과 전 0 — UNIQUE (stck_no, rsrc_knd_cd)"),
    ("bcm_ntwk_rsrc_m", "bcm_acnt_rsrc_m", ["acnt_rsrc_id", "stck_no"], True, "(acnt_rsrc_id, stck_no)", "1", "0..N",
     "vault·키 하나로 만든 네트워크 지갑 여럿(EVM 키 → Ethereum·Base) — PK (stck_no, ntwk_cd). 지금 흐름은 같은 트랜잭션에 함께 저장하지만 그 규칙 문장이 없어 제약대로 0..N"),
    ("bcm_ast_rsrc_m", "bcm_ntwk_rsrc_m", ["stck_no", "ntwk_cd"], True, "(stck_no, ntwk_cd)", "1", "0..N",
     "네트워크 지갑 하나에 자산 행 여럿, 자산 행이 아직 없는 재고(Fireblocks 토큰 wallet 전 등)는 0 — PK (stck_no, ntwk_cd, tkn_smbl)"),
    ("bcm_vndr_rsp_l", "bcm_vndr_call_l", ["call_id"], True, "call_id", "1", "0..N",
     "호출 하나에 응답 여럿(목록 페이지마다·같은 요청 재전송), 아직 없으면 0"),
    ("bcm_vndr_call_l", "bcm_stck_m", ["stck_no"], False, "stck_no", "0..1", "0..N",
     "CREATE·EXIST_FIND는 재고 하나, bulk 호출은 재고 없음 — stck_no NULL 허용, 대상은 재고·job 중 하나(CHECK)"),
    ("bcm_vndr_call_l", "bcm_stck_bat_m", ["bat_id"], False, "bat_id", "0..1", "0..N",
     "bulk 호출만 job 하나 — job 하나에 BULK_START 하나(부분 UNIQUE)·BULK_FIND 여럿, bat_id NULL 허용"),
    ("bcm_vndr_call_l", "bcm_vndr_call_l", ["ref_call_id"], False, "ref_call_id", "0..1", "0..N",
     "BULK_FIND는 BULK_START를, EXIST_FIND는 CREATE를 가리킴 — ref_call_id NULL 허용"),
    ("bcm_stck_bat_m", "bcm_stck_m", [], False, "같은 rnd_no(FK 없음)", "N", "N",
     "같은 라운드 — job 1~2(종류마다 하나, UNIQUE (rnd_no, bat_knd_cd)), 재고 여럿(UNIQUE (rnd_no, rnd_seq)) — FK 없음(account.md 5.2·5.3절)"),
]
