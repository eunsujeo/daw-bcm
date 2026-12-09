# solana-ata.html: 설명(explain-solana-ata.html) + 시험(Solana ATA 직접 시험, 2026-12-09).
# 값은 questions/solana-ata-direct-test-2026-12-09.md 그대로. 주소·hash는 앞뒤 5자, 전체는 title.
import os, sys
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/seqlib.py").read())


def a(s):
    return f'<code title="{s}">{s[:5]}…{s[-5:]}</code>'


def c(s):
    return f"<code>{esc(s)}</code>"


USDC_MINT = "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU"
TT_MINT = "FYEEA9iZJpad1ZCkigi9BvkCNcW4QNun23hEPrAfELDA"
TOKEN_PROG = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
FB_NEW1 = "7dWNZXKKLvGbqKaZ4FTcE96by6u6dtnDH8Q2ToSDXBmG"
FB_OLD = "5w5hvujbh3mTJd3MtpVDaxx72cbtNAivnZyJxuSS1hFg"
FB_NEW2 = "HbFQjLFsFHpaeZFnsRHqSiSPvCCD8wP32T42SbC14zat"
DFNS = "6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg"
DFNS2 = "BfBp6ZemBCa1hrpKmSwxHfHH4uYzqAMmfXX8tDGmTGYG"
NEW_KEY = "E1Zn8fKF1kCNAWE4bjAas2oaamTeS9yJVhNTFsTG2ro7"
NF404 = '{"message": "Not found", "code": 1006}'
SPL_ASSET = '{kind Spl, mint USDC, symbol USDC, decimals 6, verified false, balance "10000"}'

S = []
S.append(f"""    <section id="addresses">
      <h2>토큰별 주소 — 벤더가 보여 준 주소와 ATA</h2>
      <p class="meta">2026-12-09 07:34 UTC, Fireblocks 새 vault 하나 · Dfns SolanaDevnet 지갑 하나(잔고 0) · devnet RPC <code>getAccountInfo</code></p>
      <div class="scroll">
        <table>
          <thead><tr><th>자산</th><th>Fireblocks 자산 id</th><th>mint</th><th>토큰 프로그램</th><th>decimals</th></tr></thead>
          <tbody>
            <tr><td>USDC(Solana devnet)</td><td>{c("SOL_USDC_JKVK")}</td><td>{a(USDC_MINT)}</td><td>SPL Token {a(TOKEN_PROG)}</td><td>6</td></tr>
            <tr><td>시험 토큰(Solana Test Token)</td><td>{c("SOL_TTOKEN_CHGU")}</td><td>{a(TT_MINT)}</td><td>SPL Token {a(TOKEN_PROG)}</td><td>9</td></tr>
          </tbody>
        </table>
      </div>
      <div class="scroll">
        <table>
          <thead><tr><th>자산</th><th>벤더가 보여 준 주소</th><th>ATA 주소(계산, 체인에 아직 없음)</th><th>같은가</th></tr></thead>
          <tbody>
            <tr><td>Fireblocks {c("SOL_TEST")}</td><td>{a(FB_NEW1)}</td><td>SOL은 ATA 없음 — 지갑 주소 그대로</td><td>기준 주소</td></tr>
            <tr><td>Fireblocks {c("SOL_USDC_JKVK")}</td><td>{a(FB_NEW1)}</td><td>{a("Hm5nirMbR8dyGWVHwbcvfETLXjgfEwBhcKTSTZh8crEh")}</td><td>벤더 주소는 SOL과 같음, ATA는 다름</td></tr>
            <tr><td>Fireblocks {c("SOL_TTOKEN_CHGU")}</td><td>{a(FB_NEW1)}</td><td>{a("Bq3vZoRM63Nsd4aH1KGABeVMXkPXH7UNytAzh19waGzp")}</td><td>벤더 주소는 SOL과 같음, ATA는 USDC ATA와도 다름</td></tr>
            <tr><td>Dfns SolanaDevnet 지갑 — SOL</td><td>{a(DFNS)}</td><td>SOL은 ATA 없음</td><td>기준 주소</td></tr>
            <tr><td>Dfns 같은 지갑 — USDC</td><td>지갑 주소 하나(토큰별 주소 칸 없음)</td><td>{a("FVYYaHmWgqXEUtpRZmfJ4V8JjYkzNP2VUiveqrFeYFLm")}</td><td>ATA는 지갑 주소와 다름</td></tr>
            <tr><td>Dfns 같은 지갑 — 시험 토큰</td><td>지갑 주소 하나</td><td>{a("GgbBJCgMJm3RT12wX7FXkkkmWtM3iFUGuVCFqWEsgoeK")}</td><td>ATA는 USDC ATA와도 다름</td></tr>
          </tbody>
        </table>
      </div>
      <ul>
        <li>Fireblocks: 새 vault 하나에 만든 {c("SOL_TEST")}·{c("SOL_USDC_JKVK")}·{c("SOL_TTOKEN_CHGU")} wallet 생성 응답과 {c("addresses_paginated")}가 모두 같은 주소 {a(FB_NEW1)}를 보였다({c("legacyAddress")}·{c("tag")} 빈 값). 세 wallet 생성은 SOL 잔고 0인 vault에서 모두 성공했고, 만든 뒤 vault 자산은 셋 모두 0이었다.</li>
        <li>Fireblocks: 기존 vault에 {c("SOL_USDC_JKVK")} wallet을 만들 때도 응답 주소가 그 vault의 {c("SOL_TEST")} 주소 {a(FB_OLD)}와 같았다.</li>
        <li>Dfns: SolanaDevnet 지갑 하나는 주소 하나이고, 받은 기록이 없을 때 {c("assets")}에는 토큰이 없었다.</li>
        <li>체인: 두 mint 모두 owner가 SPL Token 프로그램인 {c("mint")} 계정이었다. 계산한 ATA 넷은 서로 다르고 지갑 주소와도 달랐고, {c("getAccountInfo")}가 모두 {c("null")}(계정 없음)이었다. Fireblocks는 토큰 wallet을 만든 직후에도 ATA가 체인에 없었다.</li>
        <li>ATA 계산 확인: USDC mint의 최근 거래 5건에 나온 토큰 계정 10개 모두 PDA([owner, 토큰 프로그램, mint], ATA 프로그램)로 계산한 값과 같았다. 같은 계산으로 낸 다른 주소 셋의 USDC ATA는 아래 송금들에서 체인이 만든 주소와 같았다(시험 토큰 ATA는 체인과 대조하지 않았다).</li>
      </ul>
    </section>""")

