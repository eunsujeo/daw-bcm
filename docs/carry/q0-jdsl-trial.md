# Q0 — 동적 쿼리 방식 시험 (Kotlin JDSL · JPA Criteria · 네이티브 + 조건 도우미)

- 날짜: 2026-10-24 · main `2d1cb76c` 기준 · 시험 브랜치 `trial/q0-jdsl` (`a513eb7a`, main 병합 안 함)
- 시험 브랜치 작업 트리: `/private/tmp/claude-501/-Users-mob-bit-Workspace-daw-bcm/827d6901-395f-44a8-a625-4d31c81c5243/scratchpad/wt-q0`
- 참고 파일: `/tmp/bcm-review/q0/` — Criteria 버전 두 파일, 실행 계획 비교 스크립트(`q0-explain.py`)와 합성 데이터(`q0-seed.sql`)
- 리뷰어 리뷰는 받지 않았다(시험).

## 1. 결론 먼저

- **추천: (다) 네이티브 + 조건 도우미.** JDSL은 지금 도입하지 않는다.
- 이유 셋.
  1. 동적 쿼리 7개 중 6개가 LATERAL·DISTINCT ON·튜플 비교·DB 함수·여러 LEFT JOIN 위 coalesce 같은 SQL 쪽 표현을 쓴다. JDSL은 LATERAL·DISTINCT ON을 못 쓰고, 튜플 비교는 문자열(`customPredicate`)로 넣어야 한다. 결국 "타입 안전"은 반쯤만 된다.
  2. 바꿔도 계정·입금·송금의 **고정 쿼리는 바꿀 필요가 없다**. 바뀌는 건 동적 쿼리 다섯 파일뿐이다. 그런데 이 저장소들은 대부분 네이티브다(송금 저장소: 네이티브 약 156곳, JPQL 0). JDSL을 넣으면 한 파일 안에 네이티브 문자열과 JDSL이 섞인다. 같은 송금 한 줄의 열 목록도 둘이 된다(단건 읽기·잠금 읽기는 네이티브에 남음).
  3. 실행 계획: (다)는 SQL이 그대로라 계획도 그대로다. JDSL은 LATERAL 하나를 상관 하위 쿼리 둘로 바꿔서 조금 느려졌다(3.6 → 4.3ms). Criteria는 튜플 비교를 OR로 풀어야 해서 이어보기 페이지가 4.6배 느려졌다(3.6 → 16.6ms). 뒤쪽 페이지일수록 더 느려진다.
- 점검표의 진짜 문제(이어 붙이는 문자열, `r[0]`~`r[14]` 위치 번호)는 (다)로도 풀린다. 조건 도우미가 `WHERE/AND`·매개변수를 한곳에서 만들고, 결과는 `Tuple`(열 별칭)로 이름을 붙여 읽는다.
- JDSL이 나은 점도 있다: 선택 조건이 `and(a?.let{..}, b?.let{..})` 한 덩어리로 읽히고, 결과를 `selectNew<Row>`로 이름 있는 객체로 받는다. 새로 짜는 저장소가 **엔티티 중심 + PostgreSQL 전용 기능이 없는** 조회라면 다시 볼 만하다.

## 2. 동적 쿼리 목록 (main `2d1cb76c`)

경로 머리 `adapters/bcm-infra/src/main/kotlin/com/whatto/bcm/infra/` 생략.

