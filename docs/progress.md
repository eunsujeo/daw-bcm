# 진행 기록

leader·impl이 새로 시작할 때 먼저 읽는다. 결정 내용은 여기 옮기지 않고 정본 문서를 가리킨다.

## 지금 단계
- 사용자가 `docs/design/sequences/transfer.md`를 리뷰하는 중이다. 3절까지 봤고 다음은 4절(제출)이다. 리뷰에서 나온 수정은 반영해 병합했다.

## 끝난 것
- S0~S2c: 시퀀스 문서 `common`·`account`·`ledger`·`transfer`·`deposit`·`events`(`docs/design/sequences/`).
- 2026-10-30~11-02 송금 리뷰 반영: 같은 키 동시 요청, 사람이 닫기 없앰, Dfns에서 벤더에 생겼는지 모르면 같은 벤더 요청 키로 다시 보내 찾음, 출금 Pool은 주소 묶음(돌아가며 고름), 용어 정리.
- 2026-11-02 송금 리뷰 묶음 1: 내부 상태 `DROPPED` 따로 둠(밖과 같은 이름으로 나감), 용어(전파됨·보냄 표시·벤더 요청 키·BCM 원장).
- 2026-11-02 송금 리뷰 묶음 2: 4·5절 제목 줄임, transfer.md 밖 옛 용어(보냄 표시·벤더 요청 키) 맞춤.
- 벤더 그림 옮김·갱신(`docs/vendor/diagrams/`).
- 2026-11-02 송금 거래 상태에 `FAILED` 추가(`DROPPED`는 체인에서 빠짐만) — 명세·CORE 약속 문서·`transfer.md` 3.1절. CORE 협의는 사용자.

## 다음 할 일
1. `transfer.md` 사용자 리뷰 계속(4절부터) → 수정은 모아서 한 브랜치.
2. 사용자 리뷰: `deposit.md`·`events.md`·`account.md`(읽을 순서는 leader가 안내).
3. 운영 설계 O1~O6(처음부터, 기존 명세 참조 안 함): O1 사람이 할 일 목록 → O2 운영 경로·최소 API(사용자 결정) → O3 송금 보류 → O4 입금 보류 → O5 그 밖 → O6 명세·안내.
4. F1(account 모듈 + `bcm-scheduler` 앱 추가) — 표 설계를 먼저 사용자에게 확정.

## 기다리는 것·정할 것
- CORE와 협의: 확인 기한(= 미처리 확정을 불일치로 보는 시간), 503 재시도 정책.
- CORE 안내 문서(Claude Doc "BCM 계약 변경 안내")에 넣을 것: ack 방식, 사람 닫기 없앰(`closedBy`·`OPERATOR_CLOSED`), 출금 Pool 문구, FAILED 상태 추가(DROPPED 뜻 좁힘).
- 정하지 않음: 벤더 시험 자원 정리, 회수 중 503이 길 때 경보 기준, 운영 Fireblocks 쓰기 한도, 끝날 길 없는 송금 보류 처리(운영 설계).