S.append(section(
    "fb-to-vault", "Fireblocks — 토큰 wallet 없는 vault로 받기",
    "2026-12-09 07:44 UTC, 기존 vault(USDC 20) → 새 vault(SOL wallet만)의 SOL 주소로 USDC 0.01(ONE_TIME_ADDRESS)",
    ["시험 코드", "Fireblocks", "기존 vault", "새 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "새 vault의 USDC wallet 조회"),
        ("fail", "Fireblocks", "시험 코드", "404 Not found(code 1006)"),
        ("msg", "시험 코드", "Fireblocks", "USDC 0.01 → 새 vault SOL 주소"),
        ("sig", "Fireblocks", ["기존 vault 키: 거래"]),
        ("msg", "Fireblocks", "기존 vault", "거래 제출"),
        ("note", "기존 vault", "새 vault", ["advanceNonce", "createIdempotent(rent 754475)", "transferChecked 10000", "compute budget 둘"]),
        ("msg", "기존 vault", "새 vault", "USDC 0.01(ATA 새로 생김)"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED / CONFIRMED"),
        ("note", "Fireblocks", "새 vault", ["새 vault 쪽 거래 하나(source.type UNKNOWN)", "USDC wallet 생김(주소 = SOL 주소)"]),
    ],
    "Fireblocks: 토큰 wallet 없는 vault의 SOL 주소로 USDC를 보내면 보내는 쪽이 ATA를 만들고, 받는 vault에 USDC wallet이 생김",
    [
        f"보내기 전 새 vault의 {c('SOL_USDC_JKVK')} 조회는 404 {c(NF404)}, 새 vault의 USDC ATA {a('GKj4jxk2Tb2mMczEFbQ9C4WVi9WrpisocVr9ebs2xKnx')}는 체인에 없었다.",
        f"송금 상태 {c('SUBMITTED')} → {c('PENDING_SIGNATURE')}(+3.2초) → {c('COMPLETED')}/{c('CONFIRMED')}(+5.9초), hash {a('5BwELVErRwQ3G2Rv6MfYsAQjnEWbx3xFmHdeXzQ16r97TWoasZwarQLVnbJgjVPaAQjR9daH7ErxcfsBQayZ5gF3')}(slot 531112184).",
        f"체인의 최상위 명령: {c('advanceNonce')}(durable nonce) → ATA 프로그램 {c('createIdempotent')}(source·fee payer = 기존 vault 주소, wallet = 새 vault의 SOL 주소) → {c('transferChecked')} 10000 → compute budget 둘.",
        f"ATA는 기존 vault가 만들었고 rent 754475 lamports(devnet {c('getMinimumBalanceForRentExemption(165)')}와 같음)를 냈다. 체인 수수료 10122 lamports, Fireblocks {c('networkFee')} 0.000764597 = 수수료 + rent, 거래 응답(보낸 거래·새 vault 쪽 거래 모두) {c('paidRent')} \"0.000754475\".",
        f"새 vault 쪽에는 별도 거래 하나(id가 보낸 거래와 다름, {c('source.type')} {c('UNKNOWN')}·name \"External\", {c('destination')} 새 vault)가 첫 조회(+12.6초) 때 이미 {c('COMPLETED')}였다.",
        f"새 vault에 {c('SOL_USDC_JKVK')} wallet이 생겼고(+13.2초 첫 확인) 잔고 0.01, 주소({c('addresses_paginated')}, type {c('Permanent')})는 새 vault의 SOL 주소 {a(FB_NEW2)}와 같았다.",
    ],
))

S.append(section(
    "fb-from-auto", "Fireblocks — 자동으로 생긴 토큰 wallet에서 보내기",
    "2026-12-09 07:44 UTC, 앞 절에서 USDC wallet이 생긴 새 vault → 기존 vault, USDC 0.005(VAULT_ACCOUNT)",
    ["시험 코드", "Fireblocks", "새 vault", "기존 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "SOL 0.01 → 새 vault(수수료용)"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", "Fireblocks", "새 vault USDC 0.005 → 기존 vault"),
        ("sig", "Fireblocks", ["새 vault 키: 거래"]),
        ("msg", "Fireblocks", "새 vault", "거래 제출"),
        ("note", "새 vault", "기존 vault", ["advanceNonce", "transferChecked 5000", "compute budget 둘", "(create 명령 없음)"]),
        ("msg", "새 vault", "기존 vault", "USDC 0.005"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED / CONFIRMED"),
    ],
    "Fireblocks: 자동으로 생긴 USDC wallet에서 보내기 성공, 받는 ATA가 이미 있어 create 명령 없음",
    [
        f"새 vault로 SOL 0.01: {c('COMPLETED')}(+8.5초), hash {a('2r2XWYUUYrn7EVQDzSZ2KNm36WStLbje6b5gUY37koMtPnkr8ELaAd6AExh7gztdLpbVFMq2PkZk6PjYFVLqqJUY')}. 새 vault 쪽 거래는 이 거래 하나였다({c('source.type')} {c('VAULT_ACCOUNT')}).",
        f"USDC 0.005 송금 상태 {c('SUBMITTED')} → {c('PENDING_SIGNATURE')} → {c('BROADCASTING')} → {c('COMPLETED')}/{c('CONFIRMED')}(+8.7초), hash {a('4pnsgfweBdR4EABd9PLcwYVyBcJVEo4WzwP4FWsxim3N2QUWdBzTN3M9T1V9K7QiTAANnVVQEb3GcuCXZXmQbzKm')}.",
        f"fee payer는 새 vault 주소(10023 lamports). 기존 vault의 ATA는 이미 있어 create 명령 없이 {c('advanceNonce')} → {c('transferChecked')} 5000 → compute budget 둘. 거래 응답에 {c('paidRent')} 칸이 없었다.",
        "끝 잔고: 새 vault SOL 0.009989977·USDC 0.005.",
    ],
))

S.append(section(
    "fb-to-external", "Fireblocks — ATA 없는 외부 주소로 보내기",
    "2026-12-09 07:45 UTC, 기존 vault → Dfns SolanaDevnet 지갑 주소(USDC ATA 없음), USDC 0.01(ONE_TIME_ADDRESS)",
    ["시험 코드", "Fireblocks", "기존 vault", "Dfns 지갑 주소"],
    [
        ("msg", "시험 코드", "Fireblocks", "USDC 0.01 → Dfns 지갑 주소"),
        ("sig", "Fireblocks", ["기존 vault 키: 거래"]),
        ("msg", "Fireblocks", "기존 vault", "거래 제출"),
        ("note", "기존 vault", "Dfns 지갑 주소", ["advanceNonce", "createIdempotent(rent 754475)", "transferChecked 10000", "compute budget 둘"]),
        ("msg", "기존 vault", "Dfns 지갑 주소", "USDC 0.01(ATA 새로 생김)"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED / CONFIRMED"),
    ],
    "Fireblocks: ATA 없는 외부 주소로 보내면 보내는 vault가 ATA를 만들고 rent를 냄",
    [
        f"{c('COMPLETED')}/{c('CONFIRMED')}(+6.1초), hash {a('GA4CR9W468RDdLuWANTYro8gfmbRfNwrbbEKHm4ga8N3Uw2SYJR9LQ75HgTxfWM2zGJ1om4NheG4bp3hRpLbeTA')}(slot 531112420).",
        f"앞의 vault로 받기와 같이 {c('advanceNonce')} → {c('createIdempotent')}(fee payer·rent = 기존 vault) → {c('transferChecked')} 10000 → compute budget 둘.",
        f"새 ATA {a('FVYYaHmWgqXEUtpRZmfJ4V8JjYkzNP2VUiveqrFeYFLm')}에 rent 754475 lamports, 체인 수수료 10122, {c('networkFee')} 0.000764597({c('feeInfo.networkFee')} 같음), {c('paidRent')} \"0.000754475\".",
    ],
))

S.append(section(
    "dfns-receive", "Dfns — ATA 없던 지갑으로 USDC 받기",
    "2026-12-09 07:45 UTC, 앞 절의 송금을 받은 Dfns 지갑(앞서 07:40 UTC에 SOL 0.05를 받음). 웹훅 둘 모두 이벤트 <code>*</code> 구독",
    ["시험 코드", "Dfns", "기존 vault", "Dfns 지갑 주소"],
    [
        ("msg", "기존 vault", "Dfns 지갑 주소", "USDC 0.01(앞 절의 송금)"),
        ("msg", "시험 코드", "Dfns", "지갑 history"),
        ("back", "Dfns", "시험 코드", "SplTransfer · In · Confirmed"),
        ("msg", "시험 코드", "Dfns", "지갑 assets"),
        ("back", "Dfns", "시험 코드", "Spl USDC 10000 · verified false"),
        ("msg", "시험 코드", "Dfns", "웹훅마다 events(limit=20)"),
        ("back", "Dfns", "시험 코드", "한쪽에만 blockchainevent.detected"),
    ],
    "Dfns: 지갑 주소로 받은 USDC가 history·assets·웹훅에 나옴",
    [
        f"지갑 history(+15.7초 조회)에서 이 거래의 줄은 하나: {c('kind')} {c('SplTransfer')}, {c('direction')} {c('In')}, {c('status')} {c('Confirmed')}, {c('from')} 기존 vault 주소, {c('to')} 지갑 주소(ATA 아님), {c('mint')} USDC, {c('value')} \"10000\", {c('fee')} \"10122\", {c('index')} \"3\", {c('blockNumber')} 531112420, {c('metadata.asset')} {{symbol {c('USDC')}, decimals 6}}.",
        f"웹훅 둘 가운데 하나에 {c('wallet.blockchainevent.detected')}(history 줄과 같은 본문, {c('date')} 07:45:16.939 UTC, {c('deliveryFailed')} false)가 있었다.",
        f"다른 하나의 events 응답({c('limit=20')}, 요청 07:45:24.116 UTC 1회 — 이벤트 {c('date')} 약 7.2초 뒤)은 4건뿐이었고, 모두 앞선 SOL 입금 이벤트의 전달 시도({c('status')} {c('ECONNABORTED')}, {c('deliveryFailed')} true)였으며 이 거래는 없었다.",
        f"{c('assets')}에 {c(SPL_ASSET)}가 새로 나왔다(같은 지갑의 {c('testSOL')}도 verified false).",
        "ATA는 보낸 쪽(기존 vault)이 만들었다(앞 절).",
    ],
))

S.append(section(
    "dfns-send", "Dfns — ATA 없는 주소로 보내기",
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
        f"{c('createDestinationAccount')} 없이: {c('POST')} 200에 바로 {c('status')} {c('Failed')}, {c('txHash')} 없음. {c('reason')} 원문 \"Transaction failed when it was simulated in order to estimate the compute unit consumption. The compute unit estimate provided is for a transaction that failed when simulated and may not be representative of the compute units this transaction would consume if successful. Inspect the `cause` property of this error to learn more\"(응답에 {c('cause')} 칸 없음).",
        "실패 뒤 보낸 지갑 SOL 50000000 lamports·USDC 10000 그대로(수수료 안 나감), 받는 ATA 없음 그대로.",
        f"{c('createDestinationAccount')} true: {c('Broadcasted')} → {c('Confirmed')}. 벤더 시각 {c('dateRequested')} 07:45:47.951 UTC·{c('dateBroadcasted')} 07:45:48.912 UTC·{c('dateConfirmed')} 07:45:49.000 UTC(조회로는 +3.9초에 확인). hash {a('4bAagx81mEixPyfGmKd9j9BwYnjYCUM88x4dZst7VfgaPFQwBNzfvPpsVHUjnZ95A2bxtCeVTKpgszddjzqc3kAk')}(slot 531112570).",
        f"명령: compute budget 둘 → {c('createIdempotent')}(source·fee payer = 보낸 Dfns 지갑) → {c('transferChecked')} 1000(durable nonce 없음).",
        f"새 ATA {a('5RiRc3tU8k9N9QjCaxYycYomRDRn5iJG2hGLSPGknijg')}에 rent 754475 lamports를 보낸 지갑이 냈다. Dfns {c('fee')} 6532(체인 {c('meta.fee')}와 같음 — rent 미포함), 보낸 지갑 SOL 차감 761007 = 6532 + 754475.",
        f"받은 지갑 {c('assets')}에 USDC 1000이 나왔다.",
    ],
))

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


S.append(f"""    <section id="simulation">
      <h2>직접 시뮬레이션 — ATA 없는 주소로 토큰 보내기</h2>
      <p class="meta">2026-12-09 07:58 UTC, devnet RPC <code>simulateTransaction</code>(<code>sigVerify</code> false, <code>replaceRecentBlockhash</code> true)</p>
      <div class="callout"><p>이 시뮬레이션은 우리가 직접 만든 거래(서명 없음, 보내지 않음)이고 Dfns가 만든 거래가 아니다.</p></div>
      <ul>
        <li>보내는 쪽: Dfns SolanaDevnet 지갑 {a(DFNS)}(USDC ATA {a("FVYYaHmWgqXEUtpRZmfJ4V8JjYkzNP2VUiveqrFeYFLm")}, 잔고 9000).</li>
        <li>받는 쪽: 새 ed25519 키 주소 {a(NEW_KEY)}(계정 없음). 그 USDC ATA {a("JMw349BRNPdqAxKkr46kVxTfmREVk8kL9e97NNeCYKK")}도 없음({c("getAccountInfo")} null).</li>
      </ul>
      <div class="scroll">
        <table>
          <thead><tr><th>경우</th><th>거래에 넣은 명령</th><th><code>err</code></th><th><code>unitsConsumed</code></th></tr></thead>
          <tbody>
            <tr><td>토큰 송금만</td><td>SPL Token {c("transferChecked")}(1000, decimals 6, 대상 = 받는 쪽 ATA)</td><td>{c('{"InstructionError": [0, "InvalidAccountData"]}')}</td><td>218</td></tr>
            <tr><td>ATA 만들기 + 토큰 송금</td><td>ATA 프로그램 {c("createIdempotent")}(payer = 보내는 쪽) → {c("transferChecked")}</td><td>{c("null")}</td><td>13623</td></tr>
            <tr><td>지갑 주소로 토큰 송금</td><td>{c("transferChecked")}(대상 = 받는 쪽 지갑 주소 자체)</td><td>{c('{"InstructionError": [0, "InvalidAccountData"]}')}</td><td>218</td></tr>
          </tbody>
        </table>
      </div>
{log("토큰 송금만 — 로그", LOG1, True)}
{log("ATA 만들기 + 토큰 송금 — 로그", LOG2)}
{log("지갑 주소로 토큰 송금 — 로그(토큰 송금만과 같은 네 줄)", LOG1)}
    </section>""")

S.append(f"""    <section id="not-done">
      <h2>하지 못한 것</h2>
      <ul>
        <li>'USDC ATA는 있고 다른 SPL 토큰 ATA는 없는' 재현: 두 번째 토큰({c("SOL_TTOKEN_CHGU")}) 잔고가 없어 빼고, USDC만으로 'ATA 없음'을 봤다.</li>
        <li>USDT: Fireblocks 지원 자산 목록에서 Solana devnet({c("nativeAsset")} {c("SOL_TEST")})에 딸린 자산은 {c("SOL_TEST")}·{c("SOL_USDC_JKVK")}·{c("SOL_TTOKEN_CHGU")} 셋뿐이었고, USDT Solana는 메인넷 {c("SOL_USDT_EWAY")}({c("nativeAsset")} {c("SOL")})만 있었다.</li>
        <li>처음(07:30 UTC) 잔고 조회 때 Fireblocks vault 모두 {c("SOL_USDC_JKVK")}·{c("SOL_TTOKEN_CHGU")} 0, Dfns SolanaDevnet 지갑 103개 모두 {c("Native")} {c("testSOL")} 하나·잔고 0이어서 송금 시험을 멈췄고, devnet USDC를 받은 뒤 위 송금들을 했다.</li>
        <li>rent 754475 lamports는 devnet {c("getMinimumBalanceForRentExemption(165)")} 응답 값이다. 메인넷 값은 조회하지 않았다.</li>
      </ul>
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
    <p class="meta">이 workspace·org·시점의 1회 관찰이며 벤더 보장이 아니다. "+n초"는 요청 뒤 경과 시간이다.</p>
  </header>
  <main>
{chr(10).join(S)}
  </main>
</div>
</body>
</html>
"""


def mint_card_text():
    # 툴팁 문구 = 용어 상자 mint 카드(explain-solana-ata.html)의 굵은 줄 + 설명 그대로. 원본은 카드 하나.
    import re
    frag = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "explain-solana-ata.html")).read()
    card = re.search(r'<span class="term"><dfn>mint</dfn></span>\s*<b>(.*?)</b>(.*?)</div>', frag, re.S)
    if not card:
        sys.exit("용어 상자 mint 카드 없음")
    paras = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<p>(.*?)</p>", card.group(2), re.S)]
    return " ".join([card.group(1).strip() + "."] + paras)


TIP = mint_card_text()


def mint_tips(page):
    # 본문 낱말 mint에 툴팁. 태그 안·pre·svg·script·style·dfn·용어 상자(.analogy)는 건드리지 않는다.
    import re
    skip = re.compile(r"(<div class=\"analogy\">.*?\n    </div>\n|<(pre|svg|script|style|dfn|title)\b.*?</\2>|<[^>]+>)", re.S)
    out, n, pos = [], 0, 0
    for m in skip.finditer(page):
        text = page[pos:m.start()]
        text, k = re.subn(r"(?<![A-Za-z0-9_])mint(?![A-Za-z0-9_])", f'<span class="tip" tabindex="0">mint<span class="tip-text" role="tooltip">{TIP}</span></span>', text)
        out += [text, m.group(0)]
        n += k
        pos = m.end()
    out.append(page[pos:])
    return "".join(out), n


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

page, n = mint_tips(add_nav(PAGE, "solana-ata.html", "explain-solana-ata.html"))
if page.count("</body>") != 1:
    sys.exit("자리 없음: </body>")
page = page.replace("</body>", TIP_JS + "\n</body>")
print(f"mint 툴팁 {n}곳")
open(sys.argv[1], "w").write(page)
