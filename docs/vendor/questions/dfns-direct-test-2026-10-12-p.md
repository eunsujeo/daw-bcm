# 기록 — Dfns 직접 시험 묶음 P: 정책 거절(Rejected)·차단·가스 부족 실패 전송 (2026-10-12)

> DFNS-TX-10(Rejected = 정책 승인 단계 거절 — 자금 미이동·최종 여부는 문서에 없음)·DQ-04 회신(DFNS-ANS-29 — 정책 거절을 Failed의 한 경우로 설명)·DFNS-TX-09(실패 시각 전용 필드 없음)의 빈틈을 관찰로 줄이려고, impl이 만든 계약 시험 `DfnsPolicyObservationTest`(묶음 P)를 사용자 지시로 vendor-qa가 impl 창에서 실행했다 — 2026-10-12 09:23:24Z~09:30:01Z(KST 18:23~18:30), 완료(complete true, gaps 없음). P1의 승인 거절은 사용자가 Dfns 대시보드에서 직접 눌렀다(사용자 결정 — 승인자를 사람 사용자로).
> 환경: Dfns **SaaS sandbox**, Ethereum Sepolia. 정책은 시험 전용 지갑 W 하나에만 걸었고(Wallets:Sign 정책, walletId 필터 = W) 각 경우가 끝날 때 지웠다. 가스 없는 지갑 G(묶음 O4에서 만든 것)를 P3에 다시 썼다. 웹훅은 사용자 Dfns 웹훅(사건 목록으로 확인).
> 앞선 실행 둘: 08:22Z는 서비스 계정이 둘이라 승인자를 정하지 못해 쓰기 전 멈춤. 08:24Z는 W를 만들고 준비 송금(USDC 0.02·ETH 0.0002, 둘 다 Confirmed)한 뒤, 서비스 계정 승인자 정책 생성이 HTTP 400 "Cannot create policy with service account approvers: feature not enabled."로 거절돼 멈춤(정책 없음). 이번 실행은 그 W를 다시 썼다(준비 송금 없음).
> 관찰은 이 sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release는 확인하지 않았다.
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/dfns/policy-reject/20261012T092324Z-45957f28/`(manifest.json·001~066 원 응답·decision-wait.txt), 앞선 실행 `…/20261012T082229Z-c87d54e7/`·`…/20261012T082411Z-d96797a2/` — 빌드 산출물, 커밋하지 않음. vendor-qa가 원 응답을 직접 읽어 대조했다. 지갑·사용자 id·주소는 옮기지 않았다.
> 근거: DFNS-TX-12(R2, 보조 R1·R3·R4·R5·R6·R7)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | P1 — W에 RequestApproval 정책(승인자 = 사람 사용자 하나, 서비스 계정 승인 불가) 생성 → W에서 A로 USDC 0.01 Transfer Asset | 정책 Active, 전송 생성(`Pending`, `approvalId` 있음) |
| C2 | P1 — 사용자가 대시보드에서 그 승인을 Reject(값 `Denied`) → 전송·승인 재조회, 같은 `externalId`로 같은 요청 다시 → 정책 삭제 | 모두 200 |
| C3 | P2 — W에 Block 정책 생성 → 같은 송금 요청 → 정책 삭제 | 송금 요청이 HTTP 412 |
| C4 | P3 — G(ETH 0)에서 A로 USDC 0.005 | 생성 응답 `Failed` |
| C5 | 경우마다 앞뒤 USDC 잔액·nonce(latest·pending, Sepolia RPC), 이력, 웹훅 사건 목록 | 200 |

## 관찰

| # | 관찰 |
|---|---|
| R1 | (P1 승인 대기) 전송은 만들 때 `Pending`, `approvalId`가 있었고 txHash가 없었다. 웹훅 사건은 `wallet.transfer.requested` → `policy.triggered`(status ApprovalRequired, reason "Rule always triggered.") → `policy.approval.pending` 순이었다. |
| R2 | (P1 거절) 사용자가 Reject한 뒤 승인은 `Denied`(결정자 = 그 사람 사용자), 전송은 **`Rejected`, `reason` "blocked by policy"**, txHash 없음이었고 `dateRequested`와 **`datePolicyResolved`**(09:24:28.555Z)가 있었다(`dateBroadcasted`·`dateConfirmed` 없음). 웹훅은 `policy.approval.resolved` → **`wallet.transfer.rejected`**였다(`wallet.transfer.failed`가 아님). |
| R3 | (P1 자금·nonce) 거절 전후와 다시 확인할 때 W의 USDC 잔액(0.02)과 nonce(latest·pending 모두 0)가 그대로였다 — 자금이 움직이지 않았고 nonce를 쓰지 않았다. 이력에 그 전송은 없었다. |
| R4 | (P1 같은 externalId 다시) 거절된 전송과 같은 `externalId`·같은 내용으로 다시 요청하면 **같은 전송을 `Rejected` 그대로** 돌려줬다(새 전송이 생기지 않음). |
| R5 | (P2 차단) Block 정책이 걸린 송금 요청은 **HTTP 412 "Blocked by policy"**(details.reasons "Rule always triggered.")로 바로 거절됐다. 그런데 웹훅 사건 목록에는 그 요청의 `wallet.transfer.requested`(전송 id 있음)와 `policy.triggered`(status Blocked)가 있었고, 그 전송의 rejected·failed 사건은 없었다. 잔액·nonce는 그대로였다. |
| R6 | (P3 가스 부족) G의 USDC 송금은 생성 응답부터 **`Failed`, `reason` "INTERNAL_ERROR: insufficient funds"**, txHash 없음, `dateRequested`만 있었다. 웹훅은 `wallet.transfer.requested` → **`wallet.transfer.failed`**(요청 약 1초 뒤). 잔액·nonce 그대로. |
| R7 | (정리) 두 정책 모두 삭제 응답을 받았고 manualCleanup은 비었다. 조직의 기존 정책(다른 활동 종류)은 건드리지 않았다. |
| R8 | (P2 뒤 읽기 — 추가 실행 2026-10-12 10:34:08Z~10:37:10Z, 읽기 전용 `DfnsBlockedReadObservationTest`, 원 기록 `…/dfns/policy-blocked-read/20261012T103408Z-3cede0fe/`) R5의 412 요청 뒤 사건 목록에 남은 전송을 Get Transfer로 3분 간격 두 번 읽었다. 두 번 모두 **`Rejected`, txHash 없음**, `reason` "Rule always triggered.", `dateRequested`(09:24:43.536Z)만 있고 `datePolicyResolved`·`dateBroadcasted`·`dateConfirmed`는 없었다 — 요청 약 70분 뒤 두 조회에서도 `Rejected`였고, 브로드캐스트를 나타내는 txHash·`dateBroadcasted`는 없었다(체인·nonce 대조와 그 사이 상태 변화는 보지 않았다). |

## 읽는 법

- R2·R3: 이번 실행에서 정책 승인 거절은 `Failed`가 아니라 **`Rejected`**로 끝났고, 자금·nonce는 그대로였으며 거절 웹훅은 `wallet.transfer.rejected`였다. DQ-04 회신(DFNS-ANS-29)의 "정책 거절도 Failed"와 다른 모습이다 — 회신이 가리킨 정책 거절이 이 경우와 같은지(예: Block 정책)는 이 시험만으로 말할 수 없다.
- R2: 이번 `Rejected` 응답에도 `datePolicyResolved`(09:24:28.555Z)가 있었다. 필드 자체는 DFNS-TX-09에 등록돼 있지만 문서 설명은 '정책 검토자가 승인한 시각'이라, 거절 응답에서 이 값이 거절 시각을 뜻하는지는 확인이 필요하다.
- R4: 거절된 전송과 같은 키로 다시 보내면 새 송금이 아니라 거절된 그 전송이 돌아왔다(DQ-13 회신 — 같은 externalId 같은 내용은 같은 전송 — 과 맞는 모습).
- R5: Block 정책은 API가 412로 거절했지만 벤더 쪽에는 전송 사건이 남았다 — 응답만 보면 전송이 없는 것처럼 보이지만, 웹훅·목록에는 그 전송이 나타날 수 있다. 그 전송은 약 70분 뒤 두 번 읽었을 때 `Rejected`·txHash 없음이었다(R8) — 그 뒤에 바뀌는지는 보지 않았다.
- R6: 가스 부족 실패는 묶음 O4와 같은 모습이었고 이번에는 실패 웹훅이 요청 약 1초 뒤에 왔다.
- 이 시험이 답하지 않은 것: 거절 뒤 시간이 오래 지난 뒤의 상태, 사람 승인 Approve 경로, 여러 승인자·자동 거절 시간(autoRejectTimeout), 온프렘.
