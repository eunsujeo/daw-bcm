# 구성도 생성 도구

`docs/vendor/diagrams/`의 구성도 HTML과 Confluence 산출물을 만드는 스크립트다.

## 어느 HTML이 무엇에서 나오는가

| HTML | 원본 | 고치는 곳 |
|---|---|---|
| `dfns-onprem-infra(.en).html` | HTML 자체 | HTML을 직접 고친다 |
| `dfns-onprem-infra-baseline.html` | HTML 자체 | HTML을 직접 고친다 |
| `dfns-onprem-infra-idc.html`, `dfns-onprem-infra-idc-hsm.html` | HTML 자체 | HTML을 직접 고친다. 두 판에 함께 해당하는 내용은 둘 다 고친다 |
| `fireblocks-byoc.html` | HTML 자체 | HTML을 직접 고친다 |
| `dfns-onprem-deploy(.en).html` | HTML 자체 | HTML을 직접 고친다 |
| `dfns-onprem-signing(.en).html`, `dfns-onprem-signing-idc(.en).html` | `gen_signing.py` | 생성기만 고친다. HTML을 손으로 고치지 않는다 |
| `dfns-offline-signer(.en).html` | `gen_offline.py` | 생성기만 고친다. HTML을 손으로 고치지 않는다 |
| `confluence/*.png`, `confluence/tables.*` | `confluence_export.py` | 위 HTML을 고친 뒤 다시 만든다 |

- `gen_signing.py`는 인프라 HTML의 `<script>`(테마·툴팁)를 가져다 쓰고, `gen_offline.py`는 서명 상세 HTML의 `<script>`를 가져다 쓴다.
- 아이콘은 `icons.json`에서 읽는다. 출처는 AWS Architecture Icons(https://aws.amazon.com/architecture/icons/)이고, 추출한 자산 이름과 판은 `icons.json`의 `_source`에 적었다. 사용 조건은 그 페이지의 안내를 따른다.
- 보안 표시(위·아래 띠)는 `add_sec_mark.py`가 넣는다.
- 위쪽 탐색 바는 업체 줄(Dfns·Fireblocks)마다 묶음을 둔다(Dfns는 은행 IDC·AWS·공통, Fireblocks는 BYOC). `add_nav.py`가 넣고, 업체·묶음·이름은 그 파일의 `VENDORS`에서 고친다. `gen_signing.py`·`gen_offline.py`는 만든 파일에 바로 넣고, 손으로 고치는 HTML은 `python3 docs/vendor/diagrams/tools/add_nav.py`로 전부 다시 넣는다. 새 그림을 더하면 `VENDORS`에 먼저 넣는다(없으면 멈춘다).

## 실행 순서

저장소 루트에서:

```sh
python3 docs/vendor/diagrams/tools/gen_signing.py
python3 docs/vendor/diagrams/tools/gen_offline.py
python3 docs/vendor/diagrams/tools/confluence_export.py
git diff --stat docs/vendor/diagrams
```

- 인프라 HTML을 고쳤으면 서명 상세와 Offline Signer도 다시 만든다(스크립트를 가져다 쓰므로).
- 고치지 않은 그림은 다시 만들어도 바뀌지 않아야 한다. `git diff`에 뜻하지 않은 변경이 있으면 커밋하지 않는다.
- `confluence_export.py`는 이번 실행 전용 임시 폴더에 캡처하고, Chrome이 실패하거나(종료 코드·120초 시간 제한) 캡처가 비어 있으면 바로 멈춘다. 모두 성공했을 때만 `confluence/`의 PNG와 표를 바꾼다.
- 게시(임시 폴더에서 `confluence/`로 옮기기)는 파일마다 따로 옮긴다. 옮기는 도중 실패하면 일부 파일만 새 판일 수 있으므로, 원인을 고친 뒤 `confluence_export.py`를 처음부터 다시 실행한다.
- 그림 아래 표가 하나면 머리말(설명 줄 전부), 표, 표 아래 설명 줄 순으로 옮긴다. 표가 여러 개면 머리말은 첫 `h2` 앞 설명 줄만 쓰고, 표마다 그 `h2` 제목을 소제목으로 달아 표와 뒤따르는 설명 줄을 옮긴다. 이때 표마다 속성 없는 `<h2>제목</h2>` 바로 뒤에 속성 없는 `<table>`로 쓴다. 원본의 표 수와 옮긴 표 수가 다르면 스크립트가 멈춘다.

## 검증한 환경 (2026-10-06)

문서 도구라 버전 카탈로그(`gradle/libs.versions.toml`) 밖에 둔다. 아래 환경에서 지금 커밋된 HTML·PNG·표를 그대로 다시 만드는 것을 확인했다.

| 도구 | 버전 | 비고 |
|---|---|---|
| macOS | 15.7.9 | |
| Python | 3.9.6 | macOS 기본(`/usr/bin/python3`) |
| Pillow | 11.3.0 | PyPI 최신 안정판은 12.3.0이지만 Python 3.10 이상이 필요하다. Python 3.9에서 쓸 수 있는 최신은 11.3.0이다 |
| Google Chrome | 146.0.7680.165 | |

다른 버전에서는 PNG 픽셀이 달라질 수 있다. 그림을 고치지 않았는데 PNG가 바뀌면 환경 차이를 먼저 의심한다.

## 덮어쓰는 파일

`DIAGRAMS_DIR`(기본: 이 폴더의 상위 폴더 `docs/vendor/diagrams`) 안의 아래 파일만 쓴다. 다른 폴더를 주면 그 폴더의 같은 이름 파일을 덮어쓰므로, 저장소 밖에서 시험할 때는 사본 폴더를 준다.

| 스크립트 | 읽는 파일 | 덮어쓰는 파일 |
|---|---|---|
| `gen_signing.py` | `dfns-onprem-infra(.en).html`, `icons.json` | `dfns-onprem-signing(.en).html`, `dfns-onprem-signing-idc(.en).html` |
| `gen_offline.py` | `dfns-onprem-signing(.en).html` | `dfns-offline-signer(.en).html` |
| `confluence_export.py` | 구성도 HTML 8개 | `confluence/*.png` 11개, `confluence/tables.html`, `confluence/tables.md` |
| `add_sec_mark.py` | 인자로 준 HTML | 인자로 준 HTML(보안 표시가 없을 때만). 생성기가 부르므로 따로 실행할 일은 없다 |

## 필요한 것

- Python 3, Pillow
- Google Chrome(헤드리스 캡처). 기본 경로가 아니면 `CHROME` 환경 변수로 준다.
- 글꼴 `/System/Library/Fonts/AppleSDGothicNeo.ttc`(macOS, PNG 보안 띠)
- 출력 위치를 바꾸려면 `DIAGRAMS_DIR` 환경 변수를 준다(기본은 이 폴더의 상위 폴더).
