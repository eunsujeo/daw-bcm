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
            <tr><th>ATA 없던 쪽이 받은 뒤</th><td>받는 vault에 별도 거래({c("source.type")} {c("UNKNOWN")}) + USDC wallet이 생김(주소 = SOL 주소) — {ln("fb-send", "보내기")}</td><td>history {c("SplTransfer")} {c("In")}({c("to")} = 지갑 주소) + {c("assets")}에 {c("Spl")} + 웹훅 한쪽 목록에 {c("wallet.blockchainevent.detected")}(다른 쪽은 7.2초 뒤 조회 때 없음) — {ln("dfns-receive", "받기")}</td></tr>
            <tr><th>자동으로 생긴 wallet에서 보내기</th><td>성공(create instruction 없음, {c("paidRent")} 칸 없음) — {ln("fb-from-auto", "보내기")}</td><td>토큰별 wallet 없음(지갑 하나) — 받은 USDC를 같은 지갑에서 그대로 보냄 — {ln("dfns-send", "보내기")}</td></tr>
            <tr><th>SOL 0 지갑의 토큰 송금 대납</th><td>Solana Gasless(relay = 기존 vault, 기본 켬)면 relay가 fee payer, ATA rent도 relay — {c("useGasless")} false면 400(code 1402) — {ln("fee-sponsor", "수수료 대납")}</td><td>fee sponsor 지정 시 대납 지갑이 fee payer, ATA rent도 대납 지갑 — sponsor 없으면 {c("Failed")} — {ln("fee-sponsor", "수수료 대납")}</td></tr>
            <tr><th>체인 동작(벤더와 무관)</th><td colspan="2">받는 ATA가 없으면 {c("transferChecked")}만 담은 거래는 {c("InvalidAccountData")}, 앞에 {c("createIdempotent")}를 넣으면 성공 — {ln("simulation", "직접 시뮬레이션")}</td></tr>
          </tbody>
        </table>
      </div>
    </section>""")

# 1. 지갑 주소와 ATA — Fireblocks 만들기 · Dfns 기존 지갑 조회
def seqsec(sid, title, meta, diagrams, body):
    figs = "\n".join(seq(actors, steps, label) for actors, steps, label in diagrams)
    return f"""    <section id="{sid}">
      <h2>{esc(title)}</h2>
      <p class="meta">{meta}</p>
{figs}
{body}
    </section>"""


S.append(seqsec(
    "addresses", "지갑 주소와 ATA — Fireblocks 만들기 · Dfns 기존 지갑 조회",
    "2026-12-09 07:34 UTC, Fireblocks 주소 비교용 vault(새로 만듦) · Dfns SolanaDevnet 지갑 하나(기존 지갑, 잔고 0) · devnet RPC <code>getAccountInfo</code>",
    [
        (["앱", "Fireblocks", "Solana 체인"], [
            ("msg", "앱", "Fireblocks", "POST /v1/vault/accounts(새 vault)"),
            ("back", "Fireblocks", "앱", "vault id"),
            ("msg", "앱", "Fireblocks", "POST …/{assetId}(wallet 만들기)"),
            ("back", "Fireblocks", "앱", "wallet 주소"),
            ("msg", "앱", "Fireblocks", "GET …/{assetId}/addresses_paginated"),
            ("back", "Fireblocks", "앱", "같은 주소 · legacyAddress·tag 빈 값"),
            ("note", "앱", "Fireblocks", ["위 두 호출을 자산마다 × 3", "SOL_TEST · SOL_USDC_JKVK", "· SOL_TTOKEN_CHGU", "— 주소 셋 모두 같음"]),
            ("msg", "앱", "Solana 체인", "getAccountInfo(USDC·시험 토큰 ATA)"),
            ("back", "Solana 체인", "앱", "null — ATA 둘 모두 계정 없음"),
        ], "Fireblocks 지갑 만들기: vault와 토큰 wallet 셋, 주소는 모두 같고 체인에는 ATA 없음"),
        (["앱", "Dfns", "Solana 체인"], [
            ("msg", "앱", "Dfns", "GET /wallets/{id}(기존 SolanaDevnet 지갑)"),
            ("back", "Dfns", "앱", "주소 하나"),
            ("msg", "앱", "Dfns", "GET /wallets/{id}/assets"),
            ("back", "Dfns", "앱", "Native testSOL 하나 · 토큰 없음"),
            ("msg", "앱", "Solana 체인", "getAccountInfo(USDC·시험 토큰 ATA)"),
            ("back", "Solana 체인", "앱", "null — 계정 없음"),
        ], "Dfns 지갑: 주소 하나, 받기 전 assets에 토큰 없음, 체인에 ATA 없음"),
    ],
    f"""      <div class="scroll">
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
    "Fireblocks wallet 셋 생성은 SOL 잔고 0인 vault에서 모두 성공했고, 만든 뒤 vault 자산은 셋 모두 0이었다.",
    f"기존 vault(USDC 20을 받아 둔 vault)에 {c('SOL_USDC_JKVK')} wallet을 만들 때도 응답 주소가 그 vault의 {c('SOL_TEST')} 주소 {a(FB_OLD)}와 같았다.",
    f"두 mint 주소의 계정은 계정 owner가 SPL Token 프로그램이고, RPC가 {c('type')} {c('mint')}로 보였다. 계산한 ATA 넷은 서로 다르고 지갑 주소와도 달랐다.",
    "ATA 계산 확인: USDC mint의 최근 거래 5건에 나온 토큰 계정 10개 모두 ATA 계산(owner, 토큰 프로그램, mint)으로 구한 값과 같았다(이 조회의 응답은 저장하지 않았다).",
    "같은 계산으로 낸 다른 주소 셋의 USDC ATA(위 표의 Dfns USDC ATA 포함)는 아래 송금들에서 체인이 만든 주소와 같았다. 시험 토큰 ATA는 체인과 대조하지 않았다.",
])}""",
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

# 3. 보내기 — Fireblocks(받는 ATA 없음: 외부 주소·토큰 wallet 없는 vault)
S.append(seqsec(
    "fb-send", "보내기 — Fireblocks: ATA 없는 주소로",
    "2026-12-09 07:44~07:45 UTC, 기존 vault(USDC 20) → USDC 0.01씩 두 번(<code>ONE_TIME_ADDRESS</code>): SOL vault(SOL wallet만 만든 새 vault)의 SOL 주소, Dfns SolanaDevnet 지갑 주소",
    [
        (["앱", "Fireblocks", "Solana 체인", "받는 쪽"], [
            ("msg", "앱", "Fireblocks", "POST /v1/transactions(USDC 0.01)"),
            ("back", "Fireblocks", "앱", "SUBMITTED"),
            ("back", "Fireblocks", "앱", "(조회) PENDING_SIGNATURE · txHash 빈 값"),
            ("sig", "Fireblocks", [FB_SIG]),
            ("msg", "Fireblocks", "Solana 체인", "거래 하나 제출"),
            ("note", "Solana 체인", "받는 쪽", ["최상위 instruction:", "advanceNonce", "createIdempotent", "  (payer = 기존 vault,", "   wallet = 받는 주소)", "transferChecked 10000", "compute budget 둘"]),
            ("msg", "Solana 체인", "받는 쪽", "ATA 생김(rent 754475) · USDC 0.01"),
            ("back", "Fireblocks", "앱", "(조회) COMPLETED/CONFIRMED"),
            ("note", "Fireblocks", "받는 쪽", ["SOL vault로 보낸 송금에서:", "그 vault에 별도 거래(source.type UNKNOWN)", "+ USDC wallet이 생김(주소 = SOL 주소)"]),
        ], "Fireblocks: ATA 없는 주소로 보내면 한 거래에서 보내는 vault가 ATA를 만들고 rent를 냄"),
    ],
    f"""      <div class="scroll">
        <table>
          <thead><tr><th></th><th>SOL vault로</th><th>Dfns 지갑 주소로</th></tr></thead>
          <tbody>
            <tr><th>보내기 전</th><td>SOL vault의 {c("SOL_USDC_JKVK")} 조회 404 {c(NF404)}, USDC ATA {a("GKj4jxk2Tb2mMczEFbQ9C4WVi9WrpisocVr9ebs2xKnx")} 없음</td><td>받는 USDC ATA {a(DFNS_ATA)} 없음</td></tr>
            <tr><th>{c("createdAt")} → 완료 응답 {c("lastUpdated")}</th><td>07:44:09.758 → 07:44:18.396 UTC</td><td>07:45:08.251 → 07:45:14.486 UTC</td></tr>
            <tr><th>hash · slot</th><td>{a("5BwELVErRwQ3G2Rv6MfYsAQjnEWbx3xFmHdeXzQ16r97TWoasZwarQLVnbJgjVPaAQjR9daH7ErxcfsBQayZ5gF3")} · 531112184</td><td>{a("GA4CR9W468RDdLuWANTYro8gfmbRfNwrbbEKHm4ga8N3Uw2SYJR9LQ75HgTxfWM2zGJ1om4NheG4bp3hRpLbeTA")} · 531112420</td></tr>
            <tr><th>체인 수수료 · rent</th><td colspan="2">10122 lamports · 754475 lamports(둘 다 기존 vault가 냄)</td></tr>
            <tr><th>{c("networkFee")}</th><td colspan="2">0.000764597 SOL = 764597 lamports = 10122 + 754475({c("feeInfo.networkFee")} 같음)</td></tr>
            <tr><th>{c("paidRent")}</th><td colspan="2">"0.000754475"(SOL) — 보낸 거래와, SOL vault 쪽 거래에도</td></tr>
          </tbody>
        </table>
      </div>
{ul([
    f"서명 둘: fee payer(기존 vault 주소)와 nonce authority {a(NONCE_AUTH)}. 이 페이지의 Fireblocks USDC 송금 셋 모두 같은 nonce authority였다.",
    f"SOL vault 쪽 별도 거래: id가 보낸 거래와 다름, {c('source.type')} {c('UNKNOWN')}·name &quot;External&quot;, {c('destination.type')} {c('VAULT_ACCOUNT')}(SOL vault — 보낸 거래의 {c('destination.type')}은 {c('ONE_TIME_ADDRESS')}), {c('createdAt')} 07:44:18.618 UTC, {c('lastUpdated')} 07:44:18.932 UTC, 07:44:20.111 UTC 조회 때 {c('COMPLETED')}.",
    f"SOL vault에 생긴 {c('SOL_USDC_JKVK')} wallet(07:44:20.633 UTC 조회에서 처음 봄): 잔고 0.01, 주소({c('addresses_paginated')}, type {c('Permanent')}) = SOL vault의 SOL 주소 {a(FB_SOL)}.",
    f"Dfns 쪽에서 보인 것은 {ln('dfns-receive', '받기 — Dfns')}.",
])}""",
))

# 4. 자동으로 생긴 wallet에서 보내기 — Fireblocks
S.append(seqsec(
    "fb-from-auto", "자동으로 생긴 토큰 wallet에서 보내기 — Fireblocks",
    f"2026-12-09 07:44 UTC, {ln('fb-send', '보내기 — Fireblocks')}에서 USDC wallet이 생긴 SOL vault → 기존 vault(ATA 있음), USDC 0.005(<code>VAULT_ACCOUNT</code>)",
    [
        (["앱", "Fireblocks", "Solana 체인", "받는 쪽"], [
            ("msg", "앱", "Fireblocks", "SOL 0.01 → SOL vault(수수료용)"),
            ("back", "Fireblocks", "앱", "(조회) COMPLETED"),
            ("msg", "앱", "Fireblocks", "POST /v1/transactions(SOL vault USDC 0.005)"),
            ("back", "Fireblocks", "앱", "SUBMITTED"),
            ("back", "Fireblocks", "앱", "(조회) PENDING_SIGNATURE · txHash 빈 값"),
            ("sig", "Fireblocks", [FB_SIG]),
            ("msg", "Fireblocks", "Solana 체인", "거래 하나 제출"),
            ("back", "Fireblocks", "앱", "(조회) BROADCASTING · txHash 있음"),
            ("note", "Solana 체인", "받는 쪽", ["최상위 instruction:", "advanceNonce", "transferChecked 5000", "compute budget 둘", "(create instruction 없음)"]),
            ("msg", "Solana 체인", "받는 쪽", "USDC 0.005"),
            ("back", "Fireblocks", "앱", "(조회) COMPLETED/CONFIRMED"),
        ], "Fireblocks: 자동으로 생긴 USDC wallet에서 보내기 성공, 받는 ATA가 이미 있어 create instruction 없음"),
    ],
    ul([
        f"SOL 0.01: {c('createdAt')} 07:44:33.891 → {c('lastUpdated')} 07:44:40.489 UTC, hash {a('2r2XWYUUYrn7EVQDzSZ2KNm36WStLbje6b5gUY37koMtPnkr8ELaAd6AExh7gztdLpbVFMq2PkZk6PjYFVLqqJUY')}. SOL vault 쪽 목록에 보낸 거래와 같은 id로 나왔다(별도 거래 없음, {c('source.type')} {c('VAULT_ACCOUNT')}).",
        f"USDC 0.005: {c('createdAt')} 07:44:44.006 → 완료 응답 {c('lastUpdated')} 07:44:50.114 UTC, {c('COMPLETED')}/{c('CONFIRMED')}, hash {a('4pnsgfweBdR4EABd9PLcwYVyBcJVEo4WzwP4FWsxim3N2QUWdBzTN3M9T1V9K7QiTAANnVVQEb3GcuCXZXmQbzKm')}.",
        f"fee payer는 SOL vault 주소(수수료 10023 lamports), 서명 둘(fee payer · nonce authority). 거래 응답에 {c('paidRent')} 칸이 없었다.",
        "끝 잔고: SOL vault SOL 0.009989977·USDC 0.005.",
    ]),
))

# 5. 받기 — Dfns
HIST = [("kind", "SplTransfer"), ("direction", "In"), ("status", "Confirmed"), ("from", "기존 vault 주소"),
        ("to", "지갑 주소(ATA 아님)"), ("mint", "USDC mint"), ("value", '"10000"'), ("fee", '"10122"'),
        ("index", '"3"'), ("blockNumber", "531112420"), ("metadata.asset", "{symbol USDC, decimals 6}")]
hist_rows = "\n".join(f"            <tr><td>{c(k)}</td><td>{v}</td></tr>" for k, v in HIST)
S.append(seqsec(
    "dfns-receive", "받기 — Dfns: ATA 없던 지갑",
    f"2026-12-09 07:45 UTC, {ln('fb-send', '보내기 — Fireblocks')}의 송금을 받은 Dfns 지갑(앞서 07:40 UTC에 SOL 0.05를 받음). 웹훅 둘 모두 이벤트 <code>*</code> 구독",
    [
        (["앱", "Dfns", "Solana 체인"], [
            ("note", "Dfns", "Solana 체인", ["Fireblocks가 보낸 USDC 0.01 도착", "(ATA는 보낸 쪽이 만듦)"]),
            ("msg", "앱", "Dfns", "GET /wallets/{id}/history"),
            ("back", "Dfns", "앱", "SplTransfer · In · Confirmed"),
            ("msg", "앱", "Dfns", "GET /wallets/{id}/assets"),
            ("back", "Dfns", "앱", "Spl USDC 10000 · verified false"),
            ("msg", "앱", "Dfns", "웹훅마다 GET …/events(limit=20)"),
            ("back", "Dfns", "앱", "한쪽: detected · 다른 쪽: 조회 때 없음"),
        ], "Dfns: 지갑 주소로 받은 USDC가 history·assets에 나오고, 웹훅 한쪽 목록에 이벤트가 있음"),
    ],
    f"""      <div class="scroll">
        <table>
          <thead><tr><th>history 칸(07:45:22 UTC 조회, 이 거래의 줄 하나)</th><th>값</th></tr></thead>
          <tbody>
{hist_rows}
          </tbody>
        </table>
      </div>
{ul([
    f"{c('assets')}에 {c(SPL_ASSET)}가 새로 나왔다(같은 지갑의 {c('testSOL')}도 verified false).",
    f"웹훅 한쪽: {c('wallet.blockchainevent.detected')}(history 줄과 같은 본문, {c('date')} 07:45:16.939 UTC)와 {c('wallet.balance.updated')}({c('date')} 07:45:16.917 UTC), 둘 다 {c('status')} &quot;200&quot;·{c('deliveryFailed')} false.",
    f"다른 쪽: events 응답({c('limit=20')}, 요청 07:45:24.116 UTC 1회 — 이벤트 {c('date')} 약 7.2초 뒤)은 4건뿐이었고 이 거래는 없었다.",
    f"그 4건은 모두 앞선 SOL 입금 두 이벤트({c('date')} 07:40:58 UTC)의 전달 시도({c('deliveryAttempt')} 1·2): {c('status')} {c('ECONNABORTED')}, {c('error')} &quot;timeout of 20000ms exceeded&quot;, {c('deliveryFailed')} true.",
])}""",
))

# 6. 보내기 — Dfns
S.append(seqsec(
    "dfns-send", "보내기 — Dfns: ATA 없는 주소로",
    f"2026-12-09 07:45 UTC, Dfns 지갑 → USDC ATA 없는 다른 Dfns SolanaDevnet 지갑 주소 {a(DFNS2)}(SOL 0), <code>POST /wallets/{{id}}/transfers</code> {{kind <code>Spl</code>, amount <code>1000</code>, mint USDC}}",
    [
        (["앱", "Dfns", "Solana 체인", "받는 쪽"], [
            ("msg", "앱", "Dfns", "Spl 1000(createDestinationAccount 없음)"),
            ("fail", "Dfns", "앱", "200 · Failed(시뮬레이션 실패) · txHash 없음"),
            ("msg", "앱", "Dfns", "같은 요청 + createDestinationAccount true"),
            ("sig", "Dfns", ["보내는 지갑 키: 거래"]),
            ("msg", "Dfns", "Solana 체인", "거래 하나 제출"),
            ("note", "Solana 체인", "받는 쪽", ["최상위 instruction:", "compute budget 둘", "createIdempotent", "  (payer = 보낸 지갑,", "   wallet = 받는 주소)", "transferChecked 1000", "(durable nonce 없음)"]),
            ("msg", "Solana 체인", "받는 쪽", "ATA 생김(rent 754475) · USDC 0.001"),
            ("back", "Dfns", "앱", "200 · Broadcasted · txHash 있음"),
            ("back", "Dfns", "앱", "(조회) Confirmed"),
        ], "Dfns: createDestinationAccount 없이는 txHash 없이 바로 Failed, true면 한 거래에서 보내는 지갑이 ATA를 만들고 rent를 냄"),
    ],
    ul([
        f"실패 {c('reason')} 원문: \"Transaction failed when it was simulated in order to estimate the compute unit consumption. The compute unit estimate provided is for a transaction that failed when simulated and may not be representative of the compute units this transaction would consume if successful. Inspect the `cause` property of this error to learn more\"(응답에 {c('cause')} 칸 없음).",
        "실패 뒤 보낸 지갑 SOL 50000000 lamports·USDC 10000 그대로(수수료 안 나감), 받는 ATA 없음 그대로.",
        f"성공 쪽 벤더 시각: {c('dateRequested')} 07:45:47.951 · {c('dateBroadcasted')} 07:45:48.912 · {c('dateConfirmed')} 07:45:49.000 UTC.",
        f"hash {a('4bAagx81mEixPyfGmKd9j9BwYnjYCUM88x4dZst7VfgaPFQwBNzfvPpsVHUjnZ95A2bxtCeVTKpgszddjzqc3kAk')}(slot 531112570), 서명 하나, 새 ATA {a('5RiRc3tU8k9N9QjCaxYycYomRDRn5iJG2hGLSPGknijg')}.",
        f"Dfns {c('fee')} 6532(lamports, 체인 {c('meta.fee')}와 같음 — rent 미포함). 보낸 지갑 SOL 차감 761007 = 6532 + 754475.",
        f"받은 지갑 {c('assets')}에 USDC 1000이 나왔다.",
    ]),
))

# 6-1. 수수료 대납 — Dfns Fee Sponsor · Fireblocks Solana Gasless
FB_GL_C = "HbDahBfEz4UpUERt65crG63qtoZnyrH9fuAwzk4ayWnK"
S.append(seqsec(
    "fee-sponsor", "수수료 대납 — Dfns Fee Sponsor · Fireblocks Solana Gasless",
    f"2026-12-10 00:59~01:08 UTC. Dfns: 대납 지갑 = {ln('dfns-send', '보내기 — Dfns')}의 보낸 지갑 {a(DFNS)}(SOL 49238993 lamports), 보내는 지갑 = 그 절에서 받은 지갑 {a(DFNS2)}(SOL 0, USDC 1000 — 최소 단위). Fireblocks: workspace 설정 Solana gasless 켬·relay = 기존 vault·Usage <q>On by default</q>(콘솔에서 설정), 보내는 vault = 새로 만든 vault {a(FB_GL_C)}(SOL 0, USDC 0.003을 기존 vault에서 받음)",
    [
        (["앱", "Dfns", "Solana 체인", "받는 쪽"], [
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
        ], "Dfns Fee Sponsor: SOL 0 지갑의 USDC를 ATA 없는 주소로 보낸 송금에서 대납 지갑이 fee payer가 되고 ATA rent도 냄, sponsor 없는 송금은 txHash 없이 바로 Failed"),
        (["앱", "Fireblocks", "Solana 체인", "받는 쪽"], [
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
        ], "Fireblocks Solana Gasless: SOL 0 vault의 USDC를 ATA 없는 주소로 보낸 송금에서 relay vault가 fee payer가 되고 ATA rent도 냄, useGasless false면 400"),
    ],
    f"""      <h3>Dfns Fee Sponsor</h3>
      <div class="scroll">
        <table>
          <thead><tr><th></th><th>ATA 있는 주소로 USDC 0.0005(amount 500)</th><th>ATA 없는 주소로 USDC 0.0001(amount 100, <code>createDestinationAccount</code> true)</th><th>ATA 있는 주소로 USDC 0.0001(amount 100), <code>feeSponsorId</code> 없이</th></tr></thead>
          <tbody>
            <tr><th>결과</th><td>{c("Broadcasted")} → (조회) {c("Confirmed")}</td><td>{c("Broadcasted")} → (조회) {c("Confirmed")}</td><td>바로 {c("Failed")}, {c("txHash")} 없음(<code>reason</code>은 <a href="#dfns-send">보내기 — Dfns</a>의 실패 원문과 같음)</td></tr>
            <tr><th>hash · slot</th><td>{a("64bXUCzXDjg7EUXtANdDWdKXRyHoaArzLwT4K2PzYYevR2MVZLQH1JDuv1NuZV2ZvxnbHfGGpy9jVdYqDnNH3MGW")} · 531370841</td><td>{a("547wMVGhgJqG51FEyNgMsqfKeLWabkjVZWWpdQ4twJKf8d58TSqbZBtdcEaLoqys5CyvcwSdg9UFpG6SRGryQD9L")} · 531370900</td><td>없음</td></tr>
            <tr><th>서명 · fee payer</th><td colspan="2">서명 둘 — 첫째(fee payer) = 대납 지갑, 둘째 = 보내는 지갑</td><td>없음</td></tr>
            <tr><th>최상위 instruction</th><td>compute budget 둘 → {c("transferChecked")} 500</td><td>compute budget 둘 → {c("createIdempotent")}({c("source")} = 대납 지갑) → {c("transferChecked")} 100</td><td>없음</td></tr>
            <tr><th>{c("meta.fee")} · Dfns {c("fee")}</th><td>10045 · "10045"</td><td>11532 · "11532"</td><td>없음</td></tr>
            <tr><th>대납 지갑 SOL</th><td>−10045 lamports</td><td>−766007 lamports = 11532 + rent 754475</td><td>그대로</td></tr>
            <tr><th>보내는 지갑(USDC 최소 단위)</th><td>SOL 0 그대로 · USDC 1000 → 500</td><td>SOL 0 그대로 · USDC 500 → 400</td><td>SOL 0 · USDC 400 그대로</td></tr>
            <tr><th>벤더 시각</th><td>{c("dateRequested")} 01:00:04.806 · {c("dateBroadcasted")} 01:00:06.599 · {c("dateConfirmed")} 01:00:06.000 UTC</td><td>{c("dateRequested")} 01:00:19.110 · {c("dateBroadcasted")} 01:00:20.879 · {c("dateConfirmed")} 01:00:20.000 UTC</td><td>{c("dateRequested")} 01:00:33.903 UTC</td></tr>
          </tbody>
        </table>
      </div>
{ul([
    f"ATA 없는 주소로 보낸 거래의 안쪽 instruction은 차례로 Token {c('getAccountDataSize')}({c('extensionTypes')} immutableOwner) → System {c('createAccount')}({c('source')} 대납 지갑, {c('lamports')} 754475, {c('space')} 165, {c('owner')} Token 프로그램) → {c('initializeImmutableOwner')} → {c('initializeAccount3')}({c('owner')} = 받는 주소).",
    f"{c('GET /fee-sponsors/{id}/fees')} 항목 둘: {c('fee')} &quot;11532&quot;·&quot;10045&quot;, {c('sponsoreeId')} = 보내는 지갑. rent 754475는 항목에 없었다.",
    f"Dfns 응답의 {c('dateConfirmed')}가 같은 응답의 {c('dateBroadcasted')}보다 앞이다(값 그대로). 체인 {c('blockTime')}은 01:00:06·01:00:20 UTC로 {c('dateConfirmed')}와 같은 초다.",
    "시험 전 이 org의 fee sponsor는 둘 모두 EthereumSepolia였고, 이번에 SolanaDevnet sponsor 하나를 만들어 Active로 두었다.",
])}
      <h3>Fireblocks Solana Gasless</h3>
      <div class="scroll">
        <table>
          <thead><tr><th></th><th>ATA 있는 주소로 USDC 0.001(<code>useGasless</code> 없음)</th><th>ATA 없는 주소로 USDC 0.001(<code>useGasless</code> 없음)</th><th>ATA 있는 주소로 USDC 0.0005, <code>useGasless</code> false</th></tr></thead>
          <tbody>
            <tr><th>결과(조회로 본 순서)</th><td>{c("SUBMITTED")} → {c("PENDING_SIGNATURE")} → {c("BROADCASTING")} → {c("COMPLETED")}/{c("CONFIRMED")}</td><td>{c("SUBMITTED")} → {c("PENDING_SIGNATURE")} → {c("COMPLETED")}/{c("CONFIRMED")}</td><td>400 {c('{"message": "The source account does not have sufficient SOL_TEST to cover the network fee. The SOL_USDC_JKVK balance may still be sufficient.", "code": 1402}')}</td></tr>
            <tr><th>{c("createdAt")} → 완료 응답 {c("lastUpdated")}</th><td>01:07:47.598 → 01:07:54.831 UTC</td><td>01:08:02.412 → 01:08:08.086 UTC</td><td>거래 안 생김</td></tr>
            <tr><th>hash · slot</th><td>{a("4vXctBM7ahmDntNBHQtfsYMi1hwjnA4A1644eUXGqSBRGkhdwgZJEr7CAhKhbaTJEDsU14cGAjUxig7pCxW15Fcc")} · 531372783</td><td>{a("5RGdwBVCavGeMX521FuprATvh2Fnh7BPn7U7q52McaiuyYTGtPnkmv1cZyi1fBGdbLkD2L3zcPGwLiQESuKTjuyS")} · 531372844</td><td>없음</td></tr>
            <tr><th>서명 · fee payer</th><td colspan="2">서명 셋 — 첫째(fee payer) = relay(기존 vault), 보내는 vault, nonce authority {a(NONCE_AUTH)}</td><td>없음</td></tr>
            <tr><th>최상위 instruction</th><td>{c("advanceNonce")} → {c("transferChecked")} → compute budget 둘</td><td>{c("advanceNonce")} → {c("createIdempotent")}({c("source")} = relay) → {c("transferChecked")} → compute budget 둘</td><td>없음</td></tr>
            <tr><th>{c("meta.fee")} · {c("networkFee")}</th><td>16400 lamports · 0.0000164 SOL</td><td>16400 lamports · 0.0000164 SOL(rent 미포함)</td><td>없음</td></tr>
            <tr><th>{c("feeInfo")} · {c("feePayerInfo")}</th><td colspan="2">{c('{networkFee "0.0000164", paidByRelay true, relayId "23", relayType "LOCAL"}')} · {c('{feePayerAccountId "23"}')}, {c("paidRent")} 칸 없음</td><td>없음</td></tr>
            <tr><th>relay(기존 vault) SOL</th><td>−16400 lamports</td><td>−770875 lamports = 16400 + rent 754475</td><td>그대로</td></tr>
            <tr><th>보내는 vault</th><td>SOL 0 그대로 · USDC 0.003 → 0.002</td><td>SOL 0 그대로 · USDC 0.002 → 0.001</td><td>SOL 0 · USDC 0.001 그대로</td></tr>
          </tbody>
        </table>
      </div>
{ul([
    "콘솔 설정 창 문구(콘솔 화면 캡처, 2026-12-10): <q>Gasless will be available for SPL token transfers.</q> · <q>Gas fees will be covered by a vault account in this workspace.</q> · <q>This can be changed on a per-transaction basis.</q> 이 창에서 <q>Off by default</q>는 고를 수 없었다.",
    f"거래 단위 칸 {c('useGasless')}(boolean) 문서 원문: <q>- Override the default gasless configuration by sending true&#92;false</q>.",
    "relay(기존 vault) SOL은 이 시험 동안 6938430777 → 6936878905 lamports(−1551872 = 보내는 vault로 USDC 0.003을 보낸 거래 764597 + 위 두 송금 16400·770875)였다.",
])}""",
))

# 7. 하지 못한 것
S.append(f"""    <section id="not-done">
      <h2>하지 못한 것</h2>
{ul([
    f"'USDC ATA는 있고 다른 SPL 토큰 ATA는 없는' 재현: 두 번째 토큰({c('SOL_TTOKEN_CHGU')}) 잔고가 없어 빼고, USDC만으로 'ATA 없음'을 봤다.",
    "수수료 대납: Dfns는 대납 지갑에 정책(<code>Wallets:Sign</code> 막기·승인 대기)이 걸렸을 때, <code>Spl2022</code> 토큰, <code>useDurableNonce</code>와 함께 쓰기를 보지 않았다. Fireblocks는 Usage <q>Off by default</q>를 콘솔에서 고를 수 없어 기본 끔 + 거래 단위 켬(<code>useGasless</code> true)을 보지 않았다.",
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
    <p class="meta">2026-12-09 07:30~07:46 UTC(시뮬레이션 07:58 UTC) · 수수료 대납 2026-12-10 00:59~01:08 UTC, Fireblocks 테스트넷 workspace(Solana devnet) · Dfns SaaS sandbox(SolanaDevnet) · 체인 읽기 devnet 공개 RPC</p>
    <p class="meta">이 workspace·org·시점의 1회 관찰이며 벤더 보장이 아니다. 시각은 UTC — 벤더 응답 칸의 시각(<code>createdAt</code>·<code>lastUpdated</code>·<code>date…</code>)과 우리가 조회한 때를 나눠 적었다.</p>
    <p class="meta">그림의 앱 = 벤더 API와 devnet RPC를 부른 쪽(이 시험 코드). "(조회)"는 상태를 조회해 본 값이다(조회 간격 Fireblocks 약 2.6~2.9초 · Dfns 약 3.5~4.0초).</p>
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
    skip = re.compile(r"(<div class=\"analogy\">.*?\n    </div>\n|<(pre|svg|script|style|dfn|title|code|a|summary|h1|h2|h3|q)\b.*?</\2>|<[^>]+>)", re.S)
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