| 기능 | 파일:줄 | 조회 | 선택 조건 | 이어보기·정렬 | 지금 방식 | SQL 쪽 표현 |
|---|---|---|---|---|---|---|
| 원장 | `persistence/ledger/JpaLedgerStore.kt:41` | 잔고 `balances()` | 6 (네트워크·주소·토큰·풀·역할·계정) | 세 칸 튜플 `>` · 오름차순 고정 | 네이티브 이어 붙이기 | LATERAL 합계, 튜플 비교, CAST, 송금 표 하위 쿼리 |
| 원장 | `persistence/ledger/JpaLedgerStore.kt:131` | 변동 내역 `entries()` | 4 (네트워크·주소·기간 둘) | `ldgr_no >` · 고정 | 네이티브 이어 붙이기 | CAST |
| 대사(원장 파일) | `persistence/ledger/JpaLedgerStore.kt:260` | 일일 마감 결과 `results()` | 2 (판정·주소) | 두 칸 튜플 `>`/`<` · **정렬 방향** | 네이티브 이어 붙이기 | DISTINCT ON, 튜플 비교, CAST |
| 송금 | `transfer/persistence/TransferRequests.kt:169` | 송금 목록 `GET /admin/transactions` | 8 (조회 상태·보류·보류 전·보류 사유·바뀐 시각 셋) | id `>`/`<` · **정렬 방향** | 네이티브 이어 붙이기 | DB 함수 `bcm_fn_trf_stg`, 상관 하위 쿼리 둘 |
| 송금(내부 수신) | `transfer/persistence/JpaReceiptOpsStore.kt:46` | 수신 후보 목록 | 4 (상태·바뀐 시각 셋) | id · **정렬 방향** | 네이티브 이어 붙이기 | 없음(열 목록 상수 공유) |
| 보류 | `hold/persistence/JpaOpenHoldStore.kt:20` | 열린 보류 목록 | 3 (네트워크·사유·보류 전) | id · **정렬 방향** | 네이티브 이어 붙이기 | LEFT JOIN 셋 위 coalesce |
| 입금 | `deposit/persistence/JpaUnmanagedObservationStore.kt:75` | 관리 밖 관찰 목록 | 4 (주소·계정·기간 둘) | id · **정렬 방향** | 네이티브 이어 붙이기(문장 함수 분리) | 없음 |
| 계정 | `account/persistence/JpaIssuanceStore.kt:147` | 주소 목록 | 2 (네트워크·심볼) | 고정 | JPQL `(:n IS NULL OR …)` | 없음 — 그대로 둬도 됨 |

동적이 아닌 것: 계정 발급 선점 `JpaProvisioningWorkStore.kt:89`은 단계마다 표·키 열 이름을 바꾸지만 `FOR UPDATE SKIP LOCKED`라 네이티브 고정. `ProvisioningScope.kt:286`의 `(:pn IS NULL OR …)`는 조건 하나라 JPQL로 충분. 대사(`persistence/chain/`)에는 동적 조회가 없다.

### 어떤 방식이든 네이티브로 남는 것

`infra` 전체에서 센 수(문자열 등장 수 / 파일 수):

| 기능 | 수 |
|---|---|
| `FOR UPDATE` 25 / 14 · `FOR SHARE` 15 / 7 · `SKIP LOCKED` 5 / 4 | 선점·잠금 읽기 |
| `ON CONFLICT` 35 / 17 · `RETURNING` 41 / 17 | 멱등 삽입·영향 행 받기 |
| `pg_advisory` 6 / 5 | 계정 단위 줄 세우기 |
| `LATERAL` 16 / 12 · `DISTINCT ON` 3 / 2 | 조회 모양 |
| `clock_timestamp()` 108 / 14 | DB 시각 |

기능별로 이런 문장이 있는 파일: 송금 11/20, 입금 6/14, 계정 5/9, 대사 3/5, 원장 1/3, 이벤트 1/3, 웹훅 1/2, 보류 0/2. 즉 **어느 방식을 골라도 저장소 대부분은 네이티브로 남는다**(ADR-0011 보강의 기준 그대로). 고를 것은 위 표의 동적 조회 7개를 어떻게 쓰느냐뿐이다.

## 3. 좌표·버전

`scripts/check-versions.py`와 같은 방법(Maven Central `maven-metadata.xml`, 정식 번호만)으로 확인.

| 좌표 | 최신 안정판 | 비고 |
|---|---|---|
| `com.linecorp.kotlin-jdsl:jpql-dsl` | 3.9.0 (2026-05-11) | 시험에 쓴 것 |
| `com.linecorp.kotlin-jdsl:jpql-render` | 3.9.0 | 시험에 쓴 것 |
| `com.linecorp.kotlin-jdsl:spring-data-jpa-boot4-support` | 3.9.0 | 있음. 3.9.0 변경: "spring-data-jpa-boot4 proxy bean for Spring Boot 4 compatibility". 자동 설정을 들여오므로 시험엔 안 씀 |
| `com.linecorp.kotlin-jdsl:hibernate-support` | 3.9.0 | 있음. 빌드 기준 Hibernate 6.0(JDSL 저장소 `libs.versions.toml`) |

