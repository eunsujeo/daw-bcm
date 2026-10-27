# 기록 — Dfns 회신: Offline Signer(cold wallet) 배치 형태 (2026-10-02)

> Dfns 담당자의 Slack 답(2026-10-02)을 사용자가 전달했다. 회신은 아래 세 줄이 전부다. Slack 원문은 저장소에 두지 않는다.
> 근거: DFNS-ANS-26(2026-10-02 등록, 사용자 승인). Offline Signer 그림(dfns-offline-signer.html)의 배치 형태 칸과 요약 표에 반영했다(2026-10-02).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다(등록안은 구현 세션에 제안 중). 등록 전에는 이 기록을 그림·설계의 확정 근거로 쓰지 않는다."

## 회신 내용

| # | 회신 내용 |
|---|---|
| O1 | cold wallet은 Mac M5 + Yubico USB(FIPS 140-3)로 배치할 수 있다. |
| O2 | cold wallet은 Linux + Thales(FIPS 140-3)로 배치할 수 있다. |
| O3 | 두 형태는 하드웨어 비용과 하드닝(hardening)이 다르다. |

## 소개서와의 관계

- Offline Signer 소개서(V2.1)는 배치 형태를 데스크톱(Mac + YubiHSM)과 랙(AMD SEV-SNP HSM Controller + 고객 HSM, 연동 범위 Thales Luna·Securosys Primus)으로 적는다(소개서 p.02·p.05·p.06).
- 회신의 두 형태와 소개서의 두 형태가 같은 것인지는 회신에 없다. 이름과 구성 표현이 다르다.
  - 회신: "Mac M5 + Yubico USB", "Linux + Thales"
  - 소개서: "Apple Silicon MacBook + YubiHSM 2", "AMD SEV-SNP HSM Controller + 고객 HSM"
- FIPS 140-3, 두 형태의 비용·하드닝 차이는 소개서에 없다. 소개서의 비용은 데스크톱 4개 장소 fleet $25k 미만뿐이다(소개서 p.06).
- 하드닝이 구체적으로 무엇이 다른지는 회신에 없다.
- 회신의 두 형태가 소개서의 데스크톱·랙과 같은지, 하드닝이 무엇이 다른지는 지금 묻지 않는다(2026-10-02 사용자 결정).
