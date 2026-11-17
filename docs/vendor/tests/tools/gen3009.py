import os, sys
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/seqlib.py").read())

S = []

S.append(section(
    "dfns-outside", "Dfns — 바깥 relayer가 제출", "00:17 UTC, 0.01 USDC",
    ["시험 코드", "Dfns", "바깥 relayer", "USDC", "입금 지갑", "옴니버스 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "입금 지갑 Eip712 서명 요청"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "바깥 relayer", "서명 전달"),
        ("msg", "바깥 relayer", "USDC", "transferWithAuthorization"),
        ("msg", "입금 지갑", "옴니버스 지갑", "0.01 USDC"),
        ("note", "Dfns", "옴니버스 지갑", ["이력: 입금 지갑 Out, 옴니버스 In", "웹훅: detected Out, detected In"]),
    ],
    "Dfns 입금 지갑 서명 뒤 바깥 relayer가 제출",
    [
        "서명은 요청 뒤 0.2초에 <code>Signed</code>. 거래 status 0x1, 블록 12072967.",
        "지갑 이력은 이동마다 한 줄. <code>from</code>은 입금 지갑(relayer 아님), <code>index</code>는 체인 logIndex(192).",
        "입금 지갑의 전송·거래 목록은 0건, 키 서명 목록에 <code>Signed</code> 한 줄.",
        "입금 지갑 쪽 웹훅은 <code>wallet.blockchainevent.detected</code>(<code>Out</code>)뿐이었다. "
        "<code>detected</code>의 <code>date</code>는 블록 뒤 약 54~60초.",
        "웹훅 수신은 사건 시각 뒤 0.1초~약 3분 30초, 차례도 섞였다(<code>signed</code>가 <code>requested</code>보다 먼저 옴).",
    ],
))

