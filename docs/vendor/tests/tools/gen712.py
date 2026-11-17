import os, sys
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/seqlib.py").read())

T = "시험 코드"
FB = "Fireblocks"
CS = "Co-Signer"
CB = "콜백 서버"
R = "바깥 relayer"
D = "Dfns"
H = "사람 승인자"
P = "승인 프로그램"

S.append(section(
    "fb-3009-approve", "Fireblocks — 콜백이 3009 받는 주소를 보고 승인, 집금",
    "2026-11-06 04:01 UTC, 0.01 USDC, 입금 vault → 옴니버스",
    [T, FB, CS, CB, R, "USDC"],
    [
        ("msg", T, FB, "입금 vault TYPED_MESSAGE 3009(to = 옴니버스)"),
        ("note", T, CS, ["PENDING_ENRICHMENT → QUEUED → PENDING_SIGNATURE"]),
        ("msg", FB, CS, "서명 요청"),
        ("msg", CS, CB, "콜백 요청"),
        ("note", CB, CB, ["to = 옴니버스"]),
        ("back", CB, CS, "APPROVE"),
        ("back", FB, T, "COMPLETED, signedMessages"),
        ("msg", T, R, "서명 전달"),
        ("msg", R, "USDC", "transferWithAuthorization"),
        ("note", R, "USDC", ["입금 vault → 옴니버스 0.01"]),
        ("back", FB, T, "옴니버스 들어온 TRANSFER(출발 UNKNOWN)"),
    ],
    "Fireblocks Co-Signer 콜백이 3009 받는 주소가 옴니버스라 승인, 바깥 relayer가 제출",
    [
        "요청 04:01:30, <code>COMPLETED</code> 04:01:40. 콜백 요청은 <code>PENDING_SIGNATURE</code> 뒤 1초 안에 왔고, 콜백은 약 0.1초 뒤 APPROVE. "
        "<code>signedBy</code> = Co-Signer API user, 서명 복원 주소 = 입금 vault.",
        "콜백 본문 <code>extraParameters.rawMessageData</code>에 요청한 EIP-712 전체(domain·message·<code>primaryType</code>). 콜백은 이 <code>message.to</code>로 판단했다.",
        "Fireblocks가 푼 칸 <code>trustedEnrichment</code>: <code>messageType</code> \"TransferWithAuthorization (EIP-3009)\", <code>spender</code> = 받는 주소, "
        "<code>spenderLabel</code> \"Transfer to\", <code>amount</code> \"0.01\", 토큰 assetId, <code>permitExpiryDate</code> = <code>validBefore</code> 시각.",
        "거래 칸은 <code>amount</code> \"0.0\"·<code>amountUSD</code> 0·<code>destAddress</code> \"\". <code>capturedRuleV2</code>에 걸린 정책 규칙 전체(이름·서명자). "
        "<code>transactionSecurity</code> SKIPPED / TESTNET.",
        "거래 status 0x1, 블록 12074073. 입금 vault 출금 거래는 없고, 옴니버스 들어온 <code>TRANSFER</code> 하나(<code>sourceAddress</code> = 입금 vault 주소). 웹훅 <code>created</code>는 블록 뒤 약 26초.",
    ],
))

S.append(section(
    "fb-3009-reject", "Fireblocks — 받는 주소가 다른 주소라 콜백이 거절",
    "2026-11-06 04:02 UTC, 0.01 USDC, 입금 vault → 다른 주소",
    [T, FB, CS, CB],
    [
        ("msg", T, FB, "입금 vault TYPED_MESSAGE 3009(to = 다른 주소)"),
        ("msg", FB, CS, "서명 요청"),
        ("msg", CS, CB, "콜백 요청"),
        ("note", CB, CB, ["to ≠ 옴니버스"]),
        ("fail", CB, CS, "REJECT"),
        ("fail", FB, T, "CANCELLED / REJECTED_BY_USER"),
    ],
    "Fireblocks Co-Signer 콜백이 3009 받는 주소가 옴니버스가 아니라 거절",
    [
        "REJECT 응답 04:02:01.9, <code>CANCELLED</code> 04:02:02.9. 웹훅도 같은 상태 차례.",
        "<code>rejectedBy</code> = Co-Signer API user, <code>signedBy</code> [], <code>signedMessages</code> [], <code>txHash</code> \"\".",
        "체인 제출 없음. 입금 vault USDC 0.032 그대로.",
    ],
))

