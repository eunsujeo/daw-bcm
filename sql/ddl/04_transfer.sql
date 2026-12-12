-- transfer 기능의 표. 설계: docs/design/sequences/transfer.md 10절
-- 시각 칼럼은 TIMESTAMPTZ, 앱 연결의 세션 시간대는 UTC. 행을 지우지 않는다(FK는 모두 ON DELETE RESTRICT).
-- 값이 늘 수 있는 코드 칼럼(종류·상태·사유·응답 종류)은 CHECK 없이 앱이 검사한다. 종결 상태 셋은 늘지 않아 CHECK·부분 인덱스에 쓴다.
-- 금액은 실제 값 NUMERIC(정밀도·자릿수 지정 없음).

-- 송금(10.1절). 보내는 주소 FK에는 열린 송금 부분 인덱스만 둔다(10.10절 결정 9).
CREATE TABLE bcm_trf_m (
    trf_id         VARCHAR(64)  NOT NULL,
    trf_typ_cd     VARCHAR(64)  NOT NULL,
    ext_tx_id      VARCHAR(128) NOT NULL,
    tid            VARCHAR(64)  NOT NULL,
    ntwk_cd        VARCHAR(64)  NOT NULL,
    src_addr       VARCHAR(128) NOT NULL,
    trf_stcd       VARCHAR(64)  NOT NULL,
    fail_rsn_cd    VARCHAR(64),
    hold_rsn_cd    VARCHAR(64),
    held_dttm      TIMESTAMPTZ,
    sbmt_dttm      TIMESTAMPTZ,
    lease_tkn      VARCHAR(64),
    next_run_dttm  TIMESTAMPTZ,
    frst_reg_dttm  TIMESTAMPTZ  NOT NULL,
    stts_chng_dttm TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_trf_m_pk PRIMARY KEY (trf_id),
    CONSTRAINT bcm_trf_m_uk1 UNIQUE (ext_tx_id),
    CONSTRAINT bcm_trf_m_fk1 FOREIGN KEY (ntwk_cd, src_addr)
        REFERENCES bcm_acnt_addr_m (ntwk_cd, wllt_addr) ON DELETE RESTRICT,
    CONSTRAINT bcm_trf_m_ck1 CHECK ((trf_stcd IN ('FINALIZED', 'FAILED', 'DROPPED')) = (next_run_dttm IS NULL)),
    CONSTRAINT bcm_trf_m_ck2 CHECK (fail_rsn_cd IS NULL OR trf_stcd IN ('FAILED', 'DROPPED')),
    CONSTRAINT bcm_trf_m_ck3 CHECK (trf_stcd <> 'DROPPED' OR fail_rsn_cd IS NOT NULL),
    CONSTRAINT bcm_trf_m_ck4 CHECK ((hold_rsn_cd IS NULL) = (held_dttm IS NULL)),
    CONSTRAINT bcm_trf_m_ck5 CHECK (hold_rsn_cd IS NULL OR trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED')),
    CONSTRAINT bcm_trf_m_ck6 CHECK (trf_stcd = 'REQUESTED' OR sbmt_dttm IS NOT NULL)
);
CREATE INDEX bcm_trf_m_ix1 ON bcm_trf_m (tid, trf_id);
CREATE INDEX bcm_trf_m_ix2 ON bcm_trf_m (ntwk_cd, src_addr) WHERE trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED');
CREATE INDEX bcm_trf_m_ix3 ON bcm_trf_m (next_run_dttm) WHERE trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED');
GRANT SELECT, INSERT ON bcm_trf_m TO bcm_api;
GRANT SELECT, UPDATE (trf_stcd, fail_rsn_cd, hold_rsn_cd, held_dttm, sbmt_dttm, lease_tkn, next_run_dttm, stts_chng_dttm)
    ON bcm_trf_m TO bcm_executor;
GRANT SELECT, UPDATE (next_run_dttm) ON bcm_trf_m TO bcm_relay;

-- 송금 이동(10.2절). 쌓기만 한다.
CREATE TABLE bcm_trf_leg_l (
    trf_id   VARCHAR(64)  NOT NULL,
    leg_no   INTEGER      NOT NULL,
    tkn_smbl VARCHAR(32)  NOT NULL,
    amt      NUMERIC      NOT NULL,
    rcv_addr VARCHAR(128) NOT NULL,
    CONSTRAINT bcm_trf_leg_l_pk PRIMARY KEY (trf_id, leg_no),
    CONSTRAINT bcm_trf_leg_l_fk1 FOREIGN KEY (trf_id) REFERENCES bcm_trf_m (trf_id) ON DELETE RESTRICT,
    CONSTRAINT bcm_trf_leg_l_ck1 CHECK (leg_no BETWEEN 0 AND 9),
    CONSTRAINT bcm_trf_leg_l_ck2 CHECK (amt > 0),
    CONSTRAINT bcm_trf_leg_l_ck3 CHECK (rcv_addr !~ '\s')
);
GRANT SELECT, INSERT ON bcm_trf_leg_l TO bcm_api;
GRANT SELECT ON bcm_trf_leg_l TO bcm_executor, bcm_relay;

-- 송금 시도(10.3절). req_body는 바꾸지 않는다(UPDATE 권한 없음).
CREATE TABLE bcm_trf_atmp_m (
    trf_id        VARCHAR(64)  NOT NULL,
    atmp_no       INTEGER      NOT NULL,
    req_body      BYTEA        NOT NULL,
    vndr_trf_id   VARCHAR(128),
    vndr_stcd     VARCHAR(64),
    tx_hash       VARCHAR(128),
    frst_reg_dttm TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_trf_atmp_m_pk PRIMARY KEY (trf_id, atmp_no),
    CONSTRAINT bcm_trf_atmp_m_fk1 FOREIGN KEY (trf_id) REFERENCES bcm_trf_m (trf_id) ON DELETE RESTRICT,
    CONSTRAINT bcm_trf_atmp_m_ck1 CHECK (atmp_no >= 1)
);
CREATE UNIQUE INDEX bcm_trf_atmp_m_ux1 ON bcm_trf_atmp_m (vndr_trf_id) WHERE vndr_trf_id IS NOT NULL;
-- UNIQUE 아님 — 송금끼리 txHash가 같아도 된다
CREATE INDEX bcm_trf_atmp_m_ix1 ON bcm_trf_atmp_m (tx_hash) WHERE tx_hash IS NOT NULL;
GRANT SELECT, INSERT, UPDATE (vndr_trf_id, vndr_stcd, tx_hash) ON bcm_trf_atmp_m TO bcm_executor;
GRANT SELECT ON bcm_trf_atmp_m TO bcm_api, bcm_relay;

-- 송금 벤더 응답(10.4절). 쌓기만 한다.
CREATE TABLE bcm_trf_rsp_l (
    rsp_id      BIGINT GENERATED ALWAYS AS IDENTITY,
    trf_id      VARCHAR(64) NOT NULL,
    atmp_no     INTEGER     NOT NULL,
    rsp_knd_cd  VARCHAR(64) NOT NULL,
    http_status INTEGER     NOT NULL,
    rsp_body    BYTEA,
    rcv_dttm    TIMESTAMPTZ NOT NULL,
    CONSTRAINT bcm_trf_rsp_l_pk PRIMARY KEY (rsp_id),
    CONSTRAINT bcm_trf_rsp_l_fk1 FOREIGN KEY (trf_id, atmp_no)
        REFERENCES bcm_trf_atmp_m (trf_id, atmp_no) ON DELETE RESTRICT
);
CREATE INDEX bcm_trf_rsp_l_ix1 ON bcm_trf_rsp_l (trf_id, atmp_no, rsp_id);
GRANT INSERT ON bcm_trf_rsp_l TO bcm_executor;

-- 송금 상태 기록(10.5절). 쌓기만 한다.
CREATE TABLE bcm_trf_trns_l (
    trns_id     BIGINT GENERATED ALWAYS AS IDENTITY,
    trf_id      VARCHAR(64) NOT NULL,
    trf_stcd    VARCHAR(64) NOT NULL,
    hold_rsn_cd VARCHAR(64),
    trns_dttm   TIMESTAMPTZ NOT NULL,
    CONSTRAINT bcm_trf_trns_l_pk PRIMARY KEY (trns_id),
    CONSTRAINT bcm_trf_trns_l_fk1 FOREIGN KEY (trf_id) REFERENCES bcm_trf_m (trf_id) ON DELETE RESTRICT
);
CREATE INDEX bcm_trf_trns_l_ix1 ON bcm_trf_trns_l (trf_id, trns_id);
GRANT INSERT ON bcm_trf_trns_l TO bcm_executor;

-- 비상 정지(10.6절). 행은 하나뿐이고 DDL이 넣는다.
-- executor의 hlt_no UPDATE는 FOR SHARE 잠금에 필요해서다(CHECK로 값은 바뀌지 않음, 결정 11).
CREATE TABLE bcm_trf_hlt_m (
    hlt_no SMALLINT NOT NULL,
    hlt_yn BOOLEAN  NOT NULL,
    ver_no BIGINT   NOT NULL,
    CONSTRAINT bcm_trf_hlt_m_pk PRIMARY KEY (hlt_no),
    CONSTRAINT bcm_trf_hlt_m_ck1 CHECK (hlt_no = 1),
    CONSTRAINT bcm_trf_hlt_m_ck2 CHECK (ver_no >= 1)
);
INSERT INTO bcm_trf_hlt_m (hlt_no, hlt_yn, ver_no) VALUES (1, false, 1);
GRANT SELECT, UPDATE (hlt_yn, ver_no) ON bcm_trf_hlt_m TO bcm_api;
GRANT SELECT, UPDATE (hlt_no) ON bcm_trf_hlt_m TO bcm_executor;

-- 정지 이력(10.6절). 쌓기만 한다. 처음 상태(버전 1)는 이력이 없다.
CREATE TABLE bcm_trf_hlt_l (
    ver_no    BIGINT       NOT NULL,
    hlt_yn    BOOLEAN      NOT NULL,
    oprt_id   VARCHAR(64)  NOT NULL,
    chng_rsn  VARCHAR(500) NOT NULL,
    chng_dttm TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_trf_hlt_l_pk PRIMARY KEY (ver_no),
    CONSTRAINT bcm_trf_hlt_l_ck1 CHECK (ver_no >= 2)
);
GRANT SELECT, INSERT ON bcm_trf_hlt_l TO bcm_api;
