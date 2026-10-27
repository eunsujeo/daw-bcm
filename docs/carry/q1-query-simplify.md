# Q1 — 쿼리를 구조로 줄일 수 있는 곳 (조사만)

- 날짜: 2026-10-24 · main `2d1cb76c` 기준 · 코드 변경·병합 없음
- 사용자 고민: "쿼리 자체가 너무 복잡하고 조건절이 많다. 쿼리 코드도 가독성이 좋아야 한다 — 나중에 DB 검수(DBA)를 받는다."
- 앞 단계: [Q0 결과](q0-jdsl-trial.md) — 추천 (다) 네이티브 + 조건 도우미

## 1. 결론 먼저

| 안 | 줄어드는 것 | CORE가 보는 것 | DDL | 언제 | 시간 | 추천 |
|---|---|---|---|---|---|---|
| (1) 잔고를 마지막 줄 하나로 | LATERAL 합계·CAST·불일치 경보 코드 | 안 바뀜(같은 값) | 없음 | 원장 차례 | 약 1시간 | **함** |
| (2) 나가는 중인 금액을 송금 공개 포트로 | 잔고 SQL 안의 송금 표 하위 쿼리 | 안 바뀜 | 없음(색인은 선택) | 원장 차례 | 약 2시간 | **함** |
| (3) 송금 행에 조회 상태 칸 | DB 함수·전이 표 하위 쿼리(목록·단건 둘 다) | 안 바뀜(같은 값) | 0024에 칸·트리거·대조·색인 | 리뷰 전(송금) | 약 3시간 | **함** |
| (4) 튜플 이어보기를 번호 하나로 | 이어보기 한 줄 | **바뀜**(정렬 순서) | 0036 등 | — | 약 2시간 | 안 함 |
| (5) 목록 조건 줄이기 | 송금·후보 목록의 겹친 조건 하나씩 | **바뀜**(쿼리 매개변수) | 없음 | 제안만 | 약 1시간 | 사용자·CORE 판단 |

- (1)~(3)을 하면 가장 복잡한 두 쿼리(잔고·송금 목록)에서 LATERAL·하위 쿼리 셋·DB 함수·CAST가 빠진다. 남는 것은 조인과 `칸 = 값` 조건뿐이다.
- (4)는 하지 않는 쪽을 추천한다. 튜플 비교는 PostgreSQL 색인을 그대로 타고, 조건 도우미 아래에서는 SQL 한 줄이다. 바꾸면 CORE가 보는 정렬 순서가 바뀐다.
- 가독성 규칙(4절)과 DBA용 SQL 생성본(5절)도 제안한다. 생성본은 만들 수 있다. 규칙 1(한 쿼리 한 블록)을 먼저 지켜야 코드에서 그대로 뽑힌다.

## 2. 안마다

### (1) 원장 잔고 — LATERAL 합계 대신 "N 이하 마지막 줄 하나"

**정확한가 — 그렇다.** 0036 가드 셋이 `aft_bal_amt` = "그 줄까지의 합"을 보장한다.

- 원장 줄 넣기 가드 `bcm_fn_addr_bal_l_guard`(0036): 줄 번호 = 잔고 행의 마지막 줄 번호 + 1, `aft_bal_amt` = 잔고 행 잔고 + `dlt_amt`. 줄은 넣기만 한다(UPDATE·DELETE 거절).
- 잔고 행 가드 `bcm_fn_addr_bal_m_guard`: 잔고 행은 0·줄 번호 0으로만 생긴다. 고칠 때는 줄 하나씩만이고, 잔고 = 그 줄의 `aft_bal_amt`여야 한다.
- 커밋 때 대조 `bcm_fn_addr_bal_verify`: 잔고 행 = 줄 합 = 마지막 줄의 `aft_bal_amt`.
- 그래서 한 주소·토큰 안에서 줄 k의 `aft_bal_amt` = 줄 1..k의 `dlt_amt` 합이다(0에서 시작해 한 줄씩 이어짐).
- 원장 번호(`ldgr_no`)는 카운터를 잡고 "지금 최대 + 1"로 매긴다. 줄 k+1은 줄 k가 잔고 행에 반영된 뒤에만 넣을 수 있다. 그래서 같은 키 안에서 원장 번호 순서 = 줄 번호 순서이고, "N 이하 마지막 원장 번호의 줄" = "N까지의 합"이다.
- 남는 위험은 두 방식이 같다. 행 트리거를 건너뛰는 `TRUNCATE`·DBA 직접 수정은 합 방식도 똑같이 틀린다.