- 우리 쪽: Spring Boot 4.1.1 · Hibernate **7.4.5.Final**(Boot BOM — 지시문의 "Hibernate 6"이 아니라 7이다) · Kotlin 2.4.21 · JDK 25.
- 맞는지: support 모듈 없이 `jpql-dsl`·`jpql-render`만 쓰고 `EntityManager.createQuery(렌더된 JPQL)`로 실행했다(도우미 `persistence/Jdsl.kt` 25줄). 컴파일·실행 모두 됐다. JDSL 본체는 Kotlin 1.9.22로, boot4 support는 2.2.0으로 빌드돼 있다(pom). 2.4.21 컴파일러로 읽는 데 문제없었다.
- 릴리스: 3.8.1(04-08) · 3.8.2(04-21) · 3.9.0(05-11) 뒤 5개월 새 릴리스 없음.
- 시험 브랜치 카탈로그 이름은 `jdsl`(처음 쓴 `kotlin-jdsl`은 `libs.versions.kotlin`과 겹쳐 루트 빌드 스크립트가 깨졌다 — 도입하면 이 이름).
- verification-metadata: 시험 작업 트리에서만 `--write-verification-metadata sha256`으로 갱신(56줄 추가), **커밋하지 않음**.

## 4. 시험 결과

| 쿼리 | 방식 | 시험 | 결과 |
|---|---|---|---|
| 원장 `balances()` | JDSL | `:bcm-api:test --tests "*LedgerApiTest"` | 10/10 통과 (기준선 10/10) |
| 원장 `balances()` | Criteria(Hibernate 확장) | 같은 시험 | 10/10 통과 |
| 송금 목록 `list()` | JDSL | `:bcm-api:test --tests "*.TransferApiTest"` | 41/41 통과 (기준선 41/41) |
| 송금 목록 `list()` | Criteria(JPA 3.2) | 같은 시험 | 41/41 통과 |

시험이 실제로 지난 경로(시험 로그의 렌더된 JPQL로 확인): 잔고는 조건 없음·계정·역할·풀·네트워크+주소·네트워크+토큰·**세 칸 이어보기** 7가지, 송금 목록은 조회 상태(`bcm_fn_trf_stg` 함수 경로)·보류·보류 전·보류 사유·바뀐 시각·이어보기 양방향 11가지.

JDSL이 그린 잔고 JPQL(이어보기 있을 때 WHERE만):

```
... FROM AddressBalanceEntity AS m
INNER JOIN LedgerLineEntity AS l ON l.ldgrNo = (SELECT MAX(x.ldgrNo) FROM LedgerLineEntity AS x WHERE ... AND (x.ldgrNo <= :param5))
WHERE ((m.key.ntwkCd, m.key.addr, m.key.tknCd) > (:param6, :param7, :param8))
ORDER BY m.key.ntwkCd ASC, m.key.addr ASC, m.key.tknCd ASC
```

Hibernate 7이 만든 SQL(JDSL, 조건 없음):

```
select abe1_0.ntwk_cd, ..., (select sum(lle3_0.dlt_amt) from bcm.bcm_addr_bal_l lle3_0 where ... and (lle3_0.ldgr_no<=?)), ...
from bcm.bcm_addr_bal_m abe1_0
join bcm.bcm_addr_bal_l lle1_0 on lle1_0.ldgr_no=(select max(lle2_0.ldgr_no) from bcm.bcm_addr_bal_l lle2_0 where ...)
where 1=1 order by abe1_0.ntwk_cd,abe1_0.addr,abe1_0.tkn_cd fetch first ? rows only
```

Hibernate 7이 만든 SQL(Criteria — `joinLateral`):

