# DB 함수·트리거 분류 (main 11ce6b5b 기준)

세는 법: `sql/ddl` 49개 파일. 같은 이름을 다시 정의하면 마지막 하나로 셌다(두 번 정의된 `bcm_fn_bal_rcnl_m_guard`·`bcm_fn_chn_rpc_permit`).
결과: **함수 153개, 트리거 112개**(커밋 때 도는 지연 트리거 28개 포함). 트리거는 자기가 부르는 함수의 분류를 따른다.

## ① 요약

| 분류 | 함수 | 트리거 | 한 줄 |
|---|---:|---:|---|
| A 돈 안전 필수 | 117 | 100 | 앱 버그가 있어도 DB가 막아야 하는 규칙 |
| ㄴ 그중 대사 쪽 | 27 | 16 | 돈은 안 움직이지만 대사 결과가 틀리지 않게 막음(A 안에서 가장 약한 쪽) |
| B 권한 경계 | 3 | 0 | 정의자 권한 함수 — 표 권한 대신 좁은 문 하나 |
| C1 옮기면 DB에서 지울 수 있음 | 18 | 12 | 시각 채우기, 호출 한도, 모양 검사, 운영 절차 |
| C2 앱에 이미 같은 계산이 있으나 DB에 남아야 함 | 15 | 0 | A 가드가 안에서 부르는 도우미라 지우면 A가 깨짐 |
| 합계 | 153 | 112 | |

결론: 앱으로 옮겨서 실제로 줄일 수 있는 것은 **함수 18개·트리거 12개**뿐이고, 옮겨도 함수 135개·트리거 100개는 남는다.
DBA 검수는 "개수를 줄이기"보다 "남는 것이 어떤 모양인지 설명하기"(④)가 중심이 되어야 한다.

## ② 기능별 묶음

### 공통 (작업 잡기·처리 문맥·이벤트·기록 보존)

| 이름(묶음) | 하는 일 | 분류 | 이유 |
|---|---|---|---|
| `deny_change`(트리거 8)·`intl_insert_only`(트리거 4) | 쌓기만 하는 표 12개의 수정·삭제 거절 | A | 웹훅 원문·벤더 호출·정지 이력 등 증거가 지워지면 사고 뒤 되짚을 수 없음 |
| `lease_assert`·`lease_m_guard` | 작업 잡기: 빈·만료 행만 잡고 번호(token) +1, 쓸 때마다 다시 확인 | A | 두 인스턴스가 같은 일을 동시에 하면 이중 송금·이중 이벤트 |
| `prcs_begin`·`prcs_ctx`·`prcs_finished`·`input_has_prcs`·`inpt_prcs_m_guard` | 입력 하나를 처리하는 트랜잭션이 "내가 잡은 입력"을 먼저 선언, 결과는 그 입력을 끝내는 트랜잭션에서만 | A | 잡은 사람이 바뀐 뒤 늦게 도착한 쓰기를 커밋에서 거절 |
| `evnt_otbx_l_insert`·`evnt_otbx_l_guard` | 이벤트 줄: 순번은 앞 줄이 있을 때만, 발행 표시는 한 방향 | A | CORE에 가는 이벤트의 빠짐·순서 뒤바뀜 방지 |
| `bctx_m_guard`·`bctx_child` | 거래 묶음(부모) 추가만, 커밋 때 자식이 있는지 대조 | A | 입금·송금 기록이 부모 없이 남는 것 방지 |
| `hold_l_guard` | 보류 해결은 한 번 채우기만 | A | 보류를 지워 자동 처리가 다시 도는 것 방지 |
| `prvd_rls_m_guard`·`rls_drn_busy` | 벤더 연결 전환은 정해진 순서로만, 완료는 돌던 작업이 모두 끝난 뒤 | A | 전환 중 옛·새 연결이 같은 일을 함께 하는 것 방지 |
| `rls_share` | 활성 연결 행을 공유 잠금으로 읽기만 | B | 네 앱에 연결 표 UPDATE 권한을 주지 않으려고 |
| `prvd_rls_m_history` | 전환 완료 때 이력 한 줄 자동 넣기 | C1 | 이력 채우기 — 전환 절차가 직접 넣어도 됨 |
| `rls_begin_switch`·`rls_complete_switch`·`rls_abort_switch` | 운영자가 부르는 전환 절차(sql/ops) | C1 | 절차 묶음일 뿐, 규칙은 위 가드가 지킴 |
| `whk_rcv_l_release` | 웹훅 받을 때 활성 연결 번호 채우기 | C1 | 칸 채우기 — 웹훅 앱이 이미 연결 표를 읽음 |
| `hold_active`·`pps_pool`·`pps_role`·`amt_dec`·`amt_mnr` | 보류 여부, 계정 용도→풀 이름, 금액 소수점 옮기기 | C2 | 앱에 같은 표(`AddressPurpose`·`AssetUnits`)가 있으나 입금·송금 커밋 대조가 부름 |

