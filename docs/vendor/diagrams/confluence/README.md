# Confluence용 구성도

`docs/vendor/diagrams/`의 HTML 구성도를 Confluence에 올리기 위한 파일이다. Confluence는 HTML을 그대로 보여 주지 못해, 그림(PNG)과 표로 나눴다. 마우스를 올리면 역할이 뜨는 기능은 빠지고, 역할은 표로 대신한다.

| 파일 | 내용 |
|---|---|
| `dfns-onprem-infra.png` · `dfns-onprem-infra.en.png` | 인프라 구성도(한글·영문), 라이트 색, 2배 해상도, 범례 포함 |
| `dfns-onprem-signing.png` · `dfns-onprem-signing.en.png` | 서명 영역 상세(한글·영문) — MPC·HSM 경로, validation gate, Offline Signer |
| `dfns-offline-signer.png` · `dfns-offline-signer.en.png` | Offline Signer 서명 흐름(한글·영문) — 소개서 p.04의 9단계와 요약 표 |
| `dfns-onprem-deploy.png` · `dfns-onprem-deploy.en.png` | 배포 절차도(한글·영문) — 첫 배포 11단계와 업그레이드 구역 |
| `dfns-onprem-infra.vendor.en.png` · `dfns-onprem-signing.vendor.en.png` · `dfns-onprem-deploy.vendor.en.png` | 벤더에게 보내는 영문판 — 그림에 보이는 내부 근거 ID를 뺐다([send/dfns-diagram-review-2026-09-30.md](../../questions/send/dfns-diagram-review-2026-09-30.md), 재검수 [send/dfns-diagram-rereview-2026-10-01.md](../../questions/send/dfns-diagram-rereview-2026-10-01.md)) |
| `tables.html` | 붙여 넣을 표(구성 요소 역할·단계별 설명, 근거 ID 목록). 브라우저로 열어 표를 복사해 PNG 아래에 붙인다 |
| `tables.md` | 같은 표의 마크다운본 |

- 벤더용 PNG(`*.vendor.en.png`)는 지금 원본에서 다시 만든 판이다. 이전에 구성도 검토 요청 때 Dfns에 보낸 사본([../../questions/README.md](../../questions/README.md) "구성도 검토 요청" 기록)에는 DQ-34가 "Open"(물어서 답을 기다림)으로 표시돼 있었다 — 당시 잘못된 표시다. DQ-34는 묻지 않았다(onprem.md DQ-34 기록 정정).
- 원본은 같은 폴더 위의 HTML이다. 원본을 고치면 이 파일들도 다시 만든다.
- 벤더 자료(NDA)를 바탕으로 한 그림이다. 올릴 Confluence 공간의 접근 권한이 NDA 범위에 맞는지 먼저 확인한다.
