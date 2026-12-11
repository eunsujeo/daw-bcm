# solana-ata.html: 설명(explain-solana-ata.html) + 시험(Solana ATA 직접 시험 2026-12-09, durable nonce 직접 시험 2026-12-10).
# 값은 questions/solana-ata-direct-test-2026-12-09.md·solana-durable-nonce-direct-test-2026-12-10.md와 그 원 기록 그대로. 주소·hash는 앞뒤 5자, 전체는 title.
import os, sys
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/seqlib.py").read())


def a(s):
    return f'<code title="{s}">{s[:5]}…{s[-5:]}</code>'


def c(s):
    return f"<code>{esc(s)}</code>"


def ln(href, text):
    return f'<a href="#{href}">{text}</a>'


USDC_MINT = "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU"
TT_MINT = "FYEEA9iZJpad1ZCkigi9BvkCNcW4QNun23hEPrAfELDA"
TOKEN_PROG = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
FB_CMP = "7dWNZXKKLvGbqKaZ4FTcE96by6u6dtnDH8Q2ToSDXBmG"  # 주소 비교용 vault
FB_OLD = "5w5hvujbh3mTJd3MtpVDaxx72cbtNAivnZyJxuSS1hFg"  # 기존 vault(USDC 20)
FB_SOL = "HbFQjLFsFHpaeZFnsRHqSiSPvCCD8wP32T42SbC14zat"  # SOL vault(SOL wallet만 만든 새 vault)
NONCE_AUTH = "EXGQ1oMJwuYD5ecXydAbeXYWBrMUbC84iiCwfw4WYNzS"
DFNS = "6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg"
DFNS_ATA = "FVYYaHmWgqXEUtpRZmfJ4V8JjYkzNP2VUiveqrFeYFLm"
DFNS2 = "BfBp6ZemBCa1hrpKmSwxHfHH4uYzqAMmfXX8tDGmTGYG"
NEW_KEY = "E1Zn8fKF1kCNAWE4bjAas2oaamTeS9yJVhNTFsTG2ro7"
NF404 = '{"message": "Not found", "code": 1006}'
SPL_ASSET = '{kind Spl, mint USDC, symbol USDC, decimals 6, verified false, balance "10000"}'
FB_SIG = "vault·nonce authority 키: 거래"


def ul(items, ind="      "):
    return f"{ind}<ul>\n" + "\n".join(f"{ind}  <li>{x}</li>" for x in items) + f"\n{ind}</ul>"


LOG1 = """Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA invoke [1]
Program log: Error: InvalidAccountData
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA consumed 218 of 200000 compute units
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA failed: invalid account data for instruction"""
LOG2 = """Program ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL invoke [1]
Program log: CreateIdempotent
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA invoke [2]
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA consumed 179 of 394571 compute units
Program return: TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA pQAAAAAAAAA=
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA success
Program 11111111111111111111111111111111 invoke [2]
Program 11111111111111111111111111111111 success
Program log: Initialize the associated token account
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA invoke [2]
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA consumed 37 of 389482 compute units
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA success
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA invoke [2]
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA consumed 233 of 387019 compute units
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA success
Program ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL consumed 13518 of 400000 compute units
Program ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL success
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA invoke [1]
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA consumed 105 of 386482 compute units
Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA success"""




def log(title, text, open_=False):
    o = " open" if open_ else ""
    return f'      <details{o}>\n        <summary>{title}</summary>\n        <pre><code>{esc(text)}</code></pre>\n      </details>'


FB1402 = '{"message": "The source account does not have sufficient SOL_TEST to cover the network fee. The SOL_USDC_JKVK balance may still be sufficient.", "code": 1402}'
FBFEEINFO = '{networkFee "0.0000164", paidByRelay true, relayId "23", relayType "LOCAL"}'
FBFEEPAYER = '{feePayerAccountId "23"}'
SIM_ERR = '{"InstructionError": [0, "InvalidAccountData"]}'
S = []
FB_GL_C = "HbDahBfEz4UpUERt65crG63qtoZnyrH9fuAwzk4ayWnK"   # 대납 시험용 새 vault(SOL 0)
DFNS_NEW = "6ZHpjhM9yir9TvSG54w7J5sFxQ5evpT8TCHPJSQJEgBw"   # Dfns 새 지갑(2026-12-10)


def col(name, did, figs, body):
    f = "\n".join(seq(actors, steps, label) for actors, steps, label in figs)
    return name, f"""        <p class="did">{did}</p>
{f}
{body}""", bool(figs)


def fold(inner, label="그림·값 보기"):
    return f"""        <details class="more">
          <summary>{label}</summary>
{inner}
        </details>"""


def qsec(sid, metas, fb, df, after=""):
    title = QTITLE[sid]  # 절 제목은 결과 표 질문과 같게(결론 줄이 그 질문의 답)
    # 절 맨 위는 벤더별 결론(결과 탭 칸과 같은 말)만. 시각·금액 등 meta(벤더별)와 한 일·그림·값은 접어 둔다
    v = dict(zip(("Fireblocks", "Dfns"), VERDICT[sid]))
    m = dict(zip(("Fireblocks", "Dfns", "after"), metas))
    boxes = "\n".join(f"""      <div class="vendor">
        <h3>{name}</h3>
        <p class="verdict">{v[name]}</p>
{fold(f'        <p class="meta">{m[name]}</p>' + chr(10) + inner, "그림·값 보기" if hasfig else "값 보기")}
      </div>""" for name, inner, hasfig in (fb, df))
    more = ""
    if after:
        top = f'        <p class="meta">{m["after"]}</p>' + chr(10) if m.get("after") else ""
        more = chr(10) + fold(top + after, "두 벤더 주소 표·자산 표 보기")
    return f"""    <section id="{sid}">
      <h2>{esc(title)}</h2>
      <div class="vs">
{boxes}
      </div>{more}
    </section>"""


def table(head, rows, ind="        "):
    h = "".join(f"<th>{x}</th>" for x in head)
    r = "\n".join(f"{ind}    <tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{x}</{'th' if i == 0 else 'td'}>" for i, x in enumerate(row)) + "</tr>" for row in rows)
    return f"""{ind}<div class="scroll">
{ind}  <table>
{ind}    <thead><tr>{h}</tr></thead>
{ind}    <tbody>
{r}
{ind}    </tbody>
{ind}  </table>
{ind}</div>"""


def lst(items):
    return ul(items, "        ")


# 결과 탭: 질문 표 하나. 맨 앞은 두 벤더 같음/다름/확인 못 함(다른 행이 위, 한쪽을 보지 못한 행은 맨 아래), 칸은 짧은 구(결과 → 누가 → 조건 한 마디),
# 질문에 바로 답하고 벤더 내부 단위·API 칸 이름 대신 읽는 사람 말로. 시험 자세히 탭 절 맨 위 결론 줄은 같은 sid 행의 칸 그대로
# (sid, 같음/다름, 질문, Fireblocks, Dfns, 결론 줄 앞말 — 한 절에 행이 둘이면 둘째 행 앞에 붙임)
RES = [
    ("q-send-no-ata", "다름", "받는 쪽에 ATA가 없을 때 보내면",
     "ATA 관련 칸 없이 보낸 Fireblocks 송금 요청으로 성공 — Fireblocks가 거래에 ATA 만들기를 넣고 보내는 쪽이 rent를 냄",
     "Dfns 송금 요청에 <code>createDestinationAccount: true</code>(받는 쪽 ATA를 만들라는 Dfns 요청 칸)를 넣어야 성공 — 보내는 쪽이 ATA를 만들고 rent를 냄. 없으면 바로 실패", ""),
    ("q-fee", "다름", "SOL 없이 수수료 대납으로 보내면",
     "성공 — 콘솔에서 대납 지갑을 정해 두면 토큰 송금에 기본 적용, 송금에서 끄면 SOL 부족으로 거부",
     "성공 — 대납 지갑을 등록하고 송금마다 지정, 지정하지 않으면 실패", ""),
    ("q-nonce-use", "다름", "송금에 durable nonce를 쓰나",
     "예 — 송금마다 씀. 송금 요청에 <code>useDurableNonce: false</code>를 넣어도 그대로 씀",
     "기본은 쓰지 않음(recent blockhash) — 송금 요청에 <code>useDurableNonce: true</code>를 넣으면 씀(nonce 계정이 먼저 있어야 함)", ""),
    ("q-nonce-account", "다름", "nonce 계정은 누가 만들고 비용을 내나",
     "본 거래 22건에 모두 서명한 주소 하나(nonce authority, 보내는 vault 아님)가 조회한 계정 8개를 만들고 1,500,000 lamports씩 넣음 — 22건의 nonce 계정이 모두 다름",
     "보내는 지갑 — Dfns 요청(<code>CreateSolanaNonceAccounts</code>)으로 만들고 계정마다 rent 535,600 lamports를 냄", ""),
    ("q-nonce-parallel", "다름", "한 지갑에서 동시에 여러 건 보낼 수 있나",
     "예 — 3건·6건 동시 모두 성공(6건은 시험이 붙인 요청 번호로 5·3·4·2·6·1 순서로 체인에 들어감)",
     "blockhash 송금은 3건·6건 동시 모두 성공. durable nonce 송금은 nonce 계정 수만큼 — 계정 2개에 4건이면 2건 성공·2건 바로 실패", ""),
    ("q-nonce-cancel", "다름", "보낸 송금을 취소하거나 바꿀 수 있나",
     "취소는 <code>PENDING_SIGNATURE</code>까지 됨, <code>BROADCASTING</code>부터 거부. drop은 끝난 거래에 보내 거부(<code>Unsupported asset</code>), <code>replaceTxByHash</code>는 끝난 거래면 거부·<code>BROADCASTING</code>일 때 넣으면 같은 금액이 한 번 더 나감",
     "안 됨 — 취소·speed-up은 SolanaDevnet에서 거부, abort는 <code>Executing</code>일 때만인데 요청 응답이 이미 <code>Broadcasted</code>", ""),
    ("q-fee", "같음", "대납 때 새 ATA rent는 누가 내나", "대납 지갑", "대납 지갑(ATA 만들기 요청 칸도 함께 넣음)", "새 ATA rent는 "),
    ("q-address", "같음", "USDC를 받을 주소는 SOL 주소와 같은가",
     "예 — 자산마다 조회해도 같은 SOL 주소, ATA 주소는 주지 않음",
     "예 — 지갑 주소 하나뿐, ATA 주소는 주지 않음", ""),
    ("q-receive", "같음", "ATA 없는 지갑으로 받으면(Fireblocks에서 보냄)",
     "보내는 쪽이 ATA를 만들고, 받은 USDC가 잔고에 나옴",
     "보내는 쪽이 ATA를 만들고, 받은 USDC가 잔고에 나옴", ""),
    ("q-send-ata", "같음", "받는 쪽에 ATA가 있을 때 보내면",
     "성공 — ATA 만들기 없이 수수료만(같은 Fireblocks 안의 다른 지갑으로)",
     "성공 — ATA 만들기 없이 수수료만(Fireblocks 지갑 주소로)", ""),
    ("q-resend", "같음", "받은 토큰을 다시 보낼 수 있나",
     "예 — 받은 지갑에서 보내기 성공(수수료용 SOL을 먼저 넣음)",
     "예 — 받은 지갑에서 보내기 성공(지갑에 SOL 있음)", ""),
    ("q-notify", "같음", "입금 알림 기록이 남나(벤더 알림 기록으로 봄)",
     "예 — 웹훅마다 받는 쪽 거래 알림(멈춰 둔 웹훅 둘은 알림 status <code>ON_HOLD</code>)",
     "예 — 웹훅 둘 중 한쪽에 입금 이벤트(다른 쪽은 전달 실패 중이던 웹훅, 직후 조회 때 없음)", ""),
    ("q-new-wallet", "같음", "지갑을 새로 만들면 ATA가 체인에 생기나",
     "아니오 — 토큰을 더해도 ATA는 체인에 없음",
     "아니오 — 지갑 주소 계정도 USDC ATA도 체인에 없음", ""),
    ("q-nonce-expire", "확인 못 함", "blockhash가 만료되면 어떻게 끝나나",
     "보지 못함 — blockhash로 보내는 거래 요청(<code>PROGRAM_CALL</code>)이 workspace 정책에 막힘",
     "제출 직전 남은 블록이 13 이하인 거래는 요청 응답에서 바로 <code>Failed</code> — 체인에 안 나가고 수수료 없음. 18 이상은 성공", ""),
    ("q-nonce-approval", "확인 못 함", "승인을 오래 기다린 뒤 보내면 어떻게 되나",
     "보지 못함 — 승인 대기로 묶으려면 정책이 있어야 해 하지 않음(정책을 만들지 않음)",
     "blockhash 송금은 2분·10분 기다린 뒤 승인해도 성공(거래의 blockhash는 승인 직전보다 뒤 블록의 값). durable nonce 송금은 기다리는 동안 nonce 계정 수보다 많아도 거절 없음 — 계정 2개에 셋을 같은 때 승인하면 1건 실패(계정 모두 사용 중). 거절하면 <code>Rejected</code>", ""),
]
QTITLE = {}
for sid, _, q, *_ in RES:
    QTITLE.setdefault(sid, q)
VERDICT = {}
for sid, _, _, fb, df, pre in RES:
    if sid in VERDICT:
        VERDICT[sid] = tuple(f"{v} · {pre}{x}" for v, x in zip(VERDICT[sid], (fb, df)))
    else:
        VERDICT[sid] = (fb, df)
