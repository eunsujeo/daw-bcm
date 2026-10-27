# DB 함수·트리거 대체 계획 (main 11ce6b5b 기준, 2026-10-26)

사용자 결정: DB 함수·트리거는 모두 바꾼다. 대상은 앞 분류와 같다(함수 153개, 트리거 112개, 그중 커밋 때 도는 지연 트리거 28개).
세는 도구: `/tmp/bcm-review/tools/replace_count.py`(함수마다 대체 방식 하나, 트리거는 부르는 함수를 따름). 섞인 것은 주된 방식으로 셌다.

## ① 요약

| 대체 방식 | 함수 | 트리거(지연) | 한 줄 |
|---|---:|---:|---|
| R1 제약(FK·CHECK·부분 UNIQUE·생성 칼럼) | 37 | 41 (22) | 커밋 때 다표 대조 대부분이 "지연 복합 FK"로 바뀜. 표에 칼럼을 더하는 설계 변경이 따름 |
| R2 권한(쓰기 권한 안 줌·칼럼 단위 UPDATE) | 17 | 25 (0) | 쌓기만·불변 표 15곳은 이미 앱 역할에 UPDATE·DELETE가 없음. 정의자 함수 3개도 여기 |
| R3 조건부 UPDATE/INSERT·영향 행 수 | 42 | 19 (0) | lease·처리 문맥·사람 닫기·정지 확인을 앱 SQL의 `WHERE` 조건으로 |
| R4 허용 전이 표 + 복합 FK | 16 | 15 (3) | 입금·송금·내부 수신·대사·연결 전환의 상태 전이 |
| R5 행 잠금·advisory lock·카운터 | 16 | 4 (0) | 원장 번호, 대사 잠금 순서, 호출 한도 |
| R6 앱 규칙 + 시험 | 20 | 5 (0) | 시각 채우기, 이름 대응, 금액 변환, 운영 절차, 조회 도우미 |
| R7 사후 대사·경보 | 5 | 3 (3) | 이벤트 본문 내용 대조, 재편성 뒤 열린 레그, 수신 요청 효과 |
| **R0 남겨야 함** | **0** | **0** | 기본안은 0. 선택 사항 2묶음은 ⑤에서 결정(최대 함수 2·트리거 15) |
| 합계 | 153 | 112 (28) | |

R0가 0이 되는 조건 세 가지: (가) 커밋 대조를 "머리 행에 마지막 전이 번호·상태를 두고 복합 FK로 가리키기"로 바꾼다. (나) 원장을 "앞 줄을 가리키는 체인 FK"로 바꾼다. (다) 이벤트 본문 JSON을 정본으로 저장하지 않고, 관계형 칼럼(이벤트 레그 표)을 정본으로 두고 발행 때 JSON을 만든다. (다)를 안 하면 본문 대조가 R7로 남는다.

## ② 기능별 표

공통으로 잃는 것: 앱 다섯이 같은 표를 쓰므로, R3·R5·R6은 "규칙을 빠뜨린 앱"을 DB가 더는 막지 못한다. 막는 것은 R1·R2·R4(선언)뿐이다.

### 공통 (작업 잡기·처리 문맥·이벤트·연결 전환)