전 (`JpaLedgerStore.kt:41`, 줄임):

```sql
SELECT m.ntwk_cd, m.addr, m.tkn_cd, ..., CAST(s.bal AS TEXT), s.last_ldgr_no, l.line_no, l.bctx_id,
       CAST(coalesce((SELECT sum(t.amt_mnr) FROM bcm_trf_m t WHERE ...), 0) AS TEXT),
       m.last_ldgr_no, CAST(m.bal_amt AS TEXT)
  FROM bcm_addr_bal_m m
  JOIN LATERAL (SELECT sum(x.dlt_amt) AS bal, max(x.ldgr_no) AS last_ldgr_no FROM bcm_addr_bal_l x
                 WHERE x.ntwk_cd = m.ntwk_cd AND x.addr = m.addr AND x.tkn_cd = m.tkn_cd AND x.ldgr_no <= :n) s
    ON s.last_ldgr_no IS NOT NULL
  JOIN bcm_addr_bal_l l ON l.ldgr_no = s.last_ldgr_no
 WHERE ...
```

후 ((2)까지 함께):

```sql
SELECT m.ntwk_cd      AS network,
       m.addr         AS address,
       m.tkn_cd       AS token,
       m.tkn_smbl     AS symbol,
       m.dcml         AS decimals,
       m.acnt_id      AS account_id,
       m.pool_cd      AS pool,
       m.addr_role_cd AS address_role,
       l.aft_bal_amt  AS balance,
       l.ldgr_no      AS last_ledger_no,
       l.line_no      AS last_line_no,
       l.bctx_id      AS last_bctx_id
FROM bcm_addr_bal_m m
JOIN bcm_addr_bal_l l
  ON l.ldgr_no = (
      SELECT max(x.ldgr_no)
      FROM bcm_addr_bal_l x
      WHERE x.ntwk_cd = m.ntwk_cd
        AND x.addr = m.addr
        AND x.tkn_cd = m.tkn_cd
        AND x.ldgr_no <= :watermark
  )
WHERE m.ntwk_cd = :network                                          -- 조건 도우미가 값이 있을 때만 남김
  AND (m.ntwk_cd, m.addr, m.tkn_cd) > (:afterNetwork, :afterAddress, :afterToken)
ORDER BY m.ntwk_cd, m.addr, m.tkn_cd
LIMIT :limit
```

- 빠지는 것: LATERAL, `sum`, CAST 셋(NUMERIC을 `BigDecimal`로 바로 받음), 송금 표 하위 쿼리((2)), 잔고 행 열 둘(`last_ldgr_no`·`bal_amt` — 불일치 경보용).
- 성능: Q0 계획에서 `max` 하위 쿼리는 줄 하나만 읽었다(`Index Only Scan Backward`). 지금 합계 방식은 주소마다 줄을 전부 읽으므로, 입금이 쌓일수록 느려진다. 후 방식은 줄 수와 상관없다.
- 앱의 불일치 경보(`LEDGER_BALANCE_MISMATCH`, 잔고 행 ≠ 줄 합)는 커밋 때 DB 대조가 이미 막는 경우라 지운다. 점검표의 "경보 판단을 application으로"는 할 일이 없어진다. 지금 이 경보를 보는 시험은 없다(검색 확인).
- 바뀌는 것: `JpaLedgerStore.kt`(잔고 조회), ADR-0053 결정 5에 바뀜 기록("N까지 원장 줄의 합"으로 계산 → 가드로 같은 값인 마지막 줄의 반영 뒤 잔고로 읽음, 불일치 경보 없앰 — 사용자 확인 필요). 명세 문구 "잔고는 N까지 원장 줄의 합입니다"는 값으로 여전히 맞아서 그대로 둔다.
- 시험: 기존 `LedgerApiTest` 10개 + 같은 N에서 "합 = 마지막 줄 값"을 비교하는 시험 하나(여러 키·과거 N·N 이하 줄 없음).