SIM_VERDICT = "시뮬레이션에서 받는 ATA가 없으면 토큰 송금 instruction만 담은 거래는 실패로 나왔고, 앞에 ATA 만들기 instruction을 넣으면 성공으로 나왔다(거래는 보내지 않음)."
BADGE = {"다름": "diff", "같음": "same", "확인 못 함": "unk"}
rows = "\n".join(f'            <tr><td><span class="badge {BADGE[b]}">{b}</span></td><th>{q} <a href="#{sid}" aria-label="{q} — 자세히">자세히</a></th><td>{fb}</td><td>{df}</td></tr>'
                 for sid, b, q, fb, df, _ in RES)
RESULT = f"""    <section id="results">
      <h2>질문별 결과</h2>
      <div class="scroll">
        <table>
          <thead><tr><th>두 벤더</th><th>질문</th><th>Fireblocks</th><th>Dfns</th></tr></thead>
          <tbody>
{rows}
          </tbody>
        </table>
      </div>
      <p>체인 동작(벤더 없이 devnet 시뮬레이션): {SIM_VERDICT} <a href="#simulation" aria-label="직접 시뮬레이션 — 자세히">자세히</a></p>
    </section>
"""
DETAIL_LEAD = """<p class="meta">한 번 해 본 결과이며 벤더가 보장하는 동작이 아니다. 절마다 맨 위 줄이 벤더별 결론이고, 시각·금액·한 일·그림·값은 접힌 곳을 펼치면 보인다.</p>
<p class="meta">그림 읽는 법: 앱 = 벤더 API와 devnet RPC를 부른 쪽(이 시험 코드) · &quot;(조회)&quot; = 상태를 조회해 본 값(조회 간격 Fireblocks 약 2.6~2.9초 · Dfns 약 3.5~4.0초) · 시각은 UTC, 벤더 응답 칸의 시각(<code>createdAt</code>·<code>lastUpdated</code>·<code>date…</code>)과 우리가 조회한 때를 나눠 적음.</p>"""

# 1. 지갑을 새로 만들면
S.append(qsec(
    "q-new-wallet",
    ("2026-12-09 07:34 UTC, 체인 읽기 devnet RPC <code>getAccountInfo</code>", "2026-12-10 01:07 UTC, 체인 읽기 devnet RPC <code>getAccountInfo</code>"),
    col("Fireblocks", "새 vault(주소 비교용 vault)를 만들고 SOL·USDC·시험 토큰 wallet을 하나씩 만든 뒤 두 토큰의 ATA를 체인에서 조회했다.",
        [(["앱", "Fireblocks", "Solana 체인"], [
            ("msg", "앱", "Fireblocks", "POST /v1/vault/accounts(새 vault)"),
            ("back", "Fireblocks", "앱", "vault id"),
            ("msg", "앱", "Fireblocks", "POST …/{assetId}(wallet 만들기)"),
            ("back", "Fireblocks", "앱", "wallet 주소"),
            ("msg", "앱", "Fireblocks", "GET …/{assetId}/addresses_paginated"),
            ("back", "Fireblocks", "앱", "같은 주소 · legacyAddress·tag 빈 값"),
            ("note", "앱", "Fireblocks", ["위 두 호출을 자산마다 × 3", "SOL_TEST · SOL_USDC_JKVK", "· SOL_TTOKEN_CHGU"]),
            ("msg", "앱", "Solana 체인", "getAccountInfo(USDC·시험 토큰 ATA)"),
            ("back", "Solana 체인", "앱", "null — ATA 둘 모두 계정 없음"),
        ], "Fireblocks 지갑 만들기: vault와 wallet 셋(SOL·USDC·시험 토큰), 체인에는 ATA 없음")],
        lst([
            "wallet 셋 생성은 SOL 잔고 0인 vault에서 모두 성공했고, 만든 뒤 vault 자산은 셋 모두 0이었다.",
            "지갑 주소(SOL 주소) 계정은 조회하지 않았다.",
        ])),
    col("Dfns", f"SolanaDevnet 지갑을 새로 만들고(<code>POST /wallets</code>) 바로 체인에서 지갑 주소와 USDC ATA를 조회했다.",
        [(["앱", "Dfns", "Solana 체인"], [
            ("msg", "앱", "Dfns", "POST /wallets(network SolanaDevnet)"),
            ("back", "Dfns", "앱", "Active · 주소 · signingKey EdDSA"),
            ("msg", "앱", "Solana 체인", "getAccountInfo(지갑 주소·USDC ATA)"),
            ("back", "Solana 체인", "앱", "null — 둘 다 계정 없음"),
            ("msg", "앱", "Dfns", "GET /wallets/{id}/assets"),
            ("back", "Dfns", "앱", "testSOL 0 하나"),
        ], "Dfns 지갑 만들기: 응답에 주소, 체인에는 지갑 주소 계정도 ATA도 없음")],
        lst([
            f"생성 응답: {c('status')} {c('Active')}, 주소 {a(DFNS_NEW)}, {c('custodial')} true, {c('signingKey')} {{scheme {c('EdDSA')}, curve {c('ed25519')}}}, {c('dateCreated')} 01:07:25.580 UTC.",
            f"USDC ATA {a('FpafCw6oA7enLJgYpmvG3jQKkkLpMKNTxyozycxEDMtJ')} — 만든 직후 null.",
            f"{c('assets')}: kind {c('Native')}, symbol {c('testSOL')}, decimals 9, verified false, balance &quot;0&quot; 하나.",
        ])),
))

# 2. USDC를 받을 주소
S.append(qsec(
    "q-address",
    ("2026-12-09 UTC. 그림은 <a href=\"#q-new-wallet\">지갑을 새로 만들면 ATA가 체인에 생기나</a>", "2026-12-09 UTC", "2026-12-09 — 주소 표 07:34 UTC, 아래 항목은 07:40~07:45 UTC. 같은 계산(ATA = 지갑 주소 + 토큰 프로그램 + mint)으로 ATA 주소를 냈다."),
    col("Fireblocks", "주소 비교용 vault(wallet 셋을 만든 새 vault)의 wallet 셋 생성 응답·주소 조회에서 주소를 읽었다.", [],
        lst([
            f"{c('SOL_TEST')}·{c('SOL_USDC_JKVK')}·{c('SOL_TTOKEN_CHGU')} 모두 같은 주소 {a(FB_CMP)}(= SOL 주소, ATA 아님).",
            f"기존 vault(USDC 20을 받아 둔 vault)에 {c('SOL_USDC_JKVK')} wallet을 만들 때도 응답 주소가 그 vault의 {c('SOL_TEST')} 주소 {a(FB_OLD)}와 같았다.",
            f"받을 때 저절로 생긴 USDC wallet의 주소(type {c('Permanent')})도 그 vault의 SOL 주소였다({ln('q-receive', 'ATA 없는 지갑으로 받으면')}).",
        ])),
    col("Dfns", "기존 SolanaDevnet 지갑의 지갑 조회·assets를 읽었다.", [],
        lst([
            f"지갑 하나에 주소 하나 {a(DFNS)}, 토큰별 주소 칸은 없다.",
            f"받기 전 {c('assets')}는 {c('Native')} {c('testSOL')} 하나(토큰 없음), USDC를 받은 뒤 history 줄의 {c('to')}도 지갑 주소였다(ATA 아님).",
        ])),
    after=f"""      <div class="scroll">
        <table>
          <thead><tr><th>자산</th><th>벤더가 보여 준 주소</th><th>ATA 주소(계산, 그때 체인에 없음)</th><th>같은가</th></tr></thead>
          <tbody>
            <tr><td>Fireblocks {c("SOL_TEST")}</td><td>{a(FB_CMP)}</td><td>SOL은 ATA 없음 — 지갑 주소 그대로</td><td>기준 주소</td></tr>
            <tr><td>Fireblocks {c("SOL_USDC_JKVK")}</td><td>{a(FB_CMP)}</td><td>{a("Hm5nirMbR8dyGWVHwbcvfETLXjgfEwBhcKTSTZh8crEh")}</td><td>벤더 주소는 SOL과 같음, ATA는 다름</td></tr>
            <tr><td>Fireblocks {c("SOL_TTOKEN_CHGU")}</td><td>{a(FB_CMP)}</td><td>{a("Bq3vZoRM63Nsd4aH1KGABeVMXkPXH7UNytAzh19waGzp")}</td><td>벤더 주소는 SOL과 같음, ATA는 USDC ATA와도 다름</td></tr>
            <tr><td>Dfns 지갑 — SOL</td><td>{a(DFNS)}</td><td>SOL은 ATA 없음</td><td>기준 주소</td></tr>
            <tr><td>Dfns 같은 지갑 — USDC</td><td>지갑 주소 하나(토큰별 주소 칸 없음)</td><td>{a(DFNS_ATA)}</td><td>ATA는 지갑 주소와 다름</td></tr>
            <tr><td>Dfns 같은 지갑 — 시험 토큰</td><td>지갑 주소 하나</td><td>{a("GgbBJCgMJm3RT12wX7FXkkkmWtM3iFUGuVCFqWEsgoeK")}</td><td>ATA는 USDC ATA와도 다름</td></tr>
          </tbody>
        </table>
      </div>
      <div class="scroll">
        <table>
          <thead><tr><th>자산</th><th>Fireblocks 자산 id</th><th>mint</th><th>토큰 프로그램</th><th>decimals</th></tr></thead>
          <tbody>
            <tr><td>USDC(Solana devnet)</td><td>{c("SOL_USDC_JKVK")}</td><td>{a(USDC_MINT)}</td><td>SPL Token {a(TOKEN_PROG)}</td><td>6</td></tr>
            <tr><td>시험 토큰(Solana Test Token)</td><td>{c("SOL_TTOKEN_CHGU")}</td><td>{a(TT_MINT)}</td><td>SPL Token {a(TOKEN_PROG)}</td><td>9</td></tr>
          </tbody>
        </table>
      </div>
{ul([
    f"두 mint 주소의 계정은 계정 owner가 SPL Token 프로그램이고 RPC가 {c('type')} {c('mint')}로 보였다. 계산한 ATA 넷은 서로 다르고 지갑 주소와도 달랐다.",
    "ATA 계산 확인: USDC mint의 최근 거래 5건에 나온 토큰 계정 10개 모두 계산값과 같았다(이 조회의 응답은 저장하지 않았다). 같은 계산으로 낸 다른 주소 셋의 USDC ATA는 아래 송금들에서 체인이 만든 주소와 같았다. 시험 토큰 ATA는 체인과 대조하지 않았다.",
    f"USDT는 쓰지 않았다. Fireblocks 지원 자산 목록에서 Solana devnet({c('nativeAsset')} {c('SOL_TEST')})에 딸린 자산은 {c('SOL_TEST')}·{c('SOL_USDC_JKVK')}·{c('SOL_TTOKEN_CHGU')} 셋뿐이었고, USDT Solana는 메인넷 {c('SOL_USDT_EWAY')}만 있었다.",
])}""",
))

# 3. ATA 없는 지갑으로 받으면
HIST = [("kind", "SplTransfer"), ("direction", "In"), ("status", "Confirmed"), ("from", "기존 vault 주소"),
        ("to", "지갑 주소(ATA 아님)"), ("mint", "USDC mint"), ("value", '"10000"'), ("fee", '"10122"'),
        ("index", '"3"'), ("blockNumber", "531112420"), ("metadata.asset", "{symbol USDC, decimals 6}")]
S.append(qsec(
    "q-receive",
    ("보내는 쪽은 Fireblocks 기존 vault(USDC 20을 받아 둔 vault). 2026-12-09 07:44 UTC(같은 꼴 2026-12-10 01:07 UTC 한 번 더)", "보내는 쪽은 Fireblocks 기존 vault(USDC 20을 받아 둔 vault). 2026-12-09 07:45 UTC"),
    col("Fireblocks", "12-09에 SOL wallet만 만든 새 vault(SOL vault, SOL 0)의 SOL 주소로 USDC 0.01을 <code>ONE_TIME_ADDRESS</code>로 보내고, 받는 vault 쪽 거래 목록과 USDC wallet을 조회했다.",
        [(["앱", "Fireblocks", "Solana 체인", "받는 vault"], [
            ("msg", "앱", "Fireblocks", "받는 vault의 USDC wallet 조회"),
            ("fail", "Fireblocks", "앱", "404 Not found(code 1006)"),
            ("msg", "Fireblocks", "Solana 체인", "기존 vault의 거래(USDC 0.01)"),
            ("msg", "Solana 체인", "받는 vault", "ATA 생김(rent는 보낸 vault) · USDC"),
            ("msg", "앱", "Fireblocks", "GET /v1/transactions?destId=받는 vault"),
            ("back", "Fireblocks", "앱", "별도 거래 · source.type UNKNOWN"),
            ("msg", "앱", "Fireblocks", "GET …/SOL_USDC_JKVK"),
            ("back", "Fireblocks", "앱", "wallet 생김 · 잔고 0.01"),
        ], "Fireblocks: 토큰 wallet 없는 vault로 받으면 받는 쪽 별도 거래와 USDC wallet이 생김")],
        table(["", "값"], [
            ["보내기 전", f"USDC wallet 조회 404 {c(NF404)}, USDC ATA {a('GKj4jxk2Tb2mMczEFbQ9C4WVi9WrpisocVr9ebs2xKnx')} 없음"],
            ["받는 쪽 거래", f"id가 보낸 거래와 다름, {c('source.type')} {c('UNKNOWN')}·name &quot;External&quot;, {c('destination.type')} {c('VAULT_ACCOUNT')}(보낸 거래는 {c('ONE_TIME_ADDRESS')}), {c('createdAt')} 07:44:18.618 · {c('lastUpdated')} 07:44:18.932 UTC, 07:44:20.111 UTC 첫 조회 때 이미 {c('COMPLETED')}, {c('paidRent')} &quot;0.000754475&quot;"],
            ["생긴 USDC wallet", f"07:44:20.633 UTC 조회에서 처음 봄, 잔고 0.01, 주소(type {c('Permanent')}) = SOL 주소 {a(FB_SOL)}"],
            ["한 번 더(12-10)", f"대납 시험 vault {a(FB_GL_C)}(12-10에 SOL 0으로 만든 새 vault)로 USDC 0.003, {c('useGasless')} false(대납 없음) — 받는 쪽 거래 {c('source.type')} {c('UNKNOWN')}·{c('destination.type')} {c('VAULT_ACCOUNT')}, {c('COMPLETED')}/{c('CONFIRMED')}, {c('createdAt')} 01:07:39.037 UTC, 새 ATA rent 754475는 보낸 vault"],
        ])),
    col("Dfns", "Fireblocks 기존 vault가 USDC 0.01을 보낸 Dfns 지갑(USDC ATA 없음, 앞서 SOL 0.05를 받음)의 history·assets를 조회했다.",
        [(["앱", "Dfns", "Solana 체인"], [
            ("note", "Dfns", "Solana 체인", ["Fireblocks가 보낸 USDC 0.01 도착", "(ATA는 보낸 쪽이 만듦)"]),
            ("msg", "앱", "Dfns", "GET /wallets/{id}/history"),
            ("back", "Dfns", "앱", "SplTransfer · In · Confirmed"),
            ("msg", "앱", "Dfns", "GET /wallets/{id}/assets"),
            ("back", "Dfns", "앱", "Spl USDC 10000 · verified false"),
        ], "Dfns: ATA 없던 지갑 주소로 받은 USDC가 history·assets에 나옴")],
        table(["history 칸(07:45:22 UTC 조회, 이 거래 한 줄)", "값"], [[c(k), v] for k, v in HIST]) + "\n" +
        lst([f"{c('assets')}에 {c(SPL_ASSET)}가 새로 나왔다(같은 지갑의 {c('testSOL')}도 verified false)."])),
))

