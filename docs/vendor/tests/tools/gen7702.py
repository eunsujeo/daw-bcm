import os, sys
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/seqlib.py").read())

A_DFNS = "0xa34e…f5c3"
A_FB = "0x0000fb77…b16b"
A_S7702 = "0x4cd2…66c9"

S.append(section(
    "dfns-sponsor", "Dfns — Fee Sponsor 대납 송금", "2026-11-04 07:42~07:45 UTC, ETH 0인 새 지갑에서 0.01 USDC 두 번",
    ["시험 코드", "Dfns", "대납 지갑", "보낸 지갑", "USDC", "받는 vault"],
    [
        ("msg", "시험 코드", "Dfns", "Transfer Erc20 + feeSponsorId"),
        ("sig", "Dfns", ["보낸 지갑 키: 위임·HandleOps", "대납 지갑 키: 거래"]),
        ("msg", "Dfns", "대납 지갑", "거래 제출(type 4)"),
        ("msg", "대납 지갑", "보낸 지갑", f"handleOps, 위임 {A_DFNS}"),
        ("msg", "보낸 지갑", "USDC", "transfer"),
        ("msg", "보낸 지갑", "받는 vault", "0.01 USDC"),
        ("back", "대납 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("msg", "시험 코드", "Dfns", "같은 송금 한 번 더"),
        ("sig", "Dfns", ["보낸 지갑 키: HandleOps", "대납 지갑 키: 거래"]),
        ("msg", "Dfns", "대납 지갑", "거래 제출(type 2)"),
        ("msg", "대납 지갑", "보낸 지갑", "handleOps"),
        ("msg", "보낸 지갑", "USDC", "transfer"),
        ("back", "대납 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("msg", "시험 코드", "Dfns", "feeSponsorId 없이"),
        ("fail", "Dfns", "시험 코드", "Failed, txHash 없음"),
    ],
    "Dfns Fee Sponsor 대납 송금: 첫 송금은 type 4로 위임, 두 번째는 type 2",
    [
        f"첫 거래 type 4, <code>from</code>은 대납 지갑, <code>authorizationList</code> 하나({A_DFNS}, nonce 0), gasUsed 415,292.",
        f"그 뒤 보낸 지갑 code <code>0xef0100</code> + {A_DFNS}, 주소 그대로, nonce 0 → 1.",
        "두 번째 거래 type 2, <code>authorizationList</code> 없음, gasUsed 81,754.",
        "보낸 지갑 ETH는 0 그대로. 수수료는 대납 지갑 ETH에서 나갔다.",
        "USDC <code>Transfer</code> 로그의 <code>from</code>은 보낸 지갑. Fireblocks 받는 vault의 들어온 거래도 <code>sourceAddress</code>가 보낸 지갑이었다.",
        "Dfns 송금 조회에서 대납자 ID는 <code>requestBody</code>에만 있었다. 대납 비용 목록(<code>/fee-sponsors/{id}/fees</code>)엔 송금마다 한 줄, 대납 지갑 이력엔 없음.",
        "<code>feeSponsorId</code>를 뺀 송금은 생성 응답부터 <code>Failed</code> — \"insufficient funds for gas * price + value\".",
    ],
))

S.append(section(
    "dfns-sponsor-batch", "Dfns — 대납 묶음 송금(UserOperations)",
    "2026-11-02, ETH 0인 지갑에서 USDC 0.01·TKRW 1을 한 번에(TKRW는 이 시험에서 배포한 시험 토큰). UserOperations는 Dfns의 묶음 호출 요청 종류 — EntryPoint·번들러를 거치지 않고 위임된 지갑의 <code>handleOps</code>를 대납 지갑이 직접 부른다",
    ["시험 코드", "Dfns", "대납 지갑", "보낸 지갑", "USDC", "TKRW", "받는 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "UserOperations(USDC·TKRW) + feeSponsorId"),
        ("sig", "Dfns", ["보낸 지갑 키: 위임·HandleOps", "대납 지갑 키: 거래"]),
        ("msg", "Dfns", "대납 지갑", "거래 제출(type 4)"),
        ("msg", "대납 지갑", "보낸 지갑", f"위임 {A_DFNS}"),
        ("msg", "보낸 지갑", "USDC", "transfer 0.01"),
        ("msg", "보낸 지갑", "TKRW", "transfer 1"),
        ("note", "USDC", "받는 지갑", ["받는 지갑에 두 이동 모두 도착"]),
        ("back", "대납 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("msg", "시험 코드", "Dfns", "UserOperations(TKRW 잔고 초과)"),
        ("fail", "Dfns", "시험 코드", "Failed, reason \"balance\""),
    ],
    "Dfns UserOperations 묶음을 대납으로 실행, 잔고 초과 묶음은 체인에 나가기 전 실패",
    [
        f"거래 하나, type 4, 받는 주소는 보낸 지갑 자신, 로그 2개(두 이동). 그 뒤 code <code>0xef0100</code> + {A_DFNS}.",
        "보낸 지갑 ETH는 0 그대로.",
        "받는 지갑 이력엔 이동마다 <code>Erc20Transfer</code> In, 보낸 지갑 이력엔 같은 이동이 Out.",
        "잔고 초과 묶음은 생성 응답부터 <code>Failed</code>, txHash 없음. 아무것도 움직이지 않았다.",
    ],
))

S.append(section(
    "fb-gasless", "Fireblocks — Universal Gasless 대납 송금",
    "2026-11-05 00:44~00:52 UTC, ETH 0인 vault에서 0.01 USDC. relay는 같은 workspace vault",
    ["시험 코드", "Fireblocks", "relay vault", "보낸 vault", "USDC", "받는 지갑"],
    [
        ("msg", "시험 코드", "Fireblocks", "TRANSFER useGasless"),
        ("fail", "Fireblocks", "시험 코드", "400 code 1455"),
        ("note", "시험 코드", "Fireblocks", ["콘솔에서 usage를 Off by default로"]),
        ("msg", "시험 코드", "Fireblocks", "TRANSFER useGasless"),
        ("sig", "Fireblocks", ["relay vault 거래 만듦", "보낸 vault 키: 위임", "relay vault 키: 거래"]),
        ("msg", "Fireblocks", "relay vault", "거래 제출(type 4)"),
        ("msg", "relay vault", "보낸 vault", f"execute, 위임 {A_FB}"),
        ("msg", "보낸 vault", "USDC", "transfer"),
        ("msg", "보낸 vault", "받는 지갑", "0.01 USDC"),
        ("back", "relay vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", "Fireblocks", "같은 송금 한 번 더"),
        ("sig", "Fireblocks", ["relay vault 거래 만듦", "relay vault 키: 거래"]),
        ("msg", "Fireblocks", "relay vault", "거래 제출(type 2)"),
        ("msg", "relay vault", "보낸 vault", "execute"),
        ("msg", "보낸 vault", "USDC", "transfer"),
        ("back", "relay vault", "Fireblocks", "블록에 들어감"),
        ("back", "Fireblocks", "시험 코드", "COMPLETED"),
        ("msg", "시험 코드", "Fireblocks", "useGasless false"),
        ("fail", "Fireblocks", "시험 코드", "FAILED"),
    ],
    "Fireblocks Universal Gasless: 설정 전 1455, 첫 송금 type 4 위임, 두 번째 type 2",
    [
        "설정 전(Vault accounts usage = None)엔 Ethereum Sepolia·Base Sepolia 둘 다 400 <code>Missing Gasless configuration</code>(1455), 거래 안 생김.",
        f"첫 거래 type 4, <code>from</code>은 relay vault, <code>authorizationList</code> 하나({A_FB}, nonce 0), 선택자 <code>execute(bytes32,bytes)</code>, gasUsed 421,658.",
        f"그 뒤 보낸 vault code <code>0xef0100</code> + {A_FB}, 주소 그대로, nonce 0 → 1.",
        "두 번째 거래 type 2, gasUsed 186,040. 보낸 vault ETH는 0 그대로, 수수료는 relay vault ETH에서.",
        "송금 거래 <code>feeInfo</code>는 <code>QUEUED</code>부터 <code>paidByRelay</code> true·<code>relayId</code> \"23\"·<code>relayType</code> \"LOCAL\". <code>gaslessInfo</code> 칸은 없었다.",
        "relay vault에 송금마다 <code>CONTRACT_CALL</code> 거래가 하나 더 — <code>createdBy</code> <code>gasless-orchestrator</code>, <code>externalTxId</code>는 송금 거래 ID, "
        "첫 거래에만 <code>eip7702Authorizations</code>. 이 거래의 <code>networkFee</code>는 실제 낸 수수료와 달랐다.",
        "받는 Dfns 지갑 이력의 <code>from</code>은 보낸 vault 주소(relay vault 아님).",
        "위임된 vault에서도 <code>useGasless</code> false면 생성 직후 <code>FAILED</code>/<code>INSUFFICIENT_FUNDS_FOR_FEE</code>, txHash 없음.",
        "11-06 집금 시험에서 이 vault로 낸 <code>useGasless</code> <code>CONTRACT_CALL</code>은 이미 위임돼 있어 type 2로 나갔다(블록 12073077).",
    ],
))

S.append(section(
    "dfns-sponsor-relayer", "Dfns — 대납으로 relayer가 3009 집금 제출",
    "2026-11-06 00:37~00:42 UTC, 입금 지갑 둘에서 0.003·0.004 USDC",
    ["시험 코드", "Dfns", "대납 지갑", "relayer 지갑", "USDC", "입금 지갑", "옴니버스 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "입금 지갑 둘 Eip712 서명(3009)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "Dfns", "relayer UserOperations + feeSponsorId"),
        ("sig", "Dfns", ["relayer 지갑 키: 위임·HandleOps", "대납 지갑 키: 거래"]),
        ("msg", "Dfns", "대납 지갑", "거래 제출(type 4)"),
        ("msg", "대납 지갑", "relayer 지갑", f"위임 {A_DFNS}, 두 호출 실행"),
        ("msg", "relayer 지갑", "USDC", "transferWithAuthorization ×2"),
        ("msg", "입금 지갑", "옴니버스 지갑", "0.003·0.004 USDC"),
        ("back", "대납 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
    ],
    "Dfns 대납으로 ETH 없는 relayer 지갑이 위임받고 3009 두 건 제출",
    [
        f"블록 12073069, status 0x1, gasUsed 688,924. relayer code <code>0x</code> → <code>0xef0100</code> + {A_DFNS}, nonce 0 → 1, ETH 0 그대로.",
        "입금 지갑 둘은 code <code>0x</code>·nonce 0 그대로 — 위임되지 않았다.",
        "로그 차례: <code>AuthorizationUsed</code> → <code>Transfer</code>가 입금 지갑마다.",
        "대납자 키 서명이 따로 생겼다(<code>externalId</code> \"&lt;거래 id&gt;/sponsor-fee\"). 이력은 입금 지갑 Out·옴니버스 In, relayer 지갑 이력엔 줄 없음.",
    ],
))

S.append(section(
    "dfns-deactivate", "Dfns — 대납자 끄기·다시 켜기", "2026-11-04 23:34~23:46 UTC 사이, 새 대납자·ETH 0인 새 지갑, 0.01 USDC씩",
    ["시험 코드", "Dfns", "대납 지갑", "보낸 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "대납자 만들기"),
        ("back", "Dfns", "시험 코드", "Active"),
        ("msg", "시험 코드", "Dfns", "송금 + feeSponsorId"),
        ("sig", "Dfns", ["보낸 지갑 키: 위임·HandleOps", "대납 지갑 키: 거래"]),
        ("msg", "Dfns", "대납 지갑", "거래 제출(type 4)"),
        ("msg", "대납 지갑", "보낸 지갑", f"위임 {A_DFNS}"),
        ("back", "대납 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("msg", "시험 코드", "Dfns", "PUT …/deactivate"),
        ("back", "Dfns", "시험 코드", "Deactivated"),
        ("msg", "시험 코드", "Dfns", "송금 + feeSponsorId"),
        ("fail", "Dfns", "시험 코드", "400 must be active"),
        ("note", "대납 지갑", "보낸 지갑", ["보낸 지갑 code 그대로"]),
        ("msg", "시험 코드", "Dfns", "PUT …/activate"),
        ("back", "Dfns", "시험 코드", "Active"),
        ("msg", "시험 코드", "Dfns", "송금 + feeSponsorId"),
        ("sig", "Dfns", ["보낸 지갑 키: HandleOps", "대납 지갑 키: 거래"]),
        ("msg", "Dfns", "대납 지갑", "거래 제출(type 2)"),
        ("msg", "대납 지갑", "보낸 지갑", "송금 실행"),
        ("back", "대납 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
    ],
    "Dfns 대납자를 끄면 송금이 400, 다시 켜면 type 2로 보냄",
    [
        f"첫 대납 송금은 type 4({A_DFNS}, nonce 0), gasUsed 415,292.",
        "끈 뒤 송금은 400 <code>{\"message\": \"Fee sponsor must be active\", \"details\": {\"status\": \"Deactivated\"}}</code>. "
        f"보낸 지갑 code는 <code>0xef0100</code> + {A_DFNS} 그대로.",
        "다시 켠 뒤 송금은 <code>Confirmed</code>, type 2, gasUsed 81,766.",
    ],
))

S.append(section(
    "dfns-delete", "Dfns — 대납자 지우기", "같은 시험 이어서, 같은 지갑",
    ["시험 코드", "Dfns", "다른 대납 지갑", "보낸 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "DELETE 대납자"),
        ("back", "Dfns", "시험 코드", "Archived"),
        ("msg", "시험 코드", "Dfns", "송금(지운 대납자)"),
        ("fail", "Dfns", "시험 코드", "400 must be active"),
        ("msg", "시험 코드", "Dfns", "송금(다른 대납자)"),
        ("sig", "Dfns", ["보낸 지갑 키: HandleOps", "다른 대납 지갑 키: 거래"]),
        ("msg", "Dfns", "다른 대납 지갑", "거래 제출(type 2)"),
        ("msg", "다른 대납 지갑", "보낸 지갑", "송금 실행"),
        ("back", "다른 대납 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("msg", "시험 코드", "Dfns", "PUT …/activate(지운 대납자)"),
        ("fail", "Dfns", "시험 코드", "422 archived"),
    ],
    "Dfns 대납자를 지우면 Archived, 같은 계약에 위임된 지갑은 다른 대납자로 바로 보냄",
    [
        "지운 대납자는 단건·목록 조회에 <code>Archived</code>로 남았다. 보낸 지갑 code는 그대로.",
        "지운 대납자로 낸 송금은 400 <code>\"Fee sponsor must be active\"</code>(<code>status</code> <code>Archived</code>).",
        f"다른 대납자로 낸 같은 송금은 <code>Confirmed</code> — type 2, <code>authorizationList</code> 없음, gasUsed 81,766. code는 <code>0xef0100</code> + {A_DFNS} 그대로.",
        "지운 대납자 다시 켜기는 422 <code>{\"message\": \"fee sponsor was archived\"}</code>.",
    ],
))

S.append(section(
    "dfns-undelegate", "Dfns — 위임 풀기", "같은 시험 이어서, 보낸 지갑 ETH 0",
    ["시험 코드", "Dfns", "가스 있는 지갑", "대납 지갑", "보낸 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "Eip7702 서명(0 주소, nonce 2)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "Dfns", "보낸 지갑 Transaction type 4"),
        ("fail", "Dfns", "시험 코드", "Failed, insufficient funds"),
        ("msg", "시험 코드", "Dfns", "Eip7702 서명(0 주소, nonce 1)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "Dfns", "Transaction type 4 + feeSponsorId"),
        ("fail", "Dfns", "시험 코드", "400 unrecognized_keys"),
        ("msg", "시험 코드", "Dfns", "Eip7702 서명(0 주소, nonce 1)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "Dfns", "가스 있는 지갑 Transaction type 4"),
        ("sig", "Dfns", ["가스 있는 지갑 키: 거래"]),
        ("msg", "Dfns", "가스 있는 지갑", "거래 제출(type 4)"),
        ("msg", "가스 있는 지갑", "보낸 지갑", "위임 0 주소"),
        ("back", "가스 있는 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("note", "대납 지갑", "보낸 지갑", ["보낸 지갑 code 0x(비었음)"]),
        ("msg", "시험 코드", "Dfns", "송금 + feeSponsorId"),
        ("sig", "Dfns", ["보낸 지갑 키: 위임·HandleOps", "대납 지갑 키: 거래"]),
        ("msg", "Dfns", "대납 지갑", "거래 제출(type 4)"),
        ("msg", "대납 지갑", "보낸 지갑", f"위임 {A_DFNS}"),
        ("back", "대납 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("note", "대납 지갑", "보낸 지갑", ["code 다시 0xef0100…f5c3"]),
    ],
    "Dfns 위임 풀기: ETH 없는 지갑은 스스로 못 내고, 가스 있는 다른 지갑이 0 주소 위임을 실어 냄",
    [
        "0 주소 위임 서명(Generate Signature <code>Eip7702</code>)은 <code>Signed</code>, 복원 주소는 보낸 지갑.",
        "보낸 지갑이 스스로 낸 type 4는 생성 응답부터 <code>Failed</code> — \"insufficient funds for gas * price + value: have 0 …\". code·nonce 그대로.",
        "<code>Transaction</code>에 <code>feeSponsorId</code>를 넣으면 400 \"Unrecognized key(s) in object: 'feeSponsorId'\".",
        "가스 있는 다른 Dfns 지갑이 낸 type 4(<code>to</code> 보낸 지갑, <code>data</code> 비움, 0 주소, nonce 1)는 <code>Confirmed</code>, gasUsed 31,816. "
        "보낸 지갑 code <code>0x</code>, nonce 1 → 2, USDC 그대로.",
        f"풀린 지갑의 다음 대납 송금에서 Dfns가 다시 위임했다 — type 4({A_DFNS}, nonce 2), gasUsed 133,772.",
        "0 주소 서명은 제출마다 새로 만들었다 — 스스로 낼 땐 nonce 2(지갑 nonce + 1), 대납 요청·다른 지갑이 낼 땐 nonce 1(지갑 nonce).",
    ],
))

S.append(section(
    "dfns-other-contract", "Dfns — 다른 계약에 위임된 지갑으로 대납 송금", "같은 시험 이어서, 맨 위 Fee Sponsor 경우의 보낸 지갑(USDC 0.01)",
    ["시험 코드", "Dfns", "가스 있는 지갑", "보낸 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "Eip7702 서명(Simple7702Account)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "Dfns", "가스 있는 지갑 Transaction type 4"),
        ("sig", "Dfns", ["가스 있는 지갑 키: 거래"]),
        ("msg", "Dfns", "가스 있는 지갑", "거래 제출(type 4)"),
        ("msg", "가스 있는 지갑", "보낸 지갑", f"위임 {A_S7702}"),
        ("back", "가스 있는 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("msg", "시험 코드", "Dfns", "송금 + feeSponsorId"),
        ("fail", "Dfns", "시험 코드", "Failed, already delegated"),
    ],
    "Simple7702Account에 위임된 지갑은 Dfns 대납 송금이 거래 전 실패",
    [
        f"위임 거래 <code>Confirmed</code>, gasUsed 34,862. 보낸 지갑 code <code>0xef0100</code> + {A_S7702}(Simple7702Account), nonce 1 → 2.",
        "대납 송금은 생성 응답(HTTP 200)부터 <code>Failed</code>, txHash 없음, 아무것도 안 움직임. "
        "<code>reason</code> \"EOA is already delegated to a different smart contract\", <code>debugTrace</code>에 지갑·Dfns 계약·지금 위임 code.",
    ],
))

S.append(section(
    "dfns-self", "Dfns — 지갑이 스스로 위임하고 묶음 실행", "2026-11-02, HD 시험 지갑, USDC 0.01·TKRW 1을 자기 type 4 거래로",
    ["시험 코드", "Dfns", "보낸 지갑", "USDC", "TKRW"],
    [
        ("msg", "시험 코드", "Dfns", "Eip7702 서명(Simple7702Account)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "Dfns", "Transaction type 4 + authorizationList"),
        ("sig", "Dfns", ["보낸 지갑 키: 거래"]),
        ("msg", "Dfns", "보낸 지갑", "거래 제출(type 4)"),
        ("note", "보낸 지갑", "TKRW", ["to = 자기 자신, data = executeBatch"]),
        ("msg", "보낸 지갑", "USDC", "transfer 0.01"),
        ("msg", "보낸 지갑", "TKRW", "transfer 1"),
        ("back", "보낸 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("msg", "시험 코드", "Dfns", "type 2, TKRW 잔고 초과"),
        ("sig", "Dfns", ["보낸 지갑 키: 거래"]),
        ("msg", "Dfns", "보낸 지갑", "거래 제출(type 2)"),
        ("fail", "보낸 지갑", "TKRW", "되돌림"),
        ("back", "보낸 지갑", "Dfns", "블록에 들어감, status 0"),
        ("fail", "Dfns", "시험 코드", "Failed, execution reverted"),
    ],
    "Dfns 지갑이 Simple7702Account 위임과 executeBatch를 한 type 4 거래로",
    [
        "<code>Eip7702</code> 서명은 <code>network</code>가 없으면 400 \"missing 'network' or 'blockchainKind'\", <code>EthereumSepolia</code>를 넣으면 <code>Signed</code>.",
        f"서명 nonce는 지갑 nonce + 1. 한 거래에서 위임과 두 이동이 함께 됐고, 그 뒤 code <code>0xef0100</code> + {A_S7702}.",
        "잔고 초과 묶음은 체인 status 0, Dfns <code>Failed</code>·<code>reason</code> \"execution reverted\", 두 이동 모두 안 움직임.",
    ],
))

S.append(section(
    "dfns-userop", "Dfns — 위임된 지갑으로 EntryPoint userOp", "2026-11-06 05:14~05:36 UTC, Simple7702Account에 위임된 지갑, EntryPoint v0.8, 공개 번들러",
    ["시험 코드", "Dfns", "번들러", "가스 있는 지갑", "EntryPoint", "위임된 지갑", "USDC", "옴니버스 지갑"],
    [
        ("msg", "시험 코드", "Dfns", "Eip712 서명(PackedUserOperation)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "번들러", "eth_sendUserOperation"),
        ("fail", "번들러", "EntryPoint", "handleOps 세 번, out of gas"),
        ("back", "번들러", "시험 코드", "rejected"),
        ("msg", "시험 코드", "Dfns", "가스 있는 지갑 Transaction"),
        ("sig", "Dfns", ["가스 있는 지갑 키: 거래"]),
        ("msg", "Dfns", "가스 있는 지갑", "거래 제출"),
        ("msg", "가스 있는 지갑", "EntryPoint", "handleOps([userOp])"),
        ("msg", "EntryPoint", "위임된 지갑", "executeBatch"),
        ("msg", "위임된 지갑", "USDC", "transfer ×2"),
        ("msg", "위임된 지갑", "옴니버스 지갑", "0.004·0.001 USDC"),
        ("back", "가스 있는 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
        ("msg", "시험 코드", "Dfns", "두 번째 userOp 서명(잔고 초과 묶음)"),
        ("back", "Dfns", "시험 코드", "Signed"),
        ("msg", "시험 코드", "Dfns", "가스 있는 지갑 Transaction"),
        ("sig", "Dfns", ["가스 있는 지갑 키: 거래"]),
        ("msg", "Dfns", "가스 있는 지갑", "거래 제출"),
        ("msg", "가스 있는 지갑", "EntryPoint", "handleOps([userOp])"),
        ("msg", "EntryPoint", "위임된 지갑", "executeBatch"),
        ("fail", "USDC", "위임된 지갑", "두 번째 transfer 잔고 초과, 묶음 되돌림"),
        ("note", "EntryPoint", "위임된 지갑", ["거래 status 1", "userOp success false"]),
        ("back", "가스 있는 지갑", "Dfns", "블록에 들어감"),
        ("back", "Dfns", "시험 코드", "Confirmed"),
    ],
    "Simple7702Account 위임 지갑의 userOp: 번들러는 가스 부족으로 실패, 직접 handleOps로 실행, 잔고 초과 userOp는 거래 성공·userOp 실패",
    [
        "처음엔 ETH 0이라 번들러 가스 추정이 \"AA21 didn't pay prefund\". ETH 0.001을 넣고 진행.",
        "initCode 없이 제출. EntryPoint <code>getUserOpHash</code>와 로컬 EIP-712 해시가 같았고, "
        "Dfns <code>Eip712</code>·<code>Hash</code> 서명 둘 다 복원 주소가 위임된 지갑.",
        "번들러 거래 셋 모두 status 0, gasUsed 325,275. 같은 입력을 <code>eth_call</code>하면 325,275에선 out of gas, 400,000에선 성공.",
        "직접 <code>handleOps</code>: status 1, gasUsed 338,266, 블록 12074524. USDC 0.004·0.001이 옴니버스로, 선불 ETH가 지갑 → EntryPoint.",
        "잔고 초과 두 번째 userOp(USDC 0.001 + 잔고 초과, 직접 <code>handleOps</code>): 거래 status 1, 블록 12074532, <code>UserOperationEvent</code> success false, "
        "<code>UserOperationRevertReason</code> <code>ExecuteError(index 1, …exceeds balance)</code>. <code>Transfer</code> 로그 없음 — 첫 이동도 되돌려졌다.",
        "Dfns 지갑 이력엔 <code>Erc20Transfer</code> Out 둘과 EntryPoint로 간 <code>NativeTransfer</code>(index \"internal:1.2\"). 지갑 거래 목록은 비어 있었다.",
    ],
))

PAGE = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EIP-7702 시험</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="page">
  <header>
    <p><a href="index.html">목차</a></p>
    <h1>EIP-7702 시험</h1>
    <p class="meta">2026-11-02 ~ 11-06, Ethereum Sepolia, USDC 테스트넷, Dfns SaaS sandbox · Fireblocks 테스트넷 workspace</p>
    <p>이번 시험의 위임 계약은 Dfns Fee Sponsor {A_DFNS}, Fireblocks Gasless {A_FB}, Simple7702Account {A_S7702}.</p>
  </header>
  <main>
{chr(10).join(S)}
  </main>
</div>
</body>
</html>
"""

open(sys.argv[1], "w").write(add_nav(PAGE, "eip7702.html", "explain-eip7702.html"))
