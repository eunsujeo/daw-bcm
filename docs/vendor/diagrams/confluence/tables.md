## Dfns 온프렘(AWS-Native) 인프라 구성도 (dfns-onprem-infra.png)

아직 정하지 않은 부분(BCM 배포 위치, BCM과 Dfns 사이의 연결 방식, 노드 요구 조건, DR)은 넣지 않았다.

### 참조 배포 기본 규모

| 자원 | 기본 구성 | 확장·범위 |
|---|---|---|
| EKS 앱 계층 | m7g.large(2 vCPU / 8 GiB, Graviton) 8대, on-demand | 2~10대 |
| MPC 서명 계층 | signer 5개(각 약 1 vCPU / 256 MiB 요청)와 relay, m7g.large 약 3대 추가 | — |
| Nitro 선택 시 | 서명 계층 대신 enclave를 켠 m6g.xlarge 5대 | — |
| HSM 선택 시 | hsm-driver·governance engine용 amd64 노드 그룹 | 사양·대수는 회신에 없음 |
| Aurora PostgreSQL 16 | 공유 클러스터 1개, 인스턴스 2개(writer + reader). 모든 서비스 DB와 Keyshares DB(별도 DB)를 담는다 | 각 Serverless v2 0.5~16 ACU |
| MSK | kafka.m7g.large 3대(AZ마다 1대), 브로커당 저장소 100 GB | 1,000 GB까지 자동 확장 |
| ElastiCache | Serverless | 데이터 1 GB·1,000 ECPU/s 상한 |
| 기타 | t4g.small SSM bastion, NAT gateway, NLB, Secrets Manager, KMS | — |

Dfns 회신(2026-10-06) 기준 대략 수치다. 기본값이고 모두 조정 가능하며, 실제 사용량은 주로 거래량과 운영하는 지갑 수에 따른다(DFNS-ANS-28).

### 구성 요소 역할

| 구성 요소 | 역할 |
|---|---|
| Offline Signer | (선택) 서명 방식의 하나로, AWS 계정 밖에 있고 네트워크 경로가 없다(DFNS-ANS-17). Dfns가 정책으로 승인한 요청을 거버넌스 서명과 함께 묶으면, 운영자가 SD 카드로 오프라인 서명 장치(데스크톱 Mac + YubiHSM 또는 랙 HSM Controller + 고객 HSM)에 옮기고 장치의 증명된 응답을 가져온다. 하드웨어와 키는 우리가 보유한다. 운영자가 가져온 서명 응답을 온라인에서 API로 플랫폼에 올리면 플랫폼이 검증·브로드캐스트한다 — batch 하나가 에어갭을 두 번 건넌다(DFNS-OFFLINE-01). |
| BCM | 수탁 지갑의 온체인 자산 이동을 한곳에서 처리하는 서비스. Java SDK로 Dfns API를 불러 지갑을 만들고 출금을 요청하며, 웹훅으로 입금·확정 알림을 받는다. Dfns API를 부를 때 쓰는 계정 토큰·서명 키와 웹훅 확인용 비밀값을 보관한다. |
| Route 53 | Dfns API 주소(도메인)를 관리하는 DNS. 인증서를 발급받을 때 도메인 소유 확인도 여기서 한다. |
| ACM | 밖에서 들어오는 HTTPS 연결에 쓰는 인증서를 발급한다. |
| CloudFront + WAF | (선택) 밖에서 오는 요청을 먼저 받아 캐시하고(CDN), 나쁜 요청을 걸러 낸다(웹 방화벽). |
| NLB | 밖에서 들어온 요청을 클러스터 입구(Istio ingress gateway)로 넘기는 로드 밸런서. TLS는 이 NLB에서 끝나고, NLB에서 Istio gateway까지는 사설 서브넷 안의 평문 HTTP다. 서비스 사이는 메시 안에서 mTLS로 통신한다. 기본은 인터넷 공개(internet-facing)이고 internal로 바꿀 수 있다(DFNS-ANS-19). |
| Amazon EKS | Dfns 서비스와 서명 계층이 컨테이너로 도는 Kubernetes 클러스터. 앱 계층 이미지는 arm64다(DFNS-ONPREM-14). hsm-driver는 보통 별도 amd64 호스트이고(DFNS-ONPREM-13), governance engine은 amd64 노드가 필요하다(DFNS-ANS-19). |
| Istio ingress gateway | 클러스터로 들어오는 요청의 입구. 클러스터 안 서비스끼리는 서로 인증서를 확인하고 암호화해서 통신한다. NLB에서 여기까지는 사설 서브넷 안의 평문 HTTP다(DFNS-ANS-19). |
| 인증 · 권한 | 인증과 조직·사용자 수명 주기(WebAuthn passkey 기반), 권한을 맡는다. |
| 지갑 · 전송 | 지갑 생성·관리, 전송(출금), 거래 전송(브로드캐스트)을 맡는다. |
| 서명 조정 | 서명 계층을 움직이는 서비스(signer coordination). |
| 정책(승인) | 출금 승인·컴플라이언스 규칙. 거래는 여기서 승인된 뒤에 서명으로 넘어간다. |
| 블록체인 연동 | 여러 체인의 거래 만들기, 수수료 계산, 네트워크 정보를 맡는다(blockchain integrations). 거래 브로드캐스트는 이 플랫폼 서비스가 한다(DFNS-ANS-22). |
| 블록체인 인덱싱 | 블록을 수집하고(block ingest) 거래를 확정한다(transaction finalization)(DFNS-ONPREM-05). 공개 문서 기준으로는 거래가 블록에 포함된 뒤 네트워크별 Confirmation Delay(Ethereum 12블록, Base 10블록)가 지나면 확정 이벤트가 나온다(DFNS-CONF-01 — 공개 문서 기준, 온프렘 release의 같은 동작은 회신으로 확인하지 않음). |
| 웹훅 | 입금·확정 같은 이벤트를 고객 시스템(BCM)으로 보내 준다. 서비스 사이의 이벤트는 Kafka로 주고받는다. |
| admin · aliases | admin과 aliases 서비스. 벤더 자료에는 이름만 있고 기능 설명은 없다. |
| 시세 · metrics | market data와 metrics 서비스. 벤더 자료에는 이름만 있다. 외부 시세 API 연동(수수료 추정·시세·스테이킹 데이터, 선택)은 외부 연동 칸에 따로 적었다(DFNS-ONPREM-15). |
| 대시보드 2개 | 사용자용(end-user)과 운영자용(staff·operator) 관리 화면. |
| 초기화 작업 2개 | DB 구조 반영(schema migration)과, 발급 키(issuer key)와 첫 운영 조직을 만드는 1회성 초기 설정(bootstrap). |
| MPC signer | 개인 키를 조각으로 나눠 signer가 하나씩 갖는다. 기본은 signer 5개·3-of-5이고 다른 구성은 협의로 지원한다. signer는 relay에서 mTLS로 작업을 끌어간다(DFNS-ONPREM-13). 아무 3개로 서명한다(DFNS-ANS-08). signer는 서명만 플랫폼에 돌려주고, 우리 노드나 체인에 연결하지 않는다(DFNS-ANS-22). |
| delivery relay | signer들이 서명 작업을 가져가는 중계 서비스. signer는 밖에서 들어오는 연결을 받지 않고 relay에서 mTLS로 작업을 끌어간다. |
| Keyshares DB | MPC 키 조각을 담는 PostgreSQL DB로, MPC signer 클러스터 하나에 DB 하나다. signer마다 자기 DB 사용자로 접속하고 Row-level security로 자기 행만 본다. 담는 것은 키 조각, 키 메타데이터(공개 키·curve·threshold), presignature, 프로비저닝 상태다. 키 조각·presignature·상태는 signer가 암호화해 쓰고, 메타데이터는 암호화하지 않는다(DFNS-ANS-25). signer는 자기 키로 암호화하고 그 키는 비밀 저장소에 있으며, 복구에는 DB와 이 키들이 함께 필요하다(DFNS-ANS-24). 개요 구성도(p.09)는 서명 영역 안에 그린다(DFNS-ONPREM-13). 기본 구성에서는 별도 DB로, 서비스 DB들과 같은 Aurora PostgreSQL 16 클러스터에 올라간다(DFNS-ANS-28). |
| Nitro Enclave | (선택) signer를 Nitro Enclave 안에서 실행한다. signer 키를 AWS KMS와 Secrets Manager로 봉인하므로, 비밀값 저장소를 Vault가 아니라 AWS(Secrets Manager·KMS)로 고른 경우에만 쓸 수 있다(DFNS-ANS-08). |
| validation gate | (선택) 서명 직전의 관문. gate URL(선택 HMAC·TLS/mTLS)로 설정하며, HTTP 200만 허용하고 다른 응답이나 연결 실패는 막는다(fail-closed). platform policy engine과 User Action Signing이 그 앞에서 먼저 통과해야 한다. 서명하기 전에 실행되고, MPC 경로에서는 키를 밖으로 내보내는(export) 요청에도 실행된다(DFNS-ANS-04). 서명 영역 밖에 있고 signer와 HSM driver가 부른다(DFNS-ANS-22). 배치는 고객이 정한다. signer·driver가 실행되는 곳에서 닿아야 하고, 서명 영역 밖이 기본이다. 모든 서명이 gate를 기다리므로 gate 지연이 서명마다 더해지고 gate가 멈추면 서명도 멈춘다 — 같은 region·VPC에 replica 2개 이상을 권한다. 인증은 고객 CA의 TLS·mTLS와 선택 공유 비밀값(signer가 요청 본문에 서명)이다. Nitro에서는 gate 호스트를 signer 시작 전에 설정해야 하고, 옮기면 signer를 재시작한다(DFNS-ANS-27). |
| governance engine | (선택) Dfns가 제공하는 위·변조 검증 구성 요소. 사용자·credential·권한 같은 통제 대상 데이터를 Merkle tree로 관리하고, 서명 요청마다 요청자의 신원·권한이 조작되지 않았다는 증명을 확인한 뒤에만 서명을 허락한다(DFNS-ONPREM-07). 정책·한도는 아직 다루지 않는다(2026년 말 목표, DFNS-ANS-12). 서명 영역 안에 있지 않다 — proxy는 API 서비스 옆에서, engine 서버는 클러스터 안이나 HSM 옆에서 돌며, amd64 노드와 자체 로드 밸런서가 필요하다(DFNS-ANS-19). |
| HSM 경로 | 단독으로도, MPC와 함께도 쓸 수 있는 서명 방식이다(DFNS-ANS-22, DFNS-ANS-17). 지갑 키는 HSM(예: Thales Luna) 안에서 만들어지고, 감싼 형태로만 keystore DB에 저장된다(DFNS-ONPREM-18). HSM 옆의 연결 프로그램(hsm-driver)이 클러스터 안 hsm-proxy로 먼저 연결하므로 HSM 쪽으로 들어오는 연결이 필요 없다(DFNS-ONPREM-13). 복구에는 HSM의 root wrap key와 keystore DB가 둘 다 필요하다(DFNS-ANS-09). driver는 Istio ingress NLB와 별도인 전용 NLB(TLS passthrough)로 연결하며, 그 NLB는 driver의 egress IP로 제한할 수 있다(DFNS-ANS-19). |
| hsm-proxy | HSM 경로일 때 클러스터 안에 두는 중계기. HSM 옆의 hsm-driver가 mTLS로 먼저 연결해 오고 proxy가 그 연결을 받는다. HSM 쪽으로 들어오는 연결이 필요 없다(DFNS-ONPREM-13). |
| Aurora PostgreSQL | 서비스마다 따로 쓰는 DB 9개(인증, 지갑, 키 저장, 정책 등). 서울 리전 안 여러 가용 영역에 나눠 둔다. |
| Amazon MSK | 서비스끼리 이벤트를 주고받는 메시지 통로(Kafka). 인덱서와 주기 작업이 여기서 이벤트를 받는다. |
| ElastiCache | 자주 쓰는 데이터를 잠시 담아 두는 캐시(Redis). |
| Systems Manager | 운영자가 서버에 들어갈 때 쓰는 접속 경로. 밖으로 포트를 열지 않는다. |
| Secrets Manager | 서비스가 쓰는 비밀값(비밀번호·키 등)을 보관한다. 서비스는 자기 AWS 권한으로 직접 꺼내 읽는다. |
| AWS KMS | 비밀값을 암호화하는 데 쓰는 키를 관리한다. |
| AWS IAM | 서비스마다 AWS 권한(역할)을 준다. 그래서 Kafka·DB·캐시에 고정 비밀번호 없이 접속한다. |
| Vault (대안) | Baseline 비밀 백엔드는 HashiCorp Vault 기반이다(DFNS-ONPREM-03). Vault는 EKS 안에서 돈다(DFNS-ANS-19). 비밀 백엔드는 day 0에 고정되며 이후 전환할 수 없다(DFNS-ONPREM-03). |
| NAT gateway | 기본은 NAT gateway 하나를 3개 가용 영역이 함께 쓴다. VPC 밖으로 나가는 통신이 모두 여기를 지난다 — 메일, 컨테이너 이미지 받기(registry pull), AWS API 호출(VPC endpoint를 켜지 않으면), 노드가 VPC 밖이면 RPC(DFNS-ANS-19). |
| Amazon S3 | Terraform 상태를 보관한다(버전 관리, KMS 암호화 bucket — 서명 계층 상태에는 전용 KMS 키를 권한다). MPC를 쓸 때 고를 수 있는 우리 보관 암호화 백업(키 조각을 우리가 가진 공개키로 한 번 더 암호화해 버전 관리 bucket에 씀)도 여기 둔다. 이 백업으로는 Dfns 없이 복구할 수 있다. |
| 컨테이너 저장소 | Dfns 이미지를 두는 우리 컨테이너 저장소(registry). 이미지 받는 방식은 세 채널 중 하나다 — 제공 스크립트로 오프라인 OCI tarball 넣기, 우리 저장소로 복제(replication), Dfns 제공 registry 자격 증명으로 받기(pull-through). 문서는 망이 분리된 운영 환경에 오프라인 방식을 권한다(DFNS-ONPREM-12). |
| Ethereum Sepolia 노드 | Dfns가 블록을 읽고 서명된 거래를 보내는 Ethereum 노드. 실행 프로그램과 합의 프로그램을 함께 돌려야 한다. |
| Base Sepolia 노드 | Base 네트워크 노드. Base는 Ethereum 위에서 도는 네트워크라서 Ethereum(Sepolia) 노드 주소도 함께 쓴다. |
| Solana Devnet 노드 | Dfns가 블록을 읽고 서명된 거래를 보내는 Solana 노드. |
| Tron Nile 노드 | Dfns가 블록을 읽고 서명된 거래를 보내는 Tron 노드. |
| 메일 | 가입·복구·로그인 메일을 보낸다. 사실상 필수이며, 우리 메일 릴레이(STARTTLS·TLS)나 SendGrid를 쓴다. 메일이 준비되기 전에 온보딩하는 비상 절차가 문서화되어 있다. |
| 관측 수집기 | Dfns 서비스는 JSON 로그와 OTLP 트레이스를 내보내고, Prometheus·Grafana는 들어 있지 않다(DFNS-ONPREM-15). 신호별로는 trace와 metric을 OTLP로 우리 수집기에 보내고, 로그는 컨테이너 stdout으로 나간다(DFNS-ANS-19). |
| OIDC | (선택) 우리 인증 시스템(IdP)으로 로그인하게 한다. OIDC를 강제한 조직은 가입 메일 없이 온보딩한다. 배포 단계에서 넣는 값이 아니라, 배포 뒤 대시보드의 조직 설정으로 켠다(DFNS-ANS-18). |
| 시세 API · captcha · Slack | (선택) 수수료 추정·시세·스테이킹 데이터 API, 로그인 보호용 captcha(reCAPTCHA), 운영 알림용 Slack. |
| Dfns (벤더) | 설치 묶음(서명된 버전별 release 번들 — handbook·runbook 포함)을 전달한다(DFNS-ONPREM-11). 번들에는 무결성 자료(서명된 checksum 목록·release 공개키·cosign 공개키)가 들어 있다. 컨테이너 이미지는 세 채널 중 하나로 받는다 — Dfns 제공 registry 자격 증명(pull-through), 우리 저장소로 복제(replication), 오프라인 OCI tarball을 제공 스크립트로 우리 registry에 넣기. 문서는 망이 분리된 운영 환경에 오프라인 방식을 권한다(DFNS-ONPREM-12). 새 버전을 JFrog Artifactory로 받는다는 것은 Slack 회신에만 있다(DQ-30 회신 2026-09-30, DFNS-ANS-13) — 세 채널 중 어느 것인지는 DQ-34로 물을 항목이다(아직 묻지 않음). 배포 뒤에는 Dfns 인프라에 런타임 의존이 없다(DFNS-ONPREM-01). |

