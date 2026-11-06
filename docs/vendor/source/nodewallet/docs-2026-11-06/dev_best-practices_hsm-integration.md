> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# HSM 연동 가이드

> 개발 환경(SoftHSM2)과 운영 환경(하드웨어 HSM) 설정

## 아키텍처

**개발:**

```mermaid actions=false theme={null}
graph LR
    A["Pkcs11Ed25519Signer"] --> B["SunPKCS11 wrapper"] --> C["libsofthsm2.so"] --> D["SoftHSM2 토큰"]
```

**운영:**

```mermaid actions=false theme={null}
graph LR
    A["Pkcs11Ed25519Signer"] --> B["SunPKCS11 wrapper"] --> C["libCryptoki2.so"] --> D["Thales Luna / Utimaco"]
```

동일한 Java 코드, 다른 네이티브 라이브러리 경로. 프라이빗 키는 PKCS#11 토큰 내부에서만 관리됩니다.

## 개발 환경: SoftHSM2 + Botan

### 설치 요구사항

SoftHSM2는 **Botan 백엔드**로 빌드해야 Ed25519(CKM\_EDDSA)를 지원합니다.
OpenSSL 백엔드는 CKM\_EDDSA를 정상적으로 노출하지 않습니다.

```bash theme={null}
# Ubuntu 22.04 — Botan 의존성 설치
sudo apt-get install libbotan-2-dev

# SoftHSM2 소스 빌드 (Botan 백엔드)
cmake -DWITH_CRYPTO_BACKEND=botan -DENABLE_EDDSA=ON ..
make && sudo make install
```

### 토큰 초기화 및 키 임포트

```bash theme={null}
# 토큰 생성
softhsm2-util --init-token --free --label nodewallet-dev --pin 1234 --so-pin 5678

# 개발용 키 임포트 (setup-softhsm.sh 스크립트 사용)
./sdk/scripts/setup-softhsm.sh
```

### Spring Boot 설정

```yaml application.yml theme={null}
nodewallet:
  mode: dev
  signing:
    pkcs11:
      library: /usr/local/lib/softhsm/libsofthsm2.so
      slot: 0
      key-label: nodewallet-signing-key
```

```bash theme={null}
export NW_HSM_PIN=1234
```

## 운영 환경: Thales Luna

### 요구사항

| 항목 | 최소 버전 |
| - | - |
| Luna Network HSM | 펌웨어 7.8.0+ |
| Luna Client | 10.5+ |
| CKM\_EDDSA | 지원 필수 |

### 설정

```yaml application.yml theme={null}
nodewallet:
  mode: production
  signing:
    pkcs11:
      library: /usr/safenet/lunaclient/lib/libCryptoki2_64.so
      token-label: nodewallet-prod
      key-label: nodewallet-signing-key
```

### 키 생성 (HSM 내부)

운영 환경에서는 키를 **HSM 내부에서 직접 생성**해야 합니다. 외부에서 생성하여 임포트하면 안 됩니다.

```bash theme={null}
# Luna cmu를 사용한 Ed25519 키 생성
cmu generatekeypair -keyType=EC_EDWARDS -curveName=Ed25519 \
    -label=nodewallet-signing-key -extractable=false
```

## 운영 환경: Utimaco CryptoServer

### 요구사항

| 항목 | 최소 버전 |
| - | - |
| CryptoServer | 펌웨어 5.0+ |
| EdDSA 라이선스 패키지 | 필수 |

### 설정

```yaml application.yml theme={null}
nodewallet:
  mode: production
  signing:
    pkcs11:
      library: /opt/utimaco/lib/libcs_pkcs11_R3.so
      slot: 0
      key-label: nodewallet-signing-key
```

> [!WARNING]
>
> `nodewallet.mode=production`으로 설정 시, SoftHSM2 라이브러리 경로는 **자동 거부**됩니다.
> 운영 환경에서는 반드시 하드웨어 HSM을 사용하세요.

## PIN 관리

| 환경 | PIN 전달 방식 |
| - | - |
| 개발 | `NW_HSM_PIN` 환경변수 |
| 운영 (Luna) | PED 인증 (PIN 불필요) 또는 환경변수 |
| 운영 (Utimaco) | `NW_HSM_PIN` 환경변수 또는 파일 디스크립터 |

> [!WARNING]
>
> PIN은 절대로 `application.yml`에 직접 입력하지 마세요.
> 환경변수(`NW_HSM_PIN`)를 통해 전달해야 합니다.
> PIN은 PKCS#11 세션 인증 후 즉시 메모리에서 제거됩니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.