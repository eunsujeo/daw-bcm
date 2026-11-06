> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 보안 체크리스트

> 금융보안원 가이드라인 기반 SDK 운영 보안 점검 항목

## 필수 점검 항목

### 1. HTTPS 통신

SDK는 기본적으로 `http://` URL을 **차단**합니다 (localhost 제외).

```java theme={null}
// 자동 차단됨 — IllegalArgumentException 발생
NodewalletClient.builder()
    .baseUrl("http://api.nodewallet.io")  // ← 거부
    .build();

// 허용됨
NodewalletClient.builder()
    .baseUrl("https://api.nodewallet.io") // ← OK
    .build();
```

> [!TIP]
>
> 운영 환경에서 반드시 HTTPS를 사용하고 있는지 확인하세요.

### 2. HSM 키 보호

| 점검 항목 | 상태 |
| - | - |
| 프라이빗 키가 HSM 내부에 있는가? | `Pkcs11Ed25519Signer` 사용 시 ✅ |
| `mode=production`에서 SoftHSM2 사용이 차단되는가? | ✅ (자동 거부) |
| 키가 JVM 힙 메모리에 존재하지 않는가? | ✅ (PKCS#11 핸들만 보유) |
| HSM 펌웨어가 CKM\_EDDSA를 지원하는가? | 초기화 시 자동 확인 ✅ |

### 3. PIN 관리

| 점검 항목 | 상태 |
| - | - |
| PIN이 `application.yml`에 없는가? | `NodewalletProperties`에 PIN 필드 없음 ✅ |
| PIN이 환경변수(`NW_HSM_PIN`)로 전달되는가? | ✅ |
| PIN이 사용 후 메모리에서 제거되는가? | `Pkcs11Config.zeroPin()` ✅ |
| Spring Actuator에서 PIN이 마스킹되는가? | 속성 자체가 없음 ✅ |

### 4. 요청 서명 무결성

| 점검 항목 | 상태 |
| - | - |
| 타임스탬프 윈도우 (60초) | 서버에서 강제 ✅ |
| 제어 문자 검증 (injection 방지) | `RequestSigner` 내장 ✅ |
| 본문 SHA-256 해시 포함 | 자동 ✅ |
| `verify_strict()` 호환 서명 | RFC 8032 준수 ✅ |

### 5. 망분리 (전자금융감독규정 제17조)

| 점검 항목 | 확인 필요 |
| - | - |
| SDK가 내부망에서만 노드월렛 API에 접근하는가? | 네트워크 설정 확인 |
| 외부 CDN/원격 서버로의 통신이 없는가? | SDK는 텔레메트리 미포함 ✅ |
| 노드월렛 API 서버가 DMZ에 위치하는가? | 배포 아키텍처 확인 |

### 6. 감사 추적

| 점검 항목 | 권장 조치 |
| - | - |
| API 호출 결과 로깅 | 성공/실패 모두 `requestId` 포함하여 로깅 |
| 서명 이벤트 로깅 | HSM 호출마다 타임스탬프, 키 레이블 기록 |
| 통합로그관리시스템 연동 | 구조화된 JSON 로그 사용 권장 |

### 7. 멱등성 키 사용

| 점검 항목 | 상태 |
| - | - |
| 이체 요청에 `reference_id` 필수 사용 | `TransferRequest` 생성자에서 강제 ✅ |
| 출금 요청에 `reference_id` 필수 사용 | `WithdrawalRequest` 생성자에서 강제 ✅ |
| 네트워크 오류 시 동일 `reference_id`로 재시도 | 개발자 가이드 참조 |

## KCMVP 관련 참고사항

Ed25519는 KCMVP 승인 알고리즘 목록에 포함되어 있지 않습니다.
SDK의 Ed25519 서명은 **API 인증** 목적으로 사용되며, **수탁 키 관리**(KCMVP 범위)와는 별도의 암호 경계입니다.

KCMVP 평가 시, SDK의 Ed25519는 운영환경 기능(operational environment function)으로 분류됩니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.