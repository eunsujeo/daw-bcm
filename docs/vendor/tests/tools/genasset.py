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


def badge(t):
    return f'<span class="badge {"same" if t == "예" else "diff"}">{t}</span>'


def tags(xs):
    return " ".join(f'<span class="tag">{x}</span>' for x in xs)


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

# 결과 격자: 자산 × 체인 — (발행, 꼬리표)
CH = ["Ethereum", "Solana", "Base", "Tron"]
EVM_TAGS = ["7702", "4337"]
GRID = {
    "USDC": [("예", ["3009", "2612"] + EVM_TAGS), ("예", ["ATA", "fee payer"]), ("예", ["3009", "2612"] + EVM_TAGS), ("중단", [])],
    "USDT": [("예", EVM_TAGS), ("예", ["ATA", "fee payer"]), ("아니오", []), ("예", ["energy 위임"])],
    "JPYC": [("예", ["3009", "2612 일부"] + EVM_TAGS), ("아니오", []), ("아니오", []), ("아니오", [])],
    "RLUSD": [("예", ["2612"] + EVM_TAGS), ("아니오", []), ("예", ["2612"] + EVM_TAGS), ("아니오", [])],
}
grid_rows = "\n".join(
    f"        <tr><th>{asset}</th>" + "".join(f"<td>{badge(b)} {tags(t)}</td>" for b, t in cells) + "</tr>"
    for asset, cells in GRID.items())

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

S = []
S.append(f"""  <section id="summary">
    <h2>결과 요약 — 자산 × 체인</h2>
    <p class="meta">칸 = 발행사가 그 체인에 직접 발행하나(예·아니오·중단) + 확인한 표준·기능 꼬리표. 2026-12-10 UTC 발행사·체인·벤더 공개 문서와 공개 RPC 조회.</p>
    <div class="scroll">
      <table class="grid">
        <thead><tr><th>자산</th>{"".join(f"<th>{x}</th>" for x in CH)}</tr></thead>
        <tbody>
{grid_rows}
        </tbody>
      </table>
    </div>
{ul([
    f"꼬리표 {tags(['3009'])}·{tags(['2612'])}: 그 토큰 컨트랙트에 {c('transferWithAuthorization')}·{c('receiveWithAuthorization')}(ERC-3009), {c('permit')}·{c('nonces')}·{c('DOMAIN_SEPARATOR()')}(ERC-2612)가 있음 — 검증된 소스 ABI와 체인 조회(아래 표). {tags(['2612 일부'])}: {c('permit')}·{c('nonces')}는 있고 {c('DOMAIN_SEPARATOR()')}가 없음.",
    f"꼬리표 {tags(['7702'])}·{tags(['4337'])}: 그 체인에서 EIP-7702가 켜졌고 ERC-4337 EntryPoint v0.7·v0.8 컨트랙트가 배포돼 있음(아래 체인 기능 표).",
    f"꼬리표 {tags(['ATA'])}·{tags(['fee payer'])}: Solana의 토큰 계정과 수수료 내는 계정 — {ln('solana-ata.html', 'Solana 토큰 계정(ATA)')}. {tags(['energy 위임'])}: Tron의 자원 위임(DelegateResource).",
    "중단: Circle은 2024-02-21부터 Tron에서 USDC를 새로 발행하지 않는다(아래 표).",
])}
  </section>""")