S.append(section(
    "fb-permit", "Fireblocks — permit·KRWK 서명 다섯 건",
    "2026-11-06 04:24~04:25 UTC, 서명 요청만(제출 안 함), 콜백 판단: 3009는 to, permit은 spender",
    [T, FB, CS, CB],
    [
        ("msg", T, FB, "USDC·KRWK Permit(spender = 옴니버스)"),
        ("msg", FB, CS, "서명 요청"),
        ("msg", CS, CB, "콜백 요청"),
        ("back", FB, T, "COMPLETED 둘"),
        ("msg", T, FB, "USDC·KRWK Permit(spender = 다른 주소)"),
        ("fail", FB, T, "CANCELLED / REJECTED_BY_USER 둘"),
        ("msg", T, FB, "KRWK 도메인 3009 모양(to = 옴니버스)"),
        ("back", FB, T, "COMPLETED"),
        ("note", T, CB, ["다섯 건 모두 콜백 요청이 옴"]),
    ],
    "Fireblocks Co-Signer 콜백이 USDC·KRWK permit spender로 승인·거절, KRWK 3009 모양 서명도 승인",
    [
        "Fireblocks 조회: <code>COMPLETED</code> 셋, <code>CANCELLED</code> / <code>REJECTED_BY_USER</code> 둘(<code>rejectedBy</code> = Co-Signer API user).",
        "Permit의 <code>trustedEnrichment</code>: <code>messageType</code> \"Permit (ERC-2612)\", <code>spenderLabel</code> \"Allow\", "
        "<code>spender</code> = 서명의 spender, <code>permitExpiryDate</code> = <code>deadline</code> 시각.",
        "USDC는 <code>amount</code> \"0.01\". KRWK는 value 1(소수점 18자리)이 <code>amount</code> \"0\", <code>contractAsset</code> \"sc\".",
        "KRWK 테스트넷 컨트랙트엔 3009 함수가 없는데, 그 도메인의 3009 모양 서명도 "
        "<code>messageType</code> \"TransferWithAuthorization (EIP-3009)\"·<code>spenderLabel</code> \"Transfer to\"로 풀렸다.",
    ],
))

S.append(section(
    "fb-safeop", "Fireblocks — 콜백이 SafeOp 서명 승인",
    "2026-11-03 08:22 UTC, Base Sepolia용 SafeOp(안쪽 USDC 1단위 transfer), 서명만(체인에 내지 않음)",
    [T, FB, CS, CB],
    [
        ("msg", T, FB, "TYPED_MESSAGE EIP712(SafeOp)"),
        ("msg", FB, CS, "서명 요청"),
        ("msg", CS, CB, "콜백 요청"),
        ("back", CB, CS, "APPROVE"),
        ("back", FB, T, "COMPLETED, signedMessages"),
    ],
    "Fireblocks Co-Signer 콜백이 SafeOp TYPED_MESSAGE 서명을 승인",
    [
        "생성부터 약 9초에 <code>COMPLETED</code>. 콜백은 요청을 받고 약 0.08초 뒤 APPROVE.",
        "<code>signedBy</code> = 규칙이 서명자로 지정한 API user. 서명은 SafeOp EIP-712 digest(<code>signedMessages[0].content</code>와 같음)에서 시험 vault 주소로 복원됐다.",
        "콜백 본문(08:12 요청에서 봄) <code>rawMessageData</code>에 SafeOp <code>types</code>·<code>domain</code>·<code>primaryType</code>·<code>message</code>가 요청과 같게(<code>callData</code> 포함). "
        "서명할 digest 칸은 없음. <code>requestId</code> = txId.",
        "Fireblocks가 푼 칸: <code>verifyingContractName</code> \"Safe4337Module\", <code>trustedEnrichment</code> <code>primaryType</code> SafeOp·<code>destination</code> = USDC 컨트랙트, "
        "<code>callData</code>는 bytes 그대로. <code>policyEnrichment</code>는 <code>dst</code> = USDC 컨트랙트, <code>amount</code> = uint256 최대 — 안쪽 transfer의 받는 주소·금액은 풀리지 않았다.",
        "이 SafeOp의 Safe 주인은 Dfns 키다.",
    ],
))