```
from bcm.bcm_addr_bal_m abe1_0
join lateral (select sum(lle1_0.dlt_amt),max(lle1_0.ldgr_no) from bcm.bcm_addr_bal_l lle1_0 where ...) var_1_11_0(bal,last) on var_1_11_0.last is not null
join bcm.bcm_addr_bal_l lle2_0 on lle2_0.ldgr_no=var_1_11_0.last
where abe1_0.ntwk_cd>? or abe1_0.ntwk_cd=? and abe1_0.addr>? or abe1_0.ntwk_cd=? and abe1_0.addr=? and abe1_0.tkn_cd>?
```

### 실행 계획 (같은 데이터, 별도 PostgreSQL 18.6 컨테이너)

데이터: 잔고 행 4만, 원장 줄 100만(행마다 25줄), 송금 20만. `LIMIT 100`, 네 번 돌려 첫 번째 뺀 가운데 값.

| 경우 | 지금 네이티브 | JDSL | Criteria |
|---|---|---|---|
| 첫 페이지 | 3.78ms · 버퍼 8,624 | 5.29ms · 9,486 | 3.85ms · 8,624 |
| 세 칸 이어보기(중간 페이지) | 3.63ms · 8,625 | 4.31ms · 9,029 | **16.63ms · 10,015** |
| 계정 조건 | 0.87ms | 0.86ms | 0.85ms |

- JDSL: 이어보기는 `ROW(...) > ROW(...)` 색인 조건으로 그대로 탄다. 다만 LATERAL 하나(합·최대 한 번)가 상관 하위 쿼리 둘(합 한 번, 최대 한 번)로 갈려 행마다 색인을 한 번 더 읽는다.
- Criteria: OR로 풀린 조건은 색인 범위가 아니라 거르기(`Rows Removed by Filter: 32768`)가 된다. 뒤 페이지일수록 버리는 행이 늘어난다.
- 송금 목록은 세 방식의 SQL 모양이 같다(조인·하위 쿼리·조건 그대로, `LIMIT` ↔ `fetch first`, `'HELD'` 상수 ↔ 매개변수 차이뿐). 계획 차이는 따로 재지 않았다.

**방식과 상관없는 발견(원장 DB 검수로 넘길 것)**: 잔고 조회의 '나가는 중인 금액' 하위 쿼리는 `lower(t.src_addr)`에 맞는 색인이 없어 열린 송금을 행마다 훑는다. 열린 송금 6만 건으로 두면 세 방식 모두 첫 페이지가 약 2.5~2.8초였다(버퍼 100만). 점검표의 "나가는 중인 금액은 송금 공개 포트로"와 함께 볼 것.

### 표현 못 한 것·우회한 것

| 표현 | JDSL 3.9.0 | JPA Criteria (Hibernate 7) | 네이티브 |
|---|---|---|---|
| `JOIN LATERAL` | 없음 → 상관 하위 쿼리로 바꿈(계획 조금 바뀜) | `JpaRoot.joinLateral(subquery)` (Hibernate 확장) | 그대로 |
| 튜플 비교 `(a,b,c) > (:x,:y,:z)` | `customPredicate("({0}, {1}, {2}) > ({3}, {4}, {5})", …)` 문자열 — Hibernate HQL이 받아 줌 | 없음 → OR로 풀어 씀(느려짐) | 그대로 |
| `DISTINCT ON` (일일 마감 결과) | 없음 → 네이티브로 두거나 `NOT EXISTS`로 다시 써야 함 | 없음 | 그대로 |
| DB 함수 `bcm_fn_trf_stg(...)` | `function(String::class, "bcm_fn_trf_stg", …)` | `cb.function(...)` | 그대로 |
| `CAST(numeric AS TEXT)` | 필요 없어짐(BigDecimal로 바로 받음) | 필요 없어짐 | 필요 |
| 엔티티 사이 조인(연관 없음) | `join(entity).on(...)` | JPA 3.2 `join(Class)` | 그대로 |
| 열 이름 오타 | 컴파일 때 잡힘(속성 참조) | **실행 때**(문자열 `get("trfId")` — 메타모델 생성기 없이는) | 실행 때(시험) |

## 5. 같은 쿼리, 세 방식 (원장 잔고 — 줄인 발췌)

### (가) Kotlin JDSL — 시험 브랜치 `JpaLedgerStore.balances()`

