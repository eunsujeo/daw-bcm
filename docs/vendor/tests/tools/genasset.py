# asset-chain.html: 자산(USDC·USDT·JPYC·RLUSD) × 체인(Ethereum·Solana·Base·Tron) — 발행사·체인·벤더 공개 문서와 공개 RPC 조회 값만.
# 조회 원 응답과 문서 사본은 저장소 밖 nonce-test/runs(2026-12-10, …-asset400·…-asset400-docs)에 있다. 주소는 앞뒤 5자, 전체는 title.
import os, sys
D = os.path.dirname(os.path.abspath(__file__))
exec(open(D + "/seqlib.py").read())  # add_nav, esc


def a(x):
    return f'<code title="{x}">{x[:5]}…{x[-5:]}</code>'


def c(x):
    return f"<code>{x}</code>"


def ln(url, text):
    return f'<a href="{url}">{text}</a>'


def ul(items, ind="    "):
    return f"{ind}<ul>\n" + "\n".join(f"{ind}  <li>{x}</li>" for x in items) + f"\n{ind}</ul>"


def table(head, rows, ind="    "):
    h = "".join(f"<th>{x}</th>" for x in head)
    r = "\n".join(f"{ind}      <tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{x}</{'th' if i == 0 else 'td'}>"
                                         for i, x in enumerate(row)) + "</tr>" for row in rows)
    return (f'{ind}<div class="scroll">\n{ind}  <table>\n{ind}    <thead><tr>{h}</tr></thead>\n{ind}    <tbody>\n'
            f"{r}\n{ind}    </tbody>\n{ind}  </table>\n{ind}</div>")


BADGE = {"예": "same", "아니오": "diff", "확인 못 함": "unk"}


def badge(t):
    return f'<span class="badge {BADGE[t]}">{t}</span>'


# 출처(모두 2026-12-10 확인)
CIRCLE = "https://developers.circle.com/stablecoins/usdc-contract-addresses"
CIRCLE_TRON = "https://www.circle.com/blog/circle-is-discontinuing-support-for-usdc-on-the-tron-blockchain"
CIRCLE_BASE = "https://www.circle.com/blog/usdc-now-available-natively-on-base"
TETHER = "https://tether.to/en/supported-protocols/"
JPYC_GH = "https://github.com/jpycoin"
JPYC_FAUCET = "https://faucet.jpyc.co.jp"
JPYC_PR = "https://prtimes.jp/main/html/rd/p/000000317.000054018.html"
RIPPLE_ADDR = "https://docs.ripple.com/products/stablecoin/overview/token-addresses"
RIPPLE_ETH = "https://docs.ripple.com/products/stablecoin/developer-resources/rlusd-on-ethereum"
RIPPLE_CHAINS = "https://docs.ripple.com/products/stablecoin/overview/supported-chains-and-networks"
RIPPLE_NTT = "https://ripple.com/insights/ripple-usd-rlusd-expands-to-l2s-with-wormhole-ntt-standard/"
DFNS_NET = "https://docs.dfns.co/networks"
DFNS_CHANGELOG = "https://docs.dfns.co/changelog/platform"
DFNS_SUMSUB = "https://docs.dfns.co/integrations/travel-rule/sumsub"
DFNS_FEE = "https://docs.dfns.co/features/fee-sponsors"
DFNS_TRON = "https://docs.dfns.co/networks/tron"
FB_GAS = "https://developers.fireblocks.com/docs/gas-management"
FB_GASLESS = "https://developers.fireblocks.com/docs/gasless-transactions"
FB_GS = "https://developers.fireblocks.com/docs/work-with-gas-station"
FB_ASSETS = "https://www.fireblocks.com/supported-assets"
FB_ADD = "https://developers.fireblocks.com/reference/add-your-tokens"
PECTRA = "https://blog.ethereum.org/2025/04/23/pectra-mainnet"
PECTRA_TEST = "https://blog.ethereum.org/2025/02/14/pectra-testnet-announcement"
ISTHMUS = "https://docs.base.org/upgrades/isthmus/overview"
EP07 = "https://github.com/eth-infinitism/account-abstraction/releases/tag/v0.7.0"
EP08 = "https://github.com/eth-infinitism/account-abstraction/releases/tag/v0.8.0"
SOL_FEE = ("https://github.com/solana-foundation/solana-com/blob/f713c5b7853b308d0f34592174b2fe20513f44e1/"
           "apps/docs/content/docs/en/core/fees/fee-sponsorship.mdx?plain=1#L28-L30")
TRON_RES = "https://developers.tron.network/docs/resource-model"
TRON_DELEG = "https://developers.tron.network/docs/bandwidth-and-energy"
TRON_STAKE = "https://developers.tron.network/docs/staking-on-tron-network"
TRON_PAY = "https://developers.tron.network/docs/paying-for-resources"
SOURCIFY = "https://sourcify.dev"

EP_V07, EP_V08 = "0x0000000071727De22E5E9d8BAf0edAc6f37da032", "0x4337084D9E255Ff0702461CF8895CE9E3b5Ff108"