### 계정·주소

| 이름(묶음) | 하는 일 | 분류 | 이유 |
|---|---|---|---|
| `acnt_m_immutable` | 계정 용도·유형은 만든 뒤 못 바꿈 | A | 고객 주소를 은행 자산으로 바꿔 부르는 길을 막음 |
| `addr_isu_l_ownr`·`rsrc_owner_match`·`vndr_rsrc_m_immutable` | 발급 키·벤더 리소스 불변, 주소는 같은 계정 리소스에서만 | A | 주소 하나가 두 계정에 붙는 것 방지 |
| 콜드 6개(`cold_req_l_guard`·`cold_req_l_effect`·`cold_addr_m_guard`·`addr_ownr_m_cold`·`addr_ownr_m_immutable`·`addr_m_no_cold`) | 콜드 주소는 등록 요청으로만 생기고, 요청과 효과가 함께 커밋 | A | 콜드 송금 목적지가 등록 없이 생기면 출금 통제가 뚫림 |
| `vndr_rsrc_m_parent`·`vndr_rsrc_m_shape` | 벤더 리소스의 부모 단계·모양 검사 | C1 | 앱 `ResourceShapeJson`이 같은 모양으로 씀 — 귀속은 위 A가 지킴 |
| `vndr_call_l_ref` | 벤더 호출 기록의 참조가 같은 단계의 생성 호출인지 | C1 | 기록 정합 검사, 돈과 무관 |

### 입금

| 이름(묶음) | 하는 일 | 분류 | 이유 |
|---|---|---|---|
| `dpst_m_guard`·`dpst_trns_l_guard`·`dpst_writer` | 입금 상태 전이 가드(전이 번호 +1, 보류 중엔 전이 안 함) | A | 입금 확정이 두 번 나거나 건너뛰는 것 방지 |
| `dpst_verify`·`dpst_orphan_check`·`chn_tx_verify` | 커밋 때 입금↔전이↔관찰↔이벤트 대조 | A | 앱이 이벤트 값을 잘못 만들어도 CORE에 나가기 전에 거절 |
| `chn_obsv_l_guard`·`chn_tx_m_guard`·`vndr_qry_l_guard` | 체인 관찰은 쌓기만, 블록 바뀜은 세대 +1 | A | 재편성(reorg) 뒤 옛 확정이 남는 것 방지 |
| `rcnl_run_l_guard`·`rcnl_tgt_l_guard`·`rcnl_ckpt_m_guard`·`rsnd_job_l_guard` | 놓친 알림 회수: 읽은 위치는 다 덮었을 때만 전진 | A | 위치가 먼저 나가면 그 사이 입금을 영영 놓침 |
| `rchk_tx_m_guard` | 재확인 시각은 앞으로만, 횟수 +1 | C1 | 일정 관리 규칙, 돈과 무관 |
| `rcnl_lease` | 조회 작업 이름 만들기 | C2 | 계산뿐이나 위 가드 다섯이 부름 |

### 내부 이동 수신(우리 주소끼리)