| 이름(묶음) | 지금 하는 일 | 대체 | 바꾼 뒤 모양 | 잃는 것 |
|---|---|---|---|---|
| `deny_change`(트리거 8)·`intl_insert_only`(4) | 쌓기만 하는 표 12개의 수정·삭제 거절 | R2 | 이미 앱 역할에 UPDATE·DELETE 없음. 트리거만 지움 | 소유자·DBA 계정의 실수 UPDATE·DELETE를 못 막음(⑤-2) |
| `lease_m_guard`·`lease_assert` | 빈·만료 lease만 잡고 token +1, 쓸 때 다시 확인 | R3 | `UPDATE bcm_lease_m SET lease_ownr=:me, fncg_tkn=fncg_tkn+1, lease_expr_dttm=now()+:ttl WHERE lease_nm=:nm AND (lease_ownr IS NULL OR lease_expr_dttm<=now())` 1행이면 잡음 | token을 건너뛰는 UPDATE를 쓰는 앱을 못 막음 |
| `prcs_begin`·`prcs_ctx`·`inpt_prcs_m_guard` | 입력 처리 문맥 선언, 잡은 실행만 끝냄 | R3 | 끝내기 `UPDATE bcm_inpt_prcs_m SET prcs_stcd='DONE' WHERE prcs_id=:id AND fncg_tkn=:tkn AND lease_expr_dttm>now() AND prcs_stcd='PENDING'` 0행이면 롤백 | 세션 변수(set_config) 문맥이 사라짐. 끝내기 없이 다른 표만 쓰는 경로는 아래 R1이 잡음 |
| `prcs_finished`·`input_has_prcs`(지연 5) | 결과는 끝낸 입력에서만, 수신 행엔 처리 행이 있어야 | R1 | 끝남 여부 생성 칼럼 `done_yn GENERATED ALWAYS AS (prcs_stcd<>'PENDING')`, 결과 표에 상수 칼럼과 지연 FK `(prcs_id, done_yn)` | 없음에 가까움. 다만 FK용 칼럼이 표마다 늘어남 |
| `evnt_otbx_l_insert` | 새 이벤트 모양·본문 키·앞 순번 확인 | R1 | `CHECK (payload->>'eventId'=evnt_id AND ...)`, `CHECK (NOT jsonb_path_exists(payload,'$.legs[*] ? (@.asset.kind != "TOKEN")'))`, 생성 칼럼 `prev_seq`로 자기 참조 FK | 쓰는 앱이 "자기 문맥에서만" 쓰는지는 R3으로 내려감 |
| `evnt_otbx_l_guard` | 발행 표시는 한 방향, 본문 불변 | R2+R3 | 입금 앱에 `GRANT UPDATE (evnt_stcd, pbls_*, fail_cnt, last_err, next_try_dttm)`만, `UPDATE ... WHERE evnt_stcd='PENDING'` | 발행 뒤 되돌림을 앱 SQL이 지켜야 함 |
| `bctx_m_guard`·`bctx_child`(지연 1) | 거래 묶음 추가만, 커밋 때 자식 있음 | R2+R1 | UPDATE 권한 없음. 생성 칼럼 `dpst_ref`(종류가 DEPOSIT일 때만 값)로 지연 FK | 소유자 실수만 |
| `hold_l_guard` | 보류 해결은 한 번 채우기 | R1 | 해결을 별도 쌓기 표 `bcm_hold_rslv_l(hold_id PK FK)`로 나눔. 두 번째 해결은 PK 위반 | 표 하나 늘어남, 조회에 조인 |
| `prvd_rls_m_guard`·`pps_pool` | 연결 전환 순서, 용도→풀 | R4 | 전이 표 `bcm_rls_trns_rule(from,to)`와 행의 `prev_stcd` 복합 FK. 풀은 대응 표 + FK | 시각 조건(만료 등)은 R3로 |
| `rls_drn_busy` | 돌던 작업이 모두 끝나야 전환 완료(동적 SQL) | R3 | `UPDATE bcm_prvd_rls_m SET ... WHERE ... AND NOT EXISTS(돌고 있는 작업)` 표 목록은 앱 상수 | 새 작업 표를 추가하고 목록에 빠뜨리면 못 막음(시험으로 고정) |
| `rls_share`(정의자) | 활성 연결 행을 공유 잠금 | R2 | 뜻 없는 잠금 전용 칼럼 `lck_tick`에만 `GRANT UPDATE (lck_tick)` 후 앱이 `SELECT ... FOR SHARE` | 정의자 함수가 사라지는 대신 네 앱이 그 칼럼을 바꿀 수 있음(값에 뜻이 없어 무해) |
| `prvd_rls_m_history`·전환 절차 3·`whk_rcv_l_release` | 이력 자동 넣기, 운영 절차, 활성 연결 번호 채우기 | R6 | 절차 SQL을 sql/ops에 풀어 쓰고 이력 INSERT를 같은 트랜잭션에. 웹훅 앱이 번호를 넣음 | 이력을 빠뜨리는 수기 정정을 못 막음 |
| `hold_active`·`pps_role`·`amt_dec`·`amt_mnr` | 보류 여부·역할·금액 변환 | R6 | 앱 `AddressPurpose`·`AssetUnits`(이미 있음) | DB 쪽 이중 계산이 사라짐(대조할 짝이 앱 하나) |

### 계정·주소