FULL = "\n".join([
    "USDC Ethereum      0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
    "USDC Solana        EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
    "USDC Base          0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
    "USDC Sepolia       0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238",
    "USDC Solana Devnet 4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU",
    "USDC Base Sepolia  0x036CbD53842c5426634e7929541eC2318f3dCF7e",
    "USDT Ethereum      0xdac17f958d2ee523a2206206994597c13d831ec7",
    "USDT Solana        Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB",
    "USDT Tron          TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t",
    "JPYC Ethereum      0xE7C3D8C9a439feDe00D2600032D5dB0Be71C3c29 (Sepolia 같은 주소)",
    "RLUSD Ethereum     0x8292Bb45bf1Ee4d140127049757C2E0fF06317eD (프록시)",
    "RLUSD Sepolia      0xe101FB315a64cDa9944E570a7bFfaFE60b994b1D (프록시)",
    "RLUSD Base         0x8d58c0c60b8d6b88fa98b291a646db34d0f98258 (프록시)",
    "구현 USDC Ethereum  0x43506849d7c04f9138d1a2050bbf3a0c054402dd",
    "구현 USDC Base      0x2ce6311ddae708829bc0784c967b7d77d19fd779",
    "구현 JPYC           0xafac17fc3936a29ca2d2787ced3c5d1c52007d2e",
    "구현 RLUSD Ethereum 0x9747a0d261c2d56eb93f542068e5d1e23170fa9e",
    "구현 RLUSD Base     0xc2cefa895842ebc468c154ba8da1ab83c3e053b7",
    "USDC Solana freeze authority 7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar",
    "USDC Solana mint authority   BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG",
    "USDT Solana freeze·mint authority Q6XprfkF8RQQKoQVG33xT88H7wi8Uk1B1CC7YAs69Gi",
    "Token 프로그램      TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
    f"EntryPoint v0.7    {EP_V07}",
    f"EntryPoint v0.8    {EP_V08}",
])

# 칸 값은 셋뿐: 예 · 아니오 · 확인 못 함 — 칸마다 (값, 이유·근거 글). 요약 표 툴팁과 아래 근거 표가 같은 글을 쓴다
Y, N, U = "예", "아니오", "확인 못 함"
CH = ["Ethereum", "Solana", "Base", "Tron"]
EVM_ONLY = (N, "EVM 표준 — Solana는 EVM 체인이 아님")

# 체인 기능 — 체인마다 한 번(요약 표의 EIP-7702·ERC-4337 칸도 이 글)
CHAIN = {
    "Ethereum": {"7702": (Y, "Pectra 2025-05-07 10:05:11 UTC(epoch 364032) 활성. Sepolia 2025-03-05 07:29 UTC(epoch 222464)"),
                 "4337": (Y, f"EntryPoint v0.7 {a(EP_V07)}·v0.8 {a(EP_V08)} 코드 있음(메인넷·Sepolia {c('eth_getCode')} 16035·21738바이트, 2026-12-10 04:53 UTC)")},
    "Base": {"7702": (Y, "Isthmus 2025-05-09 16:00:01 UTC 활성. Base Sepolia 2025-04-17 16:00:00 UTC"),
             "4337": (Y, f"EntryPoint v0.7 {a(EP_V07)}·v0.8 {a(EP_V08)} 코드 있음(메인넷·Base Sepolia {c('eth_getCode')} 16035·21738바이트, 2026-12-10 04:53 UTC)")},
    "Solana": {"7702": EVM_ONLY, "4337": EVM_ONLY},
    "Tron": {"7702": (U, "받아 둔 Tron 개발자 문서 네 쪽(아래 출처)에 언급 없음"),
             "4337": (U, "받아 둔 Tron 개발자 문서 네 쪽에 EntryPoint 언급 없음. EIP-4337은 이더리움 설계와 견주는 문장에만 나옴: <q>If your existing Ethereum design uses a relayer (GSN) or paymaster (EIP-4337) to subsidize users, consume_user_resource_percent = 0 provides a contract-level subsidy on TRON.</q>")},
}


def vt(x):
    v, t = x
    return f"{badge(v)} {t}"


NOT_ISSUED = "발행 없음 — 조회하지 않음"
# 자산 × 체인 16행: issue·s3009·s2612(요약 표에도 씀)·std(그 밖 표준)·special·vendor·testnet. 발행 아니오면 s3009 이하 None
R = []


def row(asset, chain, issue, s3009=None, s2612=None, std=None, special=None, vendor="", testnet=None):
    R.append(dict(asset=asset, chain=chain, id=f"row-{asset.lower()}-{chain.lower()}", issue=issue, s3009=s3009,
                  s2612=s2612, std=std, special=special, vendor=vendor, testnet=testnet))


SOL_STD = f"SPL Token {badge(Y)} mint 계정 owner = Token 프로그램 {a('TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA')}(82바이트) · Token-2022 {badge(N)} 확장 없음"
row("USDC", "Ethereum", (Y, f"{a('0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48')} — Circle 주소 표"),
    (Y, f"{c('transferWithAuthorization')}·{c('receiveWithAuthorization')}(v·r·s와 bytes 서명 두 꼴)·{c('authorizationState')} 있음(ABI·조회)"),
    (Y, f"{c('permit')}(두 꼴)·{c('nonces')}·{c('DOMAIN_SEPARATOR()')} 있음(ABI·조회)"),
    f"{c('transfer')}가 true를 돌려줌 {badge(Y)} 32바이트 true(0을 보내는 {c('eth_call')})",
    f"업그레이드 {badge(Y)} 프록시(ZeppelinOS 슬롯) 구현 {a('0x43506849d7c04f9138d1a2050bbf3a0c054402dd')} {c('FiatTokenV2_2')} · 동결 {badge(Y)} {c('blacklist')} · 멈춤 {badge(Y)} {c('pause')} · decimals 6",
    f"Dfns {badge(Y)} Ethereum Tier 1, 문서에 USDC 이름 · Fireblocks {badge(Y)} 목록에 {c('USDC')}",
    (Y, f"Ethereum Sepolia {a('0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238')} — Circle 테스트넷 표"))
