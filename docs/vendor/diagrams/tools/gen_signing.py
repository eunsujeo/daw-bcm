# -*- coding: utf-8 -*-
# 서명 영역 상세 구성도 (한글·영문). 아이콘은 icons.json에서, 테마·툴팁 스크립트는 인프라 구성도 HTML에서 가져온다.
import re, html, os, json, importlib.util
SP = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get('DIAGRAMS_DIR', os.path.dirname(SP))
PROP_KO = '근거 등록 제안 중'
PROP_EN = 'evidence ID proposed'

def icons():
    return json.load(open(SP + '/icons.json'))

def esc(t):
    return html.escape(t, quote=False)


def idc_roles(T, R):
    # 은행 IDC판에서 바뀌는 칸만. 근거는 docs/design/dfns-onprem-idc.md(9절은 옛 IDC판 그림의 표).
    off = R['offline'][1]
    off = off.replace('AWS 계정 밖에 있고 네트워크 경로가 없다(DFNS-ANS-17).', '서명 방식의 하나로 네트워크 경로가 없다. IDC에서의 배치 위치는 자료에 없다(AWS판 회신은 "AWS 계정 밖", DFNS-ANS-17).')
    off = off.replace('Outside the AWS account with no network path (DFNS-ANS-17).', 'A signing method with no network path; its placement in the bank data center is not in the materials (the AWS answer says "outside the AWS account", DFNS-ANS-17).')
    assert off != R['offline'][1]
    return {
        'eks': (T('Kubernetes 클러스터 (은행 준비)', 'Kubernetes cluster (bank-provided)'),
                T('Dfns 플랫폼 서비스와 signing layer가 도는 클러스터.\n배포: Dfns 온프렘은 AWS와 무관하게 배포할 수 있다(DFNS-ANS-34). 은행 데이터센터에서 키트는 기반 인프라를 만들지 않고, Kubernetes·Postgres 같은 외부 관리 구성 요소를 지정하는 escape hatch가 있다(DFNS-ANS-35).\n자료에 없음: 망 구역·서버 배치.',
                  'Cluster running the Dfns platform services and the signing tier. Dfns on-prem can be deployed independent of AWS (DFNS-ANS-34). In a bank data center the kit does not provision the infrastructure and has an escape hatch to point to externally managed components such as Kubernetes and Postgres (DFNS-ANS-35). Network zones and server placement are not in the materials.')),
        'gov': (R['gov'][0],
                T('신원·권한 데이터를 Merkle 트리로 증명한다(DFNS-ONPREM-07).\n지금 검증: governed identity와 signed API intent·credential·권한. signer는 지갑 키를 쓰기 전에 engine 서명을 확인한다(DFNS-PROP-02).\n자리(AWS판 회신): 서명 영역 안에 있지 않고, proxy는 API 서비스 옆에서, engine 서버는 클러스터 안이나 HSM 옆에서 돌며 amd64 노드와 자체 로드 밸런서가 필요하다(DFNS-ANS-19). IDC에서의 engine 서버 위치는 자료에 없고, 이 칸은 검증 기능을 뜻하며 서버 설치 위치가 아니다.\n워크숍 회신: 핫 서명 공통 통제로 정책·사용자 maker/checker 무결성 검토용 선택 기능을 적지만 제공 시점은 말하지 않았다(DFNS-ANS-41).\n목표: 정책·한도·quorum tamper-evidence는 2026년 말(DFNS-ANS-12).\n데모: 보안 흐름 데모는 engine이 고객 인프라에서 signer 옆에 돌며 서명 전마다 intent·권한·정책 승인·거래 바이트를 대조한다고 그린다(DFNS-FLOW-02). 정책 승인 검증과 거래 해시 binding은 제안서가 roadmap으로 적은 항목이다(DFNS-PROP-02).',
                  'Per the AWS answer it is not inside the signing zone; a proxy runs next to the API services and the engine server runs in the cluster or next to the HSM, on amd64 nodes with its own load balancer (DFNS-ANS-19); the engine server placement in the bank data center is not in the materials, and this box stands for the verification function, not server placement. It proves identity and permission data with Merkle trees (DFNS-ONPREM-07). Today it verifies governed identity and signed API intent, credentials and permissions, and signers check the engine signature before using a wallet key (DFNS-PROP-02). The workshop answer lists it among the hot-signing controls as an option for maker/checker integrity review of policies and users, without saying when that is available (DFNS-ANS-41). Tamper-evidence for policies, limits and quorum is targeted for end of 2026 (DFNS-ANS-12). The security flow demo draws the engine running on the customer infrastructure next to the signer and checking intent, permissions, policy approvals and the transaction bytes before every signature (DFNS-FLOW-02); policy and approval verification and exact transaction hash binding are roadmap items in the proposal (DFNS-PROP-02).')),
        'signers': (R['signers'][0],
                    T('개인 키는 조각으로 나뉘어 signer마다 하나씩 갖는다.\n구성: 기본은 5개·3-of-5이고 다른 구성은 협의로 지원한다(DFNS-ONPREM-13). 아무 3개로 서명한다(DFNS-ANS-08).\n가용성: 3-of-5 threshold가 주된 가용성 계층이고, signing layer는 고정 크기로 autoscale하지 않으며 5개 노드 각각 여러 인스턴스를 두어 이중화할 수 있다(DFNS-ANS-21).\nAWS판: 같은 회신의 3-AZ·multi-AZ 분산은 AWS 내용이다(DFNS-ANS-21).\n자료에 없음: IDC의 배치·이중화.',
                      'The private key is split into shares, one per signer. The default is 5 signers at 3-of-5; other topologies are supported by arrangement (DFNS-ONPREM-13). Any 3 produce a signature (DFNS-ANS-08). The 3-of-5 threshold is the main availability layer; the signing tier is fixed-size, does not autoscale, and each of the 5 nodes can run several instances (DFNS-ANS-21). The 3-AZ and multi-AZ spread in the same answer is AWS-specific; placement and redundancy in the bank data center are not in the materials.')),
        'keyshare': (R['keyshare'][0],
                     T('MPC key share를 담는 PostgreSQL DB로, MPC signer 클러스터 하나에 DB 하나다(DFNS-ANS-25).\n접근: signer마다 자기 DB 사용자로 접속하고 Row-level security로 자기 행만 본다(DFNS-ANS-25).\n담는 것: key share, 키 메타데이터(공개 키·curve·threshold), presignature, 프로비저닝 상태. key share·presignature·상태는 signer가 암호화해 쓰고, 메타데이터는 암호화하지 않는다(DFNS-ANS-25).\n백업: 선택이며 암호화된 key share 사본, 우리가 가진 백업 공개키로 암호화한 key share, 또는 둘 다를 둔다(DFNS-ANS-25). AWS판의 백업 저장소는 S3이고, IDC에서의 저장 위치는 미확인이다.\n자리: 개요 구성도(p.09)는 서명 영역 안에 그린다(DFNS-ONPREM-13).\n준비: PostgreSQL은 은행이 준비해 키트에 외부 관리 구성 요소로 지정하고(DFNS-ANS-35), 인증은 비밀번호다(DFNS-ONPREM-19).',
                       'PostgreSQL database holding the MPC key shares, one per MPC signer cluster. Each signer connects with its own database user, and row-level security limits it to its own rows. It holds key shares, key metadata (public key, curve, threshold), presignatures and provisioning state. Shares, presignatures and state are encrypted by the signer; metadata is not. Backup is optional: copies of the encrypted shares, shares encrypted to a backup public key we hold, or both (DFNS-ANS-25); on AWS the backup store is S3, and its location in the bank data center is unconfirmed. The overview diagram (p.09) draws it inside the signing zone (DFNS-ONPREM-13). The bank provides PostgreSQL and points the kit to it as an externally managed component (DFNS-ANS-35), with password authentication (DFNS-ONPREM-19).')),
        'skey': (R['skey'][0],
                 T('signer는 Keyshares DB에 쓰는 자기 데이터를 자기 키로 암호화하고, 그 키는 secret backend에 있다. Baseline의 secret backend는 Vault다(DFNS-ONPREM-19).\n복구: DB와 이 키들이 함께 필요하다(DFNS-ANS-24).\nNitro: seal(PCR8 KMS 키)은 AWS 기능이라 쓸 수 없다(DFNS-ANS-08).',
                   'Each signer encrypts its data in the Keyshares DB with its own key, held in the secret store; on Baseline that is Vault (DFNS-ONPREM-19). Recovery needs the database and these keys together (DFNS-ANS-24). Nitro sealing (PCR8-gated KMS key) is an AWS feature and is not available (DFNS-ANS-08).')),
        'nitro': (T('Nitro Enclave — 쓸 수 없음', 'Nitro Enclave — not available'),
                  T('Nitro Enclave MPC signer는 PCR8 증명에 묶인 KMS 키와 Secrets Manager로 signer core key를 seal하므로 AWS-Native secret backend가 필요하다(DFNS-ANS-08).\nIDC: Baseline·IDC에서는 쓸 수 없다.\n확인 필요: 제안서 목표 그림은 은행 사이트 MPC signer를 TEE(Nitro 또는 TDX) 안에 그린다. TDX signer는 다른 근거가 없다(DFNS-PROP-02).',
                    'The Nitro Enclave MPC signer seals the signer core keys with a KMS key gated by PCR8 attestation and Secrets Manager, so it needs the AWS-Native secrets backend (DFNS-ANS-08); it is not available on Baseline in the bank data center. The proposal target diagram draws the bank-site MPC signers inside a TEE (Nitro or TDX); a TDX signer has no other source and needs confirmation (DFNS-PROP-02).')),
        'mtls': (R['mtls'][0], R['mtls'][1] + T('\nBaseline: PKI·mTLS는 Vault PKI다(DFNS-ONPREM-19).', ' On Baseline, PKI and mTLS use Vault PKI (DFNS-ONPREM-19).')),
        'gate': (R['gate'][0],
                 T('signer 설정(gate URL·선택 HMAC·TLS/mTLS)으로 켜는 HTTPS gate.\n동작: 켜면 서명하기 전에 실행되고, MPC 경로에서는 키를 밖으로 내보내는(export) 요청에도 실행된다. HTTP 200만 허용하고 다른 응답이나 연결 실패는 막는다(fail-closed)(DFNS-ANS-04).\n요청 내용: 거래 hash·key ID·작업 종류·공개 키·HD 경로·호출자 context(DFNS-ANS-04).\nHSM 경로: driver 1.3.0부터 지원한다(DFNS-ANS-05).\n호출: 서명 영역 밖에 있고 signer와 HSM driver가 서명 전에 부른다(DFNS-ANS-22, DFNS-HSM-08).\n배치: 고객이 정하고 signer·driver가 실행되는 곳에서 닿아야 한다(DFNS-ANS-27). IDC에서의 배치는 자료에 없다.\n가용성: gate를 켠 경로에서는 모든 서명이 gate를 기다리므로 gate가 멈추면 서명도 멈춘다. AWS판 회신은 같은 region·VPC에 replica 2개 이상을 권한다(DFNS-ANS-27).\n모델별: 연결형 HSM(모델 A)은 지원하고, Offline Signer(모델 C)·Thales offline(모델 E)에 없고, IBM OSO(모델 B)는 개별 계약, Securosys SKA(모델 D)는 설계상 적용이다(DFNS-HSM-08).\n데모 인터페이스: 보안 흐름 데모의 시연 예시다(secret을 넣은 예이고, 받을 release의 설정 이름과는 대조하지 않았다). signer 플래그 --validation-gate-url·--validation-gate-secret, 핸들러로 POST한다. secret을 설정한 시연의 헤더는 x-payload-signature(raw body의 HMAC-SHA256)·x-payload-signature-type이다(secret을 생략했을 때의 헤더는 미확인). 본문은 operation(kind Sign·keyId·messageToSign)과 context(signedContent·userAction·wallet)다. 200 OK가 아니거나 핸들러에 닿지 못하면 signer는 서명하지 않는다(DFNS-FLOW-03).',
                   'An HTTPS gate enabled in the signer configuration (gate URL, optional HMAC, TLS/mTLS). Where enabled, it runs before each signature and, on the MPC path, also before a key is exported. Only HTTP 200 allows the request; any other response or a connection failure blocks it (fail-closed). The request carries the transaction hash, key ID, operation type, public key, HD path and caller context (DFNS-ANS-04). The HSM path supports it from driver 1.3.0 (DFNS-ANS-05). It sits outside the signing zone and signers and the HSM driver call it before signing (DFNS-ANS-22, DFNS-HSM-08). The customer chooses where it runs; it must be reachable from where signers and drivers run. Where the gate is enabled, every signature waits on it, so if the gate stops, signing stops; the AWS answer recommends two or more replicas in the same region and VPC (DFNS-ANS-27). Its placement in the bank data center is not in the materials. The HTTP validation gate is supported on the connected HSM (model A) and absent on the Offline Signer (model C) and Thales offline (model E); IBM OSO (model B) is by engagement and Securosys SKA (model D) has it by design (DFNS-HSM-08). Interface in the security flow demo (a demo example with a secret set, not checked against the configuration names of the release we will receive): signer flags --validation-gate-url and --validation-gate-secret; a POST to the handler, where the demo with a secret set shows headers x-payload-signature (HMAC-SHA256 of the raw body) and x-payload-signature-type (headers without a secret are unconfirmed); the body is operation (kind Sign, keyId, messageToSign) and context (signedContent, userAction, wallet). Anything but 200 OK, or an unreachable handler, and the signer does not sign (DFNS-FLOW-03).')),
        'hsmnlb': (T('전용 로드 밸런서 (HSM driver용)', 'Dedicated load balancer (for the HSM driver)'),
                   T('AWS판은 Istio ingress NLB와 별도인 전용 NLB로 TLS passthrough이고 driver의 egress IP로 제한할 수 있다(DFNS-ANS-19).\n확인 필요: IDC에서 무엇으로 두는지.\n위치: 자료에 없다.',
                     'On AWS this is a dedicated NLB with TLS passthrough, separate from the Istio ingress NLB, and it can be restricted to the drivers\' egress IPs (DFNS-ANS-19). What it becomes in the bank data center is unconfirmed. Its location is not in the materials.')),
        'driver': (R['driver'][0],
                   T('HSM 옆에서 도는 연결 프로그램으로 보통 별도 amd64 호스트이며, 클러스터 밖일 수 있다(DFNS-ONPREM-13).\n운영: driver 2개가 HSM 쌍에서 root wrap key를 함께 쓰고 pull 방식으로 부하를 나눈다(DFNS-ANS-21).\n이중화: 같은 root key를 공유하는 driver·HSM은 active-active로 돌릴 수 있다(DFNS-HSM-06).',
                     'Connector running next to the HSM, usually on separate amd64 hosts, possibly outside the cluster (DFNS-ONPREM-13). In production, two drivers share the root wrap key across an HSM pair and share the load on a pull model (DFNS-ANS-21). Drivers and HSMs sharing the same root key can run active-active (DFNS-HSM-06).')),
        'hsm': (T('HSM 쌍 (후보)', 'HSM pair (candidates)'),
                T('지갑 키는 HSM 안에서 만들고 secp256k1·Ed25519 서명을 지원한다(DFNS-ONPREM-18).\n저장 방식: sealed(기본)는 root wrap key로 wrap한 blob만 keystore DB에 두고, persistent는 HD 전용으로 HD master key를 HSM partition에 둔다(DFNS-HSM-01).\nThales Luna: sealed 또는 HSM-resident(DFNS-HSM-05), HSM 경로 HD 지금 지원(DFNS-HSM-01, DFNS-ANS-03).\nSecurosys Primus: sealed만(DFNS-HSM-05). 다만 SKA(모델 D)로 보호하는 키는 HSM에 남아야 하고 sealed를 쓸 수 없다(DFNS-ANS-37). HSM 경로 HD 없음, 목표: hsm-driver 다음 release(DFNS-HSM-01, DFNS-ANS-36).\nUtimaco u.trust GP: 목표 2027(DFNS-HSM-05).\n복구: sealed 복구에는 root wrap key와 keystore DB가 둘 다 필요하다(DFNS-ANS-09).\n참고: 기존 키 import는 표준 절차가 아니다(DFNS-HSM-04).',
                  'Wallet keys are generated inside the HSM; ECDSA secp256k1 and Ed25519 signing are supported (DFNS-ONPREM-18). In sealed mode (default) only blobs wrapped under the root wrap key are kept in the keystore DB; persistent mode is HD-only and keeps the HD master key in the HSM partition (DFNS-HSM-01). Candidates: Thales Luna, sealed or HSM-resident (DFNS-HSM-05), HSM-path HD supported now (DFNS-HSM-01, DFNS-ANS-03). Securosys Primus, sealed only (DFNS-HSM-05), though SKA-protected keys (model D) must stay on the HSM and cannot use sealed storage (DFNS-ANS-37), no HSM-path HD yet, target: the next hsm-driver release (DFNS-HSM-01, DFNS-ANS-36). Utimaco u.trust GP: target 2027 (DFNS-HSM-05). Sealed recovery needs both the root wrap key and the keystore DB (DFNS-ANS-09). Importing existing keys is not a standard procedure (DFNS-HSM-04).')),
        'keystore': (R['keystore'][0],
                     T('HSM 경로 sealed 방식의 wrapped key를 담는 PostgreSQL로, 우리가 운영한다(DFNS-ONPREM-18).\npersistent: 이 방식에는 키 DB가 없다(DFNS-HSM-04).\n복구: root wrap key와 이 DB가 둘 다 필요하다(DFNS-ANS-09).\n위치: 자료에 없다.',
                       'PostgreSQL holding the wrapped keys of the HSM path in sealed mode, operated by us (DFNS-ONPREM-18). Persistent mode has no key database (DFNS-HSM-04). Recovery needs both the root wrap key and this database (DFNS-ANS-09). Its location is not in the materials.')),
        'offline': (R['offline'][0], off),
    }