| 이름(묶음) | 지금 하는 일 | 대체 | 바꾼 뒤 모양 | 잃는 것 |
|---|---|---|---|---|
| `acnt_m_immutable`·`vndr_rsrc_m_immutable`·`addr_ownr_m_immutable`·`cold_req_l_guard` | 용도·유형·리소스·소유 불변, 콜드 요청 쌓기만 | R2 | 이미 UPDATE 권한 없음. 트리거만 지움 | 소유자 실수만 |
| `addr_isu_l_ownr`·`rsrc_owner_match`·`vndr_rsrc_m_parent`·`vndr_call_l_ref` | 주소는 같은 계정 리소스에서만, 부모·참조 맞음 | R1 | 복합 FK `(rsrc_id, acnt_id) REFERENCES bcm_vndr_rsrc_m(rsrc_id, acnt_id)` | 없음에 가까움(복합 UNIQUE 하나씩 추가) |
| `addr_m_no_cold`·`addr_ownr_m_cold`(지연 1) | 콜드 계정 주소는 등록으로만 | R1 | 행에 계정 용도 칼럼을 두고 `(acnt_id, pps)` 복합 FK로 진짜 값 보장 + 용도가 콜드면 생성 칼럼으로 `bcm_cold_addr_m` 지연 FK | 칼럼 중복(용도) |
| `cold_req_l_effect`(지연 1) | 요청과 효과(등록·비활성) 함께 커밋 | R1 | ADD면 생성 칼럼 → `bcm_cold_addr_m(reg_req_id)` 지연 FK, DEACTIVATE면 `(req_id,'INACTIVE') → (inactv_req_id, addr_stcd)` | 없음에 가까움 |
| `cold_addr_m_guard` | ACTIVE→INACTIVE 한 번 | R4 | 전이 표 + `prev_stcd` FK, 바꿀 칼럼만 권한 | 시각 조건은 앱 |
| `vndr_rsrc_m_shape` | 벤더 리소스 JSON 모양 | R6 | 앱 `ResourceShapeJson` 검사(이미 있음), 필수 키는 CHECK로 일부 | 세부 모양 검사 |

### 입금

| 이름(묶음) | 지금 하는 일 | 대체 | 바꾼 뒤 모양 | 잃는 것 |
|---|---|---|---|---|
| `dpst_m_guard`·`dpst_trns_l_guard`·`dpst_verify`(지연 1) | 전이 번호 +1, 머리↔전이↔관찰↔이벤트 대조 | R4(+R1, 본문은 R7) | 머리 `FK (dpst_id,last_trns_no,dpst_stcd) → 전이(dpst_id,trns_no,to_stcd)`, 전이 `FK (dpst_id,trns_no-1,from_stcd)` 체인, `(from,to)` 전이 표 FK, 관찰 값 칼럼은 `(stt_obsv_id, amt_mnr, ...)` 복합 FK | 블록 세대·보류 조건은 R3, 본문 JSON 대조는 R7(③) |
| `dpst_orphan_check`(지연 2) | 전이와 이벤트가 짝 | R1 | 양방향 지연 FK(이미 한쪽은 있음) | 없음에 가까움 |
| `chn_tx_m_guard`·`rchk_tx_m_guard` | 재편성 세대 +1, 재확인 시각 앞으로만 | R3 | `UPDATE ... SET blk_gnrt=blk_gnrt+1 WHERE ... AND blk_gnrt=:seen` | 세대를 건너뛰는 앱을 못 막음 |
| `chn_tx_verify`(지연 1) | 재편성 뒤 열린 레그가 남지 않음 | R7 | 대사 작업이 `SELECT ... FROM bcm_dpst_m JOIN bcm_chn_tx_m ...` 주기 조회, 있으면 경보 | 막기 → 찾아내기(③) |
| `chn_obsv_l_guard`·`vndr_qry_l_guard` | 쌓기만 | R2 | 권한만 | 소유자 실수만 |
| `rcnl_*_guard` 4·`dpst_writer` | 놓친 알림 회수 위치는 다 덮었을 때만 전진, 쓰는 문맥 | R3 | `UPDATE bcm_rcnl_ckpt_m SET ckpt_dttm=:to WHERE ckpt_dttm=:from AND EXISTS(덮은 DONE 실행)` | 위치를 먼저 당기는 앱 버그 → 입금 누락. ③에 위험 상 |
| `rcnl_lease` | 작업 이름 계산 | R6 | 앱 함수 | 없음 |

