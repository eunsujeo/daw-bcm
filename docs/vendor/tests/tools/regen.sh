#!/bin/bash
# docs/vendor/tests의 html 10개와 index.html을 다시 만든다. 어느 위치에서 실행해도 된다.
set -e
D="$(cd "$(dirname "$0")" && pwd)"
T="$(dirname "$D")"
for g in 3009:erc3009 2612:erc2612 7702:eip7702 4337:erc4337 712:eip712; do
  python3 "$D/gen${g%%:*}.py" "$T/${g##*:}.html"
done
python3 "$D/genexplain.py" aa.html explain-aa.html "Account Abstraction 기초" "$T/aa.html"
python3 "$D/genexplain.py" tx-signing.html explain-tx-signing.html "거래 서명과 EIP-712 서명" "$T/tx-signing.html"
python3 "$D/gentoken.py" "$T/token-collection.html"
python3 "$D/gensolana.py" "$T/solana-ata.html"
python3 "$D/genasset.py" "$T/asset-chain.html"
python3 "$D/genindex.py" "$T" "$T/index.html"  # 절 수를 위 문서에서 읽으므로 맨 끝
