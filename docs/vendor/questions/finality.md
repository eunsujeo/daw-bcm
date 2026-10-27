# 문의 — 확정(finality)·reorg

> 목적: DAW-CORE에 FINALIZED(되돌릴 수 없는 확정)를 보내는 기준과, 확정 뒤 역전(reorg·동결) 처리 방법을 정한다.
> 관련: [ADR-0005](../../adr/0005-dfns-finality.md), [ADR-0006](../../adr/0006-transition-table.md)

## 확인된 사실 (2026-09-28 공식 문서 직접 조회)

Dfns는 `Confirmed`를 두 대상에서 다른 뜻으로 쓴다.

| 대상 | `Confirmed`의 뜻 | 근거 |
|---|---|---|
| 온체인 이동 이벤트 `wallet.blockchainevent.detected` (입금·출금) | 블록 포함 후 **네트워크별 Confirmation Delay 경과** 뒤 발행. 문서: "Treat this as settlement." | [Supported Networks](https://docs.dfns.co/networks), [Automate Deposits](https://docs.dfns.co/solutions/automate-deposits) |
| 블록 포함 직후 `wallet.blockchain_event.transfer.included` | `status: "Included"` — "unfinalized blocks can still reorg" | [Automate Deposits](https://docs.dfns.co/solutions/automate-deposits) |
| 전송 요청 `TransferRequest.status` | "Successfully included in a block" — **단, `wallet.transfer.confirmed` 웹훅 문서는 "confirmed on chain"이라 하며 네트워크별 Confirmation Delay 표로 링크한다(문서끼리 불일치, DQ-19 ④)** | [Transaction Monitoring](https://docs.dfns.co/guides/developers/transaction-monitoring), [Transfer confirmed](https://docs.dfns.co/api-reference/wallets/transfer-confirmed) |

Confirmation Delay 정의: "the number of blocks that must be validated or mined after a transaction has been included
in a block for that transaction to be indexed by DFNS."

| 네트워크 | Confirmation Delay (2026-09-28) | 참고: 블록 시간 기준 대기 |
|---|---|---|
| Ethereum · EthereumSepolia | 12블록 | 약 2.4분 (체인 finality 약 15분) |
| Base · BaseSepolia | 10블록 | 약 20초 (L1 기준 finality 아님) |

Fireblocks는 거래에 `numOfConfirmations`를 주고, 자산별 확정 임계(DCCP)를 워크스페이스에서 설정한다
([Define confirmation policy](https://developers.fireblocks.com/docs/define-confirmation-policy)).

## Dfns

### DQ-03 (P0) Confirmation Delay 변경 정책 · 상태: 일부 회신(2026-10-19 — 온프렘은 설정 가능, 공지·이력은 답 없음)

> Supported Networks 문서의 Confirmation Delay(Ethereum 12블록, Base 10블록)를 확정 기준으로 쓰려 합니다.
> 이 값은 어떤 기준으로, 언제 바뀝니까? 변경 전에 고객에게 공지합니까? 변경 이력을 확인할 수 있는 곳이 있습니까?
> 온프렘에서는 이 값의 변경이 release changelog(DQ-21)에 포함됩니까?

- 출처: [Supported Networks](https://docs.dfns.co/networks)
- 2026-10-16 회신(DQ-38 답)은 이 질문에 답하지 않았다 — 계속 기다림. 같은 날 후속 문의는 조기 감지만 물었다(이 질문은 다시 묻지 않음, 사용자 결정).
- 2026-10-17: Dfns가 "Ethereum은 12블록(3분 미만)에서 확인"이라고만 답해, 같은 날 온프렘에서 Delay를 직접 늘릴 수 있는지를 다시 물었다(사용자 보냄 — [send/dfns-12block-followup-2026-10-17.md](send/dfns-12block-followup-2026-10-17.md)).
- 2026-10-19 회신: 온프렘에서는 확정 설정을 조기 감지와 함께 모두 설정할 수 있고, 맞춤 확정 설정은 Dfns와 상의한다. 온프렘 확정 설정은 조정할 수 있다는 답을 받았다. release 업그레이드 때 설정이 유지되는지·기본값이 바뀌는지·변경 공지·이력(SaaS 공개 값과 온프렘 release changelog 모두)은 이번 답으로 확인되지 않았다.
- 영향: Dfns `Confirmed`를 FINALIZED 근거로 쓰면, 값이 줄 때 확정 기준이 예고 없이 약해진다. 공지가 없으면 BCM이 문서 값을 주기적으로 대조해야 한다. 고객이 값을 설정할 수 있는지는 DQ-25, 온프렘에서도 같은 값인지는 DQ-10 ①에서 묻는다.
- 관련 회신: 2026-09-30 Slack(설계 후속 회신) DQ-15 답에서 — Confirmation Delay는 네트워크별 설정이며, 특정 네트워크의 값을 높이는 것을 Dfns와 상의할 수 있다고 한다. 변경 공지·이력은 답이 없다.
- 판단(2026-10-10 사용자, FQ-13과 대칭): Delay가 Dfns `Confirmed`의 reorg 여유분이므로(DQ-15) "네트워크별 Confirmation Delay ≥ 그 네트워크 finality"가 운영 전제 조건이다(m2-events.md). 값이 바뀔 때의 공지가 이 질문의 남은 부분이다.
- 문안(2026-10-11): [send/dfns-early-detection-2026-10-11.md](send/dfns-early-detection-2026-10-11.md) 3번에 함께 묻는다(DQ-38과 한 메시지), 보내지 않음.
- 문안(2026-10-13): [send/dfns-combined-2026-10-13.md](send/dfns-combined-2026-10-13.md) 2번(온프렘 Confirmation Delay를 정할 수 있는지·바뀔 때 미리 알리는지) — 보내지 않음.

### DQ-15 (P0) `Confirmed` 이후 reorg · 상태: 회신(2026-09-30)

> Confirmation Delay가 지나 `wallet.blockchainevent.detected`(status `Confirmed`)를 받은 뒤에도 reorg로 거래가 빠지거나
> 다른 블록에 다시 포함되는 경우, 어떤 이벤트나 상태로 알려줍니까? 아니면 Delay 이후에는 되돌려지지 않는다고 보장합니까?

- 출처: [Supported Networks](https://docs.dfns.co/networks) · [Automate Deposits](https://docs.dfns.co/solutions/automate-deposits)
- 영향: FINALIZED→FAILED(역전) 이벤트를 언제 낼지, BCM이 별도 감시를 둘지 정한다.
- 회신: 2026-09-30 Slack(설계 후속 회신) — Confirmation Delay가 reorg 방어 여유분이다. Delay보다 얕은 reorg는 Confirmed 전송에 영향을 줄 수 없다. 남는 위험은 Delay보다 깊은 reorg인데, 그 경우 지금은 감지하지 않으며 이미 Confirmed였던 거래가 되돌려졌다고 알리는 이벤트나 상태가 없다(reorg 웹훅 없음). Delay 이후의 Confirmed는 정산으로 취급한다. 고액 출금에 방어를 더하려면 (a) 감지 뒤 몇 블록 지나 txHash를 탐색기로 직접 다시 확인하거나 (b) 특정 네트워크의 Confirmation Delay를 높이는 것을 Dfns와 상의할 수 있다(네트워크별 설정).

### DQ-19 (P0) 출금 확정 기준 · 상태: 회신(2026-09-30)

> 전송 요청(`TransferRequest`)의 `Confirmed`는 문서상 "블록에 포함됨"입니다. 출금의 확정은 같은 거래의 온체인 이동 이벤트
> (`wallet.blockchainevent.detected`, `direction: Out`, status `Confirmed`)로 판단하려 합니다.
> ① 출금마다 이 이벤트가 항상 발행됩니까? ② 전송 요청과 이 이벤트를 연결하는 공식 키(`txHash` 등)는 무엇입니까?
> ③ 두 이벤트의 도착 순서가 바뀔 수 있습니까?
> ④ Transaction Monitoring은 전송 요청의 `Confirmed`를 "Successfully included in a block"으로, `wallet.transfer.confirmed` 웹훅 문서는 "confirmed on chain"으로 설명하며 네트워크별 Confirmation Delay를 안내합니다.
>   전송 요청의 `Confirmed`(와 `wallet.transfer.confirmed`)는 블록 포함 시점입니까, Confirmation Delay 경과 시점입니까?

- 출처: [Transaction Monitoring](https://docs.dfns.co/guides/developers/transaction-monitoring) · [Blockchain event detected](https://docs.dfns.co/api-reference/wallets/blockchain-event-detected) · [Transfer confirmed](https://docs.dfns.co/api-reference/wallets/transfer-confirmed)
- 영향: 출금 FINALIZED의 근거. 이벤트가 보장되지 않으면 출금 확정이 나오지 않을 수 있다. ④가 "Delay 경과"라면 전송 요청 `Confirmed`도 출금 확정 근거 후보가 되고, "블록 포함"이라면 지금 설계대로 온체인 이동 이벤트만 쓴다.
- 회신: 2026-09-30 Slack(설계 후속 회신) — ① 전송의 Confirmed는 네트워크의 Confirmation Delay가 지났다는 뜻이다(docs.dfns.co/networks의 네트워크별 N블록 깊이). Transaction Monitoring의 "블록에 포함됨" 표현은 부정확해서 고치는 중이고, 웹훅·Networks 문서가 정확하다. wallet.transfer.confirmed를 최종 신호로 쓰라고 한다(이미 Delay가 반영됨). ② 온체인 이동 이벤트로 판단할 수도 있지만, 출금 확정의 기준 신호는 wallet.transfer.confirmed로 하고 온체인 이벤트는 보조 원장 기록으로 쓰라고 권한다. ③ 둘은 txHash로 잇는다(전송 객체와 온체인 이벤트 모두에 있음, network도 함께 맞춘다). 거래 하나가 여러 온체인 이벤트(여러 log)를 낼 수 있으니 (network, txHash)로 묶은 뒤 방향·자산으로 거른다. ④ 두 이벤트는 순서가 바뀔 수 있다. 전달·재시도가 서로 독립이라, 각각 멱등하게 처리하고 한쪽이 다른 쪽을 기다리게 하지 말라고 한다. 근거: DFNS-ANS-32.

### DQ-41 (P0) Confirmed 전 reorg — 송금·조기 감지 입금 · 상태: 회신(2026-10-22)

> 브로드캐스트되어 블록에 들어간 출금(송금)이 Confirmed 전에 그 블록이 reorg로 빠지면 송금 상태는 어떻게 되고 어떤 웹훅이 오는가 — Broadcasted로 돌아가는가, Failed가 되는가, 다시 들어갈 때까지 그대로인가? 조기 감지가 켜진 네트워크의 입금에서 Included 거래가 빠지면 알리는 이벤트가 있는가, Confirmed가 오지 않을 뿐인가?

- 출처: [Automate Deposits](https://docs.dfns.co/solutions/automate-deposits)("unfinalized blocks can still reorg") · [Supported Networks](https://docs.dfns.co/networks)
- 영향: 송금이 더 크다(사용자 2026-10-21) — 빠진 출금을 나간 것으로 처리하거나, 나중에 다시 들어갈 수 있는 출금을 또 보내는 일(이중 송금)을 막아야 한다. Dfns 송금은 지금 조기 감지가 없어(DQ-38 2026-10-21 회신) 확정 때 컨펌됨·확정됨을 이어서 내므로 BCM 이벤트에는 드러나지 않지만, Dfns 송금 상태가 확정 전 reorg에서 어떻게 바뀌는지(BCM 안쪽 판단)는 모른다. 입금은 온프렘에서 조기 감지를 켤 때 입금중(컨펌됨) → 폐기됨을 낼 근거가 된다(ADR-0064).
- 지금 아는 것: Confirmed 뒤 reorg는 DQ-15 회신(2026-09-30 — Delay보다 얕으면 영향 없음, 깊은 것은 감지·알림 없음). Confirmed 전(Included 뒤) reorg는 처음 묻는다(이전 프로젝트 자료에도 없음). Fireblocks 쪽 같은 질문은 FQ-13(CONFIRMING 뒤 reorg — 일부 회신).
- 보냄(2026-10-21, 사용자 — DQ-25 답장과 같은 스레드에 이어서). 문안: [send/dfns-followup-2026-10-20.md](send/dfns-followup-2026-10-20.md) · 영문 [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md).
- 회신(2026-10-22 Slack, 사용자 전달): "we do not notify on reorg, we setup the confirmation delay so that "confirmed" transactions are past a reasonable reorg point and will really be final. Early detection on the other end may give you "wrong" information. Always consider the final state before crediting or retrying ("confirmed" or "failed"), all other are transition states and may change." — reorg는 알리지 않는다. Confirmation Delay는 Confirmed가 합리적인 reorg 지점을 지나 실제로 최종이 되도록 잡는다. 조기 감지는 "틀린" 정보를 줄 수 있다. 입금 반영이나 재시도 전에는 늘 최종 상태(Confirmed·Failed)만 보고, 그 밖의 상태는 모두 바뀔 수 있는 중간 상태다. 원문: [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md).
- 답하지 않은 것: 송금이 확정 전에 빠질 때 Dfns 송금 상태가 구체적으로 어떻게 바뀌는지(Broadcasted로 돌아가는지 등), 같은 거래가 다른 블록에 다시 들어갈 때 Included가 다시 오는지. 회신 취지는 "중간 상태로 판단하지 말 것"이라, 이 두 가지는 다시 묻지 않는다.
- 영향: ① 송금 — BCM은 중간 상태로 송금을 나간 것으로 보거나 다시 보내지 않는다(지금 설계와 같음: Dfns 송금 컨펌됨은 확정 때 이어서 내고, 결과를 모르면 재전송 없이 보류). ② 조기 감지 입금 — Included를 "입금중(컨펌됨)"으로 내면, reorg로 빠져도 reorg 자체를 알리는 통지는 없다(이후 상태 변화·다른 블록 재포함 때 이벤트가 오는지는 이번 회신으로 확인되지 않았다). 그래서 온프렘에서 조기 감지를 켤 때 Included 뒤 Confirmed가 오지 않는 입금을 어떻게 닫을지(기한 뒤 보류·경보 — 판단 불가는 보류 원칙, 자동으로 폐기됨을 내지 않음) 설계가 필요하다(ADR-0064 질문 1 후속).

### DQ-20 (P2) 체인 finality 신호 · 상태: 미문의

> Ethereum·Base의 체인 finality(`finalized` 블록) 도달을 알려주는 상태나 이벤트를 제공하거나 계획하고 있습니까?

- 출처: [Transaction Monitoring](https://docs.dfns.co/guides/developers/transaction-monitoring)
- 영향: 고액 거래에 Delay보다 강한 기준이 필요할 때, 자체 RPC 없이 처리할 수 있는지 정한다.

## Fireblocks

### FQ-06 (P0) 확정 임계와 `numOfConfirmations` · 상태: 일부 확인(직접 시험 2026-10-07, 문서 2026-10-20), 나머지 미문의

> 자산별 confirmation 임계(DCCP)의 기본값과 설정 범위는 무엇입니까(Ethereum·Base, ETH·USDC)?
> `numOfConfirmations`는 어느 시점 기준의 값이며, `COMPLETED` 상태는 임계 도달을 의미합니까?

- 출처: [Define confirmation policy](https://developers.fireblocks.com/docs/define-confirmation-policy) · [Transaction statuses](https://developers.fireblocks.com/reference/statuses)
- 영향: Fireblocks 경로 FINALIZED 판정식과 기본 임계.
- 직접 시험(2026-10-06 사용자 결정 — impl 계약 테스트, 실행은 사용자 지시): `numOfConfirmations`가 어떻게 늘어나는지와 `COMPLETED`가 되는 시점의 값(Ethereum·Base Sepolia, ETH·USDC). 벤더 답 필요(2026-10-07 당시): 임계(DCCP) 기본값과 설정 범위, `COMPLETED`가 임계 도달을 뜻한다는 보장 — 2026-10-20 Ethereum 기본값·범위는 문서로 확인됨, 지금 남은 것은 아래 "남은 확인" 줄.
- 문서로 확인한 것(2026-10-20, ADR-0064 3.1 — 정책 서식 문서는 공개, Help Center 문서는 2026-05-19 내려받은 이전 프로젝트 사본으로 읽음): 확정 정책(Deposit Control & Confirmation Policy)은 workspace 단위이고 바꾸려면 정책 서식을 Fireblocks 지원팀에 내 검토·승인을 받는다. 들어오는 거래와 나가는 거래 모두에 적용된다("required for incoming and outgoing transactions to clear"). Ethereum 기본 1확인(EVM 기본 정책 — Help Center [Default DCCP](https://support.fireblocks.io/hc/en-us/articles/10883496786204-Default-Deposit-Control-and-Confirmation-Policy) 사본), 권장 60확인("2-epoch timeframe, which is the chain's finality period"), Ethereum 상한 100, Ethereum 테스트넷 상한 30, EVM 하한 1. 출처: [Define confirmation policy](https://developers.fireblocks.com/docs/define-confirmation-policy), Help Center [Build a custom DCCP](https://support.fireblocks.io/hc/en-us/articles/10883650908572-Build-a-custom-Deposit-Control-and-Confirmation-Policy)·[Blockchain confirmation limitations](https://support.fireblocks.io/hc/en-us/articles/10883778988060-Blockchain-confirmation-limitations). 그래서 "기본값·설정 범위"는 Ethereum에 한해 문서로 답이 됐다 — Base 값은 이 사본에서 확인하지 않았다.
- 사용자 전달(2026-10-20): 시험 workspace의 확인 수는 시험을 위해 줄인 값이고, 맞춤 정책 적용은 이미 시험했다(새 시험 없음). 시험 기록·적용한 값은 저장소에 없다(사용자 전달로만 기록).
- 남은 확인(묻거나 운영 workspace 설정 때 확인): 운영 workspace에 실제로 적용할 값(Ethereum 60 — ADR-0064 질문 5)과 Base 값, `COMPLETED`가 정책 확인 수 도달 시점과 같은지의 보장, 정책 변경이 이미 진행 중인 거래에 적용되는 방식, 적용까지 걸리는 시간·변경 이력.
- 직접 시험 결과(2026-10-07, US 테스트넷 workspace, 1회 관찰·보장 아님): Ethereum Sepolia ETH·USDC는 CONFIRMING(확정 0→1) 뒤 COMPLETED일 때 numOfConfirmations 3, Base Sepolia ETH·USDC는 첫 조회(약 18초 뒤)에 이미 COMPLETED·1(앞 단계는 못 봄)(FB-TX-05). 기록: [fb-direct-test-2026-10-07-fq06-07-12.md](fb-direct-test-2026-10-07-fq06-07-12.md). 남은 확인은 아래 "남은 확인" 줄.

### FQ-13 (P1) 완료 후 역전 알림 · 상태: 회신(2026-07-03·2026-07-17 Slack, 2026-07 담당자 — 일부), 나머지는 나중에 문의, P0→P1

> `COMPLETED` 이후 reorg가 생기면 어떤 웹훅과 상태로 알려줍니까? incoming `REJECTED`가 관리자 unfreeze로 풀리면 어떤 웹훅이 옵니까?

- 출처: [Transaction statuses](https://developers.fireblocks.com/reference/statuses)
- 영향: ADR-0006의 FINALIZED→FAILED, REJECTED→CONFIRMED 전이의 입력.
- 판단(2026-10-10 사용자): 운영 workspace는 네트워크별 확인 수 임계를 finality 이상으로 두어야 하며, 그 설정이 확인된 운영 환경에서는 `COMPLETED` = 최종 확정이다(확인 전에는 충족으로 보지 않음 — m2-events.md 3.2·architecture.md 4.4)(테스트넷 workspace의 확인 3은 시험용으로 낮춘 값 — fb-direct-test-2026-10-07-fq06-07-12.md R1·R2). 그래서 `COMPLETED` 뒤 얕은 reorg는 운영 설정이 맞는 한 생기지 않는 경우로 보고 우선순위를 낮춘다 — 대신 "운영 workspace의 확인 수 임계 ≥ 그 네트워크 finality"가 운영 전제 조건이다(m2-events.md). `COMPLETED` 전 얕은 reorg의 동작은 아래 두 회신으로 답을 받았다(처음 기록: "`CONFIRMING` 유지와 `blockInfo`(블록 해시) 변경이 예상 동작이다(사용자 설명 — 다른 팀이 받은 회신의 원문 확보·근거 등록 전이라 자동 처리의 전제로 쓰지 않는다)" — 역사 메모). reorg로 빠진 거래의 상태는 공개 하위 상태 문서의 `DROPPED_BY_BLOCKCHAIN`("mined but dropped" 포함)이 관련 — 근거 등록안 제출(2026-10-10).
- 회신 1(2026-07-03 Slack, Fireblocks CSM — 백엔드 팀 확인, 이전 프로젝트에서 받은 답): `CONFIRMING`인 거래는 reorg가 생겨도 대개 `BROADCASTING`으로 돌아가지 않는다("generally does not move back to the BROADCASTING state"). reorg로 거래가 빠지면 실패·빠짐·만료로 표시한다(예: 하위 상태 `DROPPED_BY_BLOCKCHAIN`) — 기다리는 여유 없이 바로 바꾼다. 같은 스레드에서 "빠졌다가 다시 들어가는 경우·확인 수가 1에서 0으로 줄어드는 경우"를 되물었으나 그 부분의 답은 없었다. Slack 원문은 저장소에 없다(이전 프로젝트 기록에만 있음). 근거: FB-ANS-01.
- 회신 2(2026-07-17 Slack, Fireblocks 담당자 — 사용자 전달 2026-10-11): `CONFIRMING`인 들어온 거래가 reorg로 다른 블록에 다시 들어가면 — ① `numOfConfirmations`는 줄지 않는다(새 값이 저장된 값보다 클 때만 반영하고, reorg 뒤 더 낮은 값은 버린다. 새 체인이 이전 최고값을 넘을 때까지 멈춰 있다가 다시 오른다. 자산의 필요 확인 수에서 멈춘다). ② `blockInfo`(blockHash·blockHeight)는 새 블록에서 다시 관찰될 때 새 블록으로 바뀌고, 이 갱신은 "줄지 않음" 규칙을 받지 않는다 — 그래서 잠시 새 블록의 `blockInfo`와 옛 블록에서 이어진 확인 수가 함께 보일 수 있다. 상태는 내내 `CONFIRMING`이다. ③ EVM과 UTXO에서 고객에게 보이는 동작은 같다 — 내부에서는 UTXO 체인은 인덱서가 버려진 블록을 찾아 거래를 새 블록에 다시 등록하고, EVM 체인은 확인 이벤트 흐름을 쓴다고 했다("Internally the data sources differ"). ④ 원래 블록이 버려지고 거래가 다시 들어가지 않으면 `FAILED` + `DROPPED_BY_BLOCKCHAIN`으로 옮긴다(FB-TX-12와 같은 방향). Slack 원문은 저장소에 없다. 근거: FB-ANS-02.
- 회신 3(2026-07 Fireblocks 담당자, 이전 프로젝트 문서(waas-wiki `blockchain-manager/docs/BC/Fireblocks QnA/01-qna.md`의 '담당자 확답 (2026-07)' 절)에 한국어 요약만 있고 원문은 없다 — Fireblocks 담당자에게 받은 답이 맞다는 것은 사용자 확인(2026-10-11)): ① 종결(확정·실패) 뒤에도 체인에 변화가 생기면 거래 객체(`blockInfo` 포함)는 갱신된다. ② `BLOCKED`는 최종이다(정책에 막힌 출금, 자금은 바로 풀림, 이후 전이 없음). ③ `REJECTED`는 방향에 따라 다르다 — 출금은 최종(자금 바로 반환), 들어온(incoming) `REJECTED`(동결)는 최종이 아니라 보류이고 Admin이 해제(unfreeze)할 때까지 자금이 묶이며 결과가 바뀔 수 있다. ④ 동결·해제를 포함한 status/subStatus 변화는 `transaction.updated` 웹훅을 일으키고 `GET /v1/transactions/{txId}`에도 반영된다(`transaction.updated`는 요약의 표현 그대로다 — 정확한 이벤트 값과 웹훅 버전은 원문이 없어 확인하지 못했다. Webhooks v2의 상태 이벤트는 `transaction.status.updated`(FB-WH-05 문서의 이름 표)이고, 동결·해제에 v2에서 어떤 이벤트가 오는지는 확인 질문으로 남긴다). ⑤ `numOfConfirmations`는 줄지 않고, reorg로 다시 채굴되면 `blockInfo`가 새 블록으로 바뀌고 `CONFIRMING`을 유지하며, 다시 채굴되지 못하면 `FAILED` + `DROPPED_BY_BLOCKCHAIN`이다(회신 2와 같은 내용). 근거: FB-ANS-03.
- 우선순위(2026-10-11 사용자): 남는 질문 가운데 "`COMPLETED` 뒤 reorg"는 낮춘다(P2) — 사용자는 운영 전제(확인 수 임계 ≥ finality)를 적용한 환경에서 확정 뒤 되돌림 위험을 낮은 우선순위로 받아들이기로 했다(정책 판단·위험 수용 — 벤더 `COMPLETED`·설정한 확인 수가 이더리움 합의의 finalized와 같다는 보장은 아니다). 그래서 벤더에 먼저 묻지 않는다. 대신 그 전제를 배포 전 점검 목록에 넣고(설정 실수·Dfns Confirmation Delay·L2 체인 대비), BCM의 `REVERSED` 처리는 안전장치로 그대로 둔다. 나머지 남는 질문(블록이 바뀔 때 웹훅·`lastUpdated`·`blockchainIndex`, 레그별 빠짐)은 P1 그대로.
- 세 회신이 답하지 않은 것(나중에 물을 때 남는 질문): `COMPLETED` 뒤 reorg로 빠지면 어떤 상태·웹훅이 오는지, 다시 들어간 거래의 `blockInfo`가 바뀔 때 웹훅(`transaction.status.updated`)이 오는지와 `lastUpdated`가 바뀌는지, 새 블록에서 `blockchainIndex`도 새 값으로 바뀌는지, `COMPLETED` 뒤 체인 변화로 객체가 갱신될 때 status가 무엇이 되는지(회신 3 ①은 갱신된다는 것까지). incoming `REJECTED`의 unfreeze 알림은 회신 3 ④로 답을 받았다(v2에서 오는 이벤트 값 확인만 남음). 묶음 J의 Sepolia USDC 거래에서는 들어온 Transfer 로그마다 별도 Fireblocks 거래가 보였다(FB-TX-20, 직접 시험 1회) — 그렇다면 같은 체인 거래가 빠질 때 그 거래의 레그별 Fireblocks 거래가 모두 함께 `FAILED` + `DROPPED_BY_BLOCKCHAIN`이 되는지, 일부만 먼저 바뀌어 올 수 있는지(2026-10-11 추가 — BCM은 지금 빠짐 하나로 그 체인 거래의 열린 레그를 모두 닫는다).
