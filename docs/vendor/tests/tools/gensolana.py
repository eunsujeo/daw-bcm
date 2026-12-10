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


S = []

# 0. 결과 요약
S.append(f"""    <section id="summary">
      <h2>결과 요약</h2>
      <p class="meta">링크는 자세한 절로 이어진다</p>
      <div class="scroll">
        <table>
          <thead><tr><th>본 것</th><th>Fireblocks</th><th>Dfns</th></tr></thead>
          <tbody>
            <tr><th>토큰별 주소</th><td>SOL·USDC·시험 토큰 wallet 주소가 모두 같음(= 지갑 주소) — {ln("addresses", "주소")}</td><td>지갑 주소 하나, 토큰별 주소 칸 없음 — {ln("addresses", "주소")}</td></tr>
            <tr><th>wallet을 만든 직후 ATA</th><td>체인에 없음 — {ln("addresses", "주소")}</td><td>받기 전 {c("assets")}에 토큰 없음, ATA 체인에 없음 — {ln("addresses", "주소")}</td></tr>
            <tr><th>ATA 없는 주소로 보내기</th><td>요청 그대로 성공 — 거래에 {c("createIdempotent")}가 들어 있고 보내는 vault가 rent 754475 lamports를 냄 — {ln("fb-send", "보내기")}</td><td>{c("createDestinationAccount")} 없으면 바로 {c("Failed")}({c("txHash")} 없음, 수수료 안 나감), true면 성공 — 보내는 지갑이 rent를 냄 — {ln("dfns-send", "보내기")}</td></tr>
            <tr><th>rent가 응답에 보이는 곳</th><td>{c("networkFee")}에 포함 + {c("paidRent")} 칸 — {ln("fb-send", "보내기")}</td><td>{c("fee")}에 미포함(지갑 SOL 차감으로만 보임) — {ln("dfns-send", "보내기")}</td></tr>
            <tr><th>거래 구성</th><td>{c("advanceNonce")}(durable nonce) 먼저, 서명 둘 — {ln("fb-send", "보내기")}</td><td>durable nonce 없음, compute budget 먼저, 서명 하나 — {ln("dfns-send", "보내기")}</td></tr>
            <tr><th>ATA 없던 쪽이 받은 뒤</th><td>받는 vault에 별도 거래({c("source.type")} {c("UNKNOWN")}) + USDC wallet이 생김(주소 = SOL 주소) — {ln("fb-receive", "받기")}</td><td>history {c("SplTransfer")} {c("In")}({c("to")} = 지갑 주소) + {c("assets")}에 {c("Spl")} + 웹훅 한쪽 목록에 {c("wallet.blockchainevent.detected")}(다른 쪽은 7.2초 뒤 조회 때 없음) — {ln("dfns-receive", "받기")}</td></tr>
            <tr><th>자동으로 생긴 wallet에서 보내기</th><td>성공(create instruction 없음, {c("paidRent")} 칸 없음) — {ln("fb-from-auto", "보내기")}</td><td>토큰별 wallet 없음(지갑 하나) — 받은 USDC를 같은 지갑에서 그대로 보냄 — {ln("dfns-send", "보내기")}</td></tr>
            <tr><th>체인 동작(벤더와 무관)</th><td colspan="2">받는 ATA가 없으면 {c("transferChecked")}만 담은 거래는 {c("InvalidAccountData")}, 앞에 {c("createIdempotent")}를 넣으면 성공 — {ln("simulation", "직접 시뮬레이션")}</td></tr>
          </tbody>
        </table>
      </div>
    </section>""")