| 이름(묶음) | 하는 일 | 분류 | 이유 |
|---|---|---|---|
| 문맥 8개(`rcpt_match_begin`·`_assert`·`rcpt_job_begin`·`rcpt_admin_begin`·`rcpt_ctx`·`rcpt_exec_begin`·`_assert`·`rcpt_deposit_request`) | 대조 작업·사람 요청·실행 작업이 각자 잡은 것만 씀 | A | 같은 받은 돈을 내부 이동과 입금으로 두 번 잡는 것 방지 |
| 가드·대조 9개(`intl_rcpt_*_guard`·`_verify`·`_link_used`, `trf_sndr_leg_l_guard`, `rcpt_input_covers`·`rcpt_rep_fits`) | 후보 상태 전이, 요청은 한 번만 소비, 커밋 때 효과 대조 | A | 요청 재사용·효과 없는 요청 기록 방지 |
| `trf_lock` | 내부 이동 송금 행을 잠그기만 | B | 입금 앱에 송금 표 UPDATE 권한을 주지 않으려고 |
| `intl_rcpt_m_stts_dttm` | 상태가 바뀐 시각 채우기 | C1 | 감사 칼럼 채우기 |
| `rcpt_blk_key` | 블록 해시 또는 번호로 키 만들기 | C2 | 계산뿐이나 연결 가드가 부름 |

### 송금

| 이름(묶음) | 하는 일 | 분류 | 이유 |
|---|---|---|---|
| `trf_m_guard`·`trf_atmp_l_guard`·`trf_trns_l_guard` | 송금·시도·전이 가드: 첫 시도 하나, 가속은 한 번, 벤더 결과는 잡은 실행만 | A | 같은 송금을 두 번 제출하는 것 방지 |
| `trf_begin`·`trf_ctx`·`trf_write_ctx` | 송금 처리 문맥(시도 잡기·번호 확인) | A | 잡은 실행이 바뀐 뒤 옛 실행의 쓰기 거절 |
| `trf_state_verify`·`trf_verify` | 커밋 때 상태↔전이↔이벤트 내용 대조 | A | CORE에 틀린 송금 이벤트가 나가는 것 방지 |
| 사람 닫기 7개(`trf_close_begin`·`trf_closing`·`trf_close_unsent_begin`·`trf_closing_unsent`·`trf_op_l_guard`·`trf_op_l_verify`·`trf_op_l_unsent_guard`)와 `trf_trns_l_unsent_guard` | 사람이 닫는 송금은 정해진 문맥에서만, 요청과 효과 함께 | A | 운영자 닫기와 워커 처리가 겹쳐 상태가 뒤집히는 것 방지 |
| `trf_clse_obs_l_guard`·`trf_rec_obs_l_guard`·`trf_rvrt_chk_l_guard`·`trf_rvrt_fail_verify` | 닫은 뒤 관찰·revert 실패는 체인 증거와 함께만 | A | 증거 없이 실패로 처리하면 재송금 → 이중 지급 |
| 정지 4개(`trf_hlt_guard`·`trf_hlt_m_guard`·`trf_hlt_m_hist_check`·`trf_hlt_l_state_check`) | 비상 정지면 제출·가속 거절, 정지 상태와 이력 결속 | A | 정지 중 앱 버그로 보내는 것을 막는 마지막 장치 |
| `trf_bat_m_guard` | 송금 묶음 기록 쌓기만 | A | 쌓기만 하는 증거 표 |
| `trf_wake` | 웹훅이 송금 시도의 깨움 번호·확인 시각 두 칸만 당김 | B | 입금 앱에 송금 시도 표 UPDATE 권한을 주지 않으려고 |
| `trf_atmp_reg_guard`·`trf_m_stts_dttm` | 접수 시각 고정, 조회용 상태·시각 채우기 | C1 | 칸 채우기 — 상태 값은 커밋 대조가 다시 봄 |
| `trf_rate_lmt_m_guard`·`trf_asu_m_guard` | 벤더 호출 하한, 자동 가속 판단 횟수·경보 시각 | C1 | 속도·경보 규칙, 이중 가속은 시도 가드(A)가 막음 |
| `trf_stg` | 안쪽 상태 → CORE 단계 이름 | C2 | 앱 `TransferTransitions.CORE_STAGE`와 같은 표, 커밋 대조가 부름 |

### 원장