새로 넣은 구성 요소의 근거: 서명 영역(delivery relay·Keyshares DB·hsm-proxy) DFNS-ONPREM-13, 플랫폼 서비스 구성 DFNS-ONPREM-14, 외부 연동 DFNS-ONPREM-15, S3·MPC 백업 DFNS-ONPREM-16, 이미지 전달 방식·검증 자료 DFNS-ONPREM-12, HSM 백업 DFNS-ANS-09, 재검수 회신(2026-10-02) 브로드캐스트 주체·gate 위치·HSM 단독 DFNS-ANS-22, gate 배치·운영 조건(2026-10-06 회신) DFNS-ANS-27, signer 키 DFNS-ANS-24, Keyshares DB 스펙 DFNS-ANS-25, 참조 배포 기본 규모(EKS 노드·Aurora·MSK·ElastiCache·SSM bastion)와 Keyshares DB의 Aurora 클러스터 공유 DFNS-ANS-28, 확정 블록 수 DFNS-CONF-01(공개 문서 기준), governance 기능 범위 DFNS-ONPREM-07·시점 DFNS-ANS-12. Dfns 구성도 검토 회신(2026-10-01) 반영: 서명 방식(MPC·HSM 병행, Nitro·validation gate 별개, Offline Signer) DFNS-ANS-17·DFNS-OFFLINE-01, OIDC 설정 시점 DFNS-ANS-18, 인프라(Vault 대안·HSM 전용 NLB·governance engine 위치·TLS 종료·NAT·관측) DFNS-ANS-19. 서명 영역은 따로 그린 서명 영역 상세(dfns-onprem-signing.html)에서 자세히 본다.

## Dfns On-Prem (AWS-Native) Infrastructure (dfns-onprem-infra.en.png)

Undecided items (where BCM runs, how BCM connects to Dfns, node requirements, DR) are not shown.

### Reference deployment sizing

