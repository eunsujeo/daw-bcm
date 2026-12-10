# 체인 기술 검토 생성 도구

`docs/vendor/tests/`의 HTML 11개(문서 10개와 `index.html`)를 만드는 스크립트다. 표준 라이브러리만 쓰는 Python 3이다.

## 어느 HTML이 무엇에서 나오는가

| HTML | 설명 원본 | 시험·그림 원본 |
|---|---|---|
| `aa.html` | `explain-aa.html` | 시험 없음 |
| `eip7702.html` | `explain-eip7702.html` | `gen7702.py` |
| `erc4337.html` | `explain-erc4337.html` | `gen4337.py` |
| `erc3009.html` | `explain-erc3009.html` | `gen3009.py` |
| `erc2612.html` | `explain-erc2612.html` | `gen2612.py` |
| `token-collection.html` | `explain-token-collection.html` | `gentoken.py` · `test-token-vendors.html` |
| `tx-signing.html` | `explain-tx-signing.html` | 시험 없음(그림은 `fig712tx.py` 출력을 조각에 붙여 넣음) |
| `eip712.html` | `explain-eip712.html` | `gen712.py` |
| `solana-ata.html` | `explain-solana-ata.html` | `gensolana.py` |
| `asset-chain.html` | `genasset.py`(표·근거 글 모두 — 조회 원 응답은 저장소 밖) | 시험 없음 |
| `index.html` | `genindex.py`(카드 설명·묶음) | 절 수는 위 문서에서 읽음 |

- HTML을 손으로 고치지 않는다. 설명은 `explain-*.html`, 시험 절·시퀀스 그림은 `gen*.py`를 고친다.
- 공통: `seqlib.py`(시퀀스 그림, 문서 목록 `DOCS`, nav·사이드바·탭), `ui_assets.py`(글꼴·테마·그림 보기 도구 inline 스크립트), `genexplain.py`(설명만 있는 문서).

## 실행

```sh
docs/vendor/tests/tools/regen.sh
git diff --stat docs/vendor/tests
```

- 어느 위치에서 실행해도 된다. 결과는 `docs/vendor/tests/`에 바로 쓴다.
- 글자만 바뀌지 않았는지 볼 때: 바꾸기 전 html을 다른 폴더에 복사해 두고 `python3 docs/vendor/tests/tools/textcmp.py <전 폴더> docs/vendor/tests`.