### (2) 나가는 중인 금액 — 송금 공개 포트로

지금: 원장 저장소가 송금 표 `bcm_trf_m`과 송금 상태 목록을 SQL에 직접 쓴다(기능 경계 위반, 점검표 항목). `lower(src_addr)`에 맞는 색인이 없어, 열린 송금이 많으면 잔고 한 페이지가 수 초까지 걸린다(Q0 측정: 열린 송금 6만 건에서 2.5초).

안 A — **송금 공개 포트(추천)**: 원장 서비스(`LedgerService`)가 잔고 페이지를 받은 뒤, 그 페이지의 주소들로 송금 기능에 한 번 묻는다.

```kotlin
// domain.transfer.port — 송금 기능의 작은 공개 포트(FeatureMap.PUBLIC)
interface OutgoingInFlight {
    /** 열린 송금(보류 포함)이 이 주소·토큰에서 보내는 금액의 합 — 조회 시각의 값(원장 아님). */
    fun sums(keys: Collection<BalanceKey>): Map<BalanceKey, BigInteger>
}
```

```sql
-- 송금 기능 안(transfer.persistence)
SELECT t.ntwk_cd                         AS network,
       lower(t.src_addr)                 AS address,
       coalesce(lower(t.tkn_cntr), 'NATIVE') AS token,
       sum(t.amt_mnr)                    AS in_flight
FROM bcm_trf_m t
WHERE t.trf_stcd IN ('SUBMITTED', 'BROADCAST', 'REPLACED', 'INCLUDED', 'HELD')
  AND (t.ntwk_cd, lower(t.src_addr)) IN (:networkAddresses)
GROUP BY t.ntwk_cd, lower(t.src_addr), coalesce(lower(t.tkn_cntr), 'NATIVE')
```

- 페이지당 행마다 하위 쿼리 → 페이지당 한 번. 열린 송금은 적어서(끝난 송금이 대부분) 부분 색인 `bcm_trf_m_open_ix`로도 충분하다. 더 빠르게 하려면 부분 색인 `(ntwk_cd, lower(src_addr)) WHERE trf_stcd IN (…)`(0024에 접기) — DB 검수 때 DBA와 정하면 된다.
- 열린 상태 목록은 송금 기능 한 곳(도메인 상수)에서 정한다. 지금은 원장 SQL에 글자로 박혀 있다.
- 일관성: `inFlightOut`은 원래 "조회 시각의 값"(원장 아님)이라 다른 문장으로 읽어도 뜻이 같다. 같은 읽기 트랜잭션 안에서 부른다.
- 바뀌는 것: 송금 포트 1(domain) + 구현 1(infra transfer) + 조립 1, `LedgerService`, 도메인 `LedgerBalance.inFlightOut`을 조회 응답 조립으로 옮김(또는 그대로 두고 서비스가 채움), `JpaLedgerStore`. 기능 지도(공개 목록)에 포트 추가. DDL 없음.

안 B — 잔고 행에 "보내는 중" 칸: **추천하지 않음.** ADR-0053 결정 기록 2("원장에 보내는 중 칸을 두지 않는다 — 원장은 확정만")와 어긋난다. 송금 전이마다 잔고 행(보내는 주소 — 자주 쓰는 행)을 잠가 경합이 생기고, 잔고 행 가드도 복잡해진다.

참고(이번 범위 밖): 일일 마감의 "보내는 중이라 보류" 판단(`JpaBalanceCloseStore.kt:494`)도 송금 표를 직접 읽고, 열림의 정의가 다르다(`FINALIZED`·`FAILED`만 뺌 — `REQUESTED` 포함). 같은 포트로 모을지는 원장 차례에 함께 본다.

### (3) 송금 목록 상태 거르기 — 송금 행에 조회 상태 칸

지금 (`TransferRequests.kt:169`, `TransferSql.kt:466`):