# 4. 입금 알림
S.append(qsec(
    "q-notify",
    ("웹훅 받는 서버 쪽 본문은 보지 않았고, 벤더의 알림 목록 API로 봤다. 2026-12-10 01:07 UTC(<a href=\"#q-receive\">ATA 없는 지갑으로 받으면</a>의 '한 번 더' 입금, <code>useGasless</code> false — 대납 없음)", "웹훅 받는 서버 쪽 본문은 보지 않았고, 벤더의 알림 목록 API로 봤다. 2026-12-09 07:45 UTC(<a href=\"#q-receive\">ATA 없는 지갑으로 받으면</a>의 Dfns 입금)"),
    col("Fireblocks", "workspace에 있던 웹훅 넷(ENABLED 둘·SUSPENDED 둘)마다 받는 쪽 거래 id로 알림 목록을 조회했다(01:07:43~01:07:45 UTC, 알림 <code>createdAt</code> 약 4~6초 뒤).",
        [(["앱", "Fireblocks"], [
            ("msg", "앱", "Fireblocks", "GET /v1/webhooks"),
            ("back", "Fireblocks", "앱", "웹훅 넷"),
            ("msg", "앱", "Fireblocks", "GET …/notifications?resourceId=…"),
            ("back", "Fireblocks", "앱", "transaction.created · status.updated"),
        ], "Fireblocks: 받는 쪽 거래에 알림 둘")],
        table(["웹훅", "알림(이벤트 · 알림 status · createdAt)"], [
            ["ENABLED 둘", f"{c('transaction.created')} · {c('COMPLETED')} · 01:07:39.354 UTC / {c('transaction.status.updated')} · {c('COMPLETED')} · 01:07:39.544 UTC"],
            ["SUSPENDED 둘", f"같은 두 이벤트 · {c('ON_HOLD')}"],
        ]) + "\n" + lst([f"알림 {c('status')}는 문서상 <q>The status of the Notification</q>, 값 {c('COMPLETED')}·{c('FAILED')}·{c('IN_PROGRESS')}·{c('ON_HOLD')}."])),
    col("Dfns", "org에 있던 웹훅 둘(이벤트 <code>*</code>)마다 events 목록을 조회했다.",
        [(["앱", "Dfns"], [
            ("msg", "앱", "Dfns", "웹훅마다 GET …/events(limit=20)"),
            ("back", "Dfns", "앱", "한쪽: detected · 다른 쪽: 조회 때 없음"),
        ], "Dfns: 웹훅 한쪽 목록에만 이 입금 이벤트")],
        lst([
            f"한쪽: {c('wallet.blockchainevent.detected')}(history 줄과 같은 본문, {c('date')} 07:45:16.939 UTC)·{c('wallet.balance.updated')}({c('date')} 07:45:16.917 UTC), 둘 다 {c('status')} &quot;200&quot;·{c('deliveryFailed')} false.",
            f"다른 쪽: 요청 07:45:24.116 UTC 1회(이벤트 {c('date')} 약 7.2초 뒤) 응답 4건에 이 거래 없음 — 4건 모두 앞선 SOL 입금 두 이벤트({c('date')} 07:40:58 UTC)의 전달 시도({c('deliveryAttempt')} 1·2): {c('status')} {c('ECONNABORTED')}, {c('error')} &quot;timeout of 20000ms exceeded&quot;, {c('deliveryFailed')} true.",
        ])),
))

# 5. ATA 없는 주소로 보내면
S.append(qsec(
    "q-send-no-ata",
    ("2026-12-09 07:44~07:45 UTC(USDC 0.01씩 두 번: SOL vault(SOL wallet만 만든 새 vault)의 SOL 주소, Dfns 지갑 주소)", "2026-12-09 07:45 UTC(받은 USDC를 USDC ATA 없는 다른 Dfns 지갑 주소로)"),
    col("Fireblocks", "<code>POST /v1/transactions</code>(ONE_TIME_ADDRESS)로 보냈다. 받는 주소의 ATA를 따로 만들라는 칸은 넣지 않았다.",
        [(["앱", "Fireblocks", "Solana 체인", "받는 쪽"], [
            ("msg", "앱", "Fireblocks", "POST /v1/transactions(USDC 0.01)"),
            ("back", "Fireblocks", "앱", "SUBMITTED"),
            ("back", "Fireblocks", "앱", "(조회) PENDING_SIGNATURE · txHash 빈 값"),
            ("sig", "Fireblocks", [FB_SIG]),
            ("msg", "Fireblocks", "Solana 체인", "거래 하나 제출"),
            ("note", "Solana 체인", "받는 쪽", ["최상위 instruction:", "advanceNonce", "createIdempotent", "  (payer = 보낸 vault,", "   wallet = 받는 주소)", "transferChecked 10000", "compute budget 둘"]),
            ("msg", "Solana 체인", "받는 쪽", "ATA 생김(rent 754475) · USDC 0.01"),
            ("back", "Fireblocks", "앱", "(조회) COMPLETED/CONFIRMED"),
        ], "Fireblocks: ATA 없는 주소로 보내면 한 거래에서 보내는 vault가 ATA를 만들고 rent를 냄")],
        table(["", "SOL vault로", "Dfns 지갑 주소로"], [
            [f"{c('createdAt')} → 완료 {c('lastUpdated')}", "07:44:09.758 → 07:44:18.396 UTC", "07:45:08.251 → 07:45:14.486 UTC"],
            ["hash · slot", f"{a('5BwELVErRwQ3G2Rv6MfYsAQjnEWbx3xFmHdeXzQ16r97TWoasZwarQLVnbJgjVPaAQjR9daH7ErxcfsBQayZ5gF3')} · 531112184", f"{a('GA4CR9W468RDdLuWANTYro8gfmbRfNwrbbEKHm4ga8N3Uw2SYJR9LQ75HgTxfWM2zGJ1om4NheG4bp3hRpLbeTA')} · 531112420"],
            ["새 ATA", a('GKj4jxk2Tb2mMczEFbQ9C4WVi9WrpisocVr9ebs2xKnx'), a(DFNS_ATA)],
        ]) + "\n" + lst([
            "두 송금 모두 체인 수수료 10122 lamports + rent 754475 lamports를 보낸 vault가 냈다.",
            f"{c('networkFee')} 0.000764597 SOL = 764597 lamports = 10122 + 754475({c('feeInfo.networkFee')} 같음), {c('paidRent')} &quot;0.000754475&quot;(SOL).",
            f"서명 둘: fee payer(보낸 vault)와 nonce authority {a(NONCE_AUTH)}. 이 페이지의 Fireblocks USDC 송금(12-09 셋·12-10 셋) 모두 같은 nonce authority였다.",
        ])),
    col("Dfns", "<code>POST /wallets/{id}/transfers</code> {kind <code>Spl</code>, amount <code>1000</code>}를 먼저 <code>createDestinationAccount</code> 없이, 이어 true로 보냈다.",
        [(["앱", "Dfns", "Solana 체인", "받는 쪽"], [
            ("msg", "앱", "Dfns", "Spl 1000(createDestinationAccount 없음)"),
            ("fail", "Dfns", "앱", "200 · Failed(시뮬레이션 실패) · txHash 없음"),
            ("msg", "앱", "Dfns", "같은 요청 + createDestinationAccount true"),
            ("sig", "Dfns", ["보내는 지갑 키: 거래"]),
            ("msg", "Dfns", "Solana 체인", "거래 하나 제출"),
            ("note", "Solana 체인", "받는 쪽", ["최상위 instruction:", "compute budget 둘", "createIdempotent", "  (payer = 보낸 지갑,", "   wallet = 받는 주소)", "transferChecked 1000", "(durable nonce 없음)"]),
            ("msg", "Solana 체인", "받는 쪽", "ATA 생김(rent 754475) · USDC 0.001"),
            ("back", "Dfns", "앱", "200 · Broadcasted · txHash 있음"),
            ("back", "Dfns", "앱", "(조회) Confirmed"),
        ], "Dfns: createDestinationAccount 없이는 txHash 없이 바로 Failed, true면 보내는 지갑이 ATA를 만들고 rent를 냄")],
        lst([
            f"실패 {c('reason')} 원문: &quot;Transaction failed when it was simulated in order to estimate the compute unit consumption. The compute unit estimate provided is for a transaction that failed when simulated and may not be representative of the compute units this transaction would consume if successful. Inspect the `cause` property of this error to learn more&quot;(응답에 {c('cause')} 칸 없음). 실패 뒤 보낸 지갑 SOL 50000000 lamports·USDC 10000 그대로(수수료 안 나감), 받는 ATA 없음 그대로.",
            f"성공: {c('dateRequested')} 07:45:47.951 · {c('dateBroadcasted')} 07:45:48.912 · {c('dateConfirmed')} 07:45:49.000 UTC, hash {a('4bAagx81mEixPyfGmKd9j9BwYnjYCUM88x4dZst7VfgaPFQwBNzfvPpsVHUjnZ95A2bxtCeVTKpgszddjzqc3kAk')}(slot 531112570), 서명 하나, 새 ATA {a('5RiRc3tU8k9N9QjCaxYycYomRDRn5iJG2hGLSPGknijg')}.",
            f"체인 거래에는 {c('createDestinationAccount')}라는 이름이 나오지 않는다. 최상위 instruction은 compute budget 둘 → ATA 프로그램의 {c('createIdempotent')}({c('source')}·fee payer = 보낸 지갑) → {c('transferChecked')} 1000이었다.",
            f"Dfns {c('fee')} 6532(lamports, 체인 {c('meta.fee')}와 같음 — rent 미포함). 보낸 지갑 SOL 차감 761007 = 6532 + 754475.",
            f"받는 주소 {a(DFNS2)}(SOL 0)의 {c('assets')}에 USDC 1000이 나왔다.",
        ])),
))