S.append(section(
    "fb-safeop-fail", "Fireblocks — 같은 메시지 다시, AUTHORIZATION_FAILED 두 건",
    "2026-11-03 07:43~08:12 UTC, 같은 SafeOp 시험",
    [T, FB, CS, CB],
    [
        ("msg", T, FB, "SafeOp 서명(규칙 서명자 = 시작자)"),
        ("back", FB, T, "COMPLETED"),
        ("note", T, CB, ["규칙 서명자를 콜백 API user로 바꿈"]),
        ("msg", T, FB, "같은 메시지 두 번"),
        ("back", FB, T, "곧바로 COMPLETED, 앞 서명과 같음"),
        ("msg", T, FB, "새 nonce 메시지(08:03)"),
        ("msg", FB, CS, "서명 요청"),
        ("fail", FB, T, "FAILED / AUTHORIZATION_FAILED"),
        ("msg", T, FB, "새 nonce 메시지(08:12)"),
        ("msg", FB, CS, "서명 요청"),
        ("msg", CS, CB, "콜백 요청"),
        ("note", CB, CB, ["DB 저장 실패"]),
        ("fail", FB, T, "FAILED / AUTHORIZATION_FAILED"),
    ],
    "같은 메시지는 앞 서명이 곧바로 돌아옴, 새 메시지 두 건은 AUTHORIZATION_FAILED(한 건은 콜백 서버 DB 저장 실패)",
    [
        "규칙 서명자가 시작자일 때 생성부터 약 4.5초에 <code>COMPLETED</code>, <code>signedBy</code> = 우리 API user.",
        "서명자를 바꾼 뒤 같은 메시지 두 건은 생성 응답부터 <code>COMPLETED</code>(0.2~0.4초). 서명·공개키가 앞 서명과 같고, <code>signedBy</code>도 앞 서명자.",
        "08:03 새 메시지: <code>QUEUED</code> → <code>PENDING_SIGNATURE</code> → <code>FAILED</code> / <code>AUTHORIZATION_FAILED</code>, 약 8초, <code>errorDescription</code> 없음.",
        "08:12 새 메시지: 콜백 요청이 서버에 닿았고, 서버 로그엔 DB 저장 예외. 결과 <code>FAILED</code> / <code>AUTHORIZATION_FAILED</code>.",
        "콜백 REJECT는 <code>CANCELLED</code> / <code>REJECTED_BY_USER</code>였다(3009 거절 경우).",
    ],
))

S.append(section(
    "dfns-tag-block", "Dfns — 지갑 태그 정책으로 입금 지갑 서명만 막기",
    "2026-11-06 00:44 UTC 무렵, USDC 3009 <code>Eip712</code> 서명, 정책 <code>Wallets:Sign</code> <code>AlwaysTrigger</code> <code>Block</code>, 범위 = 지갑 태그",
    [T, D],
    [
        ("msg", T, D, "태그 단 입금 지갑 서명"),
        ("fail", D, T, "412 blocked by policy"),
        ("msg", T, D, "태그 없는 입금 지갑 서명"),
        ("back", D, T, "Signed"),
        ("note", T, D, ["웹훅 policy.triggered", "본문에 EIP-712 원문"]),
    ],
    "Dfns 지갑 태그 범위 Block 정책: 태그 단 지갑 서명만 412",
    [
        "태그 단 지갑: HTTP 412, <code>details.reasons</code> \"Rule always triggered.\", 키 서명 목록에 <code>Rejected</code>. 태그 없는 지갑: <code>Signed</code>.",
        "웹훅 <code>wallet.signature.requested</code>·<code>wallet.signature.rejected</code>·<code>policy.triggered</code>. <code>policy.triggered</code> 본문에 정책 전체와 "
        "EIP-712 <code>types</code>·<code>domain</code>·<code>message</code>(from·to·value·validAfter·validBefore·nonce).",
        "같은 날 서비스 계정 승인자 <code>RequestApproval</code> 정책은 HTTP 400 \"Cannot create policy with service account approvers: feature not enabled.\"",
    ],
))

