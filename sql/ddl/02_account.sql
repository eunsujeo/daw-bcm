-- account 기능의 표. 설계: docs/design/sequences/account.md 5.1~5.7·5.9절, transfer.md 10.7절
-- 시각 칼럼은 TIMESTAMPTZ, 앱 연결의 세션 시간대는 UTC. 행을 지우지 않는다(FK는 모두 ON DELETE RESTRICT).
-- 값이 늘 수 있는 코드 칼럼(종류·용도·상태·결과)은 CHECK 없이 앱이 검사한다.
-- 표 순서는 FK가 가리키는 표가 먼저다.

-- 계정(5.1절)
CREATE TABLE bcm_acnt_m (
    acnt_id       VARCHAR(64)  NOT NULL,
    acnt_typ_cd   VARCHAR(64)  NOT NULL,
    ext_acnt_id   VARCHAR(128) NOT NULL,
    acnt_pps_cd   VARCHAR(64)  NOT NULL,
    frst_reg_dttm TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_acnt_m_pk PRIMARY KEY (acnt_id),
    CONSTRAINT bcm_acnt_m_uk1 UNIQUE (ext_acnt_id),
    CONSTRAINT bcm_acnt_m_ck1 CHECK (char_length(ext_acnt_id) >= 1)
);
-- frst_reg_dttm UPDATE는 행 잠금(FOR UPDATE)에 필요해서다. 값은 바꾸지 않는다.
GRANT SELECT, INSERT, UPDATE (frst_reg_dttm) ON bcm_acnt_m TO bcm_api;
GRANT SELECT ON bcm_acnt_m TO bcm_executor, bcm_relay;

-- 라운드(5.2절)
CREATE TABLE bcm_stck_rnd_m (
    rnd_no        BIGINT GENERATED ALWAYS AS IDENTITY,
    prvd_cd       VARCHAR(64) NOT NULL,
    frst_reg_dttm TIMESTAMPTZ NOT NULL,
    CONSTRAINT bcm_stck_rnd_m_pk PRIMARY KEY (rnd_no)
);
GRANT SELECT, INSERT ON bcm_stck_rnd_m TO bcm_scheduler;

-- 계정 지갑 재고(5.2절)
CREATE TABLE bcm_stck_m (
    stck_no       BIGINT GENERATED ALWAYS AS IDENTITY,
    prvd_cd       VARCHAR(64) NOT NULL,
    stck_stcd     VARCHAR(64) NOT NULL,
    rnd_no        BIGINT      NOT NULL,
    rnd_seq       INTEGER     NOT NULL,
    frst_reg_dttm TIMESTAMPTZ NOT NULL,
    chng_dttm     TIMESTAMPTZ NOT NULL,
    rdy_dttm      TIMESTAMPTZ,
    CONSTRAINT bcm_stck_m_pk PRIMARY KEY (stck_no),
    CONSTRAINT bcm_stck_m_uk1 UNIQUE (rnd_no, rnd_seq),
    CONSTRAINT bcm_stck_m_fk1 FOREIGN KEY (rnd_no) REFERENCES bcm_stck_rnd_m (rnd_no) ON DELETE RESTRICT
);
CREATE INDEX bcm_stck_m_ix1 ON bcm_stck_m (prvd_cd, stck_no) WHERE stck_stcd = 'READY';
CREATE INDEX bcm_stck_m_ix2 ON bcm_stck_m (prvd_cd) WHERE stck_stcd = 'PENDING';
GRANT SELECT, INSERT, UPDATE (stck_stcd, chng_dttm, rdy_dttm) ON bcm_stck_m TO bcm_scheduler;
GRANT SELECT, UPDATE (stck_stcd, chng_dttm) ON bcm_stck_m TO bcm_api, bcm_relay;

-- stock composition(5.2절)
CREATE TABLE bcm_stck_cmps_l (
    stck_no  BIGINT      NOT NULL,
    ntwk_cd  VARCHAR(64) NOT NULL,
    tkn_smbl VARCHAR(32) NOT NULL,
    CONSTRAINT bcm_stck_cmps_l_pk PRIMARY KEY (stck_no, ntwk_cd, tkn_smbl),
    CONSTRAINT bcm_stck_cmps_l_fk1 FOREIGN KEY (stck_no) REFERENCES bcm_stck_m (stck_no) ON DELETE RESTRICT
);
GRANT SELECT, INSERT ON bcm_stck_cmps_l TO bcm_scheduler;