```sql
WHERE t.ntwk_cd = :n
  AND t.trf_stcd IN (:st)
  AND coalesce(bcm_fn_trf_stg((SELECT e.to_stcd FROM bcm_trf_trns_l e
                                WHERE e.trf_id = t.trf_id AND e.trf_seq = t.last_seq)), 'REQUESTED') IN (:qs)
```

같은 하위 쿼리가 송금 한 줄의 열 목록(`TRANSFER_ROW`)에도 있다(단건·목록 모두, 앱이 `queryStatus`로 바꿈).

후:

```sql
WHERE t.ntwk_cd = :network
  AND t.stts_cd IN (:statuses)
```

DDL(0024에 접기 — 첫 배포 전 제자리 변경, ADR-0067 방식):

```sql
-- bcm_trf_m
stts_cd VARCHAR(10) NOT NULL DEFAULT 'REQUESTED'
    CHECK (stts_cd IN ('REQUESTED', 'BROADCAST', 'REPLACED', 'CONFIRMED', 'FINALIZED', 'DROPPED')),

-- 상태 시각 트리거 bcm_fn_trf_m_stts_dttm (stts_dttm과 같은 자리 — 사실 칸, 앱이 쓴 값은 덮음)
IF TG_OP = 'INSERT' THEN
    NEW.stts_cd := 'REQUESTED';
...
IF NEW.last_seq IS DISTINCT FROM OLD.last_seq THEN
    NEW.stts_dttm := now();
    NEW.stts_cd := bcm_fn_trf_stg((SELECT e.to_stcd FROM bcm_trf_trns_l e
                                   WHERE e.trf_id = NEW.trf_id AND e.trf_seq = NEW.last_seq));
ELSE
    NEW.stts_dttm := OLD.stts_dttm;
    NEW.stts_cd := OLD.stts_cd;
END IF;

-- 커밋 때 대조 bcm_fn_trf_state_verify 에 한 줄: stts_cd = 마지막 이벤트 전이의 대응 단계(없으면 REQUESTED)
```

- 왜 트리거가 채우나: 한 갱신에서 이벤트를 내고 바로 HELD가 될 수 있어서, `trf_stcd`만으로는 조회 상태를 못 정한다(HELD는 보류 직전 상태로 보여야 함). 마지막 이벤트 전이를 봐야 한다. 송금 상태를 고치는 곳은 `TransferSql.kt:207` 한 곳이다. 거기서는 전이를 먼저 넣고 송금 행을 고치므로, BEFORE 트리거가 그 전이를 읽을 수 있다. 순서가 바뀌면 커밋 대조가 잡는다.
- 같은 값인가: 지금 앱 계산(`queryStatus(lastEventState)`)과 DB 함수(`bcm_fn_trf_stg`)는 같은 표다(`M2SchemaTest`가 대조). HELD는 지금도 보류 직전 status로 보이므로 결과가 같다. 기존 `TransferApiTest` 목록 시험으로 확인한다.
- 색인: 지금 `bcm_trf_m_stts_ix (ntwk_cd, trf_stcd, trf_id)`·`bcm_trf_m_stts_dttm_ix (ntwk_cd, trf_stcd, stts_dttm)`는 안쪽 상태로 먼저 좁히는 용도다. 후에는 `(ntwk_cd, stts_cd, trf_id)`·`(ntwk_cd, stts_cd, stts_dttm)`로 바꾸고, `held` 거르기용으로 `trf_stcd`를 앞에 둔 색인 하나를 남길지는 DB 검수 때 정한다.
- 바뀌는 것: `sql/ddl/0024`(칸·트리거·대조·색인), `TransferSql.kt`(`TRANSFER_ROW`의 하위 쿼리 → `t.stts_cd`, `LAST_EVENT` 상수 없앰), `TransferRequests.kt`(목록), 도메인 `TransferSummary`·`StoredTransfer`의 `lastEventState` → `status`, `TransferService`·`TransferController`·`TransferAdminController`(`queryStatus` 호출 대신 읽은 값), `TransferTransitions.statesFor`(목록에서 안 쓰면 지움), 엔티티(`TransferEntity`에 칸 — `ddl-auto: validate`), 시험(`M2SchemaTest`에 트리거·대조, 도메인 대응표 시험은 그대로).
- CORE가 보는 것: 안 바뀐다. `status` 값·뜻·`statusChangedAt` 그대로다.