S.append(section(
    "dfns-rules", "Dfns — 금액 한도·받는 주소 규칙과 SafeOp 서명",
    "2026-11-03 05:16~05:19 UTC, Base Sepolia용 SafeOp(안쪽 USDC transfer) <code>Eip712</code> 서명, 비교로 Ethereum Sepolia Transfer API, 정책 범위 = 지갑 id, 동작 <code>Block</code>",
    [T, D, "USDC"],
    [
        ("note", T, D, ["금액 한도 0.005 USDC"]),
        ("msg", T, D, "SafeOp 서명 0.001 · 0.01"),
        ("fail", D, T, "둘 다 412"),
        ("msg", T, D, "Transfer 0.001 · 0.01"),
        ("sig", D, ["지갑 키: 거래"]),
        ("msg", D, "USDC", "거래 제출: 0.001 transfer"),
        ("back", "USDC", D, "블록에 들어감"),
        ("back", D, T, "0.001은 Confirmed"),
        ("fail", D, T, "0.01은 412"),
        ("note", T, D, ["받는 주소 허용 목록"]),
        ("msg", T, D, "SafeOp 서명 허용 · 밖 주소"),
        ("fail", D, T, "둘 다 412"),
        ("msg", T, D, "Transfer 허용 · 밖 주소"),
        ("sig", D, ["지갑 키: 거래"]),
        ("msg", D, "USDC", "거래 제출: 허용 주소로 transfer"),
        ("back", "USDC", D, "블록에 들어감"),
        ("back", D, T, "허용 주소는 Confirmed"),
        ("fail", D, T, "밖 주소는 412"),
    ],
    "Dfns 금액 한도·허용 목록 규칙: SafeOp 서명은 값과 상관없이 412, Transfer API는 값대로 갈림",
    [
        "정책 없이는 <code>Signed</code>, <code>AlwaysTrigger</code>면 412. 서명 <code>network</code>가 지갑 네트워크와 달라도(<code>BaseSepolia</code>) 지갑에 건 정책이 걸렸다.",
        "금액 한도 서명: 한도 아래·위 모두 412 \"Unable to evaluate the nominal transfer amount. Cannot evaluate the amount on a signature request.\"",
        "허용 목록 서명: 두 주소 모두 412 \"Recipient address cannot be inferred from a signature request.\"",
        "Transfer API는 값대로 갈렸다. 0.001·허용 주소는 <code>Confirmed</code>, 0.01은 \"… is at or above the nominal limit (0.005 USDC).\", 밖 주소는 \"… is not whitelisted.\"",
        "USD 한도 규칙은 서명·송금 모두 412(송금은 \"Could not get USD market price for the asset.\"). 막힌 요청은 서명·송금 목록에 <code>Rejected</code>, <code>reason</code>은 412 사유와 같은 문장.",
        "서비스 계정 승인자 <code>RequestApproval</code> 정책은 HTTP 400 \"feature not enabled\"(그때).",
    ],
))

S.append(section(
    "dfns-human", "Dfns — 사람 승인자가 승인·거절",
    "2026-11-06 04:41~04:50 UTC, 입금 지갑 태그 범위 <code>RequestApproval</code>(승인자 사람 하나, quorum 1, 만료 120분), <code>Eip712</code> 서명 여섯 건",
    [T, D, H, R, "USDC"],
    [
        ("msg", T, D, "서명 여섯 건(3009·USDC permit·KRWK permit)"),
        ("back", D, T, "Pending, approvalId"),
        ("msg", T, D, "시작자 Approved"),
        ("fail", D, T, "403"),
        ("msg", D, H, "승인 대기(EIP-712 원문)"),
        ("msg", H, D, "옴니버스 셋 Approved · 다른 주소 셋 Denied"),
        ("back", D, T, "Signed 셋 · Rejected 셋"),
        ("msg", T, R, "3009 서명 한 건"),
        ("msg", R, "USDC", "transferWithAuthorization"),
        ("note", R, "USDC", ["입금 지갑 → 옴니버스 0.005"]),
    ],
    "Dfns 승인 정책: 사람 승인자가 대시보드에서 옴니버스 셋 승인, 다른 주소 셋 거절",
    [
        "승인 객체 <code>Pending</code>, <code>decisions</code> [], <code>expirationDate</code> = 생성 + 2시간, <code>policyEvaluations</code> \"Rule always triggered.\"",
        "승인 객체·<code>policy.approval.pending</code> 웹훅에 EIP-712 <code>types</code>·<code>domain</code>·<code>message</code> 원문. 받는 주소·금액·토큰을 따로 풀어 둔 칸은 없었다.",
        "시작자(서비스 계정)의 <code>Approved</code>는 403 \"… is not allowed to approve the activity they initiated\".",
        "승인 → <code>Signed</code>, 거절 → <code>Rejected</code>·\"blocked by policy\", 서명 없음. <code>policy.approval.resolved</code> 뒤 0.04~0.23초에 <code>wallet.signature.signed</code>·<code>rejected</code>.",
        "웹훅 차례: <code>wallet.signature.requested</code> → <code>policy.triggered</code> → <code>policy.approval.pending</code> → <code>policy.approval.resolved</code> → <code>signed</code> 또는 <code>rejected</code>.",
        "3009 한 건 제출 status 0x1, 블록 12074314.",
    ],
))