# 6. ATA 있는 주소로 보내면
S.append(qsec(
    "q-send-ata",
    ("2026-12-09 07:44 UTC(SOL vault(SOL wallet만 만든 새 vault) → 기존 vault(USDC 20을 받아 둔 vault), USDC 0.005)", "2026-12-10 01:08 UTC(SOL 있는 지갑 → 기존 vault 주소, USDC 0.001, 대납 없음)"),
    col("Fireblocks", "받을 때 USDC wallet이 저절로 생긴 SOL vault에 수수료용 SOL 0.01을 넣고, USDC 0.005를 기존 vault로(<code>VAULT_ACCOUNT</code>) 보냈다.",
        [(["앱", "Fireblocks", "Solana 체인", "받는 쪽"], [
            ("msg", "앱", "Fireblocks", "SOL 0.01 → SOL vault(수수료용)"),
            ("back", "Fireblocks", "앱", "(조회) COMPLETED"),
            ("msg", "앱", "Fireblocks", "POST /v1/transactions(USDC 0.005)"),
            ("back", "Fireblocks", "앱", "SUBMITTED"),
            ("back", "Fireblocks", "앱", "(조회) PENDING_SIGNATURE · txHash 빈 값"),
            ("sig", "Fireblocks", [FB_SIG]),
            ("msg", "Fireblocks", "Solana 체인", "거래 하나 제출"),
            ("back", "Fireblocks", "앱", "(조회) BROADCASTING · txHash 있음"),
            ("note", "Solana 체인", "받는 쪽", ["최상위 instruction:", "advanceNonce", "transferChecked 5000", "compute budget 둘", "(create instruction 없음)"]),
            ("msg", "Solana 체인", "받는 쪽", "USDC 0.005"),
            ("back", "Fireblocks", "앱", "(조회) COMPLETED/CONFIRMED"),
        ], "Fireblocks: 받는 ATA가 이미 있어 create instruction 없음")],
        lst([
            f"USDC 0.005: {c('createdAt')} 07:44:44.006 → 완료 {c('lastUpdated')} 07:44:50.114 UTC, hash {a('4pnsgfweBdR4EABd9PLcwYVyBcJVEo4WzwP4FWsxim3N2QUWdBzTN3M9T1V9K7QiTAANnVVQEb3GcuCXZXmQbzKm')}.",
            f"fee payer는 SOL vault 주소(수수료 10023 lamports), 서명 둘(fee payer · nonce authority). 거래 응답에 {c('paidRent')} 칸이 없었다. 끝 잔고 SOL vault SOL 0.009989977·USDC 0.005.",
            f"SOL 0.01: {c('createdAt')} 07:44:33.891 → {c('lastUpdated')} 07:44:40.489 UTC, hash {a('2r2XWYUUYrn7EVQDzSZ2KNm36WStLbje6b5gUY37koMtPnkr8ELaAd6AExh7gztdLpbVFMq2PkZk6PjYFVLqqJUY')}. SOL vault 쪽 목록에 보낸 거래와 같은 id로 나왔다(별도 거래 없음, {c('source.type')} {c('VAULT_ACCOUNT')}).",
        ])),
    col("Dfns", "SOL과 USDC가 있는 Dfns 지갑에서 <code>POST /wallets/{id}/transfers</code> {kind <code>Spl</code>, amount <code>1000</code>}를 USDC ATA가 있는 기존 vault 주소로 보냈다.",
        [(["앱", "Dfns", "Solana 체인", "받는 쪽"], [
            ("msg", "앱", "Dfns", "Spl 1000(ATA 있는 주소)"),
            ("sig", "Dfns", ["보내는 지갑 키: 거래"]),
            ("msg", "Dfns", "Solana 체인", "거래 하나 제출"),
            ("note", "Solana 체인", "받는 쪽", ["최상위 instruction:", "compute budget 둘", "transferChecked 1000", "(create instruction 없음)"]),
            ("msg", "Solana 체인", "받는 쪽", "USDC 0.001"),
            ("back", "Dfns", "앱", "200 · Broadcasted · txHash 있음"),
            ("back", "Dfns", "앱", "(조회) Confirmed · fee 5045"),
        ], "Dfns: 받는 ATA가 이미 있어 create instruction 없음")],
        lst([
            f"{c('dateRequested')} 01:08:20.510 · {c('dateBroadcasted')} 01:08:21.283 · {c('dateConfirmed')} 01:08:21.000 UTC(값 그대로 — {c('dateBroadcasted')}보다 앞, 체인 {c('blockTime')} 01:08:21 UTC), hash {a('3RQhcnzXAiKuwFfKg8XcX9B3jENCmh1QdcrT2gYMR95r4BPUrbe2gNucusPJchAhhYRs3KM889QCmSNdgmrXWScJ')}(slot 531372904).",
            f"서명 하나(보낸 지갑), {c('meta.fee')}·Dfns {c('fee')} 5045, 보낸 지갑 SOL −5045.",
        ])),
))

# 7. 받은 토큰을 다시 보낼 수 있나
S.append(qsec(
    "q-resend",
    ("새 시험은 없다 — 위 절들의 송금 가운데 받은 토큰을 다시 보낸 것을 모았다", "새 시험은 없다 — 위 절들의 송금 가운데 받은 토큰을 다시 보낸 것을 모았다"),
    col("Fireblocks", "받을 때 저절로 생긴 USDC wallet(SOL vault — SOL wallet만 만든 새 vault)에서 보냈다.", [],
        lst([
            f"성공 — {ln('q-send-ata', '받는 쪽에 ATA가 있을 때 보내면')}의 USDC 0.005 송금이 그 경우다(SOL vault는 {ln('q-receive', 'ATA 없는 지갑으로 받으면')}에서 USDC를 받음).",
            "그 전에 SOL vault(SOL 0)에 수수료용 SOL 0.01을 넣었다.",
        ])),
    col("Dfns", "토큰별 wallet이 없어, 받은 USDC를 같은 지갑에서 보냈다.", [],
        lst([
            f"성공 — {ln('q-receive', 'ATA 없는 지갑으로 받으면')}에서 USDC를 받은 지갑이 {ln('q-send-no-ata', '받는 쪽에 ATA가 없을 때 보내면')}(createDestinationAccount true)과 {ln('q-send-ata', '받는 쪽에 ATA가 있을 때 보내면')}에서 보냈다.",
            "보낸 지갑의 SOL: 12-09 송금 때 50000000 lamports(앞서 받은 SOL 0.05), 12-10 송금 때 48462941 lamports.",
            f"SOL 0인 지갑이 받은 USDC는 수수료 대납으로 보냈다({ln('q-fee', 'SOL 없이 수수료 대납으로 보내면')}).",
        ])),
))

# 8. 수수료 대납
S.append(qsec(
    "q-fee",
    ("2026-12-10 01:07~01:08 UTC", "2026-12-10 00:59~01:00 UTC"),
    col("Fireblocks", "workspace 설정(콘솔): Solana gasless 켬, relay = 기존 vault(USDC 20을 받아 둔 vault), Usage <q>On by default</q>. 대납 시험 vault(12-10에 SOL 0으로 만든 새 vault)가 USDC를 <code>useGasless</code> 없이(기본) 두 번, <code>useGasless</code> false로 한 번 보냈다.",
        [(["앱", "Fireblocks", "Solana 체인", "받는 쪽"], [
            ("note", "앱", "Fireblocks", ["앞서 ATA 있는 주소로 0.001 —", "아래 표"]),
            ("msg", "앱", "Fireblocks", "POST /v1/transactions(USDC 0.001, useGasless 없음)"),
            ("back", "Fireblocks", "앱", "SUBMITTED"),
            ("back", "Fireblocks", "앱", "(조회) PENDING_SIGNATURE · txHash 빈 값"),
            ("sig", "Fireblocks", ["relay vault · 보내는 vault ·", "nonce authority 키: 거래"]),
            ("msg", "Fireblocks", "Solana 체인", "거래 하나 제출"),
            ("note", "Solana 체인", "받는 쪽", ["fee payer = relay(기존 vault)", "최상위 instruction:", "advanceNonce", "createIdempotent", "  (payer = relay)", "transferChecked 1000", "  (authority = 보내는 vault)", "compute budget 둘"]),
            ("msg", "Solana 체인", "받는 쪽", "ATA 생김(rent 754475) · USDC 0.001"),
            ("back", "Fireblocks", "앱", "(조회) COMPLETED/CONFIRMED"),
            ("msg", "앱", "Fireblocks", "USDC 0.0005(ATA 있는 주소) · useGasless false"),
            ("fail", "Fireblocks", "앱", "400 · code 1402 · 거래 안 생김"),
        ], "Fireblocks Solana Gasless: relay vault가 fee payer가 되고 ATA rent도 냄, useGasless false면 400")],
        table(["", "ATA 있는 주소로 USDC 0.001", "ATA 없는 주소로 USDC 0.001", "ATA 있는 주소로 USDC 0.0005, <code>useGasless</code> false"], [
            ["결과(조회로 본 순서)", f"{c('SUBMITTED')} → {c('PENDING_SIGNATURE')} → {c('BROADCASTING')} → {c('COMPLETED')}/{c('CONFIRMED')}", f"{c('SUBMITTED')} → {c('PENDING_SIGNATURE')} → {c('COMPLETED')}/{c('CONFIRMED')}", f"400 {c(FB1402)}"],
            [f"{c('createdAt')} → 완료 {c('lastUpdated')}", "01:07:47.598 → 01:07:54.831 UTC", "01:08:02.412 → 01:08:08.086 UTC", "거래 안 생김"],
            ["hash · slot", f"{a('4vXctBM7ahmDntNBHQtfsYMi1hwjnA4A1644eUXGqSBRGkhdwgZJEr7CAhKhbaTJEDsU14cGAjUxig7pCxW15Fcc')} · 531372783", f"{a('5RGdwBVCavGeMX521FuprATvh2Fnh7BPn7U7q52McaiuyYTGtPnkmv1cZyi1fBGdbLkD2L3zcPGwLiQESuKTjuyS')} · 531372844", "없음"],
            ["서명 · fee payer", f"서명 셋 — 첫째(fee payer) = relay, 보내는 vault, nonce authority {a(NONCE_AUTH)}", "같음", "없음"],
            ["최상위 instruction", f"{c('advanceNonce')} → {c('transferChecked')} → compute budget 둘", f"{c('advanceNonce')} → {c('createIdempotent')}({c('source')} = relay) → {c('transferChecked')} → compute budget 둘", "없음"],
            [f"{c('meta.fee')} · {c('networkFee')}", "16400 lamports · 0.0000164 SOL", "16400 lamports · 0.0000164 SOL(rent 미포함)", "없음"],
            [f"{c('feeInfo')} · {c('feePayerInfo')}", f"{c(FBFEEINFO)} · {c(FBFEEPAYER)}, {c('paidRent')} 칸 없음", "같음", "없음"],
            ["relay SOL", "−16400 lamports", "−770875 lamports = 16400 + rent 754475", "그대로"],
            ["보내는 vault", "SOL 0 그대로 · USDC 0.003 → 0.002", "SOL 0 그대로 · USDC 0.002 → 0.001", "SOL 0 · USDC 0.001 그대로"],
        ]) + "\n" + lst([
            "콘솔 설정 창 문구(콘솔 화면 캡처, 2026-12-10): <q>Gasless will be available for SPL token transfers.</q> · <q>Gas fees will be covered by a vault account in this workspace.</q> · <q>This can be changed on a per-transaction basis.</q> 이 창에서 <q>Off by default</q>는 고를 수 없었다.",
            f"거래 단위 칸 {c('useGasless')}(boolean) 문서 원문: <q>- Override the default gasless configuration by sending true&#92;false</q>.",
            "relay SOL은 이 시험 동안 6938430777 → 6936878905 lamports(−1551872 = 보내는 vault로 USDC 0.003을 보낸 거래 764597 + 위 두 송금 16400·770875)였다.",
        ])),
    col("Dfns", f"대납 지갑 {a(DFNS)}(SOL 49238993 lamports)으로 SolanaDevnet fee sponsor를 만들고, SOL 0인 지갑 {a(DFNS2)}(USDC 1000 — 최소 단위)이 <code>feeSponsorId</code>로 두 번, 없이 한 번 보냈다.",
        [(["앱", "Dfns", "Solana 체인", "받는 쪽"], [
            ("msg", "앱", "Dfns", "POST /fee-sponsors(walletId = 대납 지갑)"),
            ("back", "Dfns", "앱", "fs-… · SolanaDevnet · Active"),
            ("note", "앱", "Dfns", ["앞서 ATA 있는 주소로 500 —", "아래 표"]),
            ("msg", "앱", "Dfns", "Spl 100 · feeSponsorId · createDestinationAccount true"),
            ("sig", "Dfns", ["대납 지갑 키 + 보내는 지갑 키: 거래"]),
            ("msg", "Dfns", "Solana 체인", "거래 하나 제출"),
            ("note", "Solana 체인", "받는 쪽", ["fee payer = 대납 지갑", "최상위 instruction:", "compute budget 둘", "createIdempotent", "  (payer = 대납 지갑)", "transferChecked 100", "  (authority = 보내는 지갑)"]),
            ("msg", "Solana 체인", "받는 쪽", "ATA 생김(rent 754475) · USDC 0.0001"),
            ("back", "Dfns", "앱", "200 · Broadcasted · txHash 있음"),
            ("back", "Dfns", "앱", "(조회) Confirmed · fee 11532"),
            ("msg", "앱", "Dfns", "Spl 100(ATA 있는 주소, feeSponsorId 없음)"),
            ("fail", "Dfns", "앱", "200 · Failed(시뮬레이션 실패) · txHash 없음"),
        ], "Dfns Fee Sponsor: 대납 지갑이 fee payer가 되고 ATA rent도 냄, sponsor 없는 송금은 txHash 없이 바로 Failed")],
        table(["", "ATA 있는 주소로 USDC 0.0005(amount 500)", "ATA 없는 주소로 USDC 0.0001(amount 100, <code>createDestinationAccount</code> true)", "ATA 있는 주소로 USDC 0.0001(amount 100), <code>feeSponsorId</code> 없이"], [
            ["결과", f"{c('Broadcasted')} → (조회) {c('Confirmed')}", f"{c('Broadcasted')} → (조회) {c('Confirmed')}", f"바로 {c('Failed')}, {c('txHash')} 없음(<code>reason</code>은 <a href=\"#q-send-no-ata\">받는 쪽에 ATA가 없을 때 보내면</a>의 실패 원문과 같음)"],
            ["hash · slot", f"{a('64bXUCzXDjg7EUXtANdDWdKXRyHoaArzLwT4K2PzYYevR2MVZLQH1JDuv1NuZV2ZvxnbHfGGpy9jVdYqDnNH3MGW')} · 531370841", f"{a('547wMVGhgJqG51FEyNgMsqfKeLWabkjVZWWpdQ4twJKf8d58TSqbZBtdcEaLoqys5CyvcwSdg9UFpG6SRGryQD9L')} · 531370900", "없음"],
            ["서명 · fee payer", "서명 둘 — 첫째(fee payer) = 대납 지갑, 둘째 = 보내는 지갑", "같음", "없음"],
            ["최상위 instruction", f"compute budget 둘 → {c('transferChecked')} 500", f"compute budget 둘 → {c('createIdempotent')}({c('source')} = 대납 지갑) → {c('transferChecked')} 100", "없음"],
            [f"{c('meta.fee')} · Dfns {c('fee')}", "10045 · &quot;10045&quot;", "11532 · &quot;11532&quot;", "없음"],
            ["대납 지갑 SOL", "−10045 lamports", "−766007 lamports = 11532 + rent 754475", "그대로"],
            ["보내는 지갑(USDC 최소 단위)", "SOL 0 그대로 · USDC 1000 → 500", "SOL 0 그대로 · USDC 500 → 400", "SOL 0 · USDC 400 그대로"],
            ["벤더 시각(UTC)", f"{c('dateRequested')} 01:00:04.806 · {c('dateBroadcasted')} 01:00:06.599 · {c('dateConfirmed')} 01:00:06.000", f"{c('dateRequested')} 01:00:19.110 · {c('dateBroadcasted')} 01:00:20.879 · {c('dateConfirmed')} 01:00:20.000", f"{c('dateRequested')} 01:00:33.903"],
        ]) + "\n" + lst([
            f"ATA 없는 주소로 보낸 거래의 안쪽 instruction은 순서대로 Token {c('getAccountDataSize')}({c('extensionTypes')} immutableOwner) → System {c('createAccount')}({c('source')} 대납 지갑, {c('lamports')} 754475, {c('space')} 165, {c('owner')} Token 프로그램) → {c('initializeImmutableOwner')} → {c('initializeAccount3')}({c('owner')} = 받는 주소).",
            f"{c('GET /fee-sponsors/{id}/fees')} 항목 둘: {c('fee')} &quot;11532&quot;·&quot;10045&quot;, {c('sponsoreeId')} = 보내는 지갑. rent 754475는 항목에 없었다.",
            f"Dfns 응답의 {c('dateConfirmed')}가 같은 응답의 {c('dateBroadcasted')}보다 앞이다(값 그대로). 체인 {c('blockTime')}은 01:00:06·01:00:20 UTC로 {c('dateConfirmed')}와 같은 초다.",
            "시험 전 이 org의 fee sponsor는 둘 모두 EthereumSepolia였고, 이번에 SolanaDevnet sponsor 하나를 만들어 Active로 두었다.",
        ])),
))

