> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# HSM

> Thales Luna · YubiHSM (FIPS 140-3 Level 3) — 3개 키 전부를 HSM 내부에서 생성하고 상시 보호합니다.

노드월렛의 모든 서명 키는 **FIPS 140-3 Level 3 HSM** 내부에서 생성되며, 평문으로 외부에 노출된 적이 없습니다.

`개시 키` · `승인 키` · `실행 키` **3개 모두 HSM이 상시 보관**하고 서명도 HSM 안에서 이루어집니다. 특히 `실행 키`는 지갑 **주소마다 하나씩** 실행 파티션 안에서 생성되며, `CKA_SENSITIVE=true` · `CKA_EXTRACTABLE=false`로 **추출 자체가 불가능**합니다.
SGX 엔클레이브는 실행 키를 보유하지 않고, 개시·승인 서명을 검증해 인가 영수증을 발급하는 **키 없는 게이트** 역할만 수행합니다. → [SGX 서명 게이트](https://docs.nodeinfra.com/security/keys/tee-enclave.md)

## 3개 파티션 구조

노드월렛은 3-키 다중서명을 위해 HSM을 **3개의 독립 파티션**으로 분할합니다.
각 파티션은 서로 다른 토큰 PIN · 지정 서비스 접근 제한 · 독립된 운영자 쿼럼으로 보호됩니다.

> [!NOTE]
>
> 아래 다이어그램은 **단일 HSM + 파티셔닝** 토폴로지를 가정합니다. 비용과 운영 부담이 적어 기본 구성으로 제공하며, 더 강한 격리가 필요하면 [키별로 독립 HSM을 배치](#다중-hsm-배치-권장)하는 구성을 권장합니다.

```mermaid actions=false theme={null}
graph LR
    classDef active fill:#424242,stroke:#212121,color:#fff
    classDef inactive fill:#E0E0E0,stroke:#9E9E9E,color:#616161
    classDef service fill:#F5F5F5,stroke:#BDBDBD,color:#212121

    SDK["Spring + Java SDK"]:::service
    APP["승인자"]:::service
    ENC["SGX 엔클레이브<br/>(키 없는 게이트)"]:::service
    EXEC["Executor"]:::service

    subgraph HSM[HSM · FIPS 140-3 Level 3]
        P1["개시 키<br/>파티션"]:::active
        P2["승인 키<br/>파티션"]:::active
        P3["실행 키<br/>파티션<br/>(주소별 비추출 키)"]:::active
    end

    SDK -.PKCS#11.-> P1
    APP -.PKCS#11.-> P2
    ENC -->|"인가 영수증"| EXEC
    EXEC -.PKCS#11.-> P3
```

| 파티션 | 접근 서비스 | 운영 시 HSM 접근 | 용도 |
| - | - | - | - |
| `개시 키` | 금융사 Spring 백엔드 + Java SDK | 매 개시 서명 | 모든 작업(Withdraw · Transfer · Unsafe-send · Sweep)의 개시 서명 (Ed25519) |
| `승인 키` | 승인자 | 매 co-sign | 정책 통과 공동 서명 |
| `실행 키` | Executor (엔클레이브 게이트 통과 후) | **매 체인 서명** | 주소별 비추출 키로 체인 트랜잭션 서명 (Ed25519 / secp256k1) |

> [!NOTE]
>
> Deposit은 체인 이벤트를 관찰·검증하는 경로이므로 `개시 키` 서명을 사용하지 않으며, 입금된 자금의 이동은 `Sweep`에서 3키 의식을 거칩니다.

### 운영자 쿼럼 (m-of-n)

각 파티션(또는 각 HSM)은 **독립된 m-of-n 운영자 쿼럼**으로 활성화와 키 관리 작업을 보호합니다.
Thales Luna의 PED 키, Utimaco의 관리자 역할이 이에 해당하며, 키별 위험도에 맞춰 서로 다른 임계값을 설정할 수 있습니다:

| 키 | 활성화 쿼럼 예시 | 근거 |
| - | - | - |
| `개시 키` | 3-of-5 | 모든 작업의 개시 서명 — 보수적 쿼럼 |
| `승인 키` | 3-of-5 | 정책 co-sign — 높은 가치 |
| `실행 키` | 4-of-7 | 자금을 직접 움직이는 서명 키 — 최상위 민감도 |

> [!NOTE]
>
> m-of-n 쿼럼은 **파티션 활성화와 키 관리 작업** (생성 · 삭제 · 백업 · 로테이션) 시점에 적용됩니다. 매 트랜잭션 단위의 쿼럼은 HSM이 아닌 **애플리케이션 계층의 3-키 다중서명**으로 구현됩니다. → [다중서명 구조](https://docs.nodeinfra.com/security/architecture/multisig.md)

### 다중 HSM 배치 (권장)

더 강한 격리가 필요한 경우, **키별로 독립 HSM**을 배치하는 구성을 권장합니다. 단일 HSM의 펌웨어 취약점 · 관리자 침해 · 물리적 사고가 **다른 키로 전파되지 않습니다**.

* **공급사 다양화** — 예: `개시 키`·`승인 키`는 Thales Luna, `실행 키`는 Utimaco로 분산
* **네트워크 구간 분리** — 각 HSM을 서로 다른 VLAN · 관리 네트워크에 배치
* **`실행 키` 전용 HSM 이중화** — 실행 파티션은 매 체인 서명 경로에 있으므로, 벤더 표준 HA 구성(아래 참고)으로 가용성을 확보합니다
* **규제 대응** — 일부 규제 체계에서 키의 물리적 분리 보관을 요구

노드월렛의 PKCS#11 세션 모델은 **파티션 경계와 HSM 경계를 동일하게 다룹니다**. 단일 HSM + 파티셔닝에서 다중 HSM으로 전환할 때 노드월렛 코드 변경은 없으며, 배포 설정(PKCS#11 슬롯 매핑)만 조정하면 됩니다.

### 가용성과 백업

`실행 키`는 비추출이므로 서명 경로에 HSM이 상시 필요하고, 키 사본을 파일로 내보낼 수 없습니다. 두 요구 모두 **HSM 벤더의 표준 기능**으로 해결합니다 — 노드월렛 고유의 제약이 아니라 HSM 운영의 일반적인 구성입니다.

| 요구 | 표준 구성 |
| - | - |
| 서명 가용성 | Thales Luna HA 그룹 · Utimaco 클러스터 — 동일 키를 보유한 복수 멤버에 세션을 분산하고, 한 대가 빠져도 자동 failover |
| 키 백업 | 벤더 백업 HSM(Luna Backup HSM) 또는 클러스터 키 복제 — 키는 HSM 경계를 벗어나지 않고 하드웨어 간 직접 복제 |
| 재해 복구 | 원격 사이트에 HA 그룹 멤버를 배치하여 사이트 단위 장애에도 서명 지속 |

키 사본이 파일로 존재하지 않으므로, 봉투 유출이나 백업 매체 탈취 경로 자체가 사라집니다. 백업 토폴로지는 도입 시점에 파티션 구조와 함께 설계합니다. → [백업/복구](https://docs.nodeinfra.com/security/ops/backup-recovery.md)

## FIPS 140-3 지원 모델

| 모델 | FIPS 레벨 | 폼팩터 | 권장 용도 |
| - | - | - | - |
| Thales Luna Network 7 | 140-3 Level 3 | 네트워크 어플라이언스 | 대규모 운영 환경 |
| Thales Luna PCIe 7 | 140-3 Level 3 | PCIe 카드 | 단일 서버 고성능 |
| Utimaco SecurityServer | 140-3 Level 3 | 네트워크/PCIe | 유럽 은행 권장 |
| YubiHSM 2 | 140-2 Level 3 | USB | 샌드박스 · 개발 환경 |

## 키 생성과 래핑

* **`개시 키` · `승인 키`** — HSM 내부 생성, PKCS#11 세션으로 서명 호출
* **`실행 키`** — 지갑 주소 생성 시점에 실행 파티션 안에서 **주소마다 하나씩** 생성(key-per-address). `CKA_SENSITIVE=true` · `CKA_EXTRACTABLE=false`이므로 **래핑도 반출도 불가능**하며, HSM 밖으로 나오는 것은 공개키와 서명값뿐입니다. 파생이 아닌 생성이므로 지갑 경로는 키를 만드는 입력이 아니라 키 객체를 지목하는 **선택자**(`CKA_ID`)로만 쓰입니다.
* **엔클레이브 마스터 시드** (자금 서명과 무관) — HSM 내부 생성 후 엔클레이브의 일회성 RSA 공개키로 **RSA-OAEP 래핑**되어 전달되고, 엔클레이브가 복호화해 MRENCLAVE로 실링합니다. 이 시드는 게이트 자신의 증명 · 체크포인트 · 앵커 키만 파생합니다.

## PKCS#11 인터페이스

모든 HSM 접근은 PKCS#11 v2.40 / v3.0 표준으로 이루어집니다.
서비스별로 다른 슬롯과 세션을 사용하며, 한 서비스의 세션은 다른 파티션에 접근할 수 없습니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.