row("USDC", "Solana", (Y, f"{a('EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v')} — Circle 주소 표"),
    EVM_ONLY, EVM_ONLY, SOL_STD,
    f"동결 {badge(Y)} freeze authority {a('7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar')} · 추가 발행 권한 {badge(Y)} mint authority {a('BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG')} · decimals 6",
    f"Dfns {badge(Y)} Solana Tier 1(SPL), Travel Rule 표 Solana에 USDC · Fireblocks {badge(Y)} 목록에 {c('SOL_USDC_PTHX')}",
    (Y, f"Solana Devnet {a('4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU')} — Circle 테스트넷 표"))
row("USDC", "Base", (Y, f"{a('0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913')} — Circle 주소 표. 브리지 USDbC는 Circle 발행이 아님(Circle 글)"),
    (Y, f"{c('transferWithAuthorization')}·{c('receiveWithAuthorization')}(두 꼴)·{c('authorizationState')} 있음(ABI·조회)"),
    (Y, f"{c('permit')}(두 꼴)·{c('nonces')}·{c('DOMAIN_SEPARATOR()')} 있음(ABI·조회)"),
    f"{c('transfer')}가 true를 돌려줌 {badge(Y)} 32바이트 true",
    f"업그레이드 {badge(Y)} 프록시(ZeppelinOS 슬롯) 구현 {a('0x2ce6311ddae708829bc0784c967b7d77d19fd779')} {c('FiatTokenV2_2')} · 동결 {badge(Y)} {c('blacklist')} · 멈춤 {badge(Y)} {c('pause')} · decimals 6",
    f"Dfns {badge(Y)} Base Tier 1, Travel Rule 표 Base에 USDC · Fireblocks {badge(Y)} 목록에 {c('USDC_BASECHAIN_ETH_5I5C')}",
    (Y, f"Base Sepolia {a('0x036CbD53842c5426634e7929541eC2318f3dCF7e')} — Circle 테스트넷 표"))
row("USDC", "Tron", (N, "Circle이 2024-02-21부터 Tron에서 새로 발행하지 않음: <q>Effective immediately we will no longer mint USDC on TRON.</q> <q>Circle will support Circle Mint customers’ transfer(s) of USDC to other blockchains through February 2025.</q> Circle 주소 표에 Tron 없음"),
    vendor=f"Dfns {badge(N)} 문서에 Tron USDC 이름 없음(Travel Rule 표 Tron은 TRX만) · Fireblocks {badge(Y)} 목록에 {c('TRX_USDC_6NU3')}",
    testnet=(N, "Circle 테스트넷 표에 Tron 없음"))
row("USDT", "Ethereum", (Y, f"{a('0xdac17f958d2ee523a2206206994597c13d831ec7')} — Tether Supported Protocols"),
    (N, f"ABI에 {c('transferWithAuthorization')} 없음, {c('authorizationState')} 조회 revert"),
    (N, f"ABI에 {c('permit')}·{c('nonces')}·{c('DOMAIN_SEPARATOR')} 없음, 조회 revert"),
    f"{c('transfer')}가 true를 돌려줌 {badge(N)} 값을 돌려주지 않음(0을 보내는 {c('eth_call')} 결과 빈 값 {c('0x')})",
    f"프록시 {badge(N)} 프록시 슬롯 비어 있음, {c('deprecate(upgradedAddress)')} 함수 있음(조회: {c('deprecated')} false) · 동결 {badge(Y)} {c('addBlackList')}·{c('destroyBlackFunds')} · 멈춤 {badge(Y)} {c('pause')} · decimals 6",
    f"Dfns {badge(Y)} 문서에 USDT 이름(changelog·Travel Rule 표) · Fireblocks {badge(Y)} 목록에 {c('USDT_ERC20')}",
    (N, "Tether 페이지에 테스트넷 주소 없음"))
row("USDT", "Solana", (Y, f"{a('Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB')} — Tether Supported Protocols"),
    EVM_ONLY, EVM_ONLY, SOL_STD.replace(f" {a('TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA')}", ""),
    f"동결 {badge(Y)} freeze authority = mint authority {a('Q6XprfkF8RQQKoQVG33xT88H7wi8Uk1B1CC7YAs69Gi')} · decimals 6",
    f"Dfns {badge(Y)} Travel Rule 표 Solana에 USDT · Fireblocks {badge(Y)} 목록에 {c('SOL_USDT_EWAY')}",
    (N, "Tether 페이지에 테스트넷 주소 없음"))
row("USDT", "Base", (N, "Tether Supported Protocols의 USD₮ 체인 목록에 Base 없음"),
    vendor=f"Dfns {badge(Y)} Travel Rule 표 Base에 USDT(어느 컨트랙트인지 문서에 없음) · Fireblocks {badge(N)} 목록의 Base에 USDT 없음",
    testnet=(N, "Tether 페이지에 Base도 테스트넷 주소도 없음"))
