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
        (4, 1, 1, T('승인된 payload 내려받기', 'Download approved payload'), T('운영자가 승인된 payload를 내려받아 SD 카드에 담는다.', 'The operator downloads the approved payload onto an SD card.')),
        (5, 1, 2, T('SD 카드로 에어갭 건너기', 'Carry SD across airgap'), T('운영자가 SD 카드를 에어갭 너머 서명 장치로 옮긴다.', 'The operator carries the SD card across the airgap to the signing unit.')),
        (6, 2, 2, T('governance 서명 확인', 'Verify governance'), T('서명 장치가 batch의 governance 서명을 확인한다.', 'The signing unit verifies the governance signature on the batch.')),
        (7, 2, 3, T('HSM에서 승인·서명', 'Authorize & sign in HSM'), T('HSM에서 승인하고 서명한다.', 'The HSM authorizes and signs.')),
        (8, 2, 4, T('응답에 장치 서명(attest)', 'Attest response (device signature)'), T('HSM identity 키로 서명한 응답이 SD 카드로 운영자에게 돌아온다.', 'The response, signed by the HSM identity key, returns on the SD card.')),
        (9, 0, 4, T('올리기 · 검증 · 브로드캐스트', 'Upload · verify · broadcast'), T('운영자가 올린 응답을 플랫폼이 검증하고 브로드캐스트한다.', 'The platform verifies and broadcasts the response the operator uploads.')),
    ]
    colx = [40, 560, 1100]
    colw = 460
    rowy = lambda r: 150 + r * 88
    o = []
    A = o.append
    A(f'<svg viewBox="0 0 1600 640" role="img" aria-label="{T("Offline Signer 서명 흐름", "Offline Signer signing flow")}">')
    A('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--arrow)"/></marker></defs>')
    heads = [T('Dfns 플랫폼', 'Dfns platform'), T('고객 · 온라인 (운영자)', 'Customer · online (operator)'), T('고객 장소 · 에어갭 (오프라인 서명 장치)', 'Customer site · airgapped (offline signing unit)')]
    cls = ['box-l3', 'box-ours', 'box-sign']
    for i in range(3):
        A(f'<rect class="{cls[i]}" x="{colx[i]-20}" y="70" width="{colw+40}" height="540" rx="10"/><text class="t-title" x="{colx[i]}" y="104">{esc(heads[i])}</text>')
    A(f'<line class="gap" x1="1060" y1="60" x2="1060" y2="620"/><text class="t-gap" x="1060" y="56" text-anchor="middle">{T("에어갭 — SD 카드만", "AIRGAP — SD card only")}</text>')
    pos = {}
    for n, c, r, t, d in steps:
        x, y = colx[c], rowy(r)
        pos[n] = (x, y)
        A(f'<g class="hov"><title>{esc(f"{n}. {t}")} — {esc(d)} ({"DFNS-OFFLINE-01, DFNS-OFFLINE-05" if n == 8 else "DFNS-OFFLINE-01"})</title><rect class="item" x="{x}" y="{y}" width="{colw}" height="56" rx="6"/>'
          f'<g class="badge"><circle cx="{x+24}" cy="{y+28}" r="11"/><text x="{x+24}" y="{y+32}">{n}</text></g>'
          f'<text class="t-md" x="{x+46}" y="{y+24}">{esc(t)}</text><text class="t-sm" x="{x+46}" y="{y+42}">{esc(d)}</text></g>')
    # 운영자가 응답을 받아 올리는 칸(9단계의 앞부분)
    mx, my = colx[1], rowy(4)
    A(f'<g class="hov"><title>{T("응답 받아 올리기", "Receive and upload the response")} — {T("운영자가 SD 카드로 돌아온 응답을 온라인에서 API로 플랫폼에 올린다", "The operator uploads the response brought back on the SD card to the platform through the API")} (DFNS-OFFLINE-01)</title><rect class="item" x="{mx}" y="{my}" width="{colw}" height="56" rx="6"/>'
      f'<text class="t-md" x="{mx+46}" y="{my+24}">{T("응답 받아 올리기", "Receive and upload the response")}</text><text class="t-sm" x="{mx+46}" y="{my+42}">{T("SD 카드로 돌아온 응답을 API로 플랫폼에 올린다", "Uploads the response from the SD card to the platform via API")}</text></g>')
    def right(n): x, y = pos[n]; return (x + colw, y + 28)
    def left(n): x, y = pos[n]; return (x, y + 28)
    def bottom(n): x, y = pos[n]; return (x + colw / 2, y + 56)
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
    arr(left(8), (mx + colw + 2, my + 28), 'arr sd')
    arr((mx, my + 28), (right(9)[0] + 2, right(9)[1]))
    A(f'<text class="t-sm" x="{colx[1]}" y="590">{T("batch 하나가 에어갭을 두 번 건넌다 — 나갈 때는 승인된 요청, 들어올 때는 증명된 응답", "Each batch crosses the airgap twice — out as an approved request, back as an attested response")}</text>')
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
        (T('흐름', 'Flow'), T('Dfns가 각 요청을 고객 정책으로 평가하고, 승인된 payload를 governance 서명과 함께 묶는다. 운영자가 이를 에어갭 너머 오프라인 서명 장치로 옮기고, 장치의 증명된 응답을 가져와 올리면 플랫폼이 검증하고 브로드캐스트한다. 전달은 SD 카드뿐이며 batch 하나가 에어갭을 두 번 건넌다. 하드웨어와 키는 고객이 가진다(DFNS-OFFLINE-01).', 'Dfns evaluates each request against the customer policy and packages the approved payload with a governance signature. An operator carries it across the airgap to the offline signing unit and brings back the attested response; once uploaded, the platform verifies and broadcasts it. Transport is SD card only, and each batch crosses the airgap twice. The customer keeps the hardware and keys (DFNS-OFFLINE-01).')),
        (T('위치', 'Placement'), T('AWS 계정 밖에 있고 네트워크 경로가 없다(DFNS-ANS-17). 배포 11단계로 설치하지 않고, Dfns와 함께하는 별도의 genesis ceremony(고객 참관)로 시작한다(DFNS-ANS-23).', 'Outside the AWS account with no network path (DFNS-ANS-17). It is not set up through the 11 deployment steps; it starts with a separate genesis ceremony facilitated by Dfns and witnessed by the customer (DFNS-ANS-23).')),
        (T('배치 형태', 'Deployment models'), T('데스크톱(Mac + YubiHSM, 서명 세션 사이에는 금고나 보안실에 보관)과 랙(AMD SEV-SNP HSM Controller + 고객 HSM, 보안 데이터센터 랙) 두 가지다. 두 형태 모두 서명 지시와 응답은 SD 카드로만 주고받는다. 랙은 랙 공간·전원과 airgap 구성을 위한 최소한의 사설 네트워크가 필요하다(DFNS-OFFLINE-02).', 'Desktop (Mac + YubiHSM, stored in a safe or secure room between signing sessions) or rack (AMD SEV-SNP HSM Controller + customer HSM in a secured data-center rack). Both exchange signing instructions and responses by SD card only. The rack needs rack space, power and a minimal private network for the airgapped setup (DFNS-OFFLINE-02).')),
        (T('Dfns 회신 (배치 형태)', 'Dfns answer (deployment)'), T('cold wallet은 Mac M5 + Yubico USB(FIPS 140-3) 또는 Linux + Thales(FIPS 140-3)로 배치할 수 있고, 두 형태는 하드웨어 비용과 하드닝이 다르다. 소개서의 데스크톱·랙과 같은 형태인지, 하드닝이 무엇이 다른지는 회신에 없다(DFNS-ANS-26, 2026-10-02).', 'The cold wallet can be deployed as Mac M5 + Yubico USB (FIPS 140-3) or Linux + Thales (FIPS 140-3); the two differ in hardware cost and hardening. Whether these match the factsheet desktop and rack models, and how the hardening differs, is not in the answer (DFNS-ANS-26, 2026-10-02).')),
        (T('장비 구성', 'Fleet'), T('권장 데스크톱 fleet은 서로 독립된 4개 장소에 하나씩 둔 4대이고, 한 대는 Apple Silicon MacBook 1대와 YubiHSM 2 1대를 clone 작업으로 묶은 것이다(YubiKey·SD 카드 별도). 하드웨어 조달 목표는 4개 장소 전체 $25k 미만이다(배송·물리 보안 공사 제외). 랙 참조 구성은 두 보안 시설에 주·보조 한 대씩이고, 고객 HSM 연동 범위는 Thales Luna와 Securosys Primus다(DFNS-OFFLINE-02).', 'The recommended desktop fleet is four units, one at each of four independent sites; a unit is one Apple Silicon MacBook and one YubiHSM 2 bound by a cloning operation (plus YubiKeys and SD cards). The hardware procurement target is under $25k for the four-site fleet, excluding shipping and physical security build-out. The rack reference architecture has a primary and a secondary unit across two secured facilities; scoped customer HSM integrations are Thales Luna and Securosys Primus (DFNS-OFFLINE-02).')),
        (T('키 보호 (데스크톱 예시)', 'Key protection (desktop model)'), T('소개서의 상세 보안 예시는 데스크톱 모델(Mac + YubiHSM)이다. 그 예시에서 서명 키는 평문으로 디스크에 쓰이지 않는다. 1층은 YubiHSM 안에만 있는 wrap key(clone으로 fleet에 공유)로 감싼 AES-256-CCM 암호문이고, 2층은 등록된 MacBook의 Secure Enclave 안 내보낼 수 없는 P-256 키로 한 번 더 감싼 것이다. 2층을 풀려면 Touch ID가 필요하다. 랙의 서명 키 wrapping 세부 방식은 이 데스크톱 예시가 설명하지 않는다(DFNS-OFFLINE-03).', 'The detailed security examples in the factsheet use the desktop model (Mac + YubiHSM). In that example, signing keys are never written to disk in the clear: layer 1 is AES-256-CCM ciphertext under a wrap key that lives only inside the YubiHSM (shared across the fleet by clone), and layer 2 wraps it again under a non-exportable P-256 key in the Secure Enclave of an enrolled MacBook, which needs Touch ID to decrypt. This desktop example does not describe how the rack model wraps signing keys (DFNS-OFFLINE-03).')),
        (T('매일 서명 (데스크톱 예시)', 'Daily signing (desktop model)'), T('데스크톱 예시에서 서명마다 Mac의 Touch ID와 YubiKey 터치, 두 하드웨어 요소가 필요하고 batch마다 짧은 의식 한 번이다. 일상 운영자는 재사용할 수 있는 HSM 서명·관리 자격 증명을 받지 않는다(DFNS-OFFLINE-03).', 'In the desktop example, each signing needs two hardware factors, a Touch ID on the Mac and a YubiKey tap, with one short ceremony per batch. Daily operators do not receive reusable HSM signing or administration credentials (DFNS-OFFLINE-03).')),
        (T('고객이 맡는 것', 'Customer responsibilities'), T('공동 운영 모델이며 관리형 서비스가 아니다. 고객이 서명 fleet을 조달·보유·물리 운영한다. wrapping secret은 고객만 가지며 기본 구성에는 Dfns 쪽 복구 경로가 없다. 데스크톱 예시에서는 4개 장소 fleet(Mac·YubiHSM 2·YubiKey·허브·SD 카드) 조달과 하드웨어 수명 주기, 장소별 물리 보안, 운영자 인력·접근 정책, HSM 백업·자격 증명 관리, 관리·프로비저닝 자격 증명의 별도 보관, 고장 장비 교체(clone ceremony), Touch ID 등록 지문을 맡는다(DFNS-OFFLINE-04).', 'A joint operating model, not a managed service: the customer procures, holds and physically operates the signing fleet. Only the customer holds the wrapping secret; the default configuration has no Dfns-side recovery path. In the desktop example, the customer handles procurement of the four-site fleet (Macs, YubiHSM 2 units, YubiKeys, hubs, SD cards) and hardware lifecycle, physical security at each site, operator staffing and access policy, HSM backup and credential management, separate custody of administrative and provisioning credentials, replacing failed units (clone ceremony), and the fingerprints enrolled for Touch ID (DFNS-OFFLINE-04).')),
        (T('Dfns가 맡는 것', 'Dfns responsibilities'), T('플랫폼(정책 엔진·거래 조율·대시보드·API·SDK), batch마다 필요한 governance 서명을 발급하는 방식(승인 정책은 고객이 설정), (해당하면) 감싼 키 백업(Dfns는 암호문만 보관), 키 등록·메타데이터 저장, genesis·clone·recovery ceremony 진행(고객 참관), 운영 runbook, 컴플라이언스 증거 묶음. 데스크톱 예시에서는 Mac 설치 프로그램과 설치 안내도 제공한다. 장소의 물리 보안, 운영 인력, 관할 규제 대응 설명, wrapping secret은 제공하지 않는다(DFNS-OFFLINE-04).', 'The platform (policy engine, transaction orchestration, dashboards, API, SDK), the mechanism that issues the governance signature every batch needs (the customer configures the approval policy), wrapped key backup if applicable (Dfns stores ciphertext only), key registration and metadata storage, the genesis, clone and recovery ceremonies (facilitated by Dfns, witnessed by the customer), runbooks, and a compliance evidence pack. In the desktop example, Dfns also provides the Mac installer and install guide. Dfns does not provide site physical security, operator staffing, the regulator-facing narrative, or the wrapping secret (DFNS-OFFLINE-04).')),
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
  .tip {{ position:fixed; z-index:10; max-width:380px; padding:8px 10px; border-radius:8px; background:var(--ink); color:var(--bg); font-size:12.5px; line-height:1.5; pointer-events:none; box-shadow:0 4px 14px rgba(0,0,0,.25); display:none; }}
  svg g[data-tip] {{ cursor:help; }}