# 9~13. durable nonce(2026-12-10 시험) — 값은 questions/solana-durable-nonce-direct-test-2026-12-10.md 그대로
DN_ACC1 = "GVX6RajBfQwPojWqwZ3XGisquNTA5k1HrgdZrpcpt8TU"
DN_ACC2 = "6TdhEL5KJnQq3PFZMHfjhu7AVovszZYiMMGSwvRrA5PS"
DFNS_RES = "all nonce accounts for wallet 6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg are currently reserved — wait for one to be released or create more"
DFNS_NONE = "no nonce account available for wallet 6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg — create one with kind: 'CreateSolanaNonceAccounts' first"
J_UDN = '{"useDurableNonce": false}'
J_LIFE = '{"nonce": "5ntAPNxesNG8D1S6vS2hHT2XVV8Rzzzt7ENKGXQDGjqn"}'
J_OK = '{"success": true}'
J_1440 = '{"message": "Unsupported asset: SOL_USDC_JKVK", "code": 1440}'
J_1443 = '{"message": "RBF transaction already mined", "code": 1443}'
FB1406 = '{"message": "Canceling the transaction failed", "code": 1406}'
FB_NONCE_META = "2026-12-10 UTC, 기존 vault(USDC 20을 받아 둔 vault)에서 Dfns 지갑 주소로 USDC. workspace 설정(Solana 대납 켜짐 · relay = 기존 vault)은 바꾸지 않았고 송금은 모두 기존 vault가 보냈다."
DF_NONCE_META = "2026-12-10 UTC, SOL·USDC가 있는 Dfns 지갑에서 다른 Dfns 지갑으로 USDC(최소 단위)."

S.append(qsec(
    "q-nonce-use",
    (f"{FB_NONCE_META} 체인 조회 05:11~05:13 UTC(12-09·12-10에 Fireblocks가 낸 거래 8건), 송금 05:15~05:27 UTC.", f"{DF_NONCE_META} 05:17~05:19 UTC."),
    col("Fireblocks", "Fireblocks가 낸 Solana 거래를 체인에서 읽었고, 송금 하나에는 <code>extraParameters</code> {<code>useDurableNonce</code>: false}를 넣어 보냈다.",
        [(["앱", "Fireblocks", "Solana 체인"], [
            ("msg", "앱", "Fireblocks", "POST /v1/transactions(USDC, useDurableNonce false)"),
            ("back", "Fireblocks", "앱", "SUBMITTED"),
            ("sig", "Fireblocks", [FB_SIG]),
            ("msg", "Fireblocks", "Solana 체인", "거래 하나 제출"),
            ("note", "Fireblocks", "Solana 체인", ["첫 instruction: advanceNonce", "  (nonce 계정은 거래마다 다름)", "transferChecked", "compute budget 둘"]),
            ("back", "Fireblocks", "앱", "(조회) COMPLETED/CONFIRMED · useDurableNonce false"),
        ], "Fireblocks: useDurableNonce false를 넣은 송금도 체인 거래는 advanceNonce로 시작")],
        lst([
            "체인에서 읽은 Fireblocks 거래 22건(12-09·12-10 8건 — SOL 송금 2건 포함, 이번 송금 14건) 모두 첫 instruction이 <code>advanceNonce</code>였고 nonce 계정은 22개가 모두 달랐다.",
            f"<code>useDurableNonce</code> false 송금: 200, 조회 응답 {c('extraParameters')} {c(J_UDN)}. 체인 거래 {a('2RzxatXU8w4Xkg8vS8QZsyd4wtbcaz5X2ugd6phMLWjJNnY1gnemR8xZPRsFHKsmBzs6M1smZthSGD5htbCrj8xG')}(slot 531434620)의 첫 instruction은 {c('advanceNonce')}(nonce 계정 {a('CCfa4z5HMztrxs97KgmeKb4VVXFPcieUivLmFes21gbm')})였다.",
            f"Fireblocks 거래 조회 응답에는 nonce 계정을 알려 주는 칸이 없었다({c('blockInfo')}는 {c('blockHeight')}·{c('blockHash')}). nonce 계정은 체인 거래에서만 읽었다.",
            "Fireblocks 문서 <a href=\"https://developers.fireblocks.com/transactions/solana-program-calls\">Interact with Solana Programs</a>: <q>By default, Fireblocks includes a durable nonce in your transaction by adding an <code>AdvanceNonce</code> instruction.</q> · <q><strong>useDurableNonce</strong> is only used with Solana Program Calls. Other transactions do not use this field and will ignore its value.</q>",
        ])),
    col("Dfns", "같은 지갑에서 <code>useDurableNonce</code> 없이 보낸 송금과 true로 보낸 송금의 체인 거래를 읽었다.",
        [(["앱", "Dfns", "Solana 체인"], [
            ("msg", "앱", "Dfns", "Spl 송금(useDurableNonce 없음)"),
            ("sig", "Dfns", ["보내는 지갑 키: 거래"]),
            ("msg", "Dfns", "Solana 체인", "거래 하나 제출"),
            ("note", "Dfns", "Solana 체인", ["recent blockhash", "compute budget 둘", "transferChecked", "(advanceNonce 없음)"]),
            ("back", "Dfns", "앱", "200 · Broadcasted"),
            ("msg", "앱", "Dfns", "Spl 송금 · useDurableNonce true"),
            ("sig", "Dfns", ["보내는 지갑 키: 거래"]),
            ("msg", "Dfns", "Solana 체인", "거래 하나 제출"),
            ("note", "Dfns", "Solana 체인", ["advanceNonce", "  (authority = 보내는 지갑)", "compute budget 둘", "transferChecked"]),
            ("back", "Dfns", "앱", "200 · Broadcasted"),
        ], "Dfns: 기본은 recent blockhash, useDurableNonce true면 advanceNonce")],
        lst([
            f"<code>useDurableNonce</code> 없음: 서명 하나(보낸 지갑), compute budget 둘 → {c('transferChecked')}, {c('advanceNonce')} 없음, Dfns {c('fee')} &quot;5045&quot;.",
            f"<code>useDurableNonce</code> true: {c('advanceNonce')}({c('nonceAuthority')} = 보낸 지갑 주소) → compute budget 둘 → {c('transferChecked')}, 서명 하나, {c('fee')} &quot;5061&quot;. 조회 응답 {c('details.lifetime')} {c(J_LIFE)}, {c('details.instructions')} 첫 줄에 {c('advanceNonce')}의 {c('nonceAccount')}.",
            f"true로 보내려면 nonce 계정이 먼저 있어야 했다({ln('q-nonce-account', 'nonce 계정은 누가 만들고 비용을 내나')}).",
            "Dfns 문서 <a href=\"https://docs.dfns.co/networks/solana\">Solana</a>: <q>Solana transactions require a <strong>recent blockhash</strong>, which stays valid for about 150 blocks (roughly 90 seconds).</q>",
        ])),
))

S.append(qsec(
    "q-nonce-account",
    ("2026-12-10 05:11~05:13 UTC, 체인 조회만(벤더 호출 아님) — Fireblocks가 12-09·12-10에 낸 거래 8건(이 페이지의 vault 셋이 보낸 USDC 송금 6건, 기존 vault의 SOL 송금 2건)의 nonce 계정.", f"{DF_NONCE_META} 05:17 UTC."),
    col("Fireblocks", "Fireblocks 거래에 쓰인 nonce 계정을 체인에서 조회했다(계정 정보, 가장 오래된 거래까지의 거래 목록, 두 계정의 최근 25건).",
        [(["앱", "Solana 체인"], [
            ("msg", "앱", "Solana 체인", "getTransaction(Fireblocks 거래 8건)"),
            ("back", "Solana 체인", "앱", "advanceNonce · nonce 계정 8개"),
            ("msg", "앱", "Solana 체인", "getAccountInfo(nonce 계정 8개)"),
            ("back", "Solana 체인", "앱", "System 소유 · 80바이트 · 약 1,500,000"),
            ("msg", "앱", "Solana 체인", "getSignaturesForAddress(끝까지)"),
            ("back", "Solana 체인", "앱", "2025-01-19 만든 거래(authority가 냄)"),
        ], "Fireblocks: 조회한 nonce 계정 8개는 nonce authority 주소가 만들고 1,500,000 lamports씩 넣음")],
        table(["", "값"], [
            ["nonce authority", f"{a(NONCE_AUTH)} — 거래 22건 모두 같음, 보내는 vault·relay vault 주소가 아님. 거래 서명자는 보내는 vault 주소 + 이 주소(대납 거래는 relay vault 주소도)"],
            ["nonce 계정", "거래마다 다름 — 12-09·12-10 거래 8건에 8개, 이번 송금 14건에 14개, 서로 겹치지 않음"],
            ["계정(8개 조회)", f"owner System Program, data 80바이트, authority = 위 주소, 잔고 1,500,000~1,500,021 lamports(조회 때 80바이트 최소 잔고 {c('getMinimumBalanceForRentExemption(80)')}은 535,600)"],
            ["계정을 만든 거래(조회한 8개)", f"2025-01-19 10:00:30~10:08:27 UTC, 위 주소가 수수료를 낸 {c('createAccount')}(lamports 1,500,000, space 80, {c('source')} = 위 주소) + {c('initializeNonce')} — 위 주소 −1,510,000 = 1,500,000 + 수수료 10,000"],
            ["계정마다 거래 수", "326~376건"],
            ["두 계정의 최근 25건", "nonce authority는 모두 위 주소, 수수료 낸 주소는 18가지·17가지(기존 vault는 각 1건)"],
            ["nonce authority 주소", "System Program 소유, 잔고 15,760,748,023 lamports"],
        ]) + "\n" + lst([
            "Fireblocks WalletConnect 거래 안내 <a href=\"https://www.fireblocks.com/solana-institutional-access-program\">Solana Institutional Access Program: Protocol Onboarding Kit</a>: <q>Who creates and funds the nonce accounts? Fireblocks. Allocation, funding (rent-exemption), locking, advancing, recycling, and starvation prevention are all owned by Fireblocks.</q> 일반 송금의 nonce 계정을 누가 두는지는 개발자 문서에서 찾지 못했다.",
        ])),
    col("Dfns", "nonce 계정이 없는 지갑에서 <code>useDurableNonce</code> true 송금을 보내 보고, <code>POST /wallets/{id}/transactions</code> {kind <code>CreateSolanaNonceAccounts</code>, count 2}로 계정 둘을 만들었다.",
        [(["앱", "Dfns", "Solana 체인"], [
            ("msg", "앱", "Dfns", "Spl · useDurableNonce true(nonce 계정 없음)"),
            ("fail", "Dfns", "앱", "200 · Failed · txHash 없음"),
            ("msg", "앱", "Dfns", "CreateSolanaNonceAccounts · count 2"),
            ("sig", "Dfns", ["보내는 지갑 키: 거래"]),
            ("msg", "Dfns", "Solana 체인", "거래 하나 제출"),
            ("note", "Dfns", "Solana 체인", ["compute budget 둘", "createAccountWithSeed nonce/0", "initializeNonce", "createAccountWithSeed nonce/1", "initializeNonce"]),
            ("back", "Dfns", "앱", "200 · Broadcasted"),
            ("back", "Dfns", "앱", "(조회) Confirmed · fee 5099"),
        ], "Dfns: 보내는 지갑이 nonce 계정 둘을 만들고 rent를 냄")],
        lst([
            f"nonce 계정 없이 보낸 송금: 200, {c('status')} {c('Failed')}, {c('txHash')} 없음, {c('reason')} &quot;{DFNS_NONE}&quot;.",
            f"만들기 거래 {a('449jf2Z57A8RtjwXJw9yHsF9rPffgBVzmKwvRBUdarSPjYCq6Vknfgq1dbc5Erp7P5aBNtAnPHbWTRe3rRDHbFpR')}(slot 531435099): 서명 하나(지갑), {c('createAccountWithSeed')}({c('base')}·{c('source')} = 지갑 주소, {c('seed')} &quot;nonce/0&quot;·&quot;nonce/1&quot;, space 80, lamports 535,600, owner System Program) → {c('initializeNonce')}({c('nonceAuthority')} = 지갑 주소). {c('dateRequested')} 05:17:43.259 · {c('dateBroadcasted')} 05:17:44.309 · {c('dateConfirmed')} 05:17:46.000 UTC.",
            f"새 계정 {a(DN_ACC1)}·{a(DN_ACC2)}: 각 535,600 lamports(그때 {c('getMinimumBalanceForRentExemption(80)')} 응답과 같음), authority = 지갑 주소.",
            "지갑 SOL 48,412,491 → 47,336,192 lamports(−1,076,299 = 535,600 × 2 + 수수료 5,099). 시험 끝에도 두 계정은 535,600 lamports·authority 그대로였다.",
            "Dfns 문서 <a href=\"https://docs.dfns.co/guides/solana-durable-nonces\">Use Solana durable nonces</a>: <q>DFNS manages a pool of nonce accounts per wallet.</q> · <q>Each account locks a small rent-exempt SOL deposit, paid by the paying wallet.</q> · <q>Neither the dashboard nor the API lists a wallet's nonce accounts</q>",
        ])),
))

