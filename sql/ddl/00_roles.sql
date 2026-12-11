-- 앱마다 권한 묶음(로그인 없음). DBA가 앱 접속 계정을 만들고 이 역할을 준다(GRANT bcm_api TO <접속 계정>).
-- 표 권한은 표를 가진 기능의 파일에서 그 표 바로 아래에 준다(docs/design/sequences/account.md 5절 "권한"·"쓰기·읽기").
-- bcm-webhook은 아직 쓰는 표가 없어 역할이 없다.
-- DB·스키마 수준의 PUBLIC 기본 권한 회수(CONNECT·TEMP·public 스키마 USAGE)는 DBA가 한다. 표 권한은 PUBLIC에 주지 않는다.
CREATE ROLE bcm_api NOLOGIN;
CREATE ROLE bcm_scheduler NOLOGIN;
CREATE ROLE bcm_relay NOLOGIN;
CREATE ROLE bcm_executor NOLOGIN;
