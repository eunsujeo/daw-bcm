import os, sys
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/seqlib.py").read())

S.append(section(
    "dfns-outside", "Dfns — 바깥 relayer가 permit·transferFrom 제출", "00:24~00:29 UTC 사이, 0.005 USDC",
    ["시험 코드", "Dfns", "바깥 relayer", "USDC", "입금 지갑", "옴니버스 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "입금 지갑 Eip712 서명 요청(Permit)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "바깥 relayer", "서명 전달"),
        ("msg", "바깥 relayer", "USDC", "permit"),
        ("note", "USDC", "입금 지갑", ["Approval: 바깥 relayer에 0.005"]),
        ("msg", "바깥 relayer", "USDC", "transferFrom"),
        ("msg", "입금 지갑", "옴니버스 지갑", "0.005 USDC"),
        ("note", "Dfns", "옴니버스 지갑", ["이력: 입금 지갑 Out, 옴니버스 In", "permit 거래는 이력에 없음"]),
    ],
    "Dfns 입금 지갑 permit 서명 뒤 바깥 relayer가 permit과 transferFrom 제출",
    [
        "<code>permit</code> 블록 12073005, <code>transferFrom</code> 블록 12073007, 둘 다 status 0x1.",
        "<code>permit</code> 뒤 allowance 5000(0.005), <code>nonces</code> 0 → 1. <code>transferFrom</code> 뒤 allowance 0.",
        "gasUsed는 <code>permit</code> 264743, <code>transferFrom</code> 57664.",
        "지갑 이력엔 <code>transferFrom</code> 이동만 한 줄씩 — 입금 지갑 <code>Out</code>, 옴니버스 <code>In</code>, <code>from</code>은 입금 지갑, <code>index</code>는 logIndex(123).",
        "<code>permit</code> 거래(<code>Approval</code>만 있음)는 이력에도 <code>wallet.blockchainevent.detected</code>에도 없었다.",
        "입금 지갑의 전송·거래 목록은 0건, 키 서명 목록에 <code>Signed</code>(<code>Eip712</code>) 한 줄.",
    ],
))

S.append(section(
    "dfns-relayer", "Dfns — 같은 조직 relayer 지갑이 permit·transferFrom 제출", "00:24~00:29 UTC 사이, 0.006 USDC",
    ["시험 코드", "Dfns", "relayer 지갑", "USDC", "입금 지갑", "옴니버스 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "입금 지갑 Eip712 서명 요청(Permit)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "Dfns", "relayer 지갑으로 Broadcast"),
        ("sig", "Dfns", ["relayer 지갑 키: 거래"]),
        ("msg", "Dfns", "relayer 지갑", "거래 제출"),
        ("msg", "relayer 지갑", "USDC", "permit"),
        ("back", "relayer 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("msg", "시험 코드", "Dfns", "relayer 지갑으로 Broadcast"),
        ("sig", "Dfns", ["relayer 지갑 키: 거래"]),
        ("msg", "Dfns", "relayer 지갑", "거래 제출"),
        ("msg", "relayer 지갑", "USDC", "transferFrom"),
        ("msg", "입금 지갑", "옴니버스 지갑", "0.006 USDC"),
        ("back", "relayer 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("note", "Dfns", "옴니버스 지갑", ["이력: 입금 지갑 Out, 옴니버스 In"]),
    ],
    "Dfns relayer 지갑이 permit과 transferFrom을 각각 Broadcast로 제출",
    [
        "Dfns 거래 둘 <code>Confirmed</code> — 블록 12073009(<code>permit</code>), 12073014(<code>transferFrom</code>).",
        "allowance 6000 → 0, <code>nonces</code> 0 → 1. <code>permit</code> gasUsed 264755.",
        "<code>permit</code>은 relayer 지갑의 Dfns 거래로만 남았다. 입금 지갑·relayer 지갑 이동 이력엔 줄이 없었다.",
        "이동은 입금 지갑 <code>Out</code>·옴니버스 <code>In</code>(logIndex 180) — 앞 경우와 같은 모양.",
        "relayer 거래 웹훅은 <code>wallet.transaction.requested</code>·<code>broadcasted</code>·<code>confirmed</code>. "
        "수신은 0.05초~약 2분 뒤, <code>transferFrom</code>의 <code>confirmed</code>가 <code>broadcasted</code>보다 먼저 왔다.",
    ],
))

S.append(section(
    "dfns-krwk", "Dfns — KRWK permit만 실행", "00:24~00:29 UTC 사이, value 1(입금 지갑 KRWK 잔고 0)",
    ["시험 코드", "Dfns", "바깥 relayer", "KRWK", "입금 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "입금 지갑 Eip712 서명 요청(Permit)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "바깥 relayer", "서명 전달"),
        ("msg", "바깥 relayer", "KRWK", "permit"),
        ("note", "KRWK", "입금 지갑", ["Approval: 바깥 relayer에 1"]),
    ],
    "Dfns 입금 지갑 KRWK permit 서명 뒤 바깥 relayer가 permit 제출",
    [
        "블록 12073020, status 0x1. 도메인은 \"StableCoin\"·\"1\".",
        "allowance 0 → 1, <code>nonces</code> 0 → 1. 잔고 0인 주소에서도 <code>permit</code>은 됐다.",
        "<code>transferFrom</code>은 잔고가 없어 하지 않았다. Dfns 이력·<code>detected</code>엔 아무 줄도 없었다.",
    ],
))