S.append(qsec(
    "q-nonce-parallel",
    (f"{FB_NONCE_META} 05:15 UTC, 3건(USDC 0.001001~0.001003) · 6건(0.001001~0.001006). 조회 사이 0.7초 쉼.", f"{DF_NONCE_META} 05:17~05:18 UTC."),
    col("Fireblocks", "기존 vault에서 USDC 송금 3건을, 이어 6건을 같은 순간에 보냈다(금액만 다름).",
        [(["앱", "Fireblocks", "Solana 체인"], [
            ("msg", "앱", "Fireblocks", "POST /v1/transactions × 6(같은 순간)"),
            ("back", "Fireblocks", "앱", "200 · SUBMITTED × 6"),
            ("back", "Fireblocks", "앱", "(조회) QUEUED · PENDING_SIGNATURE …"),
            ("sig", "Fireblocks", [FB_SIG]),
            ("msg", "Fireblocks", "Solana 체인", "거래 6개 제출"),
            ("note", "Fireblocks", "Solana 체인", ["건마다 다른 nonce 계정", "체인에 들어간 순서:", "요청 5·3·4·2·6·1"]),
            ("back", "Fireblocks", "앱", "(조회) COMPLETED/CONFIRMED × 6"),
        ], "Fireblocks: 한 vault에서 6건 동시, 모두 성공")],
        table(["", "3건 동시", "6건 동시"], [
            ["결과", f"3건 모두 {c('COMPLETED')}/{c('CONFIRMED')}, 실패·거절 없음", f"6건 모두 {c('COMPLETED')}/{c('CONFIRMED')}, 실패·거절 없음"],
            ["조회로 본 상태", f"3건이 같은 때 {c('PENDING_SIGNATURE')}였고, 그 앞의 {c('QUEUED')}는 1건에서 봄", f"{c('QUEUED')}는 4건(요청 5·3·6·1)에서 봄 — 0.7초 간격 조회라 건마다 본 상태가 다름"],
            [f"{c('createdAt')}", "05:15:18.013~18.017 UTC", "05:15:33.681~34.091 UTC"],
            [f"끝 {c('lastUpdated')}", "05:15:25.045~25.665 UTC", "05:15:38.653~43.868 UTC"],
            ["체인 slot", "531434505 · 531434507 · 531434508", "531434564~531434584, 들어간 순서 요청 5·3·4·2·6·1"],
            ["수수료 · nonce 계정", "10,026씩 · 3개 모두 다름", "10,018씩 · 6개 모두 다름"],
        ]) + "\n" + lst([
            "Fireblocks 문서 <a href=\"https://developers.fireblocks.com/docs/manage-withdrawals-at-scale\">Manage withdrawals at scale</a>: <q>On Solana, Fireblocks supports parallel transaction serialization per wallet using durable nonces, with up to 1,000 concurrent transactions in non-finalized states.</q> · <q>For wallets that support parallel processing (specifically Solana and Tron), enable parallel processing for up to five concurrent transactions.</q>(켜는 방법은 이 문서에 없다) <a href=\"https://developers.fireblocks.com/reference/statuses\">Statuses</a>의 Queued: <q>Fireblocks can only process a single transaction per blockchain standard per vault account.</q>",
            "parallel processing 설정은 켜는 곳을 문서에서 찾지 못했고 바꾸지 않았다 — 이번 값은 지금 설정 그대로의 관찰이다.",
        ])),
    col("Dfns", "같은 지갑에서 blockhash 송금 3건·6건을 같은 순간에 보냈고, nonce 계정 2개를 만든 뒤 durable nonce 송금 4건을 같은 순간에 보냈다. 이어 nonce 계정이 다시 쓰이는 때를 봤다.",
        [(["앱", "Dfns", "Solana 체인"], [
            ("msg", "앱", "Dfns", "Spl × 4 · useDurableNonce true(같은 순간)"),
            ("back", "Dfns", "앱", "200 · Broadcasted × 2"),
            ("fail", "Dfns", "앱", "200 · Failed × 2(계정 모두 사용 중) · txHash 없음"),
            ("sig", "Dfns", ["보내는 지갑 키: 거래 2개"]),
            ("msg", "Dfns", "Solana 체인", "거래 2개 제출(nonce 계정 하나씩)"),
            ("back", "Dfns", "앱", "(조회) Confirmed × 2"),
        ], "Dfns: nonce 계정 2개에 durable nonce 송금 4건 동시 — 2건 성공, 2건 바로 실패")],
        table(["", "blockhash 3건", "blockhash 6건", "durable nonce 4건(nonce 계정 2개)"], [
            [f"{c('POST')} 응답", f"200 {c('Broadcasted')} × 3", f"200 {c('Broadcasted')} × 6", f"200 {c('Broadcasted')} × 2 · 200 {c('Failed')} × 2({c('txHash')} 없음)"],
            ["끝 상태", f"{c('Confirmed')} × 3", f"{c('Confirmed')} × 6", f"{c('Confirmed')} × 2 · {c('Failed')} × 2"],
            ["체인", "slot 531434919 · 531434920 · 531434919, recentBlockhash 두 가지", "slot 531434989(둘) · 531434990(셋) · 531434991(하나), recentBlockhash 세 가지", f"slot 531435168 · 531435165, nonce 계정 {a(DN_ACC2)} · {a(DN_ACC1)}"],
            [f"Dfns {c('fee')}", "&quot;5045&quot;", "&quot;5045&quot;", "&quot;5061&quot;"],
        ]) + "\n" + lst([
            f"실패 {c('reason')} 원문: &quot;{DFNS_RES}&quot;.",
            "끝난 뒤 durable nonce 송금 2건을 같은 순간에: 2건 모두 성공, nonce 계정을 하나씩 썼다.",
            f"다시 쓰이는 때: 송금 2건을 같은 순간에 보내 둘 다 {c('Broadcasted')}(05:18:36 UTC) 응답을 받은 직후 보낸 송금은 {c('Failed')}(같은 {c('reason')}) — 그 직후 조회한 그 2건은 둘 다 {c('Broadcasted')}였다. 그 2건이 {c('Confirmed')}인 것을 본 직후(05:18:40.966 UTC) 보낸 송금은 {c('Broadcasted')} → {c('Confirmed')}(nonce 계정 {a(DN_ACC1)}). {c('Failed')}였던 송금은 나중에 다시 조회해도 {c('Failed')}·{c('txHash')} 없음.",
            "Dfns 문서 <a href=\"https://docs.dfns.co/guides/solana-durable-nonces\">Use Solana durable nonces</a>: <q>each durable-nonce transfer then reserves one free account from the pool automatically and releases it once the transaction confirms</q> · <q>Each nonce account serves one in-flight transaction at a time, so create as many as you need to sign in parallel (1–8 per request).</q>",
        ])),
))

S.append(qsec(
    "q-nonce-cancel",
    (f"{FB_NONCE_META} 05:16~05:27 UTC, USDC 0.002001~0.002004 · 0.004001.", f"{DF_NONCE_META} 05:19 UTC, blockhash 송금 1건(amount <code>702</code>)."),
    col("Fireblocks", "송금 4건을 하나씩 만들고 서로 다른 때에 <code>POST …/cancel</code>을 보냈다. 끝난 송금에는 drop과 <code>replaceTxByHash</code>(새 송금 요청에 바꿀 거래의 hash를 넣는 칸)를, 체인에 보내는 중(<code>BROADCASTING</code>)으로 보인 송금의 hash로도 <code>replaceTxByHash</code>를 보냈다.",
        [(["앱", "Fireblocks", "Solana 체인"], [
            ("msg", "앱", "Fireblocks", "cancel(SUBMITTED · PENDING_SIGNATURE 때)"),
            ("back", "Fireblocks", "앱", "200 → CANCELLED · txHash 빈 값"),
            ("msg", "앱", "Fireblocks", "cancel(BROADCASTING · COMPLETED 때)"),
            ("fail", "Fireblocks", "앱", "400 · code 1406"),
            ("msg", "앱", "Fireblocks", "drop · replaceTxByHash(끝난 거래)"),
            ("fail", "Fireblocks", "앱", "400 · code 1440 · 1443"),
            ("msg", "앱", "Fireblocks", "replaceTxByHash(BROADCASTING 거래 hash)"),
            ("back", "Fireblocks", "앱", "200 · SUBMITTED(새 송금)"),
            ("msg", "Fireblocks", "Solana 체인", "거래 둘(다른 nonce 계정)"),
            ("back", "Fireblocks", "앱", "(조회) 둘 다 COMPLETED/CONFIRMED"),
        ], "Fireblocks: 취소는 PENDING_SIGNATURE까지, replaceTxByHash는 같은 금액을 한 번 더 보냄")],
        table(["cancel을 보낸 때", "응답", "끝 상태"], [
            [f"만든 직후({c('SUBMITTED')})", f"200 {c(J_OK)}", f"{c('CANCELLED')}/{c('CANCELLED_BY_USER')}, {c('txHash')} 빈 값"],
            [f"{c('PENDING_SIGNATURE')}를 본 직후", f"200 {c(J_OK)}", f"{c('CANCELLED')}/{c('CANCELLED_BY_USER')}, {c('txHash')} 빈 값"],
            [f"{c('BROADCASTING')}/{c('QUEUED_FOR_BROADCAST')}를 본 직후", f"400 {c(FB1406)}", f"{c('COMPLETED')}/{c('CONFIRMED')}(slot 531434757). cancel은 05:16:25.797 UTC에 보냈고 체인 {c('blockTime')}은 05:16:25 UTC — 초 단위라 앞뒤를 가를 수 없다"],
            [f"{c('COMPLETED')} 뒤", f"400 같은 본문", f"{c('COMPLETED')}/{c('CONFIRMED')}(slot 531434802)"],
        ]) + "\n" + lst([
            f"끝난 송금에 drop: 400 {c(J_1440)}. 그 hash를 {c('replaceTxByHash')}에 넣은 새 송금: 400 {c(J_1443)}, 거래 안 생김.",
            f"{c('BROADCASTING')}으로 보인 송금(USDC 0.004001)의 hash {a('g1sxLYSB5BV4mzg6c3pYy47EC2C3FWawDsqpfF2fBCavGYu5BAfXsAJiEEijjhg8QSK7gm5B2L6JKRxAP5Yr7A9')}를 {c('replaceTxByHash')}에 넣은 같은 송금: 200 {c('SUBMITTED')}(응답은 {c('id')}·{c('status')}뿐), 둘째 송금의 조회 응답에 {c('replacedTxHash')} = 첫 hash. 둘 다 {c('COMPLETED')}/{c('CONFIRMED')} — 첫 송금 slot 531437530, 둘째 {a('4oBvWtcSxPCd2BMP2rhGEsQS3kP6BbGymkcNMh6LmdgvYkzXosarqiRWKJJ2pjqHZXdCXaDszYoJJLC2eqiSrfBE')} slot 531437552, nonce 계정이 달랐다. USDC 0.004001이 두 번 나갔다.",
            f"그 앞뒤 시각: 첫 거래 체인 {c('blockTime')} 05:27:31 UTC, 둘째 요청을 보낸 때 05:27:31.393 UTC(응답 05:27:32.350), 첫 송금 {c('COMPLETED')} {c('lastUpdated')} 05:27:32.357 UTC — 같은 초라 요청 때 첫 거래가 블록에 들어가 있었는지는 가를 수 없다.",
            "취소된 두 건은 체인 hash가 없어 어느 nonce 계정이 잡혔는지 볼 수 없었다.",
            "Fireblocks 문서 <a href=\"https://developers.fireblocks.com/api-reference/transactions/cancel-a-transaction\">Cancel a transaction</a>: <q>Can be used only for transactions that did not get to the BROADCASTING state.</q> <a href=\"https://developers.fireblocks.com/docs/boost-transactions\">Boost Transactions</a>에는 Solana 항목이 없다.",
        ])),
    col("Dfns", "blockhash 송금 1건을 만들고 abort·cancel·speed-up을 요청 응답 직후와 <code>Confirmed</code> 뒤에 한 번씩 보냈다.",
        [(["앱", "Dfns"], [
            ("msg", "앱", "Dfns", "Spl 송금"),
            ("back", "Dfns", "앱", "200 · Broadcasted"),
            ("msg", "앱", "Dfns", "PUT …/abort"),
            ("fail", "Dfns", "앱", "400 · Executing일 때만"),
            ("msg", "앱", "Dfns", "POST …/cancel · POST …/speed-up"),
            ("fail", "Dfns", "앱", "400 · SolanaDevnet 지원 안 함"),
            ("back", "Dfns", "앱", "(조회) Confirmed"),
            ("note", "앱", "Dfns", ["Confirmed 뒤 세 요청 다시 —", "같은 400"]),
        ], "Dfns: Solana 송금의 abort·cancel·speed-up 모두 400")],
        table(["요청", "응답(두 번 모두 400)"], [
            [c("PUT /wallets/{id}/transfers/{id}/abort"), f"&quot;Transfer can only be aborted when in 'Executing' status. Current status: Broadcasted&quot;({c('Confirmed')} 뒤에는 &quot;… Current status: Confirmed&quot;)"],
            [c("POST …/cancel"), "&quot;SolanaDevnet does not support transfer cancellation&quot;"],
            [c("POST …/speed-up"), "&quot;SolanaDevnet does not support transfer speed up&quot;"],
        ]) + "\n" + lst([
            f"송금은 {c('Confirmed')}({a('31ScoHfccjAdtPbsS9HfbBTg3yx8DMR584mSxsQaduXgui9LNts86bBCpJDmeoKuoVkU3UUu3zkR8oo7u8QUBhgz')}).",
            f"이번 Dfns 송금의 {c('POST')} 응답은 모두 받자마자 {c('Broadcasted')} 또는 {c('Failed')}였고 {c('Executing')} 응답은 보지 못했다(2026-12-10 시험, 승인 정책 없음).",
            "Dfns 문서 <a href=\"https://docs.dfns.co/api-reference/wallets/cancel-transfer\">Cancel Transfer</a>: <q>This endpoint works for:</q> 첫 항목 <q>EVM-compatible networks (Ethereum, Polygon, BSC, etc.)</q> · <a href=\"https://docs.dfns.co/api-reference/wallets/abort-transfer\">Abort Transfer</a>: <q>Aborts a transfer that is currently in 'Executing' status and has not yet been signed.</q>",
        ])),
))