### 내부 이동 수신

| 이름(묶음) | 지금 하는 일 | 대체 | 바꾼 뒤 모양 | 잃는 것 |
|---|---|---|---|---|
| 문맥 8(`rcpt_*_begin`·`_assert`·`rcpt_ctx`·`rcpt_deposit_request`) | 대조·사람 요청·실행 작업이 잡은 것만 씀 | R3 | 각 쓰기에 `AND fncg_tkn=:tkn` 조건, 영향 행 수 판정 | 문맥 없이 쓰는 경로를 못 막음 |
| `intl_rcpt_m_guard` | 후보 상태 전이 | R4 | 전이 표 + 체인 FK | 시각·토큰은 R3 |
| `intl_rcpt_obsv_l_guard`·`intl_rcpt_verify`·`trf_sndr_leg_l_guard`·`intl_rcpt_exec_l_guard`·`intl_rcpt_req_l_guard`·`_link_used` | 연결 행 짝, 요청은 한 번 소비 | R1 | `FK (rcpt_id, rep_obsv_id) → 연결(rcpt_id, obsv_id)`, 소비는 쌓기 표 `(req_id PK)` | 없음에 가까움 |
| `intl_rcpt_req_verify`·`rcpt_input_covers`·`rcpt_rep_fits` | DEPOSIT 요청이 입금 하나를 정확히 만들었나, 관찰과 후보 값 일치 | R7 | 대사 작업 조회 + 경보 | ③ |
| `trf_lock`(정의자) | 입금 앱이 내부 송금 행을 잠금 | R2 | `GRANT UPDATE (lck_tick) ON bcm_trf_m TO bcm_app_deposit` + `FOR UPDATE` | INTERNAL만 잠그는 제한이 사라짐(외부 송금 행도 잠글 수 있음, 값은 못 바꿈) |
| `intl_rcpt_m_stts_dttm`·`rcpt_blk_key` | 시각 채우기, 블록 키 | R6·R1 | 앱이 채움, 블록 키는 생성 칼럼 `GENERATED ALWAYS AS (coalesce(blk_hash, blk_no::text))` | 없음 |

### 송금

| 이름(묶음) | 지금 하는 일 | 대체 | 바꾼 뒤 모양 | 잃는 것 |
|---|---|---|---|---|
| `trf_m_guard`·`trf_atmp_l_guard`·`trf_trns_l_guard`·`trf_state_verify`(지연 2)·`trf_stg` | 첫 시도 하나, 가속 한 번, 머리↔전이 대조, 단계 이름 | R4(+R1) | 부분 UNIQUE `ON bcm_trf_atmp_l(trf_id) WHERE atmp_knd_cd='SUBMIT'`, 머리 → 마지막 전이 복합 FK, 단계 대응 표 `(to_stcd, stg_cd)` FK | 없음에 가까움 |
| `trf_begin`·`trf_ctx`·`trf_write_ctx` | 잡은 실행만 벤더 결과를 씀 | R3 | `UPDATE bcm_trf_atmp_l SET ... WHERE trf_id=:id AND atmp_no=:n AND fncg_tkn=:tkn AND lease_expr_dttm>now()` | ③ 위험 상(이중 제출의 마지막 방어가 앱 SQL) |
| `trf_verify`(지연 1) | 전이 체인, 증거 시도, 이벤트 본문 전체 | R4+R1, 본문은 R7 | 체인·증거는 FK, 사람 합성 순서(BROADCAST→INCLUDED→FINALIZED)는 `clsd_by_cd` 포함 전이 표 | 본문 JSON 내용(③), BCM 닫기 조건 |
| 사람 닫기 7·`trf_trns_l_unsent_guard` | 운영자 닫기는 정해진 문맥에서만 | R3 | `UPDATE bcm_trf_m SET ... WHERE trf_id=:id AND trf_stcd=:expected AND last_trns_no=:n` | 워커와 겹침은 행 잠금 + 조건으로만 |
| `trf_op_l_verify`·`trf_rvrt_fail_verify`·`trf_clse_obs_l_guard`·`trf_rec_obs_l_guard`·`trf_rvrt_chk_l_guard` | 요청과 효과 함께, revert 실패는 체인 증거와 함께 | R1 | 생성 칼럼(실패 사유가 ONCHAIN_REVERTED일 때만 값) → `bcm_trf_rvrt_chk_l(trf_id, atmp_no, tx_hash, 'ABSENT')` 지연 FK | 없음에 가까움 |
| `trf_hlt_guard`(트리거 3) | 정지면 제출·가속 거절 | R3 | `INSERT INTO bcm_trf_m SELECT ... WHERE NOT (SELECT hlt_yn FROM bcm_trf_hlt_m WHERE hlt_id=1 FOR SHARE)` 0행이면 거절 | ③ 위험 상, ⑤-3 |
| `trf_hlt_m_guard`·`_hist_check`·`_l_state_check`(지연 2) | 정지 상태와 이력 결속 | R4+R1 | 상태 행 → 이력 `(row_ver, hlt_yn, oprt, chng_rsn, chng_dttm)` 복합 FK | 없음에 가까움 |
| `trf_bat_m_guard`·`trf_atmp_reg_guard` | 묶음 쌓기만, 접수 시각 고정 | R2 | 권한 없음·칼럼 권한에서 `reg_dttm` 뺌 | 소유자 실수만 |
| `trf_wake`(정의자) | 입금 앱이 깨움 번호·확인 시각 두 칸만 당김 | R2(+R1) | 깨움 신호를 쌓기 표 `bcm_trf_wake_l(trf_id, atmp_no, wake_seq)`로, 입금 앱엔 INSERT만. 송금 앱이 최대값을 읽음 | 송금 앱 쪽 읽기 한 번 늘어남 |
| `trf_m_stts_dttm` | 조회용 상태·시각 채우기 | R6 | 앱이 채움(상태는 위 R4 FK가 다시 봄) | 시각 오차 |
| `trf_rate_lmt_m_guard`·`trf_asu_m_guard` | 벤더 호출 하한, 자동 가속 판단 횟수 | R5 | 한도 행 `FOR UPDATE` 후 앱 계산 | 한도를 무시하는 앱(돈 무관) |

