# 기록 — 직접 시험: Dfns HD 지갑(마스터 키에서 파생, 2026-10-28)

> 나중에 Dfns도 HD 지갑(마스터 키 하나에서 파생)으로 갈 때를 대비해, 문서에 없는 부분(같은 경로를 다시 요청할 때, 경로를 생략할 때, 동시 요청, 다른 네트워크, 파생 지갑의 송금)을 보려고 사용자 지시(2026-10-28 'dfns hd 월렛 테스트도 해줘')로 돌렸다. BCM 코드가 아니라 저장소 밖의 시험 스크립트(`~/Workspace/nonce-test/hd.py`, Python — 벤더 REST를 직접 부름)로 실행했다. 실제 테스트넷 송금(ETH 소액·USDC 0.01)이 나갔다.
> 실행: 2026-10-27 23:36:47Z~23:42:50Z(한국 시각 10-28). 실행자는 조율 세션이다. 요청은 차례로 보냈고, 동시 요청은 T7·T8뿐이다.
> 환경: Dfns **SaaS sandbox**, EthereumSepolia(T6만 BaseSepolia). 송금 상대는 같은 org의 기존 지갑(독립 키). 체인 값은 Alchemy Sepolia 노드에서 `eth_getTransactionByHash`·`eth_getTransactionCount`로 읽었다.
> 관찰은 이 sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release·HSM 키 저장소·Base 송금·메인넷은 보지 않았다.
> 원 기록: `~/Workspace/nonce-test/runs/*-hd-*`(실행마다 폴더, 원 요청·응답 번호 파일)·`hd-shape.out`·`hd-shape2.out`·`hd-send.out`·`hd-timing.out`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 키·지갑 id·주소·공개키·txHash를 옮기지 않았다.
> 근거: DFNS-WALLET-14(R1, 보조 R2·R3)·DFNS-WALLET-15(R4, 보조 R5·R6)·DFNS-WALLET-16(R7, 보조 R8)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | `POST /keys` `{scheme ECDSA, curve secp256k1, masterKey: true, name}`, 이어 `GET /keys/{id}` | 200(R1) |
| T2 | 마스터 키에서 지갑 생성 `POST /wallets` `signingKey.deriveFrom {keyId, path}` — 경로 `m/0`·`m/1`·`m/7/3`, 경로 생략 두 번 | 모두 200(R1·R2) |
| T3 | 거절 확인 — 마스터 키 id로 지갑(`signingKey.id`), 일반 키(`masterKey` 없이 만든 키)에서 파생, hardened 경로 `m/2'` | 모두 400(R3) |
| T4 | 같은 경로 다시 — `m/0`을 EthereumSepolia로 한 번 더, BaseSepolia로 한 번 | 둘 다 400(R4) |
| T5 | 자식 키를 먼저 — `POST /keys` `deriveFrom {keyId, path m/5}` → 그 키 id로 지갑 생성 → 같은 `m/5`를 지갑 생성 요청의 `deriveFrom`으로 | 200·200·400(R1·R4) |
| T6 | `m/0` 파생 키 id(`signingKey.id`)로 BaseSepolia 지갑 생성 | 200(R5) |
| T7 | 같은 경로(`m/9`) 지갑 생성 두 요청을 동시에(사용자 액션 토큰을 먼저 받고 POST만 동시에) | 하나 200·하나 400(R4) |
| T8 | 경로 생략 지갑 생성 세 요청을 동시에 | 모두 200(R6) |
| T9 | `m/0` 파생 지갑(ETH·USDC 0, nonce 0)에 독립 키 지갑이 ETH 0.0003·USDC 0.01을 보냄 → 파생 지갑이 USDC 0.01을 돌려보냄 | 모두 `Confirmed`(R7) |
| T10 | 독립 키 지갑과 파생 지갑이 번갈아 ETH 0.000001 전송을 세 번씩, 송금 생성 POST 시간만 잼(사용자 액션 서명 시간 제외) | 6건 모두 `Confirmed`(R8) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (만들기) 마스터 키는 약 2.5초에 `status` Active·`masterKey` true로 만들어졌다. 파생 지갑 생성은 1.0~2.1초였고, 응답은 보통 지갑과 같은 모양이었다 — `signingKey`에 새 키 id·공개키가 있고 경로·마스터 키는 없다. 그 키를 `GET /keys/{id}`로 읽으면 `masterKey` false, `store.derivationPath`에 경로(예: `m/0`), `store.keyId`에 마스터 키와 같은 MPC 키 id가 있었다. 경로마다 키·주소가 달랐다(`m/0`·`m/1`·`m/7/3`). T5처럼 `POST /keys`로 자식 키를 먼저 만들고 그 키로 지갑을 만드는 길도 됐다. 마스터 키를 `GET`으로 읽으면 `wallets`가 빈 배열이었다(파생 지갑을 만든 뒤에도). |
| R2 | (경로 생략) 경로를 주지 않으면 Dfns가 `m/1147563635/1/N` 모양의 경로를 정했다. 차례로 만든 두 지갑은 N 1·2였다. |
| R3 | (거절) 마스터 키로 바로 지갑을 만들면 400 "invalid operation for master extended key", 일반 키에서 파생하면 400 "not a master key", `m/2'`는 400 "Request body failed validation"(`signingKey.deriveFrom.path` 형식 오류)이었다. |
| R4 | (같은 경로) 이미 쓴 경로로 다시 파생하면 400 "duplicate derivation path"이고 `details`에 마스터 키 id와 `derivationPath`가 있었다. 네트워크를 BaseSepolia로 바꿔도 같았고, `POST /keys`로 만든 경로(`m/5`)를 지갑 생성의 `deriveFrom`으로 다시 요청해도 같았다(두 길이 경로 기록을 함께 쓴다). 같은 경로 두 요청을 동시에 보내자 하나는 200, 다른 하나는 같은 400이었다. 400 응답에는 이미 만든 지갑·키의 id가 없었다. |
| R5 | (다른 네트워크) 파생 키 id를 `signingKey.id`로 주면 BaseSepolia 지갑이 만들어졌고 주소가 EthereumSepolia 파생 지갑과 같았다(일반 키 재사용과 같은 길, DFNS-WALLET-11 T6과 같은 모양). |
| R6 | (경로 생략 동시) 경로 생략 세 요청을 동시에 보내자 모두 200이었고 경로는 N 3·4·5로 겹치지 않았다. |
| R7 | (파생 지갑 송금) 파생 지갑의 USDC 송금은 생성 응답부터 `Broadcasted`·`details.nonce` 0이었고 약 70초 뒤 조회에서 `Confirmed`였다. 체인 거래의 보낸 주소는 파생 지갑 주소, nonce는 0이었다. 끝난 뒤 그 주소 nonce `latest` 1·`pending` 1. |
| R8 | (송금 생성 시간) 송금 생성 POST(응답 `Broadcasted`까지) 시간은 독립 키 지갑 865·888·778ms, 파생 지갑 885·762·801ms였다. 파생 지갑 nonce는 1·2·3이었고 6건 모두 `Confirmed`였다. |

