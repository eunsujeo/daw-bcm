-- common 기능의 표. 설계: docs/design/sequences/account.md 5.8·5.10절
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

-- public asset 목록(5.8절). 자릿수·토큰 주소는 저장소 카탈로그 파일에 있다.
CREATE TABLE bcm_pblc_ast_m (
    ntwk_cd   VARCHAR(64) NOT NULL,
    tkn_smbl  VARCHAR(32) NOT NULL,
    open_dttm TIMESTAMPTZ NOT NULL,
    CONSTRAINT bcm_pblc_ast_m_pk PRIMARY KEY (ntwk_cd, tkn_smbl)
);
GRANT SELECT, INSERT ON bcm_pblc_ast_m TO bcm_scheduler;
GRANT SELECT ON bcm_pblc_ast_m TO bcm_api, bcm_relay;