### 원장

| 이름(묶음) | 지금 하는 일 | 대체 | 바꾼 뒤 모양 | 잃는 것 |
|---|---|---|---|---|
| `ldgr_post`·`ldgr_cntr_m_guard` | 원장 줄 넣기 절차, 카운터 잠금 | R5 | 앱 SQL: 잔고 행 키 순 `FOR UPDATE` → 카운터 `FOR UPDATE` → INSERT | 잠금 순서를 어기는 앱은 교착(DB가 한쪽 롤백, 돈 안전엔 무해) |
| `addr_bal_l_guard`·`ldgr_cntr_verify`(지연 1) | 번호 = 최대+1, 빈 번호 없음 | R1 | `UNIQUE(ldgr_no)` + 생성 칼럼 `prev_ldgr_no` 자기 참조 지연 FK(체인) | 없음에 가까움 |
| `addr_bal_m_guard`·`addr_bal_verify`(지연 1) | 잔고 = 그 주소 줄의 합 | R1 | 줄에 `prev_aft_bal_amt` 두고 `CHECK (aft_bal_amt = prev_aft_bal_amt + dlt_amt)`, `FK (key, line_no-1, prev_aft_bal_amt)` 체인, 잔고 행 `FK (key, last_line_no, bal_amt)` | 없음에 가까움(합계가 체인으로 증명됨) |
| `ldgr_expect`·`ldgr_otbx_verify`(지연 1) | 확정 이벤트 본문에서 원장 줄을 정하고 정확히 넣었나 | R1(조건 다) | 이벤트 레그 표 `bcm_evnt_leg_l`을 정본으로, 원장 줄 → 레그 `(evnt_id, leg_no, addr, tkn, dlt_amt, acnt_id, pool)` 복합 FK, 이벤트 → 마지막 레그 FK | (다)를 안 하면 R7 |

### 대사