S.append(section(
    "fb-outside", "Fireblocks — 입금 vault 서명, 바깥 relayer가 permit·transferFrom 제출",
    "01:58~02:10 UTC 사이(공용 정책 규칙 게시 뒤), 0.005 USDC",
    ["시험 코드", "Fireblocks", "바깥 relayer", "USDC", "입금 vault", "옴니버스 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "입금 vault TYPED_MESSAGE(Permit)"),
        ("note", "Fireblocks", "Fireblocks", ["정책 규칙 통과"]),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", "바깥 relayer", "서명 전달"),
        ("msg", "바깥 relayer", "USDC", "permit"),
        ("msg", "바깥 relayer", "USDC", "transferFrom"),
        ("msg", "입금 vault", "옴니버스 vault", "0.005 USDC"),
        ("note", "Fireblocks", "옴니버스 vault", ["옴니버스 vault에 들어온 TRANSFER 하나", "permit 거래는 기록 없음"]),
    ],
    "Fireblocks 입금 vault permit 서명 뒤 바깥 relayer가 permit과 transferFrom 제출",
    [
        "<code>permit</code> 블록 12073478, <code>transferFrom</code> 블록 12073479, 둘 다 status 0x1.",
        "allowance 0 → 5000 → 0, <code>nonces</code> 0 → 1.",
        "<code>permit</code> txHash로 찾은 Fireblocks 거래는 0건.",
        "<code>transferFrom</code>은 옴니버스 vault 들어온 <code>TRANSFER</code> 하나 — <code>source.type</code> <code>UNKNOWN</code>, "
        "<code>sourceAddress</code>는 입금 vault 주소, <code>blockchainIndex</code> \"127\". 입금 vault 출금 거래는 없었다.",
        "입금 vault 쪽 알림은 서명(<code>TYPED_MESSAGE</code>)뿐이었다.",
    ],
))

S.append(section(
    "fb-relayer", "Fireblocks — 같은 workspace relayer vault가 permit·transferFrom 제출",
    "01:58~02:10 UTC 사이, 0.006 USDC",
    ["시험 코드", "Fireblocks", "relayer vault", "USDC", "입금 vault", "옴니버스 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "입금 vault TYPED_MESSAGE(Permit)"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", "Fireblocks", "relayer vault CONTRACT_CALL"),
        ("sig", "Fireblocks", ["relayer vault 키: 거래"]),
        ("msg", "Fireblocks", "relayer vault", "거래 제출"),
        ("msg", "relayer vault", "USDC", "permit"),
        ("back", "relayer vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", "Fireblocks", "relayer vault CONTRACT_CALL"),
        ("sig", "Fireblocks", ["relayer vault 키: 거래"]),
        ("msg", "Fireblocks", "relayer vault", "거래 제출"),
        ("msg", "relayer vault", "USDC", "transferFrom"),
        ("msg", "입금 vault", "옴니버스 vault", "0.006 USDC"),
        ("back", "relayer vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("note", "Fireblocks", "옴니버스 vault", ["이동은 relayer vault 거래 networkRecords에만"]),
    ],
    "Fireblocks relayer vault가 permit과 transferFrom을 각각 CONTRACT_CALL로 제출",
    [
        "둘 다 <code>COMPLETED</code> — 블록 12073481(<code>permit</code>), 12073489(<code>transferFrom</code>). allowance 6000 → 0.",
        "<code>permit</code> 거래 <code>networkRecords</code> 3개 — <code>UNKNOWN</code> → relayer vault USDC 0, "
        "입금 vault → <code>ONE_TIME_ADDRESS</code>(relayer vault 주소) USDC 0, relayer vault → USDC 컨트랙트 ETH 0. <code>Approval</code>이 금액 0 줄로 나왔다.",
        "<code>transferFrom</code> 거래 3개 — <code>UNKNOWN</code> → 옴니버스 vault 0.006, 입금 vault → <code>ONE_TIME_ADDRESS</code>(옴니버스 주소) 0.006, relayer vault → USDC 컨트랙트 ETH 0.",
        "옴니버스 vault 들어온 거래는 없었다(<code>transferFrom</code> 블록 뒤 약 5분까지 조회).",
    ],
))