| 이름(묶음) | 하는 일 | 분류 | 이유 |
|---|---|---|---|
| `ldgr_expect`·`ldgr_post` | 확정 이벤트에서 원장 줄을 정해 커밋 직전에 넣기 | A | 이벤트와 원장이 어긋나면 CORE 원장과 맞지 않음 |
| `addr_bal_l_guard`·`ldgr_cntr_m_guard`·`ldgr_cntr_verify` | 원장 줄 번호 = 지금 최대 + 1(카운터 잠금), 쌓기만 | A | 번호가 곧 커밋 순서 — 동시 쓰기에서 빈 번호·겹친 번호 방지 |
| `addr_bal_m_guard`·`addr_bal_verify`·`ldgr_otbx_verify` | 잔고 = 그 주소 원장 줄의 합, 확정 이벤트마다 원장 줄 정확히 | A | 줄만 넣고 잔고를 빠뜨린 부분 쓰기를 커밋에서 거절 |

### 대사(체인 직접 대사·일일 마감)

| 이름(묶음) | 하는 일 | 분류 | 이유 |
|---|---|---|---|
| 문맥 5개(`chn_rcnl_begin`·`_ctx`·`_init`·`_reassign`, `chn_mis_close`) | 네트워크별 대사 문맥, 사람의 위치 재지정·불일치 닫기 | A(대사) | 두 대사 실행이 같은 구간을 다르게 판정하는 것 방지. 재지정·닫기는 아직 운영 API가 부르지 않음(시험만) |
| 가드 8개(`chn_rcnl_*_guard`·`chn_rcnl_mis_hist_verify`) | 대사 기록 쌓기만, 불일치는 사람만 닫음, 사실 바뀌면 이력 | A(대사) | 불일치 증거를 지우거나 덮지 못하게 |
| 마감 6개(`bal_rcnl_m_guard`·`bal_rcnl_l_guard`·`bal_rcnl_ep_l_guard`·`bal_rcnl_ep_rows_guard`·`bal_rcnl_l_ins_guard`·`bal_rcnl_follow_verify`) | 마감 건·비교 회차 결과는 쌓기만, 한 대상에 최종 판정 하나 | A(대사) | CORE와 비교하는 잔고 결과가 둘로 갈리는 것 방지 |
| 잠금 순서 8개(`chn_tx`·`chn_holds`·`chn_enter`·`chn_mark`·`chn_leaf`·`chn_alone`·`bal_rcnl_lock`·`bal_rcnl_writer`) | 대사 잠금을 정한 순서로만 잡게 함 | A(대사) | 순서를 어기면 교착·끼어든 쓰기 — 잠금을 기다리기 전에 거절 |
| `chn_rpc_permit`·`chn_rpc_floor`·`chn_rpc_ok`·`chn_rpc_lmt_m_guard` | 체인 RPC 호출 한도(429 뒤 기다림) | C1 | 호출 속도 조절, 돈·대사 결과와 무관 |
| 조회 7개(`chn_rec_bctx`·`chn_adopted`·`chn_rec_pos`·`chn_rec_general`·`chn_loc_needed`·`chn_loc_open_ok`·`bal_rcnl_ep_data`) | 기록의 체인 위치·대상 자격 계산 | C2 | 앱 SQL도 부르지만 대사 가드가 같은 계산을 씀 |

## ③ C를 앱으로 옮길 때