EXP = [
    ("120", "true", "Broadcasted", "110", "Confirmed", "wEaqokqbhNYuN2LK593rPmWkWgBDzLeEtSeftufFMjC98aHmTLHCxX1UUiew4ZwpYPodXytnFkaUg4rWMx9kKe9", "531435927"),
    ("28", "true", "Broadcasted", "18", "Confirmed", "1BZfh1nt4VKenM3BWGbsCpvHp5PkQpn5CYA2RbtAKu9trStGbUvQBwSUTMa3dg3XZLzyyfv44YBMrC6NaT2puUk", "531436956"),
    ("22", "true", "Broadcasted", "13", "Confirmed", "4mdG7Ss7seXU4jiJXDseFvnenSgE9xLpsTsuk7sg46su66yoQFCLMk61kt913paV6j5fGRD6p2MFqf6P2GsmsjYF", "531437118"),
    ("18", "true", "Broadcasted", "10", "Confirmed", "4JX3vXR3zY2A5PnZEQgp3TsRvorc8doJcjfmeiwtLUdueV7UqFd2FwsHiWSYuAL6DB41ZKNoFbhbxHS1Sp5VLwgf", "531437288"),
    ("13", "true", "Failed", "2", "Failed", "", ""),
    ("9", "true", "Failed", "1", "Failed", "", ""),
    ("6", "true", "Failed", "−2", "Failed", "", ""),
    ("2", "false", "Failed", "−6", "Failed", "", ""),
    ("0", "false", "Failed", "−7", "Failed", "", ""),
    ("−20", "false", "Failed", "−30", "Failed", "", ""),
]
S.append(qsec(
    "q-nonce-expire",
    ("2026-12-10 05:27 UTC, 기존 vault(USDC 20을 받아 둔 vault)가 자기에게 SOL 1 lamport를 보내는 거래 요청 1건(<code>createdAt</code> 05:27:05.740 UTC).", "2026-12-10 05:20~05:26 UTC, SOL이 있는 Dfns 지갑(위 절들과 같은 지갑)이 자기에게 SOL 몇 lamport — 10건."),
    col("Fireblocks", "blockhash로 보내는 거래를 내려고 <code>POST /v1/transactions</code> {operation <code>PROGRAM_CALL</code>, <code>extraParameters</code> {<code>programCallData</code> = 기존 vault가 자기에게 SOL 1 lamport를 보내는 서명 전 거래(유효한 blockhash), <code>useDurableNonce</code>: false}}를 보냈다.",
        [(["앱", "Fireblocks"], [
            ("msg", "앱", "Fireblocks", "POST /v1/transactions(PROGRAM_CALL)"),
            ("back", "Fireblocks", "앱", "200 · SUBMITTED"),
            ("back", "Fireblocks", "앱", "(조회) PENDING_ENRICHMENT"),
            ("fail", "Fireblocks", "앱", "(조회) BLOCKED_BY_POLICY · txHash 빈 값"),
        ], "Fireblocks: blockhash 거래 요청이 정책에 막힘")],
        lst([
            "workspace의 정책 규칙은 조회하지 않았고, 만료된 blockhash는 넣어 보지 않았다.",
            "Fireblocks 문서 <a href=\"https://developers.fireblocks.com/reference/sub-statuses\">Sub-Statuses</a>는 <code>TIMEOUT</code>·<code>LOCKING_NONCE_ACCOUNT_TIMEOUT</code>·<code>NONCE_ALLOCATION_FAILED</code>·<code>DROPPED_BY_BLOCKCHAIN</code>을 적지만 Solana에서 어느 것이 나오는지는 적지 않는다.",
        ])),
    col("Dfns", "<code>POST /wallets/{id}/transactions</code> {kind <code>Transaction</code>}에 지갑이 자기에게 SOL 몇 lamport를 보내는 서명 전 거래를 넣었다. devnet에서 받은 blockhash가 유효 높이(<code>lastValidBlockHeight</code>)에 가까워지거나 지난 뒤에 냈다.",
        [(["앱", "Dfns", "Solana 체인"], [
            ("msg", "앱", "Solana 체인", "getLatestBlockhash"),
            ("back", "Solana 체인", "앱", "blockhash · lastValidBlockHeight"),
            ("note", "앱", "Solana 체인", ["남은 블록이 줄 때까지 기다림"]),
            ("msg", "앱", "Dfns", "kind Transaction(그 blockhash)"),
            ("fail", "Dfns", "앱", "남은 블록 13 이하: 200 · Failed · txHash 없음"),
            ("back", "Dfns", "앱", "18 이상: 200 · Broadcasted"),
            ("msg", "Dfns", "Solana 체인", "거래 제출"),
            ("back", "Dfns", "앱", "(조회) Confirmed"),
        ], "Dfns: 만료가 가까운 blockhash 거래는 요청 응답에서 바로 Failed")],
        table(["제출 직전 남은 블록", c("isBlockhashValid"), f"{c('POST')} 응답", "응답 뒤 남은 블록", "끝 상태"],
              [[r, c(v), c(p) + ("" if p == "Broadcasted" else " &quot;Transaction simulation failed&quot;"), af,
                (f"{c(e)} {a(h)}(slot {s})" if h else f"{c(e)}, {c('txHash')} 없음")] for r, v, p, af, e, h, s in EXP]) + "\n" + lst([
            f"남은 블록 = {c('lastValidBlockHeight')} − {c('getBlockHeight')}(confirmed), {c('isBlockhashValid')}는 processed 기준. blockhash를 받은 때부터 제출 직전까지 7.9~41.0초에 devnet 블록 높이는 28~170 올랐다.",
            f"{c('Failed')} 6건은 {c('txHash')}·{c('dateBroadcasted')}가 없었고 나중에 다시 조회해도 {c('Failed')}였다(유효 높이를 20블록 지난 건은 8분 뒤에도 같음). 지갑 SOL은 들어간 4건의 수수료(5,000씩)만 줄었다.",
            f"{c('Broadcasted')}로 나간 뒤 체인에 안 들어간 건은 나오지 않았다.",
            "Dfns 문서 <a href=\"https://docs.dfns.co/networks/solana\">Solana</a>: <q>If the blockhash expires before broadcast, the transaction will fail.</q>",
        ])),
))

# 승인 대기(2026-12-11 Dfns 승인 정책 시험) — 값은 같은 기록의 '승인 정책으로 서명을 묶은 시험' 절 그대로
J_DBG = '{"pool": 2, "network": "SolanaDevnet", "authority": "6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg"}'
S.append(qsec(
    "q-nonce-approval",
    ("하지 않았다.", "2026-12-11 01:05~01:23 UTC, nonce 계정 2개를 둔 Dfns 지갑(앞 durable nonce 시험과 같은 지갑)에서 다른 Dfns 지갑으로 USDC(최소 단위). 승인 정책은 시험 지갑 하나에만 걸었고 끝난 뒤 지웠다."),
    col("Fireblocks", "Fireblocks에서는 송금을 승인 대기로 묶어 두지 않았다.", [],
        lst([
            "묶어 둘 방법으로 찾은 것은 Fireblocks의 승인·서명 대기뿐이고 정책이 있어야 해서 하지 않았다(정책을 만들지 않음).",
        ])),
    col("Dfns", "시험 지갑에만 걸리는 승인 정책(<code>Wallets:Sign</code>, 항상 승인 요청, 승인자 = 송금을 요청한 것과 같은 서비스 계정 하나(<code>initiatorCanApprove</code>·<code>serviceAccountsCanApprove</code> true), 자동 거절 30분(<code>autoRejectTimeout</code> 30))을 만들고, 송금을 <code>Pending</code>에 둔 채 기다렸다가 승인하거나 거절했다. 끝난 뒤 정책을 지웠다(<code>Archived</code>).",
        [(["앱", "Dfns", "Solana 체인"], [
            ("msg", "앱", "Dfns", "Spl 송금(blockhash)"),
            ("back", "Dfns", "앱", "200 · Pending · txHash 없음"),
            ("note", "앱", "Dfns", ["125초·605초 기다림", "— 그동안 Pending"]),
            ("msg", "앱", "Dfns", "POST …/decisions(Approved)"),
            ("back", "Dfns", "앱", "200 · Approved"),
            ("sig", "Dfns", ["보내는 지갑 키: 거래"]),
            ("msg", "Dfns", "Solana 체인", "거래 제출"),
            ("note", "Dfns", "Solana 체인", ["recentBlockhash = 승인 직전에", "조회한 높이보다 뒤 블록의 값"]),
            ("back", "Dfns", "앱", "(조회) Confirmed"),
        ], "Dfns: blockhash 송금을 2분·10분 승인 대기로 묶었다가 승인 — 둘 다 Confirmed"),
         (["앱", "Dfns", "Solana 체인"], [
            ("msg", "앱", "Dfns", "durable nonce 송금 × 3(계정 2개)"),
            ("back", "Dfns", "앱", "200 · Pending × 3 · 거절 없음"),
            ("msg", "앱", "Dfns", "셋을 같은 때 Approved"),
            ("sig", "Dfns", ["보내는 지갑 키: 거래 2개"]),
            ("msg", "Dfns", "Solana 체인", "거래 2개(nonce 계정 하나씩)"),
            ("back", "Dfns", "앱", "(조회) Confirmed × 2"),
            ("fail", "Dfns", "앱", "(조회) 1건 Failed(계정 모두 사용 중)"),
        ], "Dfns: durable nonce 송금 셋을 같은 때 승인 — 2건 Confirmed, 1건 Failed")],
        table(["blockhash 송금", "2분 기다림", "10분 기다림"], [
            ["승인까지 기다림", f"125초(15초마다 조회, 그동안 {c('Pending')})", f"605초(그동안 {c('Pending')})"],
            ["devnet 블록 높이(요청 직전 → 승인 직전)", "518760307 → 518760831(+524, 127.9초)", "518762151 → 518764660(+2509, 608.5초)"],
            [f"요청 직전 최신 blockhash의 {c('lastValidBlockHeight')}", "518760457", "518762299"],
            ["결과", f"{c('Executing')} → {c('Broadcasted')} → {c('Confirmed')}, {c('fee')} 5045", f"{c('Confirmed')}(01:23:19 UTC 조회), {c('fee')} 5045 — 승인 뒤 {c('Executing')}·{c('Broadcasted')}를 거쳤는지는 조회하지 못함"],
            [f"{c('datePolicyResolved')} → {c('dateBroadcasted')}", "01:07:35.638 → 01:07:36.587 UTC", "01:23:07.341 → 01:23:08.326 UTC"],
            ["체인 거래", f"{a('54T2cAQTShhQjdDaoSpWwxRfysNi2qMxRZdVdtZwM4cpdAkrFsRL6jwMLgS8swMrgz6YxevXqzFo7KGiZK18SMsD')} · slot 531732832, {c('advanceNonce')} 없음", f"{a('3FFdf9JDkcTGPP6aRRpesNKUfNJBs9Lob5LDXmrwqpJYkALq8HKhKsjSzFcXv7zh9jHg3q3bYK9TaQkWL6bokHAa')} · slot 531736713, {c('advanceNonce')} 없음"],
            [f"거래의 {c('recentBlockhash')}", "slot 531732825 블록의 blockhash(블록 높이 518760839 — 승인 직전에 조회한 높이보다 8 높음)", "slot 531736707 블록의 blockhash(블록 높이 518764678 — 승인 직전에 조회한 높이보다 18 높음)"],
        ]) + "\n" +
        table(["durable nonce 송금(nonce 계정 2개)", "결과"], [
            ["3건 대기 → 나중 2건 승인 → 둘이 끝난 뒤 첫 건 승인", f"3건 모두 {c('Pending')}, 거절 없음, 기다리는 동안 nonce 계정 둘의 체인 nonce 값 그대로 → 나중 2건 {c('Confirmed')}(nonce 계정 하나씩) → 첫 건 {c('Confirmed')}(앞에서 쓴 계정, 그 계정의 바뀐 nonce 값). 첫 건은 요청부터 {c('datePolicyResolved')}까지 143.9초"],
            ["거절(Denied)", f"{c('Rejected')}, {c('reason')} &quot;blocked by policy&quot;, {c('txHash')} 없음, nonce 값 거절 앞뒤 같음"],
            ["거절 뒤 2건 승인", f"2건 {c('Confirmed')}(nonce 계정 하나씩)"],
            ["3건을 같은 때 승인", f"2건 {c('Confirmed')}(같은 slot 531734024, 계정 하나씩), 1건 {c('Failed')} — {c('reason')} &quot;{DFNS_RES}&quot;, {c('txHash')} 없음, 응답 {c('debugTrace')} {c(J_DBG)}. 이 건의 승인 객체는 {c('Approved')} 그대로, 다시 조회해도 {c('Failed')}"],
        ]) + "\n" + lst([
            f"{c('Pending')}인 동안 송금 조회 응답에는 {c('txHash')}·{c('details')}가 없었다. 승인 객체 {c('expirationDate')}는 요청 30분 뒤로, 설정한 30분과 같았다(01:05:27.604 요청 → 01:35:27.638 UTC).",
            f"{c('datePolicyResolved')}부터 {c('dateBroadcasted')}까지는 {c('Confirmed')} 아홉 건에서 0.58~1.32초였다.",
            f"정책을 지운 뒤(응답 {c('status')} {c('Archived')}) 보낸 송금은 {c('POST')} 응답부터 {c('Broadcasted')}({c('approvalId')} 없음) → {c('Confirmed')}였다.",
            f"{c('Rejected')}·{c('Failed')} 건의 금액은 나가지 않았고, nonce 계정 둘은 535,600 lamports씩 그대로였다.",
            "Dfns 문서 <a href=\"https://docs.dfns.co/networks/solana\">Solana</a>: <q>For transactions that need more time (such as those requiring policy approval), use a durable nonce account.</q> · <a href=\"https://docs.dfns.co/api-reference/policies\">Policies</a>: <q>Policies are evaluated before the requested action is executed. For <code>Wallets:Sign</code> policies, this means before the MPC signing ceremony begins.</q>",
        ])),
))