row("USDT", "Tron", (Y, f"{a('TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t')} — Tether Supported Protocols"),
    (N, f"TronGrid ABI에 {c('transferWithAuthorization')} 없음"),
    (N, f"TronGrid ABI에 {c('permit')}·{c('nonces')} 없음"),
    f"TRC-20 {badge(Y)} ABI에 {c('transfer')}·{c('transferFrom')}·{c('approve')}·{c('balanceOf')}·{c('allowance')} · {c('transfer')}가 true를 돌려줌 {badge(N)} ABI 출력은 bool이지만 0을 보내는 {c('triggerconstantcontract')} 조회는 revert 없이 끝나고 {c('Transfer')} 로그가 남은 채 32바이트 0(false)",
    f"프록시 {badge(U)} 프록시 슬롯을 조회하지 않음(TronGrid {c('getcontract')}: 그 주소의 컨트랙트 이름 {c('TetherToken')}), {c('deprecate')}·{c('upgradedAddress')} 함수 있음 · 동결 {badge(Y)} {c('addBlackList')}·{c('destroyBlackFunds')} · 멈춤 {badge(Y)} {c('pause')} · decimals 6 · {c('consume_user_resource_percent')} 30(호출자 30%, 배포자가 최대 70%)",
    f"Dfns {badge(Y)} Tron Tier 1(TRC-20), TRON 문서에 USDT 이름 · Fireblocks {badge(Y)} 목록에 {c('TRX_USDT_S2UZ')}",
    (N, "Tether 페이지에 테스트넷 주소 없음"))
row("JPYC", "Ethereum", (Y, f"{a('0xE7C3D8C9a439feDe00D2600032D5dB0Be71C3c29')} — JPYC 공식 GitHub(資金移動業 JPYC). 옛 선불식 JPYC와 다른 주소"),
    (Y, f"{c('transferWithAuthorization')}·{c('receiveWithAuthorization')}·{c('cancelAuthorization')}(v·r·s 꼴만)·{c('authorizationState')} 있음(ABI·조회)"),
    (N, f"규격의 {c('DOMAIN_SEPARATOR()')} 없음(조회 revert, ABI에는 {c('_domainSeparatorV4')}) — {c('permit')}(v·r·s)·{c('nonces')}는 있음"),
    f"{c('transfer')}가 true를 돌려줌 {badge(Y)} 32바이트 true",
    f"업그레이드 {badge(Y)} 프록시 EIP-1967(UUPS — {c('upgradeTo')}·{c('upgradeToAndCall')}) 구현 {a('0xafac17fc3936a29ca2d2787ced3c5d1c52007d2e')} {c('FiatTokenV1')} · 동결 {badge(Y)} {c('blocklist')} · 멈춤 {badge(Y)} {c('pause')} · decimals 18",
    f"Dfns {badge(N)} 문서에 JPYC 0건 · Fireblocks {badge(N)} 목록에 없음",
    (Y, "Ethereum Sepolia 메인넷과 같은 주소 — JPYC Faucet(테스트넷 JPYC를 나눠 주는 도구) 설정, Sepolia 조회로 JPY Coin 확인"))
JPYC_V = f"Dfns {badge(N)} 문서에 JPYC 0건 · Fireblocks {badge(N)} 목록에 없음"
row("JPYC", "Solana", (N, "JPYC 발행 체인은 Avalanche·Ethereum·Polygon·Kaia(JPYC 발표 2026-05-15)"), vendor=JPYC_V,
    testnet=(N, "JPYC Faucet(테스트넷 JPYC를 나눠 주는 도구)에 Solana 없음"))
row("JPYC", "Base", (N, "JPYC 발행 체인 목록(Avalanche·Ethereum·Polygon·Kaia, JPYC 발표 2026-05-15)에 Base 없음. Ethereum과 같은 주소의 Base 조회: 코드 없음"), vendor=JPYC_V,
    testnet=(N, "JPYC Faucet(테스트넷 JPYC를 나눠 주는 도구)에 Base Sepolia 없음"))
row("JPYC", "Tron", (N, "JPYC 발행 체인 목록(Avalanche·Ethereum·Polygon·Kaia, JPYC 발표 2026-05-15)에 Tron 없음"), vendor=JPYC_V,
    testnet=(N, "JPYC Faucet(테스트넷 JPYC를 나눠 주는 도구)에 Tron 없음"))
RL_SPECIAL = f"동결(계정 멈춤) {badge(Y)} {c('pauseAccounts')} · 회수 {badge(Y)} {c('clawback')} · 멈춤 {badge(Y)} {c('pause')} · decimals 18"
row("RLUSD", "Ethereum", (Y, f"프록시 {a('0x8292Bb45bf1Ee4d140127049757C2E0fF06317eD')} — Ripple 주소 문서(ERC-20 주소로 적힌 {a('0x9747a0d261c2d56eb93f542068e5d1e23170fa9e')}는 그 프록시의 구현)"),
    (N, f"ABI에 {c('transferWithAuthorization')} 없음, {c('authorizationState')} 조회 revert"),
    (Y, f"{c('permit')}·{c('nonces')}·{c('DOMAIN_SEPARATOR()')} 있음(ABI·조회)"),
    f"{c('transfer')}가 true를 돌려줌 {badge(Y)} 32바이트 true",
    f"업그레이드 {badge(Y)} 프록시 EIP-1967(UUPS — {c('upgradeToAndCall')}, {c('UPGRADER_ROLE')}) 구현 {c('StablecoinUpgradeableV2')} · " + RL_SPECIAL,
    f"Dfns {badge(N)} 문서에 RLUSD 0건 · Fireblocks {badge(Y)} 목록에 {c('RLUSD_B6QT1TZK_1LW4')}",
    (Y, f"Ethereum Sepolia 프록시 {a('0xe101FB315a64cDa9944E570a7bFfaFE60b994b1D')} — Ripple 문서"))