S.append(section(
    "dfns-initiator", "Dfns — 서비스 계정 승인자, 요청한 계정은 승인 못 함",
    "2026-11-06 08:59~09:02 UTC, Dfns가 조직 기능을 켠 뒤, 승인자 = 요청한 서비스 계정, <code>initiatorCanApprove</code> false, 만료 2분",
    [T, D],
    [
        ("msg", T, D, "정책 만들기"),
        ("back", D, T, "200 Active"),
        ("msg", T, D, "3009 서명(to = 다른 주소)"),
        ("msg", T, D, "Denied"),
        ("back", D, T, "200, 서명 Rejected"),
        ("msg", T, D, "서명 한 건 더"),
        ("msg", T, D, "Approved"),
        ("fail", D, T, "403"),
        ("note", T, D, ["만료 뒤 Expired", "서명 Rejected"]),
    ],
    "Dfns 서비스 계정 승인자: 요청한 계정의 거절은 되고 승인은 403, 만료 뒤 Expired",
    [
        "서비스 계정 승인자 정책이 HTTP 200으로 만들어졌다(같은 요청이 전엔 400).",
        "요청한 계정의 <code>Denied</code>는 200 → 승인 객체 <code>Denied</code>, 서명 <code>Rejected</code>·\"blocked by policy\".",
        "요청한 계정의 <code>Approved</code>는 403. 그 건은 <code>expirationDate</code>(생성 + 2분) 뒤 약 20초에 승인 객체 <code>Expired</code>(<code>decisions</code> []), 서명 <code>Rejected</code>.",
        "웹훅 차례는 사람 승인 때와 같았다.",
    ],
))

S.append(section(
    "dfns-auto", "Dfns — 서비스 계정이 승인 대기 원문을 읽어 자동 결정",
    "2026-11-06 09:02~09:03 UTC, 승인자 = 요청한 서비스 계정, <code>initiatorCanApprove</code> true, 서명 여섯 건(3009·USDC permit·KRWK permit × 옴니버스·다른 주소)",
    [T, P, D, R, "USDC"],
    [
        ("msg", T, D, "Eip712 서명 여섯 건"),
        ("back", D, T, "Pending"),
        ("msg", P, D, "승인 대기 목록 읽기"),
        ("back", D, P, "requestBody.message"),
        ("note", P, P, ["to·spender"]),
        ("msg", P, D, "Approved 셋 · Denied 셋"),
        ("back", D, T, "Signed 셋 · Rejected 셋"),
        ("msg", T, R, "3009 서명 한 건"),
        ("msg", R, "USDC", "transferWithAuthorization"),
        ("note", R, "USDC", ["입금 지갑 → 옴니버스 0.001"]),
    ],
    "Dfns: 요청한 서비스 계정이 승인 대기 원문의 받는 주소로 자동 승인·거절",
    [
        "승인 프로그램은 요청과 같은 서비스 계정. 3009 <code>to</code>, permit <code>spender</code>가 옴니버스면 <code>Approved</code>, 아니면 <code>Denied</code>.",
        "결정 여섯 건 모두 200. 결정에 쓴 값은 승인 대기 목록 응답의 <code>requestBody.message</code>뿐.",
        "옴니버스 셋 <code>Signed</code>, 다른 주소 셋 <code>Rejected</code>·\"blocked by policy\".",
        "3009 한 건 제출 status 0x1, 블록 12075556.",
    ],
))

