# 거래 서명 문서의 집금 순서 그림. 출력(svg)을 explain-tx-signing.html "집금은 서명이 두 번" 절에 붙여 넣는다.
import os, sys
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/seqlib.py").read())
OFFCHAIN.add("입금 주소 키"); OFFCHAIN.add("relayer")
K, B, R, C = "입금 주소 키", "BCM", "relayer", "USDC 컨트랙트"
print(seq([K, B, R, C], [
    ("msg", B, K, "EIP-712 서명 요청(벤더 서명 API)"),
    ("back", K, B, "서명값 v·r·s(체인에 안 남음)"),
    ("msg", B, R, "서명값 전달(통신)"),
    ("note", R, R, ["거래에 서명", "가스 냄"]),
    ("msg", R, C, "transferWithAuthorization(… v, r, s)"),
    ("note", R, C, ["서명 검증·nonce 사용됨 기록", "입금 주소 → 옴니버스 이체"]),
], "입금 주소 키가 EIP-712 서명, BCM이 relayer에 전달, relayer가 거래를 내고 USDC 컨트랙트가 검증"))