S.append(f"""  <section id="needs-test">
    <h2>시험해야 아는 것</h2>
    <p class="meta">공개 문서가 답하지 않는 것 — 칸이 아니라 따로 둔다. 문서가 체인 단위로 답하는 수수료 대납 지원은 {ln('#vendors', '벤더 공개 문서')} 표에 있다.</p>
{ul([
    "벤더가 그 토큰의 송금 거래를 어떻게 만드나(어떤 함수, 서명 몇 개, Tron energy를 어느 계정에서 쓰나) — Dfns·Fireblocks 각각.",
    f"수수료 대납이 그 토큰으로 실제 되나, 대납하는 쪽이 무엇까지 내나(새 토큰 계정 rent 등). 이미 시험한 것: {ln('eip7702.html', 'EIP-7702')}(Ethereum Sepolia USDC), {ln('solana-ata.html', 'Solana 토큰 계정(ATA)')}(Solana USDC).",
    f"EIP-712 서명({c('permit')}·{c('transferWithAuthorization')})을 벤더 지갑이 서명하고 벤더 정책으로 통제할 수 있나 — 시험한 것: {ln('eip712.html', 'EIP-712 서명 통제')}(USDC). JPYC·RLUSD로는 시험하지 않음.",
    "Fireblocks가 Tron에서 TRC-20 송금 energy를 어떻게 마련하나(Gas Station·위임·TRX 소각 가운데 무엇을 쓰나), Dfns 지갑에서 위임 받은 energy가 실제 쓰이나.",
    "JPYC·RLUSD를 벤더가 자산으로 받아 주나 — 두 벤더 공개 문서에 JPYC는 없고, RLUSD는 Fireblocks 목록의 Ethereum에만 있다.",
    "체인별 실제 수수료와 확정까지 걸리는 시간.",
])}
  </section>""")