| 이름(묶음) | 지금 하는 일 | 대체 | 바꾼 뒤 모양 | 잃는 것 |
|---|---|---|---|---|
| 문맥 5·`chn_rcnl_cur_m`·`run_l`·`due_l`·`log_l` 가드 | 네트워크별 대사 문맥, 위치 재지정·불일치 닫기 | R3 | `UPDATE ... WHERE ntwk_cd=:n AND gen=:g` (+1) | 대사 결과 오류(돈은 안 움직임) |
| `chn_rcnl_addr_l`·`bal_rcnl_l`·`bal_rcnl_ep_rows` 가드 | 쌓기만 | R2 | 권한만 | 소유자 실수만 |
| `chn_rcnl_mis_l`·`bal_rcnl_m`·`bal_rcnl_ep_l` 가드 | 불일치·마감 상태 전이 | R4 | 전이 표 + `prev_stcd` FK | 없음에 가까움 |
| `chn_rcnl_mis_h_guard`·`_hist_verify`(지연 1)·`bal_rcnl_l_ins_guard`·`bal_rcnl_follow_verify`(지연 2) | 이력 결속, 한 대상에 최종 판정 하나, 머리 = 마지막 회차 | R1 | 부분 UNIQUE `ON bcm_bal_rcnl_l(rcnl_id, tgt) WHERE fnl_yn`, 머리 → 마지막 회차 복합 FK | 없음에 가까움 |
| 잠금 순서 8(`chn_tx`·`chn_holds`·…·`bal_rcnl_writer`) | 대사 잠금을 정한 순서로만 | R5 | 앱 한 곳(잠금 도우미)이 `pg_advisory_xact_lock(키)`를 정한 순서로 | 순서 어김은 교착 → DB가 롤백(무해), 끼어든 쓰기는 R3 조건이 거름 |
| `chn_rpc_*` 4 | 체인 RPC 호출 한도 | R5 | 한도 행 `FOR UPDATE` 후 앱 계산 | 돈·대사와 무관 |
| 조회 7(`chn_rec_*`·`chn_adopted`·`chn_loc_*`·`bal_rcnl_ep_data`) | 기록 위치·대상 자격 계산 | R6 | 앱 SQL 또는 VIEW(함수 아님) | 대사 가드가 없어져 계산 짝이 앱 하나 |

## ③ R7로 바뀌는 것(막기 → 찾아내기) 및 R3로 내려가 "빠뜨리면 R7로만 찾는 것"

| 규칙 | 지금 | 바꾼 뒤 찾는 법 | 돈 안전 위험 |
|---|---|---|---|
| 송금 이벤트 본문 JSON 내용(금액·주소·대체된 hash·실패 사유) | 커밋 거절 | (다) 설계면 R1로 막힘. 아니면 발행 전 relay가 칼럼과 대조, 어긋나면 발행 보류 + 경보 | 상: CORE 원장이 틀린 값으로 움직임 |
| 입금 이벤트 본문 JSON 내용 | 커밋 거절 | 위와 같음 | 상 |
| 재편성 뒤 열린 레그(`chn_tx_verify`) | 커밋 거절 | 대사 작업 주기 조회 + 경보 | 중: 확정이 늦거나 남음 |
| DEPOSIT 요청이 입금 하나를 정확히 만듦, 관찰↔후보 값(`intl_rcpt_req_verify`·`rcpt_*`) | 커밋 거절 | 대사 작업 조회 + 경보 | 중: 같은 돈을 이중 입금으로 셀 수 있음 |
| (R3) lease·처리 문맥 펜싱 | 커밋 거절 | 같은 송금의 두 번째 SUBMIT 시도는 부분 UNIQUE가 막음(R1). 그 밖은 대사 | 상: 이중 송금. 부분 UNIQUE로 핵심은 막힘 |
| (R3) 비상 정지 확인 | INSERT 거절 | 정지 중 생긴 송금 행 조회 + 경보 | 상: 정지가 뚫림(⑤-3) |
| (R3) 놓친 알림 회수 위치 전진 | UPDATE 거절 | 위치 뒤 구간의 미처리 대상 조회 | 상: 입금 영영 누락 |
| (R3) 운영자 닫기와 워커 겹침 | 거절 | 머리↔전이 FK(R4)가 상태 뒤집힘은 막음. 남은 건 조회 | 중 |
| (R2) 쌓기만 하는 표를 소유자·DBA가 고침 | 거절(단, 소유자는 트리거를 끌 수 있음) | `log_statement='mod'`·pgaudit로 앱 역할 밖 DML 기록 + 경보, 필요하면 행 해시 체인 | 하~중: 증거 훼손 |

## ④ 전환 순서 (위험 낮은 것부터, 1단계 = 1시간 안팎, 단계마다 빌드·리뷰·병합)