# 은행 IDC판 소속 꼬리표: 칸(rect 좌표) → (종류, 툴팁에 붙일 근거 문장). d=Dfns 제공, b=은행 준비, c=확인 필요
def idc_tags(T):
    D_ = T('Dfns 제공', 'Dfns-provided'); B_ = T('은행 준비', 'Bank-provided'); C_ = T('확인 필요', 'To confirm')
    def k(kind, ko, en):
        return kind, {'d': D_, 'b': B_, 'c': C_}[kind] + ' — ' + T(ko, en)
    plat = k('d', '플랫폼 서비스(DFNS-ONPREM-14).', 'platform service (DFNS-ONPREM-14).')
    tier = k('d', 'signing layer 소프트웨어(DFNS-PROP-01, DFNS-ONPREM-13).', 'signing-tier software (DFNS-PROP-01, DFNS-ONPREM-13).')
    return {
        'eks': ((16, 56, 1180), k('b', '키트는 기반 인프라를 만들지 않고 외부 관리 Kubernetes를 지정한다(DFNS-ANS-35).', 'the kit does not provision infrastructure and points to an externally managed Kubernetes (DFNS-ANS-35).')),
        'policy': ((52, 244, 258), plat),
        'screen': ((52, 294, 258), k('c', '외부 제공자 연동이 온프렘 외부 연동 목록에 없다(DFNS-ONPREM-15).', 'the provider integrations are not in the on-prem external integration list (DFNS-ONPREM-15).')),
        'signco': ((52, 360, 258), plat),
        'gov': ((52, 420, 258), k('d', '은행이 호스팅한다(DFNS-PROP-01, DFNS-ONPREM-07).', 'hosted by the bank (DFNS-PROP-01, DFNS-ONPREM-07).')),
        'relay': ((366, 176, 190), tier),
        'signers': ((590, 166, 574), tier),
        'keyshare': ((592, 300, 288), k('b', 'PostgreSQL이다(DFNS-ANS-25). 키트에 외부 관리 Postgres를 지정한다(DFNS-ANS-35).', 'it is PostgreSQL (DFNS-ANS-25); the kit points to an externally managed Postgres (DFNS-ANS-35).')),
        'gate': ((1232, 110, 336), k('b', '운영자 Validation Gate(DFNS-HSM-06), signer 설정에 gate URL을 넣는다(DFNS-ANS-04).', "the operator's validation gate (DFNS-HSM-06); its URL goes into the signer configuration (DFNS-ANS-04).")),
        'proxy': ((366, 490, 220), tier),
        'hsmnlb': ((626, 598, 330), k('c', 'IDC에서 무엇으로 둘지 자료에 없다(DFNS-ANS-19는 AWS판 회신).', 'what it is in the bank data center is not in the materials (DFNS-ANS-19 is the AWS answer).')),
        'driver': ((1232, 430, 336), k('d', '프로그램은 signing layer 소프트웨어(DFNS-PROP-01, DFNS-ONPREM-13), 돌리는 호스트는 은행 준비(DFNS-HSM-06).', 'the program is signing-tier software (DFNS-PROP-01, DFNS-ONPREM-13); the host that runs it is bank-provided (DFNS-HSM-06).')),
        'hsm': ((1232, 524, 160), k('b', 'HSM 장비는 운영자 데이터센터에 둔다(DFNS-HSM-06).', "the HSM appliance sits in the operator's data center (DFNS-HSM-06).")),
        'keystore': ((1408, 524, 160), k('b', 'PostgreSQL이다(DFNS-ONPREM-18). 키트에 외부 관리 Postgres를 지정한다(DFNS-ANS-35).', 'it is PostgreSQL (DFNS-ONPREM-18); the kit points to an externally managed Postgres (DFNS-ANS-35).')),
        'offline': ((1216, 680, 368), k('d', '앱은 Dfns, 하드웨어와 키는 고객(은행)이 보유한다(DFNS-OFFLINE-01).', 'the app is from Dfns; the customer (bank) holds the hardware and keys (DFNS-OFFLINE-01).')),
    }