| 묶음 | 수 | 할 일 | 추정 |
|---|---|---|---|
| 시각·칸 채우기(`trf_atmp_reg_guard`·`trf_m_stts_dttm`·`intl_rcpt_m_stts_dttm`·`whk_rcv_l_release`·`prvd_rls_m_history`) | 함수 5·트리거 5 | 엔티티 저장 때 앱이 채움. 관련 시험 약 25개 파일 중 시각 검사만 고침 | 1~1.5일 |
| 벤더 리소스 모양·호출 참조(`vndr_rsrc_m_parent`·`_shape`·`vndr_call_l_ref`) | 함수 3·트리거 3 | 앱 `ResourceShapeJson` 검사를 저장 앞에 둠. 시험 1~2개 | 0.5~1일 |
| 연결 전환 절차 3개 | 함수 3 | sql/ops 스크립트에 SQL을 풀어 쓰거나 운영 API로. 시험 약 13개 파일이 함수 이름으로 부름 | 1~1.5일 |
| 호출 한도·일정(`chn_rpc_*` 4개, `trf_rate_lmt_m_guard`·`trf_asu_m_guard`·`rchk_tx_m_guard`) | 함수 7·트리거 4 | 앱이 한도 행을 `FOR UPDATE`로 잠그고 계산. 여러 인스턴스 동시 시험을 다시 짬(약 13개 파일) | 2~3일 |
| C1 합계 | 함수 18·트리거 12 | 1시간 안팎 단계로 나누면 10~14단계, 단계마다 빌드·리뷰 | 약 5~7일 |
| C2 15개 | 함수 15 | 앱 계산은 이미 있음(대조 시험도 있음). DB 사본은 A 가드가 쓰므로 지울 수 없음 | 옮길 이득 없음 — 그대로 두기를 권함 |

옮기면 바뀌는 점: 앱 다섯 중 한 앱이 규칙을 빠뜨려도 DB가 더는 잡지 않는다. C1은 돈·대사 결과와 무관한 것만 골랐으므로 이 위험은 작다.

## ④ A·B를 남길 때 DBA에게 설명할 요지

1. **왜 DB인가** — 앱 다섯이 서로 호출하지 않고 DB로만 이어진다. 같은 표를 여러 앱이 쓰므로 한 앱의 검사로는 다른 앱의 버그를 못 막는다. "잡은 실행이 아직 유효한가"와 "커밋 순간 기록끼리 맞는가"는 행 잠금과 커밋을 함께 보는 DB만 한 번에 확인할 수 있다.
2. **모양이 단순하다** — 137개가 plpgsql, 18개가 SQL 함수. 외부 호출·파일 접근은 없고, 동적 SQL은 `bcm_fn_rls_drn_busy` 한 곳(인자 없는 읽기 한 모양, 시험이 고정)뿐이다.
3. **권한이 좁다** — 정의자 권한 함수는 3개뿐이다(잠그기만 2개, 두 칸만 바꾸기 1개). 셋 다 search_path를 `bcm, pg_temp`로 고정하고, 생성과 PUBLIC 실행 회수를 같은 트랜잭션에서 하며, 부를 수 있는 앱 역할을 하나씩 정했다. 나머지는 모두 부르는 쪽 권한으로 돈다.
4. **두 종류 트리거** — 즉시 가드(BEFORE 83개)는 한 행만 보고 거절한다. 지연 대조(커밋 때 28개)는 한 트랜잭션이 쓴 행끼리만 대조한다. 표 전체를 훑는 트리거는 없다(성능 검토는 쓰기량이 많은 입금·원장 표의 지연 대조부터 보면 된다).
5. **운영 정정 방법** — 쌓기만 하는 표는 UPDATE·DELETE가 막혀 있어 수기 정정은 새 행(정정 기록)으로 한다. 환경 초기화의 TRUNCATE는 일부 표에서 허용된다. 트리거를 끄는(`DISABLE TRIGGER`) 정정은 돈 규칙을 끄는 일이라 절차로 금지하길 권한다.
6. **시험이 있다** — 가드마다 Testcontainers 시험이 "앱 역할로 직접 쓰면 거절, 정해진 길로는 됨"을 확인하고, 권한은 `DbRoleGrantsTest`가 앱 코드가 닿는 범위와 대조한다.
7. **협상 순서** — DBA가 수를 줄이라 하면 C1(③)부터, 그다음 A 중 대사 쪽 잠금 순서 8개를 앱 잠금으로 옮기는 안을 검토한다. 송금·입금·원장 쪽 A와 B는 옮기면 이중 지급·원장 불일치를 DB가 못 막으므로 남겨야 한다.

## ⑤ 참고한 곳

DDL 머리 주석(0001·0011·0024·0034·0036·0039·0041~0044), 앱 SQL 호출(`adapters/bcm-infra` …`persistence`), DB·DDL 결정, DDL 접기 결정, 앱 분리·역할 결정.
