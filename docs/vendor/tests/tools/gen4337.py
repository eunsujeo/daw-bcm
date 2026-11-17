import os, sys
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/seqlib.py").read())

H = "번들러"
EP = "EntryPoint"

S.append(section(
    "dfns-simple", "Dfns 키 — SimpleAccount 계정 생성과 두 이동",
    "2026-11-02 08:15~08:38 UTC, Ethereum Sepolia, EntryPoint v0.8, USDC 0.01 · TKRW 1(이 시험에서 배포한 시험 토큰) → Dfns 받는 지갑",
    ["시험 코드", "Dfns", H, "Dfns 지갑", EP, "스마트 계정", "USDC·TKRW"],
    [
        ("msg", "시험 코드", "Dfns", "Hash 서명(userOpHash)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", H, "eth_sendUserOperation(factory·factoryData 포함)"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "스마트 계정", "계정 생성, executeBatch"),
        ("msg", "스마트 계정", "USDC·TKRW", "transfer 0.01 · 1"),
        ("msg", "시험 코드", "Dfns", "Eip712 서명(TKRW 잔고 초과 묶음)"),
        ("msg", "시험 코드", H, "eth_sendUserOperation"),
        ("fail", H, "시험 코드", "-32603 Internal error from bundler"),
        ("msg", "시험 코드", "Dfns", "Transaction(handleOps)"),
        ("sig", "Dfns", ["Dfns 지갑 키: 거래"]),
        ("msg", "Dfns", "Dfns 지갑", "거래 제출"),
        ("msg", "Dfns 지갑", EP, "handleOps"),
        ("msg", EP, "스마트 계정", "executeBatch"),
        ("fail", "스마트 계정", "USDC·TKRW", "되돌림"),
        ("back", "Dfns 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("note", EP, "USDC·TKRW", ["거래 status 1, UserOperationEvent success false"]),
    ],
    "Dfns 키가 주인인 SimpleAccount: 첫 userOp에서 계정 생성과 두 이동, 실패 묶음은 Dfns 지갑이 직접 handleOps",
    [
        "Dfns 서명 <code>Hash</code>는 <code>network</code> 없이 됐다. <code>Eip191</code>·<code>Eip712</code>는 "
        "<code>network</code>가 없으면 400 \"missing 'network' or 'blockchainKind'\", <code>EthereumSepolia</code>를 넣으면 <code>Signed</code>.",
        "EntryPoint <code>getUserOpHash</code>와 로컬 EIP-712 해시(도메인 <code>ERC4337</code>·<code>1</code>)가 같았다. "
        "번들러 가스 추정엔 복원되는 더미 서명이 필요했다(아니면 AA23).",
        "성공 묶음은 거래 하나에서 계정 생성과 두 이동. userOp 가스비는 약 0.00122 ETH(<code>actualGasCost</code>), 계정 ETH는 약 0.00155 줄었다. 차액은 EntryPoint 예치금으로 남았다. Dfns엔 서명 요청만 남고, 체인 거래는 Dfns 거래가 아니다.",
        "실패 묶음은 공개 번들러가 받지 않았다. Dfns 지갑이 같은 userOp로 <code>handleOps</code>를 보내자 Dfns <code>Confirmed</code>, "
        "두 토큰 모두 안 움직이고 계정 ETH만 줄었다. Dfns 지갑 이력엔 EntryPoint가 돌려준 가스(<code>NativeTransfer</code> In, index <code>internal:3</code>).",
        "받는 Dfns 지갑 이력엔 이동마다 <code>Erc20Transfer</code> In 한 줄(<code>from</code> = 스마트 계정, index = 로그 번호), 웹훅 <code>wallet.blockchainevent.detected</code>.",
        "이 시험의 스마트 계정 둘에 만든 Dfns 주소 감시는 <code>Active</code>. 자산 조회가 체인 잔고와 같았고, 이력에 userOp 안의 이동"
        "(계정 → EntryPoint 가스 <code>NativeTransfer</code>, index <code>internal:1.1.2</code>)도 있었다. "
        "웹훅 <code>address_watch.blockchain_event.transfer.confirmed</code>, <code>/blockchain-events</code>는 빈 목록.",
    ],
))

S.append(section(
    "fb-simple", "Fireblocks 키 — SimpleAccount",
    "2026-11-02, Ethereum Sepolia, EntryPoint v0.8, 주인 = TYPED_MESSAGE가 허용된 vault의 키(서명만), USDC 0.01 · TKRW 1 → 받는 vault",
    ["시험 코드", "Fireblocks", H, EP, "스마트 계정", "USDC·TKRW"],
    [
        ("msg", "시험 코드", "Fireblocks", "자금 vault: RAW·TYPED_MESSAGE"),
        ("fail", "Fireblocks", "시험 코드", "BLOCKED_BY_POLICY"),
        ("msg", "시험 코드", "Fireblocks", "허용된 vault: TYPED_MESSAGE EIP712"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED, signedMessages"),
        ("msg", "시험 코드", H, "eth_sendUserOperation"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "스마트 계정", "계정 생성, executeBatch"),
        ("msg", "스마트 계정", "USDC·TKRW", "transfer 0.01 · 1"),
        ("back", "Fireblocks", "시험 코드", "받는 vault 들어온 거래: USDC만"),
    ],
    "Fireblocks vault 키가 주인인 SimpleAccount: TYPED_MESSAGE 서명으로 userOp 실행",
    [
        "자금 vault의 <code>RAW</code>(해시)·<code>TYPED_MESSAGE</code>(<code>EIP191</code>·<code>EIP712</code>)는 모두 "
        "<code>BLOCKED_BY_POLICY</code>. 정책에 <code>RAW_SIGNING</code> 규칙은 0개, <code>TYPED_MESSAGE</code> 규칙은 정해진 vault 둘뿐.",
        "허용된 vault의 <code>TYPED_MESSAGE</code> <code>EIP712</code>는 <code>COMPLETED</code>, <code>signedMessages</code> 서명이 그 vault 주소로 복원됐다. "
        "Fireblocks엔 <code>TYPED_MESSAGE</code> 거래만 남았다.",
        "실패 묶음은 Dfns 키 경우와 같았다 — 번들러가 받지 않아 Dfns 지갑이 <code>handleOps</code>, success false, 둘 다 안 움직임.",
        "받는 vault에 USDC 0.01이 <code>TRANSFER</code>·<code>COMPLETED</code>, <code>source.type</code> <code>UNKNOWN</code>, "
        "<code>sourceAddress</code> = 스마트 계정, <code>blockchainIndex</code> 16. TKRW는 workspace 자산이 아니라 없음.",
        "스마트 계정 주소 자체를 감시하는 Fireblocks API는 찾지 못했다.",
    ],
))

S.append(section(
    "base-two", "Base Sepolia — 두 계정, 첫 userOp에 계정 생성과 토큰 배포",
    "2026-11-02, Base Sepolia, EntryPoint v0.8, Dfns 키 계정·Fireblocks 키 계정(주소는 Ethereum Sepolia와 같음), 받는 vault",
    ["시험 코드", H, EP, "스마트 계정", "USDC·TKRW"],
    [
        ("msg", "시험 코드", H, "userOp: factory·factoryData + CREATE2 TKRW 배포"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "스마트 계정", "계정 생성, execute"),
        ("msg", "스마트 계정", "USDC·TKRW", "TKRW 배포, 자기에게 발행"),
        ("msg", "시험 코드", H, "성공 묶음"),
        ("msg", H, EP, "handleOps"),
        ("msg", "스마트 계정", "USDC·TKRW", "transfer 0.01 · 1"),
        ("msg", "시험 코드", H, "실패 묶음(TKRW 잔고 초과)"),
        ("msg", H, EP, "handleOps(이번엔 받음)"),
        ("msg", EP, "스마트 계정", "executeBatch"),
        ("fail", "스마트 계정", "USDC·TKRW", "되돌림, success false"),
    ],
    "Base Sepolia에서 두 계정: 계정 생성과 토큰 배포를 첫 userOp로, 실패 묶음은 번들러가 체인에 올림",
    [
        "두 계정 모두 계정 생성 + TKRW 배포가 userOp 하나로 됐다. 성공 묶음은 둘 다 움직였다.",
        "실패 묶음은 Ethereum Sepolia와 달리 공개 번들러가 받아 체인에 올렸다. userOp success false, 둘 다 안 움직임.",
        "받는 vault에 두 계정의 USDC 0.01이 <code>UNKNOWN</code> 출발 들어온 거래로.",
        "영수증의 userOp 가스 비용은 약 0.00000077~0.00000097 ETH, 같은 실행에서 읽은 계정 ETH 잔고 차이는 0.",
    ],
))

S.append(section(
    "safe-owner", "Safe — 주인 키를 Dfns에서 Fireblocks로",
    "2026-11-03 04:43~04:51 UTC, Base Sepolia, Safe v1.4.1 + Safe4337Module v0.3.0, EntryPoint v0.7, 주인 1명·문턱 1",
    ["시험 코드", "Dfns", "Fireblocks", H, EP, "Safe", "USDC"],
    [
        ("msg", "시험 코드", "Dfns", "Eip712 서명(SafeOp)"),
        ("msg", "시험 코드", H, "userOp: 계정 생성 + USDC 0.01"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "Safe", "계정 생성, 실행"),
        ("msg", "Safe", "USDC", "transfer 0.01 → 받는 vault"),
        ("msg", "시험 코드", "Dfns", "Eip712 서명"),
        ("msg", "시험 코드", H, "userOp: swapOwner"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "Safe", "swapOwner(Dfns 키 → vault 키)"),
        ("msg", "시험 코드", "Fireblocks", "TYPED_MESSAGE EIP712"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", H, "userOp: USDC 0.01"),
        ("msg", H, EP, "handleOps"),
        ("msg", "Safe", "USDC", "transfer 0.01"),
        ("msg", "시험 코드", "Dfns", "옛 주인 Eip712 서명"),
        ("msg", "시험 코드", H, "userOp: USDC 0.01"),
        ("fail", H, "시험 코드", "-32507 AA24 signature error"),
    ],
    "Safe 주인 키 교체: 교체 뒤 새 주인 서명만 통함",
    [
        "Safe4337Module <code>getOperationHash</code>와 로컬 SafeOp EIP-712 해시가 같았다. 가스 추정은 주인이 아닌 키의 임시 서명으로 됐다.",
        "교체 전 <code>getOwners()</code> = Dfns 지갑 주소, 교체 뒤 = Fireblocks vault 주소. Safe 주소와 코드 길이(171바이트)는 그대로.",
        "새 주인 서명 userOp로 USDC 0.01이 움직였다. 옛 주인 서명은 가스 추정은 됐고 제출에서 AA24로 거절, 잔고 그대로.",
        "주인 Dfns 지갑의 Base Sepolia ETH는 0이었고, 그 키의 서명으로 userOp가 실행됐다. 시험 뒤 Safe의 EntryPoint 예치금 296482450000 wei.",
        "SimpleAccount v0.8 구현엔 <code>transferOwnership</code>·<code>changeOwner</code>·<code>setOwner</code>가 없고 "
        "<code>upgradeToAndCall</code>·<code>initialize</code>가 있다(11-02 코드 확인).",
    ],
))

S.append(section(
    "safe-nonce", "Safe — nonce 키를 달리해 나란히",
    "2026-11-03 04:43~04:51 UTC, Base Sepolia, Safe v1.4.1 + Safe4337Module v0.3.0, 주인 = Dfns 키, USDC 0.000001~0.000005씩(최소 단위 1~5)",
    ["시험 코드", "Dfns", H, EP, "Safe", "USDC"],
    [
        ("msg", "시험 코드", "Dfns", "Eip712 서명 5개(키 다름, 순번 0)"),
        ("msg", "시험 코드", H, "5개 동시 제출"),
        ("msg", H, EP, "handleOps 거래 3개, 블록 2개"),
        ("msg", EP, "Safe", "키 …19·…23·…21·…20·…22 차례"),
        ("msg", "Safe", "USDC", "0.000001~0.000005"),
        ("msg", "시험 코드", H, "24개 동시: 다른 키 16 + 한 키 순번 0~7"),
        ("fail", H, "시험 코드", "한 키 순번 1~7: -32500 AA25"),
        ("msg", H, EP, "17개, 한 블록의 거래 3개"),
        ("msg", EP, "Safe", "17개 모두 success true"),
    ],
    "Safe에서 nonce 키가 다른 userOp를 동시에 제출",
    [
        "키 다른 5개는 모두 받았고 모두 success true. 키는 1103044719~23, 들어간 차례(키 끝 …19·…23·…21·…20·…22)는 제출 차례(…19~…23)와 달랐다. Safe USDC −0.000015.",
        "같은 키 순번 0·1, 0~3을 앞 응답을 받자마자 보냈을 때도 모두 받았고, 순번마다 다른 블록에 차례대로 들어갔다.",
        "24개 동시 제출에서 같은 키 순번 1~7은 \"AA25 invalid account nonce\". 받은 17개는 블록 하나의 거래 셋(10·5·2개)에 들어갔다.",
        "<code>pimlico_getUserOperationGasPrice</code>를 userOp마다(약 25번) 부르자 \"Public API key rate limit exceeded\".",
        "Dfns <code>Eip712</code> message의 uint를 JSON 숫자로 주면 2^53 이상은 400 \"overflow\", 10진 문자열이면 <code>Signed</code>. "
        "키가 0이 아닌 nonce는 2^64 이상이라 문자열로 넣었다.",
    ],
))

S.append(section(
    "safe-from", "Safe가 보낸 입금 — 벤더 기록의 보낸 주소",
    "2026-11-03 04:53~05:01 UTC, Base Sepolia, Safe → Dfns 지갑 USDC 0.001, Safe → 받는 vault USDC 0.002",
    ["시험 코드", "Dfns", "Fireblocks", H, EP, "Safe", "USDC"],
    [
        ("msg", "시험 코드", H, "userOp 둘"),
        ("msg", H, EP, "handleOps 거래 둘(번들러 EOA 다름)"),
        ("msg", EP, "Safe", "실행"),
        ("msg", "Safe", "USDC", "transfer 0.001 · 0.002"),
        ("back", "Dfns", "시험 코드", "이력 In, from = Safe"),
        ("back", "Fireblocks", "시험 코드", "TRANSFER, sourceAddress = Safe"),
    ],
    "Safe userOp 입금이 두 벤더 기록에 Safe 주소로 남음",
    [
        "바깥 거래의 <code>from</code>은 번들러 EOA, <code>to</code>는 EntryPoint. USDC <code>Transfer</code> 로그의 <code>from</code>은 Safe.",
        "Dfns 지갑 이력 한 줄: <code>Erc20Transfer</code>·<code>In</code>·<code>Confirmed</code>, <code>from</code> = Safe, "
        "<code>index</code> \"7\" = logIndex, <code>txHash</code> = 바깥 거래, <code>fee</code> 있음. 웹훅 <code>wallet.blockchainevent.detected</code>도 같은 칸.",
        "Fireblocks 들어온 거래: <code>TRANSFER</code>·<code>COMPLETED</code>, <code>source.type</code> <code>UNKNOWN</code>(name \"External\"), "
        "<code>sourceAddress</code> = Safe, <code>blockchainIndex</code> \"21\", <code>networkFee</code> 있음, <code>signedBy</code>·<code>createdBy</code> 빈 값.",
        "번들러 EOA는 두 벤더 조회 응답과 Dfns 웹훅에 없었다.",
        "Fireblocks 알림 목록·상세엔 <code>id</code>·<code>eventType</code>·<code>resourceId</code>·<code>status</code>·시각만, 본문 없음.",
        "Dfns 웹훅은 사건 04:53:20 UTC, 보냄 05:00:34 UTC — 이 시험 동안 수 분씩 늦었다.",
    ],
))

S.append(section(
    "guard-v141", "Safe v1.4.1 — 거래 가드와 userOp",
    "2026-11-03 06:53~06:57 UTC, Base Sepolia, Safe v1.4.1 + Safe4337Module, 가드는 늘 revert하는 시험용 계약, 서명은 Dfns Eip712. 거래 가드는 주인 서명 <code>execTransaction</code> 경로를, 모듈 가드(v1.5.0)는 모듈 실행 경로를 검사한다. userOp는 Safe4337Module(모듈) 경로로 실행된다",
    ["시험 코드", H, EP, "Safe", "거래 가드", "USDC"],
    [
        ("msg", "시험 코드", H, "userOp: setGuard(거래 가드)"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "Safe", "setGuard"),
        ("msg", "시험 코드", "Safe", "주인 서명 execTransaction (eth_call)"),
        ("msg", "Safe", "거래 가드", "checkTransaction"),
        ("fail", "거래 가드", "Safe", "DenyAllGuard: blocked"),
        ("msg", "시험 코드", H, "userOp: USDC 0.001"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "Safe", "실행"),
        ("msg", "Safe", "USDC", "transfer 0.001"),
        ("msg", "시험 코드", H, "userOp: setGuard(0)"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "Safe", "setGuard(0)"),
    ],
    "Safe v1.4.1 거래 가드: execTransaction은 막히고 userOp는 통함",
    [
        "가드 칸이 거래 가드 주소인 상태에서 주인 서명 <code>execTransaction</code> 시뮬레이션은 \"DenyAllGuard: blocked\".",
        "같은 상태에서 userOp USDC 송금은 success true(Safe USDC −0.001).",
        "userOp로 <code>setGuard(0)</code>도 됐고 가드 칸이 0으로 돌아왔다.",
    ],
))

S.append(section(
    "guard-v150", "Safe v1.5.0 — 모듈 가드로 받는 주소·한도 거르기",
    "2026-11-03 06:53~06:57 UTC, Base Sepolia, 새 Safe v1.5.0 + Safe4337Module, 모듈 가드는 시험용 계약: "
    "EntryPoint 선납금 송금과 USDC transfer만, 받는 주소 하나, 1회 0.005 USDC까지, Safe 자신 호출·DelegateCall 거부",
    ["시험 코드", H, EP, "Safe", "모듈 가드", "USDC"],
    [
        ("msg", "시험 코드", H, "userOp: setModuleGuard"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "Safe", "setModuleGuard"),
        ("msg", "시험 코드", H, "userOp: 허용 주소 0.001"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "Safe", "실행"),
        ("msg", "Safe", "모듈 가드", "검사 통과"),
        ("msg", "Safe", "USDC", "transfer 0.001"),
        ("msg", "시험 코드", H, "허용 밖 주소·0.006 가스 추정"),
        ("fail", H, "시험 코드", "-32521 G: recipient · G: amount"),
        ("msg", "시험 코드", H, "고정 가스로 제출"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "Safe", "실행"),
        ("fail", "모듈 가드", "Safe", "G: recipient · G: amount"),
        ("msg", "시험 코드", H, "가드·모듈 떼기, DelegateCall(고정 가스)"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "Safe", "실행"),
        ("fail", "모듈 가드", "Safe", "G: self call · G: delegatecall"),
        ("msg", "시험 코드", "Safe", "주인 서명 execTransaction (eth_call)"),
        ("back", "Safe", "시험 코드", "true — 모듈 가드가 막지 않음"),
    ],
    "Safe v1.5.0 모듈 가드: userOp의 받는 주소·한도·떼기를 거르고, 주인 거래 길은 막지 않음",
    [
        "첫 userOp에서 계정 생성과 USDC 0.001 이동. <code>VERSION()</code> \"1.5.0\". userOp로 <code>setModuleGuard</code>가 됐다.",
        "허용 주소는 success true. 예치금이 모자라 선납금 송금이 나는 때도 번들러가 받았다(가드가 전역 저장소 칸을 읽는데도).",
        "허용 밖 주소·한도 넘음은 가스 추정에서 거절. 고정 가스로 제출하면 번들러가 받아 블록에 들어갔고 success false, "
        "<code>UserOperationRevertReason</code>에 \"G: recipient\"·\"G: amount\". USDC는 안 움직이고 가스(각 약 0.0000016 ETH)는 예치금에서.",
        "<code>setModuleGuard(0)</code>·<code>setGuard(0)</code>·<code>disableModule</code>은 \"G: self call\", DelegateCall은 \"G: delegatecall\" — "
        "고정 가스로 제출해도 success false. 모듈 가드·Safe4337Module 그대로.",
        "주인 서명 <code>execTransaction(setModuleGuard(0))</code> 시뮬레이션은 <code>true</code>. 실제로 보내지는 않았다(주인 EOA에 ETH 없음).",
    ],
))

S.append(section(
    "watch-safe", "Dfns — 배포된 Safe 주소 감시, 웹훅 시각",
    "2026-11-03 06:10~06:31 UTC, Base Sepolia, 보내는 Safe에서 userOp 둘을 동시에(받는 Safe·Dfns 지갑에 USDC 0.001씩), 세 번",
    ["시험 코드", "Dfns", H, EP, "보내는 Safe", "USDC"],
    [
        ("msg", "시험 코드", "Dfns", "주소 감시 만들기(받는 Safe)"),
        ("back", "Dfns", "시험 코드", "Active"),
        ("msg", "시험 코드", H, "userOp 둘 동시"),
        ("msg", H, EP, "handleOps, 같은 블록"),
        ("msg", EP, "보내는 Safe", "실행"),
        ("msg", "보내는 Safe", "USDC", "0.001 → 받는 Safe, 0.001 → Dfns 지갑"),
        ("note", "Dfns", H, ["사건: 블록 뒤 약 3~4초"]),
        ("back", "Dfns", "시험 코드", "address_watch …transfer.confirmed"),
        ("back", "Dfns", "시험 코드", "wallet.blockchainevent.detected"),
    ],
    "Dfns 주소 감시 웹훅과 지갑 웹훅의 시각",
    [
        "회마다 주소 감시 웹훅 1건, 지갑 웹훅 1건, 모두 1차 전달에 응답 200. 블록 시각 기준(사건 / 보냄):",
        "1회 — 주소 감시 +3.7초 / +23초, 지갑 +3.7초 / +50초",
        "2회 — 주소 감시 +3.2초 / +44초, 지갑 +2.9초 / +44초",
        "3회 — 주소 감시 +3.4초 / +20초, 지갑 +3.4초 / +41초",
        "보낸 시각과 우리 수신 시각 차이는 1초 안. 같은 때 서명 웹훅도 0.1초에 온 것과 20~60초 뒤 온 것이 섞였고, 받은 차례가 사건 차례와 달랐다.",
        "주소 감시 이력의 시각 칸은 <code>timestamp</code>(블록 시각) 하나뿐. 블록 뒤 약 10초에 읽었을 때 줄이 이미 있었다.",
        "주소 감시 웹훅 <code>data</code>는 <code>addressWatch</code>와 <code>blockchainEvent</code>(이력 줄과 같은 칸, <code>status</code> <code>Confirmed</code>).",
    ],
))

S.append(section(
    "watch-undeployed", "Dfns — 배포 안 한 Safe 계산 주소 감시",
    "2026-11-04 03:35~04:12 UTC, Base Sepolia, Safe v1.5.0 계산 주소 둘(계정은 끝까지 배포 안 함), 입금은 Fireblocks vault에서 USDC 0.01씩",
    ["시험 코드", "Dfns", "Fireblocks", "보내는 vault", "USDC", "Safe 팩토리"],
    [
        ("msg", "시험 코드", "Safe 팩토리", "createProxyWithNonce (eth_call)"),
        ("back", "Safe 팩토리", "시험 코드", "공식 계산과 같은 주소"),
        ("note", "시험 코드", "Fireblocks", ["첫 주소: 감시 먼저"]),
        ("msg", "시험 코드", "Dfns", "주소 감시(코드 0x, nonce 0)"),
        ("back", "Dfns", "시험 코드", "Active"),
        ("msg", "시험 코드", "Fireblocks", "USDC 0.01 → 계산 주소"),
        ("sig", "Fireblocks", ["보내는 vault 키: 거래"]),
        ("msg", "Fireblocks", "보내는 vault", "거래 제출"),
        ("msg", "보내는 vault", "USDC", "transfer"),
        ("back", "보내는 vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("back", "Dfns", "시험 코드", "transfer.confirmed, 블록 뒤 약 4초"),
        ("note", "시험 코드", "Fireblocks", ["둘째 주소: 입금 먼저"]),
        ("msg", "시험 코드", "Fireblocks", "USDC 0.01 → 둘째 주소"),
        ("sig", "Fireblocks", ["보내는 vault 키: 거래"]),
        ("msg", "Fireblocks", "보내는 vault", "거래 제출"),
        ("msg", "보내는 vault", "USDC", "transfer 0.01"),
        ("back", "보내는 vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", "Dfns", "주소 감시(입금 약 70초 뒤)"),
        ("fail", "Dfns", "시험 코드", "감시 전 입금: 이력·웹훅 없음"),
        ("msg", "시험 코드", "Fireblocks", "USDC 0.01 → 둘째 주소 한 번 더"),
        ("sig", "Fireblocks", ["보내는 vault 키: 거래"]),
        ("msg", "Fireblocks", "보내는 vault", "거래 제출"),
        ("msg", "보내는 vault", "USDC", "transfer 0.01"),
        ("back", "보내는 vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("back", "Dfns", "시험 코드", "새 입금만 이력·웹훅"),
    ],
    "배포 안 한 Safe 계산 주소에도 Dfns 주소 감시가 만들어지고, 감시 전 입금은 보이지 않음",
    [
        "Safe 주소 공식(CREATE2) 직접 계산과 팩토리 <code>eth_call</code>이 두 번 다 같은 주소를 냈다.",
        "체인 활동 없는 주소도 감시가 200 <code>Active</code>로 만들어졌다(오류 없음).",
        "첫 주소: 입금 뒤 자산에 USDC \"10000\"(체인과 같음), 이력에 한 줄(<code>In</code>·<code>Confirmed</code>·index \"0\"), "
        "웹훅 <code>address_watch.blockchain_event.transfer.confirmed</code> 1건. <code>/blockchain-events</code>는 빈 목록.",
        "둘째 주소: 감시 뒤 약 5초·2분·10분 조회 모두 자산은 Native \"0\"만, 이력 비어 있음(체인 USDC 10000). Dfns 웹훅 없음.",
        "감시 약 17분 뒤 새 입금: 자산 USDC \"20000\"(체인과 같음, 감시 전 입금 포함). 이력·웹훅엔 새 입금 한 줄만, 감시 전 입금은 없음.",
    ],
))

S.append(section(
    "safe-multisend", "Safe userOp 하나에 이동 여덟 — 두 벤더의 건수·순번",
    "2026-11-03 23:33 UTC, Base Sepolia, Safe v1.4.1 + Safe4337Module, MultiSendCallOnly를 delegatecall, "
    "USDC 6건·TKRW 2건을 Dfns 지갑·받는 vault에 섞어서(금액은 일부러 크기 순이 아니게)",
    ["시험 코드", "Dfns", "Fireblocks", H, EP, "Safe", "MultiSend", "USDC·TKRW"],
    [
        ("msg", "시험 코드", "Dfns", "Eip712 서명"),
        ("msg", "시험 코드", H, "userOp(이동 8건)"),
        ("msg", H, EP, "handleOps"),
        ("msg", EP, "Safe", "실행"),
        ("msg", "Safe", "MultiSend", "delegatecall multiSend"),
        ("msg", "MultiSend", "USDC·TKRW", "transfer ×8"),
        ("note", "MultiSend", "USDC·TKRW", ["로그 16~23, from 모두 Safe"]),
        ("back", "Dfns", "시험 코드", "Dfns 지갑 몫 4줄(USDC 3·TKRW 1)"),
        ("back", "Fireblocks", "시험 코드", "받는 vault 몫 USDC 3건, TKRW 없음"),
    ],
    "Safe userOp 하나에 이동 여덟: 두 벤더 모두 이동마다 한 건",
    [
        "넣은 차례와 logIndex 차례가 같았다(16~23).",
        "Dfns 지갑 이력: 이동마다 한 줄, 같은 에셋·같은 받는 지갑도 합쳐지지 않음. <code>index</code> = logIndex. 응답 차례는 19·21·16·18.",
        "Dfns 웹훅 <code>wallet.blockchainevent.detected</code> 이동마다 1건. 수신은 18(+14.2초) → 16(+15.8초) → 21(+21.2초) → 19 TKRW(+59.1초).",
        "Fireblocks: USDC 로그마다 들어온 거래, <code>blockchainIndex</code> 17·20·22 = logIndex, <code>index</code> 0·1·2. "
        "목록은 <code>createdAt</code> 내림차순이라 22·20·17. TKRW(미등록)는 거래 없음.",
        "Fireblocks 웹훅은 거래마다 <code>created</code>·<code>status.updated</code>, 같은 종류끼리는 logIndex 차례, 블록 뒤 2.6~3.8초.",
    ],
))

S.append(section(
    "two-to-dfns", "계정 둘을 거래 하나로 — Dfns 지갑이 받음",
    "2026-11-04 04:23~04:26 UTC, Base Sepolia, SimpleAccount(EntryPoint v0.8) 계정 A(주인 Dfns 키)·B(주인 Fireblocks vault 키), "
    "계정마다 USDC 0.01 · 그 계정의 TKRW 1",
    ["시험 코드", "Dfns", "Fireblocks", H, EP, "계정 A", "계정 B", "USDC·TKRW"],
    [
        ("msg", "시험 코드", "Dfns", "A: Hash 서명"),
        ("msg", "시험 코드", "Fireblocks", "B: TYPED_MESSAGE"),
        ("msg", "시험 코드", H, "A·B 동시 제출"),
        ("msg", H, EP, "handleOps([A, B]) 거래 하나"),
        ("msg", EP, "계정 A", "executeBatch"),
        ("msg", "계정 A", "USDC·TKRW", "로그 3·4"),
        ("msg", EP, "계정 B", "executeBatch"),
        ("msg", "계정 B", "USDC·TKRW", "로그 6·7"),
        ("back", "Dfns", "시험 코드", "detected 4건, index 3·4·6·7"),
        ("msg", "시험 코드", H, "A 실패 묶음(TKRW 잔고 초과)"),
        ("msg", H, EP, "handleOps 따로"),
        ("msg", EP, "계정 A", "executeBatch"),
        ("fail", "계정 A", "USDC·TKRW", "되돌림, success false"),
    ],
    "두 계정의 userOp가 번들러 거래 하나에 묶이고 Dfns 지갑에 이동마다 한 줄",
    [
        "두 userOp가 같은 바깥 거래에 들어갔고 둘 다 success true. Dfns 지갑 USDC +0.02, 두 TKRW +1씩.",
        "Dfns 지갑 이력 4줄 — 이동마다 한 줄, <code>index</code> = logIndex, <code>from</code> = 각 계정. TKRW도 <code>symbol</code> \"TKRW\"로. 응답 차례 7·3·4·6.",
        "네 줄의 <code>fee</code>는 모두 바깥 거래 수수료 전체(gasUsed × effectiveGasPrice + l1Fee).",
        "웹훅 <code>detected</code> 4건, 사건은 블록 뒤 약 3.1~3.3초. 수신은 3(+3.2초) → 4(+12.6초) → 7(+12.6초) → 6(+33.5초).",
        "실패 묶음은 공개 번들러가 체인에 올렸다(다른 번들러 EOA). <code>Transfer</code> 로그 없음, Dfns 이력·웹훅 없음.",
        "번들러 EOA는 Dfns 이력·웹훅 어디에도 없었다. userOpHash에 해당하는 칸도 없었다.",
    ],
))

S.append(section(
    "two-to-fb", "계정 둘을 거래 하나로 — Fireblocks vault가 받음",
    "2026-11-04 04:34~04:36 UTC, 앞 경우와 같은 계정 A·B, 받는 쪽만 Fireblocks vault. 계정 A의 TKRW만 workspace 자산으로 등록",
    ["시험 코드", "Dfns", "Fireblocks", H, EP, "계정 A", "계정 B", "USDC·TKRW"],
    [
        ("msg", "시험 코드", "Dfns", "A: Hash 서명"),
        ("msg", "시험 코드", "Fireblocks", "B: TYPED_MESSAGE"),
        ("msg", "시험 코드", H, "A·B 동시 제출"),
        ("msg", H, EP, "handleOps([A, B]) 거래 하나"),
        ("msg", EP, "계정 A", "executeBatch"),
        ("msg", "계정 A", "USDC·TKRW", "로그 3·4"),
        ("msg", EP, "계정 B", "executeBatch"),
        ("msg", "계정 B", "USDC·TKRW", "로그 6·7"),
        ("back", "Fireblocks", "시험 코드", "들어온 거래 3건"),
    ],
    "두 계정의 userOp가 한 거래로 Fireblocks vault에: 이동마다 거래 한 건, 미등록 토큰은 없음",
    [
        "첫 제출에서 거래 하나에 묶였고 둘 다 success true.",
        "들어온 거래 3건 — A USDC(<code>blockchainIndex</code> \"3\"), B USDC(\"6\"), A TKRW(\"4\"). 합쳐지지 않음. 등록 안 한 B TKRW(로그 7)는 거래 없음.",
        "셋 모두 <code>TRANSFER</code>·<code>COMPLETED</code>, <code>source.type</code> <code>UNKNOWN</code>, <code>sourceAddress</code> = 각 계정. "
        "<code>index</code>는 A USDC 0, B USDC 1, A TKRW 0.",
        "세 건의 <code>feeInfo.networkFee</code>는 모두 바깥 거래 수수료 전체.",
        "웹훅은 거래마다 <code>created</code>(<code>CONFIRMING</code>)·<code>status.updated</code>(<code>COMPLETED</code>), 블록 뒤 약 2.1~3.2초, 차례는 3 → 6 → 4.",
        "번들러 EOA·userOpHash는 조회·웹훅 어디에도 없었다.",
    ],
))

S.append(section(
    "mixed", "한 거래에 성공 userOp와 실패 userOp",
    "2026-11-04 04:38~04:41 UTC, 같은 계정 A·B. A는 USDC 0.001씩 Dfns 지갑·받는 vault로, B는 0.001 → Dfns 지갑 뒤 잔고 초과 → 받는 vault",
    ["시험 코드", "Dfns", "Fireblocks", H, EP, "계정 A", "계정 B", "USDC"],
    [
        ("msg", "시험 코드", H, "A·B 동시 제출"),
        ("msg", H, EP, "handleOps([A, B]) 거래 하나"),
        ("msg", EP, "계정 A", "executeBatch"),
        ("msg", "계정 A", "USDC", "로그 3·4"),
        ("msg", EP, "계정 B", "executeBatch"),
        ("fail", "계정 B", "USDC", "둘째 이동 실패, 첫 이동도 되돌림"),
        ("back", "Dfns", "시험 코드", "A 이동 1줄(index 3)"),
        ("back", "Fireblocks", "시험 코드", "A 이동 1건(blockchainIndex 4)"),
    ],
    "한 번들러 거래 안에서 A는 성공, B는 실패: 벤더 기록엔 A 이동만",
    [
        "바깥 거래 status 1. 로그는 <code>Deposited</code> 둘, <code>BeforeExecution</code>, A <code>Transfer</code> 둘, A <code>UserOperationEvent</code> success true, "
        "B <code>UserOperationRevertReason</code>, B <code>UserOperationEvent</code> success false.",
        "B의 실패 사유는 <code>ExecuteError(1, \"ERC20: transfer amount exceeds balance\")</code>. B도 가스(<code>actualGasCost</code> 697885650000 wei)는 냈다.",
        "B의 두 이동은 Dfns·Fireblocks 조회·웹훅 어디에도 없었다.",
        "A의 이동은 Dfns 이력 한 줄·웹훅 1건, Fireblocks 들어온 거래 1건·웹훅 2건. 수수료 칸은 둘 다 바깥 거래 수수료 전체.",
        "B를 실제 실패 callData로 가스 추정만 하면 번들러가 -32521로 거절했다. 성공 값으로 추정한 가스를 붙여 제출하면 받았다.",
    ],
))

PAGE = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ERC-4337 시험</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="page">
  <header>
    <p><a href="index.html">목차</a></p>
    <h1>ERC-4337 시험</h1>
    <p class="meta">2026-11-02 ~ 11-04, Ethereum Sepolia · Base Sepolia, USDC 테스트넷, Dfns SaaS sandbox · Fireblocks 테스트넷 workspace, 공개 번들러, paymaster 없음</p>
    <p>스마트 계정의 주인 키가 userOp에 서명하면 번들러가 EntryPoint <code>handleOps</code> 거래로 실행한다. 바깥 거래를 내는 주소는 번들러 EOA, 토큰을 보내는 주소는 스마트 계정이다.
      이번 시험의 계정은 SimpleAccount(EntryPoint v0.8)와 Safe v1.4.1·v1.5.0 + Safe4337Module v0.3.0(EntryPoint v0.7). TKRW는 시험에서 배포한 시험 토큰이다.</p>
  </header>
  <main>
{chr(10).join(S)}
  </main>
</div>
</body>
</html>
"""

open(sys.argv[1], "w").write(add_nav(PAGE, "erc4337.html", "explain-erc4337.html"))