# 1. 주소
S.append(f"""    <section id="addresses">
      <h2>토큰별 주소 — 벤더가 보여 준 주소와 ATA</h2>
      <p class="meta">2026-12-09 07:34 UTC, Fireblocks 주소 비교용 vault(새로 만듦) · Dfns SolanaDevnet 지갑 하나(잔고 0) · devnet RPC <code>getAccountInfo</code></p>
      <div class="scroll">
        <table>
          <thead><tr><th>자산</th><th>Fireblocks 자산 id</th><th>mint</th><th>토큰 프로그램</th><th>decimals</th></tr></thead>
          <tbody>
            <tr><td>USDC(Solana devnet)</td><td>{c("SOL_USDC_JKVK")}</td><td>{a(USDC_MINT)}</td><td>SPL Token {a(TOKEN_PROG)}</td><td>6</td></tr>
            <tr><td>시험 토큰(Solana Test Token)</td><td>{c("SOL_TTOKEN_CHGU")}</td><td>{a(TT_MINT)}</td><td>SPL Token {a(TOKEN_PROG)}</td><td>9</td></tr>
          </tbody>
        </table>
      </div>
      <p class="small">USDT는 쓰지 않았다. Fireblocks 지원 자산 목록에서 Solana devnet({c("nativeAsset")} {c("SOL_TEST")})에 딸린 자산은 {c("SOL_TEST")}·{c("SOL_USDC_JKVK")}·{c("SOL_TTOKEN_CHGU")} 셋뿐이었고, USDT Solana는 메인넷 {c("SOL_USDT_EWAY")}({c("nativeAsset")} {c("SOL")})만 있었다.</p>
      <div class="scroll">
        <table>
          <thead><tr><th>자산</th><th>벤더가 보여 준 주소</th><th>ATA 주소(계산, 체인에 아직 없음)</th><th>같은가</th></tr></thead>
          <tbody>
            <tr><td>Fireblocks {c("SOL_TEST")}</td><td>{a(FB_CMP)}</td><td>SOL은 ATA 없음 — 지갑 주소 그대로</td><td>기준 주소</td></tr>
            <tr><td>Fireblocks {c("SOL_USDC_JKVK")}</td><td>{a(FB_CMP)}</td><td>{a("Hm5nirMbR8dyGWVHwbcvfETLXjgfEwBhcKTSTZh8crEh")}</td><td>벤더 주소는 SOL과 같음, ATA는 다름</td></tr>
            <tr><td>Fireblocks {c("SOL_TTOKEN_CHGU")}</td><td>{a(FB_CMP)}</td><td>{a("Bq3vZoRM63Nsd4aH1KGABeVMXkPXH7UNytAzh19waGzp")}</td><td>벤더 주소는 SOL과 같음, ATA는 USDC ATA와도 다름</td></tr>
            <tr><td>Dfns SolanaDevnet 지갑 — SOL</td><td>{a(DFNS)}</td><td>SOL은 ATA 없음</td><td>기준 주소</td></tr>
            <tr><td>Dfns 같은 지갑 — USDC</td><td>지갑 주소 하나(토큰별 주소 칸 없음)</td><td>{a(DFNS_ATA)}</td><td>ATA는 지갑 주소와 다름</td></tr>
            <tr><td>Dfns 같은 지갑 — 시험 토큰</td><td>지갑 주소 하나</td><td>{a("GgbBJCgMJm3RT12wX7FXkkkmWtM3iFUGuVCFqWEsgoeK")}</td><td>ATA는 USDC ATA와도 다름</td></tr>
          </tbody>
        </table>
      </div>
{ul([
    f"Fireblocks: 주소 비교용 vault에 만든 {c('SOL_TEST')}·{c('SOL_USDC_JKVK')}·{c('SOL_TTOKEN_CHGU')} wallet 생성 응답과 {c('addresses_paginated')}가 모두 같은 주소 {a(FB_CMP)}를 보였다({c('legacyAddress')}·{c('tag')} 빈 값).",
    "세 wallet 생성은 SOL 잔고 0인 vault에서 모두 성공했고, 만든 뒤 vault 자산은 셋 모두 0이었다.",
    f"기존 vault(USDC 20을 받아 둔 vault)에 {c('SOL_USDC_JKVK')} wallet을 만들 때도 응답 주소가 그 vault의 {c('SOL_TEST')} 주소 {a(FB_OLD)}와 같았다.",
    f"Dfns: SolanaDevnet 지갑 하나는 주소 하나이고, 받은 기록이 없을 때 {c('assets')}에는 토큰이 없었다.",
    f"체인: 두 mint 주소의 계정은 계정 owner가 SPL Token 프로그램이고, RPC가 {c('type')} {c('mint')}로 보였다.",
    f"계산한 ATA 넷은 서로 다르고 지갑 주소와도 달랐고, {c('getAccountInfo')}가 모두 {c('null')}(계정 없음)이었다. Fireblocks는 토큰 wallet을 만든 직후에도 ATA가 체인에 없었다.",
    "ATA 계산 확인: USDC mint의 최근 거래 5건에 나온 토큰 계정 10개 모두 ATA 계산(owner, 토큰 프로그램, mint)으로 구한 값과 같았다(이 조회의 응답은 저장하지 않았다).",
    "같은 계산으로 낸 다른 주소 셋의 USDC ATA(위 표의 Dfns USDC ATA 포함)는 아래 송금들에서 체인이 만든 주소와 같았다. 시험 토큰 ATA는 체인과 대조하지 않았다.",
])}
    </section>""")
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


