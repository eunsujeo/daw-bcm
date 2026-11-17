# token-collection.html: 설명(explain-token-collection.html) + 시험(Gas Station 셋, 벤더에서 보인 모양).
import os, re, sys
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/seqlib.py").read())
D = os.path.dirname(os.path.abspath(__file__))

S = []
S.append(section(
    "fb-gas-off", "Fireblocks Gas Station — 자동 충전 없이 만든 vault",
    "2026-11-06, Ethereum Sepolia, 탱크 = 같은 workspace vault",
    ["시험 코드", "Fireblocks", "입금 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "GET /v1/gas_station"),
        ("back", "Fireblocks", "시험 코드", "gasThreshold 0.005, gasCap 0.01"),
        ("note", "Fireblocks", "입금 vault", ["autoFuel 없이 만든 입금 vault 둘", "USDC 입금 뒤 약 25분 ETH 0"]),
    ],
    "Fireblocks Gas Station: autoFuel 없이 만든 vault는 충전되지 않음",
    [
        "Gas Station 설정: <code>gasThreshold</code> \"0.005\", <code>gasCap</code> \"0.01\", <code>maxGasPrice</code> null.",
        "<code>autoFuel</code> 없이 만든 입금 vault 둘은 USDC 입금 뒤 약 25분까지 ETH 0이었고 자동 충전 거래가 없었다.",
    ],
))
S.append(section(
    "fb-gas-blocked", "Fireblocks Gas Station — 충전 거래가 정책에 막힘",
    "2026-11-06 00:46 UTC, <code>autoFuel</code> true로 만든 새 vault(ETH 0), USDC 0.03 입금. 공용 정책에 충전 규칙이 없던 때",
    ["시험 코드", "Fireblocks", "탱크 vault", "입금 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "USDC 0.03 TRANSFER(탱크 → 입금 vault)"),
        ("sig", "Fireblocks", ["탱크 vault 키: 거래"]),
        ("msg", "Fireblocks", "탱크 vault", "거래 제출"),
        ("msg", "탱크 vault", "입금 vault", "USDC 0.03"),
        ("note", "Fireblocks", "탱크 vault", ["입금 CONFIRMING 중 충전 거래 생김", "2초 뒤 BLOCKED_BY_POLICY"]),
        ("back", "탱크 vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "USDC COMPLETED"),
        ("note", "탱크 vault", "입금 vault", ["입금 vault ETH 0"]),
    ],
    "Fireblocks Gas Station: 충전 거래가 workspace 정책에 막힘",
    [
        "충전 거래는 입금 거래가 <code>CONFIRMING</code>인 동안 생겼다(생성 00:46:39.5Z, 입금 <code>COMPLETED</code> 00:46:42Z 전) — "
        "<code>TRANSFER</code> ETH 0.01, 탱크 → 입금 vault, <code>createdBy</code> \"gas-station\", <code>note</code> \"Gas Tank auto-fuel\".",
        "생성 2초 뒤 <code>BLOCKED</code>·<code>BLOCKED_BY_POLICY</code>, txHash 없음. 웹훅 <code>transaction.created</code>·<code>status.updated</code> 2건.",
        "00:53:59Z까지 입금 vault ETH 0, 다른 충전 거래 없음. 어느 규칙이 막았는지는 응답에 없었다.",
    ],
))
S.append(section(
    "fb-gas-ok", "Fireblocks Gas Station — 충전 뒤 보통 송금으로 집금",
    "2026-11-06 02:04~02:07 UTC, 공용 정책에 충전 규칙을 넣은 뒤, 앞 경우의 vault(ETH 0)",
    ["시험 코드", "Fireblocks", "탱크 vault", "입금 vault", "옴니버스 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "USDC 0.01 TRANSFER(탱크 → 입금 vault)"),
        ("note", "Fireblocks", "탱크 vault", ["1.75초 뒤 충전 거래 생김", "입금 거래는 아직 QUEUED"]),
        ("sig", "Fireblocks", ["탱크 vault 키: 거래"]),
        ("msg", "Fireblocks", "탱크 vault", "거래 제출"),
        ("msg", "탱크 vault", "입금 vault", "USDC 0.01"),
        ("sig", "Fireblocks", ["탱크 vault 키: 충전 거래"]),
        ("msg", "Fireblocks", "탱크 vault", "거래 제출(충전)"),
        ("msg", "탱크 vault", "입금 vault", "ETH 0.01"),
        ("back", "탱크 vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED ×2"),
        ("msg", "시험 코드", "Fireblocks", "USDC 0.04 TRANSFER(입금 → 옴니버스)"),
        ("sig", "Fireblocks", ["입금 vault 키: 거래"]),
        ("msg", "Fireblocks", "입금 vault", "거래 제출"),
        ("msg", "입금 vault", "옴니버스 vault", "USDC 0.04"),
        ("back", "입금 vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
    ],
    "Fireblocks Gas Station: 입금 뒤 자동 충전, 그 ETH로 입금 vault가 집금",
    [
        "충전 거래는 입금 거래 생성(02:04:29.4Z) 1.75초 뒤, 입금 거래가 아직 <code>QUEUED</code>일 때 생겼다. "
        "<code>TRANSFER</code> ETH 0.01, <code>createdBy</code> \"gas-station\", <code>note</code> \"Gas Tank auto-fuel\".",
        "충전 <code>COMPLETED</code> 02:05:18Z(입금 <code>COMPLETED</code> 02:05:16Z), 블록 12073497. 앞 경우에 막힌 충전 거래는 <code>BLOCKED</code> 그대로였고 다시 시도되지 않았다.",
        "집금 USDC 0.04 <code>COMPLETED</code>, 블록 12073504, <code>networkFee</code> 약 0.000043 ETH. 옴니버스 도착 목록에 <code>source</code> = 입금 vault로 1건.",
        "집금 뒤 입금 vault ETH 약 0.00996 — 기준(0.005)보다 높아 02:07Z까지 추가 충전 없음.",
    ],
))
S.append(open(D + "/test-token-vendors.html").read().rstrip("\n"))

PAGE = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AA 없이 가스 대신 내기 — 토큰 서명 방식</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="page">
  <header>
    <p><a href="index.html">목차</a></p>
    <h1>AA 없이 가스 대신 내기 — 토큰 서명 방식</h1>
    <p class="meta">2026-11-06, Ethereum Sepolia, Dfns SaaS sandbox · Fireblocks 테스트넷 workspace</p>
  </header>
  <main>
{chr(10).join(S)}
  </main>
</div>
</body>
</html>
"""
open(sys.argv[1], "w").write(add_nav(PAGE, "token-collection.html", "explain-token-collection.html"))