-- 벤더 bulk job(5.3절)
CREATE TABLE bcm_stck_bat_m (
    bat_id            BIGINT GENERATED ALWAYS AS IDENTITY,
    rnd_no            BIGINT       NOT NULL,
    bat_knd_cd        VARCHAR(64)  NOT NULL,
    nm_prfx           VARCHAR(128) NOT NULL,
    vndr_job_id       VARCHAR(128),
    vndr_mstr_key_ref VARCHAR(128),
    frst_reg_dttm     TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_stck_bat_m_pk PRIMARY KEY (bat_id),
    CONSTRAINT bcm_stck_bat_m_uk1 UNIQUE (rnd_no, bat_knd_cd),
    CONSTRAINT bcm_stck_bat_m_uk2 UNIQUE (nm_prfx),
    CONSTRAINT bcm_stck_bat_m_fk1 FOREIGN KEY (rnd_no) REFERENCES bcm_stck_rnd_m (rnd_no) ON DELETE RESTRICT
);
GRANT SELECT, INSERT, UPDATE (vndr_job_id, vndr_mstr_key_ref) ON bcm_stck_bat_m TO bcm_scheduler;

-- vault·키 자원(5.4절)
CREATE TABLE bcm_acnt_rsrc_m (
    rsrc_id       BIGINT GENERATED ALWAYS AS IDENTITY,
    stck_no       BIGINT       NOT NULL,
    rsrc_knd_cd   VARCHAR(64)  NOT NULL,
    vndr_ref      VARCHAR(128) NOT NULL,
    frst_reg_dttm TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_acnt_rsrc_m_pk PRIMARY KEY (rsrc_id),
    CONSTRAINT bcm_acnt_rsrc_m_uk1 UNIQUE (stck_no, rsrc_knd_cd),
    CONSTRAINT bcm_acnt_rsrc_m_uk2 UNIQUE (vndr_ref),
    CONSTRAINT bcm_acnt_rsrc_m_uk3 UNIQUE (rsrc_id, stck_no),
    CONSTRAINT bcm_acnt_rsrc_m_fk1 FOREIGN KEY (stck_no) REFERENCES bcm_stck_m (stck_no) ON DELETE RESTRICT
);
GRANT SELECT, INSERT ON bcm_acnt_rsrc_m TO bcm_scheduler;
GRANT SELECT ON bcm_acnt_rsrc_m TO bcm_executor;

-- 네트워크 자원(5.5절)
CREATE TABLE bcm_ntwk_rsrc_m (
    stck_no       BIGINT       NOT NULL,
    ntwk_cd       VARCHAR(64)  NOT NULL,
    acnt_rsrc_id  BIGINT       NOT NULL,
    vndr_ref      VARCHAR(128),
    wllt_addr     VARCHAR(128) NOT NULL,
    frst_reg_dttm TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_ntwk_rsrc_m_pk PRIMARY KEY (stck_no, ntwk_cd),
    CONSTRAINT bcm_ntwk_rsrc_m_uk1 UNIQUE (ntwk_cd, wllt_addr),
    CONSTRAINT bcm_ntwk_rsrc_m_uk2 UNIQUE (stck_no, ntwk_cd, wllt_addr),
    CONSTRAINT bcm_ntwk_rsrc_m_fk1 FOREIGN KEY (acnt_rsrc_id, stck_no)
        REFERENCES bcm_acnt_rsrc_m (rsrc_id, stck_no) ON DELETE RESTRICT,
    CONSTRAINT bcm_ntwk_rsrc_m_ck1 CHECK (wllt_addr !~ '\s')
);
CREATE INDEX bcm_ntwk_rsrc_m_ix1 ON bcm_ntwk_rsrc_m (acnt_rsrc_id, stck_no);
CREATE UNIQUE INDEX bcm_ntwk_rsrc_m_ux1 ON bcm_ntwk_rsrc_m (vndr_ref) WHERE vndr_ref IS NOT NULL;
GRANT SELECT, INSERT ON bcm_ntwk_rsrc_m TO bcm_scheduler;
GRANT SELECT ON bcm_ntwk_rsrc_m TO bcm_api, bcm_relay, bcm_executor;

-- 자산 자원(5.6절)
CREATE TABLE bcm_ast_rsrc_m (
    stck_no       BIGINT       NOT NULL,
    ntwk_cd       VARCHAR(64)  NOT NULL,
    tkn_smbl      VARCHAR(32)  NOT NULL,
    vndr_ast_id   VARCHAR(128),
    frst_reg_dttm TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_ast_rsrc_m_pk PRIMARY KEY (stck_no, ntwk_cd, tkn_smbl),
    CONSTRAINT bcm_ast_rsrc_m_fk1 FOREIGN KEY (stck_no, ntwk_cd)
        REFERENCES bcm_ntwk_rsrc_m (stck_no, ntwk_cd) ON DELETE RESTRICT
);
CREATE INDEX bcm_ast_rsrc_m_ix1 ON bcm_ast_rsrc_m (ntwk_cd, tkn_smbl, vndr_ast_id);
GRANT SELECT, INSERT ON bcm_ast_rsrc_m TO bcm_scheduler;
GRANT SELECT ON bcm_ast_rsrc_m TO bcm_api;