RL_V = f"Dfns {badge(N)} 문서에 RLUSD 0건 · Fireblocks {badge(N)} 목록에 없음"
row("RLUSD", "Solana", (N, "Ripple 지원 체인 문서에 Solana 없음"), vendor=RL_V, testnet=(N, "Ripple 지원 체인 문서에 Solana 없음"))
row("RLUSD", "Base", (Y, f"프록시 {a('0x8d58c0c60b8d6b88fa98b291a646db34d0f98258')} — Ripple 주소 문서(INK·Optimism 등과 같은 주소). 발행 방식은 Ripple 글: Wormhole NTT로 <q>maintain native issuance and control of RLUSD</q>"),
    (N, f"ABI에 {c('transferWithAuthorization')} 없음, {c('authorizationState')} 조회 revert"),
    (Y, f"{c('permit')}·{c('nonces')}·{c('DOMAIN_SEPARATOR()')} 있음(ABI·조회)"),
    f"{c('transfer')}가 true를 돌려줌 {badge(Y)} 32바이트 true",
    f"업그레이드 {badge(Y)} 프록시 EIP-1967(UUPS) 구현 {a('0xc2cefa895842ebc468c154ba8da1ab83c3e053b7')} {c('StablecoinUpgradeableV2')} · " + RL_SPECIAL,
    f"Dfns {badge(N)} 문서에 RLUSD 0건 · Fireblocks {badge(N)} 목록의 Base에 없음",
    (U, "Ripple 문서는 <q>On each supported blockchain, RLUSD is available on both a Mainnet and a Testnet</q>라고 적지만 Base 테스트넷 주소는 문서에 없음. 메인넷과 같은 주소의 Base Sepolia 조회: 코드 없음"))
row("RLUSD", "Tron", (N, "Ripple 지원 체인 문서에 Tron 없음"), vendor=RL_V, testnet=(N, "Ripple 지원 체인 문서에 Tron 없음"))
assert len(R) == 16


def cell(x, href):
    # 요약 칸: 값 배지 + 근거 툴팁(아래 표의 같은 글), 누르면 그 근거 행으로
    v, t = x
    return f'<td><a class="tip" href="#{href}">{badge(v)}<span class="tip-text" role="tooltip">{v} — {t}</span></a></td>'


sum_rows = []
for r in R:
    head = f'<th>{r["asset"]} · {r["chain"]}</th>{cell(r["issue"], r["id"])}'
    if r["issue"][0] != Y:
        sum_rows.append(f'          <tr>{head}<td colspan="4">발행 없음</td></tr>')
        continue
    ch = CHAIN[r["chain"]]
    cid = f'chain-{r["chain"].lower()}'
    sum_rows.append(f'          <tr>{head}{cell(r["s3009"], r["id"])}{cell(r["s2612"], r["id"])}{cell(ch["7702"], cid)}{cell(ch["4337"], cid)}</tr>')

S = []
S.append(f"""  <section id="summary">
    <h2>결과 요약 — 자산 × 체인</h2>
    <p class="meta">칸은 예 · 아니오 · 확인 못 함 셋 가운데 하나. 칸에 마우스를 올리면(좁은 화면은 한 번 누르면) 근거가 보이고, 누르면 아래 근거 행으로 간다. 발행사가 그 체인에 직접 발행하지 않는 행은 나머지 칸을 '발행 없음' 한 칸으로 합쳤다. 2026-12-10 UTC 발행사·체인·벤더 공개 문서와 공개 RPC 조회.</p>
    <div class="scroll">
      <table class="summary">
        <thead><tr><th>자산 · 체인</th><th>발행사 직접 발행</th><th>ERC-3009</th><th>ERC-2612</th><th>체인 EIP-7702</th><th>체인 ERC-4337</th></tr></thead>
        <tbody>
{chr(10).join(sum_rows)}
        </tbody>
      </table>
    </div>
{ul([
    f"ERC-3009: {c('transferWithAuthorization')}·{c('receiveWithAuthorization')}·{c('authorizationState')}가 있으면 예. ERC-2612: {c('permit')}·{c('nonces')}·{c('DOMAIN_SEPARATOR()')}가 모두 있으면 예, 하나라도 없으면 아니오 — 검증된 소스 ABI와 체인 조회(아래 근거 표).",
    f"체인 EIP-7702·ERC-4337: 그 체인에서 EIP-7702가 켜졌나, EntryPoint v0.7·v0.8 컨트랙트가 있나(아래 체인 기능 표). Solana의 토큰 계정·수수료 내는 계정과 Tron의 자원 위임은 체인 기능 표 아래에 있다.",
])}
  </section>""")