# 2. 직접 시뮬레이션(벤더와 무관한 체인 동작)
S.append(f"""    <section id="simulation">
      <h2>직접 시뮬레이션 — ATA 없는 주소로 토큰 보내기</h2>
      <p class="meta">2026-12-09 07:58 UTC, devnet RPC <code>simulateTransaction</code>(<code>sigVerify</code> false, <code>replaceRecentBlockhash</code> true)</p>
      <div class="callout"><p>이 시뮬레이션은 우리가 직접 만든 거래(서명 없음, 보내지 않음)이고 Dfns가 만든 거래가 아니다.</p></div>
{ul([
    f"보내는 쪽: Dfns SolanaDevnet 지갑 {a(DFNS)}(USDC ATA {a(DFNS_ATA)}, 잔고 9000 — 아래 송금들 뒤 07:58 UTC 상태: 받은 10000에서 1000을 보낸 뒤).",
    f"받는 쪽: 새 ed25519 키 주소 {a(NEW_KEY)}(계정 없음). 그 USDC ATA {a('JMw349BRNPdqAxKkr46kVxTfmREVk8kL9e97NNeCYKK')}도 없음({c('getAccountInfo')} null).",
])}
      <div class="scroll">
        <table>
          <thead><tr><th>경우</th><th>거래에 넣은 instruction</th><th><code>err</code></th><th><code>unitsConsumed</code></th></tr></thead>
          <tbody>
            <tr><td>토큰 송금만</td><td>SPL Token {c("transferChecked")}(1000, decimals 6, 대상 = 받는 쪽 ATA)</td><td>{c('{"InstructionError": [0, "InvalidAccountData"]}')}</td><td>218</td></tr>
            <tr><td>ATA 만들기 + 토큰 송금</td><td>ATA 프로그램 {c("createIdempotent")}(payer = 보내는 쪽) → {c("transferChecked")}</td><td>{c("null")}</td><td>13623</td></tr>
            <tr><td>지갑 주소로 토큰 송금</td><td>{c("transferChecked")}(대상 = 받는 쪽 지갑 주소 자체 — 계정 없는 새 키 주소)</td><td>{c('{"InstructionError": [0, "InvalidAccountData"]}')}<br>로그는 '토큰 송금만'과 같은 네 줄</td><td>218</td></tr>
          </tbody>
        </table>
      </div>
{log("토큰 송금만 — 로그", LOG1, True)}
{log("ATA 만들기 + 토큰 송금 — 로그", LOG2)}
    </section>""")