-- 벤더 호출(5.7절). 호출 종류는 늘지 않는 네 값이라 CHECK에 묶는다.
CREATE TABLE bcm_vndr_call_l (
    call_id     BIGINT GENERATED ALWAYS AS IDENTITY,
    call_knd_cd VARCHAR(64)  NOT NULL,
    stck_no     BIGINT,
    bat_id      BIGINT,
    ntwk_cd     VARCHAR(64),
    tkn_smbl    VARCHAR(32),
    ref_call_id BIGINT,
    req_body    BYTEA        NOT NULL,
    idmp_key    VARCHAR(128),
    req_dttm    TIMESTAMPTZ  NOT NULL,
    rslt_dvcd   VARCHAR(64),
    rslt_dttm   TIMESTAMPTZ,
    CONSTRAINT bcm_vndr_call_l_pk PRIMARY KEY (call_id),
    CONSTRAINT bcm_vndr_call_l_fk1 FOREIGN KEY (stck_no) REFERENCES bcm_stck_m (stck_no) ON DELETE RESTRICT,
    CONSTRAINT bcm_vndr_call_l_fk2 FOREIGN KEY (bat_id) REFERENCES bcm_stck_bat_m (bat_id) ON DELETE RESTRICT,
    CONSTRAINT bcm_vndr_call_l_fk3 FOREIGN KEY (ref_call_id) REFERENCES bcm_vndr_call_l (call_id) ON DELETE RESTRICT,
    CONSTRAINT bcm_vndr_call_l_ck1 CHECK (call_knd_cd IN ('BULK_START', 'BULK_FIND', 'CREATE', 'EXIST_FIND')),
    CONSTRAINT bcm_vndr_call_l_ck2 CHECK ((call_knd_cd IN ('BULK_START', 'BULK_FIND')) = (bat_id IS NOT NULL)),
    CONSTRAINT bcm_vndr_call_l_ck3 CHECK ((call_knd_cd IN ('CREATE', 'EXIST_FIND')) = (stck_no IS NOT NULL)),
    CONSTRAINT bcm_vndr_call_l_ck4 CHECK (call_knd_cd NOT IN ('CREATE', 'EXIST_FIND') OR ntwk_cd IS NOT NULL),
    CONSTRAINT bcm_vndr_call_l_ck5 CHECK ((call_knd_cd IN ('BULK_FIND', 'EXIST_FIND')) = (ref_call_id IS NOT NULL)),
    CONSTRAINT bcm_vndr_call_l_ck6 CHECK (call_knd_cd = 'CREATE' OR rslt_dvcd IS NULL),
    CONSTRAINT bcm_vndr_call_l_ck7 CHECK ((rslt_dvcd IS NULL) = (rslt_dttm IS NULL))
);
CREATE UNIQUE INDEX bcm_vndr_call_l_ux1 ON bcm_vndr_call_l (idmp_key) WHERE idmp_key IS NOT NULL;
CREATE UNIQUE INDEX bcm_vndr_call_l_ux2 ON bcm_vndr_call_l (bat_id) WHERE call_knd_cd = 'BULK_START';
CREATE INDEX bcm_vndr_call_l_ix1 ON bcm_vndr_call_l (stck_no, ntwk_cd, tkn_smbl, call_id);
CREATE INDEX bcm_vndr_call_l_ix2 ON bcm_vndr_call_l (bat_id);
CREATE INDEX bcm_vndr_call_l_ix3 ON bcm_vndr_call_l (ref_call_id);
GRANT SELECT, INSERT, UPDATE (rslt_dvcd, rslt_dttm) ON bcm_vndr_call_l TO bcm_scheduler;

-- 벤더 응답(5.7절)
CREATE TABLE bcm_vndr_rsp_l (
    rsp_id      BIGINT GENERATED ALWAYS AS IDENTITY,
    call_id     BIGINT      NOT NULL,
    http_status INTEGER     NOT NULL,
    rsp_body    BYTEA,
    lease_tkn   VARCHAR(64) NOT NULL,
    rcv_dttm    TIMESTAMPTZ NOT NULL,
    CONSTRAINT bcm_vndr_rsp_l_pk PRIMARY KEY (rsp_id),
    CONSTRAINT bcm_vndr_rsp_l_fk1 FOREIGN KEY (call_id) REFERENCES bcm_vndr_call_l (call_id) ON DELETE RESTRICT
);
CREATE INDEX bcm_vndr_rsp_l_ix1 ON bcm_vndr_rsp_l (call_id, rsp_id);
GRANT SELECT, INSERT ON bcm_vndr_rsp_l TO bcm_scheduler;