# 자산 × 체인 16행
NOT_QUERIED = "발행 없음 — 조회하지 않음"
ROWS = [
    ["USDC · Ethereum",
     f"{badge('예')} {a('0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48')} — Circle 주소 표",
     f"ERC-3009 예({c('transferWithAuthorization')}·{c('receiveWithAuthorization')}, v·r·s와 bytes 서명 두 꼴) · ERC-2612 예({c('permit')} 두 꼴) · {c('transfer')} bool 반환(조회: {c('true')})",
     f"프록시(구현 자리는 ZeppelinOS 슬롯) 구현 {a('0x43506849d7c04f9138d1a2050bbf3a0c054402dd')} {c('FiatTokenV2_2')} · {c('blacklist')}·{c('pause')} 있음 · decimals 6",
     f"Dfns: Ethereum Tier 1, 문서에 USDC 이름 있음 · Fireblocks: 목록에 {c('USDC')}",
     f"Ethereum Sepolia {a('0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238')} — Circle 테스트넷 표"],
    ["USDC · Solana",
     f"{badge('예')} {a('EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v')} — Circle 주소 표",
     f"mint 계정 owner = Token 프로그램 {a('TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA')}(Token-2022 아님, 확장 없음, 82바이트)",
     f"freeze authority {a('7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar')} · mint authority {a('BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG')} · decimals 6",
     f"Dfns: Solana Tier 1(SPL), Travel Rule 표 Solana에 USDC · Fireblocks: 목록에 {c('SOL_USDC_PTHX')}",
     f"Solana Devnet {a('4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU')} — Circle 테스트넷 표"],
    ["USDC · Base",
     f"{badge('예')} {a('0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913')} — Circle 주소 표. 브리지 USDbC는 Circle 발행이 아님(Circle 글)",
     "ERC-3009 예(두 꼴) · ERC-2612 예(두 꼴) · <code>transfer</code> bool 반환",
     f"프록시(ZeppelinOS 슬롯) 구현 {a('0x2ce6311ddae708829bc0784c967b7d77d19fd779')} {c('FiatTokenV2_2')} · {c('blacklist')}·{c('pause')} 있음 · decimals 6",
     f"Dfns: Base Tier 1, Travel Rule 표 Base에 USDC · Fireblocks: 목록에 {c('USDC_BASECHAIN_ETH_5I5C')}",
     f"Base Sepolia {a('0x036CbD53842c5426634e7929541eC2318f3dCF7e')} — Circle 테스트넷 표"],
    ["USDC · Tron",
     f"{badge('중단')} 2024-02-21 새 발행 멈춤, Circle Mint 고객의 다른 체인 이전 지원은 2025-02까지(Circle 글). Circle 주소 표에 Tron 없음",
     "확인 못 함 — 발행사 표에 주소가 없어 조회하지 않음",
     "확인 못 함 — 발행사 표에 주소가 없어 조회하지 않음",
     f"Dfns: Tron Tier 1, Travel Rule 표 Tron은 TRX만 · Fireblocks: 목록에 {c('TRX_USDC_6NU3')}",
     "아니오 — Circle 테스트넷 표에 Tron 없음"],
    ["USDT · Ethereum",
     f"{badge('예')} {a('0xdac17f958d2ee523a2206206994597c13d831ec7')} — Tether Supported Protocols",
     f"ERC-3009 아니오 · ERC-2612 아니오(ABI에 {c('permit')}·{c('nonces')}·{c('DOMAIN_SEPARATOR')} 없음, 조회 revert) · {c('transfer')} 반환값 없음(조회 결과 빈 값 {c('0x')})",
     f"프록시 아님 — 옛 방식 {c('deprecate(upgradedAddress)')}(조회: {c('deprecated')} false) · {c('addBlackList')}·{c('destroyBlackFunds')}·{c('pause')} 있음 · decimals 6",
     f"Dfns: 문서에 USDT 이름 있음 · Fireblocks: 목록에 {c('USDT_ERC20')}",
     "아니오 — Tether 페이지에 테스트넷 주소 없음"],
    ["USDT · Solana",
     f"{badge('예')} {a('Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB')} — Tether Supported Protocols",
     f"mint 계정 owner = Token 프로그램(Token-2022 아님, 82바이트)",
     f"freeze authority = mint authority {a('Q6XprfkF8RQQKoQVG33xT88H7wi8Uk1B1CC7YAs69Gi')} · decimals 6",
     f"Dfns: Travel Rule 표 Solana에 USDT · Fireblocks: 목록에 {c('SOL_USDT_EWAY')}",
     "아니오 — Tether 페이지에 테스트넷 주소 없음"],
    ["USDT · Base",
     f"{badge('아니오')} Tether Supported Protocols의 USD₮ 체인 목록에 Base 없음",
     NOT_QUERIED, NOT_QUERIED,
     "Dfns: Travel Rule 표 Base에 USDT(어느 컨트랙트인지 문서에 없음) · Fireblocks: 목록의 Base에 USDT 없음",
     "아니오 — Tether 페이지에 Base도 테스트넷 주소도 없음"],
    ["USDT · Tron",
     f"{badge('예')} {a('TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t')} — Tether Supported Protocols",
     f"TRC-20 — ABI에 {c('permit')}·{c('transferWithAuthorization')} 없음 · ABI의 {c('transfer')} 출력은 bool, 0을 보내는 {c('triggerconstantcontract')} 조회는 revert 없이 끝나고 {c('Transfer')} 로그가 남음, 반환값은 32바이트 0(false)",
     f"옛 방식 {c('deprecate')}·{c('upgradedAddress')} · {c('addBlackList')}·{c('destroyBlackFunds')}·{c('pause')} 있음 · decimals 6 · {c('consume_user_resource_percent')} 30(호출자 30%, 배포자가 최대 70%)",
     f"Dfns: Tron Tier 1(TRC-20), TRON 문서에 USDT 이름 있음 · Fireblocks: 목록에 {c('TRX_USDT_S2UZ')}",
     "아니오 — Tether 페이지에 테스트넷 주소 없음"],
    ["JPYC · Ethereum",
     f"{badge('예')} {a('0xE7C3D8C9a439feDe00D2600032D5dB0Be71C3c29')} — JPYC 공식 GitHub(資金移動業 JPYC). 옛 선불식 JPYC와 다른 주소",
     f"ERC-3009 예(v·r·s 꼴만) · ERC-2612 일부 — {c('permit')}(v·r·s)·{c('nonces')} 있음, {c('DOMAIN_SEPARATOR()')} 없음(조회 revert, ABI에는 {c('_domainSeparatorV4')}) · {c('transfer')} bool 반환",
     f"프록시 EIP-1967(UUPS — {c('upgradeTo')}·{c('upgradeToAndCall')}) 구현 {a('0xafac17fc3936a29ca2d2787ced3c5d1c52007d2e')} {c('FiatTokenV1')} · {c('blocklist')}·{c('pause')} 있음 · decimals 18",
     "Dfns: 문서에 JPYC 없음 · Fireblocks: 목록에 JPYC 없음",
     "Ethereum Sepolia 메인넷과 같은 주소 — JPYC Faucet(테스트넷 JPYC를 나눠 주는 도구) 설정, Sepolia 조회로 JPY Coin 확인"],
    ["JPYC · Solana", f"{badge('아니오')} JPYC 발행 체인은 Avalanche·Ethereum·Polygon·Kaia(JPYC 발표 2026-05-15)", NOT_QUERIED, NOT_QUERIED,
     "Dfns·Fireblocks: 문서·목록에 JPYC 없음", "아니오 — JPYC Faucet(테스트넷 JPYC를 나눠 주는 도구)에 Solana 없음"],
    ["JPYC · Base", f"{badge('아니오')} 위 발행 체인 목록에 Base 없음. 같은 주소의 Base 조회: 코드 없음", NOT_QUERIED, NOT_QUERIED,
     "Dfns·Fireblocks: 문서·목록에 JPYC 없음", "아니오 — JPYC Faucet(테스트넷 JPYC를 나눠 주는 도구)에 Base Sepolia 없음"],
    ["JPYC · Tron", f"{badge('아니오')} 위 발행 체인 목록에 Tron 없음", NOT_QUERIED, NOT_QUERIED,
     "Dfns·Fireblocks: 문서·목록에 JPYC 없음", "아니오 — JPYC Faucet(테스트넷 JPYC를 나눠 주는 도구)에 Tron 없음"],
    ["RLUSD · Ethereum",
     f"{badge('예')} 프록시 {a('0x8292Bb45bf1Ee4d140127049757C2E0fF06317eD')} — Ripple 주소 문서(ERC-20 주소로 적힌 {a('0x9747a0d261c2d56eb93f542068e5d1e23170fa9e')}는 그 프록시의 구현)",
     f"ERC-3009 아니오(ABI에 없음) · ERC-2612 예({c('permit')}·{c('DOMAIN_SEPARATOR')}) · {c('transfer')} bool 반환",
     f"프록시 EIP-1967(UUPS — {c('upgradeToAndCall')}, {c('UPGRADER_ROLE')}) 구현 {c('StablecoinUpgradeableV2')} · {c('pause')}·{c('pauseAccounts')}(계정 멈춤)·{c('clawback')} 있음 · decimals 18",
     f"Dfns: 문서에 RLUSD 없음 · Fireblocks: 목록에 {c('RLUSD_B6QT1TZK_1LW4')}",
     f"Ethereum Sepolia 프록시 {a('0xe101FB315a64cDa9944E570a7bFfaFE60b994b1D')} — Ripple 문서"],
    ["RLUSD · Solana", f"{badge('아니오')} Ripple 지원 체인 문서에 Solana 없음", NOT_QUERIED, NOT_QUERIED,
     "Dfns·Fireblocks: 문서·목록에 없음", "아니오 — Ripple 지원 체인 문서에 Solana 없음"],
    ["RLUSD · Base",
     f"{badge('예')} 프록시 {a('0x8d58c0c60b8d6b88fa98b291a646db34d0f98258')} — Ripple 주소 문서(INK·Optimism 등과 같은 주소). 발행 방식은 Ripple 글: Wormhole NTT로 <q>maintain native issuance and control of RLUSD</q>",
     f"ERC-3009 아니오 · ERC-2612 예 · {c('transfer')} bool 반환",
     f"프록시 EIP-1967(UUPS) 구현 {a('0xc2cefa895842ebc468c154ba8da1ab83c3e053b7')} {c('StablecoinUpgradeableV2')} · {c('pause')}·{c('pauseAccounts')}·{c('clawback')} · decimals 18",
     "Dfns: 문서에 RLUSD 없음 · Fireblocks: 목록의 Base에 RLUSD 없음",
     "확인 못 함 — Ripple 문서는 <q>On each supported blockchain, RLUSD is available on both a Mainnet and a Testnet</q>라고 적지만 Base 테스트넷 주소는 문서에 없음. 메인넷과 같은 주소의 Base Sepolia 조회: 코드 없음"],
    ["RLUSD · Tron", f"{badge('아니오')} Ripple 지원 체인 문서에 Tron 없음", NOT_QUERIED, NOT_QUERIED,
     "Dfns·Fireblocks: 문서·목록에 없음", "아니오 — Ripple 지원 체인 문서에 Tron 없음"],
]
S.append(f"""  <section id="matrix">
    <h2>자산 × 체인 — 칸별 근거</h2>
    <p class="meta">체인 조회 2026-12-10 04:54~05:15 UTC(Ethereum·Base·Sepolia·Base Sepolia·Solana 공개 RPC, TronGrid 공개 API), ABI는 Sourcify의 검증된 소스. 주소는 앞뒤 5자 — 전체는 마우스를 올리거나 아래 발행사 출처의 주소 목록.</p>
{table(["자산 · 체인", "발행사 직접 발행", "토큰 표준", "토큰 특이점", "벤더 공개 문서", "발행사 테스트넷 토큰"], ROWS)}
{ul([
    f"표준 열의 근거: EVM은 Sourcify 검증 소스의 ABI 함수 이름과 {c('eth_call')} 조회({c('DOMAIN_SEPARATOR()')}·{c('nonces')}·{c('authorizationState')}·{c('transfer(…, 0)')}), Solana는 mint 계정 {c('getAccountInfo')}, Tron은 TronGrid {c('getcontract')}의 ABI와 {c('triggerconstantcontract')} 조회.",
    f"{c('transfer')} 반환값: 0을 보내는 {c('eth_call')} 결과 — USDC·JPYC·RLUSD는 32바이트 true, USDT(Ethereum)는 빈 값. USDT(Tron)는 TronGrid {c('triggerconstantcontract')}로 0을 보내는 조회 — 32바이트 0(false).",
    f"벤더 열: Dfns는 지원 네트워크 문서(Tier 1 표)와 문서 전체에서 토큰 이름을 찾은 결과, Fireblocks는 공개 지원 자산 페이지의 자산 목록(이 페이지 목록에 없으면 '없음' — API의 자산 목록은 보지 않음).",
])}
  </section>""")