```kotlin
Jdsl.list<BalanceRow>(em, query.limit) {
    val m = entity(AddressBalanceEntity::class, "m")
    val x = entity(LedgerLineEntity::class, "x")
    val l = entity(LedgerLineEntity::class, "l")
    val net = m(AddressBalanceEntity::key)(AddressBalanceKey::ntwkCd)
    // addr, tkn 같은 모양
    val sameKeyUpToN = and(x(LedgerLineEntity::ntwkCd).eq(net), /* addr, tkn */, x(LedgerLineEntity::ldgrNo).le(query.watermark))
    val lastNo = select(max(x(LedgerLineEntity::ldgrNo))).from(x).where(sameKeyUpToN).asSubquery()
    val upToN = select(sum(x(LedgerLineEntity::dltAmt))).from(x).where(sameKeyUpToN).asSubquery()
    selectNew<BalanceRow>(net, addr, tkn, /* … */, upToN, l(LedgerLineEntity::lineNo), /* … */)
        .from(m, join(l).on(l(LedgerLineEntity::ldgrNo).eq(lastNo)))
        .where(
            and(
                query.network?.let { net.eq(it.value) },
                query.address?.let { addr.eq(it.value.lowercase()) },
                query.account?.let { m(AddressBalanceEntity::acntId).eq(it.value) },
                query.after?.let {
                    customPredicate("({0}, {1}, {2}) > ({3}, {4}, {5})", net, addr, tkn,
                        value(it.network), value(it.address), value(it.token))
                },
            ),
        ).orderBy(net.asc(), addr.asc(), tkn.asc())
}
```

송금 목록도 같은 모양: `and(t(TransferEntity::ntwkCd).eq(...), query.held?.let { … }, query.afterId?.let { if (query.descending) trfId.lt(it.value) else trfId.gt(it.value) })`, 정렬은 `orderBy(if (query.descending) trfId.desc() else trfId.asc())`. 다만 열 29개 select 목록을 JDSL로 한 번 더 써야 했다(단건 읽기의 `TRANSFER_ROW`는 잠금 때문에 네이티브로 남음).

### (나) JPA Criteria — `/tmp/bcm-review/q0/JpaLedgerStore.criteria.kt`

```kotlin
val cb = em.unwrap(Session::class.java).criteriaBuilder
val q = cb.createQuery(BalanceRow::class.java)
val m = q.from(AddressBalanceEntity::class.java)
val net = m.get<AddressBalanceKey>("key").get<String>("ntwkCd")
val sub = q.subquery(Tuple::class.java) as JpaSubQuery<Tuple>
val x = sub.from(LedgerLineEntity::class.java)
sub.multiselect(cb.sum(x.get<BigDecimal>("dltAmt")).alias("bal"), cb.max(x.get<Long>("ldgrNo")).alias("last"))
    .where(cb.equal(x.get<String>("ntwkCd"), net), /* addr, tkn */, cb.le(x.get<Long>("ldgrNo"), query.watermark))
val s = (m as JpaRoot<AddressBalanceEntity>).joinLateral(sub)
s.on(cb.isNotNull(s.get<Long>("last")))
val where = mutableListOf<Predicate>()
query.network?.let { where += cb.equal(net, it.value) }
query.after?.let {
    where += cb.or(
        cb.greaterThan(net, it.network),
        cb.and(cb.equal(net, it.network), cb.greaterThan(addr, it.address)),
        cb.and(cb.equal(net, it.network), cb.equal(addr, it.address), cb.greaterThan(tkn, it.token)),
    )
}
q.select(cb.construct(BalanceRow::class.java, net, addr, /* … */)).where(*where.toTypedArray())
```

### (다) 네이티브 + 조건 도우미 — 스케치(코드 안 씀)

