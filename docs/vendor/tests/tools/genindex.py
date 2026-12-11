# index.html: 문서 카드 목록(bank-service 다이어그램 목차 모양). 설명은 옛 목록 글 그대로.
import os, re, sys
D = os.path.dirname(os.path.abspath(__file__))
exec(open(D + "/seqlib.py").read())  # DOCS
exec(open(D + "/ui_assets.py").read())
T = sys.argv[1]  # 저장소 docs/vendor/tests (문서 절 수를 읽음)
DESC = {
    "asset-chain.html": "USDC·USDT·JPYC·RLUSD × Ethereum·Solana·Base·Tron — 발행 여부, 토큰 표준·특이점, 체인 기능, 벤더 공개 문서(실험 없이 문서·체인 조회)",
    "aa.html": "EOA 규칙·AA·ERC-4337과 EIP-7702 비교, 먼저 읽기",
    "erc3009.html": "입금 주소가 이동 허락에 서명하고 다른 주소가 제출하는 집금",
    "erc2612.html": "permit 서명 뒤 다른 주소가 가져가는 집금",
    "token-collection.html": "자체 Permit2·Multicall3·ETH 채우기, 토큰 호환, Gas Station 자동 충전 시험, 벤더에서 보인 모양",
    "eip7702.html": "일반 주소에 계약 코드를 위임해 쓰는 대납·묶음 송금",
    "erc4337.html": "스마트 계정의 userOp를 번들러·EntryPoint로 실행",
    "tx-signing.html": "체인 거래 서명과 EIP-712 서명의 차이, 집금에서 두 서명이 이어지는 순서",
    "eip712.html": "서명 내용을 보고 승인·거절: Fireblocks Co-Signer 콜백, Dfns 승인 정책",
    "solana-ata.html": "지갑 주소와 토큰 계정(ATA), ATA 없는 주소로 보내고 받기, 수수료 대납, durable nonce(동시 송금·취소·blockhash 만료·승인 대기): Fireblocks·Dfns·devnet 시뮬레이션",
}
GROUPS = [
    ("자산·체인", ["asset-chain.html"]),
    ("Account Abstraction", ["aa.html", "eip7702.html", "erc4337.html"]),
    ("토큰 서명으로 집금 (AA 없이)", ["erc3009.html", "erc2612.html", "token-collection.html"]),
    ("서명 통제", ["tx-signing.html", "eip712.html"]),
    ("Solana", ["solana-ata.html"]),
]
names = dict(DOCS)
assert sorted(f for _, fs in GROUPS for f in fs) == sorted(names), "문서 빠짐"

def card(f):
    s = open(f"{T}/{f}").read()
    h1 = re.search(r"<h1>(.*?)</h1>", s).group(1)
    def count(pid):
        m = re.search(rf'<div class="part" id="{pid}"[^>]*>(.*?)\n  </div>\n', s, re.S)
        return len(re.findall(r"<section id=", m.group(1))) if m else 0
    e, t = count("part-explain"), count("part-test")
    typ = '<span class="type explain">설명</span>' if not t else '<span class="type">설명 · 시험</span>' if e else '<span class="type">시험</span>'
    parts = " · ".join(x for x in [f"설명 {e}절" if e else "", f"시험 {t}절" if t else ""] if x)
    return (f'      <li class="card">\n        <h3><a href="{f}">{h1}</a></h3>\n        {typ}\n'
            f'        <p class="d">{DESC[f]}</p>\n        <p class="meta">{parts}</p>\n      </li>')

groups = "\n".join(
    f'  <section class="group">\n    <div class="group-head"><h2>{g}</h2></div>\n    <ul class="pages">\n'
    + "\n".join(card(f) for f in fs) + "\n    </ul>\n  </section>"
    for g, fs in GROUPS
)
links = "".join(f'\n      <a href="{f}"' + (' aria-current="page"' if f == "index.html" else "") + f">{n}</a>"
                for f, n in [("index.html", "목차")] + DOCS)
PAGE = f"""<!doctype html>
<html lang="ko" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>체인 기술 검토</title>
{UI_HEAD}
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="page">
  <header>
    <div class="tools">
    <a class="home" href="../../share/index.html">← DAW-BCM 문서</a>
    <nav class="nav" aria-label="문서">{links}
    </nav>
    </div>
    <div class="eyebrow">daw-bcm · 체인 기술 검토</div>
    <h1>체인 기술 검토</h1>
    <p class="meta">표준 설명, Dfns·Fireblocks 직접 시험, 자산·체인 가능 여부</p>
    <p class="meta">Dfns·Fireblocks 직접 시험, 2026-11-02 ~ 12-09, 테스트넷</p>
  </header>
  <main>
{groups}
  </main>
</div>
{UI_BODY}
</body>
</html>
"""
open(sys.argv[2], "w").write(PAGE)