S.append(f"""  <section id="needs-test">
    <h2>시험해야 아는 것</h2>
    <p class="meta">공개 문서가 답하지 않는 것 — 칸이 아니라 따로 둔다. 문서가 체인 단위로 답하는 수수료 대납 지원은 {ln('#vendors', '벤더 공개 문서')} 표에 있다.</p>
{ul([
    "벤더가 그 토큰의 송금 거래를 어떻게 만드나(어떤 함수, 서명 몇 개, Tron energy를 어느 계정에서 쓰나) — Dfns·Fireblocks 각각.",
    f"수수료 대납이 그 토큰으로 실제 되나, 대납하는 쪽이 무엇까지 내나(새 토큰 계정 rent 등). 이미 시험한 것: {ln('eip7702.html', 'EIP-7702')}(Ethereum Sepolia USDC), {ln('solana-ata.html', 'Solana 토큰 계정(ATA)')}(Solana USDC).",
    f"EIP-712 서명({c('permit')}·{c('transferWithAuthorization')})을 벤더 지갑이 서명하고 벤더 정책으로 통제할 수 있나 — 시험한 것: {ln('eip712.html', 'EIP-712 서명 통제')}(USDC). JPYC·RLUSD로는 시험하지 않음.",
    f"JPYC의 {c('permit')} 서명이 실제로 되나 — 규격의 {c('DOMAIN_SEPARATOR()')}가 없어 ERC-2612는 아니오로 적었다.",
    "Fireblocks가 Tron에서 TRC-20 송금 energy를 어떻게 마련하나(Gas Station·위임·TRX 소각 가운데 무엇을 쓰나), Dfns 지갑에서 위임 받은 energy가 실제 쓰이나.",
    "JPYC·RLUSD를 벤더가 자산으로 받아 주나 — 두 벤더 공개 문서에 JPYC는 없고, RLUSD는 Fireblocks 목록의 Ethereum에만 있다.",
    "체인별 실제 수수료와 확정까지 걸리는 시간.",
])}
  </section>""")


def std_cell(r):
    parts = [f"ERC-3009 {vt(r['s3009'])}", f"ERC-2612 {vt(r['s2612'])}"]
    if r["std"]:
        parts.append(r["std"])
    return "<br>".join(parts)


det = []
for r in R:
    head = f'<th>{r["asset"]} · {r["chain"]}</th><td>{vt(r["issue"])}</td>'
    mid = (f'<td>{std_cell(r)}</td><td>{r["special"]}</td>' if r["issue"][0] == Y
           else f'<td colspan="2">{NOT_ISSUED}</td>')
    det.append(f'          <tr id="{r["id"]}">{head}{mid}<td>{r["vendor"]}</td><td>{vt(r["testnet"])}</td></tr>')
S.append(f"""  <section id="matrix">
    <h2>자산 × 체인 — 칸별 근거</h2>
    <p class="meta">체인 조회 2026-12-10 04:54~05:15 UTC(Ethereum·Base·Sepolia·Base Sepolia·Solana 공개 RPC, TronGrid 공개 API), ABI는 Sourcify의 검증된 소스. 주소는 앞뒤 5자 — 전체는 마우스를 올리거나 아래 발행사 출처의 주소 목록.</p>
    <div class="scroll">
      <table>
        <thead><tr><th>자산 · 체인</th><th>발행사 직접 발행</th><th>토큰 표준</th><th>토큰 특이점</th><th>벤더 공개 문서에 그 토큰 이름</th><th>발행사 테스트넷 토큰</th></tr></thead>
        <tbody>
{chr(10).join(det)}
        </tbody>
      </table>
    </div>
{ul([
    f"표준 열의 근거: EVM은 Sourcify 검증 소스의 ABI 함수 이름과 {c('eth_call')} 조회({c('DOMAIN_SEPARATOR()')}·{c('nonces')}·{c('authorizationState')}·{c('transfer(…, 0)')}), Solana는 mint 계정 {c('getAccountInfo')}, Tron은 TronGrid {c('getcontract')}의 ABI와 {c('triggerconstantcontract')} 조회.",
    f"{c('transfer')} 반환값: 0을 보내는 {c('eth_call')} 결과 — USDC·JPYC·RLUSD는 32바이트 true, USDT(Ethereum)는 빈 값. USDT(Tron)는 TronGrid {c('triggerconstantcontract')}로 0을 보내는 조회 — 32바이트 0(false).",
    f"벤더 열: 예 = 공개 문서·목록에 그 체인의 그 토큰 이름이 있음, 아니오 = 이름이 없음 — 벤더가 그 토큰을 지원하는지는 시험해야 아는 것. Dfns는 문서 전체({c('llms-full.txt')})에서 토큰 이름을 찾은 결과(Dfns는 토큰을 종류와 컨트랙트·mint 주소로 보낸다 — 아래 벤더 공개 문서 절), Fireblocks는 공개 지원 자산 페이지의 자산 목록(API의 자산 목록은 보지 않음).",
])}
  </section>""")