-- 계정 주소(5.9절)
CREATE TABLE bcm_acnt_addr_m (
    acnt_id       VARCHAR(64)  NOT NULL,
    ntwk_cd       VARCHAR(64)  NOT NULL,
    wllt_addr     VARCHAR(128) NOT NULL,
    stck_no       BIGINT       NOT NULL,
    frst_reg_dttm TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_acnt_addr_m_pk PRIMARY KEY (acnt_id, ntwk_cd),
    CONSTRAINT bcm_acnt_addr_m_uk1 UNIQUE (ntwk_cd, wllt_addr),
    CONSTRAINT bcm_acnt_addr_m_fk1 FOREIGN KEY (acnt_id) REFERENCES bcm_acnt_m (acnt_id) ON DELETE RESTRICT,
    CONSTRAINT bcm_acnt_addr_m_fk2 FOREIGN KEY (stck_no, ntwk_cd, wllt_addr)
        REFERENCES bcm_ntwk_rsrc_m (stck_no, ntwk_cd, wllt_addr) ON DELETE RESTRICT,
    CONSTRAINT bcm_acnt_addr_m_ck1 CHECK (wllt_addr !~ '\s')
);
CREATE INDEX bcm_acnt_addr_m_ix1 ON bcm_acnt_addr_m (stck_no);
GRANT SELECT, INSERT ON bcm_acnt_addr_m TO bcm_api, bcm_scheduler;
GRANT SELECT ON bcm_acnt_addr_m TO bcm_relay, bcm_executor;

-- 계정 매핑(5.9절). 행을 지우지 않고 빼기는 UNMAPPED로.
CREATE TABLE bcm_acnt_ast_m (
    acnt_id  VARCHAR(64) NOT NULL,
    ntwk_cd  VARCHAR(64) NOT NULL,
    tkn_smbl VARCHAR(32) NOT NULL,
    map_stcd VARCHAR(64) NOT NULL,
    CONSTRAINT bcm_acnt_ast_m_pk PRIMARY KEY (acnt_id, ntwk_cd, tkn_smbl),
    CONSTRAINT bcm_acnt_ast_m_fk1 FOREIGN KEY (acnt_id, ntwk_cd)
        REFERENCES bcm_acnt_addr_m (acnt_id, ntwk_cd) ON DELETE RESTRICT
);
GRANT SELECT, INSERT, UPDATE (map_stcd) ON bcm_acnt_ast_m TO bcm_api;
GRANT SELECT ON bcm_acnt_ast_m TO bcm_relay;

-- 매핑 이력(5.9절, 관리용 — 서비스는 읽지 않는다)
CREATE TABLE bcm_acnt_ast_l (
    hist_no  BIGINT GENERATED ALWAYS AS IDENTITY,
    acnt_id  VARCHAR(64) NOT NULL,
    ntwk_cd  VARCHAR(64) NOT NULL,
    tkn_smbl VARCHAR(32) NOT NULL,
    act_cd   VARCHAR(64) NOT NULL,
    req_id   VARCHAR(64) NOT NULL,
    act_dttm TIMESTAMPTZ NOT NULL,
    CONSTRAINT bcm_acnt_ast_l_pk PRIMARY KEY (hist_no),
    CONSTRAINT bcm_acnt_ast_l_fk1 FOREIGN KEY (acnt_id) REFERENCES bcm_acnt_m (acnt_id) ON DELETE RESTRICT
);
CREATE INDEX bcm_acnt_ast_l_ix1 ON bcm_acnt_ast_l (acnt_id);
GRANT INSERT ON bcm_acnt_ast_l TO bcm_api;

-- 출금 주소 배정(transfer.md 10.7절). 행이 없으면 배정 이력 없음.
CREATE TABLE bcm_addr_asgn_m (
    ntwk_cd        VARCHAR(64)  NOT NULL,
    wllt_addr      VARCHAR(128) NOT NULL,
    last_asgn_dttm TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_addr_asgn_m_pk PRIMARY KEY (ntwk_cd, wllt_addr),
    CONSTRAINT bcm_addr_asgn_m_fk1 FOREIGN KEY (ntwk_cd, wllt_addr)
        REFERENCES bcm_acnt_addr_m (ntwk_cd, wllt_addr) ON DELETE RESTRICT
);
GRANT SELECT, INSERT, UPDATE (last_asgn_dttm) ON bcm_addr_asgn_m TO bcm_api;