# 3. 보내기 — Fireblocks
S.append(section(
    "fb-send", "보내기 — Fireblocks: ATA 없는 외부 주소로",
    "2026-12-09 07:45 UTC, 기존 vault(USDC 20) → Dfns SolanaDevnet 지갑 주소(USDC ATA 없음), USDC 0.01(<code>ONE_TIME_ADDRESS</code>)",
    ["시험 코드", "Fireblocks", "기존 vault", "Dfns 지갑 주소"],
    [
        ("msg", "시험 코드", "Fireblocks", "USDC 0.01 → Dfns 지갑 주소"),
        ("sig", "Fireblocks", [FB_SIG]),
        ("msg", "Fireblocks", "기존 vault", "거래 제출"),
        ("note", "기존 vault", "Dfns 지갑 주소", ["advanceNonce", "createIdempotent(rent 754475)", "transferChecked 10000", "compute budget 둘"]),
        ("msg", "기존 vault", "Dfns 지갑 주소", "USDC 0.01(ATA 새로 생김)"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED / CONFIRMED"),
    ],
    "Fireblocks: ATA 없는 외부 주소로 보내면 보내는 vault가 ATA를 만들고 rent를 냄",
    [
        f"상태(조회로 본 순서): {c('SUBMITTED')} → {c('PENDING_SIGNATURE')} → {c('COMPLETED')}/{c('CONFIRMED')}. Fireblocks {c('createdAt')} 07:45:08.251 UTC, 완료 응답의 {c('lastUpdated')} 07:45:14.486 UTC.",
        f"hash {a('GA4CR9W468RDdLuWANTYro8gfmbRfNwrbbEKHm4ga8N3Uw2SYJR9LQ75HgTxfWM2zGJ1om4NheG4bp3hRpLbeTA')}(slot 531112420).",
        f"최상위 instruction: {c('advanceNonce')}(durable nonce) → ATA 프로그램 {c('createIdempotent')}({c('source')}(= payer)·fee payer = 기존 vault 주소) → {c('transferChecked')} 10000 → compute budget 둘.",
        f"서명 둘: fee payer(기존 vault 주소)와 nonce authority {a(NONCE_AUTH)}. 이 페이지의 Fireblocks USDC 송금 셋(이 절·받기·자동으로 생긴 wallet에서 보내기) 모두 같은 nonce authority였다.",
        f"새 ATA {a(DFNS_ATA)}(받는 Dfns 지갑의 USDC ATA)에 rent 754475 lamports.",
        "체인 수수료 10122 lamports.",
        f"{c('networkFee')} 0.000764597 SOL({c('feeInfo.networkFee')} 같음) = 764597 lamports = 10122 + 754475.",
        f"{c('paidRent')} \"0.000754475\"(SOL).",
        f"받는 쪽에서 보인 것은 {ln('dfns-receive', '받기 — Dfns')}.",
    ],
))

# 4. 보내기 — Dfns
S.append(section(
    "dfns-send", "보내기 — Dfns: ATA 없는 주소로",
    f"2026-12-09 07:45 UTC, Dfns 지갑 → USDC ATA 없는 다른 Dfns SolanaDevnet 지갑 주소 {a(DFNS2)}(SOL 0), <code>POST /wallets/{{id}}/transfers</code> {{kind <code>Spl</code>, amount <code>1000</code>, mint USDC}}",
    ["시험 코드", "Dfns", "보내는 지갑", "받는 주소"],
    [
        ("msg", "시험 코드", "Dfns", "Spl 1000(createDestinationAccount 없음)"),
        ("fail", "Dfns", "시험 코드", "200 · status Failed · txHash 없음"),
        ("msg", "시험 코드", "Dfns", "같은 요청 + createDestinationAccount true"),
        ("sig", "Dfns", ["보내는 지갑 키: 거래"]),
        ("msg", "Dfns", "보내는 지갑", "거래 제출"),
        ("note", "보내는 지갑", "받는 주소", ["compute budget 둘", "createIdempotent(rent 754475)", "transferChecked 1000", "(durable nonce 없음)"]),
        ("msg", "보내는 지갑", "받는 주소", "USDC 0.001(ATA 새로 생김)"),
        ("back", "Dfns", "시험 코드", "Broadcasted → Confirmed"),
    ],
    "Dfns: createDestinationAccount 없이는 바로 Failed, true면 보내는 지갑이 ATA를 만들고 rent를 냄",
    [
        f"{c('createDestinationAccount')} 없이: {c('POST')} 200에 바로 {c('status')} {c('Failed')}, {c('txHash')} 없음.",
        f"{c('reason')} 원문 \"Transaction failed when it was simulated in order to estimate the compute unit consumption. The compute unit estimate provided is for a transaction that failed when simulated and may not be representative of the compute units this transaction would consume if successful. Inspect the `cause` property of this error to learn more\"(응답에 {c('cause')} 칸 없음).",
        "실패 뒤 보낸 지갑 SOL 50000000 lamports·USDC 10000 그대로(수수료 안 나감), 받는 ATA 없음 그대로.",
        f"{c('createDestinationAccount')} true: {c('Broadcasted')} → {c('Confirmed')}.",
        f"벤더 시각 {c('dateRequested')} 07:45:47.951 UTC · {c('dateBroadcasted')} 07:45:48.912 UTC · {c('dateConfirmed')} 07:45:49.000 UTC.",
        f"hash {a('4bAagx81mEixPyfGmKd9j9BwYnjYCUM88x4dZst7VfgaPFQwBNzfvPpsVHUjnZ95A2bxtCeVTKpgszddjzqc3kAk')}(slot 531112570).",
        f"최상위 instruction: compute budget 둘 → {c('createIdempotent')}({c('source')}(= payer)·fee payer = 보낸 Dfns 지갑) → {c('transferChecked')} 1000. durable nonce 없음, 서명 하나.",
        f"새 ATA {a('5RiRc3tU8k9N9QjCaxYycYomRDRn5iJG2hGLSPGknijg')}에 rent 754475 lamports를 보낸 지갑이 냈다.",
        f"Dfns {c('fee')} 6532(lamports, 체인 {c('meta.fee')}와 같음 — rent 미포함). 보낸 지갑 SOL 차감 761007 = 6532 + 754475.",
        f"받은 지갑 {c('assets')}에 USDC 1000이 나왔다.",
    ],
))

# 5. 받기 — Fireblocks
S.append(section(
    "fb-receive", "받기 — Fireblocks: 토큰 wallet 없는 vault",
    "2026-12-09 07:44 UTC, 기존 vault → SOL vault(SOL wallet만 만든 새 vault)의 SOL 주소로 USDC 0.01(<code>ONE_TIME_ADDRESS</code>)",
    ["시험 코드", "Fireblocks", "기존 vault", "SOL vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "SOL vault의 USDC wallet 조회"),
        ("fail", "Fireblocks", "시험 코드", "404 Not found(code 1006)"),
        ("msg", "시험 코드", "Fireblocks", "USDC 0.01 → SOL vault의 SOL 주소"),
        ("sig", "Fireblocks", [FB_SIG]),
        ("msg", "Fireblocks", "기존 vault", "거래 제출"),
        ("note", "기존 vault", "SOL vault", ["advanceNonce", "createIdempotent(rent 754475)", "transferChecked 10000", "compute budget 둘"]),
        ("msg", "기존 vault", "SOL vault", "USDC 0.01(ATA 새로 생김)"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED / CONFIRMED"),
        ("note", "Fireblocks", "SOL vault", ["SOL vault 쪽 거래 하나(source.type UNKNOWN)", "USDC wallet 생김(주소 = SOL 주소)"]),
    ],
    "Fireblocks: 토큰 wallet 없는 vault의 SOL 주소로 USDC를 보내면 보내는 쪽이 ATA를 만들고, 받는 vault에 USDC wallet이 생김",
    [
        f"보내기 전 SOL vault의 {c('SOL_USDC_JKVK')} 조회는 404 {c(NF404)}. SOL vault의 USDC ATA {a('GKj4jxk2Tb2mMczEFbQ9C4WVi9WrpisocVr9ebs2xKnx')}는 체인에 없었다.",
        f"상태(조회로 본 순서): {c('SUBMITTED')} → {c('PENDING_SIGNATURE')} → {c('COMPLETED')}/{c('CONFIRMED')}. Fireblocks {c('createdAt')} 07:44:09.758 UTC, 완료 응답의 {c('lastUpdated')} 07:44:18.396 UTC.",
        f"hash {a('5BwELVErRwQ3G2Rv6MfYsAQjnEWbx3xFmHdeXzQ16r97TWoasZwarQLVnbJgjVPaAQjR9daH7ErxcfsBQayZ5gF3')}(slot 531112184).",
        f"최상위 instruction: {c('advanceNonce')} → ATA 프로그램 {c('createIdempotent')}({c('source')}(= payer)·fee payer = 기존 vault 주소, {c('wallet')} = SOL vault의 SOL 주소) → {c('transferChecked')} 10000 → compute budget 둘. 서명 둘(fee payer · nonce authority).",
        "ATA는 기존 vault가 만들었고 rent 754475 lamports를 냈다. 체인 수수료 10122 lamports.",
        f"{c('networkFee')} 0.000764597 SOL = 764597 lamports = 10122 + 754475. 거래 응답(보낸 거래·SOL vault 쪽 거래 모두) {c('paidRent')} \"0.000754475\"(SOL).",
        f"SOL vault 쪽에는 별도 거래 하나(id가 보낸 거래와 다름, {c('source.type')} {c('UNKNOWN')}·name \"External\", {c('destination')} SOL vault)가 있었다. {c('createdAt')} 07:44:18.618 UTC, {c('lastUpdated')} 07:44:18.932 UTC, 07:44:20.111 UTC 조회 때 {c('COMPLETED')}.",
        f"SOL vault에 {c('SOL_USDC_JKVK')} wallet이 생겼다(07:44:20.633 UTC 조회에서 처음 봄). 잔고 0.01, 주소({c('addresses_paginated')}, type {c('Permanent')})는 SOL vault의 SOL 주소 {a(FB_SOL)}와 같았다.",
    ],
))

# 6. 받기 — Dfns
HIST = [("kind", "SplTransfer"), ("direction", "In"), ("status", "Confirmed"), ("from", "기존 vault 주소"),
        ("to", "지갑 주소(ATA 아님)"), ("mint", "USDC mint"), ("value", '"10000"'), ("fee", '"10122"'),
        ("index", '"3"'), ("blockNumber", "531112420"), ("metadata.asset", "{symbol USDC, decimals 6}")]
hist_rows = "\n".join(f"            <tr><td>{c(k)}</td><td>{v}</td></tr>" for k, v in HIST)
S.append(section(
    "dfns-receive", "받기 — Dfns: ATA 없던 지갑",
    f"2026-12-09 07:45 UTC, {ln('fb-send', '보내기 — Fireblocks')}의 송금을 받은 Dfns 지갑(앞서 07:40 UTC에 SOL 0.05를 받음). 웹훅 둘 모두 이벤트 <code>*</code> 구독",
    ["시험 코드", "Dfns", "기존 vault", "Dfns 지갑 주소"],
    [
        ("msg", "기존 vault", "Dfns 지갑 주소", "USDC 0.01(Fireblocks 보내기)"),
        ("msg", "시험 코드", "Dfns", "지갑 history"),
        ("back", "Dfns", "시험 코드", "SplTransfer · In · Confirmed"),
        ("msg", "시험 코드", "Dfns", "지갑 assets"),
        ("back", "Dfns", "시험 코드", "Spl USDC 10000 · verified false"),
        ("msg", "시험 코드", "Dfns", "웹훅마다 events(limit=20)"),
        ("back", "Dfns", "시험 코드", "한쪽: detected · 다른 쪽: 조회 때 없음"),
    ],
    "Dfns: 지갑 주소로 받은 USDC가 history·assets에 나오고, 웹훅 한쪽 목록에 이벤트가 있음",
    [
        f"""지갑 history(07:45:22 UTC 조회)에서 이 거래의 줄은 하나였다.
      <div class="scroll">
        <table>
          <thead><tr><th>칸</th><th>값</th></tr></thead>
          <tbody>
{hist_rows}
          </tbody>
        </table>
      </div>""",
        f"{c('assets')}에 {c(SPL_ASSET)}가 새로 나왔다(같은 지갑의 {c('testSOL')}도 verified false).",
        f"웹훅 한쪽의 events 응답에 {c('wallet.blockchainevent.detected')}(history 줄과 같은 본문, {c('date')} 07:45:16.939 UTC)와 {c('wallet.balance.updated')}({c('date')} 07:45:16.917 UTC)가 있었다. 둘 다 {c('status')} \"200\"·{c('deliveryFailed')} false.",
        f"다른 쪽 웹훅의 events 응답({c('limit=20')}, 요청 07:45:24.116 UTC 1회 — 이벤트 {c('date')} 약 7.2초 뒤)은 4건뿐이었고, 이 거래는 없었다.",
        f"그 4건은 모두 앞선 SOL 입금 두 이벤트({c('date')} 07:40:58 UTC)의 전달 시도({c('deliveryAttempt')} 1·2)였다: {c('status')} {c('ECONNABORTED')}, {c('error')} \"timeout of 20000ms exceeded\", {c('deliveryFailed')} true.",
    ],
))

# 7. 자동으로 생긴 wallet에서 보내기 — Fireblocks
S.append(section(
    "fb-from-auto", "자동으로 생긴 토큰 wallet에서 보내기 — Fireblocks",
    f"2026-12-09 07:44 UTC, {ln('fb-receive', '받기 — Fireblocks')}에서 USDC wallet이 생긴 SOL vault → 기존 vault, USDC 0.005(<code>VAULT_ACCOUNT</code>)",
    ["시험 코드", "Fireblocks", "SOL vault", "기존 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "SOL 0.01 → SOL vault(수수료용)"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", "Fireblocks", "SOL vault USDC 0.005 → 기존 vault"),
        ("sig", "Fireblocks", [FB_SIG]),
        ("msg", "Fireblocks", "SOL vault", "거래 제출"),
        ("note", "SOL vault", "기존 vault", ["advanceNonce", "transferChecked 5000", "compute budget 둘", "(create instruction 없음)"]),
        ("msg", "SOL vault", "기존 vault", "USDC 0.005"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED / CONFIRMED"),
    ],
    "Fireblocks: 자동으로 생긴 USDC wallet에서 보내기 성공, 받는 ATA가 이미 있어 create instruction 없음",
    [
        f"SOL vault로 SOL 0.01: {c('COMPLETED')}, {c('createdAt')} 07:44:33.891 UTC → {c('lastUpdated')} 07:44:40.489 UTC, hash {a('2r2XWYUUYrn7EVQDzSZ2KNm36WStLbje6b5gUY37koMtPnkr8ELaAd6AExh7gztdLpbVFMq2PkZk6PjYFVLqqJUY')}.",
        f"이 SOL 송금은 SOL vault 쪽 목록에 보낸 거래와 같은 id로 나왔다(별도 거래 없음, {c('source.type')} {c('VAULT_ACCOUNT')}).",
        f"USDC 0.005 송금 상태(조회로 본 순서): {c('SUBMITTED')} → {c('PENDING_SIGNATURE')} → {c('BROADCASTING')} → {c('COMPLETED')}/{c('CONFIRMED')}. {c('createdAt')} 07:44:44.006 UTC, 완료 응답의 {c('lastUpdated')} 07:44:50.114 UTC.",
        f"hash {a('4pnsgfweBdR4EABd9PLcwYVyBcJVEo4WzwP4FWsxim3N2QUWdBzTN3M9T1V9K7QiTAANnVVQEb3GcuCXZXmQbzKm')}.",
        f"fee payer는 SOL vault 주소(수수료 10023 lamports). 기존 vault의 ATA는 이미 있어 create instruction 없이 {c('advanceNonce')} → {c('transferChecked')} 5000 → compute budget 둘. 서명 둘(fee payer · nonce authority).",
        f"거래 응답에 {c('paidRent')} 칸이 없었다.",
        "끝 잔고: SOL vault SOL 0.009989977·USDC 0.005.",
    ],
))

# 8. 하지 못한 것
S.append(f"""    <section id="not-done">
      <h2>하지 못한 것</h2>
{ul([
    f"'USDC ATA는 있고 다른 SPL 토큰 ATA는 없는' 재현: 두 번째 토큰({c('SOL_TTOKEN_CHGU')}) 잔고가 없어 빼고, USDC만으로 'ATA 없음'을 봤다.",
    "계정이 있는(SOL을 가진) 지갑 주소를 대상으로 한 시뮬레이션은 하지 않았다. 지갑 주소 대상 시뮬레이션은 계정 없는 새 키 주소로만 했다.",
    f"rent 754475 lamports는 devnet {c('getMinimumBalanceForRentExemption(165)')} 응답 값(2026-12-09)이다. 메인넷 값은 조회하지 않았다.",
    "Solana 문서 Rent는 2026-10 기준 메인넷·devnet 바이트당 5,080 lamports(165바이트 1,488,440 lamports)로 적는다. 이 시험의 devnet 응답 값과 다르다.",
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
    <p class="meta">2026-12-09 07:30~07:46 UTC(시뮬레이션 07:58 UTC), Fireblocks 테스트넷 workspace(Solana devnet) · Dfns SaaS sandbox(SolanaDevnet) · 체인 읽기 devnet 공개 RPC</p>
    <p class="meta">이 workspace·org·시점의 1회 관찰이며 벤더 보장이 아니다. 시각은 UTC — 벤더 응답 칸의 시각(<code>createdAt</code>·<code>lastUpdated</code>·<code>date…</code>)과 우리가 조회한 때를 나눠 적었다.</p>
    <p class="meta">vault 이름: 기존 vault = USDC 20을 받아 둔 보내는 vault · 주소 비교용 vault = 토큰 wallet 셋을 만든 새 vault · SOL vault = SOL wallet만 만든 새 vault.</p>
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
    for name, body in re.findall(r"<b><dfn>(.*?)</dfn></b>(.*?)</div>", frag, re.S):
        text = " ".join(re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<p>(.*?)</p>", body, re.S))
        for word in name.split(" · "):  # "fee payer · payer"는 두 낱말이 같은 카드
            cards[word] = text
    if "mint" not in cards or "SPL" not in cards:
        sys.exit("용어 상자 카드 없음")
    return cards


TERMS = term_cards()


def term_tips(page):
    # 용어 상자 낱말에 툴팁 — 절마다 처음 나온 곳 하나. 태그 안·pre·svg·script·style·dfn·title·code·a·summary·
    # h1~h3·용어 상자(.analogy)는 건드리지 않는다. 긴 낱말 먼저(fee payer > payer).
    import re
    skip = re.compile(r"(<div class=\"analogy\">.*?\n    </div>\n|<(pre|svg|script|style|dfn|title|code|a|summary|h1|h2|h3)\b.*?</\2>|<[^>]+>)", re.S)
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
        if m.group(0).startswith("<section "):
            seen = set()  # 절이 바뀌면 다시 첫 번째부터
        pos = m.end()
    out.append(word_re.sub(wrap, page[pos:]))
    return "".join(out), count


# 툴팁이 보일 때 본문 칸·표 스크롤 상자 밖으로 나가면 안으로 민다(좁은 화면은 CSS가 아래 띠로 고정)
TIP_JS = """<script>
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

page, n = term_tips(add_nav(PAGE, "solana-ata.html", "explain-solana-ata.html"))
if page.count("</body>") != 1:
    sys.exit("자리 없음: </body>")
page = page.replace("</body>", TIP_JS + "\n</body>")
print("툴팁", sum(n.values()), "곳:", " · ".join(f"{w} {k}" for w, k in sorted(n.items(), key=lambda x: -x[1])))
open(sys.argv[1], "w").write(page)