### (4) 튜플 이어보기 → 행마다 하나뿐인 번호

지금 튜플 이어보기는 둘이다. 잔고(세 칸 `network, address, asset`)와 일일 마감 결과(두 칸 `address, asset`, 방향 있음).

전:

```sql
  AND (m.ntwk_cd, m.addr, m.tkn_cd) > (:afterNetwork, :afterAddress, :afterToken)
ORDER BY m.ntwk_cd, m.addr, m.tkn_cd
```

후(예: 잔고 행에 번호 칸 `bal_no BIGINT GENERATED ALWAYS AS IDENTITY` + 고유 색인):

```sql
  AND m.bal_no > :after
ORDER BY m.bal_no
```

- **정렬 뜻이 바뀐다.** 지금 순서는 키 순(명세 `x-pagination.order: [network, address, asset]`·설명 "정렬은 (`network`, `address`, `asset`) 오름차순"). `OpenApiSpecTest`가 명세 칸과 코드 정렬(`ListOrders`)을 대조한다. 번호로 바꾸면 잔고 행이 생긴 순서가 되어, CORE가 보는 정렬이 바뀐다(CORE 약속 표에는 없지만 명세로 공개된 결정 — ADR-0053·ADR-0057).
- 마감 결과는 대상 표(`bcm_bal_rcnl_tgt_l`)에 번호 칸을 더해야 하고, DISTINCT ON은 그대로 남는다.
- 얻는 것이 작다. 튜플 비교는 PostgreSQL이 색인 범위로 그대로 쓰고(Q0 계획: `Index Cond: ROW(...) > ROW(...)`), 조건 도우미 아래에서는 SQL 한 줄이다. 그래서 **하지 않는 쪽을 추천**한다.

### (5) 목록 API별 선택 조건과 출처 — 줄이는 것은 제안만

구분은 CORE 약속(`docs/design/daw-core-agreements.md`) 표의 말로 적는다(약속·결정·알릴 것).

| 목록 API | 선택 조건(페이지 칸 뺌) | 수 | 출처 | 구분 |
|---|---|---|---|---|
| `GET /admin/transactions` | network(필수), status, held, holdReason, heldBefore, from, to, statusChangedBefore | 8 | ADR-0062 3절·구현 기록 1b, ADR-0064 4.2 | 결정(조회 status 값은 알릴 것). `limit`·`order`는 약속(전신 API 모양) |
| `GET /admin/receipt-candidates` | network(필수), status, from, to, statusChangedBefore | 5 | ADR-0062 구현 기록 2 | 결정 |
| `GET /admin/holds` | network, reason, heldBefore | 3 | ADR-0062 구현 기록 3 | 결정(`reason` 값은 알릴 것 — ADR-0069) |
| `GET /admin/unmanaged-observations` | network(필수), address, accountId, from, to | 5 | ADR-0049 | 결정 |
| `GET /ledger/balances` | watermark, network, address, asset, pool, addressRole, accountId | 7 | ADR-0053 결정 5 | 결정(원장 대사). `pool`·`addressRole`은 CORE와 약속한 칸(ADR-0054 결정 기록 15로 되살림) |
| `GET /ledger/entries` | watermark, after, from, to, network, address | 6 | ADR-0053 결정 5 | 결정 |
| `GET /reconciliation/daily-closes/{closeId}/results` | generation, judgment, address | 3 | ADR-0057 결정 8 | 결정 |
| `GET /accounts/{accountId}/addresses` | network, symbol | 2 | 계정 API | 결정 |

줄일 수 있어 보이는 곳 — **CORE 계약이라 제안만**, 바꾸기 전 사용자 확인:

- 송금 목록·후보 목록의 `to`와 `statusChangedBefore`는 SQL에서 같은 조건이다(`stts_dttm < 값`). 차이는 `to`가 `from`과 함께만 쓰이고 31일 한도가 있다는 것뿐이다. 안: `statusChangedBefore`를 없애고 "끝나지 않은 status만 고르면 `to` 혼자 써도 됨"으로 바꾼다(매개변수 −1씩). CORE가 보는 매개변수가 바뀐다.
- 그 밖의 조건은 서로 다른 칸을 거르고, 출처가 각각 사용자 결정이라 줄이자고 하지 않는다. 예: `heldBefore`는 보류 시각, `statusChangedBefore`는 상태 시각이다. 잔고 `pool`·`addressRole`은 되살린 약속 칸이다.
- 조건 수 자체보다 "조건 하나가 SQL 한 줄"이 되게 하는 쪽(4절)이 가독성에 더 효과가 크다.

## 3. (1)~(3) 뒤 두 쿼리의 모양

송금 목록 후(조건 도우미 규칙 4절 적용):

```sql
SELECT t.trf_id       AS tx_id,
       ...
       t.stts_cd      AS status,
       t.stts_dttm    AS status_changed_at,
       t.held_dttm    AS held_at
FROM bcm_trf_m t
JOIN bcm_acnt_m c ON c.acnt_id = t.src_acnt_id
LEFT JOIN bcm_acnt_m d ON d.acnt_id = t.to_acnt_id
WHERE t.ntwk_cd = :network
  AND t.stts_cd IN (:statuses)        --? statuses
  AND t.trf_stcd = 'HELD'             --? held
  AND t.trf_stcd <> 'HELD'            --? notHeld
  AND t.held_dttm < :heldBefore       --? heldBefore
  AND t.hold_rsn_cd = :holdReason     --? holdReason
  AND t.stts_dttm >= :from            --? from
  AND t.stts_dttm < :to               --? to
  AND t.trf_id > :after               --? after asc
  AND t.trf_id < :after               --? after desc
ORDER BY t.trf_id ASC                 --? asc
ORDER BY t.trf_id DESC                --? desc
LIMIT :limit
```

남는 하위 쿼리는 요청 시각(`trns_no = 1` 전이의 시각) 하나다. 이것도 송금 행 칸으로 둘지는 DB 검수 때 볼 만하다(이번 지시 범위 밖이라 적기만 함).

## 4. 가독성 기준 제안 — DBA가 코드 안 SQL을 그대로 읽게

1. **한 쿼리 = 코드 한 블록.** `"""…""".trimIndent()` 하나에 문장 전체를 쓴다. 식·조건 조각 상수 끼워 넣기 금지(지금 `$CHANGED_AT`·`$LAST_EVENT`·`$NETWORK`·`$TRANSFER_ROW` 같은 것). 열 목록을 여러 쿼리가 함께 써야 하면 예외로 하고, 생성본(5절)에는 펼친 모양으로 싣는다.
2. **한 절 한 줄.** `SELECT`·`FROM`·`JOIN`·`WHERE`·`AND`·`GROUP BY`·`ORDER BY`·`LIMIT`가 줄 맨 앞, 키워드는 대문자, 들여쓰기 4칸, 조건 하나에 한 줄. 지금 일부 쿼리(원장 잔고·변동 내역)는 한 줄에 조건 여럿, 문자열 `+`로 이어 붙임이다.
3. **열 별칭 + 이름으로 읽기.** `AS balance`처럼 별칭을 달고 `Tuple`(`createNativeQuery(sql, Tuple::class.java)`)로 이름을 써서 읽는다. `r[14]` 위치 번호는 쓰지 않는다. NUMERIC은 `BigDecimal`로 받아 `CAST(… AS TEXT)`를 없앤다.
4. **조건 도우미가 붙이는 조건도 SQL에 보이게.** 3절처럼 생길 수 있는 조건을 모두 SQL 블록에 한 줄씩 써 두고, 줄 끝 표시(`--? 이름`)로 "값이 있을 때만 남는 줄"을 밝힌다. 도우미는 값이 없는 줄을 지우기만 하고 SQL 글자를 만들지 않는다. 그래서 DBA는 블록 하나로 가능한 모든 조건을 본다. 정렬 방향도 같은 방식(두 줄 중 하나)이다. 반대로 `(:x IS NULL OR 칸 = :x)`는 쓰지 않는다. 짧아 보이지만 준비된 문장이 일반 계획으로 바뀌면 색인을 못 쓸 수 있다.
5. **매개변수 이름은 뜻으로.** `:n`·`:hb`·`:qs` → `:network`·`:heldBefore`·`:statuses`.
6. **쿼리 위 한 줄 목적**(KDoc 첫 줄)과, PostgreSQL 전용 기능을 쓰면 그 이유(이미 ADR-0011 보강 규칙)를 단다. 이 줄이 생성본의 "목적"이 된다.
7. 검사: 1·2·4는 C0의 공용 해석기(Kotlin 문자열·SQL 주석 판별)가 생기면 시험으로 지킬 수 있다. 그 전에는 리뷰 점검 항목으로 둔다.