## 읽은 것

- R1·R4: 파생 지갑의 경로는 마스터 키 안에서 유일하다. 같은 경로 요청은 네트워크·만드는 길·동시 여부와 관계없이 하나만 성공했다.
- R4: 그런데 거절 응답이 이미 만든 지갑을 알려 주지 않는다. 결과를 모른 채 다시 요청하면 400을 받고, 그 경로의 지갑은 따로 찾아야 한다(키의 `store.derivationPath`로).
- R2·R6: 경로를 생략하면 Dfns가 겹치지 않게 경로를 정하지만, 다시 요청할 때마다 새 지갑이 생긴다.
- R4: 같은 경로를 다시 파생할 수 없어, 같은 경로면 늘 같은 주소가 나오는지는 API로 보지 못했다.
- R5: 여러 EVM 네트워크에서 같은 주소를 쓰려면 경로를 다시 파생하지 않고 파생 키를 재사용한다.
- R7·R8: 파생 지갑은 보통 지갑처럼 송금했다. 이 sandbox에서 송금 생성 시간 차이는 보이지 않았다. 세 번씩만 잰 값이라 HD 키의 pre-signature 제한(DFNS-SIGNER-01)이 지연에 주는 영향은 이것으로 알 수 없다.

## 보지 않은 것

- 온프렘 release·HSM 키 저장소에서 같은 동작인지.
- 마스터 키 내보내기·가져오기로 같은 경로가 같은 주소를 주는지.
- 일괄 생성(`POST /wallets/bulk-create`).
- 파생 키에 Speed Up·Cancel.
- 많은 수의 파생(수천 이상)에서 경로 조회·생성 시간.