# 직접 시뮬레이션(벤더 없음)
S.append(f"""    <section id="simulation">
      <h2>직접 시뮬레이션 — ATA 없는 주소로 토큰을 보내면 체인에서 무슨 일이 나나</h2>
      <p class="verdict">{SIM_VERDICT}</p>
      <details class="more">
        <summary>값·로그 보기</summary>
      <p class="meta">2026-12-09 07:58 UTC, devnet RPC <code>simulateTransaction</code>(<code>sigVerify</code> false, <code>replaceRecentBlockhash</code> true)</p>
      <div class="callout"><p>이 시뮬레이션은 우리가 직접 만든 거래(서명 없음, 보내지 않음)이고 Dfns가 만든 거래가 아니다.</p></div>
{ul([
    f"보내는 쪽: Dfns SolanaDevnet 지갑 {a(DFNS)}(USDC ATA {a(DFNS_ATA)}, 잔고 9000 — 07:58 UTC 상태: 받은 10000에서 1000을 보낸 뒤).",
    f"받는 쪽: 새 ed25519 키 주소 {a(NEW_KEY)}(계정 없음). 그 USDC ATA {a('JMw349BRNPdqAxKkr46kVxTfmREVk8kL9e97NNeCYKK')}도 없음({c('getAccountInfo')} null).",
])}
      <div class="scroll">
        <table>
          <thead><tr><th>경우</th><th>거래에 넣은 instruction</th><th><code>err</code></th><th><code>unitsConsumed</code></th></tr></thead>
          <tbody>
            <tr><td>토큰 송금만</td><td>SPL Token {c("transferChecked")}(1000, decimals 6, 대상 = 받는 쪽 ATA)</td><td>{c(SIM_ERR)}</td><td>218</td></tr>
            <tr><td>ATA 만들기 + 토큰 송금</td><td>ATA 프로그램 {c("createIdempotent")}(payer = 보내는 쪽) → {c("transferChecked")}</td><td>{c("null")}</td><td>13623</td></tr>
            <tr><td>지갑 주소로 토큰 송금</td><td>{c("transferChecked")}(대상 = 받는 쪽 지갑 주소 자체 — 계정 없는 새 키 주소)</td><td>{c(SIM_ERR)}<br>로그는 '토큰 송금만'과 같은 네 줄</td><td>218</td></tr>
          </tbody>
        </table>
      </div>
{log("토큰 송금만 — 로그", LOG1, True)}
{log("ATA 만들기 + 토큰 송금 — 로그", LOG2)}
      </details>
    </section>""")

# 하지 못한 것
S.append(f"""    <section id="not-done">
      <h2>하지 못한 것</h2>
{ul([
    f"'USDC ATA는 있고 다른 SPL 토큰 ATA는 없는' 재현: 두 번째 토큰({c('SOL_TTOKEN_CHGU')}) 잔고가 없어 빼고, USDC만으로 'ATA 없음'을 봤다.",
    "수수료 대납: Dfns는 대납 지갑에 정책(<code>Wallets:Sign</code> 막기·승인 대기)이 걸렸을 때, <code>Spl2022</code> 토큰, <code>useDurableNonce</code>와 함께 쓰기를 보지 않았다. Fireblocks는 Usage <q>Off by default</q>를 콘솔에서 고를 수 없어 기본 끔 + 거래 단위 켬(<code>useGasless</code> true)을 보지 않았다.",
    "입금 알림: 두 벤더 모두 웹훅 받는 서버 쪽 본문은 보지 않았다.",
    "지갑 만들기: Fireblocks 지갑 주소(SOL 주소) 계정은 만든 직후 조회하지 않았다.",
    "계정이 있는(SOL을 가진) 지갑 주소를 대상으로 한 시뮬레이션은 하지 않았다. 지갑 주소 대상 시뮬레이션은 계정 없는 새 키 주소로만 했다.",
    "durable nonce — Fireblocks에서 서명을 90초 넘게 묶어 둔 뒤 내보내기: 묶어 둘 방법으로 찾은 것은 Fireblocks의 승인·서명 대기뿐이고 정책이 있어야 해서 하지 않았다(정책을 만들지 않음). 그래서 Fireblocks durable nonce 송금이 오래 묶였을 때의 끝 상태는 보지 못했다.",
    "durable nonce — Dfns 승인·서명 대기: 자동 거절로 설정한 30분(<code>autoRejectTimeout</code>)이 지나 저절로 거절되는 경우, 10분보다 긴 대기, 사람 승인자·승인 그룹 여럿, <code>Pending</code>·<code>Executing</code>인 송금에 abort, Offline Signer key store 지갑의 서명 대기(승인 대기와 다른 단계), 승인 뒤 실패한 건을 다시 내보내기, 이미 blockhash가 든 거래(Broadcast API)를 승인 대기로 묶기는 하지 않았다. 승인 뒤 서명·내보내기 사이에 blockhash가 만료된 경우는 나오지 않았다.",
    "durable nonce — Fireblocks parallel processing 설정: 켜는 곳을 문서에서 찾지 못했고 설정을 바꾸지 않음 — 이번 값은 지금 설정 그대로의 관찰.",
    "durable nonce — Fireblocks에서 blockhash로 보내는 거래와 그 만료: 거래 요청이 workspace 정책에 막혔다(<code>BLOCKED_BY_POLICY</code>). 정책 규칙은 조회하지 않았다.",
    "durable nonce — 체인에 보낸 상태(Dfns <code>Broadcasted</code>, Fireblocks <code>BROADCASTING</code>)로 나간 뒤 체인에 들어가지 못한 거래는 만들 방법을 찾지 못했다. Dfns abort가 받아들여지는 경우(<code>Executing</code>)는, 승인 정책 없이 보낸 송금(2026-12-10 시험)은 요청 응답이 늘 <code>Broadcasted</code>여서 보지 못했다. 승인 정책을 건 송금은 승인 뒤 <code>Executing</code>을 봤지만 abort를 보내지 않았다.",
    "durable nonce — Fireblocks: 블록에 들어가기 전인 것이 확인된 거래에 <code>replaceTxByHash</code>, 취소 뒤 nonce 계정 상태는 보지 못했다. Dfns: durable nonce 송금에 abort·cancel·speed-up, <code>nonceAuthority</code>를 다른 지갑으로 준 nonce 계정, 수수료 대납과 함께 쓰기는 보지 않았다. 두 벤더 모두 동시 7건 이상·메인넷은 보지 않았다.",
    f"메인넷에서 실제 거래로 rent를 보지는 않았다. 조회({c('getMinimumBalanceForRentExemption(165)')}, 2026-12-10 01:12 UTC)로는 mainnet·devnet 모두 754475 lamports였다. Solana 문서 Rent는 2026-10 기준 165바이트 1,488,440 lamports(바이트당 5,080)로 적는다.",
])}
    </section>""")

PAGE = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Solana 토큰 계정(ATA)</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="page">
  <header>
    <p><a href="index.html">목차</a></p>
    <h1>Solana 토큰 계정(ATA)</h1>
    <p class="meta">2026-12-09 07:30~07:46 · 12-10 00:59~01:12 · 05:11~05:29 · 12-11 01:03~01:23 UTC, Solana devnet에서 Fireblocks 테스트넷 workspace와 Dfns SaaS sandbox(SolanaDevnet)로 시험했다(체인 값은 devnet 공개 RPC로 읽음).</p>
    <p class="meta">한 번 해 본 결과이며 벤더가 보장하는 동작이 아니다.</p>
  </header>
  <main>
{chr(10).join(S)}
  </main>
</div>
</body>
</html>
"""



def term_cards():
    # 용어 상자(explain-solana-ata.html) 카드마다 {낱말: 설명 줄}. 툴팁 문구의 원본은 카드 하나.
    import re
    frag = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "explain-solana-ata.html")).read()
    cards = {}
    for name, body in re.findall(r"<dt><dfn>(.*?)</dfn></dt>\s*<dd>(.*?)</dd>", frag, re.S):
        text = " ".join(re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<p>(.*?)</p>", body, re.S))
        for word in name.split(" · "):  # "fee payer · payer"는 두 낱말이 같은 카드
            cards[word] = text
    if "mint" not in cards or "SPL" not in cards:
        sys.exit("용어 상자 카드 없음")
    n = len(re.findall(r"<dt>", frag))
    if f"<summary>용어 {n}개 " not in frag:
        sys.exit(f"용어 상자 summary의 개수가 {n}개와 다름")
    return cards


TERMS = term_cards()


def term_tips(page):
    # 용어 상자 낱말에 툴팁 — 절마다 처음 나온 곳 하나. 태그 안·pre·svg·script·style·dfn·title·code·a·summary·
    # h1~h3·용어 상자(dl.terms)는 건드리지 않는다. 긴 낱말 먼저(fee payer > payer).
    import re
    skip = re.compile(r"(<dl class=\"terms\">.*?</dl>|<(pre|svg|script|style|dfn|title|code|a|summary|h1|h2|h3|q)\b.*?</\2>|<[^>]+>)", re.S)
    words = sorted(TERMS, key=len, reverse=True)
    def pat(w):
        if re.match(r"[A-Za-z]", w):
            return rf"(?<![A-Za-z0-9_]){re.escape(w)}(?![A-Za-z0-9_])"
        return rf"(?<![가-힣]){re.escape(w)}"  # 한글 낱말은 뒤 조사를 허용
    word_re = re.compile("|".join(f"(?P<w{i}>{pat(w)})" for i, w in enumerate(words)))
    out, count, pos, seen = [], {}, 0, set()

    def wrap(m):
        w = words[int(m.lastgroup[1:])]
        if w in seen:
            return m.group(0)
        seen.add(w)
        count[w] = count.get(w, 0) + 1
        return f'<span class="tip" tabindex="0">{m.group(0)}<span class="tip-text" role="tooltip">{TERMS[w]}</span></span>'

    for m in skip.finditer(page):
        out += [word_re.sub(wrap, page[pos:m.start()]), m.group(0)]
        if m.group(0).startswith(("<section ", '<div class="part"')):
            seen = set()  # 절이나 탭 묶음이 바뀌면 다시 첫 번째부터
        pos = m.end()
    out.append(word_re.sub(wrap, page[pos:]))
    return "".join(out), count


# 툴팁 위치는 seqlib TIP_FIT_JS(화면 기준, 좁은 화면은 CSS가 아래 띠로 고정)
TIP_JS = """<script>
// 용어 상자·시험 자세히의 그림·값은 접혀 있다 — 그 절로 오면(주소 #id·링크) 그 절의 접힌 곳을 펼친다
function openAt(id) {
  var t = id && document.getElementById(id), sec = t && (t.closest("section") || t);
  if (sec && sec.tagName === "SECTION") sec.querySelectorAll("details.more, details.terms").forEach(function (d) { d.open = true; });
}
window.addEventListener("hashchange", function () { openAt(location.hash.slice(1)); });
openAt(location.hash.slice(1));
document.addEventListener("click", function (e) { var a = e.target.closest('a[href^="#"]'); if (a) openAt(a.getAttribute("href").slice(1)); });
""" + TIP_FIT_JS + """</script>"""

page, n = term_tips(add_nav(PAGE, "solana-ata.html", "explain-solana-ata.html", (RESULT, DETAIL_LEAD)))
if page.count("</body>") != 1:
    sys.exit("자리 없음: </body>")
page = page.replace("</body>", TIP_JS + "\n</body>")
print("툴팁", sum(n.values()), "곳:", " · ".join(f"{w} {k}" for w, k in sorted(n.items(), key=lambda x: -x[1])))
open(sys.argv[1], "w").write(page)