</style>
</head>
<body>
<main>
  <div class="theme">{T("화면", "Theme")} <button type="button" data-t="auto">{T("자동", "Auto")}</button><button type="button" data-t="light">{T("라이트", "Light")}</button><button type="button" data-t="dark">{T("다크", "Dark")}</button></div>
  <h1>{T("Dfns Offline Signer 서명 흐름", "Dfns Offline Signer Signing Flow")}</h1>
  <p class="sub">{T("소개서 p.04의 9단계 흐름, 배치 형태, 키 보호(데스크톱 예시)와 수명 주기를 그렸다. 요소에 마우스를 올리면 설명과 근거가 보인다.", "The nine-step flow on p.04 of the factsheet, deployment models, key protection (desktop model) and lifecycle. Hover over an element to see its description and source.")}</p>
  <div class="wrap">
{svg}
  </div>
  <div class="legend">
    <span><i class="sw" style="background:var(--l3);border-color:var(--l3-b)"></i>{T("Dfns 플랫폼", "Dfns platform")}</span>
    <span><i class="sw" style="background:var(--ours);border-color:var(--ours-b)"></i>{T("고객 · 온라인", "Customer · online")}</span>
    <span><i class="sw" style="background:var(--sign);border-color:var(--sign-b)"></i>{T("고객 장소 · 에어갭", "Customer site · airgapped")}</span>
    <span>{T("빨간 화살표: SD 카드로 옮김(에어갭을 건너는 유일한 경로)", "Red arrow: carried by SD card (the only path across the airgap)")}</span>
  </div>
  <h2>{T("요약", "Summary")}</h2>
  <table>
    <tr><th>{T("항목", "Topic")}</th><th>{T("내용", "Details")}</th></tr>
{trs}  </table>
  <p class="sub" style="margin-top:10px">{T("근거: DFNS-OFFLINE-01(흐름), DFNS-OFFLINE-02(배치 형태·장비), DFNS-OFFLINE-03(키 보호·매일 서명 — 데스크톱 예시), DFNS-OFFLINE-04(역할 분담), DFNS-OFFLINE-05(운영 특성), DFNS-ANS-17(계정 밖·네트워크 없음), DFNS-ANS-23(genesis ceremony), DFNS-ANS-26(Dfns 회신 — 배치 형태, 2026-10-02). 원문은 Offline Signer 소개서 V2.1(2026-09).", "Sources: DFNS-OFFLINE-01 (flow), DFNS-OFFLINE-02 (deployment models, fleet), DFNS-OFFLINE-03 (key protection, daily signing — desktop model), DFNS-OFFLINE-04 (responsibilities), DFNS-OFFLINE-05 (operational profile), DFNS-ANS-17 (outside the account, no network), DFNS-ANS-23 (genesis ceremony), DFNS-ANS-26 (Dfns answer on deployment forms, 2026-10-02). Original: Offline Signer factsheet V2.1 (2026-09).")}</p>
</main>
'''
    sig = open(D + ('/dfns-onprem-signing.html' if ko else '/dfns-onprem-signing.en.html')).read()
    scripts = sig[sig.index('<script>', sig.index('</table>')):]
    f = D + ('/dfns-offline-signer.html' if ko else '/dfns-offline-signer.en.html')
    open(f, 'w').write(page + scripts)
    spec = importlib.util.spec_from_file_location('sec', SP + '/add_sec_mark.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.mark(f)
    return f

for lang in ('ko', 'en'):
    print(build(lang))