# 개발 중 꼬리표(AWS·IDC 둘 다): 칸 → 툴팁에 붙일 문장(근거 ID 포함)
def dev_items(T, idc):
    return {
        'gov': T('정책 tamper-evidence(한도·quorum 포함) 목표 2026년 말(DFNS-ANS-12).\n개발 중: 독립된 정책·승인 검증과 정확한 거래 해시 binding은 roadmap(대상 데이터·방식은 자료에 없음), 시기 없음(DFNS-PROP-02).',
                 'tamper-evidence for policies, including limits and quorum, targeted for end of 2026 (DFNS-ANS-12); independent policy and approval verification and exact transaction-hash binding are roadmap (the data bound and the method are not in the materials), no date (DFNS-PROP-02).'),
        'driver': T('Securosys TSB·SKA 전체 지원을 hsm-driver에서 개발 중, 4분기 작업 우선순위이고 회신에 release 일정은 없다(DFNS-ANS-37).\n다음 release: Securosys HD는 시험·개발 완료, hsm-driver 다음 release — Solana HD를 지갑 API로 쓰려면 제품 API 수정이 먼저 필요하고 그 일정은 말하지 않았다(DFNS-ANS-36).',
                    'full Securosys TSB and SKA support is in development in hsm-driver, a committed work priority for Q4 with no release schedule in the answer (DFNS-ANS-37); Securosys HD is tested and development complete, in the next hsm-driver release; using Solana HD through the wallet API first needs product API updates, with no schedule given (DFNS-ANS-36).'),
        'hsm': T('root key 교체는 목표 Q4 2026(HSM 서명 소개서 p.06 범례: 현재 release candidate에 있음), 운영자 수동 절차 — Securosys·AWS CloudHSM, Thales Luna는 application-key 모드만, IBM EP11은 card-led, YubiHSM 2·Thales Luna USB는 지원 없음(DFNS-HSM-05).\n개발 중: Utimaco u.trust GP 장비 지원 목표 2027, root key 교체는 아직 미지원(DFNS-HSM-05).\n2027 계획: IBM Offline Signing Orchestrator(모델 B — 그림의 연결형 HSM 쌍과 별도 경로) HD 지갑은 2027 계획(HSM 서명 소개서 p.08).',
                 'root-key rotation: targeted for Q4 2026 (HSM signing overview p.06 legend: in the current release candidate), a manual operator procedure; Securosys and AWS CloudHSM, Thales Luna in application-key mode only, IBM EP11 card-led, none for YubiHSM 2 or Thales Luna USB (DFNS-HSM-05). Utimaco u.trust GP device support targeted for 2027, root-key rotation not yet supported (DFNS-HSM-05). HD wallets on the IBM Offline Signing Orchestrator (model B, a path separate from the connected HSM pair shown) are planned for 2027 (HSM signing overview p.08).')
               + ('' if idc else T('\n개발 중: AWS CloudHSM Ed25519는 non-FIPS 클러스터에 한해 목표 Q4 2026(HSM 서명 소개서 p.06 범례: 현재 release candidate에 있음)(DFNS-HSM-05).', ' AWS CloudHSM Ed25519 is targeted for Q4 2026 on non-FIPS clusters only (HSM signing overview p.06 legend: in the current release candidate) (DFNS-HSM-05).')),
        'offline': T('SKA 승인자에게 거래 바이트·뜻을 보여 주는 Offline Signer·Validation Tool 버전을 만드는 중, release·날짜 없음(DFNS-ANS-43). Securosys·SKA·TSB를 쓰는 에어갭 Offline Signer 변형을 만드는 중이고 승인자 키를 YubiKey에서 만드는 것을 지원할 예정(DFNS-ANS-37). 두 회신의 개발 대상이 같은지와 각 일정은 자료에 없다.\n지금(모델 C): MacBook + YubiHSM 모델(C)은 지금 Dfns 정책 엔진이 승인하고 Dfns가 전송용으로 서명한 batch만 받아 그 서명과 batch 무결성을 확인한다(DFNS-OFFLINE-01, HSM 서명 소개서 p.09).\n서명 무결성 강제: 운영자가 구동하는 Governance Engine이 요청마다 발급한 유효한 증명이 없으면 거부하는 Signing Integrity enforcement는 모델 C에서 목표 2027(DFNS-HSM-08, 소개서 p.12).',
                     'a version of the Offline Signer and Validation Tool that shows SKA approvers the transaction bytes and implied operation is being built, no release or date (DFNS-ANS-43); an air-gapped Offline Signer variant using Securosys SKA and TSB is being built, with support planned for generating approver keys on YubiKeys (DFNS-ANS-37); whether the two answers describe the same work, and their schedules, is not in the materials; The MacBook + YubiHSM model (C) today accepts only batches approved by the Dfns policy engine and signed by Dfns for transport, and checks that signature and the batch integrity (DFNS-OFFLINE-01, HSM signing overview p.09); Signing Integrity enforcement, which refuses any request without a valid per-request proof issued by the operator-run Governance Engine, is targeted for 2027 on model C (DFNS-HSM-08, overview p.12).'),
    }


# 개발 중 꼬리표 글: 칸 본체가 아니라 개발 중인 기능 이름을 적는다
def dev_labels(T):
    return {
        'gov': T('정책 검증 개발 중', 'Policy checks in development'),
        'driver': T('SKA·TSB 지원 개발 중', 'SKA/TSB support in development'),
        'hsm': T('root key 교체 개발 중', 'Root-key rotation in dev'),
        'offline': T('SKA 승인자용 버전·모델 C 증명 강제 개발 중', 'SKA approver version, model C proof enforcement'),
    }


def tag_w(label):
    # 9.5px 굵은 글씨 대략 폭(한글 9.6, 그 밖 5.6, 공백 2.8) + 좌우 여백
    return round(sum(9.6 if ord(ch) > 0x3000 else 2.8 if ch == ' ' else 5.6 for ch in label) + 12)


def dev_svg(svg, T, idc):
    wo = T(50, 78)
    for key, label in dev_labels(T).items():
        (x, y, bw), _ = idc_tags(T)[key]
        a = f'x="{x}" y="{y}" width="{bw}"'
        assert svg.count(a) == 1, a
        w = tag_w(label)
        xr = x + bw - 6 - ((wo + 4) if idc else 0)  # IDC판은 소속 꼬리표 왼쪽에
        yc = y
        if key == 'hsm':  # 좁은 칸·위쪽 화살표 — 아래 테두리 오른쪽에
            xr, yc = x + bw - 6, y + 60
        if key == 'driver' and not idc:  # gate로 가는 화살표(x=1520) 출발점을 비킨다
            xr -= wo + 4
        j = svg.index('</g>', svg.index(a))  # 툴팁 그룹 안에 넣어 꼬리표에서도 툴팁이 뜨게
        svg = svg[:j] + tag_svg('n', label, xr, yc, w) + svg[j:]
    return svg


def tag_svg(kind, label, xr, yc, w):
    return (f'<g class="tag tag-{kind}"><rect x="{xr - w}" y="{yc - 6}" width="{w}" height="12" rx="6"/>'
            f'<text x="{xr - w / 2:g}" y="{yc + 3.5:g}">{label}</text></g>')


def idc_svg(svg, T):
    # AWS 서비스 아이콘을 빼고, AWS에 묶인 짧은 글만 IDC 말로 바꾼다.
    import re as _re
    svg = _re.sub(r'<image [^>]*/>', '', svg)
    pairs = [
        (T("Secrets Manager(Baseline은 Vault)", "Secrets Manager (Vault on Baseline)"), T("Vault(Baseline)", "Vault (Baseline)")),
        (T("Nitro 선택 시 PCR8 KMS 키로 seal", "If Nitro: sealed by PCR8 KMS key"), T("Nitro seal은 쓸 수 없음", "Nitro sealing not available")),
        (T("(선택) S3 백업 — 암호화된 key share", "(optional) S3 backup of encrypted shares"), T("(선택) 백업 — 저장 위치 미확인", "(optional) backup — location unconfirmed")),
        (T("Nitro Enclave signer (v2.22.0)", "Nitro Enclave signer (v2.22.0)"), T("AWS-Native secret backend가 필요", "Needs the AWS-Native secrets backend")),
        (T("PCR8 KMS 키 + Secrets Manager로 seal", "Sealed by PCR8-gated KMS key + Secrets Manager"), T("TEE(TDX) signer는 확인 필요", "TEE (TDX) signer needs confirmation")),
        (T("TLS passthrough · driver IP로 제한", "TLS passthrough · limit to driver IPs"), T("TLS passthrough · IDC에서 무엇으로 둘지 미확인", "TLS passthrough · IDC form unconfirmed")),
        (T("서명 영역 밖 · amd64·자체 LB", "Outside signing zone · amd64, own LB"), T("검증 기능 · 배치·amd64·LB는 AWS판 회신", "Verification · placement, amd64, LB per AWS")),
        (T("engine 서버는 클러스터 안 또는 HSM 옆", "Engine server in cluster or next to HSM"), T("engine 서버 위치는 AWS판 회신 · IDC 미확인", "Engine server placement: AWS answer · IDC TBC")),
        (T("amd64 · 클러스터·VPC 밖 가능", "amd64 · may be outside cluster/VPC"), T("amd64 · 클러스터 밖 가능", "amd64 · may be outside the cluster")),
        (T("AWS 계정 밖 · 네트워크 경로 없음", "Outside AWS · no network path"), T("네트워크 경로 없음 · 위치는 자료에 없음", "No network path · placement not in materials")),
    ]
    for a, b in pairs:
        assert svg.count(a) == 1, a
        svg = svg.replace(a, b)
    # Nitro는 선택 항목(점선)이 아니라 쓸 수 없는 칸 — 실선·바탕색으로 구별
    a = '<rect class="item dashed" x="366" y="386"'
    assert svg.count(a) == 1
    svg = svg.replace(a, '<rect class="item" style="fill:var(--bg)" x="366" y="386"')
    w = T(50, 78)
    for (x, y, bw), (kind, why) in idc_tags(T).values():
        a = f'x="{x}" y="{y}" width="{bw}"'
        assert svg.count(a) == 1, a
        j = svg.index('</g>', svg.index(a)) + len('</g>')
        svg = svg[:j] + tag_svg(kind, why.split(' — ')[0], x + bw - 6, y, w) + svg[j:]
    return svg

