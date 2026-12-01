# API 읽기용 화면 생성기

`docs/api/index.html`(API 읽기용 화면)을 `docs/api/openapi.yaml`로 만든다. 옛 프로젝트의 생성기를 그대로 가져왔다(2026-10-27).

| 파일 | 역할 |
|---|---|
| `docs/api/openapi.yaml` | 정본 — 여기만 고친다 |
| `docs/api/index.html` | 생성본 — 손으로 고치지 않는다 |
| `render_api_html.py` | 생성기 |
| `frame.html` | 화면 틀(테마·글꼴·CSS·용어 툴팁) |
| `docs/api/feature-status.yaml` | 기능 상태 — 완료 준비됨·완료인 기능만 싣는다 |
| `docs/api/sequences.yaml` | API 흐름(DAW-CORE용 시퀀스 그림) — 정본(참여자 다섯: DAW-CORE·Kafka·BCM·벤더·체인, 글은 명세의 말). 흐름 단계는 `tags` 아래에 태그 이름으로 더한다 |
| `docs/api/flows.html` | API 흐름 페이지 — 생성본. 그림 속 API 이름은 `index.html`의 그 엔드포인트로 잇고, `index.html` 태그 머리에는 흐름 링크 한 줄만 둔다 |
| `docs/api/api.md` | API 문서의 마크다운판 — 생성본. `index.html`과 같은 명세·순서, 화면용 꾸밈 없이 전체 계약 |
| `docs/api/llms.txt` | LLM용 안내(llms.txt 관례) — 생성본. 요약·연동 순서·문서 설명은 openapi `info.x-llms`, API·이벤트 목록은 명세에서 |
| `docs/api/llms-full.txt` | llms.txt + api.md 전문 — 생성본. 다른 파일 없이 LLM에 붙여 넣기용 |
| `share.html` → `docs/share/index.html` | 공유 첫 화면 틀 → 생성본. 복사·내려받기가 file://에서도 되게 llms-full.txt 전문을 숨은 칸에 넣는다 |

필요: Python 3과 PyYAML(`python3 -m pip install pyyaml`).

```sh
python3 docs/api/tools/render_api_html.py --show=account,deposit,ledger,transfer,event   # 그 기능만(상태와 상관없이) — 지금 생성본
python3 docs/api/tools/render_api_html.py --all            # 모든 기능
python3 docs/api/tools/render_api_html.py         # 완료 준비됨·완료인 기능만
```

- 명세를 고치면 다시 만들어 함께 커밋한다. 같은 입력이면 같은 바이트가 나온다.
- 브라우저에서 파일로 바로 열린다(라이트 기본, 목차에서 테마를 바꿀 수 있다).
