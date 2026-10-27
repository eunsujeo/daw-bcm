# 기록 — Dfns 직접 시험: 계정 키 재전송·같은 키 지갑 재생성 (2026-10-06)

> ADR-0016(Dfns 계정 키)의 직접 시험 목록에 따라 impl이 만든 계약 테스트(`DfnsSandboxContractTest` 시험4)를 사용자가 실행했다(2026-10-06 16:34 KST, 2건 통과).
> 환경: Dfns **SaaS sandbox**. 온프렘 release에서 같은지는 확인하지 않았다(지금 확인 안 함 — 2026-10-06 사용자 결정).
> 관찰은 그때의 동작일 뿐 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/dfns-observations.txt`(빌드 산출물, 커밋하지 않음). 아래는 그 기록을 옮긴 것이다. 실패 응답은 HTTP 상태와 SDK가 응답에서 뽑은 오류 코드만 남기고 벤더 오류 메시지 본문은 남기지 않았다(코드 리뷰 163차). 시험용 키·지갑 id와 주소는 옮기지 않았다.
> 근거: DFNS-KEY-03(T3, 보조 T1·T2)·DFNS-WALLET-11(T4, 보조 T5·T6)으로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다(등록안은 impl에 제안 중). 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 관찰

| # | 시험 | 관찰 |
|---|---|---|
| T1 | Create Key(scheme ECDSA, curve secp256k1, name 지정) | 키가 status Active로 만들어졌다. 생성 호출은 약 4.7초(4654ms) 걸렸다. |
| T2 | T1 직후 List Keys 반복 조회 | 응답 뒤 첫 조회(+1ms~+1812ms 구간)에서 새 키가 목록에 보였다. 조회 1회만 기록했다. |
| T3 | T1과 같은 scheme·curve·name으로 Create Key를 다시 보냄 | 거절되지 않고 키가 하나 더 만들어졌다(다른 key id). 2000ms 뒤 List Keys 1회에서 name이 같은 키가 2개 보였다. |
| T4 | T1 키로 EthereumSepolia 지갑 생성 뒤, 같은 키·같은 네트워크로 Create Wallet을 다시 보냄 | externalId가 같을 때와 다를 때 모두 HTTP 400이었고, SDK가 제공한 오류 코드는 없었다(원 오류 본문은 확인하지 않음). |
| T5 | 대조군 — 같은 키로 BaseSepolia 지갑 생성 | 거절되지 않고 만들어졌다. 지갑의 signingKey는 T1 키였고 주소는 EthereumSepolia 지갑과 같았다. |
| T6 | T5 뒤 2000ms에 List Wallets 1회 | 이 키의 지갑은 EthereumSepolia 1개, BaseSepolia 1개였다. |

## 읽는 법

- T3: Create Key는 다시 보내도 멱등이 아니고 name은 유일하지 않았다. 키 생성 응답이 사라졌을 때 같은 요청을 다시 보내면 키가 중복될 수 있다.
- T4·T6: 같은 키·같은 네트워크의 두 번째 지갑 생성은 거절됐고 중복 지갑은 생기지 않았다(목록 1회 기준). 다만 기록한 HTTP 상태·SDK 오류 코드만으로는 "이미 있음"을 구분할 수 없다 — 기존 지갑 확인은 목록 조회가 필요하다.
- T5: 같은 키로 다른 EVM 네트워크 지갑은 만들어지고 주소가 같다(DFNS-WALLET-04·DFNS-WALLET-07과 같은 방향).
- impl 판단(2026-10-06): ADR-0016과 어긋나는 관찰은 없다(키 재전송 창을 두지 않고, name 조회에서 여럿이면 격리하는 설계와 맞음) — ADR 재검토 불필요.
- 이 관찰은 지연·목록 반영 시간의 상한을 보장하지 않는다(각 1회 관찰).
