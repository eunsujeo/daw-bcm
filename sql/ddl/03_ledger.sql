-- ledger 기능의 표. 설계: docs/design/sequences/ledger.md 4절
-- 시각 칼럼은 TIMESTAMPTZ, 앱 연결의 세션 시간대는 UTC. 행을 지우지 않는다(FK는 모두 ON DELETE RESTRICT).
-- 금액은 실제 값 NUMERIC(정밀도·자릿수 지정 없음). 사유 코드는 CHECK 없이 앱이 검사한다.

-- 주소별 잔고(4.1절). 행은 그 주소·자산의 첫 내역 줄과 같은 트랜잭션에 생긴다.
CREATE TABLE bcm_addr_bal_m (
    ntwk_cd   VARCHAR(64)  NOT NULL,
    wllt_addr VARCHAR(128) NOT NULL,
    tkn_smbl  VARCHAR(32)  NOT NULL,
    bal_amt   NUMERIC      NOT NULL,
    CONSTRAINT bcm_addr_bal_m_pk PRIMARY KEY (ntwk_cd, wllt_addr, tkn_smbl),
    CONSTRAINT bcm_addr_bal_m_fk1 FOREIGN KEY (ntwk_cd, wllt_addr)
        REFERENCES bcm_acnt_addr_m (ntwk_cd, wllt_addr) ON DELETE RESTRICT
);
GRANT SELECT, INSERT, UPDATE (bal_amt) ON bcm_addr_bal_m TO bcm_executor, bcm_relay;
GRANT SELECT ON bcm_addr_bal_m TO bcm_api;

-- 원장 내역(4.2절). 쌓기만 한다. FK 칼럼 인덱스는 두지 않는다(4.3절 결정 8).
CREATE TABLE bcm_addr_bal_l (
    bctx_id       VARCHAR(64)  NOT NULL,
    leg_no        INTEGER      NOT NULL,
    rsn_cd        VARCHAR(64)  NOT NULL,
    ntwk_cd       VARCHAR(64)  NOT NULL,
    wllt_addr     VARCHAR(128) NOT NULL,
    tkn_smbl      VARCHAR(32)  NOT NULL,
    dlt_amt       NUMERIC      NOT NULL,
    frst_reg_dttm TIMESTAMPTZ  NOT NULL,
    CONSTRAINT bcm_addr_bal_l_pk PRIMARY KEY (bctx_id, leg_no, rsn_cd),
    CONSTRAINT bcm_addr_bal_l_fk1 FOREIGN KEY (ntwk_cd, wllt_addr, tkn_smbl)
        REFERENCES bcm_addr_bal_m (ntwk_cd, wllt_addr, tkn_smbl) ON DELETE RESTRICT
);
GRANT INSERT ON bcm_addr_bal_l TO bcm_executor, bcm_relay;
