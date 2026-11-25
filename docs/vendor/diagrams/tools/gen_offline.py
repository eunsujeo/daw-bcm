# -*- coding: utf-8 -*-
# Offline Signer 흐름 그림과 요약 표 (한글·영문). 스크립트(테마·툴팁)는 서명 상세 그림에서 가져온다.
import html, os, importlib.util
SP = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get('DIAGRAMS_DIR', os.path.dirname(SP))

def esc(t):
    return html.escape(t, quote=False)

def build(lang):
    ko = lang == 'ko'
    T = lambda k, e: k if ko else e
    # 단계: (번호, 열, 행, 제목, 설명)
    steps = [
        (1, 1, 0, T('서명 batch 시작', 'Initiate signing batch'), T('운영자가 서명할 요청들을 한 묶음(batch)으로 만들어 시작한다.', 'The operator groups signing requests into one batch and starts it.')),
        (2, 0, 0, T('정책 평가', 'Policy evaluation'), T('Dfns가 각 요청을 고객이 설정한 정책으로 평가한다.', 'Dfns evaluates each request against the customer policy.')),
        (3, 0, 1, T('governance 서명', 'Governance signature'), T('승인된 요청을 governance 서명과 함께 묶는다.', 'Approved requests are packaged with a governance signature.')),
        (4, 1, 1, T('승인된 payload 내려받기', 'Download approved payload'), T('운영자가 승인된 payload를 내려받아 SD 카드(소개서)에 담는다.', 'The operator downloads the approved payload onto an SD card (factsheet).')),
        (5, 1, 2, T('SD 카드로 에어갭 건너기', 'Carry SD across airgap'), T('운영자가 SD 카드(소개서)를 에어갭 너머 서명 장치로 옮긴다.', 'The operator carries the SD card (factsheet) across the airgap to the signing unit.')),
        (6, 2, 2, T('governance 서명 확인', 'Verify governance'), T('서명 장치가 batch의 governance 서명을 확인한다.', 'The signing unit verifies the governance signature on the batch.')),
        (7, 2, 3, T('운영자 활성화 · HSM 서명', 'Operator activates · HSM signs'), T('운영자가 batch를 활성화하고, HSM이 거래를 서명한다.', 'The operator activates the batch; the HSM signs the transactions.')),
        (8, 2, 4, T('응답에 장치 서명(attest)', 'Attest response (device signature)'), T('HSM identity 키로 서명한 응답이 SD 카드(소개서)로 운영자에게 돌아온다.', 'The response, signed by the HSM identity key, returns on the SD card (factsheet).')),
        (9, 0, 4, T('올리기 · 검증 · 브로드캐스트', 'Upload · verify · broadcast'), T('운영자가 올린 응답을 플랫폼이 검증하고 서명된 거래를 브로드캐스트한다.', 'The platform verifies the uploaded response and broadcasts the signed transaction.')),
    ]
    # 데모(DFNS-FLOW-04)에서 더한 줄: API 이름·묶음 파일·권한·checksum
    extra = {
        3: [T('Dfns가 발급한 서명 — HSM 서명 소개서: Dfns가 전송용으로 서명한 batch', 'Issued by Dfns; HSM signing overview: batch signed by Dfns for transport')],
        2: [T('데모: signer에 닿기 전에 정책·컴플라이언스 검사를 거친다', 'Demo: policy and compliance checks pass before any signer')],
        4: [T('POST /key-stores/{storeId}/onchain-sign/input · user action 서명', 'POST /key-stores/{storeId}/onchain-sign/input · user action'),
            T('권한 KeyStores:Instructions:Keys:Sign', 'Permission KeyStores:Instructions:Keys:Sign'),
            T('zip: input/input.json, input-annex/keys.jsonl', 'zip: input/input.json, input-annex/keys.jsonl')],
        5: [T('사람이 손으로 옮긴다 · 오프라인 쪽에는 API 호출이 닿지 않음', 'Carried by hand · no API call reaches the offline side')],
        6: [T('데모: 운영자 Touch ID + YubiKey 인증 → 묶음 manifest 확인·미리보기', 'Demo: operator Touch ID + YubiKey, then manifest verified, package previewed'),
            T('manifest 확인이 governance 서명 확인과 같은 검사인지는 자료에 없음', 'Whether the manifest check is the governance check is not in the materials')],
        8: [T('소개서 기준 · 데모 출력에 장치 서명이 붙는지는 데모에 없음', 'Per the factsheet · the demo does not say its output carries a device signature')],
        7: [T('데모: Touch ID 한 번 더 → HSM 서명', 'Demo: Touch ID once more, then the HSM signs'),
            T('데모 출력 keystore-output (outputs 각 항목 type: onchain-sign-v1)', 'Demo output keystore-output (each outputs entry has type onchain-sign-v1)')],
        'up': [T('POST /key-stores/{storeId}/onchain-sign/output · user action 서명', 'POST /key-stores/{storeId}/onchain-sign/output · user action'),
               T('multipart: data(fileChecksum 64자 hex·outputJson) + file(출력 묶음)', 'multipart: data (fileChecksum, 64 hex; outputJson) + file (output package)')],
    }
    colx = [40, 560, 1100]
    colw = 460
    rowy = lambda r: 150 + r * 112
    bh = 96
    o = []
    A = o.append
    A(f'<svg viewBox="0 0 1600 800" role="img" aria-label="{T("Offline Signer 서명 흐름", "Offline Signer signing flow")}">')
    A('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--arrow)"/></marker></defs>')
    heads = [T('Dfns 플랫폼', 'Dfns platform'), T('고객 · 온라인 (운영자)', 'Customer · online (operator)'), T('고객 장소 · 에어갭 (오프라인 서명 장치)', 'Customer site · airgapped (offline signing unit)')]
    cls = ['box-l3', 'box-ours', 'box-sign']
    for i in range(3):
        A(f'<rect class="{cls[i]}" x="{colx[i]-20}" y="70" width="{colw+40}" height="710" rx="10"/><text class="t-title" x="{colx[i]}" y="104">{esc(heads[i])}</text>')
    A(f'<line class="gap" x1="1060" y1="60" x2="1060" y2="790"/><text class="t-gap" x="1060" y="56" text-anchor="middle">{T("에어갭 — 소개서: SD 카드만 · 데모 표기: transport medium", "AIRGAP — factsheet: SD card only · demo: transport medium")}</text>')
    A(f'<g class="hov"><title>{T("데모에서 송금은 같은 호출로 시작한다. 다른 지갑과 같다(DFNS-FLOW-04).", "In the demo a transfer starts with the same call as any wallet (DFNS-FLOW-04).")}</title><text class="t-api" x="{colx[0]}" y="132">{T("데모 진입점: 송금마다 POST /wallets/{walletId}/transfers (다른 지갑과 같음)", "Demo entry point: each transfer, POST /wallets/{walletId}/transfers (as any wallet)")}</text></g>')
    pos = {}
    # 한글 툴팁에서 부연 줄마다 꼬리표와 근거를 붙인다(칸 안 글자는 extra 그대로)
    TL = {
        'Dfns가 발급한 서명 — HSM 서명 소개서: Dfns가 전송용으로 서명한 batch': '소개서: Dfns가 발급한 서명, 곧 Dfns가 전송용으로 서명한 batch (HSM 서명 소개서 p.09)',
        '데모: signer에 닿기 전에 정책·컴플라이언스 검사를 거친다': '데모: signer에 닿기 전에 정책·컴플라이언스 검사를 거친다 (DFNS-FLOW-04)',
        'POST /key-stores/{storeId}/onchain-sign/input · user action 서명': '데모 API: POST /key-stores/{storeId}/onchain-sign/input · user action 서명 (DFNS-FLOW-04)',
        '권한 KeyStores:Instructions:Keys:Sign': '권한: KeyStores:Instructions:Keys:Sign (DFNS-FLOW-04)',
        'zip: input/input.json, input-annex/keys.jsonl': 'zip: input/input.json, input-annex/keys.jsonl (DFNS-FLOW-04)',
        '사람이 손으로 옮긴다 · 오프라인 쪽에는 API 호출이 닿지 않음': '데모: 사람이 손으로 옮긴다 · 오프라인 쪽에는 API 호출이 닿지 않음 (DFNS-FLOW-04)',
        '데모: 운영자 Touch ID + YubiKey 인증 → 묶음 manifest 확인·미리보기': '데모: 운영자 Touch ID + YubiKey 인증 → 묶음 manifest 확인·미리보기 (DFNS-FLOW-04)',
        'manifest 확인이 governance 서명 확인과 같은 검사인지는 자료에 없음': '자료에 없음: manifest 확인이 governance 서명 확인과 같은 검사인지 (DFNS-FLOW-04)',
        '소개서 기준 · 데모 출력에 장치 서명이 붙는지는 데모에 없음': '소개서 기준: 데모 출력에 장치 서명이 붙는지는 데모에 없음 (DFNS-FLOW-04)',
        '데모: Touch ID 한 번 더 → HSM 서명': '데모: Touch ID 한 번 더 → HSM 서명 (DFNS-FLOW-04)',
        '데모 출력 keystore-output (outputs 각 항목 type: onchain-sign-v1)': '데모 출력: keystore-output (outputs 각 항목 type: onchain-sign-v1) (DFNS-FLOW-04)',
        'POST /key-stores/{storeId}/onchain-sign/output · user action 서명': '데모 API: POST /key-stores/{storeId}/onchain-sign/output · user action 서명 (DFNS-FLOW-04)',
        'multipart: data(fileChecksum 64자 hex·outputJson) + file(출력 묶음)': 'multipart: data(fileChecksum 64자 hex·outputJson) + file(출력 묶음) (DFNS-FLOW-04)',
    }
    for n, c, r, t, d in steps:
        x, y = colx[c], rowy(r)
        pos[n] = (x, y)
        ex = extra.get(n, [])
        src = 'DFNS-OFFLINE-01, DFNS-OFFLINE-05' if n == 8 else 'DFNS-OFFLINE-01, DFNS-OFFLINE-03' if n == 7 else 'DFNS-OFFLINE-01'
        tip_ex = (T('\n' + '\n'.join(TL.get(l, l) for l in ex), ' ' + ' · '.join(ex) + (' (HSM signing overview p.09)' if n == 3 else ' (DFNS-FLOW-04)'))) if ex else ''
        A(f'<g class="hov"><title>{esc(f"{n}. {t}")} — {esc(d)} ({src}){esc(tip_ex)}</title><rect class="item" x="{x}" y="{y}" width="{colw}" height="{bh}" rx="6"/>'
          f'<g class="badge"><circle cx="{x+24}" cy="{y+28}" r="11"/><text x="{x+24}" y="{y+32}">{n}</text></g>'
          f'<text class="t-md" x="{x+46}" y="{y+24}">{esc(t)}</text><text class="t-sm" x="{x+46}" y="{y+42}">{esc(d)}</text>'
          + ''.join(f'<text class="t-api" x="{x+46}" y="{y+58+i*16}">{esc(l)}</text>' for i, l in enumerate(ex)) + '</g>')
    # 운영자가 응답을 받아 올리는 칸(9단계의 앞부분)
    mx, my = colx[1], rowy(4)
    ux = extra['up']
    A(f'<g class="hov"><title>{T("응답 받아 올리기", "Receive and upload the response")} — {T("운영자가 매체로 돌아온 응답을 온라인에서 플랫폼에 올린다(소개서는 SD 카드)", "The operator uploads the response brought back on the medium to the platform online (SD card in the factsheet)")} (DFNS-OFFLINE-01){esc(T(chr(10) + chr(10).join(TL.get(l, l) for l in ux), " " + " · ".join(ux) + " (DFNS-FLOW-04)"))}</title><rect class="item" x="{mx}" y="{my}" width="{colw}" height="{bh}" rx="6"/>'
      f'<text class="t-md" x="{mx+46}" y="{my+24}">{T("응답 받아 올리기", "Receive and upload the response")}</text><text class="t-sm" x="{mx+46}" y="{my+42}">{T("매체로 돌아온 응답을 API로 플랫폼에 올린다", "Uploads the response brought back on the medium to the platform via API")}</text>'
      + ''.join(f'<text class="t-api" x="{mx+46}" y="{my+58+i*16}">{esc(l)}</text>' for i, l in enumerate(ux)) + '</g>')
    def right(n): x, y = pos[n]; return (x + colw, y + bh / 2)
    def left(n): x, y = pos[n]; return (x, y + bh / 2)
    def bottom(n): x, y = pos[n]; return (x + colw / 2, y + bh)
    def top(n): x, y = pos[n]; return (x + colw / 2, y)
    def arr(a, b, cls='arr'):
        A(f'<path class="{cls}" d="M{a[0]},{a[1]} L{b[0]},{b[1]}"/>')
    arr(left(1), (right(2)[0] + 2, right(2)[1]))
    arr(bottom(2), (top(3)[0], top(3)[1] - 2))
    arr(right(3), (left(4)[0] - 2, left(4)[1]))
    arr(bottom(4), (top(5)[0], top(5)[1] - 2))
    arr(right(5), (left(6)[0] - 2, left(6)[1]), 'arr sd')
    arr(bottom(6), (top(7)[0], top(7)[1] - 2))
    arr(bottom(7), (top(8)[0], top(8)[1] - 2))
    arr(left(8), (mx + colw + 2, my + bh / 2), 'arr sd')
    arr((mx, my + bh / 2), (right(9)[0] + 2, right(9)[1]))
    A(f'<g class="hov"><title>{T("데모 흐름에서 signer에 닿기 전에 정책·컴플라이언스 검사를 거친다(DFNS-FLOW-04). 오프라인 모델(C·E)에는 HTTP validation gate가 없다(DFNS-HSM-08).", "In the demo flow, policy and compliance checks pass before any signer is reached (DFNS-FLOW-04). The offline models (C, E) have no HTTP validation gate (DFNS-HSM-08).")}</title><text class="t-sm" x="{colx[1]}" y="740">{T("데모: signer에 닿기 전에 정책·컴플라이언스 검사를 거친다", "Demo: policy and compliance checks pass before any signer is reached")}</text><text class="t-sm" x="{colx[1]}" y="758">{T("HSM 서명 소개서: 오프라인 모델(C·E)에는 HTTP validation gate가 없다", "HSM signing overview: the offline models (C, E) have no HTTP validation gate")}</text></g>')
    A(f'<text class="t-sm" x="{colx[1]}" y="722">{T("소개서: batch 하나가 에어갭을 두 번 건넌다 — 나갈 때는 승인된 요청, 들어올 때는 증명된 응답", "Factsheet: each batch crosses twice — out as an approved request, back as an attested response")}</text>')
    A('</svg>')
    svg = '\n'.join(o)

    # ── 배치 형태 비교 ──
    def box(x, y, w, h, title, lines, tip, cls='item'):
        t = ''.join(f'<text class="t-sm" x="{x+16}" y="{y+46+i*18}">{esc(l)}</text>' for i, l in enumerate(lines))
        return f'<g class="hov"><title>{esc(tip)}</title><rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/><text class="t-md" x="{x+16}" y="{y+24}">{esc(title)}</text>{t}</g>'
    p2 = []
    P = p2.append
    P(f'<svg viewBox="0 0 1600 300" role="img" aria-label="{T("배치 형태", "Deployment models")}">')
    P(f'<text class="t-title" x="20" y="32">{T("배치 형태 — 두 형태 모두 서명 지시와 응답은 SD 카드로만", "Deployment models — both exchange instructions and responses by SD card only")}</text>')
    P(box(20, 50, 760, 130, T('데스크톱 (소개서)', 'Desktop (factsheet)'),
          [T('Apple Silicon MacBook + YubiHSM 2 (clone 작업으로 묶음) · YubiKey · SD 카드', 'Apple Silicon MacBook + YubiHSM 2 (bound by clone) · YubiKeys · SD cards'),
           T('서명 세션 사이에는 금고나 보안실에 보관', 'Stored in a safe or secure room between signing sessions'),
           T('권장 fleet: 서로 독립된 4개 장소에 한 대씩', 'Recommended fleet: one unit at each of four independent sites'),
           T('하드웨어 조달 목표: 4개 장소 전체 $25k 미만(배송·물리 보안 공사 제외)', 'Hardware target: under $25k for the four sites (excl. shipping, physical security)')],
          T('데스크톱 — Mac + YubiHSM. 권장 4개 독립 장소 fleet, 조달 목표 $25k 미만(DFNS-OFFLINE-02).', 'Desktop — Mac + YubiHSM. Recommended four independent sites, procurement target under $25k (DFNS-OFFLINE-02).')))
    P(box(820, 50, 760, 130, T('랙 (소개서)', 'Rack (factsheet)'),
          [T('AMD SEV-SNP HSM Controller + 고객 HSM', 'AMD SEV-SNP HSM Controller + customer HSM'),
           T('고객 HSM 연동 범위: Thales Luna, Securosys Primus', 'Scoped customer HSMs: Thales Luna, Securosys Primus'),
           T('참조 구성: 두 보안 시설에 주·보조 한 대씩', 'Reference: a primary and a secondary unit across two secured facilities'),
           T('랙 공간·전원과 airgap 구성을 위한 최소한의 사설 네트워크가 필요', 'Needs rack space, power and a minimal private network for the airgapped setup')],
          T('랙 — 보안 데이터센터 랙. 서명 지시와 응답은 여전히 SD 카드로만 주고받는다(DFNS-OFFLINE-02).', 'Rack — secured data-center rack. Signing instructions and responses still move by SD card only (DFNS-OFFLINE-02).')))
    P(box(20, 200, 1560, 84, T('Dfns 회신 (2026-10-02)', 'Dfns answer (2026-10-02)'),
          [T('cold wallet은 Mac M5 + Yubico USB(FIPS 140-3) 또는 Linux + Thales(FIPS 140-3)로 배치할 수 있고, 두 형태는 하드웨어 비용과 하드닝이 다르다.', 'The cold wallet can be deployed as Mac M5 + Yubico USB (FIPS 140-3) or Linux + Thales (FIPS 140-3); the two differ in hardware cost and hardening.'),
           T('※ 위 소개서의 두 형태와 같은 것인지, 하드닝이 무엇이 다른지는 회신에 없다', '※ Whether these are the same as the two factsheet models, and how the hardening differs, is not in the answer')],
          T('Dfns 회신 — 두 형태와 FIPS 140-3, 비용·하드닝 차이(DFNS-ANS-26). 소개서 형태와 같은지는 회신에 없다.', 'Dfns answer — two forms, FIPS 140-3, cost and hardening differ (DFNS-ANS-26). Whether they match the factsheet models is not stated.'), cls='item'))
    P('</svg>')
    # ── 키 보호(데스크톱 예시)와 수명 주기 ──
    p3 = []
    Q = p3.append
    Q(f'<svg viewBox="0 0 1600 300" role="img" aria-label="{T("키 보호와 수명 주기", "Key protection and lifecycle")}">')
    Q('<defs><marker id="ah3" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--arrow)"/></marker></defs>')
    Q(f'<text class="t-title" x="20" y="32">{T("키 보호 두 층 (데스크톱 예시)", "Two layers of key protection (desktop model)")}</text>')
    kt = T('소개서의 상세 보안 예시는 데스크톱 모델이다. 서명 키는 평문으로 디스크에 쓰이지 않는다. 1층은 YubiHSM 안에만 있는 wrap key로 감싼 AES-256-CCM 암호문, 2층은 등록된 MacBook Secure Enclave의 P-256 키로 한 번 더 감싼 것(풀려면 Touch ID). 서명마다 Touch ID와 YubiKey 터치가 필요하다(DFNS-OFFLINE-03).',
           'The detailed security example is the desktop model. Signing keys are never written to disk in the clear: layer 1 is AES-256-CCM ciphertext under a wrap key inside the YubiHSM; layer 2 wraps it again under a P-256 key in the Secure Enclave of an enrolled MacBook (Touch ID to decrypt). Each signing needs Touch ID and a YubiKey tap (DFNS-OFFLINE-03).')
    Q(f'<g class="hov"><title>{esc(kt)}</title>'
      f'<rect class="layer" x="20" y="50" width="760" height="200" rx="10"/><text class="t-md" x="36" y="74">{T("2층 — Mac Secure Enclave의 P-256 키 (Touch ID로 풂, MacBook 한 대에 묶임)", "Layer 2 — P-256 key in the Mac Secure Enclave (Touch ID to decrypt, bound to one MacBook)")}</text>'
      f'<rect class="layer" x="50" y="90" width="700" height="110" rx="8"/><text class="t-md" x="66" y="114">{T("1층 — YubiHSM 안의 wrap key (AES-256-CCM, clone으로 fleet에 공유)", "Layer 1 — wrap key inside the YubiHSM (AES-256-CCM, shared across the fleet by clone)")}</text>'
      f'<rect class="item" x="80" y="130" width="640" height="50" rx="6"/><text class="t-md" x="96" y="160">{T("서명 키 — 평문으로 디스크에 쓰이지 않음", "Signing key — never written to disk in the clear")}</text>'
      f'<text class="t-sm" x="36" y="236">{T("매일 서명: Mac의 Touch ID + YubiKey 터치(두 하드웨어 요소), batch마다 짧은 의식 한 번", "Daily signing: Touch ID on the Mac + a YubiKey tap (two hardware factors), one short ceremony per batch")}</text></g>')
    Q(f'<text class="t-sm" x="20" y="280">{T("Dfns 회신(11-16): Mac·YubiHSM 논리적 2-of-2, 임시 HSM 객체는 사용 뒤 삭제 (DFNS-ANS-38)", "Dfns answer (11-16): logical two-of-two between Mac and YubiHSM; temporary HSM objects deleted after use (DFNS-ANS-38)")}</text>')
    Q(f'<text class="t-title" x="820" y="32">{T("ceremony 세 가지 — Dfns가 진행하고 고객이 참관", "Three ceremonies — facilitated by Dfns, witnessed by the customer")}</text>')
    lt = T('genesis·clone·recovery ceremony는 Dfns가 진행하고 고객이 참관한다. wrapping secret은 고객만 가지며 기본 구성에는 Dfns 쪽 복구 경로가 없다(DFNS-OFFLINE-04). Offline Signer는 배포 11단계로 설치하지 않고 genesis ceremony로 시작한다(DFNS-ANS-23).',
           'Dfns facilitates the genesis, clone and recovery ceremonies, and the customer witnesses them. Only the customer holds the wrapping secret; the default configuration has no Dfns-side recovery path (DFNS-OFFLINE-04). The Offline Signer is not set up through the 11 deployment steps; it starts with the genesis ceremony (DFNS-ANS-23).')
    for i, (t1, t2) in enumerate([(T('genesis ceremony', 'Genesis ceremony'), T('Offline Signer를 시작하는 ceremony', 'The ceremony that starts the Offline Signer')),
                                   (T('clone ceremony', 'Clone ceremony'), T('장비 복제 · 데스크톱 예시: 고장 장비 교체', 'Clone · desktop: replace failed unit')),
                                   (T('recovery ceremony', 'Recovery ceremony'), T('복구용 ceremony', 'Ceremony for recovery'))]):
        x = 820 + i * 260
        Q(f'<g class="hov"><title>{esc(lt)}</title><rect class="item" x="{x}" y="60" width="240" height="64" rx="6"/><text class="t-md" x="{x+14}" y="86">{esc(t1)}</text><text class="t-sm" x="{x+14}" y="106">{esc(t2)}</text></g>')
    Q(f'<g class="hov"><title>{esc(lt)}</title><rect class="item" x="820" y="146" width="760" height="56" rx="6"/><text class="t-md" x="836" y="170">{T("wrapping secret은 고객만 가진다", "Only the customer holds the wrapping secret")}</text><text class="t-sm" x="836" y="190">{T("기본 구성에는 Dfns 쪽 복구 경로가 없다", "The default configuration has no Dfns-side recovery path")}</text></g>')
    Q(f'<text class="t-sm" x="820" y="236">{T("배포 11단계로 설치하지 않고 genesis ceremony로 시작한다", "Not set up through the 11 deployment steps; starts with the genesis ceremony")}</text>')
    Q('</svg>')
    svg = svg + '\n' + '\n'.join(p2) + '\n' + '\n'.join(p3)
    rows = [
        (T('흐름', 'Flow'), T('Dfns가 각 요청을 고객 정책으로 평가하고, 승인된 payload를 governance 서명과 함께 묶는다. 운영자가 이를 에어갭 너머 오프라인 서명 장치로 옮기고, 장치의 증명된 응답을 가져와 올리면 플랫폼이 검증하고 서명된 거래를 브로드캐스트한다. 전달은 SD 카드뿐이며 batch 하나가 에어갭을 두 번 건넌다. 하드웨어와 키는 고객이 가진다(DFNS-OFFLINE-01).', 'Dfns evaluates each request against the customer policy and packages the approved payload with a governance signature. An operator carries it across the airgap to the offline signing unit and brings back the attested response; once uploaded, the platform verifies it and broadcasts the signed transaction. Transport is SD card only, and each batch crosses the airgap twice. The customer keeps the hardware and keys (DFNS-OFFLINE-01).')),
        (T('데모 API (8단계, 2026-11-20)', 'Demo API (step 8, 2026-11-20)'), T('서명은 흐름을 시작한 같은 송금 호출을 쓰고, 데모 흐름에서는 signer에 닿기 전에 정책·컴플라이언스 검사 등을 거쳐 어느 signer에서도 건너뛰지 않는다(데모의 governance 검증은 hybrid·on-premise용, 받을 온프렘 release에 모두 있는지는 미확인). GET /key-stores 데모 응답 예시의 items[].kind 값은 Mpc·Hsm(연결)·OfflineSigner(에어갭)이고, 지갑은 만들 때 key store 하나에 묶인다. 에어갭 key store: POST /key-stores/{storeId}/onchain-sign/input(헤더 Authorization: Bearer 토큰·X-DFNS-USERACTION, 권한 KeyStores:Instructions:Keys:Sign)이 대기 요청을 zip(input/input.json, input-annex/keys.jsonl)으로 내보내고, 사람이 에어갭을 건너 옮긴다. 시연에서는 운영자가 등록된 Mac의 Touch ID와 등록 YubiKey 터치로 인증하고, Offline Signer가 묶음을 읽어 manifest를 확인하고 묶음 미리보기를 보여 준 뒤 운영자가 Touch ID를 한 번 더 누르면 HSM이 거래를 서명하고 Offline Signer가 keystore-output을 매체에 쓴다. 데모는 이 출력에 장치 서명이 붙는지 말하지 않는다. 온라인에서 POST /key-stores/{storeId}/onchain-sign/output(헤더 X-DFNS-USERACTION, multipart: data 파트에 fileChecksum 64자 hex·outputJson, file 파트에 출력 묶음)으로 올린다. 매체는 데모에 transport medium으로만 적혀 있다(소개서는 SD 카드). manifest 확인이 소개서의 governance 서명 확인과 같은지는 자료에 없다(DFNS-FLOW-04).', 'Signing uses the same transfer call that started the flow; in the demo flow, policy, compliance and other checks pass before any signer is reached, and none is skipped for any signer (the demo governance check is for hybrid and on-premise; whether the on-prem release has all of them is unconfirmed). In the demo GET /key-stores response example, items[].kind values are Mpc, Hsm (connected) and OfflineSigner (air-gapped), and a wallet is tied to one key store when it is created. Air-gapped key store: POST /key-stores/{storeId}/onchain-sign/input (headers Authorization: Bearer token and X-DFNS-USERACTION, permission KeyStores:Instructions:Keys:Sign) exports pending requests as a zip (input/input.json, input-annex/keys.jsonl), carried across the air gap by hand. In the walkthrough the operator authenticates with Touch ID on the enrolled Mac and a touch on the registered YubiKey; the Offline Signer then reads the package, verifies its manifest and shows a package preview, and when the operator presses Touch ID once more the HSM signs the transaction and the Offline Signer writes keystore-output to the medium. The demo does not say whether this output carries a device signature. Back online it is uploaded with POST /key-stores/{storeId}/onchain-sign/output (header X-DFNS-USERACTION, multipart: the data part holds fileChecksum, 64 hex characters, and outputJson; the file part holds the output package). The demo calls the medium only a transport medium (the factsheet says SD card). Whether the manifest check is the same as the factsheet governance-signature check is not in the materials (DFNS-FLOW-04).')),
        (T('위치', 'Placement'), T('AWS 계정 밖에 있고 네트워크 경로가 없다(DFNS-ANS-17). 배포 11단계로 설치하지 않고, Dfns와 함께하는 별도의 genesis ceremony(고객 참관)로 시작한다(DFNS-ANS-23).', 'Outside the AWS account with no network path (DFNS-ANS-17). It is not set up through the 11 deployment steps; it starts with a separate genesis ceremony facilitated by Dfns and witnessed by the customer (DFNS-ANS-23).')),
        (T('배치 형태', 'Deployment models'), T('데스크톱(Mac + YubiHSM, 서명 세션 사이에는 금고나 보안실에 보관)과 랙(AMD SEV-SNP HSM Controller + 고객 HSM, 보안 데이터센터 랙) 두 가지다. 두 형태 모두 서명 지시와 응답은 SD 카드로만 주고받는다. 랙은 랙 공간·전원과 airgap 구성을 위한 최소한의 사설 네트워크가 필요하다(DFNS-OFFLINE-02).', 'Desktop (Mac + YubiHSM, stored in a safe or secure room between signing sessions) or rack (AMD SEV-SNP HSM Controller + customer HSM in a secured data-center rack). Both exchange signing instructions and responses by SD card only. The rack needs rack space, power and a minimal private network for the airgapped setup (DFNS-OFFLINE-02).')),
        (T('Dfns 회신 (배치 형태)', 'Dfns answer (deployment)'), T('cold wallet은 Mac M5 + Yubico USB(FIPS 140-3) 또는 Linux + Thales(FIPS 140-3)로 배치할 수 있고, 두 형태는 하드웨어 비용과 하드닝이 다르다. 소개서의 데스크톱·랙과 같은 형태인지, 하드닝이 무엇이 다른지는 회신에 없다(DFNS-ANS-26, 2026-10-02).', 'The cold wallet can be deployed as Mac M5 + Yubico USB (FIPS 140-3) or Linux + Thales (FIPS 140-3); the two differ in hardware cost and hardening. Whether these match the factsheet desktop and rack models, and how the hardening differs, is not in the answer (DFNS-ANS-26, 2026-10-02).')),
        (T('장비 구성', 'Fleet'), T('권장 데스크톱 fleet은 서로 독립된 4개 장소에 하나씩 둔 4대이고, 한 대는 Apple Silicon MacBook 1대와 YubiHSM 2 1대를 clone 작업으로 묶은 것이다(YubiKey·SD 카드 별도). 하드웨어 조달 목표는 4개 장소 전체 $25k 미만이다(배송·물리 보안 공사 제외). 랙 참조 구성은 두 보안 시설에 주·보조 한 대씩이고, 고객 HSM 연동 범위는 Thales Luna와 Securosys Primus다(DFNS-OFFLINE-02).', 'The recommended desktop fleet is four units, one at each of four independent sites; a unit is one Apple Silicon MacBook and one YubiHSM 2 bound by a cloning operation (plus YubiKeys and SD cards). The hardware procurement target is under $25k for the four-site fleet, excluding shipping and physical security build-out. The rack reference architecture has a primary and a secondary unit across two secured facilities; scoped customer HSM integrations are Thales Luna and Securosys Primus (DFNS-OFFLINE-02).')),
        (T('키 보호 (데스크톱 예시)', 'Key protection (desktop model)'), T('소개서의 상세 보안 예시는 데스크톱 모델(Mac + YubiHSM)이다. 그 예시에서 서명 키는 평문으로 디스크에 쓰이지 않는다. 1층은 YubiHSM 안에만 있는 wrap key(clone으로 fleet에 공유)로 감싼 AES-256-CCM 암호문이고, 2층은 등록된 MacBook의 Secure Enclave 안 내보낼 수 없는 P-256 키로 한 번 더 감싼 것이다. 2층을 풀려면 Touch ID가 필요하다. 랙의 서명 키 wrapping 세부 방식은 이 데스크톱 예시가 설명하지 않는다(DFNS-OFFLINE-03).', 'The detailed security examples in the factsheet use the desktop model (Mac + YubiHSM). In that example, signing keys are never written to disk in the clear: layer 1 is AES-256-CCM ciphertext under a wrap key that lives only inside the YubiHSM (shared across the fleet by clone), and layer 2 wraps it again under a non-exportable P-256 key in the Secure Enclave of an enrolled MacBook, which needs Touch ID to decrypt. This desktop example does not describe how the rack model wraps signing keys (DFNS-OFFLINE-03).')),
        (T('매일 서명 (데스크톱 예시)', 'Daily signing (desktop model)'), T('데스크톱 예시에서 서명마다 Mac의 Touch ID와 YubiKey 터치, 두 하드웨어 요소가 필요하고 batch마다 짧은 의식 한 번이다. 일상 운영자는 재사용할 수 있는 HSM 서명·관리 자격 증명을 받지 않는다(DFNS-OFFLINE-03).', 'In the desktop example, each signing needs two hardware factors, a Touch ID on the Mac and a YubiKey tap, with one short ceremony per batch. Daily operators do not receive reusable HSM signing or administration credentials (DFNS-OFFLINE-03).')),
        (T('Dfns 회신 (이중 래핑, 2026-11-16)', 'Dfns answer (double wrapping, 2026-11-16)'), T('MacBook + YubiHSM 구성에서 YubiHSM은 상주 객체 수가 제한되고 네이티브 HD seed·자식 파생이 없어, Offline Signer는 HSM에 묶인 자산 키의 catalog를 HSM 밖에 암호화해 둔다(DFNS-ANS-38). YubiHSM 2는 장치당 객체 최대 256개, 합계 126 KB이고 대부분의 객체는 암호화된 형태로만 export된다(YUBICO-HSM-01 — 이 문서에는 HD 언급이 없다). 안쪽은 YubiHSM이 fleet 래핑 키로 감싸고, 바깥쪽은 인가된 Mac이 Secure Enclave가 보호하는 fleet 자료에서 파생한 catalog 키로 감싼다. 서명 세션에서 Mac이 바깥 층을 벗기고 YubiHSM이 안쪽의 래핑된 자산 키를 가져와 쓰며, 임시 HSM 객체는 사용 뒤 지운다. Mac과 YubiHSM의 논리적 2-of-2다(DFNS-ANS-38). 소개서는 바깥 층을 Secure Enclave 안의 P-256 키로 적고(DFNS-OFFLINE-03), 회신은 Secure Enclave 보호 자료에서 파생한 catalog 키로 적는다 — 같은 키인지는 자료에 없다.', 'In the MacBook + YubiHSM setup, the YubiHSM holds a limited number of resident objects and has no native HD seed or child derivation, so the Offline Signer keeps an encrypted catalog of HSM-bound asset keys outside the HSM (DFNS-ANS-38). A YubiHSM 2 stores up to 256 objects with a combined size of 126 KB, and most objects can only be exported in encrypted form (YUBICO-HSM-01 — that page does not mention HD). The inner layer is wrapped by the YubiHSM under the fleet wrapping key; the outer layer is wrapped by an authorized Mac under a catalog key derived from fleet material protected by the Secure Enclave. In a signing session the Mac removes the outer layer and the YubiHSM imports and uses the inner wrapped asset key; temporary HSM objects are deleted after use. It is a logical two-of-two between the Mac and the YubiHSM (DFNS-ANS-38). The factsheet describes the outer layer as a P-256 key inside the Secure Enclave (DFNS-OFFLINE-03), while the answer describes a catalog key derived from Secure Enclave protected material; whether these are the same key is not in the materials.')),
        (T('Dfns 회신 (활성화·앱 보호, 2026-11-16)', 'Dfns answer (activation and app protection, 2026-11-16)'), T('MacBook + YubiHSM 구성에서 HSM을 서명에 활성화하려면 Macbook 로그인·Touch ID·운영용 YubiKey가 모두 필요하고, Offline Signer는 DFNS 증명(attested) 요청 batch만 처리한다. 등록된 Mac만 fleet YubiHSM을 활성화할 수 있다. 앱은 서명·공증된 코드, Gatekeeper, hardened runtime, Keychain 접근 통제로 지키고, 보호가 꺼지거나 바이너리가 변조되면 macOS가 실행을 거부한다. Dfns는 비정상 종료나 다른 위반에도 서명을 허용하지 않아야(fail closed) 한다고 설명한다. Apple Silicon M5와 MIE가 HSM 자격 증명·임시 세션 비밀에 심층 방어를 준다고 한다(DFNS-ANS-39). MIE는 Apple 공식 글로 확인되나 그 글은 iPhone 17·iPhone Air(A19·A19 Pro)만 적는다 — M5 지원은 Dfns 회신만이다(APPLE-MIE-01). 소개서의 매일 서명(Touch ID·YubiKey, DFNS-OFFLINE-03)에 회신은 Macbook 로그인을 더 적는다.', 'In the MacBook + YubiHSM setup, activating the HSM for signing requires Macbook login, Touch ID and an operational YubiKey, and the Offline Signer processes only DFNS-attested request batches. Only an enrolled Mac can activate a fleet YubiHSM. The app is protected by signed and notarized code, Gatekeeper, the hardened runtime and Keychain access controls; if protections are disabled or the binary is tampered with, macOS refuses to run it. Dfns states the software must fail closed on crashes or other violations. Apple Silicon M5 and MIE are said to give defense in depth for HSM credentials and temporary session secrets (DFNS-ANS-39). MIE is confirmed by an Apple post, but that post names only iPhone 17 and iPhone Air (A19, A19 Pro); M5 support comes only from the Dfns answer (APPLE-MIE-01). Compared with the factsheet daily signing (Touch ID and YubiKey, DFNS-OFFLINE-03), the answer adds Macbook login.')),
        (T('Dfns 회신 (정책·검증, 2026-11-16)', 'Dfns answer (policy and validation, 2026-11-16)'), T('정책에 의한 거래 승인은 별개의 통제로 DFNS policy engine이 맡는다. 제안한 Validation Tool은 에어갭 흐름의 clear signing 위험을 줄이는 심층 방어 무결성 확인이다 — 제안 단계로 제공 상태는 미확인이고, SKA 승인자용 버전(DFNS-ANS-43)과 같은 구현인지는 자료에 없다(DFNS-ANS-40). 이와 별개로 오프라인 모델(C·E)에는 validation gate가 없다(DFNS-HSM-08).', 'Transaction approval by policy is a separate control handled by the DFNS policy engine. The proposed Validation Tool is a defense-in-depth integrity check that reduces clear-signing risk in the airgap flow; it is a proposal, its availability is unconfirmed, and whether it is the same implementation as the SKA approver version (DFNS-ANS-43) is not in the materials (DFNS-ANS-40). Separately, the offline models (C, E) have no validation gate (DFNS-HSM-08).')),
        (T('Dfns 회신 (랙형·데스크톱형, 2026-11-16)', 'Dfns answer (rack and desktop, 2026-11-16)'), T('에어갭 배포는 랙형과 데스크톱형 두 범주다. Securosys Primus는 primary·secondary 장비를 갖춘 통제 장치와 함께 보안 랙에 두고, MacOS + YubiHSM 데스크톱 구성은 여러 복제본과 함께 금고에 둘 수 있다. Dfns는 둘 다 지원한다(DFNS-ANS-42). 소개서의 랙(HSM Controller + 고객 HSM, DFNS-OFFLINE-02)과 같은 구성인지, 랙형의 제공 시기는 회신에 없다.', 'Airgap deployments fall into two categories, rack and desktop. A Securosys Primus is housed in a secure rack with a control unit and primary and secondary units; the MacOS + YubiHSM desktop setup can be stored in a safe with many replicas. Dfns supports both (DFNS-ANS-42). Whether this matches the factsheet rack (HSM Controller + customer HSM, DFNS-OFFLINE-02), and when the rack form is available, is not in the answer.')),
        (T('Dfns 회신 (SKA와 Offline Signer, 2026-11-16)', 'Dfns answer (SKA and the Offline Signer, 2026-11-16)'), T('SKA만 쓰면 HSM은 거래가 아니라 메시지 서명자 수준에서 동작해 승인자가 저수준 해시를 blind signing한다. 그래서 SKA 승인자에게 거래 바이트와 뜻을 보여 주는 Offline Signer·Validation Tool 버전을 개발 중이다(release·날짜 없음). 같은 회신에서 MacBook + YubiHSM 구성의 Offline Signer는 단순 proxy가 아니라 서명에 꼭 거치는 통제라고 한다 — 페이로드를 인증한 뒤에만 바깥 층 복호화를 요청해 HSM에 import하고, 키는 YubiHSM에 상주하지 않는다. Dfns는 이를 SKA와 비슷한 서명 보류 장치라고 설명한다(DFNS-ANS-43).', 'With SKA alone the HSM works at the message-signer level, not the transaction level, so the approver blind-signs a low-level hash. Dfns is therefore building a version of the Offline Signer and Validation Tool that shows the SKA approver the transaction bytes and the implied operation (no release or date). In the same answer, Dfns says the Offline Signer in the MacBook + YubiHSM setup is not just a proxy but a control required to get a signature: only after authenticating the payload does it request decryption of the outer layer for HSM import, and the key is not resident in the YubiHSM. Dfns describes this as a signature-withholding mechanism similar to SKA (DFNS-ANS-43).')),
        (T('개발 중(Dfns)', 'In development (Dfns)'), T('SKA 승인자에게 거래 바이트·뜻을 보여 주는 Offline Signer·Validation Tool 버전을 만드는 중, release·날짜 없음(DFNS-ANS-43). Securosys·SKA·TSB를 쓰는 에어갭 Offline Signer 변형을 만드는 중이고 승인자 키를 YubiKey에서 만드는 것을 지원할 예정(DFNS-ANS-37). MacBook + YubiHSM 모델(C)은 지금 Dfns 정책 엔진이 승인하고 Dfns가 전송용으로 서명한 batch만 받아 그 서명과 batch 무결성을 확인한다(DFNS-OFFLINE-01, HSM 서명 소개서 p.09). 운영자가 구동하는 Governance Engine이 요청마다 발급한 유효한 증명이 없으면 거부하는 Signing Integrity enforcement는 모델 C에서 목표 2027(DFNS-HSM-08, 소개서 p.12). DFNS-ANS-37·DFNS-ANS-43의 개발 대상이 같은지와 각 일정은 자료에 없다.', 'A version of the Offline Signer and Validation Tool that shows SKA approvers the transaction bytes and implied operation is being built, with no release or date (DFNS-ANS-43). An air-gapped Offline Signer variant using Securosys SKA and TSB is being built, with support planned for generating approver keys on YubiKeys (DFNS-ANS-37). The MacBook + YubiHSM model (C) today accepts only batches approved by the Dfns policy engine and signed by Dfns for transport, and checks that signature and the batch integrity (DFNS-OFFLINE-01, HSM signing overview p.09); Signing Integrity enforcement, which refuses any request without a valid per-request proof issued by the operator-run Governance Engine, is targeted for 2027 on model C (DFNS-HSM-08, overview p.12). Whether DFNS-ANS-37 and DFNS-ANS-43 describe the same work, and their schedules, is not in the materials.')),
        (T('고객이 맡는 것', 'Customer responsibilities'), T('공동 운영 모델이며 관리형 서비스가 아니다. 고객이 서명 fleet을 조달·보유·물리 운영한다. wrapping secret은 고객만 가지며 기본 구성에는 Dfns 쪽 복구 경로가 없다. 데스크톱 예시에서는 4개 장소 fleet(Mac·YubiHSM 2·YubiKey·허브·SD 카드) 조달과 하드웨어 수명 주기, 장소별 물리 보안, 운영자 인력·접근 정책, HSM 백업·자격 증명 관리, 관리·프로비저닝 자격 증명의 별도 보관, 고장 장비 교체(clone ceremony), Touch ID 등록 지문을 맡는다(DFNS-OFFLINE-04).', 'A joint operating model, not a managed service: the customer procures, holds and physically operates the signing fleet. Only the customer holds the wrapping secret; the default configuration has no Dfns-side recovery path. In the desktop example, the customer handles procurement of the four-site fleet (Macs, YubiHSM 2 units, YubiKeys, hubs, SD cards) and hardware lifecycle, physical security at each site, operator staffing and access policy, HSM backup and credential management, separate custody of administrative and provisioning credentials, replacing failed units (clone ceremony), and the fingerprints enrolled for Touch ID (DFNS-OFFLINE-04).')),
        (T('Dfns가 맡는 것', 'Dfns responsibilities'), T('플랫폼(정책 엔진·거래 조율·대시보드·API·SDK), batch마다 필요한 governance 서명을 발급하는 방식(승인 정책은 고객이 설정), (해당하면) wrapped key 백업(Dfns는 암호문만 보관), 키 등록·메타데이터 저장, genesis·clone·recovery ceremony 진행(고객 참관), 운영 runbook, 컴플라이언스 증거 묶음. 데스크톱 예시에서는 Mac 설치 프로그램과 설치 안내도 제공한다. 장소의 물리 보안, 운영 인력, 관할 규제 대응 설명, wrapping secret은 제공하지 않는다(DFNS-OFFLINE-04).', 'The platform (policy engine, transaction orchestration, dashboards, API, SDK), the mechanism that issues the governance signature every batch needs (the customer configures the approval policy), wrapped key backup if applicable (Dfns stores ciphertext only), key registration and metadata storage, the genesis, clone and recovery ceremonies (facilitated by Dfns, witnessed by the customer), runbooks, and a compliance evidence pack. In the desktop example, Dfns also provides the Mac installer and install guide. Dfns does not provide site physical security, operator staffing, the regulator-facing narrative, or the wrapping secret (DFNS-OFFLINE-04).')),
        (T('운영 특성', 'Operational profile'), T('서명 방식은 ECDSA secp256k1과 EdDSA ed25519다. 작업 단위는 거래 하나가 아니라 batch(여러 서명 요청을 한 SD 카드에 담은 묶음)이고, SD 카드 한 장에 governance 서명 하나로 묶은 수백 건을 담을 수 있으며, 실시간 거래별 서명용이 아니다. 기본은 stateless로 서명 장치에 로컬 DB가 없고, 재전송 방지와 멱등은 Dfns 플랫폼이 한 번만 발급하는 batch ID로 지킨다(stateful을 고를 수 있다). batch 안에서 유효한 요청은 완료되고 무효한 요청은 구조화된 오류로 돌아온다. 모든 batch 응답은 등록 HSM의 identity 키로 서명된다. 키는 필요할 때 만들며 미리 잡아 두는 키 풀이 없다(DFNS-OFFLINE-05).', 'Signature schemes are ECDSA secp256k1 and EdDSA ed25519. The unit of work is a batch (a group of signing requests on one SD card), not a single transaction; one SD card can carry hundreds of operations under one governance signature, and it is not meant for real-time per-transaction signing. The default is stateless: the unit holds no local database, and replay protection and idempotency are enforced by the Dfns platform with batch IDs issued once and never reused (stateful can be chosen). Within a batch, valid requests complete and invalid ones return a structured error. Every batch response is signed by the identity key of the registered HSM. Keys are generated on demand, with no pre-allocated key pool (DFNS-OFFLINE-05).')),
    ]
    trs = ''.join(f'    <tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>\n' for a, b in rows)
    title = T('Dfns Offline Signer 흐름', 'Dfns Offline Signer Flow')
    page = f'''<!doctype html>
<html lang="{lang}" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<!-- Dfns Offline Signer 소개서 V2.1 기반 흐름 그림. 생성: docs/vendor/diagrams/tools/gen_offline.py (HTML을 손으로 고치지 않는다) -->
<style>
  :root {{ --bg:#f7f7f5; --panel:#ffffff; --ink:#1d1d1f; --muted:#5b5b61; --line:#8a8a92; --l3:#eef4ea; --l3-b:#6f9a5b; --sign:#f1ecf7; --sign-b:#7b5ea7; --ours:#fdf1e7; --ours-b:#c07a3a; --arrow:#3d3d45; --gap:#c62828; }}
  @media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#161618; --panel:#1f1f22; --ink:#ececef; --muted:#a4a4ab; --line:#6c6c74; --l3:#1d2a1b; --l3-b:#86b46f; --sign:#261f31; --sign-b:#a488d1; --ours:#2e2116; --ours-b:#d99456; --arrow:#cfcfd6; --gap:#ff7b7b; }} }}
  :root[data-theme="dark"] {{ --bg:#161618; --panel:#1f1f22; --ink:#ececef; --muted:#a4a4ab; --line:#6c6c74; --l3:#1d2a1b; --l3-b:#86b46f; --sign:#261f31; --sign-b:#a488d1; --ours:#2e2116; --ours-b:#d99456; --arrow:#cfcfd6; --gap:#ff7b7b; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font:14px/1.5 -apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif; }}
  main {{ max-width:1640px; margin:0 auto; padding:20px 16px 48px; position:relative; }}
  h1 {{ font-size:22px; margin:0 0 4px; }} h2 {{ font-size:16px; margin:24px 0 8px; }}
  .sub {{ color:var(--muted); margin:0 0 12px; }}
  .wrap {{ overflow-x:auto; background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:8px; }}
  svg {{ display:block; width:100%; min-width:1100px; height:auto; }}
  svg text {{ fill:var(--ink); font-family:inherit; }}
  .t-title {{ font-size:15px; font-weight:700; }} .t-md {{ font-size:13px; }} .t-sm {{ font-size:11.5px; fill:var(--muted); }}
  .t-api {{ font-size:11px; fill:var(--muted); }}
  .t-gap {{ font-size:12px; font-weight:700; fill:var(--gap); }}
  .box-l3 {{ fill:var(--l3); stroke:var(--l3-b); stroke-width:1.2; }}
  .box-sign {{ fill:var(--sign); stroke:var(--sign-b); stroke-width:2; }}
  .box-ours {{ fill:var(--ours); stroke:var(--ours-b); stroke-width:1.5; }}
  .item {{ fill:var(--panel); stroke:var(--line); stroke-width:0.8; }}
  .layer {{ fill:var(--bg); stroke:var(--line); stroke-width:1.2; }}
  .wrap svg + svg {{ margin-top:16px; }}
  .gap {{ stroke:var(--gap); stroke-width:2; stroke-dasharray:8 6; }}
  .arr {{ stroke:var(--arrow); stroke-width:1.6; fill:none; marker-end:url(#ah); }}
  .arr.sd {{ stroke:var(--gap); stroke-width:2; }}
  .badge circle {{ fill:var(--ink); }} .badge text {{ fill:var(--bg); font-size:12px; font-weight:700; text-anchor:middle; }}
  .hov:hover .item {{ stroke:var(--ink); stroke-width:1.6; }}
  .legend {{ display:flex; flex-wrap:wrap; gap:8px 18px; margin:12px 2px 0; color:var(--muted); font-size:13px; }}
  .sw {{ display:inline-block; width:14px; height:14px; border-radius:3px; vertical-align:-2px; margin-right:6px; border:1.5px solid; }}
  table {{ border-collapse:collapse; width:100%; font-size:13px; }} th, td {{ border-top:1px solid var(--line); padding:6px 8px; text-align:left; vertical-align:top; }} th {{ color:var(--muted); font-weight:600; white-space:nowrap; }} td:first-child {{ white-space:nowrap; }}
  .theme {{ position:absolute; top:20px; right:16px; font-size:13px; color:var(--muted); }}
  .theme button {{ font:inherit; margin-left:4px; padding:3px 10px; border:1px solid var(--line); border-radius:6px; background:var(--panel); color:var(--ink); cursor:pointer; }}
  .theme button[aria-pressed="true"] {{ background:var(--ink); color:var(--bg); }}
  .tip {{ position:fixed; z-index:10; max-width:440px; padding:8px 10px; border-radius:8px; background:var(--ink); color:var(--bg); font-size:12.5px; line-height:1.5; pointer-events:none; box-shadow:0 4px 14px rgba(0,0,0,.25); display:none; }}
  svg g[data-tip] {{ cursor:help; }}
</style>
</head>
<body>
<main>
  <div class="theme">{T("화면", "Theme")} <button type="button" data-t="auto">{T("자동", "Auto")}</button><button type="button" data-t="light">{T("라이트", "Light")}</button><button type="button" data-t="dark">{T("다크", "Dark")}</button></div>
  <h1>{T("Dfns Offline Signer 서명 흐름", "Dfns Offline Signer Signing Flow")}</h1>
  <p class="sub">{T("소개서 p.04의 9단계 흐름, 배치 형태, 키 보호(데스크톱 예시)와 수명 주기를 그렸다. 흐름 칸의 '데모:' 줄과 API·묶음 파일·권한 줄은 서명 보안 흐름 데모에서 왔다. 요소에 마우스를 올리면 설명과 근거가 보인다.", "The nine-step flow on p.04 of the factsheet, deployment models, key protection (desktop model) and lifecycle. In the flow boxes, the 'Demo:' lines and the API, package-file and permission lines come from the signing security flow demo. Hover over an element to see its description and source.")}</p>
  <div class="wrap">
{svg}
  </div>
  <div class="legend">
    <span><i class="sw" style="background:var(--l3);border-color:var(--l3-b)"></i>{T("Dfns 플랫폼", "Dfns platform")}</span>
    <span><i class="sw" style="background:var(--ours);border-color:var(--ours-b)"></i>{T("고객 · 온라인", "Customer · online")}</span>
    <span><i class="sw" style="background:var(--sign);border-color:var(--sign-b)"></i>{T("고객 장소 · 에어갭", "Customer site · airgapped")}</span>
    <span>{T("빨간 화살표: 사람이 매체로 옮김(에어갭을 건너는 유일한 경로) — 소개서는 SD 카드, 데모는 transport medium으로 적는다", "Red arrow: carried by hand on a medium (the only path across the airgap) — SD card in the factsheet, transport medium in the demo")}</span>
  </div>
  <h2>{T("요약", "Summary")}</h2>
  <table>
    <tr><th>{T("항목", "Topic")}</th><th>{T("내용", "Details")}</th></tr>
{trs}  </table>
  <p class="sub" style="margin-top:10px">{T("근거: DFNS-OFFLINE-01(흐름), DFNS-OFFLINE-02(배치 형태·장비), DFNS-OFFLINE-03(키 보호·매일 서명 — 데스크톱 예시), DFNS-OFFLINE-04(역할 분담), DFNS-OFFLINE-05(운영 특성), DFNS-ANS-17(계정 밖·네트워크 없음), DFNS-ANS-23(genesis ceremony), DFNS-ANS-26(Dfns 회신 — 배치 형태, 2026-10-02), DFNS-ANS-38·DFNS-ANS-39·DFNS-ANS-40·DFNS-ANS-42·DFNS-ANS-43(Dfns 회신 — 워크숍 후속, 2026-11-16), DFNS-ANS-37(Securosys·SKA·TSB 에어갭 변형), DFNS-HSM-08(validation gate 없음, 모델 C Signing Integrity enforcement 2027), YUBICO-HSM-01(YubiHSM 2 객체), APPLE-MIE-01(MIE). 원문은 Offline Signer 소개서 V2.1(2026-09)이고, 흐름 칸의 '데모:'·API·묶음 파일·권한 줄과 '데모 API' 행은 서명 보안 흐름 데모(2026-11-20)다.", "Sources: DFNS-OFFLINE-01 (flow), DFNS-OFFLINE-02 (deployment models, fleet), DFNS-OFFLINE-03 (key protection, daily signing — desktop model), DFNS-OFFLINE-04 (responsibilities), DFNS-OFFLINE-05 (operational profile), DFNS-ANS-17 (outside the account, no network), DFNS-ANS-23 (genesis ceremony), DFNS-ANS-26 (Dfns answer on deployment forms, 2026-10-02), DFNS-ANS-38, DFNS-ANS-39, DFNS-ANS-40, DFNS-ANS-42, DFNS-ANS-43 (Dfns workshop follow-up answer, 2026-11-16), DFNS-ANS-37 (Securosys SKA and TSB air-gapped variant), DFNS-HSM-08 (no validation gate; Signing Integrity enforcement for model C in 2027), YUBICO-HSM-01 (YubiHSM 2 objects), APPLE-MIE-01 (MIE). Original: Offline Signer factsheet V2.1 (2026-09); the 'Demo:', API, package-file and permission lines in the flow boxes and the demo API row come from the signing security flow demo (2026-11-20).")}</p>
</main>
'''
    sig = open(D + ('/dfns-onprem-signing.html' if ko else '/dfns-onprem-signing.en.html')).read()
    scripts = sig[sig.index('<script>', sig.index('</table>')):]
    f = D + ('/dfns-offline-signer.html' if ko else '/dfns-offline-signer.en.html')
    open(f, 'w').write(page + scripts)
    spec = importlib.util.spec_from_file_location('sec', SP + '/add_sec_mark.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.mark(f)
    spec = importlib.util.spec_from_file_location('nav', SP + '/add_nav.py'); n = importlib.util.module_from_spec(spec); spec.loader.exec_module(n)
    n.add(f)
    return f

for lang in ('ko', 'en'):
    print(build(lang))
