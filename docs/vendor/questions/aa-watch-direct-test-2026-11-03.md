# 기록 — 직접 시험: Dfns 주소 감시 웹훅 전달 시점 (Dfns SaaS, 2026-11-03)

> 스마트 계정 입금을 Dfns 주소 감시 웹훅으로 알아챌 때 웹훅이 블록 뒤 얼마 만에 오는지, 같은 때 지갑 웹훅과 어떻게 다른지 보려고 사용자 지시(2026-11-03, 벤더 sandbox 실호출 허가, 테스트넷만)로 impl 세션이 실행했다. [aa-direct-test-2026-11-03.md](aa-direct-test-2026-11-03.md) 시험 3에 이어지는 시험이다.
> 실행: 2026-11-03 06:10:34Z~06:31Z(송금 3회 06:10:44Z·06:11:16Z·06:16:31Z, 마지막 웹훅 수집 06:31Z 무렵).
> 환경: Base Sepolia(chainId 84532). Dfns SaaS sandbox. 온프렘 release·메인넷은 보지 않았다.
> 계정: 보내는 쪽 시험 2 Safe `0x4e4a…b708`(주인 = Dfns 시험 지갑 `0x0d5b…e4e8`의 키, Safe4337Module·EntryPoint v0.7). 받는 쪽 둘 — 시험 1 Safe `0xb170…5a50`(Dfns 지갑 아님, 이번에 주소 감시 등록), Dfns 시험 지갑 `0x95a3…d136`.
> 서명·제출: userOp마다 Dfns `Eip712`(SafeOp), 공개 번들러 `https://public.pimlico.io/v2/84532/rpc`, paymaster 없음. 토큰은 USDC(Circle 테스트넷) 0.001씩, 자금은 시험 2 Safe에 남은 시험 자금.
> 시각 넷: 블록 시각(블록 `timestamp`), 사건 시각(웹훅 본문·사건 목록 `date`), 보낸 시각(사건 목록 `timestampSent`, 초 단위), 우리 수신 시각(웹훅 받는 Cloudflare Worker 저장본의 `receivedAt`).
> 관찰은 이 sandbox·이 시점의 3회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261103T061*`·`runs/safe4-kv/webhook-dump.json`(Worker 저장본 18건)·`state.json`, 시험 코드 `safe4.py`·`safe4an.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 시험 1 Safe 주소에 주소 감시 만들기(`POST /address-watches`, `network` `BaseSepolia`) | `Active`(R1) |
| T2 | 1회: 시험 2 Safe에서 userOp 둘을 동시에 제출 — W(USDC 0.001 → 시험 1 Safe), D(USDC 0.001 → Dfns 시험 지갑). nonce 키를 달리함 | 둘 다 success true, 같은 블록 53821884(R2) |
| T3 | 2회: T2와 같음 | 둘 다 success true, 같은 바깥 거래·블록 53822042(R2) |
| T4 | 3회(T3 5분 뒤): T2와 같음 | 둘 다 success true, 같은 바깥 거래·블록 53823616(R2) |
| T5 | 2회 직후(06:11:27Z) 주소 감시 이력(`GET /address-watches/{id}/history`)·지갑 이력 읽기 | R5 |
| T6 | 3회 뒤 약 14분(06:31Z 무렵) Dfns 웹훅 사건 목록(`GET /webhooks/{webhookId}/events`, 쪽 넘김), 주소 감시·지갑 이력, Worker 저장본(06:10Z~06:40Z) 읽기 | R3·R4·R6 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (주소 감시) 만든 직후 `status` `Active`. Base Sepolia 스마트 계정 주소에도 만들어졌다. |
| R2 | (블록) W·D가 회마다 같은 블록에 들어갔다. 블록 시각 1회 06:10:45Z, 2회 06:11:17Z, 3회 06:16:32Z. 제출부터 블록까지 약 1초. |
| R3 | (시각 비교) 웹훅은 회마다 주소 감시 1건(`address_watch.blockchain_event.transfer.confirmed`), 지갑 1건(`wallet.blockchainevent.detected`)이 왔고, 모두 1차 전달(`deliveryAttempt` 1)에 응답 200이었다. 블록 시각 기준:<br>1회 주소 감시 — 사건 +3.7초, 보냄 +23초, 수신 +24.0초 / 지갑 — 사건 +3.7초, 보냄 +50초, 수신 +50.5초<br>2회 주소 감시 — 사건 +3.2초, 보냄 +44초, 수신 +44.9초 / 지갑 — 사건 +2.9초, 보냄 +44초, 수신 +44.4초<br>3회 주소 감시 — 사건 +3.4초, 보냄 +20초, 수신 +20.4초 / 지갑 — 사건 +3.4초, 보냄 +41초, 수신 +41.6초 |
| R4 | (사건과 전달) 사건 시각은 두 종류 모두 블록 뒤 약 3~4초였다. 늦은 것은 사건이 생긴 뒤 보내기까지였다(17~47초). 보낸 시각과 우리 수신 시각 차이는 1초 안이었다. 같은 시간대의 서명 웹훅(`wallet.signature.requested`·`signed`, 12건)도 사건 뒤 0.1초에 온 것과 20~60초 뒤에 온 것이 섞였고, 받은 차례가 사건 차례와 달랐다(예: 06:10:44.550Z 사건이 06:11:10.730Z에 옴). |
| R5 | (주소 감시 이력) 이력 줄에는 시각이 `timestamp` 하나뿐이고 블록 시각과 같았다(감지·생성 시각 칸 없음). 2회 블록 뒤 약 10초(06:11:27Z)에 읽었을 때 2회 줄이 이미 있었다. 줄의 칸: `direction` `In`·`status` `Confirmed`·`kind` `Erc20Transfer`·`from`(보낸 Safe)·`to`·`value`·`index`·`txHash`·`blockNumber`·`fee`·`contract`. |
| R6 | (본문) 주소 감시 웹훅 `data`는 `addressWatch`(id·주소·네트워크·상태)와 `blockchainEvent`(R5의 이력 줄과 같은 칸, `addressWatchId` 포함)였다. `blockchainEvent.status`는 `Confirmed`였다. 이번 3회에서 주소 감시 웹훅 종류는 `transfer.confirmed` 하나만 왔다. 지갑 웹훅의 `blockchainEvent`도 `status` `Confirmed`, 칸은 지갑 이력 줄과 같았다. |

## 정리하지 않은 것
- 11-03 시험 3(04:53Z)에서는 지갑 웹훅이 사건 뒤 약 7분에 보내졌는데, 이번 3회는 모두 1분 안이었다. 차이의 까닭은 모른다.
- 사건이 블록 뒤 몇 블록(확인 수)에서 만들어지는지는 재지 않았다(Base Sepolia 블록 간격이 짧아 3~4초 안에 블록이 여럿 지나간다).
- Ethereum Sepolia·메인넷, 주소 감시 수가 많을 때, 웹훅 전달 실패 뒤 재전송 시각은 보지 않았다.
- 시험 뒤 남은 것: Base Sepolia 주소 감시 하나(시험 1 Safe), Safe 둘의 남은 시험 자금.