| 차수 | 범위 | 단계 수 | 기간 | 비고 |
|---|---|---:|---|---|
| 1 | R6 칸 채우기·이름 대응·운영 절차·조회 도우미(함수 20·트리거 5) | 8 | 1.5일 | 앞 분류 C1·C2와 거의 같음 |
| 2 | R2 쌓기만·불변 표 트리거 삭제, `DbRoleGrantsTest`에 "UPDATE·DELETE 권한 없음" 고정(함수 14·트리거 25) | 5 | 1일 | 거절 시험은 "권한 거절(42501)"로 바꿈 |
| 3 | R2 정의자 3개 → 잠금 전용 칼럼·깨움 신호 표 | 6 | 1일 | 정의자 함수 0 |
| 4 | R5 대사 잠금 순서·RPC·송금 한도(함수 14·트리거 3) | 10 | 2일 | 교착 시험을 동시 시험으로 다시 짬 |
| 5 | R1 부모·자식 짝, 지연 트리거 → 지연 FK(콜드·처리 끝남·묶음·revert·정지 이력·대사 이력) | 18 | 3~4일 | 생성 칼럼·복합 UNIQUE 추가 |
| 6 | R4 전이 표: 대사 → 내부 수신 → 입금 → 송금 순 | 22 | 4~5일 | 머리 → 마지막 전이 FK, 체인 FK |
| 7 | 원장: 체인 FK + 앱 잠금 절차 | 12 | 2~3일 | 동시 쓰기 시험 필수 |
| 8 | R3 lease·문맥: 공통 입력 → 입금 → 수신 → 대사 → 송금 → 사람 닫기·정지 | 28 | 5~6일 | 돈 위험 큰 송금을 맨 뒤에 |
| 9 | 이벤트 레그 표 정본화(다) + R7 대사·경보 작업 | 18 | 3~4일 | CORE에 가는 본문 모양은 그대로(계약 시험으로 고정) |
| 합계 | | 약 127 | 약 23~28 근무일(5~6주) | 배포 전이라 DDL 제자리 고침 가능(DDL 접기 결정) |

공통 할 일: 지금 Testcontainers 시험 다수가 "앱 역할로 직접 쓰면 트리거가 거절"을 본다. 규칙이 옮겨 가는 곳(제약·권한·앱 SQL·대사 작업)마다 같은 사례를 다시 세우고, 빼지 않는다.

## ⑤ 사용자에게 물을 결정

1. **R7 허용 범위**: 이벤트 본문 대조를 (다) 설계(레그 표 정본, 발행 때 JSON 생성)로 막을지, 발행 전 대조 + 경보(R7)로 둘지. (다)는 차수 9에 3~4일 더 듦.
2. **소유자·DBA 계정 실수 방지**: 권한(R2)만 두면 소유자·DBA의 실수 UPDATE·DELETE를 못 막는다. 트리거도 소유자가 끌 수 있어 의도는 못 막지만 실수는 막는다. 선택지: (a) 소유자 역할을 로그인 없는 역할로 분리하고 DBA 일상 계정엔 DML 권한 없음 + 감사 로그(R7), (b) 쌓기만 표 보호 트리거만 R0로 남김(함수 2·트리거 12).
3. **비상 정지**: 앱 조건부 INSERT(R3)로 충분한지, "마지막 장치"로 R0 1묶음(함수 1·트리거 3)을 남길지.
4. **행 수준 보안(RLS)**: 함수·트리거가 아닌 선언이지만 "끝난 행은 UPDATE 못 함(`USING (prcs_stcd='PENDING')`)" 같은 것을 앱 역할별로 걸 수 있다. 쓰면 R3 일부가 막기로 돌아온다. 허용 여부.
5. **표 구조 변경 폭**: R1·R4 전환은 칼럼 추가(이전 상태, 생성 칼럼, 잠금 전용 칼럼)와 표 추가(전이 표, 해결·소비·깨움 쌓기 표, 이벤트 레그 표)를 부른다. DB 이름 약어 규칙을 따른 새 표 약 10개를 받아들일지.
6. **이 계획을 ADR로 남길지**: 지금 결정 기록(DB에 규칙을 둔다는 쪽)을 뒤집는 결정이라 새 ADR이 필요하다.
