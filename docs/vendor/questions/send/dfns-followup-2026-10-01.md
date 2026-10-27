# Dfns 되묻기 — 체인 사건 식별 (DQ-09) (Slack, 설계 후속 2 회신 스레드)

> 상태(2026-10-01): 보내지 않기로 했다 — SaaS 입금 관찰에서 `index`가 체인의 log index와 같아 묻지 않는다(webhooks.md DQ-09).

> 묻지 않기로 한 것(2026-10-01 사용자 결정): DQ-17(생성 직후 List Wallets 반영 보장) — 답이 와도 지금 설계(목록에서 못 찾으면 재생성하지 않고 격리, m1-wallet.md §6.5)가 바뀌지 않고, SaaS 재측정에서도 생성 응답 직후 첫 조회에 8회 모두 보였다. 운영에서 격리가 자주 생기면 그때 묻는다. DQ-33(미생성을 보장하는 오류) — 오류 코드 문서의 원인 설명으로 짐작할 수 있고, 보장이 확인되지 않았으므로 모든 생성 오류는 판단 불가로 두고 목록 확인 뒤 못 찾으면 격리한다(안전 조건 유지). DQ-16은 답이 충분하고, DQ-29 ④⑤는 M4 전에 별도 확인한다(webhooks.md DQ-29). 설계 후속 2 회신 근거: DFNS-ANS-14·DFNS-ANS-15·DFNS-ANS-16.

<details><summary>역사 메모 — 이 파일의 이전 판들 (DQ-17·DQ-33 되묻기, SaaS 관찰)</summary>