S.append(section(
    "fb-krwk", "Fireblocks — KRWK permit만 실행", "01:58~02:10 UTC 사이, value 1(입금 vault KRWK 잔고 0)",
    ["시험 코드", "Fireblocks", "바깥 relayer", "KRWK", "입금 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "입금 vault TYPED_MESSAGE(Permit)"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", "바깥 relayer", "서명 전달"),
        ("msg", "바깥 relayer", "KRWK", "permit"),
        ("note", "KRWK", "입금 vault", ["Approval: 바깥 relayer에 1"]),
    ],
    "Fireblocks 입금 vault KRWK permit 서명 뒤 바깥 relayer가 permit 제출",
    [
        "블록 12073494, status 0x1. allowance 0 → 1, <code>nonces</code> 0 → 1.",
        "txHash로 찾은 Fireblocks 거래는 0건.",
    ],
))

TOKENS = """    <section id="tokens">
      <h2>토큰별 permit 함수</h2>
      <p class="meta">테스트넷은 2026-11-06 체인에서 함수·도메인 읽기, 운영은 같은 날 공개 검증 소스 읽기(체인 호출 없음)</p>
      <div class="scroll">
        <table>
          <thead><tr><th>토큰</th><th>permit</th><th>도메인 version</th><th>본 방법</th></tr></thead>
          <tbody>
            <tr><td>USDC 운영(Ethereum·Base)</td><td>있음</td><td>"2"</td><td>검증 소스</td></tr>
            <tr><td>USDC 테스트넷(Ethereum Sepolia·Base Sepolia)</td><td>있음</td><td>"2"</td><td>체인 읽기, name "USDC", <code>DOMAIN_SEPARATOR()</code>가 다시 계산한 값과 같음</td></tr>
            <tr><td>JPYC 운영(Ethereum)</td><td>있음</td><td>"1"</td><td>검증 소스, <code>DOMAIN_SEPARATOR()</code>·<code>eip712Domain()</code> 함수는 없음</td></tr>
            <tr><td>RLUSD 운영(Ethereum·Base)</td><td>있음</td><td>"1"</td><td>검증 소스</td></tr>
            <tr><td>USDT 운영(Ethereum)</td><td>없음</td><td>도메인 함수 없음</td><td>검증 소스 — 확인한 Ethereum USDT 소스에 <code>permit</code>이 없음, 다른 체인은 보지 않음</td></tr>
            <tr><td>KRWK 테스트넷(Ethereum Sepolia·Base Sepolia)</td><td>있음</td><td>"1"</td><td>체인 읽기, name은 Ethereum Sepolia "StableCoin"·Base Sepolia "MobBaseCoin"</td></tr>
            <tr><td>KRWK 운영</td><td>운영 토큰이 아직 없음</td><td>운영 토큰이 아직 없음</td><td>테스트넷 KRWK는 시험용으로 만든 것</td></tr>
          </tbody>
        </table>
      </div>
      <p>KRWK 테스트넷의 <code>version()</code>은 문자열이 아니라 정수 1을 돌려준다. 서명 도메인의 version은 <code>eip712Domain()</code>의 "1"을 써야 <code>DOMAIN_SEPARATOR()</code>와 맞았다.</p>
    </section>"""

PAGE = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ERC-2612 시험</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="page">
  <header>
    <p><a href="index.html">목차</a></p>
    <h1>ERC-2612 시험</h1>
    <p class="meta">2026-11-06, Ethereum Sepolia, USDC·KRWK 테스트넷, Dfns SaaS sandbox · Fireblocks 테스트넷 workspace</p>
    <p>입금 주소가 <code>Permit</code>(EIP-712)에 서명하고, relayer가 <code>permit</code>으로 허용량을 받은 뒤 <code>transferFrom</code>으로 옴니버스로 옮긴다.
      이번 시험에서는 허락(<code>permit</code>)과 이동(<code>transferFrom</code>)을 두 거래로 나눠 냈다.
      서명의 spender는 제출하는 relayer, <code>nonce</code>는 서명 직전 <code>nonces(owner)</code>, <code>deadline</code>은 서명 + 1시간.</p>
  </header>
  <main>
{chr(10).join(S)}
{TOKENS}
  </main>
</div>
</body>
</html>
"""

open(sys.argv[1], "w").write(add_nav(PAGE, "erc2612.html", "explain-erc2612.html"))