## 5. DBA 검수용 SQL 생성본

- **필요하다.** 네이티브 문장이 많다(infra 전체 약 370곳, 송금만 약 156곳). DBA가 Kotlin 파일을 돌아다니며 읽기는 어렵다. 기능별 한 문서(목적 한 줄 + SQL + 쓰는 PostgreSQL 기능)가 있으면 검수 범위·색인·실행 계획을 그 문서로 주고받을 수 있다.
- **만들 수 있다** — 두 방법.
  - (가) **코드에서 뽑기(추천)**: 저장소 소스의 SQL 블록과 바로 위 목적 줄을 읽어 `docs/db/queries.md`(기능별 절)로 만든다. 다른 생성본처럼 "생성본이 최신인지" 시험으로 지킨다. 조건 줄(`--? 이름`)이 그대로 보여 동적 쿼리도 한 덩어리로 나온다. 전제는 4절 규칙 1이다(조각 상수가 있으면 풀어야 해서 해석기가 복잡해짐). Kotlin 문자열 판별은 C0 공용 해석기를 쓴다(새 해석기를 따로 만들지 않음).
  - (나) 시험 중 실제 SQL 모으기: Hibernate `StatementInspector`로 시험이 낸 SQL을 모은다. 최종 SQL은 정확하지만, 조건 조합마다 다른 문장이 되고 시험이 안 지난 쿼리는 빠진다. 보조로만 쓸 만하다(예: 생성본에 있는데 시험에서 한 번도 안 나온 쿼리 경고).
- 시간: (가) 약 반나절(C0 해석기가 있으면), 규칙 1 정리 포함이면 기능마다 1시간 안팎이 더 든다.

## 6. 언제 할지 — 제안 순서

1. **리뷰 전(송금·입금·보류 — 사용자 리뷰 범위)**: (3) 송금 조회 상태 칸 → Q0 (다) 조건 도우미 + 4절 규칙을 동적 쿼리 넷(송금 목록·후보 목록·보류 목록·관리 밖 관찰)에 적용. 사용자가 리뷰 때 읽을 쿼리가 이 모양이 된다. 약 3시간 + 약 3시간.
2. **원장 차례**: (1)·(2)와 원장 쪽 동적 쿼리 셋(잔고·변동 내역·마감 결과)에 같은 규칙. 점검표의 저장소 나누기·위치 번호·송금 공개 포트·경보 판단 항목이 여기서 함께 끝난다. 약 3시간 + 2시간.
3. **DB 검수 전**: 5절 생성본(C0 해석기 뒤). 그 밖의 고정 쿼리를 4절 규칙으로 맞추는 일은 기능마다 1시간 안팎 단계로 나눈다.
4. (4)는 하지 않음, (5)는 사용자·CORE 판단 뒤.

## 7. 결정해 주실 것

- (1)·(2)·(3)을 할지, 그리고 6절의 때(리뷰 전 / 원장 차례).
- (1)을 하면 ADR-0053 결정 5에 바뀜 기록(합 계산 → 마지막 줄 값, 앱 불일치 경보 없앰).
- (5) 송금·후보 목록에서 `statusChangedBefore`를 `to`로 합칠지(CORE가 보는 매개변수 — CORE에 알릴 것).
- 4절 가독성 규칙과 5절 생성본(가)를 채택할지.