def build(lang, idc=False):
    ko = lang == 'ko'
    T = lambda k, e: k if ko else e
    P = lambda: T(PROP_KO, PROP_EN)
    ic = icons()
    R = {
        'uas': (T('요청 서명 (User Action Signing)', 'Request signing (User Action Signing)'),
                T('서버가 요청의 method·path·실제 body를 1회용 challenge(intent)로 묶고, 요청자가 그 intent에 서명한다.\n들어오는 곳: 대시보드 사용자, API를 쓰는 에이전트·서비스 계정, 코어뱅킹 메시지가 모두 같은 API와 같은 통제 흐름으로 들어온다(DFNS-FLOW-02).\n데모: 사람(대시보드 사용자) 시연은 하드웨어 passkey(WebAuthn)로, 에이전트는 서비스 계정에서 자기 키로 서명하고, 코어뱅킹은 서비스 계정을 거친다(DFNS-FLOW-02).\n순서: 서명 요청은 플랫폼의 정책 엔진과 User Action Signing을 먼저 통과해야 한다(DFNS-ANS-04).',
                  'The server binds the method, path and actual body of the request into a one-time challenge, the intent, and the requester signs it. Dashboard users, agents and service accounts on the API, and core banking messages all enter through the same API and the same control pipeline; in the demo a person (dashboard user) signs with a hardware passkey (WebAuthn), an agent signs with its key on a service account, and core banking goes through a service account (DFNS-FLOW-02). A signing request must first pass the platform policy engine and User Action Signing (DFNS-ANS-04).')),
        'authz': (T('권한·인가 엔진', 'Authorization engine'),
                  T('엔드포인트마다 읽기·쓰기 권한이 있고, 정책이나 signer보다 먼저 요청마다 검사한다(DFNS-FLOW-02).\n권한 없음: 정책도 signer도 부르지 않는다(DFNS-FLOW-02).',
                    'Every endpoint has its own read and write permissions, checked on each request before any policy or signer runs. Without the permission, no policy is evaluated and no signer is called (DFNS-FLOW-02).')),
        'policy': (T('정책 엔진', 'Policy engine'),
                   T('서명 전에 평가한다.\n규칙: 금액 한도·속도 한도·화이트리스트·승인 quorum. 화이트리스트는 fail-closed(모르는 수신자는 막음)다(DFNS-FLOW-02).\n순서: 서명 요청은 플랫폼의 정책 엔진과 User Action Signing을 먼저 통과해야 한다(DFNS-ANS-04).',
                     'Evaluated before signing: amount limits, velocity limits, whitelists and approval quorums; the whitelist is fail-closed, so unknown recipients are blocked (DFNS-FLOW-02). A signing request must first pass the platform policy engine and User Action Signing (DFNS-ANS-04).')),
        'screen': (T('컴플라이언스 사전 검사 (선택)', 'Compliance prescreening'),
                   T('서명 전 AML·제재·Travel Rule 검사.\n데모: 검사할 수 없는 거래를 막도록(fail-closed) 설정했다고 한다. API 패널은 사전 검사를 같은 정책 엔진의 규칙으로 설명하며 예시는 Chainalysis 사전 검사 규칙 하나다. 이 예시에서 fail-closed는 규칙 설정이다(DFNS-FLOW-02).\n제공자: 화면의 제공자는 Chainalysis·Scorechain·Global Ledger·Notabene(Travel Rule)이고 시연에서 쓰는 것은 Chainalysis다(DFNS-FLOW-02).\n확인 필요: Travel Rule과 다른 제공자가 같은 방식의 규칙인지. 이 외부 제공자 연동은 온프렘 외부 연동 목록에 없어 온프렘에서 쓸 수 있는지(DFNS-ONPREM-15).',
                     'AML, sanctions and Travel Rule checks before signing; the demo says it is configured fail-closed, so a transaction that cannot be screened is blocked. The API panel describes prescreening as a rule in the same policy engine, with one example: a Chainalysis prescreening rule, where fail-closed is a setting of the rule. The providers shown are Chainalysis, Scorechain, Global Ledger and Notabene (Travel Rule); the one in use in the demo is Chainalysis (DFNS-FLOW-02). Whether the Travel Rule and other providers work as the same kind of rule needs confirmation. These provider integrations are not in the on-prem external integration list, so whether they work on-prem needs confirmation (DFNS-ONPREM-15).')),
        'signco': (T('서명 조정(signer coordination)', 'Signer coordination'),
                   T('signing layer를 움직이는 플랫폼 서비스(DFNS-ONPREM-14).', 'Platform service that drives the signing tier (DFNS-ONPREM-14).')),
        'gov': (T('governance engine (선택)', 'Governance engine (optional)'),
                T('신원·권한 데이터를 Merkle 트리로 증명한다(DFNS-ONPREM-07).\n범위: 정책·승인·quorum은 아직 대상이 아니다(DFNS-ONPREM-07).\n자리: 서명 영역 안에 있지 않다. proxy는 API 서비스 옆에서, engine 서버는 클러스터 안이나 HSM 옆에서 돌며 amd64 노드와 자체 로드 밸런서가 필요하다(DFNS-ANS-19).\n데모: 보안 흐름 데모는 engine이 고객 인프라에서 signer 옆에 돌며 서명 전마다 intent·권한·정책 승인·거래 바이트를 대조한다고 그린다(DFNS-FLOW-02). 정책 승인 검증과 거래 해시 binding은 제안서가 roadmap으로 적은 항목이다(DFNS-PROP-02).',
                  'Not inside the signing zone: a proxy runs next to the API services, and the engine server runs in the cluster or next to the HSM, on amd64 nodes with its own load balancer (DFNS-ANS-19). It proves identity and permission data with Merkle trees; policies, approvals and quorum are not covered yet (DFNS-ONPREM-07). The security flow demo draws the engine running on the customer infrastructure next to the signer and checking intent, permissions, policy approvals and the transaction bytes before every signature (DFNS-FLOW-02); policy and approval verification and exact transaction hash binding are roadmap items in the proposal (DFNS-PROP-02).')),
        'eks': (T('Amazon EKS 클러스터', 'Amazon EKS cluster'),
                T('Dfns 플랫폼 서비스와 signing layer가 도는 클러스터.\nNLB → gateway: NLB에서 Istio gateway까지는 사설 서브넷 안이다(DFNS-ANS-19).',
                  'Cluster running the Dfns platform services and the signing tier. NLB to Istio gateway runs inside private subnets (DFNS-ANS-19).')),
        'relay': (T('delivery relay', 'Delivery relay'),
                  T('signer 사이 프로토콜 라운드와 서명 작업을 나르는 중계 서비스.\n연결: MPC signer는 들어오는 연결을 받지 않고 relay에서 mTLS로 작업을 끌어간다(DFNS-ONPREM-13).', 'Relay that carries signing jobs and the protocol rounds between signers. MPC signers accept no inbound connections and pull their jobs from the relay over mTLS (DFNS-ONPREM-13).')),
        'signers': (T('MPC signer 5개 · 3-of-5 (기본 · 다른 구성은 협의)', '5 MPC signers · 3-of-5 (default · other topologies by arrangement)'),
                    T('개인 키는 조각으로 나뉘어 signer마다 하나씩 갖는다.\n구성: 기본은 5개·3-of-5이고 다른 구성은 협의로 지원한다(DFNS-ONPREM-13). 아무 3개로 서명한다(DFNS-ANS-08).\n가용성: 3-of-5 threshold가 주된 가용성 계층이다. signing layer는 3-of-5 그룹의 고정 크기로 autoscale하지 않고, 5개 노드 각각 여러 인스턴스를 두어 이중화할 수 있다. 리전 안 복원력은 3-AZ VPC·브로커 3개 Kafka·multi-AZ DB·3개 zone 고정 pod 분산이고, signer나 HSM endpoint 하나가 멈춰도 서명이 계속된다(DFNS-ANS-21).',
                      'The private key is split into shares, one per signer. The default is 5 signers at 3-of-5; other topologies are supported by arrangement (DFNS-ONPREM-13). Any 3 produce a signature (DFNS-ANS-08). The 3-of-5 threshold is the main availability layer. The signing tier is a fixed size for the 3-of-5 group with no autoscaling, and each of the 5 nodes can run more than one instance for redundancy. In-region resilience is a 3-AZ VPC, a three-broker Kafka cluster, a multi-AZ database and a fixed three-zone pod spread; signing keeps working if any single signer or HSM endpoint is down (DFNS-ANS-21).')),
        'keyshare': (T('Keyshares DB', 'Keyshares DB'),
                     T('MPC key share를 담는 PostgreSQL DB로, MPC signer 클러스터 하나에 DB 하나다(DFNS-ANS-25).\n접근: signer마다 자기 DB 사용자로 접속하고 Row-level security로 자기 행만 본다(DFNS-ANS-25).\n담는 것: key share, 키 메타데이터(공개 키·curve·threshold), presignature, 프로비저닝 상태. key share·presignature·상태는 signer가 암호화해 쓰고, 메타데이터는 암호화하지 않는다(DFNS-ANS-25).\n백업: S3 백업은 선택이며 암호화된 key share 사본, 우리가 가진 백업 공개키로 암호화한 key share, 또는 둘 다를 둔다(DFNS-ANS-25).\n자리: 개요 구성도(p.09)는 서명 영역 안에 그린다(DFNS-ONPREM-13). 기본 구성에서는 별도 DB로, 서비스 DB들과 같은 Aurora PostgreSQL 16 클러스터에 올라간다(DFNS-ANS-28).',
                       'PostgreSQL database holding the MPC key shares, one per MPC signer cluster. Each signer connects with its own database user, and row-level security limits it to its own rows. It holds key shares, key metadata (public key, curve, threshold), presignatures and provisioning state. The signer encrypts the shares, presignatures and state before writing them; the metadata is not encrypted. S3 backups are optional: a copy of the encrypted shares, shares encrypted to a backup public key we hold, or both (DFNS-ANS-25). The overview component map (p.09) draws it inside the signing zone (DFNS-ONPREM-13). By default it is a separate database hosted in the same Aurora PostgreSQL 16 cluster as the service databases (DFNS-ANS-28).')),
        'skey': (T('signer 키 (signer마다)', 'Signer keys (one per signer)'),
                 T('signer는 Keyshares DB에 쓰는 자기 데이터를 자기 키로 암호화하고, 그 키는 secret backend(AWS-Native는 Secrets Manager, Baseline은 Vault)에 있다(DFNS-ANS-24).\nNitro: PCR8 증명에 묶인 KMS 키가 그 키를 seal한다(DFNS-ANS-24).\n복구: DB와 이 키들이 함께 필요하다(DFNS-ANS-24).',
                   'Each signer encrypts its data in the Keyshares DB with its own key, held in the secret store (Secrets Manager on AWS-Native, Vault on Baseline). With Nitro, a KMS key gated by PCR8 attestation seals it. Recovery needs the database and these keys together (DFNS-ANS-24).')),
        'nitro': (T('Nitro Enclave (선택)', 'Nitro Enclave (optional)'),
                  T('Nitro Enclave MPC signer는 온프렘 제품에 있다(signer v2.22.0)(DFNS-ANS-08).\n조건: PCR8 증명에 묶인 KMS 키와 Secrets Manager로 signer core key를 seal하므로 AWS-Native secret backend가 필요하다(DFNS-ANS-08).\nvalidation gate: 별개 선택 항목이다(DFNS-ANS-17).',
                      'The Nitro Enclave MPC signer is in the on-prem product (signer v2.22.0). The signer core keys are sealed with a KMS key gated by PCR8 attestation and Secrets Manager, so the AWS-Native secrets backend is required (DFNS-ANS-08). It is a separate option from the validation gate (DFNS-ANS-17).')),
        'mtls': (T('signing layer mTLS 인증서', 'Signing-tier mTLS certificates'),
                 T('환경별 private CA와 intermediate CA가 secret backend에 있고, 구성 요소마다 ECDSA P-256 leaf 인증서를 signing layer pod에 넣는다(DFNS-ONPREM-17).\n신원: leaf 인증서의 CN이 구성 요소의 신원이며 TLS handshake에서 검사된다(DFNS-ONPREM-17).',
                   'A per-environment private CA with intermediates lives in the secret store, and an ECDSA P-256 leaf certificate per component is mounted into the signing-tier pods. The leaf CN is the component identity and is enforced at the TLS handshake (DFNS-ONPREM-17).')),
        'gate': (T('validation gate (선택)', 'Validation gate (optional)'),
                 T('signer 설정(gate URL·선택 HMAC·TLS/mTLS)으로 켜는 HTTPS gate.\n동작: 켜면 서명하기 전에 실행되고, MPC 경로에서는 키를 밖으로 내보내는(export) 요청에도 실행된다. HTTP 200만 허용하고 다른 응답이나 연결 실패는 막는다(fail-closed)(DFNS-ANS-04).\n요청 내용: 거래 hash·key ID·작업 종류·공개 키·HD 경로·호출자 context(DFNS-ANS-04).\nHSM 경로: driver 1.3.0부터 지원한다(DFNS-ANS-05).\n호출: 서명 영역 밖에 있고 signer와 HSM driver가 부른다(DFNS-ANS-22).\n배치: 고객이 정한다. signer·driver가 실행되는 곳에서 닿아야 하고, 서명 영역 밖이 기본이다(DFNS-ANS-27).\n가용성: gate를 켠 경로에서는 모든 서명이 gate를 기다리므로 gate 지연이 서명마다 더해지고 gate가 멈추면 서명도 멈춘다. 같은 region·VPC에 replica 2개 이상을 권한다(DFNS-ANS-27).\n인증: 고객 CA의 TLS·mTLS와 선택 공유 secret(signer가 요청 본문에 서명)(DFNS-ANS-27).\nNitro: gate 호스트를 signer 시작 전에 설정해야 하고, 옮기면 signer를 재시작한다(DFNS-ANS-27).\n모델별: 연결형 HSM(A)은 지원, Offline Signer(C)·Thales offline(E)에는 없고, IBM OSO(B)는 개별 계약, Securosys SKA(D)는 설계상 적용이다(DFNS-HSM-08).\n데모 인터페이스: 보안 흐름 데모의 시연 예시다(secret을 넣은 예이고, 받을 release의 설정 이름과는 대조하지 않았다). signer 플래그 --validation-gate-url·--validation-gate-secret, 핸들러로 POST한다. secret을 설정한 시연의 헤더는 x-payload-signature(raw body의 HMAC-SHA256)·x-payload-signature-type이다(secret을 생략했을 때의 헤더는 미확인). 본문은 operation(kind Sign·keyId·messageToSign)과 context(signedContent·userAction·wallet)다. 200 OK가 아니거나 핸들러에 닿지 못하면 signer는 서명하지 않는다(DFNS-FLOW-03).',
                      'An HTTPS gate enabled in the signer configuration (gate URL, optional HMAC, TLS/mTLS). Where enabled, it runs before each signature and, on the MPC path, also before a key is exported. Only HTTP 200 allows the request; any other response or a connection failure blocks it (fail-closed). The request carries the transaction hash, key ID, operation kind, public key, HD path and caller context (DFNS-ANS-04). On the HSM path it is supported from driver 1.3.0 (DFNS-ANS-05). It sits outside the signing zone, and the signers and the HSM driver call it (DFNS-ANS-22). The customer chooses where it runs. It must be reachable from where the signers and the driver run; outside the signing zone is the default. Where it is enabled, every signature waits on it, so its latency adds to each signature and if it goes down signing stops — at least 2 replicas in the same region and VPC are recommended. Authentication is TLS or mTLS with the customer CA, plus an optional shared secret the signer uses to sign the request body. With Nitro, the gate host must be configured before the signers start, and moving it means restarting them (DFNS-ANS-27). By HSM model: supported on the connected HSM (A), none on the Offline Signer (C) or Thales offline (E), by engagement on IBM OSO (B), by design on Securosys SKA (D) (DFNS-HSM-08). Interface in the security flow demo (a demo example with a secret set, not checked against the configuration names of the release we will receive): signer flags --validation-gate-url and --validation-gate-secret; a POST to the handler, where the demo with a secret set shows headers x-payload-signature (HMAC-SHA256 of the raw body) and x-payload-signature-type (headers without a secret are unconfirmed); the body is operation (kind Sign, keyId, messageToSign) and context (signedContent, userAction, wallet). Anything but 200 OK, or an unreachable handler, and the signer does not sign (DFNS-FLOW-03).')),
        'proxy': (T('hsm-proxy', 'hsm-proxy'),
                  T('HSM 경로일 때 클러스터 안에 두는 중계기로, HSM 옆의 driver가 mTLS로 먼저 연결해 오는 곳이다.\n연결: proxy는 이 연결을 받고, HSM 쪽으로 들어가는 연결은 필요 없다(DFNS-ONPREM-13).\n함께 쓰기: MPC와 HSM은 한 배포에서 함께 쓸 수 있다(DFNS-ANS-17).',
                    'On the HSM path, the in-cluster proxy that the driver next to the HSM dials out to over mTLS. The proxy accepts that connection, and no inbound connection to the HSM side is needed (DFNS-ONPREM-13). MPC and HSM can run in the same deployment (DFNS-ANS-17).')),
        'hsmnlb': (T('HSM 전용 NLB', 'Dedicated HSM NLB'),
                   T('Istio ingress NLB와 별도인 전용 NLB로 TLS passthrough다. driver의 egress IP로 제한할 수 있다(DFNS-ANS-19).\n위치: 자료에 없다.', 'A dedicated NLB with TLS passthrough, separate from the Istio ingress NLB; it can be restricted to the drivers\' egress IPs (DFNS-ANS-19). Its placement is not in the materials.')),
        'driver': (T('hsm-driver ×2', 'hsm-driver ×2'),
                   T('HSM 옆에서 도는 연결 프로그램으로 보통 별도 amd64 호스트이며, 클러스터·VPC 밖일 수 있다(DFNS-ONPREM-13).\n운영: driver 2개가 HSM 쌍에서 root wrap key를 함께 쓰고 pull 방식으로 부하를 나눈다(DFNS-ANS-21).',
                     'Connector running next to the HSM, usually on separate amd64 hosts, possibly outside the cluster and VPC (DFNS-ONPREM-13). In production, two drivers share the root wrap key across an HSM pair and share the load on a pull model (DFNS-ANS-21).')),
        'hsm': (T('HSM 쌍 (예: Thales Luna)', 'HSM pair (e.g. Thales Luna)'),
                T('지갑 키는 HSM 안에서 만들어지고, HSM 밖으로 나가지 않는 root wrap key 아래 AES-GCM으로 wrap한 형태로만 keystore DB에 저장된다(DFNS-ONPREM-18).\n서명: secp256k1·Ed25519를 지원한다(DFNS-ONPREM-18).\n복구: root wrap key와 keystore DB가 둘 다 필요하다(DFNS-ANS-09).',
                      'Wallet keys are generated inside the HSM and stored in the keystore DB only as blobs wrapped with AES-GCM under a non-extractable root wrap key that never leaves the HSM; ECDSA secp256k1 and Ed25519 signing are supported (DFNS-ONPREM-18). Recovery needs both the root wrap key and the keystore DB (DFNS-ANS-09).')),
        'keystore': (T('keystore DB', 'Keystore DB'),
                     T('HSM 경로의 wrapped key를 담는 PostgreSQL로, 우리가 운영한다(DFNS-ONPREM-18).\n복구: root wrap key와 이 DB가 둘 다 필요하다(DFNS-ANS-09).\n위치: 자료에 없다.',
                      'PostgreSQL holding the wrapped keys of the HSM path, operated by us (DFNS-ONPREM-18). Recovery needs both the root wrap key and this database (DFNS-ANS-09). Its location is not in the materials.')),
        'offline': (T('Offline Signer (선택)', 'Offline Signer (optional)'),
                    T('AWS 계정 밖에 있고 네트워크 경로가 없다(DFNS-ANS-17).\n흐름: 거버넌스 서명이 붙은 승인 batch를 운영자가 SD 카드로 오프라인 서명 장치에 옮기고, 서명 응답을 가져와 온라인에서 API로 올리면 플랫폼이 검증·브로드캐스트한다(DFNS-OFFLINE-01).\n키 보호: MacBook + YubiHSM 구성은 자산 키를 이중 래핑해 HSM 밖 catalog에 두고 Mac·YubiHSM 논리적 2-of-2다(DFNS-ANS-38). HSM 활성화에는 Macbook 로그인·Touch ID·운영용 YubiKey가 모두 필요하다(DFNS-ANS-39).\n통제: 이 Offline Signer는 단순 proxy가 아니라 서명에 꼭 거치는 통제라고 Dfns가 설명한다(DFNS-ANS-43).\nvalidation gate: Offline Signer(모델 C)·Thales offline(모델 E)에는 HTTP validation gate가 없다(DFNS-HSM-08).\n워크숍 회신: 에어갭 랙형·데스크톱형 둘 다 지원한다(DFNS-ANS-42).\n확인 필요: 랙형 제공 시기와, HSM 서명 소개서 모델 D true air gap(DFNS-HSM-07)·개발 중 작업(DFNS-ANS-37, DFNS-ANS-43)과의 관계.',
                      'Outside the AWS account with no network path (DFNS-ANS-17). An operator carries governance-signed approved batches to the offline signing unit by SD card, brings back the signed response and uploads it online through the API; the platform verifies and broadcasts it (DFNS-OFFLINE-01). The MacBook + YubiHSM setup double-wraps asset keys in a catalog outside the HSM, a logical two-of-two between the Mac and the YubiHSM (DFNS-ANS-38). Activating the HSM requires Macbook login, Touch ID and an operational YubiKey (DFNS-ANS-39). Dfns says this Offline Signer is not just a proxy but a control required to get a signature (DFNS-ANS-43). The Offline Signer (model C) and Thales offline (model E) have no HTTP validation gate (DFNS-HSM-08). The workshop answer says both rack and desktop airgap forms are supported (DFNS-ANS-42); when the rack form is available, and how it relates to the HSM signing overview model D true air gap (DFNS-HSM-07) and the work in development (DFNS-ANS-37, DFNS-ANS-43), needs confirmation.')),
    }
    if idc:
        R.update(idc_roles(T, R))
        for key, (_, (_, why)) in idc_tags(T).items():
            R[key] = (R[key][0], R[key][1] + T('\n소속: ', ' Ownership: ') + why)
    for key, why in dev_items(T, idc).items():
        R[key] = (R[key][0], R[key][1] + T('\n개발 중: ', ' In development: ') + why)
    def tip(k):
        n, r = R[k]
        return f'<title>{esc(n)} — {esc(r)}</title>'
    o = []
    A = o.append
    A(f'<svg viewBox="0 44 1600 786" role="img" aria-label="{T("서명 영역 상세", "Signing zone detail")}">')
    A('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--arrow)"/></marker></defs>')
    # 클러스터 경계
    A(f'<rect class="box-l3" x="16" y="56" width="1180" height="566" rx="10"/><g class="hov">{tip("eks")}<image href="{ic["eks"]}" x="28" y="64" width="30" height="30"/><text class="t-title" x="66" y="84">{esc(R["eks"][0])}</text></g>')
    # 플랫폼 열
    A(f'<rect class="panel" x="36" y="110" width="290" height="420" rx="8"/><text class="t-md" x="50" y="134">{T("플랫폼 (L3) · 위 네 칸은 서명 전 논리 흐름", "Platform (L3) · top four: pre-signing flow")}</text>')
    def item(k, x, y, w, h, l1, l2=None, cls='item', dy=(20, 38)):
        t2 = f'<text class="t-sm" x="{x+12}" y="{y+dy[1]}">{esc(l2)}</text>' if l2 else ''
        A(f'<g class="hov">{tip(k)}<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/><text class="t-md" x="{x+12}" y="{y+dy[0]}">{esc(l1)}</text>{t2}</g>')
    # 보안 흐름 데모 순서(DFNS-FLOW-02): 요청 서명 → 권한 → 정책 → 사전 검사 → 거래 바이트 생성
    c = (16, 31)
    item('uas', 52, 144, 258, 38, R['uas'][0], T('사람은 passkey · 서비스 계정은 자기 키', 'Person: passkey · service account: own key'), dy=c)
    item('authz', 52, 194, 258, 38, R['authz'][0], T('엔드포인트마다 권한 확인', 'Per-endpoint permission check'), dy=c)
    item('policy', 52, 244, 258, 38, R['policy'][0], T('한도·화이트리스트·승인 quorum', 'Limits, whitelist, approval quorum'), dy=c)
    item('screen', 52, 294, 258, 38, R['screen'][0], T('AML·제재·Travel Rule · 온프렘 사용 확인 필요', 'AML, sanctions, Travel Rule · on-prem TBC'), cls='item dashed', dy=c)
    for y0 in (182, 232, 282):
        A(f'<path class="arr" d="M181,{y0} L181,{y0 + 10}"/>')
    A('<path class="arr" d="M181,332 L181,358"/>')
    A(f'<text class="t-sm" x="190" y="349">{T("거래 바이트 생성", "Transaction bytes created")}</text>')
    item('signco', 52, 360, 258, 38, R['signco'][0], T('signing layer를 움직인다', 'Drives the signing tier'), dy=c)
    item('gov', 52, 420, 258, 76, R['gov'][0], T('서명 영역 밖 · amd64·자체 LB', 'Outside signing zone · amd64, own LB'), cls='item dashed')
    A(f'<text class="t-sm" x="64" y="510">{T("engine 서버는 클러스터 안 또는 HSM 옆", "Engine server in cluster or next to HSM")}</text>')
    # 서명 영역
    A(f'<rect class="box-sign" x="350" y="110" width="830" height="462" rx="8"/><text class="t-md" x="366" y="134">{T("서명 영역 (L4) — 키가 있는 곳 · signer와 HSM driver가 먼저 연결한다 (signer는 relay에서 끌어감, driver는 proxy로 연결)", "Signing zone (L4) — where keys live · signers and the HSM driver dial out (pull from the relay / connect to the proxy)")}</text>')
    # MPC 경로
    A(f'<text class="t-sm" x="366" y="160">{T("MPC 경로", "MPC path")}</text>')
    item('relay', 366, 176, 190, 60, R['relay'][0], T('job·protocol round relay', 'Jobs and protocol rounds'))
    A(f'<g class="hov">{tip("signers")}<rect class="item" x="590" y="166" width="574" height="120" rx="6"/><text class="t-md" x="604" y="188">{esc(R["signers"][0])}</text>')
    for i in range(5):
        x = 604 + i * 110
        A(f'<rect class="chip" x="{x}" y="200" width="98" height="44" rx="6"/><text class="t-md" x="{x+12}" y="220">s{i+1}</text><text class="t-sm" x="{x+12}" y="236">{T("key share", "key share")}</text>')
    A(f'<text class="t-sm" x="604" y="264">{T("아무 3개로 서명 · 고정 크기 · 노드마다 여러 인스턴스 가능", "Any 3 sign · fixed size · several instances per node")}</text><text class="t-sm" x="604" y="279">{T("주된 가용성 계층은 3-of-5 (DFNS-ANS-21)", "3-of-5 is the main availability layer (DFNS-ANS-21)")}</text></g>')
    A('<path class="arr" d="M600,212 C580,212 575,206 558,206"/>')
    A('<text class="t-sm" x="562" y="198">pull</text><text class="t-sm" x="562" y="230">mTLS</text>')
    A(f'<g class="hov">{tip("keyshare")}<rect class="item" x="592" y="300" width="288" height="78" rx="6"/><image href="{ic["aurora"]}" x="604" y="314" width="32" height="32"/><text class="t-md" x="644" y="318">Keyshares DB</text><text class="t-sm" x="644" y="335">{T("PostgreSQL · key share", "PostgreSQL · key shares")}</text><text class="t-sm" x="644" y="351">{T("복구: DB와 signer 키가 함께 필요", "Recovery needs DB + signer keys")}</text><text class="t-sm" x="644" y="367">{T("(선택) S3 백업 — 암호화된 key share", "(optional) S3 backup of encrypted shares")}</text></g>')
    A('<path class="arr" d="M760,286 L760,298"/>')
    A(f'<g class="hov">{tip("skey")}<rect class="item" x="940" y="300" width="224" height="62" rx="6"/><text class="t-md" x="952" y="318">{esc(R["skey"][0])}</text><text class="t-sm" x="952" y="335">{T("Secrets Manager(Baseline은 Vault)", "Secrets Manager (Vault on Baseline)")}</text><text class="t-sm" x="952" y="351">{T("Nitro 선택 시 PCR8 KMS 키로 seal", "If Nitro: sealed by PCR8 KMS key")}</text></g>')
    A('<path class="arr" d="M938,331 L880,331"/>')
    A('<path class="arr" d="M1052,286 L1052,298"/>')
    A(f'<text class="t-sm" x="884" y="324">{T("암호화", "encrypts")}</text>')
    A(f'<g class="hov">{tip("nitro")}<rect class="item dashed" x="366" y="386" width="390" height="60" rx="6"/><image href="{ic["nitro"]}" x="378" y="392" width="30" height="30"/><text class="t-md" x="416" y="404">{esc(R["nitro"][0])}</text><text class="t-sm" x="416" y="420">{T("Nitro Enclave signer (v2.22.0)", "Nitro Enclave signer (v2.22.0)")}</text><text class="t-sm" x="416" y="436">{T("PCR8 KMS 키 + Secrets Manager로 seal", "Sealed by PCR8-gated KMS key + Secrets Manager")}</text><image href="{ic["kms"]}" x="690" y="394" width="26" height="26"/><image href="{ic["sm"]}" x="722" y="394" width="26" height="26"/></g>')
    A(f'<g class="hov">{tip("mtls")}<rect class="item" x="774" y="386" width="390" height="60" rx="6"/><text class="t-md" x="788" y="404">{esc(R["mtls"][0])}</text><text class="t-sm" x="788" y="420">{T("환경별 private CA(secret backend) → 구성 요소별 leaf", "Per-environment private CA → per-component leaf")}</text><text class="t-sm" x="788" y="436">{T("CN이 신원 · handshake에서 검사 (DFNS-ONPREM-17)", "CN is identity, checked at handshake (DFNS-ONPREM-17)")}</text></g>')
    # HSM 경로
    A(f'<line x1="366" y1="452" x2="1164" y2="452" class="sep"/><text class="t-sm" x="366" y="474">{T("HSM 경로 — 단독으로도, MPC와 함께도 쓸 수 있다 · driver가 proxy로 먼저 연결하므로 HSM 쪽으로 들어가는 연결은 필요 없다", "HSM path — can run alone or alongside MPC · the driver dials out to the proxy, so no inbound connection to the HSM side is needed")}</text>')
    item('proxy', 366, 490, 220, 60, R['proxy'][0], T('driver가 연결해 오는 곳', 'Where the driver dials in'))
    A(f'<g class="hov">{tip("hsmnlb")}<rect class="item" x="626" y="598" width="330" height="48" rx="6"/><image href="{ic["nlb"]}" x="636" y="605" width="34" height="34"/><text class="t-md" x="678" y="618">{esc(R["hsmnlb"][0])}</text><text class="t-sm" x="678" y="635">{T("TLS passthrough · driver IP로 제한", "TLS passthrough · limit to driver IPs")}</text></g>')
    A('<path class="arr" d="M650,596 C620,570 520,580 500,552"/>')
    # 클러스터 밖 열
    A(f'<rect class="box-ours" x="1216" y="56" width="368" height="566" rx="10"/><text class="t-title" x="1232" y="84">{T("gate·HSM 쪽 구성 요소", "Gate and HSM side")}</text>')
    item('gate', 1232, 110, 336, 96, R['gate'][0], T('HTTPS gate · 200만 허용(fail-closed)', 'HTTPS gate · only 200 allows (fail-closed)'), cls='item dashed')
    A(f'<text class="t-sm" x="1244" y="164">{T("(선택) secret을 두면 본문 HMAC 서명 헤더", "Optional secret: HMAC signature header on the body")}</text><text class="t-sm" x="1244" y="181">{T("서명 전 · MPC는 키 내보내기(export) 전에도", "Before signing · on MPC also before key export")}</text><text class="t-sm" x="1244" y="198">{T("배치는 고객이 정함", "Placement: chosen by the customer")}</text>')
    A('<path class="arr" d="M1164,226 C1200,226 1200,150 1230,150"/>')
    A('<path class="arr" d="M1520,430 L1520,208"/>')
    item('driver', 1232, 430, 336, 60, R['driver'][0], T('amd64 · 클러스터·VPC 밖 가능', 'amd64 · may be outside cluster/VPC'))
    A('<path class="arr" d="M1240,492 C1240,640 1040,622 958,622"/>')
    A(f'<text class="t-sm" x="1000" y="660">{T("driver가 먼저 연결(mTLS)", "Driver dials out (mTLS)")}</text>')
    item('hsm', 1232, 524, 160, 60, R['hsm'][0], T('root wrap key는 HSM 안', 'Root wrap key stays inside'))
    item('keystore', 1408, 524, 160, 60, R['keystore'][0], T('wrapped key · 복구에 필요', 'Wrapped keys'))
    A('<path class="arr" d="M1312,490 L1312,522"/>')
    # Offline Signer
    A(f'<g class="hov">{tip("offline")}<rect class="box-sign dashed" x="1216" y="680" width="368" height="110" rx="8"/><text class="t-md" x="1232" y="704">{esc(R["offline"][0])}</text><text class="t-sm" x="1232" y="724">{T("AWS 계정 밖 · 네트워크 경로 없음", "Outside AWS · no network path")}</text><text class="t-sm" x="1232" y="742">{T("승인 batch를 SD 카드로 옮겨 서명", "Approved batches carried by SD card")}</text><text class="t-sm" x="1232" y="760">{T("응답은 운영자가 API로 올림", "Responses uploaded via API by the operator")}</text></g>')
    # 작업 흐름 화살표: 서명 조정 → relay
    A('<path class="arr" d="M310,379 L348,379"/>')
    A(f'<text class="t-sm" x="236" y="306">{T("① 승인된 작업", "① Approved job")}</text>' if False else '')
    # 흐름 설명
    panel_at = len(o); A('')
    flows = [T('MPC: 정책·User Action Signing 통과 → (선택) validation gate 확인 → 아무 3개 signer가 서명 (DFNS-ANS-04, DFNS-ANS-08)',
               'MPC: pass policy and User Action Signing → (optional) validation gate check → any 3 signers sign (DFNS-ANS-04, DFNS-ANS-08)'),
             T('MPC 연결 방식(서명 순서와 별개): signer가 relay에서 mTLS로 작업을 끌어감 (DFNS-ONPREM-13)',
               'MPC connection (separate from the signing order): signers pull their jobs from the relay over mTLS (DFNS-ONPREM-13)'),
             T('HSM: 정책·User Action Signing 통과 → (선택) validation gate 확인(driver 1.3.0 이상) → 서명 (DFNS-ANS-04, DFNS-ANS-05)',
               'HSM: pass policy and User Action Signing → (optional) validation gate check (driver 1.3.0+) → sign (DFNS-ANS-04, DFNS-ANS-05)'),
             T('HSM 연결 방식(서명 순서와 별개): driver가 proxy로 먼저 연결(mTLS) · driver 2개가 pull 방식으로 부하를 나눔 (DFNS-ONPREM-13, DFNS-ANS-21)',
               'HSM connection (separate from the signing order): the driver dials out to the proxy (mTLS) · two drivers share the load on a pull model (DFNS-ONPREM-13, DFNS-ANS-21)'),
             T('보안 흐름 데모 순서: 요청(대시보드·API·코어뱅킹 모두 같은 API) → intent 서명(사람은 passkey, 서비스 계정은 자기 키) → 권한·인가 → 정책 엔진 → 컴플라이언스 사전 검사 → 거래 바이트 생성 →',
               'Security flow demo order: request (dashboard, API and core banking use the same API) → intent signed (passkey for a person, own key for a service account) → permissions → policy engine → compliance prescreening → transaction bytes →'),
             T('    governance engine 검증(켠 경로) → MPC 또는 HSM(hot·연결 또는 cold·에어갭) 서명(gate를 켠 경로는 서명 직전 gate 확인, 모델 C·E에는 gate 없음) → 온체인 브로드캐스트·감사 기록 (DFNS-FLOW-02, DFNS-FLOW-03, DFNS-HSM-08)',
               '    governance engine check (where enabled) → MPC or HSM signing, hot or cold (gate right before signing where enabled; none on models C, E) → broadcast, audit trail (DFNS-FLOW-02, DFNS-FLOW-03, DFNS-HSM-08)'),
             T('모델 C(MacBook + YubiHSM): 지금은 Dfns 전송 서명·batch 무결성 확인, 운영자 Governance Engine 증명 강제는 목표 2027 (DFNS-OFFLINE-01, DFNS-HSM-08)',
               'Model C (MacBook + YubiHSM): today it checks the Dfns transport signature and batch integrity; enforcing the operator Governance Engine proof is targeted for 2027 (DFNS-OFFLINE-01, DFNS-HSM-08)')]
    y = 730
    for t in flows:
        head, sep, tail = t.partition(' → (')
        if len(t) > 150 and sep:
            A(f'<text class="t-sm" x="32" y="{y}">{esc(head)} →</text><text class="t-sm" x="48" y="{y + 17}">{esc("(" + tail)}</text>')
            y += 40
        else:
            ind = 48 if t.startswith('    ') else 32
            A(f'<text class="t-sm" x="{ind}" y="{y}">{esc(t.strip())}</text>')
            y += 24
    ph = y - 12 - 680
    o[panel_at] = f'<rect class="panel" x="16" y="680" width="1180" height="{ph}" rx="8"/><text class="t-md" x="32" y="704">{T("서명 흐름", "Signing flow")}</text>'
    o[0] = o[0].replace('viewBox="0 44 1600 786"', f'viewBox="0 44 1600 {max(786, 680 + ph + 20 - 44)}"')
    A('</svg>')
    svg = '\n'.join(o)
    if idc:
        svg = idc_svg(svg, T)
    svg = dev_svg(svg, T, idc)
    order = ['eks', 'uas', 'authz', 'policy', 'screen', 'signco', 'gov', 'relay', 'signers', 'keyshare', 'skey', 'nitro', 'mtls', 'gate', 'proxy', 'hsmnlb', 'driver', 'hsm', 'keystore', 'offline']
    rows = ''.join(f'    <tr><td>{esc(R[k][0])}</td><td>{esc(R[k][1]).replace(chr(10), "<br>")}</td></tr>\n' for k in order)
    title = T('Dfns 온프렘 서명 영역 상세', 'Dfns On-Prem Signing Zone Detail')
    other = T('dfns-onprem-infra.html', 'dfns-onprem-infra.en.html')
    tag_css = ("  :root { --tbd:#b45309; --tag-d:#3b5b8c; --tag-d-bg:#e8eef7; --tag-b-bg:#fdecd8; }\n"
               "  @media (prefers-color-scheme: dark) { :root:not([data-theme=\"light\"]) { --tbd:#f0a640; --tag-d:#9db8e0; --tag-d-bg:#1d2633; --tag-b-bg:#33240f; } }\n"
               "  :root[data-theme=\"dark\"] { --tbd:#f0a640; --tag-d:#9db8e0; --tag-d-bg:#1d2633; --tag-b-bg:#33240f; }\n"
               "  .tag rect { stroke-width:1; } svg .tag text { font-size:9.5px; font-weight:700; text-anchor:middle; }\n"
               "  .tag-d rect { fill:var(--tag-d-bg); stroke:var(--tag-d); } svg .tag-d text { fill:var(--tag-d); }\n"
               "  .tag-b rect { fill:var(--tag-b-bg); stroke:var(--tbd); } svg .tag-b text { fill:var(--tbd); }\n"
               "  .tag-c rect { fill:var(--panel); stroke:var(--tbd); stroke-dasharray:3 2; } svg .tag-c text { fill:var(--tbd); }\n"
               "  .tg { display:inline-block; font-style:normal; font-size:11px; font-weight:700; line-height:1; padding:2px 7px; border-radius:8px; border:1px solid; margin-right:6px; }\n"
               "  .tg-d { color:var(--tag-d); background:var(--tag-d-bg); } .tg-b { color:var(--tbd); background:var(--tag-b-bg); } .tg-c { color:var(--tbd); border-style:dashed; }\n") if idc else ''
    legend_tag = ('  <div class="legend">\n'
                  f'    <span><i class="tg tg-d">{T("Dfns 제공", "Dfns-provided")}</i>{T("설치 묶음에 든 Dfns 소프트웨어", "Dfns software in the install bundle")}</span>\n'
                  f'    <span><i class="tg tg-b">{T("은행 준비", "Bank-provided")}</i>{T("은행이 준비·운영", "Prepared and run by the bank")}</span>\n'
                  f'    <span><i class="tg tg-c">{T("확인 필요", "To confirm")}</i>{T("누가 준비하는지·온프렘에서 쓸 수 있는지 자료에 없음", "Who provides it, or whether it works on-prem, is not in the materials")}</span>\n'
                  '  </div>\n') if idc else ''
    dev_css = ("  :root { --tag-n:#1f7a4a; --tag-n-bg:#e2f3e9; }\n"
               "  @media (prefers-color-scheme: dark) { :root:not([data-theme=\"light\"]) { --tag-n:#6fd19a; --tag-n-bg:#15291d; } }\n"
               "  :root[data-theme=\"dark\"] { --tag-n:#6fd19a; --tag-n-bg:#15291d; }\n"
               "  svg .tag text { font-size:9.5px; font-weight:700; text-anchor:middle; }\n"
               "  .tag-n rect { fill:var(--tag-n-bg); stroke:var(--tag-n); stroke-width:1.4; } svg .tag-n text { fill:var(--tag-n); }\n"
               "  .tgn { display:inline-block; font-style:normal; font-size:11px; font-weight:700; line-height:1; padding:2px 7px; border-radius:8px; border:1.5px solid; margin-right:6px; color:var(--tag-n); background:var(--tag-n-bg); }\n")
    tag_css += dev_css
    legend_dev = f'    <span><i class="tgn">{T("기능 개발 중", "Feature in development")}</i>{T("꼬리표: Dfns가 개발 중·목표라고 한 대표 기능(다른 계획도 있을 수 있음), 칸이 가리키는 구성 요소 자체는 개발 중이 아님", "Tag: a main feature Dfns says is in development or targeted (there may be other plans); the component itself is not in development")}</span>\n'
    legend_na = ('    <span><i class="sw" style="background:var(--bg);border-color:var(--line)"></i>' + T("바탕색 칸: IDC에서 쓸 수 없음(Nitro)", "Shaded box: not available in the bank data center (Nitro)") + '</span>\n') if idc else ''
    if idc:
        h1 = T('Dfns 온프렘(은행 IDC · Baseline) 서명 영역 상세', 'Dfns On-Prem (Bank Data Center · Baseline) Signing Zone Detail')
        sub = T('IDC 인프라 구성도(dfns-onprem-infra-idc.html)의 서명 영역을 펼친 그림이다. AWS판(dfns-onprem-signing.html)에서 바뀐 자리는 IDC 정리 문서를 따른다. 요소에 마우스를 올리면 역할과 근거가 보인다.',
                'An expanded view of the signing zone in the bank data center infrastructure diagram (dfns-onprem-infra-idc.html, Korean only). Places that differ from the AWS version (dfns-onprem-signing.en.html) follow the IDC design note. Hover over an element to see its role and source.')
        sources = T('근거: DFNS-ONPREM-13(relay·signer·Keyshares·hsm-proxy·driver), DFNS-ANS-08(3-of-5, Nitro는 AWS-Native secret backend 필요), DFNS-ANS-34·DFNS-ANS-35(AWS와 무관한 배포, 키트는 기반 인프라를 만들지 않음·외부 관리 구성 요소 지정), DFNS-ONPREM-19(Baseline Vault·PostgreSQL 비밀번호), DFNS-ANS-24(signer 키), DFNS-ANS-25(Keyshares DB 백업), DFNS-ONPREM-17(signing layer mTLS), DFNS-ANS-04·DFNS-ANS-05·DFNS-ANS-22·DFNS-ANS-27·DFNS-HSM-08(validation gate), DFNS-ANS-17(MPC·HSM 병행, Offline Signer), DFNS-ANS-19(전용 NLB·governance engine — AWS판 회신), DFNS-ANS-21(signing layer 이중화), DFNS-ONPREM-18·DFNS-HSM-01·DFNS-HSM-04·DFNS-HSM-05·DFNS-HSM-06·DFNS-ANS-03·DFNS-ANS-36·DFNS-ANS-09(HSM 후보·저장 방식·복구), DFNS-ONPREM-07·DFNS-PROP-02·DFNS-ANS-12·DFNS-ANS-41(Governance Engine, TDX), DFNS-OFFLINE-01·DFNS-ANS-38·DFNS-ANS-39·DFNS-ANS-42·DFNS-ANS-43(Offline Signer), DFNS-ANS-12·DFNS-ANS-36·DFNS-ANS-37·DFNS-HSM-05·DFNS-HSM-07·DFNS-HSM-08·DFNS-PROP-02(개발 중 항목, IBM OSO HD는 HSM 서명 소개서 p.08), DFNS-FLOW-02·DFNS-FLOW-03(보안 흐름 데모: passkey·권한·정책·사전 검사·바이트 생성 순서, validation gate 인터페이스), DFNS-ONPREM-15(외부 연동 목록).',
                    'Sources: DFNS-ONPREM-13 (relay, signers, Keyshares, hsm-proxy, driver), DFNS-ANS-08 (3-of-5; Nitro needs the AWS-Native secrets backend), DFNS-ANS-34, DFNS-ANS-35 (deployment independent of AWS; the kit does not provision infrastructure and can point to externally managed components), DFNS-ONPREM-19 (Baseline Vault, PostgreSQL password auth), DFNS-ANS-24 (signer keys), DFNS-ANS-25 (Keyshares DB backup), DFNS-ONPREM-17 (signing-tier mTLS), DFNS-ANS-04, DFNS-ANS-05, DFNS-ANS-22, DFNS-ANS-27, DFNS-HSM-08 (validation gate), DFNS-ANS-17 (MPC with HSM, Offline Signer), DFNS-ANS-19 (dedicated NLB, governance engine — AWS answer), DFNS-ANS-21 (signing-tier redundancy), DFNS-ONPREM-18, DFNS-HSM-01, DFNS-HSM-04, DFNS-HSM-05, DFNS-HSM-06, DFNS-ANS-03, DFNS-ANS-36, DFNS-ANS-09 (HSM candidates, storage modes, recovery), DFNS-ONPREM-07, DFNS-PROP-02, DFNS-ANS-12, DFNS-ANS-41 (Governance Engine, TDX), DFNS-OFFLINE-01, DFNS-ANS-38, DFNS-ANS-39, DFNS-ANS-42, DFNS-ANS-43 (Offline Signer), DFNS-ANS-12, DFNS-ANS-36, DFNS-ANS-37, DFNS-HSM-05, DFNS-HSM-07, DFNS-HSM-08, DFNS-PROP-02 (in-development items; IBM OSO HD from the HSM signing overview p.08), DFNS-FLOW-02, DFNS-FLOW-03 (security flow demo: passkey, permissions, policy, prescreening and byte-creation order; validation gate interface), DFNS-ONPREM-15 (external integration list).')
    else:
        h1 = T("Dfns 온프렘(AWS-Native) 서명 영역 상세", "Dfns On-Prem (AWS-Native) Signing Zone Detail")
        sub = T("인프라 구성도(" + other + ")의 서명 영역을 펼친 그림이다. 은행 IDC판은 dfns-onprem-signing-idc.html이다. 요소에 마우스를 올리면 역할과 근거가 보인다.", "An expanded view of the signing zone in the infrastructure diagram (" + other + "). The bank data center version is dfns-onprem-signing-idc.en.html. Hover over an element to see its role and source.")
        sources = T("근거: DFNS-ONPREM-13(relay·signer·Keyshares·hsm-proxy·driver), DFNS-ANS-08(3-of-5·Nitro seal), DFNS-ANS-17(MPC·HSM 병행, Nitro·gate 별개, Offline Signer 위치), DFNS-ANS-04·DFNS-ANS-05(validation gate), DFNS-ANS-09·DFNS-ANS-10(백업·복구), DFNS-ANS-19(HSM 전용 NLB, governance engine 위치, NLB→Istio gateway 사설 서브넷), DFNS-ONPREM-07·DFNS-ONPREM-14, DFNS-OFFLINE-01, DFNS-ANS-38·DFNS-ANS-39·DFNS-ANS-42·DFNS-ANS-43·DFNS-HSM-08(Offline Signer 툴팁 — 워크숍 후속 회신), DFNS-ANS-21(MPC signing layer 고정 크기·노드별 여러 인스턴스·3개 가용 영역 분산, driver 2개와 HSM 쌍 — 고정 크기는 MPC 그룹에 대한 설명이라 HSM 경로에는 붙이지 않았다), DFNS-ONPREM-17(signing layer mTLS 인증서), DFNS-ONPREM-18(HSM 키 생성·wrapped key 저장), DFNS-ANS-22(gate 위치·호출자, HSM 단독), DFNS-ANS-27(gate 배치·운영 조건), DFNS-ANS-24(signer 키), DFNS-ANS-25(Keyshares DB 스펙), DFNS-ANS-28(Keyshares DB의 Aurora 클러스터 공유), DFNS-ANS-12·DFNS-ANS-36·DFNS-ANS-37·DFNS-HSM-05·DFNS-HSM-07·DFNS-HSM-08·DFNS-PROP-02(개발 중 항목, IBM OSO HD는 HSM 서명 소개서 p.08), DFNS-FLOW-02·DFNS-FLOW-03(보안 흐름 데모: passkey·권한·정책·사전 검사·바이트 생성 순서, validation gate 인터페이스), DFNS-ONPREM-15(외부 연동 목록). 노드·DB·메시지 통로 규모는 인프라 구성도(dfns-onprem-infra.html)의 참조 배포 기본 규모 표에 있다.",
                                                  "Sources: DFNS-ONPREM-13 (relay, signers, Keyshares, hsm-proxy, driver), DFNS-ANS-08 (3-of-5, Nitro sealing), DFNS-ANS-17 (MPC with HSM, Nitro and gate separate, Offline Signer placement), DFNS-ANS-04, DFNS-ANS-05 (validation gate), DFNS-ANS-09, DFNS-ANS-10 (backup and recovery), DFNS-ANS-19 (dedicated HSM NLB, governance engine placement, NLB to Istio gateway in private subnets), DFNS-ONPREM-07, DFNS-ONPREM-14, DFNS-OFFLINE-01, DFNS-ANS-38, DFNS-ANS-39, DFNS-ANS-42, DFNS-ANS-43, DFNS-HSM-08 (Offline Signer tooltip — workshop follow-up answer), DFNS-ANS-21 (fixed-size MPC signing tier, several instances per node, spread over 3 AZs; two drivers with an HSM pair — the fixed size describes the MPC group, so it is not applied to the HSM path), DFNS-ONPREM-17 (signing-tier mTLS certificates), DFNS-ONPREM-18 (HSM key generation and wrapped-key storage), DFNS-ANS-22 (gate placement and callers, HSM alone), DFNS-ANS-27 (gate placement and operating conditions), DFNS-ANS-24 (signer keys), DFNS-ANS-25 (Keyshares DB spec), DFNS-ANS-28 (Keyshares DB sharing the Aurora cluster), DFNS-ANS-12, DFNS-ANS-36, DFNS-ANS-37, DFNS-HSM-05, DFNS-HSM-07, DFNS-HSM-08, DFNS-PROP-02 (in-development items; IBM OSO HD from the HSM signing overview p.08), DFNS-FLOW-02, DFNS-FLOW-03 (security flow demo: passkey, permissions, policy, prescreening and byte-creation order; validation gate interface), DFNS-ONPREM-15 (external integration list). Node, database and messaging sizes are in the reference deployment sizing table of the infrastructure diagram (dfns-onprem-infra.en.html).")
    page = f'''<!doctype html>
<html lang="{lang}" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<!-- 벤더 자료(NDA)를 바탕으로 한 서명 영역 상세. 생성: docs/vendor/diagrams/tools/gen_signing.py (HTML을 손으로 고치지 않는다) -->
<style>
  :root {{ --bg:#f7f7f5; --panel:#ffffff; --ink:#1d1d1f; --muted:#5b5b61; --line:#8a8a92; --l3:#eef4ea; --l3-b:#6f9a5b; --sign:#f1ecf7; --sign-b:#7b5ea7; --ours:#fdf1e7; --ours-b:#c07a3a; --arrow:#3d3d45; --chip:#ffffff; }}
  @media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#161618; --panel:#1f1f22; --ink:#ececef; --muted:#a4a4ab; --line:#6c6c74; --l3:#1d2a1b; --l3-b:#86b46f; --sign:#261f31; --sign-b:#a488d1; --ours:#2e2116; --ours-b:#d99456; --arrow:#cfcfd6; --chip:#2a2a2e; }} }}
  :root[data-theme="dark"] {{ --bg:#161618; --panel:#1f1f22; --ink:#ececef; --muted:#a4a4ab; --line:#6c6c74; --l3:#1d2a1b; --l3-b:#86b46f; --sign:#261f31; --sign-b:#a488d1; --ours:#2e2116; --ours-b:#d99456; --arrow:#cfcfd6; --chip:#2a2a2e; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font:14px/1.5 -apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif; }}
  main {{ max-width:1640px; margin:0 auto; padding:20px 16px 48px; position:relative; }}
  h1 {{ font-size:22px; margin:0 0 4px; }} h2 {{ font-size:16px; margin:24px 0 8px; }}
  .sub {{ color:var(--muted); margin:0 0 12px; }}
  .wrap {{ overflow-x:auto; background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:8px; }}
  svg {{ display:block; width:100%; min-width:1100px; height:auto; }}
  svg text {{ fill:var(--ink); font-family:inherit; }}
  .t-title {{ font-size:15px; font-weight:700; }} .t-md {{ font-size:12.5px; }} .t-sm {{ font-size:11.5px; fill:var(--muted); }}
  .box-l3 {{ fill:var(--l3); stroke:var(--l3-b); stroke-width:1.2; }}
  .box-sign {{ fill:var(--sign); stroke:var(--sign-b); stroke-width:2; }}
  .box-ours {{ fill:var(--ours); stroke:var(--ours-b); stroke-width:1.5; }}
  .panel {{ fill:var(--bg); stroke:var(--line); stroke-width:1; }}
  .item {{ fill:var(--panel); stroke:var(--line); stroke-width:0.8; }} .item.dashed, .box-sign.dashed {{ stroke-dasharray:5 4; }}
  .chip {{ fill:var(--chip); stroke:var(--sign-b); stroke-width:1; }}
  .sep {{ stroke:var(--sign-b); stroke-width:1; stroke-dasharray:3 4; }}
  .arr {{ stroke:var(--arrow); stroke-width:1.6; fill:none; marker-end:url(#ah); }}
  .hov:hover .item, .hov:hover rect {{ stroke:var(--ink); stroke-width:1.6; }}
  .legend {{ display:flex; flex-wrap:wrap; gap:8px 18px; margin:12px 2px 0; color:var(--muted); font-size:13px; }}
  .sw {{ display:inline-block; width:14px; height:14px; border-radius:3px; vertical-align:-2px; margin-right:6px; border:1.5px solid; }}
  table {{ border-collapse:collapse; width:100%; font-size:13px; }} th, td {{ border-top:1px solid var(--line); padding:6px 8px; text-align:left; vertical-align:top; }} th {{ color:var(--muted); font-weight:600; white-space:nowrap; }} td:first-child {{ white-space:nowrap; }}
  .theme {{ position:absolute; top:20px; right:16px; font-size:13px; color:var(--muted); }}
  .theme button {{ font:inherit; margin-left:4px; padding:3px 10px; border:1px solid var(--line); border-radius:6px; background:var(--panel); color:var(--ink); cursor:pointer; }}
  .theme button[aria-pressed="true"] {{ background:var(--ink); color:var(--bg); }}
  .tip {{ position:fixed; z-index:10; max-width:440px; padding:8px 10px; border-radius:8px; background:var(--ink); color:var(--bg); font-size:12.5px; line-height:1.5; pointer-events:none; box-shadow:0 4px 14px rgba(0,0,0,.25); display:none; }}
  svg g[data-tip] {{ cursor:help; }}
{tag_css}</style>
</head>
<body>
<main>
  <div class="theme">{T("화면", "Theme")} <button type="button" data-t="auto">{T("자동", "Auto")}</button><button type="button" data-t="light">{T("라이트", "Light")}</button><button type="button" data-t="dark">{T("다크", "Dark")}</button></div>
  <h1>{h1}</h1>
  <p class="sub">{sub}</p>
  <div class="wrap">
{svg}
  </div>
  <div class="legend">
    <span><i class="sw" style="background:var(--l3);border-color:var(--l3-b)"></i>{T("Kubernetes 클러스터(은행 준비)", "Kubernetes cluster (bank-provided)") if idc else T("EKS 클러스터", "EKS cluster")}</span>
    <span><i class="sw" style="background:var(--sign);border-color:var(--sign-b)"></i>{T("서명 영역(키가 있는 곳)", "Signing zone (where keys live)")}</span>
    <span><i class="sw" style="background:var(--ours);border-color:var(--ours-b)"></i>{T("gate·HSM 쪽 구성 요소", "Gate and HSM side")}</span>
    <span><i class="sw" style="border-color:var(--line);border-style:dashed"></i>{T("점선 테두리: 선택 항목", "Dashed border: optional")}</span>
{legend_dev}{legend_na}    <span>{T("오른쪽 칸(driver·HSM·keystore DB)과 전용 로드 밸런서의 위치는 자료에 없음 · 망 구역·서버 배치는 자료에 없어 그리지 않음 · validation gate 배치는 고객이 정함", "Placement of the right column (driver, HSM, keystore DB) and the dedicated load balancer is not in the materials · network zones and server placement are not in the materials and are not drawn · the customer chooses where the validation gate runs") if idc else T("오른쪽 칸(driver·HSM·keystore DB)과 HSM 전용 NLB의 위치는 자료에 없음 · validation gate 배치는 고객이 정함", "Placement of the right column (driver, HSM, keystore DB) and the dedicated HSM NLB is not in the materials · the customer chooses where the validation gate runs")}</span>
  </div>
{legend_tag}  <h2>{T("구성 요소 역할", "Component roles")}</h2>
  <table>
    <tr><th>{T("구성 요소", "Component")}</th><th>{T("역할", "Role")}</th></tr>
{rows}  </table>
  <p class="sub" style="margin-top:10px">{sources}</p>
</main>
'''
    infra = open(D + ('/dfns-onprem-infra.html' if ko else '/dfns-onprem-infra.en.html')).read()
    scripts = infra[infra.index('<script>', infra.index('</table>')):]
    out = page + scripts
    f = D + '/dfns-onprem-signing' + ('-idc' if idc else '') + ('.html' if ko else '.en.html')
    open(f, 'w').write(out)
    spec = importlib.util.spec_from_file_location('sec', SP + '/add_sec_mark.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.mark(f)
    spec = importlib.util.spec_from_file_location('nav', SP + '/add_nav.py'); n = importlib.util.module_from_spec(spec); spec.loader.exec_module(n)
    n.add(f)
    return f

for idc in (False, True):
    for lang in ('ko', 'en'):
        print(build(lang, idc))