S.append(f"""  <section id="chains">
    <h2>체인 기능 — 체인마다 한 번</h2>
{table(["체인", "EIP-7702", "ERC-4337 EntryPoint", "수수료·자원"], [
    ["Ethereum", f"예 — Pectra 2025-05-07 10:05:11 UTC(epoch 364032). Sepolia 2025-03-05 07:29 UTC(epoch 222464)",
     f"v0.7 {a(EP_V07)}·v0.8 {a(EP_V08)} 둘 다 코드 있음(메인넷·Sepolia {c('eth_getCode')} 16035·21738바이트)",
     "ETH로 수수료"],
    ["Base", f"예 — Isthmus 2025-05-09 16:00:01 UTC. Base Sepolia 2025-04-17 16:00:00 UTC",
     "v0.7·v0.8 둘 다 코드 있음(메인넷·Base Sepolia, 같은 바이트 수)", "ETH로 수수료"],
    ["Solana", "EVM 표준 — Solana는 EVM 체인이 아님", "EVM 표준 — Solana는 EVM 체인이 아님",
     f"수수료 내는 계정은 거래의 첫 서명자: <q>The fee payer is always the first signer. It does not have to be the person moving the money.</q> 토큰은 ATA — {ln('solana-ata.html', 'Solana 토큰 계정(ATA)')}"],
    ["Tron", "확인 못 함 — 받아 둔 Tron 개발자 문서 네 쪽(아래 출처)에 언급 없음",
     "확인 못 함 — 같은 네 쪽에 EntryPoint 언급 없음. EIP-4337은 이더리움 설계와 견주는 문장에만 나옴: <q>If your existing Ethereum design uses a relayer (GSN) or paymaster (EIP-4337) to subsidize users, consume_user_resource_percent = 0 provides a contract-level subsidy on TRON.</q>",
     f"자원은 Bandwidth·Energy·TRON Power, <q>Smart contract calls additionally consume Energy.</q> 위임: <q>An account can delegate its earned Bandwidth or Energy to another account through DelegateResourceContract</q>(Stake 2.0, 2023-04-07부터). Energy 분담은 컨트랙트의 {c('consume_user_resource_percent')}(USDT는 30)"],
])}
{ul([
    f"출처: {ln(PECTRA, 'Pectra mainnet')} · {ln(PECTRA_TEST, 'Pectra testnet')} · {ln(ISTHMUS, 'Base Isthmus')} · {ln(EP07, 'EntryPoint v0.7')} · {ln(EP08, 'EntryPoint v0.8')} · {ln(SOL_FEE, 'Solana fee sponsorship')} · {ln(TRON_RES, 'Tron resource model')} · {ln(TRON_DELEG, 'Tron bandwidth and energy')} · {ln(TRON_STAKE, 'Tron Stake 2.0')} · {ln(TRON_PAY, 'Tron paying for resources')}(2026-12-10 확인).",
])}
  </section>""")