S.append(section(
    "dfns-split", "Dfns — 요청 계정과 승인 전용 계정 나누기",
    "2026-11-06 09:18~09:34 UTC, 승인 전용 서비스 계정(권한 <code>Policies:Evaluations:Read</code>·<code>Vote</code>만)이 승인자, <code>initiatorCanApprove</code> false, 만료 60분, 서명 여덟 건",
    [T, P, D],
    [
        ("msg", T, D, "승인 전용 서비스 계정 만들기"),
        ("fail", D, T, "401"),
        ("note", T, D, ["승인 전용 계정은 대시보드에서 만듦"]),
        ("msg", T, D, "Eip712 서명 여덟 건"),
        ("back", D, T, "Pending"),
        ("msg", T, D, "한 건 Approved"),
        ("fail", D, T, "403"),
        ("msg", T, D, "다른 한 건 Denied"),
        ("back", D, T, "200, 서명 Rejected"),
        ("msg", P, D, "승인 대기 목록 읽기"),
        ("back", D, P, "7건, message 원문"),
        ("msg", P, D, "Approved 셋 · Denied 넷"),
        ("back", D, P, "200, Signed 셋 · Rejected 넷"),
        ("msg", P, D, "지갑 읽기 · 서명 요청"),
        ("fail", D, P, "403 · 403"),
    ],
    "Dfns: 요청 계정은 승인 못 하고 거절만, 승인 전용 계정이 원문 읽어 결정, 서명·지갑 읽기는 막힘",
    [
        "권한 만들기는 200. 그 권한으로 서비스 계정을 만드는 요청은 요청 계정 토큰으로 401 \"user token is missing or invalid\". 대시보드에서 만든 계정엔 그 권한 하나만.",
        "요청 계정은 승인 그룹에 없다. <code>Approved</code>는 403, <code>Denied</code>는 200 → 서명 <code>Rejected</code>.",
        "승인 전용 계정이 승인 대기 목록(7건)과 원문의 3009 <code>to</code>·permit <code>spender</code>를 읽었다. 결정 모두 200, 남은 한 건(요청 계정이 승인하려던 것)도 <code>Denied</code>.",
        "승인 전용 계정의 지갑 읽기는 403 \"… not authorized to perform Wallets:Read operation\", 서명 요청은 403 \"… Keys:Signatures:Create operation\".",
    ],
))

TABLE = """    <section id="program">
      <h2>판단 프로그램 — Fireblocks 콜백 서버와 Dfns 승인 프로그램</h2>
      <div class="scroll">
        <table>
          <thead><tr><th>항목</th><th>Fireblocks</th><th>Dfns</th></tr></thead>
          <tbody>
            <tr><td>요청이 오는 방식</td><td>Co-Signer가 서명 직전에 콜백으로 부름</td><td>승인 대기 웹훅을 받거나 승인 대기 목록을 읽음(이번 시험은 목록 읽기)</td></tr>
            <tr><td>답하는 방식</td><td>콜백 응답 APPROVE·REJECT</td><td>승인 API로 <code>Approved</code>·<code>Denied</code></td></tr>
            <tr><td>받는 정보</td><td>원문 + Fireblocks가 풀어 둔 값(3009는 받는 주소, permit은 spender, 금액·토큰. SafeOp 안쪽 transfer는 안 풀림)</td><td>원문만, 받는 주소·금액은 직접 읽음</td></tr>
            <tr><td>필요한 자격</td><td>Co-Signer와 콜백 서버</td><td>읽기·결정 권한만 가진 승인 전용 서비스 계정(이번엔 대시보드에서 만듦)</td></tr>
            <tr><td>결정 시간</td><td>콜백 실측: 받은 뒤 응답까지 약 0.03~0.1초</td><td>정책 설정 기한: 정한 만료 시간 안에 결정</td></tr>
            <tr><td>결정이 없을 때</td><td>11-03 새 메시지 두 건 <code>FAILED</code> / <code>AUTHORIZATION_FAILED</code>, 한 건은 콜백 서버 DB 오류</td><td>만료되면 <code>Expired</code> → 서명 <code>Rejected</code></td></tr>
          </tbody>
        </table>
      </div>
    </section>"""

PAGE = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EIP-712 서명 통제 시험</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="page">
  <header>
    <p><a href="index.html">목차</a></p>
    <h1>EIP-712 서명 통제 시험</h1>
    <p class="meta">2026-11-03 · 11-06, Ethereum Sepolia(SafeOp는 Base Sepolia용, 체인에 내지 않음), USDC·KRWK 테스트넷, Dfns SaaS sandbox · Fireblocks 테스트넷 workspace</p>
    <p>서명할 EIP-712 내용을 벤더 밖에서 보고 승인·거절한다. Fireblocks는 정책 규칙의 서명자를 Co-Signer로 지정해 콜백 서버가 판단하고,
      Dfns는 지갑에 건 정책이 서명을 막거나 승인 대기로 세운 뒤 승인자가 결정한다.
      판단 규칙은 3009 <code>to</code>, permit <code>spender</code>가 옴니버스면 승인, 아니면 거절.</p>
  </header>
  <main>
{chr(10).join(S)}
{TABLE}
  </main>
</div>
</body>
</html>
"""

open(sys.argv[1], "w").write(add_nav(PAGE, "eip712.html", "explain-eip712.html"))