S.append(section(
    "dfns-batch", "Dfns — 같은 조직 relayer 지갑이 서명 셋을 묶어 제출",
    "00:17 UTC, A 0.011 · B 0.012 · C 1000 USDC(C는 잔고 초과)",
    ["시험 코드", "Dfns", "Multicall3", "USDC", "입금 지갑", "옴니버스 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "서명 A·B·C 요청"),
        ("back", "Dfns", "시험 코드", "Signed ×3"),
        ("msg", "시험 코드", "Dfns", "relayer 지갑으로 Broadcast"),
        ("sig", "Dfns", ["relayer 지갑 키: 거래"]),
        ("msg", "Dfns", "Multicall3", "거래 제출: aggregate3(allowFailure true)"),
        ("msg", "Multicall3", "USDC", "transferWithAuthorization A·B·C"),
        ("fail", "USDC", "Multicall3", "C 잔고 초과로 실패"),
        ("msg", "입금 지갑", "옴니버스 지갑", "A 0.011, B 0.012"),
        ("back", "Multicall3", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("note", "Dfns", "옴니버스 지갑", ["이력·detected는 A·B만, C는 없음"]),
    ],
    "Dfns relayer 지갑이 서명 셋을 Multicall3로 묶어 제출, 한 건 실패",
    [
        "Multicall3는 여러 호출을 거래 하나로 실행하는 컨트랙트. 세 호출 모두 <code>allowFailure</code> true라 C만 실패하고 A·B는 옮겨졌다.",
        "거래 <code>Confirmed</code>, status 0x1, 블록 12072970. C는 로그가 하나도 없었다.",
        "C는 웹훅에 서명 사건만 왔고 <code>detected</code>는 없었다.",
        "relayer 지갑 이력엔 이 거래 줄이 없었다. relayer 웹훅은 <code>wallet.transaction.requested</code>·<code>broadcasted</code>·<code>confirmed</code>.",
        "입금 지갑 <code>Out</code> 101·103, 옴니버스 <code>In</code> 101·103 — 앞 경우와 같은 모양.",
    ],
))

S.append(section(
    "dfns-sponsor", "Dfns — ETH 없는 relayer 지갑, Fee Sponsor 대납",
    "00:38 UTC, 0.003 · 0.004 USDC, relayer 지갑은 새로 만든 지갑(ETH 0)",
    ["시험 코드", "Dfns", "대납자 지갑", "relayer 지갑", "USDC", "입금 지갑", "옴니버스 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "서명 둘 요청"),
        ("back", "Dfns", "시험 코드", "Signed ×2"),
        ("msg", "시험 코드", "Dfns", "UserOperations + feeSponsorId"),
        ("sig", "Dfns", ["relayer 지갑 키: 위임", "대납자 지갑 키: 거래"]),
        ("msg", "Dfns", "대납자 지갑", "거래 제출(type 4)"),
        ("msg", "대납자 지갑", "relayer 지갑", "relayer 위임, 두 호출 실행"),
        ("msg", "relayer 지갑", "USDC", "transferWithAuthorization ×2"),
        ("msg", "입금 지갑", "옴니버스 지갑", "0.003, 0.004"),
        ("back", "대납자 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("note", "relayer 지갑", "옴니버스 지갑", ["relayer 지갑 ETH 0 그대로"]),
    ],
    "Dfns Fee Sponsor 대납으로 ETH 없는 relayer 지갑이 3009 집금 제출",
    [
        "<code>Confirmed</code>, status 0x1, 블록 12073069.",
        "체인에선 대납자 지갑이 type 4 거래로 냈다. to = relayer 지갑, <code>authorizationList</code> 하나.",
        "relayer 지갑은 코드 <code>0xef0100…</code>(위임), nonce 0 → 1, ETH 0 그대로. 입금 지갑은 코드 <code>0x</code>·nonce 0 그대로.",
        "gasUsed 688924, Dfns 거래 <code>fee</code> \"688924000000000\".",
        "Dfns엔 relayer 지갑 거래 하나와 대납자 키 서명 하나(<code>externalId</code> \"&lt;거래 id&gt;/sponsor-fee\").",
        "Multicall3 없이 relayer 지갑이 두 호출을 직접 실행했다.",
        "이력·<code>detected</code>는 앞과 같은 모양. 웹훅 수신은 약 20초~2분 10초 뒤, <code>confirmed</code>가 <code>broadcasted</code>보다 먼저 왔다.",
    ],
))

S.append(section(
    "fb-blocked", "Fireblocks — 입금 vault 서명, 정책에 막힘",
    "00:13~00:30 UTC 사이, 공용 정책 규칙 추가 전",
    ["시험 코드", "Fireblocks", "입금 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "TYPED_MESSAGE(3009)"),
        ("note", "Fireblocks", "입금 vault", ["PENDING_ENRICHMENT", "→ BLOCKED"]),
        ("fail", "Fireblocks", "시험 코드", "BLOCKED_BY_POLICY"),
    ],
    "Fireblocks 입금 vault 서명이 공용 정책에 막힘",
    [
        "<code>TYPED_MESSAGE</code> 허용 규칙 셋의 출발 vault에 새 입금 vault가 없었다.",
        "웹훅은 <code>transaction.created</code> 1건, <code>status.updated</code> 2건(PENDING_ENRICHMENT·BLOCKED).",
        "workspace 관리자가 입금 vault 둘의 <code>TYPED_MESSAGE</code> 허용 규칙을 게시한 뒤 01:58부터 다시 했다. 막힌 서명 거래는 그 뒤에도 <code>BLOCKED</code>로 남았다.",
    ],
))

S.append(section(
    "fb-outside", "Fireblocks — 입금 vault 서명, 바깥 relayer가 제출", "01:58 UTC, 0.01 USDC",
    ["시험 코드", "Fireblocks", "바깥 relayer", "USDC", "입금 vault", "옴니버스 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "입금 vault TYPED_MESSAGE"),
        ("note", "Fireblocks", "Fireblocks", ["정책 규칙 통과"]),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", "바깥 relayer", "서명 전달"),
        ("msg", "바깥 relayer", "USDC", "transferWithAuthorization"),
        ("msg", "입금 vault", "옴니버스 vault", "0.01 USDC"),
        ("note", "Fireblocks", "옴니버스 vault", ["옴니버스 vault에 들어온 TRANSFER 하나", "입금 vault 출금 거래는 없음"]),
    ],
    "Fireblocks 입금 vault 서명 뒤 바깥 relayer가 제출",
    [
        "서명은 요청 뒤 약 4초에 <code>COMPLETED</code>. 거래 status 0x1, 블록 12073467.",
        "입금 vault 출발 목록엔 <code>TYPED_MESSAGE</code>만 있고 출금 거래·알림은 없었다. 잔고는 체인과 같게 줄었다.",
        "서명 거래 응답은 <code>destination.type</code> <code>UNKNOWN</code>, <code>destinationAddress</code> \"\", <code>amountInfo</code> {}.",
        "옴니버스 vault 들어온 <code>TRANSFER</code>는 블록 뒤 약 27초에 생겼다. <code>source.type</code> <code>UNKNOWN</code>, "
        "<code>sourceAddress</code>는 입금 vault 주소(같은 workspace vault로 알아보지 않음), <code>blockchainIndex</code> \"145\" = logIndex.",
        "<code>notBroadcastByFireblocks</code> 칸은 어느 응답에도 없었다.",
    ],
))

S.append(section(
    "fb-batch", "Fireblocks — 입금 vault 서명 셋, 같은 workspace relayer vault가 묶어 제출",
    "01:59 UTC, A 0.011 · B 0.012 · C 1000 USDC(C는 잔고 초과)",
    ["시험 코드", "Fireblocks", "Multicall3", "USDC", "입금 vault", "옴니버스 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "TYPED_MESSAGE A·B·C"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED ×3"),
        ("msg", "시험 코드", "Fireblocks", "relayer vault CONTRACT_CALL"),
        ("sig", "Fireblocks", ["relayer vault 키: 거래"]),
        ("msg", "Fireblocks", "Multicall3", "거래 제출: aggregate3(allowFailure true)"),
        ("msg", "Multicall3", "USDC", "transferWithAuthorization A·B·C"),
        ("fail", "USDC", "Multicall3", "C 잔고 초과로 실패"),
        ("msg", "입금 vault", "옴니버스 vault", "A 0.011, B 0.012"),
        ("back", "Multicall3", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("note", "Fireblocks", "옴니버스 vault", ["이동은 relayer vault 거래 networkRecords에만"]),
    ],
    "Fireblocks relayer vault가 입금 vault 서명 셋을 묶어 제출, 한 건 실패",
    [
        "status 0x1, 블록 12073471. C는 로그가 없었다.",
        "txHash로 찾은 거래는 relayer vault <code>CONTRACT_CALL</code> 하나. 옴니버스 vault 들어온 거래도, 입금 vault 출금 거래도 없었다(블록 뒤 약 8분까지 조회).",
        "<code>networkRecords</code> 5개 — 이동마다 \"입금 vault → <code>ONE_TIME_ADDRESS</code>(옴니버스 주소)\" 한 줄과 "
        "\"<code>UNKNOWN</code> → 옴니버스 vault\" 한 줄, 그리고 relayer vault → Multicall3 ETH 0.",
        "두 줄을 잇는 칸, <code>sourceAddress</code>, logIndex 칸은 없었다.",
        "웹훅 <code>networkRecords</code>는 BROADCASTING·CONFIRMING 때 1개, "
        "<code>transaction.network_records.processing_completed</code>·COMPLETED 때 5개.",
    ],
))

S.append(section(
    "fb-dfns-sign", "Fireblocks — relayer vault가 Dfns 입금 지갑 서명 셋을 묶어 제출",
    "00:22 UTC, A 0.013 · B 0.014 · C 1000 USDC(C는 잔고 초과), Fireblocks 입금 vault 서명이 막혀 있던 때",
    ["시험 코드", "Dfns", "Fireblocks", "Multicall3", "USDC", "입금 지갑", "옴니버스 vault"],
    [
        ("msg", "시험 코드", "Dfns", "서명 A·B·C 요청"),
        ("back", "Dfns", "시험 코드", "Signed ×3"),
        ("msg", "시험 코드", "Fireblocks", "relayer vault CONTRACT_CALL"),
        ("sig", "Fireblocks", ["relayer vault 키: 거래"]),
        ("msg", "Fireblocks", "Multicall3", "거래 제출: aggregate3(allowFailure true)"),
        ("msg", "Multicall3", "USDC", "transferWithAuthorization A·B·C"),
        ("fail", "USDC", "Multicall3", "C 잔고 초과로 실패"),
        ("msg", "입금 지갑", "옴니버스 vault", "A 0.013, B 0.014"),
        ("back", "Multicall3", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("note", "Fireblocks", "옴니버스 vault", ["이동은 relayer vault 거래 networkRecords에만"]),
    ],
    "Fireblocks relayer vault가 Dfns 입금 지갑 서명 셋을 묶어 Fireblocks 옴니버스로 제출",
    [
        "<code>COMPLETED</code>, status 0x1, 블록 12072994. C는 로그가 없었다.",
        "txHash로 찾은 거래는 relayer vault <code>CONTRACT_CALL</code> 하나. 옴니버스 vault 들어온 거래·알림은 없었다(블록 뒤 약 7분 30초까지 조회).",
        "<code>networkRecords</code> 3개 — <code>UNKNOWN</code>(\"External\") → 옴니버스 vault 0.014, 같은 모양 0.013, relayer vault → Multicall3 ETH 0. 보낸 주소·logIndex 칸은 없었다.",
        "거래 응답의 <code>contractCallDecodedData</code>엔 우리가 보낸 입금 주소·금액·nonce가 있지만, 어느 호출이 실행됐는지는 이어 주지 않았다.",
        "<code>transaction.network_records.processing_completed</code> 웹훅은 00:30까지 오지 않았다.",
        "Dfns 쪽은 입금 지갑 <code>Out</code> 37·39와 <code>detected</code> <code>Out</code> — Dfns relayer가 냈을 때와 같은 모양.",
    ],
))

S.append(section(
    "fb-gasless", "Fireblocks — ETH 없는 relayer vault, gasless 대납",
    "00:38~00:42 UTC, 0.002 · 0.0025 USDC, 서명은 Dfns 입금 지갑. relayer vault = 집금을 부르는 vault(전날 시험에서 이미 위임됨, ETH 0), 대납 vault(relay vault) = Fireblocks가 가스를 내게 하는 같은 workspace vault",
    ["시험 코드", "Fireblocks", "대납 vault", "relayer vault", "Multicall3", "USDC", "입금 지갑", "옴니버스 vault"],
    [
        ("msg", "시험 코드", "Fireblocks", "CONTRACT_CALL, useGasless"),
        ("sig", "Fireblocks", ["대납 vault 거래 만듦", "대납 vault 키: 거래"]),
        ("msg", "Fireblocks", "대납 vault", "거래 제출"),
        ("msg", "대납 vault", "relayer vault", "type 2 거래"),
        ("msg", "relayer vault", "Multicall3", "aggregate3(allowFailure true)"),
        ("msg", "Multicall3", "USDC", "transferWithAuthorization ×2"),
        ("msg", "입금 지갑", "옴니버스 vault", "0.002, 0.0025"),
        ("back", "대납 vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("note", "relayer vault", "옴니버스 vault", ["relayer vault ETH 0 그대로"]),
    ],
    "Fireblocks gasless로 ETH 없는 relayer vault가 3009 집금 제출",
    [
        "<code>COMPLETED</code>, status 0x1, 블록 12073077. 체인에선 relay vault가 냈고 to = relayer vault.",
        "relayer vault는 앞뒤 ETH 0·nonce 1·코드 그대로. 입금 지갑은 코드 <code>0x</code>·nonce 0 그대로.",
        "같은 txHash로 거래 둘 — 우리가 낸 <code>CONTRACT_CALL</code>(<code>networkRecords</code>는 relayer vault → Multicall3 ETH 0 하나), "
        "Fireblocks가 만든 relay vault <code>CONTRACT_CALL</code>(<code>externalTxId</code> = 우리 거래 id).",
        "USDC 이동은 relay vault 거래의 <code>networkRecords</code>에만 있었다(<code>UNKNOWN</code> → 옴니버스 vault 0.0025·0.002). 옴니버스 vault 들어온 거래는 없었다.",
        "대납 표시는 조회마다 달랐다. txHash 목록 조회엔 <code>gaslessInfo</code>·<code>feeInfo.paidByRelay</code> true가 있고, 단건 조회엔 <code>gaslessInfo</code>가 없었다. <code>useGasless</code> 칸은 둘 다 없었다.",
        "Dfns 쪽은 입금 지갑 <code>Out</code> 111·113.",
    ],
))

TOKENS = """    <section id="tokens">
      <h2>토큰별 3009 함수</h2>
      <p class="meta">테스트넷은 2026-11-06 체인에서 함수·도메인 읽기, 운영은 같은 날 공개 검증 소스 읽기(체인 호출 없음)</p>
      <div class="scroll">
        <table>
          <thead><tr><th>토큰</th><th>3009</th><th>permit</th><th>본 방법</th></tr></thead>
          <tbody>
            <tr><td>USDC 운영(Ethereum·Base)</td><td>있음</td><td>있음</td><td>검증 소스</td></tr>
            <tr><td>USDC 테스트넷(Ethereum Sepolia·Base Sepolia)</td><td>있음</td><td>있음</td><td>체인 읽기, 도메인 \"USDC\"·\"2\"</td></tr>
            <tr><td>JPYC 운영(Ethereum)</td><td>있음</td><td>있음</td><td>검증 소스</td></tr>
            <tr><td>RLUSD 운영(Ethereum·Base)</td><td>없음</td><td>있음</td><td>검증 소스</td></tr>
            <tr><td>USDT 운영(Ethereum)</td><td>없음</td><td>없음</td><td>검증 소스 — 확인한 Ethereum USDT 소스에 두 함수가 없음, 다른 체인은 보지 않음</td></tr>
            <tr><td>KRWK 테스트넷(Ethereum Sepolia·Base Sepolia)</td><td>없음</td><td>있음</td><td>체인 읽기, <code>authorizationState</code> 호출은 되돌려짐</td></tr>
            <tr><td>KRWK 운영</td><td>운영 토큰이 아직 없음</td><td>운영 토큰이 아직 없음</td><td>테스트넷 KRWK는 시험용으로 만든 것</td></tr>
          </tbody>
        </table>
      </div>
    </section>"""

PAGE = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ERC-3009 시험</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="page">
  <header>
    <p><a href="index.html">목차</a></p>
    <h1>ERC-3009 시험</h1>
    <p class="meta">2026-11-06, Ethereum Sepolia, USDC 테스트넷(소수점 6자리), Dfns SaaS sandbox · Fireblocks 테스트넷 workspace</p>
    <p>입금 주소가 <code>TransferWithAuthorization</code>(EIP-712)에 서명하고, relayer가 <code>transferWithAuthorization</code>으로 제출해 옴니버스로 옮긴다.
      서명은 <code>validAfter</code> 0, <code>validBefore</code> 서명 + 1시간, <code>nonce</code> 무작위.</p>
  </header>
  <main>
{chr(10).join(S)}
{TOKENS}
  </main>
</div>
</body>
</html>
"""

open(sys.argv[1], "w").write(add_nav(PAGE, "erc3009.html", "explain-erc3009.html"))