> (역사 메모 — 입금 관찰 전 질문) 질문: DQ-09 한 건 — EVM 웹훅(wallet.blockchainevent.detected)의 index가 항상 오는지, 빠지면 언제인지, 같은 거래 안의 같은 지갑·방향·자산·금액 이동을 무엇으로 구별하는지. 이유: 지금 설계는 index가 없는 체인 사건을 자동 처리하지 않고 격리하므로(architecture 4.2), index가 자주 빠지면 입금 처리가 막힌다. 공개 스키마는 index를 선택 필드·string으로만 밝힌다(DFNS-HIST-01). DQ-09 ③(timestamp·value 형식)은 묻지 않고 SaaS 실측 payload로 먼저 확인한다.
> (역사 메모 — 입금 관찰 전 안내, 지금은 보내지 않음) 내부 메모 — 설계 후속 2 회신 스레드(API 동작 스레드)에 단다. 영문판 [dfns-followup-2026-10-01.en.md](dfns-followup-2026-10-01.en.md)의 `---` 사이 블록을 붙인다. **아직 보내지 않음 — 2026-10-01 사용자 결정으로 SaaS 입금 시험(Erc20Transfer의 index 확인) 뒤 보낼지 정한다. 스테이블 코인만 다루므로 질문은 ERC-20에 맞춰 다시 쓴다(webhooks.md DQ-09).**
> **2026-10-01 재측정 결과로 다시 썼다(아직 보내지 않음, 보낼지는 사용자 결정).** 1번(DQ-17)은 재측정 결과 생성 응답 직후 첫 목록 조회에서 8회 모두 보였다(생성 호출 1272~3052ms, 첫 scan 1쪽·소요 297~866ms, 응답 기준 완료 +299~+866ms — 지난 2~3초는 거의 생성 호출 시간이었다; 응답 시점에 이미 반영됐는지는 단정 못 함, 작은 표본·1쪽·SaaS, 원본 dfns-observations-2026-10-01-r2.txt). 그래서 반영 상한 대신 "바로 반영이 보장인지"로 줄였다. 페이지 일관성 질문은 작은 표본에서 문제가 없었고 지금 설계(못 찾으면 격리)로 안전해 뺐다. 2번은 DQ-09(체인 사건 식별, P0)를 새로 넣었다 — index 없는 체인 사건은 지금 자동 처리하지 않고 격리한다(architecture 4.2). DQ-33(미생성을 보장하는 오류)은 오류 코드 문서의 원인 설명으로 짐작할 수 있고 지금 설계로 안전해 보내는 문안에서 뺐다. 넣으려면 이 문장을 3번으로 붙인다: "We'd like to treat only the errors that guarantee no wallet was created as failures without checking List Wallets. Which Create Wallet errors guarantee that no wallet was created?"
> (이전 판 메모) **2026-10-01 SaaS 계약 테스트 관찰값을 넣어 다듬었다.** 관찰은 SaaS에서 한 번 본 사실이지 보장이 아니고 온프렘 release 동작도 아니다(ADR-0007) — evidence로 등록하지 않는다. 관찰: 생성 요청 시작부터 2073~2674ms 뒤 목록에 보임(3회, 생성 응답 시간 포함, 500ms 간격 조회), 페이지 크기 2·5~6쪽 조회 중 생성 3회 모두 겹침·빠짐 0(지갑 8~11개 표본), 400(externalId 144자)·401 뒤 2초 뒤 전체 목록에 지갑 0개(SDK가 사용자 액션 서명 단계 오류를 그대로 전파해 4xx 단계 불명, 403 미시험). 원본: 구현 세션 scratchpad dfns-observations-2026-10-01.txt. 문서 리뷰 60차 반영: 목록에서 못 찾은 것을 미생성으로 단정하지 않음, List Wallets를 keyset으로 전제하지 않고 paginationToken으로 씀, 질문마다 사유를 붙임. "어느 단계에서 실패했는지"는 Dfns에 묻지 않는다 — 우리 호출 기록으로 확인할 문제로 본다(우리 판단). 벤더 HTTP 흐름(공개 문서): 사용자 액션 서명은 POST /auth/action/init(challenge 받기) → POST /auth/action(user action token 받기) → 본 요청의 X-DFNS-USERACTION 헤더에 token을 넣는 별도 요청들이다([User Action Signing flows](https://docs.dfns.co/api-reference/auth/signing-flows), DFNS-AUTH-01 — SaaS 최신 문서 기준이며, 이 근거는 실패한 요청을 SDK 예외에서 가를 수 있다는 것까지는 말하지 않는다). 우리 구현 과제(벤더 사실 아님): 지금 SDK 예외(DfnsException)만으로는 실패한 요청 경로가 보이지 않아, 어느 요청에서 실패했는지 남기는 방법을 구현 세션이 검토한다.
> 지금 질문: 1번 DQ-17(생성 응답 직후 List Wallets 반영이 보장인지, 온프렘도 같은지 — 목록에 없다고 재생성하면 중복 지갑이 생길 수 있어서), 2번 DQ-09(EVM 웹훅의 index가 항상 오는지, 같은 거래의 같은 금액 이동을 구별하는 필드). 안전 조건은 그대로다 — 미생성을 보장하는 오류가 확인되지 않았으므로 모든 생성 오류는 판단 불가로 두고 목록 확인 뒤 못 찾으면 격리한다(m1-wallet.md §6.5). DQ-16은 답이 충분해 묻지 않는다. DQ-29 ④⑤는 미회신이며 M4 전에 별도 확인한다(webhooks.md DQ-29). 회신 근거: DFNS-ANS-14(지갑 생성 복구)·DFNS-ANS-15(웹훅 서명)·DFNS-ANS-16(Wallet History).
> (역사 메모 — 처음 판의 안내) 되묻기: DQ-17 ②③(권장 복구가 List Wallets 대조라, 생성 응답 뒤 목록 반영 상한과 조회 중 페이지 일관성이 그 복구의 안전 조건이다 — 관찰만으로는 보장이 아니다), DQ-33 ②("만들어지지 않았음"을 보장하는 오류 — 4xx면 목록 확인 없이 실패로 처리해도 되는지. m1-wallet.md §6.5 확정 거절 허용 목록의 근거). DQ-16은 답이 충분해 묻지 않는다. DQ-29는 회신(일부)이다 — ④(`nextPageToken` 유효 기간·재사용, 조회 중 누락·중복)와 ⑤(Org 이력이 지갑별 이력과 같은 이벤트 집합·보장인지)는 미회신이며, 처음 판은 지갑 생성 복구에 한정하고 M4 전에 별도 확인한다(webhooks.md DQ-29). 회신 근거: DFNS-ANS-14(지갑 생성 복구)·DFNS-ANS-15(웹훅 서명)·DFNS-ANS-16(Wallet History).

</details>

---

체인 사건 식별(DQ-09)에 대해 하나 여쭙니다.

입금 중복을 거를 때 txHash와 사건의 index로 같은 사건인지 판단하려 합니다. 공개 스키마에서 index는 선택 필드로 되어 있어서, Ethereum·Base 같은 EVM 네트워크의 wallet.blockchainevent.detected에 index가 항상 들어 있는지, 빠질 수 있다면 언제인지 궁금합니다. 또 한 거래 안에 같은 지갑·방향·자산·금액의 이동이 둘 이상 있으면 어떤 필드로 구별하면 되는지 알려 주시면 좋겠습니다.

---
