-- common 기능의 표. 설계: docs/design/sequences/account.md 5.8·5.10절, events.md 5절
-- 시각 칼럼은 TIMESTAMPTZ, 앱 연결의 세션 시간대는 UTC. 행을 지우지 않는다.

-- 연결 환경·채우기 lease(5.10절). 행은 하나뿐.
CREATE TABLE bcm_prvd_bndg_m (
    bndg_no         SMALLINT     NOT NULL,
    prvd_cd         VARCHAR(64)  NOT NULL,
    api_env         VARCHAR(256) NOT NULL,
    vndr_tnnt_id    VARCHAR(128) NOT NULL,
    ntwk_mode_cd    VARCHAR(64)  NOT NULL,
    frst_reg_dttm   TIMESTAMPTZ  NOT NULL,
    lease_tkn       VARCHAR(64),
    lease_expr_dttm TIMESTAMPTZ,
    CONSTRAINT bcm_prvd_bndg_m_pk PRIMARY KEY (bndg_no),
    CONSTRAINT bcm_prvd_bndg_m_ck1 CHECK (bndg_no = 1),
    CONSTRAINT bcm_prvd_bndg_m_ck2 CHECK ((lease_tkn IS NULL) = (lease_expr_dttm IS NULL))
);
GRANT SELECT, INSERT ON bcm_prvd_bndg_m TO bcm_api;
GRANT SELECT, INSERT, UPDATE (lease_tkn, lease_expr_dttm) ON bcm_prvd_bndg_m TO bcm_scheduler;
GRANT SELECT ON bcm_prvd_bndg_m TO bcm_executor;

-- public asset 목록(5.8절). 자릿수·토큰 주소는 저장소 카탈로그 파일에 있다.
CREATE TABLE bcm_pblc_ast_m (
    ntwk_cd   VARCHAR(64) NOT NULL,
    tkn_smbl  VARCHAR(32) NOT NULL,
    open_dttm TIMESTAMPTZ NOT NULL,
    CONSTRAINT bcm_pblc_ast_m_pk PRIMARY KEY (ntwk_cd, tkn_smbl)
);
GRANT SELECT, INSERT ON bcm_pblc_ast_m TO bcm_scheduler;
GRANT SELECT ON bcm_pblc_ast_m TO bcm_api, bcm_relay;

-- 아웃박스(events.md 5.1절). FK 없음 — BCTX id는 송금·입금 어느 쪽이든(5.3절 결정 2).
CREATE TABLE bcm_evnt_otbx_l (
    evnt_id       VARCHAR(64) NOT NULL,
    bctx_id       VARCHAR(64) NOT NULL,
    evnt_seq      INTEGER     NOT NULL,
    evnt_body     JSONB       NOT NULL,
    frst_reg_dttm TIMESTAMPTZ NOT NULL,
    pbls_dttm     TIMESTAMPTZ,
    ack_dttm      TIMESTAMPTZ,
    ack_rqst_id   VARCHAR(64),
    CONSTRAINT bcm_evnt_otbx_l_pk PRIMARY KEY (evnt_id),
    CONSTRAINT bcm_evnt_otbx_l_uk1 UNIQUE (bctx_id, evnt_seq),
    CONSTRAINT bcm_evnt_otbx_l_ck1 CHECK (evnt_seq >= 1),
    CONSTRAINT bcm_evnt_otbx_l_ck2 CHECK ((ack_dttm IS NULL) = (ack_rqst_id IS NULL))
);
CREATE INDEX bcm_evnt_otbx_l_ix1 ON bcm_evnt_otbx_l (bctx_id, evnt_seq) WHERE pbls_dttm IS NULL;
CREATE INDEX bcm_evnt_otbx_l_ix2 ON bcm_evnt_otbx_l (pbls_dttm) WHERE pbls_dttm IS NOT NULL AND ack_dttm IS NULL;
GRANT SELECT, INSERT ON bcm_evnt_otbx_l TO bcm_executor;
GRANT SELECT, INSERT, UPDATE (pbls_dttm) ON bcm_evnt_otbx_l TO bcm_relay;
GRANT SELECT, UPDATE (ack_dttm, ack_rqst_id) ON bcm_evnt_otbx_l TO bcm_api;

-- 발행 작업 lease(events.md 5.2절). 행은 하나뿐이고 DDL이 넣는다.
CREATE TABLE bcm_evnt_pbls_m (
    pbls_no         SMALLINT    NOT NULL,
    lease_tkn       VARCHAR(64),
    lease_expr_dttm TIMESTAMPTZ,
    CONSTRAINT bcm_evnt_pbls_m_pk PRIMARY KEY (pbls_no),
    CONSTRAINT bcm_evnt_pbls_m_ck1 CHECK (pbls_no = 1),
    CONSTRAINT bcm_evnt_pbls_m_ck2 CHECK ((lease_tkn IS NULL) = (lease_expr_dttm IS NULL))
);
INSERT INTO bcm_evnt_pbls_m (pbls_no, lease_tkn, lease_expr_dttm) VALUES (1, NULL, NULL);
GRANT SELECT, UPDATE (lease_tkn, lease_expr_dttm) ON bcm_evnt_pbls_m TO bcm_relay;
