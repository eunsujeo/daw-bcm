# solana-ata.html: 설명(explain-solana-ata.html) + 시험(Solana ATA 직접 시험, 2026-12-09).
# 값은 questions/solana-ata-direct-test-2026-12-09.md와 그 원 기록 그대로. 주소·hash는 앞뒤 5자, 전체는 title.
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


def qsec(sid, title, metas, fb, df, after=""):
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


# 결과 탭: 질문 표 하나. 맨 앞은 두 벤더 같음/다름(다른 행이 위), 칸은 짧은 구(결과 → 누가 → 조건 한 마디),
# 질문에 바로 답하고 벤더 내부 단위·API 칸 이름 대신 읽는 사람 말로. 시험 자세히 탭 절 맨 위 결론 줄은 같은 sid 행의 칸 그대로
# (sid, 같음/다름, 질문, Fireblocks, Dfns, 결론 줄 앞말 — 한 절에 행이 둘이면 둘째 행 앞에 붙임)
RES = [
    ("q-send-no-ata", "다름", "받는 쪽에 ATA가 없을 때 보내면",
     "보통 요청으로 성공 — 보내는 쪽이 ATA를 만들고 rent를 냄",
     "Dfns 송금 요청에 <code>createDestinationAccount: true</code>(받는 쪽 ATA를 만들라는 Dfns 요청 칸)를 넣어야 성공 — 보내는 쪽이 ATA를 만들고 rent를 냄. 없으면 바로 실패", ""),
    ("q-fee", "다름", "SOL 없이 수수료 대납으로 보내면",
     "성공 — 콘솔에서 대납 지갑을 정해 두면 토큰 송금에 기본 적용",
     "성공 — 대납 지갑을 등록하고 송금마다 지정, 지정하지 않으면 실패", ""),
    ("q-fee", "같음", "대납 때 새 ATA rent는 누가 내나", "대납 지갑", "대납 지갑", "새 ATA rent는 "),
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
     "예 — 웹훅마다 받는 쪽 거래 알림",
     "예 — 웹훅 둘 중 한쪽에 입금 이벤트(다른 쪽은 전달 실패 중이던 웹훅, 직후 조회 때 없음)", ""),
    ("q-new-wallet", "같음", "지갑을 새로 만들면 ATA가 체인에 생기나",
     "아니오 — 토큰을 더해도 ATA는 체인에 없음",
     "아니오 — 지갑 주소 계정도 USDC ATA도 체인에 없음", ""),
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
BADGE = {"다름": "diff", "같음": "same"}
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
    "q-new-wallet", "지갑을 새로 만들면 체인에 무엇이 생기나",
    ("2026-12-09 07:34 UTC, 체인 읽기 devnet RPC <code>getAccountInfo</code>", "2026-12-10 01:07 UTC, 체인 읽기 devnet RPC <code>getAccountInfo</code>"),
    col("Fireblocks", "새 vault(주소 비교용 vault)를 만들고 SOL·USDC·시험 토큰 wallet을 차례로 만든 뒤 두 토큰의 ATA를 체인에서 조회했다.",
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
    "q-address", "USDC를 받을 주소는 SOL 주소와 같은가",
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
    "q-receive", "ATA 없는 지갑으로 받으면 무엇이 생기나",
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
    "q-notify", "입금 알림이 오나",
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
    "q-send-no-ata", "ATA 없는 주소로 보내면 누가 ATA를 만드나",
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
    "q-send-ata", "ATA 있는 주소로 보내면 무엇이 다른가",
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
    "q-resend", "받은 토큰을 다시 보낼 수 있나",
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
    "q-fee", "SOL 없는 지갑에서 수수료 대납으로 보낼 수 있나",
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
            f"ATA 없는 주소로 보낸 거래의 안쪽 instruction은 차례로 Token {c('getAccountDataSize')}({c('extensionTypes')} immutableOwner) → System {c('createAccount')}({c('source')} 대납 지갑, {c('lamports')} 754475, {c('space')} 165, {c('owner')} Token 프로그램) → {c('initializeImmutableOwner')} → {c('initializeAccount3')}({c('owner')} = 받는 주소).",
            f"{c('GET /fee-sponsors/{id}/fees')} 항목 둘: {c('fee')} &quot;11532&quot;·&quot;10045&quot;, {c('sponsoreeId')} = 보내는 지갑. rent 754475는 항목에 없었다.",
            f"Dfns 응답의 {c('dateConfirmed')}가 같은 응답의 {c('dateBroadcasted')}보다 앞이다(값 그대로). 체인 {c('blockTime')}은 01:00:06·01:00:20 UTC로 {c('dateConfirmed')}와 같은 초다.",
            "시험 전 이 org의 fee sponsor는 둘 모두 EthereumSepolia였고, 이번에 SolanaDevnet sponsor 하나를 만들어 Active로 두었다.",
        ])),
))