S.append(f"""  <section id="chains">
    <h2>체인 기능 — 체인마다 한 번</h2>
    <div class="scroll">
      <table>
        <thead><tr><th>체인</th><th>EIP-7702</th><th>ERC-4337 EntryPoint</th></tr></thead>
        <tbody>
{chr(10).join(f'          <tr id="chain-{k.lower()}"><th>{k}</th><td>{vt(v["7702"])}</td><td>{vt(v["4337"])}</td></tr>' for k, v in CHAIN.items())}
        </tbody>
      </table>
    </div>
{ul([
    f"Solana — 수수료 내는 계정은 거래의 첫 서명자: <q>The fee payer is always the first signer. It does not have to be the person moving the money.</q> 토큰은 ATA — {ln('solana-ata.html', 'Solana 토큰 계정(ATA)')}.",
    f"Tron — 자원은 Bandwidth·Energy·TRON Power, <q>Smart contract calls additionally consume Energy.</q> 위임: <q>An account can delegate its earned Bandwidth or Energy to another account through DelegateResourceContract</q>(Stake 2.0, 2023-04-07부터). Energy 분담은 컨트랙트의 {c('consume_user_resource_percent')}(USDT는 30).",
    f"출처: {ln(PECTRA, 'Pectra mainnet')} · {ln(PECTRA_TEST, 'Pectra testnet')} · {ln(ISTHMUS, 'Base Isthmus')} · {ln(EP07, 'EntryPoint v0.7')} · {ln(EP08, 'EntryPoint v0.8')} · {ln(SOL_FEE, 'Solana fee sponsorship')} · {ln(TRON_RES, 'Tron resource model')} · {ln(TRON_DELEG, 'Tron bandwidth and energy')} · {ln(TRON_STAKE, 'Tron Stake 2.0')} · {ln(TRON_PAY, 'Tron paying for resources')}(2026-12-10 확인).",
])}
  </section>""")

S.append(f"""  <section id="vendors">
    <h2>벤더 공개 문서</h2>
    <p class="meta">공개 문서·페이지만(2026-12-10). 벤더 API·sandbox는 부르지 않았다. 칸의 예·아니오는 문서·목록에 그 내용이 적혀 있나이고, 벤더가 실제로 되는지는 시험해야 아는 것이다.</p>
{table(["", "Ethereum", "Solana", "Base", "Tron"], [
    ["Dfns 체인", f"{badge(Y)} Tier 1 · ERC-20", f"{badge(Y)} Tier 1 · SPL, SPL2022", f"{badge(Y)} Tier 1 · ERC-20", f"{badge(Y)} Tier 1 · TRC-10, TRC-20"],
    ["Dfns 문서에 토큰 이름", f"{badge(Y)} USDC·USDT(Travel Rule 표)", f"{badge(Y)} USDC·USDT(Travel Rule 표)", f"{badge(Y)} USDC·USDT(Travel Rule 표)", f"{badge(Y)} USDT(TRON 문서) — Travel Rule 표는 TRX만"],
    ["Fireblocks 자산 목록에 토큰", f"{badge(Y)} {c('USDC')}·{c('USDT_ERC20')}·{c('RLUSD_B6QT1TZK_1LW4')}", f"{badge(Y)} {c('SOL_USDC_PTHX')}·{c('SOL_USDT_EWAY')}",
     f"{badge(Y)} {c('USDC_BASECHAIN_ETH_5I5C')}", f"{badge(Y)} {c('TRX_USDT_S2UZ')}·{c('TRX_USDC_6NU3')}"],
    ["Dfns 수수료 대납", f"{badge(Y)} Fee Sponsor(EIP-7702 방식)", f"{badge(Y)} Fee Sponsor", f"{badge(Y)} Fee Sponsor(EIP-7702 방식)", f"{badge(N)} Fee Sponsor 없음 — 문서는 자원 위임을 안내"],
    ["Fireblocks Gas Station", f"{badge(Y)} 문서 인용에 Ethereum", f"{badge(N)} 문서 표의 Gas Station 체인은 EVM and TRON",
     f"{badge(U)} 문서는 workspace의 EVM 네트워크라고만 적고 전체 목록은 Help Center 글(403으로 읽지 못함)", f"{badge(Y)} 문서 인용에 TRON"],
    ["Fireblocks Gasless", f"{badge(U)} EVM Gasless(EIP-7702)의 지원 EVM 체인 목록은 Help Center 글(403으로 읽지 못함)", f"{badge(Y)} Solana Gasless(fee payer, SPL)",
     f"{badge(U)} EVM Gasless(EIP-7702)의 지원 EVM 체인 목록은 Help Center 글(403으로 읽지 못함)", f"{badge(N)} 문서: Gasless가 다루지 않는 TRON은 Gas Station"],
    ["Fireblocks 테스트넷 목록", f"{badge(Y)} Sepolia {c('USDC_ETH_TEST5_0GER')}", f"{badge(Y)} Devnet {c('SOL_USDC_JKVK')}", f"{badge(Y)} Base Sepolia {c('USDC_BASECHAIN_ETH_TEST5_8SH8')}", f"{badge(Y)} Shasta {c('TRX_USDC_SKL5')}"],
])}
{ul([
    f"Dfns {ln(DFNS_NET, 'Supported Networks')}: <q>Tier-1 blockchain networks support all wallet features, including automatic detection of wallet asset and NFT balances</q>. 토큰은 종류로 보낸다 — <q>Use `kind: Erc20` with the token's `contract` address</q> · <q>Use `kind: Spl` with the token's mint address in `mint`</q> · <q>Use `kind: Trc20` with the token's `contract` address</q>.",
    f"Dfns 토큰 이름: {ln(DFNS_CHANGELOG, 'changelog')} <q>Launched indexing for ERC20s including USDT, USDC, MATIC, BNB</q>, {ln(DFNS_SUMSUB, 'Sumsub Travel Rule')}의 지원 자산 표(Travel Rule 연동 범위 — 지갑 지원 목록이 아님). 문서 전체에 JPYC·RLUSD는 0건.",
    f"Dfns 수수료 대납: {ln(DFNS_FEE, 'Fee Sponsors')}의 지원 네트워크 표에 {c('Ethereum')}·{c('Base')}(각주: EIP-7702 구현)·{c('Solana')}가 있고 <q>Not all networks support fee sponsorship. For TRON, you can achieve a similar result using native resource delegation</q>. {ln(DFNS_TRON, 'TRON')}: <q>The DFNS Fee Sponsor feature is not available for TRON due to its unique resource model.</q> · <q>TRC-20 token transfers (like USDT) require Energy. If you don't have staked TRX for Energy, the network burns TRX from your balance to cover the cost.</q>",
    f"Fireblocks 수수료 대납: {ln(FB_GAS, 'Gas management')} 표 — Gasless <q>EVM (EIP-7702) and Solana (fee payer)</q>, Gas Station <q>EVM and TRON</q>, <q>Use Gas Station for chains gasless does not cover, such as TRON</q>. {ln(FB_GASLESS, 'Gasless transactions')}: EVM Gasless는 체인 칸이 <q>Supported EVM chains</q>(Help Center 글로 넘김 — 2026-12-10 403으로 읽지 못함)이고 토큰은 <q>Any ERC-20, ERC-721, or ERC-1155 token</q>, Solana Gasless <q>SPL tokens</q>. {ln(FB_GS, 'Work with Gas Station')}: <q>Ethereum, all EVM-based networks available in your Fireblocks workspace, and TRON are supported.</q> 전체 목록은 Help Center 글로 넘김 — 2026-12-10 403으로 읽지 못함.",
    f"Fireblocks {ln(FB_ASSETS, 'supported assets')} 페이지의 자산 목록에서 체인·기호로 찾은 값. JPYC는 0건. 토큰 직접 더하기: {ln(FB_ADD, 'Add Tokens')} <q>The blockchains supported for self-token addition via the API include</q> — EVM-based chains·Solana·TRON 등.",
])}
  </section>""")