S.append(f"""  <section id="vendors">
    <h2>벤더 공개 문서</h2>
    <p class="meta">공개 문서·페이지만(2026-12-10). 벤더 API·sandbox는 부르지 않았다.</p>
{table(["", "Ethereum", "Solana", "Base", "Tron"], [
    ["Dfns 체인", "Tier 1 · ERC-20", "Tier 1 · SPL, SPL2022", "Tier 1 · ERC-20", "Tier 1 · TRC-10, TRC-20"],
    ["Dfns 토큰 이름", "USDC·USDT(Travel Rule 표)", "USDC·USDT(Travel Rule 표)", "USDC·USDT(Travel Rule 표)", "Travel Rule 표는 TRX만, TRON 문서에 USDT"],
    ["Fireblocks 자산 목록", f"{c('USDC')}·{c('USDT_ERC20')}·{c('RLUSD_B6QT1TZK_1LW4')}", f"{c('SOL_USDC_PTHX')}·{c('SOL_USDT_EWAY')}",
     f"{c('USDC_BASECHAIN_ETH_5I5C')}", f"{c('TRX_USDT_S2UZ')}·{c('TRX_USDC_6NU3')}"],
    ["Dfns 수수료 대납", "Fee Sponsor 지원(EIP-7702 방식)", "Fee Sponsor 지원", "Fee Sponsor 지원(EIP-7702 방식)", "Fee Sponsor 없음 — 자원 위임"],
    ["Fireblocks 수수료 대납", "Gas Station · Gasless(EIP-7702)는 지원 EVM 체인 목록에 따름 — 그 목록은 확인 못 함", "Gasless(fee payer, SPL)", "Gas Station · Gasless(EIP-7702)는 지원 EVM 체인 목록에 따름 — 그 목록은 확인 못 함", "Gas Station"],
    ["Fireblocks 테스트넷 목록", f"Sepolia {c('USDC_ETH_TEST5_0GER')}", f"Devnet {c('SOL_USDC_JKVK')}", f"Base Sepolia {c('USDC_BASECHAIN_ETH_TEST5_8SH8')}", f"Shasta {c('TRX_USDC_SKL5')}"],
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
    f"Circle: {ln(CIRCLE, 'USDC Contract Addresses')} <q>The following sections link to the contracts for USDC on every supported mainnet and testnet blockchain.</q>(메인넷·테스트넷 표에 Tron 없음) · {ln(CIRCLE_TRON, 'Tron 중단 글')}(2024-02-21) <q>Effective immediately we will no longer mint USDC on TRON.</q> · {ln(CIRCLE_BASE, 'Base 글')} <q>Bridged USDC (USDbC) is not issued by Circle</q>",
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
open(sys.argv[1], "w").write(add_nav(PAGE, "asset-chain.html", explain_html=FRAG))