```kotlin
// 도우미(공용 한 파일): 조건이 있을 때만 붙이고 매개변수 이름을 한곳에서 만든다
val w = SqlWhere()
w.eq("m.ntwk_cd", query.network?.value)
w.eq("m.addr", query.address?.value?.lowercase())
w.eq("m.acnt_id", query.account?.value)
w.add(query.after) { "(m.ntwk_cd, m.addr, m.tkn_cd) > (${it(network)}, ${it(address)}, ${it(token)})" }
db.tuples(
    """
    SELECT m.ntwk_cd AS network, m.addr AS address, ..., s.bal AS up_to_n, ...
    FROM bcm_addr_bal_m m
    JOIN LATERAL (...) s ON s.last_ldgr_no IS NOT NULL
    JOIN bcm_addr_bal_l l ON l.ldgr_no = s.last_ldgr_no
    ${w.where()}
    ORDER BY m.ntwk_cd, m.addr, m.tkn_cd
    LIMIT :lim
    """.trimIndent(),
    *w.params, "n" to query.watermark, "lim" to query.limit,
).map { r -> BalanceRow(r.get("network", String::class.java), /* 이름으로 */) }
```

- `db.tuples`는 `em.createNativeQuery(sql, Tuple::class.java)` — 열 별칭으로 읽어 `r[14]` 같은 위치 번호가 없어진다. `NUMERIC`은 `BigDecimal`로 바로 받으면 `CAST(... AS TEXT)`도 필요 없다.
- 정렬 방향은 도우미가 `asc/desc`와 `>`/`<`를 함께 고른다(지금 다섯 곳이 같은 `if (query.descending) …`을 따로 쓴다).

## 6. 비교

| | (가) Kotlin JDSL | (나) JPA Criteria | (다) 네이티브 + 조건 도우미 |
|---|---|---|---|
| 읽기 쉬움 | 조건부가 가장 깔끔(`and(a?.let…)`). 대신 SQL이 안 보이고 엔티티 속성 이름으로 읽어야 함. 튜플·LATERAL 자리에 문자열이 다시 섞임 | 가장 김. 속성 이름이 문자열 | SQL이 그대로 보임(DBA·실행 계획과 바로 대조). 조건부는 도우미 호출 줄 |
| 바꿔야 할 범위 | 원장 1파일(조회 2개, 마감 결과는 DISTINCT ON이라 네이티브로 남거나 다시 씀) · 송금 2 · 보류 1 · 입금 1 · 계정 0 + 도우미 1 + 빌드·카탈로그·verification-metadata(별도 커밋) | 같은 5파일 + 이어보기 OR 성능 대책 | 같은 5파일 + 도우미 1. 의존성 없음 |
| 고정 쿼리(계정·입금·송금) | 바꿀 필요 없음 | 같음 | 같음 |
| 실행 계획 | 잔고: LATERAL → 하위 쿼리 둘(조금 느림). 송금 목록: 같음 | 잔고 이어보기: 색인 범위를 못 써 4.6배(뒤 페이지 더 나쁨) | 그대로 |
| Kotlin 올릴 때 위험 | JDSL이 `kotlin.internal.Exact`를 자기 jar에 같은 패키지로 넣어 컴파일러 추론에 기댄다 — Kotlin 컴파일러가 바뀌면 깨질 수 있는 곳. 새 의존성 하나의 릴리스 주기에 묶임 | 없음(JPA·Hibernate만) | 없음 |
| Hibernate 올릴 때 위험 | 렌더된 JPQL을 Hibernate가 다시 SQL로 바꿈 — 버전마다 생성 SQL이 달라질 수 있음(시험의 Hibernate SQL 로그로 확인 가능) | 같음 + Hibernate 확장 API(`joinLateral`) 사용 | 없음(SQL 직접) |
| 예상 시간 | 약 1.5일(1시간 단계 7~8개: 의존성 커밋·도우미·다섯 파일·마감 결과 처리·리뷰) | 약 1.5일 | 약 0.5~1일(1시간 단계 4~5개) |

## 7. 결정해 주실 것

- (가)·(나)·(다) 중 무엇으로 갈지. 추천은 (다).
- (가)를 고르면: 새 의존성 `com.linecorp.kotlin-jdsl:jpql-dsl`·`jpql-render` 3.9.0 추가 승인(별도 커밋 + verification-metadata), 일일 마감 결과(`DISTINCT ON`)는 네이티브로 둘지.
- 방식과 별개로: 잔고 조회 '나가는 중인 금액'의 색인 문제를 원장 DB 검수 단계에 넣을지.