S.append(f"""  <section id="sources">
    <h2>발행사 출처</h2>
{ul([
    f"Circle: {ln(CIRCLE, 'USDC Contract Addresses')} <q>The following sections link to the contracts for USDC on every supported mainnet and testnet blockchain.</q>(메인넷·테스트넷 표에 Tron 없음) · {ln(CIRCLE_TRON, 'Circle의 Tron 글')}(2024-02-21) <q>Effective immediately we will no longer mint USDC on TRON.</q> · {ln(CIRCLE_BASE, 'Base 글')} <q>Bridged USDC (USDbC) is not issued by Circle</q>",
    f"Tether: {ln(TETHER, 'Supported Protocols')} — USD₮ 체인 목록에 Ethereum·Tron·Solana가 있고 Base는 없음, 테스트넷 주소 없음",
    f"JPYC: {ln(JPYC_GH, '공식 GitHub')} <q>資金移動業 JPYC の公式コントラクトアドレスは以下の通りです。</q> · <q>上記アドレスは、前払式 JPYC のコントラクトアドレスとは異なります。</q> · {ln(JPYC_FAUCET, 'JPYC Faucet')}(테스트넷 JPYC를 나눠 주는 도구) · {ln(JPYC_PR, '2026-05-15 발표')} <q>「JPYC」はAvalanche、Ethereum、Polygon、Kaiaの4つのチェーンで発行されており</q>",
    f"Ripple: {ln(RIPPLE_ADDR, 'Token addresses')} · {ln(RIPPLE_ETH, 'RLUSD on EVM blockchains')}(Sepolia 주소) · {ln(RIPPLE_CHAINS, 'Supported chains')} <q>It is issued natively on the XRP Ledger and as an ERC-20 token on several EVM-compatible blockchains.</q> · {ln(RIPPLE_NTT, 'L2 확장 글')}(2025-12-16) <q>Testing will begin on Optimism, Base, Ink, and Unichain</q>",
    f"ABI: {ln(SOURCIFY, 'Sourcify')} 검증 소스(USDC·USDT·JPYC·RLUSD 구현 컨트랙트).",
])}
    <p class="meta">이 페이지 표의 주소 전체(복사용):</p>
    <pre><code>{FULL}</code></pre>
  </section>""")

FRAG = ('<p class="lead">자산 넷(USDC·USDT·JPYC·RLUSD)과 체인 넷(Ethereum·Solana·Base·Tron)의 칸마다 '
        '발행사가 직접 발행하는지, 토큰 표준·특이점, 체인 기능, 벤더 공개 문서를 실험 없이 문서와 체인 조회로 가렸다.</p>\n'
        + "\n\n".join(S) + "\n")

PAGE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>자산 × 체인</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="page">
  <header>
    <p><a href="index.html">목차</a></p>
    <h1>자산 × 체인</h1>
  </header>
  <main>
  </main>
</div>
</body>
</html>
"""
# 요약 칸: 좁은 화면에서는 첫 번째 누름에 근거만 보이고, 한 번 더 누르면 근거 행으로 간다
TAP_JS = """document.querySelectorAll("table.summary a.tip").forEach(function (t) {
  t.addEventListener("click", function (e) {
    if (matchMedia("(max-width: 760px)").matches && !t.dataset.shown) { e.preventDefault(); t.dataset.shown = "1"; t.focus(); }
  });
  t.addEventListener("blur", function () { delete t.dataset.shown; });
});
"""
page = add_nav(PAGE, "asset-chain.html", explain_html=FRAG)
if page.count("</body>") != 1:
    sys.exit("자리 없음: </body>")
open(sys.argv[1], "w").write(page.replace("</body>", "<script>\n" + TAP_JS + TIP_FIT_JS + "</script>\n</body>"))
