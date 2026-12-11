-- 앱마다 권한 묶음(로그인 없음). DBA가 앱 접속 계정을 만들고 이 역할을 준다(GRANT bcm_api TO <접속 계정>).
-- 표 권한은 표를 가진 기능의 파일에서 그 표 바로 아래에 준다(docs/design/sequences/account.md 5절 "권한"·"쓰기·읽기").
-- bcm-webhook은 F1 표를 쓰지 않아 아직 역할이 없다.
CREATE ROLE bcm_api NOLOGIN;
CREATE ROLE bcm_scheduler NOLOGIN;
CREATE ROLE bcm_relay NOLOGIN;
CREATE ROLE bcm_executor NOLOGIN;