# 9. 직접 시뮬레이션(벤더 없음)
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

# 10. 하지 못한 것
S.append(f"""    <section id="not-done">
      <h2>하지 못한 것</h2>
{ul([
    f"'USDC ATA는 있고 다른 SPL 토큰 ATA는 없는' 재현: 두 번째 토큰({c('SOL_TTOKEN_CHGU')}) 잔고가 없어 빼고, USDC만으로 'ATA 없음'을 봤다.",
    "수수료 대납: Dfns는 대납 지갑에 정책(<code>Wallets:Sign</code> 막기·승인 대기)이 걸렸을 때, <code>Spl2022</code> 토큰, <code>useDurableNonce</code>와 함께 쓰기를 보지 않았다. Fireblocks는 Usage <q>Off by default</q>를 콘솔에서 고를 수 없어 기본 끔 + 거래 단위 켬(<code>useGasless</code> true)을 보지 않았다.",
    "입금 알림: 두 벤더 모두 웹훅 받는 서버 쪽 본문은 보지 않았다.",
    "지갑 만들기: Fireblocks 지갑 주소(SOL 주소) 계정은 만든 직후 조회하지 않았다.",
    "계정이 있는(SOL을 가진) 지갑 주소를 대상으로 한 시뮬레이션은 하지 않았다. 지갑 주소 대상 시뮬레이션은 계정 없는 새 키 주소로만 했다.",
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
    <p class="meta">2026-12-09 07:30~07:46 · 12-10 00:59~01:12 UTC, Solana devnet에서 Fireblocks 테스트넷 workspace와 Dfns SaaS sandbox(SolanaDevnet)로 시험했다(체인 값은 devnet 공개 RPC로 읽음).</p>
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


# 툴팁이 보일 때 본문 칸·표 스크롤 상자 밖으로 나가면 안으로 민다(좁은 화면은 CSS가 아래 띠로 고정)
TIP_JS = """<script>
// 용어 상자·시험 자세히의 그림·값은 접혀 있다 — 그 절로 오면(주소 #id·링크) 그 절의 접힌 곳을 펼친다
function openAt(id) {
  var t = id && document.getElementById(id), sec = t && (t.closest("section") || t);
  if (sec && sec.tagName === "SECTION") sec.querySelectorAll("details.more, details.terms").forEach(function (d) { d.open = true; });
}
window.addEventListener("hashchange", function () { openAt(location.hash.slice(1)); });
openAt(location.hash.slice(1));
document.addEventListener("click", function (e) { var a = e.target.closest('a[href^="#"]'); if (a) openAt(a.getAttribute("href").slice(1)); });
document.querySelectorAll(".tip").forEach(function (t) {
  function fit() {
    var x = t.querySelector(".tip-text");
    x.style.transform = "";
    if (getComputedStyle(x).position === "fixed") return;
    var r = x.getBoundingClientRect(), b = (t.closest(".scroll") || t.closest("main")).getBoundingClientRect();
    var vw = document.documentElement.clientWidth;
    var lo = Math.max(b.left, 0), hi = Math.min(b.right, vw);
    var d = r.right > hi ? hi - r.right : 0;
    if (r.left + d < lo) d = lo - r.left;
    if (d) x.style.transform = "translateX(" + Math.round(d) + "px)";
  }
  t.addEventListener("mouseenter", fit);
  t.addEventListener("focus", fit);
});
</script>"""

page, n = term_tips(add_nav(PAGE, "solana-ata.html", "explain-solana-ata.html", (RESULT, DETAIL_LEAD)))
if page.count("</body>") != 1:
    sys.exit("자리 없음: </body>")
page = page.replace("</body>", TIP_JS + "\n</body>")
print("툴팁", sum(n.values()), "곳:", " · ".join(f"{w} {k}" for w, k in sorted(n.items(), key=lambda x: -x[1])))
open(sys.argv[1], "w").write(page)