| Resource | Default | Scaling / range |
|---|---|---|
| EKS app tier | 8 × m7g.large (2 vCPU / 8 GiB, Graviton), on-demand | 2 to 10 |
| MPC signing tier | 5 signers (each requesting about 1 vCPU / 256 MiB) plus the relay; about 3 more m7g.large | — |
| With Nitro | 5 enclave-enabled m6g.xlarge instead of the signing tier | — |
| With HSM | amd64 node group for the hsm-driver and governance engine | Size and count not in the answer |
| Aurora PostgreSQL 16 | One shared cluster, 2 instances (writer + reader), hosting all service databases and the Keyshares DB (a separate database) | Serverless v2 at 0.5 to 16 ACU each |
| MSK | 3 × kafka.m7g.large (one per AZ), 100 GB storage per broker | Auto-scaling up to 1,000 GB |
| ElastiCache | Serverless | Capped at 1 GB of data and 1,000 ECPU/s |
| Other | t4g.small SSM bastion, NAT gateway, NLBs, Secrets Manager, KMS | — |

Rough figures from the Dfns answer (2026-10-06). These are defaults and all adjustable; actual usage depends mostly on transaction volume and the number of wallets (DFNS-ANS-28).

### Component roles

| Component | Role |
|---|---|
| Offline Signer | (optional) A signing option that sits outside the AWS account with no network path (DFNS-ANS-17). Dfns packages policy-approved requests with a governance signature; an operator carries them by SD card to an offline signing unit (desktop Mac + YubiHSM, or rack HSM Controller + our HSM) and brings back the unit's attested response. We keep the hardware and keys. The operator uploads the signed response online to the platform through the API, and the platform verifies and broadcasts it; each batch crosses the airgap twice (DFNS-OFFLINE-01). |
| BCM | Our service that handles all on-chain asset movement for custody wallets in one place. It calls the Dfns API through the Java SDK to create wallets and request withdrawals, and receives deposit and finality notifications via webhooks. It holds the account token and signing key used to call the Dfns API, and the secret used to verify webhooks. |
| Route 53 | DNS for the Dfns API address (domain). Domain ownership is also verified here when certificates are issued. |
| ACM | Issues the certificates used for incoming HTTPS connections. |
| CloudFront + WAF | (optional) Receives outside requests first, caches them (CDN) and filters bad requests (web application firewall). |
| NLB | Load balancer that passes incoming requests to the cluster entry (Istio ingress gateway). TLS ends at this NLB; from the NLB to the Istio gateway, traffic is plain HTTP inside the private subnets, and services talk to each other over mTLS inside the mesh. The NLB is internet-facing by default and can be set to internal (DFNS-ANS-19). |
| Amazon EKS | Kubernetes cluster where the Dfns services and signing tier run as containers. Application images are arm64 (DFNS-ONPREM-14). The hsm-driver usually runs on separate amd64 hosts (DFNS-ONPREM-13), and the governance engine needs amd64 nodes (DFNS-ANS-19). |
| Istio ingress gateway | Entry point for requests into the cluster. Services inside the cluster verify each other's certificates and encrypt their traffic (mTLS). Traffic from the NLB to here is plain HTTP inside the private subnets (DFNS-ANS-19). |
| Auth · Permissions | Authentication and the organization and user lifecycle (based on WebAuthn passkeys), and permissions. |
| Wallets · Transfers | Handles wallet creation and management, transfers (withdrawals) and transaction broadcast. |
| Signer coordination | Drives the signing tier (signer coordination). |
| Policies (approvals) | Withdrawal approval and compliance rules. A transaction moves on to signing only after it is approved here. |
| Blockchain integrations | Builds transactions for multiple chains, and handles fees and network metadata. Transaction broadcast is done by this platform service (DFNS-ANS-22). |
| Blockchain indexing | Block ingest and transaction finalization (DFNS-ONPREM-05). Per the public docs, the confirmed event comes once the per-network Confirmation Delay (12 blocks on Ethereum, 10 on Base) has passed after inclusion (DFNS-CONF-01 — public docs; the same behavior in the on-prem release has not been confirmed by Dfns). |
| Webhooks | Sends events such as deposits and finality to the customer system (BCM). Services exchange events with each other over Kafka. |
| Admin · Aliases | The admin and aliases services. The vendor materials list only their names, without describing them. |
| Market data · Metrics | The market data and metrics services. The vendor materials list only their names. The external pricing API integration (fee estimation, pricing, staking data; optional) is listed under external integrations (DFNS-ONPREM-15). |
| 2 dashboards | Management screens for end users and for staff (operators). |
| 2 init jobs | Database schema migrations, and a one-shot platform bootstrap that creates the issuer key and the initial staff organization. |
| MPC signer | The private key is split into shares, one per signer. The default is 5 signers at 3-of-5; other topologies are supported by arrangement. Signers pull their jobs from the relay over mTLS (DFNS-ONPREM-13). Any 3 produce a signature (DFNS-ANS-08). Signers only return signatures to the platform; they do not connect to our nodes or the chain (DFNS-ANS-22). |
| delivery relay | Relay that signers pull their jobs from. Signers accept no inbound connections and pull jobs from the relay over mTLS. |
| Keyshares DB | PostgreSQL database holding the MPC key shares, one per MPC signer cluster. Each signer connects with its own database user, and row-level security limits it to its own rows. It holds key shares, key metadata (public key, curve, threshold), presignatures and provisioning state. The signer encrypts the shares, presignatures and state before writing them; the metadata is not encrypted (DFNS-ANS-25). Each signer encrypts with its own key held in the secret store, and recovery needs the database and these keys together (DFNS-ANS-24). The overview component map (p.09) draws it inside the signing zone (DFNS-ONPREM-13). By default it is a separate database hosted in the same Aurora PostgreSQL 16 cluster as the service databases (DFNS-ANS-28). |
| Nitro Enclave | (optional) Runs the signers inside Nitro Enclaves. The signer keys are sealed with AWS KMS and Secrets Manager, so it can be used only when the secrets store is AWS (Secrets Manager and KMS), not Vault (DFNS-ANS-08). |
| validation gate | (optional) A gate just before signing. Configured with a gate URL (optional HMAC, TLS/mTLS); only HTTP 200 allows the request, and any other response or a connection failure blocks it (fail-closed). The platform policy engine and User Action Signing must pass before it. It runs before every signature and, on the MPC path, also before a key is exported (DFNS-ANS-04). It sits outside the signing zone, and the signers and the HSM driver call it (DFNS-ANS-22). The customer chooses where it runs. It must be reachable from where the signers and the driver run; outside the signing zone is the default. Every signature waits on it, so its latency adds to each signature and if it goes down signing stops — at least 2 replicas in the same region and VPC are recommended. Authentication is TLS or mTLS with the customer CA, plus an optional shared secret the signer uses to sign the request body. With Nitro, the gate host must be configured before the signers start, and moving it means restarting them (DFNS-ANS-27). |
| governance engine | (optional) Dfns-provided tamper-evidence component. It keeps governed data such as users, credentials and permissions in Merkle trees, and allows signing only after it verifies proof that the requester's identity and permissions have not been altered (DFNS-ONPREM-07). Policies and limits are not covered yet (targeted for end of 2026, DFNS-ANS-12). It is not inside the signing zone: a proxy runs next to the API services, and the engine server runs in the cluster or next to the HSM. It needs amd64 nodes and its own load balancer (DFNS-ANS-19). |
| HSM path | A signing option that can run alone or alongside MPC (DFNS-ANS-22, DFNS-ANS-17). Wallet keys are generated inside the HSM (e.g. Thales Luna) and stored in the keystore DB only in wrapped form (DFNS-ONPREM-18). The connector next to the HSM (hsm-driver) dials out to the in-cluster hsm-proxy, so no inbound connection to the HSM side is needed (DFNS-ONPREM-13). Recovery needs both the HSM root wrap key and the keystore DB (DFNS-ANS-09). The driver connects to a dedicated NLB with TLS passthrough, separate from the Istio ingress NLB, which can be restricted to the drivers' egress IPs (DFNS-ANS-19). |
| hsm-proxy | On the HSM path, the in-cluster proxy. The hsm-driver next to the HSM dials out to it over mTLS and the proxy accepts that connection; no inbound connection to the HSM side is needed (DFNS-ONPREM-13). |
| Aurora PostgreSQL | Nine databases, one per service area (auth, wallets, keystores, policies, and so on), spread across Availability Zones in the Seoul region. |
| Amazon MSK | Message bus (Kafka) for events between services. Indexers and scheduled jobs consume events from it. |
| ElastiCache | Cache (Redis) for frequently used data. |
| Systems Manager | Access path operators use to reach the servers. No ports are opened to the outside. |
| Secrets Manager | Stores the secrets services use (passwords, keys and so on). Each service reads them directly with its own AWS role. |
| AWS KMS | Manages the keys used to encrypt secrets. |
| AWS IAM | Gives each service its own AWS role, so services connect to Kafka, the DBs and the cache without static passwords. |
| Vault (alternative) | The Baseline secrets backend is based on HashiCorp Vault (DFNS-ONPREM-03). Vault runs inside EKS (DFNS-ANS-19). The secrets backend is fixed on day 0 and cannot be switched later (DFNS-ONPREM-03). |
| NAT gateway | By default one shared NAT gateway serves all 3 Availability Zones. All traffic leaving the VPC goes through it: email, registry pulls, AWS API calls (unless VPC endpoints are enabled), and RPC if the nodes are outside the VPC (DFNS-ANS-19). |
| Amazon S3 | Holds the Terraform state (a versioned, KMS-encrypted bucket; a dedicated KMS key is recommended for the signing layer's state). With MPC, the optional customer-held encrypted backup (each key share encrypted again to a public key we hold, written to a versioned bucket) also lives here; recovery from it does not depend on Dfns. |
| Container registry | Our container registry for the Dfns images. Images come through one of three channels: offline OCI tarballs imported with the provided script, replication into our own repository, or Dfns-provided registry credentials (pull-through). The docs recommend the offline channel for air-gapped production (DFNS-ONPREM-12). |
| Ethereum Sepolia node | Ethereum node that Dfns reads blocks from and sends signed transactions to. It must run both an execution client and a consensus client. |
| Base Sepolia node | Base network node. Base runs on top of Ethereum, so it also uses an Ethereum (Sepolia) node endpoint. |
| Solana Devnet node | Solana node that Dfns reads blocks from and sends signed transactions to. |
| Tron Nile node | Tron node that Dfns reads blocks from and sends signed transactions to. |
| Email | Sends registration, recovery and login emails; effectively required. Works with our own relay (STARTTLS or TLS) or SendGrid. A break-glass procedure exists for onboarding before email is live. |
| Observability collector | Dfns services emit structured JSON logs and OTLP traces; Prometheus and Grafana are not bundled (DFNS-ONPREM-15). By signal: traces and metrics go over OTLP to our collector, and logs go to container stdout (DFNS-ANS-19). |
| OIDC | (optional) Delegated sign-in through our identity provider. Organizations that enforce OIDC onboard without registration emails. It is not set during deployment; it is turned on as an organization setting in the dashboard afterwards (DFNS-ANS-18). |
| Pricing · captcha · Slack | (optional) Pricing, fee-estimation and staking data APIs, captcha (reCAPTCHA) for login protection, and Slack for operational notifications. |
| Dfns (vendor) | Delivers the install bundle (a signed, versioned release bundle including the handbook and runbooks) (DFNS-ONPREM-11). The bundle carries integrity material (a signed checksum list, the release public key and the cosign public key). Container images come through one of three channels: Dfns-provided registry credentials (pull-through), replication into our own repository, or offline OCI tarballs imported into our registry with the provided script. The docs recommend the offline channel for air-gapped production (DFNS-ONPREM-12). In Slack, Dfns said new versions come through JFrog Artifactory (DQ-30 answer 2026-09-30, DFNS-ANS-13); which of the three channels that is has not been asked yet (DQ-34). After deployment there is no runtime dependency on Dfns infrastructure (DFNS-ONPREM-01). |

Sources for the added components: signing zone (delivery relay, Keyshares DB, hsm-proxy) DFNS-ONPREM-13, platform services DFNS-ONPREM-14, external integrations DFNS-ONPREM-15, S3 and MPC backup DFNS-ONPREM-16, image distribution and integrity material DFNS-ONPREM-12, HSM backup DFNS-ANS-09, re-review answer (2026-10-02) on who broadcasts, gate placement and HSM alone DFNS-ANS-22, gate placement and operating conditions (2026-10-06 answer) DFNS-ANS-27, signer keys DFNS-ANS-24, Keyshares DB spec DFNS-ANS-25, reference deployment sizing (EKS nodes, Aurora, MSK, ElastiCache, SSM bastion) and the Keyshares DB sharing the Aurora cluster DFNS-ANS-28, confirmation block counts DFNS-CONF-01 (public docs), governance scope DFNS-ONPREM-07 and timing DFNS-ANS-12. Corrections from the Dfns diagram review (2026-10-01): signing options (MPC and HSM together, Nitro and validation gate separate, Offline Signer) DFNS-ANS-17, DFNS-OFFLINE-01; when OIDC is set DFNS-ANS-18; infrastructure (Vault alternative, dedicated HSM NLB, governance engine placement, TLS termination, NAT, observability) DFNS-ANS-19. See the separate signing zone detail (dfns-onprem-signing.en.html) for the signing tier.

## Dfns 온프렘(AWS-Native) 서명 영역 상세 (dfns-onprem-signing.png)

인프라 구성도(dfns-onprem-infra.html)의 서명 영역을 펼친 그림이다. 요소에 마우스를 올리면 역할과 근거가 보인다.

근거: DFNS-ONPREM-13(relay·signer·Keyshares·hsm-proxy·driver), DFNS-ANS-08(3-of-5·Nitro 봉인), DFNS-ANS-17(MPC·HSM 병행, Nitro·gate 별개, Offline Signer 위치), DFNS-ANS-04·DFNS-ANS-05(validation gate), DFNS-ANS-09·DFNS-ANS-10(백업·복구), DFNS-ANS-19(HSM 전용 NLB, governance engine 위치, NLB→Istio gateway 사설 서브넷), DFNS-ONPREM-07·DFNS-ONPREM-14, DFNS-OFFLINE-01, DFNS-ANS-21(MPC 서명 계층 고정 크기·노드별 여러 인스턴스·3개 가용 영역 분산, driver 2개와 HSM 쌍 — 고정 크기는 MPC 그룹에 대한 설명이라 HSM 경로에는 붙이지 않았다), DFNS-ONPREM-17(서명 계층 mTLS 인증서), DFNS-ONPREM-18(HSM 키 생성·감싼 키 저장), DFNS-ANS-22(gate 위치·호출자, HSM 단독), DFNS-ANS-27(gate 배치·운영 조건), DFNS-ANS-24(signer 키), DFNS-ANS-25(Keyshares DB 스펙), DFNS-ANS-28(Keyshares DB의 Aurora 클러스터 공유). 노드·DB·메시지 통로 규모는 인프라 구성도(dfns-onprem-infra.html)의 참조 배포 기본 규모 표에 있다.

| 구성 요소 | 역할 |
|---|---|
| Amazon EKS 클러스터 | Dfns 플랫폼 서비스와 서명 계층이 도는 클러스터. NLB에서 Istio gateway까지는 사설 서브넷 안이다(DFNS-ANS-19). |
| 정책 엔진 · User Action Signing | 서명 요청은 플랫폼의 정책 엔진과 User Action Signing을 먼저 통과해야 한다(DFNS-ANS-04). |
| 서명 조정(signer coordination) | 서명 계층을 움직이는 플랫폼 서비스(DFNS-ONPREM-14). |
| governance engine (선택) | 서명 영역 안에 있지 않다. proxy는 API 서비스 옆에서, engine 서버는 클러스터 안이나 HSM 옆에서 돌며 amd64 노드와 자체 로드 밸런서가 필요하다(DFNS-ANS-19). 신원·권한 데이터를 Merkle 트리로 증명하고, 정책·승인·quorum은 아직 대상이 아니다(DFNS-ONPREM-07). |
| delivery relay | signer 사이 프로토콜 라운드와 서명 작업을 나르는 중계 서비스. MPC signer는 들어오는 연결을 받지 않고 relay에서 mTLS로 작업을 끌어간다(DFNS-ONPREM-13). |
| MPC signer 5개 · 3-of-5 (기본 · 다른 구성은 협의) | 개인 키는 조각으로 나뉘어 signer마다 하나씩 갖는다. 기본은 5개·3-of-5이고 다른 구성은 협의로 지원한다(DFNS-ONPREM-13). 아무 3개로 서명한다(DFNS-ANS-08). 3-of-5 threshold가 주된 가용성 계층이다. 서명 계층은 3-of-5 그룹의 고정 크기로 autoscale하지 않고, 5개 노드 각각 여러 인스턴스를 두어 이중화할 수 있다. 리전 안 복원력은 3-AZ VPC·브로커 3개 Kafka·multi-AZ DB·3개 zone 고정 pod 분산이고, signer나 HSM endpoint 하나가 멈춰도 서명이 계속된다(DFNS-ANS-21). |
| Keyshares DB | MPC 키 조각을 담는 PostgreSQL DB로, MPC signer 클러스터 하나에 DB 하나다. signer마다 자기 DB 사용자로 접속하고 Row-level security로 자기 행만 본다. 담는 것은 키 조각, 키 메타데이터(공개 키·curve·threshold), presignature, 프로비저닝 상태다. 키 조각·presignature·상태는 signer가 암호화해 쓰고, 메타데이터는 암호화하지 않는다. S3 백업은 선택이며 암호화된 키 조각 사본, 우리가 가진 백업 공개키로 암호화한 키 조각, 또는 둘 다를 둔다(DFNS-ANS-25). 개요 구성도(p.09)는 서명 영역 안에 그린다(DFNS-ONPREM-13). 기본 구성에서는 별도 DB로, 서비스 DB들과 같은 Aurora PostgreSQL 16 클러스터에 올라간다(DFNS-ANS-28). |
| signer 키 (signer마다) | signer는 Keyshares DB에 쓰는 자기 데이터를 자기 키로 암호화하고, 그 키는 비밀 저장소(AWS-Native는 Secrets Manager, Baseline은 Vault)에 있다. Nitro를 쓰면 PCR8 증명에 묶인 KMS 키가 그 키를 봉인한다. 복구에는 DB와 이 키들이 함께 필요하다(DFNS-ANS-24). |
| Nitro Enclave (선택) | Nitro Enclave MPC signer는 온프렘 제품에 있다(signer v2.22.0). PCR8 증명에 묶인 KMS 키와 Secrets Manager로 signer core key를 봉인하므로 AWS-Native 비밀 백엔드가 필요하다(DFNS-ANS-08). validation gate와는 별개 선택 항목이다(DFNS-ANS-17). |
| 서명 계층 mTLS 인증서 | 환경별 사설 CA와 중간 CA가 비밀 저장소에 있고, 구성 요소마다 ECDSA P-256 leaf 인증서를 서명 계층 pod에 넣는다. leaf 인증서의 CN이 구성 요소의 신원이며 TLS handshake에서 검사된다(DFNS-ONPREM-17). |
| validation gate (선택) | signer 설정(gate URL·선택 HMAC·TLS/mTLS)으로 켜는 HTTPS 관문. 서명하기 전에 실행되고, MPC 경로에서는 키를 밖으로 내보내는(export) 요청에도 실행된다. HTTP 200만 허용하고 다른 응답이나 연결 실패는 막는다(fail-closed). 요청에는 거래 hash·key ID·작업 종류·공개 키·HD 경로·호출자 context가 들어 있다(DFNS-ANS-04). HSM 경로는 driver 1.3.0부터 지원한다(DFNS-ANS-05). 서명 영역 밖에 있고 signer와 HSM driver가 부른다(DFNS-ANS-22). 배치는 고객이 정한다. signer·driver가 실행되는 곳에서 닿아야 하고, 서명 영역 밖이 기본이다. 모든 서명이 gate를 기다리므로 gate 지연이 서명마다 더해지고 gate가 멈추면 서명도 멈춘다 — 같은 region·VPC에 replica 2개 이상을 권한다. 인증은 고객 CA의 TLS·mTLS와 선택 공유 비밀값(signer가 요청 본문에 서명)이다. Nitro에서는 gate 호스트를 signer 시작 전에 설정해야 하고, 옮기면 signer를 재시작한다(DFNS-ANS-27). |
| hsm-proxy | HSM 경로일 때 클러스터 안에 두는 중계기로, HSM 옆의 driver가 mTLS로 먼저 연결해 오는 곳이다. proxy는 이 연결을 받고, HSM 쪽으로 들어가는 연결은 필요 없다(DFNS-ONPREM-13). MPC와 HSM은 한 배포에서 함께 쓸 수 있다(DFNS-ANS-17). |
| HSM 전용 NLB | Istio ingress NLB와 별도인 전용 NLB로 TLS passthrough다. driver의 egress IP로 제한할 수 있다(DFNS-ANS-19). 위치는 자료에 없다. |
| hsm-driver ×2 | HSM 옆에서 도는 연결 프로그램으로 보통 별도 amd64 호스트이며, 클러스터·VPC 밖일 수 있다(DFNS-ONPREM-13). 운영에서는 driver 2개가 HSM 쌍에서 root wrap key를 함께 쓰고 pull 방식으로 부하를 나눈다(DFNS-ANS-21). |
| HSM 쌍 (예: Thales Luna) | 지갑 키는 HSM 안에서 만들어지고, HSM 밖으로 나가지 않는 root wrap key 아래 AES-GCM으로 감싼 형태로만 keystore DB에 저장된다. secp256k1·Ed25519 서명을 지원한다(DFNS-ONPREM-18). 복구에는 root wrap key와 keystore DB가 둘 다 필요하다(DFNS-ANS-09). |
| keystore DB | HSM 경로의 감싼 키를 담는 PostgreSQL로, 우리가 운영한다(DFNS-ONPREM-18). 복구에는 root wrap key와 이 DB가 둘 다 필요하다(DFNS-ANS-09). 위치는 자료에 없다. |
| Offline Signer (선택) | AWS 계정 밖에 있고 네트워크 경로가 없다(DFNS-ANS-17). 거버넌스 서명이 붙은 승인 batch를 운영자가 SD 카드로 오프라인 서명 장치에 옮기고, 서명 응답을 가져와 온라인에서 API로 올리면 플랫폼이 검증·브로드캐스트한다(DFNS-OFFLINE-01). |

근거: DFNS-ONPREM-13(relay·signer·Keyshares·hsm-proxy·driver), DFNS-ANS-08(3-of-5·Nitro 봉인), DFNS-ANS-17(MPC·HSM 병행, Nitro·gate 별개, Offline Signer 위치), DFNS-ANS-04·DFNS-ANS-05(validation gate), DFNS-ANS-09·DFNS-ANS-10(백업·복구), DFNS-ANS-19(HSM 전용 NLB, governance engine 위치, NLB→Istio gateway 사설 서브넷), DFNS-ONPREM-07·DFNS-ONPREM-14, DFNS-OFFLINE-01, DFNS-ANS-21(MPC 서명 계층 고정 크기·노드별 여러 인스턴스·3개 가용 영역 분산, driver 2개와 HSM 쌍 — 고정 크기는 MPC 그룹에 대한 설명이라 HSM 경로에는 붙이지 않았다), DFNS-ONPREM-17(서명 계층 mTLS 인증서), DFNS-ONPREM-18(HSM 키 생성·감싼 키 저장), DFNS-ANS-22(gate 위치·호출자, HSM 단독), DFNS-ANS-27(gate 배치·운영 조건), DFNS-ANS-24(signer 키), DFNS-ANS-25(Keyshares DB 스펙), DFNS-ANS-28(Keyshares DB의 Aurora 클러스터 공유). 노드·DB·메시지 통로 규모는 인프라 구성도(dfns-onprem-infra.html)의 참조 배포 기본 규모 표에 있다.

## Dfns On-Prem (AWS-Native) Signing Zone Detail (dfns-onprem-signing.en.png)

An expanded view of the signing zone in the infrastructure diagram (dfns-onprem-infra.en.html). Hover over an element to see its role and source.

Sources: DFNS-ONPREM-13 (relay, signers, Keyshares, hsm-proxy, driver), DFNS-ANS-08 (3-of-5, Nitro sealing), DFNS-ANS-17 (MPC with HSM, Nitro and gate separate, Offline Signer placement), DFNS-ANS-04, DFNS-ANS-05 (validation gate), DFNS-ANS-09, DFNS-ANS-10 (backup and recovery), DFNS-ANS-19 (dedicated HSM NLB, governance engine placement, NLB to Istio gateway in private subnets), DFNS-ONPREM-07, DFNS-ONPREM-14, DFNS-OFFLINE-01, DFNS-ANS-21 (fixed-size MPC signing tier, several instances per node, spread over 3 AZs; two drivers with an HSM pair — the fixed size describes the MPC group, so it is not applied to the HSM path), DFNS-ONPREM-17 (signing-tier mTLS certificates), DFNS-ONPREM-18 (HSM key generation and wrapped-key storage), DFNS-ANS-22 (gate placement and callers, HSM alone), DFNS-ANS-27 (gate placement and operating conditions), DFNS-ANS-24 (signer keys), DFNS-ANS-25 (Keyshares DB spec), DFNS-ANS-28 (Keyshares DB sharing the Aurora cluster). Node, database and messaging sizes are in the reference deployment sizing table of the infrastructure diagram (dfns-onprem-infra.en.html).

| Component | Role |
|---|---|
| Amazon EKS cluster | Cluster running the Dfns platform services and the signing tier. NLB to Istio gateway runs inside private subnets (DFNS-ANS-19). |
| Policy engine · User Action Signing | A signing request must first pass the platform policy engine and User Action Signing (DFNS-ANS-04). |
| Signer coordination | Platform service that drives the signing tier (DFNS-ONPREM-14). |
| Governance engine (optional) | Not inside the signing zone: a proxy runs next to the API services, and the engine server runs in the cluster or next to the HSM, on amd64 nodes with its own load balancer (DFNS-ANS-19). It proves identity and permission data with Merkle trees; policies, approvals and quorum are not covered yet (DFNS-ONPREM-07). |
| Delivery relay | Relay that carries signing jobs and the protocol rounds between signers. MPC signers accept no inbound connections and pull their jobs from the relay over mTLS (DFNS-ONPREM-13). |
| 5 MPC signers · 3-of-5 (default · other topologies by arrangement) | The private key is split into shares, one per signer. The default is 5 signers at 3-of-5; other topologies are supported by arrangement (DFNS-ONPREM-13). Any 3 produce a signature (DFNS-ANS-08). The 3-of-5 threshold is the main availability layer. The signing tier is a fixed size for the 3-of-5 group with no autoscaling, and each of the 5 nodes can run more than one instance for redundancy. In-region resilience is a 3-AZ VPC, a three-broker Kafka cluster, a multi-AZ database and a fixed three-zone pod spread; signing keeps working if any single signer or HSM endpoint is down (DFNS-ANS-21). |
| Keyshares DB | PostgreSQL database holding the MPC key shares, one per MPC signer cluster. Each signer connects with its own database user, and row-level security limits it to its own rows. It holds key shares, key metadata (public key, curve, threshold), presignatures and provisioning state. The signer encrypts the shares, presignatures and state before writing them; the metadata is not encrypted. S3 backups are optional: a copy of the encrypted shares, shares encrypted to a backup public key we hold, or both (DFNS-ANS-25). The overview component map (p.09) draws it inside the signing zone (DFNS-ONPREM-13). By default it is a separate database hosted in the same Aurora PostgreSQL 16 cluster as the service databases (DFNS-ANS-28). |
| Signer keys (one per signer) | Each signer encrypts its data in the Keyshares DB with its own key, held in the secret store (Secrets Manager on AWS-Native, Vault on Baseline). With Nitro, a KMS key gated by PCR8 attestation seals it. Recovery needs the database and these keys together (DFNS-ANS-24). |
| Nitro Enclave (optional) | The Nitro Enclave MPC signer is in the on-prem product (signer v2.22.0). The signer core keys are sealed with a KMS key gated by PCR8 attestation and Secrets Manager, so the AWS-Native secrets backend is required (DFNS-ANS-08). It is a separate option from the validation gate (DFNS-ANS-17). |
| Signing-tier mTLS certificates | A per-environment private CA with intermediates lives in the secret store, and an ECDSA P-256 leaf certificate per component is mounted into the signing-tier pods. The leaf CN is the component identity and is enforced at the TLS handshake (DFNS-ONPREM-17). |
| Validation gate (optional) | An HTTPS gate enabled in the signer configuration (gate URL, optional HMAC, TLS/mTLS). It runs before every signature and, on the MPC path, also before a key is exported. Only HTTP 200 allows the request; any other response or a connection failure blocks it (fail-closed). The request carries the transaction hash, key ID, operation kind, public key, HD path and caller context (DFNS-ANS-04). On the HSM path it is supported from driver 1.3.0 (DFNS-ANS-05). It sits outside the signing zone, and the signers and the HSM driver call it (DFNS-ANS-22). The customer chooses where it runs. It must be reachable from where the signers and the driver run; outside the signing zone is the default. Every signature waits on it, so its latency adds to each signature and if it goes down signing stops — at least 2 replicas in the same region and VPC are recommended. Authentication is TLS or mTLS with the customer CA, plus an optional shared secret the signer uses to sign the request body. With Nitro, the gate host must be configured before the signers start, and moving it means restarting them (DFNS-ANS-27). |
| hsm-proxy | On the HSM path, the in-cluster proxy that the driver next to the HSM dials out to over mTLS. The proxy accepts that connection, and no inbound connection to the HSM side is needed (DFNS-ONPREM-13). MPC and HSM can run in the same deployment (DFNS-ANS-17). |
| Dedicated HSM NLB | A dedicated NLB with TLS passthrough, separate from the Istio ingress NLB; it can be restricted to the drivers' egress IPs (DFNS-ANS-19). Its placement is not in the materials. |
| hsm-driver ×2 | Connector running next to the HSM, usually on separate amd64 hosts, possibly outside the cluster and VPC (DFNS-ONPREM-13). In production, two drivers share the root wrap key across an HSM pair and share the load on a pull model (DFNS-ANS-21). |
| HSM pair (e.g. Thales Luna) | Wallet keys are generated inside the HSM and stored in the keystore DB only as blobs wrapped with AES-GCM under a non-extractable root wrap key that never leaves the HSM; ECDSA secp256k1 and Ed25519 signing are supported (DFNS-ONPREM-18). Recovery needs both the root wrap key and the keystore DB (DFNS-ANS-09). |
| Keystore DB | PostgreSQL holding the wrapped keys of the HSM path, operated by us (DFNS-ONPREM-18). Recovery needs both the root wrap key and this database (DFNS-ANS-09). Its location is not in the materials. |
| Offline Signer (optional) | Outside the AWS account with no network path (DFNS-ANS-17). An operator carries governance-signed approved batches to the offline signing unit by SD card, brings back the signed response and uploads it online through the API; the platform verifies and broadcasts it (DFNS-OFFLINE-01). |

Sources: DFNS-ONPREM-13 (relay, signers, Keyshares, hsm-proxy, driver), DFNS-ANS-08 (3-of-5, Nitro sealing), DFNS-ANS-17 (MPC with HSM, Nitro and gate separate, Offline Signer placement), DFNS-ANS-04, DFNS-ANS-05 (validation gate), DFNS-ANS-09, DFNS-ANS-10 (backup and recovery), DFNS-ANS-19 (dedicated HSM NLB, governance engine placement, NLB to Istio gateway in private subnets), DFNS-ONPREM-07, DFNS-ONPREM-14, DFNS-OFFLINE-01, DFNS-ANS-21 (fixed-size MPC signing tier, several instances per node, spread over 3 AZs; two drivers with an HSM pair — the fixed size describes the MPC group, so it is not applied to the HSM path), DFNS-ONPREM-17 (signing-tier mTLS certificates), DFNS-ONPREM-18 (HSM key generation and wrapped-key storage), DFNS-ANS-22 (gate placement and callers, HSM alone), DFNS-ANS-27 (gate placement and operating conditions), DFNS-ANS-24 (signer keys), DFNS-ANS-25 (Keyshares DB spec), DFNS-ANS-28 (Keyshares DB sharing the Aurora cluster). Node, database and messaging sizes are in the reference deployment sizing table of the infrastructure diagram (dfns-onprem-infra.en.html).

## Dfns 온프렘(AWS-Native) 배포 절차도 (dfns-onprem-deploy.png)

| 단계 | 이름 | 실행 도구 | 멈춤 지점 | 하는 일 | 우리가 할 일 |
|---|---|---|---|---|---|
| 01 | 사전 점검 | 점검 도구(Makefile) | — | 제공된 점검 도구가 자격 증명, 리전의 서비스 지원, 할당량, 이미지 저장소 접근, 도구 버전, 도메인을 확인한다. | 점검을 통과할 때까지 준비물을 채운다. |
| 02 | 기반 만들기 | Terraform | — | 기반 자원(VPC, EKS, DB, Kafka, 캐시, DNS zone)을 만든다. AWS-Native는 서비스별 IAM 역할, 암호화 키(KMS), 빈 Secrets Manager 항목도 이 단계에서 만든다(DFNS-ANS-07). Nitro Enclave를 쓰면 signer 5개용 Nitro 지원 EC2 호스트, PCR8 증명에 묶인 KMS 키, Secrets Manager 항목도 필요하다(DFNS-ANS-23). 가장 오래 걸리는 단계이며 Kafka 생성이 시간 대부분을 차지한다. 끝나면 네임서버 4개를 출력한다. | — |
| 03 | DNS 위임 | — | PAUSE 1 | 배포 도메인을 02단계에서 출력된 네임서버로 넘긴다. 인증서 발급과 HTTPS로 여는 모든 것이 이 단계에 달려 있다. | 상위 DNS(등록 기관이나 상위 zone)에 네임서버를 등록한다. |
| 04 | 접속 경로 확인 | — | PAUSE 2 | 외부에 열리지 않은 클러스터에 들어갈 경로를 확인한다. 기본은 제공되는 SSM 터널이고, 자체 VPN이나 VPC 안의 실행 환경도 된다. L2 설치에 사설 클러스터 엔드포인트가 필요해 L2 설치보다 먼저 한다(DFNS-ANS-18 — 개요 문서의 순서를 정정). | 운영자 접속 경로를 정하고 열어 둔다. |
| 05 | 플랫폼 설치 | Terraform | — | 서비스 메시(Istio)와 클러스터 입구를 설치하고, 비밀값 저장소(AWS-Native는 Secrets Manager)를 설정한다. | — |
| 06 | Vault 초기화 | — | PAUSE 2B | Baseline 전용: Vault를 초기화하고 복구 키와 초기 root token을 인수한다. root token은 08단계에서 한 번 더 쓰고 폐기한다. AWS-Native에는 이 단계가 없고, 대신하는 단계도 없다(DFNS-ANS-18). | (Baseline이면) 키 보관 계획대로 복구 키와 root token을 보관한다. |
| 07 | 앱 준비 1단계 | Terraform | — | 서비스별 DB, Kafka 토픽과 접근 권한을 준비하고 비밀값을 채운다(secret seeding). | — |
| 08 | 외부 비밀값 입력 | — | PAUSE 3 | 우리만 줄 수 있는 값을 비밀값 저장소에 넣는다: 체인 RPC 주소(자체 노드), 메일 발송 계정, 선택 연동. 값이 빠져도 다음 단계는 막히지 않는다 — 서비스는 자리표시 값으로 시작하고, 각 연동은 값을 넣을 때까지 꺼져 있다. 예외는 API key가 든 RPC 주소로, 먼저 비밀값 저장소에 있어야 한다. OIDC는 이 단계가 아니라 배포 뒤 대시보드의 조직 설정으로 켠다(DFNS-ANS-18 — 개요 문서의 "빠지면 다음 단계가 멈춘다"를 정정). | 자체 노드의 RPC 주소 등 목록의 값을 준비해 넣는다. |
| 09 | 앱 배포 2단계 | Terraform · Helm | — | DB 구조 반영, 플랫폼 초기 설정, 서비스 배포를 한다. API가 api.<도메인>에서 응답하고 두 대시보드가 열리는지 확인하고, 첫 운영 관리자가 passkey를 등록한다. | 첫 운영 관리자가 passkey를 등록한다. |
| 10 | 서명 계층 설치 | Terraform · Helm | PAUSE 4 (HSM만) | 서명 계층을 설치한다. MPC와 HSM은 둘 중 하나가 아니라 한 배포에서 함께 쓸 수 있다(DFNS-ANS-17). MPC는 한 번에 적용한다. HSM 경로는 멈춤 지점이 하나 더 있다: 제공된 스크립트로 인증서 요청을 만들고(개인 키는 우리 쪽에만 있음) Dfns가 서명하면 그 인증서를 넣고 다시 적용한다. HSM 경로에서는 driver가 처음 시작할 때 HSM에 root wrap key를 만들며, 지갑을 만들기 전에 이를 백업해야 한다. | (HSM이면) 인증서 요청을 만들고, root wrap key를 백업한다. |
| 11 | 등록·종단 확인 | — | — | 운영자 대시보드에서 서명 클러스터를 키 저장소로 등록하고(passkey 확인 필요) 조직을 연결한다. 지갑을 만들고 거래를 끝까지 서명해 보면 배포가 완료된 것이다. | 지갑 생성과 거래 서명으로 동작을 확인한다. |
| 별도 | Offline Signer(선택) | — | — | 이 11단계로 설치하지 않는다. Dfns와 함께하는 별도의 genesis ceremony(고객 참관)로 시작한다(DFNS-ANS-23). | genesis ceremony를 참관한다(DFNS-ANS-23) |
| U1 | 새 버전 받기 | — | — | 새 버전을 Dfns 제공 저장소에서 받거나(pull-through), 우리 저장소로 복제하거나, 오프라인 이미지 묶음(OCI tarball)으로 받아 제공 스크립트로 자체 저장소에 넣는다. 문서는 망이 분리된 운영 환경에 오프라인 방식을 권하고, 업그레이드도 같은 방식으로 온다고 한다. 옮긴 뒤에는 번들의 서명된 checksum 목록·release 공개키·cosign 공개키로 검증한다(DFNS-ONPREM-12). 새 버전을 JFrog Artifactory로 받는다는 것은 Slack 회신에만 있다(DQ-30 회신 2026-09-30, DFNS-ANS-13) — 세 채널 중 어느 것인지는 DQ-34로 물을 항목이다(아직 묻지 않음). 오프라인 묶음을 어떤 경로로 받는지, JFrog 접속 조건도 아직 묻지 않았다(DQ-34). | — |
| U2 | 제자리 배포 | — | — | 별도 환경을 만들지 않고 지금 환경에 새 버전 pod를 띄운다. | — |
| U3 | 트래픽 전환 | — | — | 새 버전 pod로 트래픽을 돌린다. 배포 중 멈춤이 없다. 전환 중 웹훅은 빠지지 않지만 중복될 수 있어 event id로 거르고, 처리 중 전송은 마지막 저장 단계부터 이어 가며, DB 구조 변경은 이전 버전과 호환되게 한다(DQ-30 후속 회신 2026-10-01, DFNS-ANS-20). | — |

## Dfns On-Prem (AWS-Native) Deployment Procedure (dfns-onprem-deploy.en.png)

| Step | Name | Tool | Pause | What happens | What we do |
|---|---|---|---|---|---|
| 01 | Preflight | Check tool (Makefile) | — | A provided check validates credentials, region service support, quotas, image registry access, tool versions and the domain. | Fill in the prerequisites until the check passes. |
| 02 | Create the base | Terraform | — | Creates the base resources (VPC, EKS, DB, Kafka, cache, DNS zone). On AWS-Native this step also creates per-service IAM roles, encryption keys (KMS) and empty Secrets Manager entries (DFNS-ANS-07). With Nitro Enclave, Nitro-capable EC2 hosts for the 5 signers, a KMS key gated by PCR8 attestation and Secrets Manager entries are also needed (DFNS-ANS-23). It is the longest step; creating Kafka takes most of the time. At the end it prints four nameservers. | — |
| 03 | DNS delegation | — | PAUSE 1 | Delegate the deployment domain to the nameservers printed in step 02. Certificate issuance, and everything served over HTTPS, depends on this step. | Register the nameservers at the registrar or parent zone. |
| 04 | Check the access path | — | PAUSE 2 | Confirm the path into the cluster, which is not exposed externally. The provided SSM tunnel is the default; your own VPN or a runner inside the VPC also works. It comes before the L2 install, which needs the private cluster endpoint (DFNS-ANS-18, correcting the order in the overview). | Decide on and open the operator access path. |
| 05 | Install the platform | Terraform | — | Installs the service mesh (Istio) and the cluster entry, and configures the secret store (Secrets Manager on AWS-Native). | — |
| 06 | Vault initialization | — | PAUSE 2B | Baseline only: initialize Vault and take custody of the recovery keys and the initial root token. The root token is used once more in step 08 and then revoked. AWS-Native has no such step, and no other step replaces it (DFNS-ANS-18). | (Baseline) Store the recovery keys and root token per the key-custody plan. |
| 07 | App prep, stage 1 | Terraform | — | Prepares per-service DBs, Kafka topics and access controls, and secret seeding. | — |
| 08 | Enter external secrets | — | PAUSE 3 | Put the values only we can provide into the secret store: chain RPC endpoints (our nodes), email provider credentials and optional integrations. Missing values do not block the next step: services start with placeholders, and each integration stays off until its value is supplied. The exception is an RPC URL that contains an API key, which must be in the secret store first. OIDC is not part of this step; it is turned on as an organization setting in the dashboard after deployment (DFNS-ANS-18, correcting the overview). | Prepare and enter the listed values, such as our nodes' RPC endpoints. |
| 09 | App deploy, stage 2 | Terraform · Helm | — | Applies schema migrations and the platform bootstrap, then deploys the services. Checks that the API answers at api.<domain> and both dashboards load; the first operator admin registers a passkey. | The first operator admin registers a passkey. |
| 10 | Install the signing tier | Terraform · Helm | PAUSE 4 (HSM only) | Installs the signing tier. MPC and HSM are not exclusive and can run in the same deployment (DFNS-ANS-17). MPC is a single apply. The HSM path has one more pause: create certificate requests with the provided script (private keys stay with us), Dfns signs them, then load the certificates and apply again. On the HSM path the driver creates the root wrap key on the HSM at first start; back it up before any wallet exists. | (HSM) Create the certificate requests and back up the root wrap key. |
| 11 | Register and verify | — | — | Register the signing cluster as a key store in the operator dashboard (passkey required) and link an organization. Creating a wallet and signing a transaction end to end completes the deployment. | Verify by creating a wallet and signing a transaction. |
| Separate | Offline Signer (optional) | — | — | Not set up through these 11 steps; it starts with a separate genesis ceremony that Dfns facilitates and the customer witnesses (DFNS-ANS-23). | Witness the genesis ceremony (DFNS-ANS-23) |
| U1 | Pull new version | — | — | New versions are pulled through from the Dfns-provided registry, replicated into our own repository, or received as offline image packages (OCI tarballs) and imported into our own registry with a provided script. The docs recommend the offline channel for air-gapped production and say upgrades arrive the same way. After the move, verify with the bundle's signed checksum list, release public key and cosign public key (DFNS-ONPREM-12). In Slack, Dfns said new versions come through JFrog Artifactory (DQ-30 answer 2026-09-30, DFNS-ANS-13); which of the three channels that is has not been asked yet (DQ-34). How the offline package is delivered, and the JFrog access details, have not been asked yet (DQ-34). | — |
| U2 | In-place deploy | — | — | New-version pods are started in the current environment, without building a separate one. | — |
| U3 | Switch traffic | — | — | Traffic moves to the new-version pods, with no pause during the deployment. During the switch webhooks are not dropped but may repeat (dedupe on event id), transfers in progress resume from their last persisted phase, and schema changes stay backward compatible (DQ-30 follow-up answer 2026-10-01; DFNS-ANS-20). | — |

## Dfns Offline Signer 서명 흐름 (dfns-offline-signer.png)

소개서 p.04의 9단계 흐름, 배치 형태, 키 보호(데스크톱 예시)와 수명 주기를 그렸다. 요소에 마우스를 올리면 설명과 근거가 보인다.

근거: DFNS-OFFLINE-01(흐름), DFNS-OFFLINE-02(배치 형태·장비), DFNS-OFFLINE-03(키 보호·매일 서명 — 데스크톱 예시), DFNS-OFFLINE-04(역할 분담), DFNS-OFFLINE-05(운영 특성), DFNS-ANS-17(계정 밖·네트워크 없음), DFNS-ANS-23(genesis ceremony), DFNS-ANS-26(Dfns 회신 — 배치 형태, 2026-10-02). 원문은 Offline Signer 소개서 V2.1(2026-09).

| 항목 | 내용 |
|---|---|
| 흐름 | Dfns가 각 요청을 고객 정책으로 평가하고, 승인된 payload를 governance 서명과 함께 묶는다. 운영자가 이를 에어갭 너머 오프라인 서명 장치로 옮기고, 장치의 증명된 응답을 가져와 올리면 플랫폼이 검증하고 브로드캐스트한다. 전달은 SD 카드뿐이며 batch 하나가 에어갭을 두 번 건넌다. 하드웨어와 키는 고객이 가진다(DFNS-OFFLINE-01). |
| 위치 | AWS 계정 밖에 있고 네트워크 경로가 없다(DFNS-ANS-17). 배포 11단계로 설치하지 않고, Dfns와 함께하는 별도의 genesis ceremony(고객 참관)로 시작한다(DFNS-ANS-23). |
| 배치 형태 | 데스크톱(Mac + YubiHSM, 서명 세션 사이에는 금고나 보안실에 보관)과 랙(AMD SEV-SNP HSM Controller + 고객 HSM, 보안 데이터센터 랙) 두 가지다. 두 형태 모두 서명 지시와 응답은 SD 카드로만 주고받는다. 랙은 랙 공간·전원과 airgap 구성을 위한 최소한의 사설 네트워크가 필요하다(DFNS-OFFLINE-02). |
| Dfns 회신 (배치 형태) | cold wallet은 Mac M5 + Yubico USB(FIPS 140-3) 또는 Linux + Thales(FIPS 140-3)로 배치할 수 있고, 두 형태는 하드웨어 비용과 하드닝이 다르다. 소개서의 데스크톱·랙과 같은 형태인지, 하드닝이 무엇이 다른지는 회신에 없다(DFNS-ANS-26, 2026-10-02). |
| 장비 구성 | 권장 데스크톱 fleet은 서로 독립된 4개 장소에 하나씩 둔 4대이고, 한 대는 Apple Silicon MacBook 1대와 YubiHSM 2 1대를 clone 작업으로 묶은 것이다(YubiKey·SD 카드 별도). 하드웨어 조달 목표는 4개 장소 전체 $25k 미만이다(배송·물리 보안 공사 제외). 랙 참조 구성은 두 보안 시설에 주·보조 한 대씩이고, 고객 HSM 연동 범위는 Thales Luna와 Securosys Primus다(DFNS-OFFLINE-02). |
| 키 보호 (데스크톱 예시) | 소개서의 상세 보안 예시는 데스크톱 모델(Mac + YubiHSM)이다. 그 예시에서 서명 키는 평문으로 디스크에 쓰이지 않는다. 1층은 YubiHSM 안에만 있는 wrap key(clone으로 fleet에 공유)로 감싼 AES-256-CCM 암호문이고, 2층은 등록된 MacBook의 Secure Enclave 안 내보낼 수 없는 P-256 키로 한 번 더 감싼 것이다. 2층을 풀려면 Touch ID가 필요하다. 랙의 서명 키 wrapping 세부 방식은 이 데스크톱 예시가 설명하지 않는다(DFNS-OFFLINE-03). |
| 매일 서명 (데스크톱 예시) | 데스크톱 예시에서 서명마다 Mac의 Touch ID와 YubiKey 터치, 두 하드웨어 요소가 필요하고 batch마다 짧은 의식 한 번이다. 일상 운영자는 재사용할 수 있는 HSM 서명·관리 자격 증명을 받지 않는다(DFNS-OFFLINE-03). |
| 고객이 맡는 것 | 공동 운영 모델이며 관리형 서비스가 아니다. 고객이 서명 fleet을 조달·보유·물리 운영한다. wrapping secret은 고객만 가지며 기본 구성에는 Dfns 쪽 복구 경로가 없다. 데스크톱 예시에서는 4개 장소 fleet(Mac·YubiHSM 2·YubiKey·허브·SD 카드) 조달과 하드웨어 수명 주기, 장소별 물리 보안, 운영자 인력·접근 정책, HSM 백업·자격 증명 관리, 관리·프로비저닝 자격 증명의 별도 보관, 고장 장비 교체(clone ceremony), Touch ID 등록 지문을 맡는다(DFNS-OFFLINE-04). |
| Dfns가 맡는 것 | 플랫폼(정책 엔진·거래 조율·대시보드·API·SDK), batch마다 필요한 governance 서명을 발급하는 방식(승인 정책은 고객이 설정), (해당하면) 감싼 키 백업(Dfns는 암호문만 보관), 키 등록·메타데이터 저장, genesis·clone·recovery ceremony 진행(고객 참관), 운영 runbook, 컴플라이언스 증거 묶음. 데스크톱 예시에서는 Mac 설치 프로그램과 설치 안내도 제공한다. 장소의 물리 보안, 운영 인력, 관할 규제 대응 설명, wrapping secret은 제공하지 않는다(DFNS-OFFLINE-04). |
| 운영 특성 | 서명 방식은 ECDSA secp256k1과 EdDSA ed25519다. 작업 단위는 거래 하나가 아니라 batch(여러 서명 요청을 한 SD 카드에 담은 묶음)이고, SD 카드 한 장에 governance 서명 하나로 묶은 수백 건을 담을 수 있으며, 실시간 거래별 서명용이 아니다. 기본은 stateless로 서명 장치에 로컬 DB가 없고, 재전송 방지와 멱등은 Dfns 플랫폼이 한 번만 발급하는 batch ID로 지킨다(stateful을 고를 수 있다). batch 안에서 유효한 요청은 완료되고 무효한 요청은 구조화된 오류로 돌아온다. 모든 batch 응답은 등록 HSM의 identity 키로 서명된다. 키는 필요할 때 만들며 미리 잡아 두는 키 풀이 없다(DFNS-OFFLINE-05). |

근거: DFNS-OFFLINE-01(흐름), DFNS-OFFLINE-02(배치 형태·장비), DFNS-OFFLINE-03(키 보호·매일 서명 — 데스크톱 예시), DFNS-OFFLINE-04(역할 분담), DFNS-OFFLINE-05(운영 특성), DFNS-ANS-17(계정 밖·네트워크 없음), DFNS-ANS-23(genesis ceremony), DFNS-ANS-26(Dfns 회신 — 배치 형태, 2026-10-02). 원문은 Offline Signer 소개서 V2.1(2026-09).

## Dfns Offline Signer Signing Flow (dfns-offline-signer.en.png)

The nine-step flow on p.04 of the factsheet, deployment models, key protection (desktop model) and lifecycle. Hover over an element to see its description and source.

Sources: DFNS-OFFLINE-01 (flow), DFNS-OFFLINE-02 (deployment models, fleet), DFNS-OFFLINE-03 (key protection, daily signing — desktop model), DFNS-OFFLINE-04 (responsibilities), DFNS-OFFLINE-05 (operational profile), DFNS-ANS-17 (outside the account, no network), DFNS-ANS-23 (genesis ceremony), DFNS-ANS-26 (Dfns answer on deployment forms, 2026-10-02). Original: Offline Signer factsheet V2.1 (2026-09).

| Topic | Details |
|---|---|
| Flow | Dfns evaluates each request against the customer policy and packages the approved payload with a governance signature. An operator carries it across the airgap to the offline signing unit and brings back the attested response; once uploaded, the platform verifies and broadcasts it. Transport is SD card only, and each batch crosses the airgap twice. The customer keeps the hardware and keys (DFNS-OFFLINE-01). |
| Placement | Outside the AWS account with no network path (DFNS-ANS-17). It is not set up through the 11 deployment steps; it starts with a separate genesis ceremony facilitated by Dfns and witnessed by the customer (DFNS-ANS-23). |
| Deployment models | Desktop (Mac + YubiHSM, stored in a safe or secure room between signing sessions) or rack (AMD SEV-SNP HSM Controller + customer HSM in a secured data-center rack). Both exchange signing instructions and responses by SD card only. The rack needs rack space, power and a minimal private network for the airgapped setup (DFNS-OFFLINE-02). |
| Dfns answer (deployment) | The cold wallet can be deployed as Mac M5 + Yubico USB (FIPS 140-3) or Linux + Thales (FIPS 140-3); the two differ in hardware cost and hardening. Whether these match the factsheet desktop and rack models, and how the hardening differs, is not in the answer (DFNS-ANS-26, 2026-10-02). |
| Fleet | The recommended desktop fleet is four units, one at each of four independent sites; a unit is one Apple Silicon MacBook and one YubiHSM 2 bound by a cloning operation (plus YubiKeys and SD cards). The hardware procurement target is under $25k for the four-site fleet, excluding shipping and physical security build-out. The rack reference architecture has a primary and a secondary unit across two secured facilities; scoped customer HSM integrations are Thales Luna and Securosys Primus (DFNS-OFFLINE-02). |
| Key protection (desktop model) | The detailed security examples in the factsheet use the desktop model (Mac + YubiHSM). In that example, signing keys are never written to disk in the clear: layer 1 is AES-256-CCM ciphertext under a wrap key that lives only inside the YubiHSM (shared across the fleet by clone), and layer 2 wraps it again under a non-exportable P-256 key in the Secure Enclave of an enrolled MacBook, which needs Touch ID to decrypt. This desktop example does not describe how the rack model wraps signing keys (DFNS-OFFLINE-03). |
| Daily signing (desktop model) | In the desktop example, each signing needs two hardware factors, a Touch ID on the Mac and a YubiKey tap, with one short ceremony per batch. Daily operators do not receive reusable HSM signing or administration credentials (DFNS-OFFLINE-03). |
| Customer responsibilities | A joint operating model, not a managed service: the customer procures, holds and physically operates the signing fleet. Only the customer holds the wrapping secret; the default configuration has no Dfns-side recovery path. In the desktop example, the customer handles procurement of the four-site fleet (Macs, YubiHSM 2 units, YubiKeys, hubs, SD cards) and hardware lifecycle, physical security at each site, operator staffing and access policy, HSM backup and credential management, separate custody of administrative and provisioning credentials, replacing failed units (clone ceremony), and the fingerprints enrolled for Touch ID (DFNS-OFFLINE-04). |
| Dfns responsibilities | The platform (policy engine, transaction orchestration, dashboards, API, SDK), the mechanism that issues the governance signature every batch needs (the customer configures the approval policy), wrapped key backup if applicable (Dfns stores ciphertext only), key registration and metadata storage, the genesis, clone and recovery ceremonies (facilitated by Dfns, witnessed by the customer), runbooks, and a compliance evidence pack. In the desktop example, Dfns also provides the Mac installer and install guide. Dfns does not provide site physical security, operator staffing, the regulator-facing narrative, or the wrapping secret (DFNS-OFFLINE-04). |
| Operational profile | Signature schemes are ECDSA secp256k1 and EdDSA ed25519. The unit of work is a batch (a group of signing requests on one SD card), not a single transaction; one SD card can carry hundreds of operations under one governance signature, and it is not meant for real-time per-transaction signing. The default is stateless: the unit holds no local database, and replay protection and idempotency are enforced by the Dfns platform with batch IDs issued once and never reused (stateful can be chosen). Within a batch, valid requests complete and invalid ones return a structured error. Every batch response is signed by the identity key of the registered HSM. Keys are generated on demand, with no pre-allocated key pool (DFNS-OFFLINE-05). |

Sources: DFNS-OFFLINE-01 (flow), DFNS-OFFLINE-02 (deployment models, fleet), DFNS-OFFLINE-03 (key protection, daily signing — desktop model), DFNS-OFFLINE-04 (responsibilities), DFNS-OFFLINE-05 (operational profile), DFNS-ANS-17 (outside the account, no network), DFNS-ANS-23 (genesis ceremony), DFNS-ANS-26 (Dfns answer on deployment forms, 2026-10-02). Original: Offline Signer factsheet V2.1 (2026-09).
