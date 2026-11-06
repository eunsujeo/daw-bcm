> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# Spring Cloud Config

> 다중 환경 PKCS#11 설정, Vault 연동, 무중단 설정 갱신

## 개요

운영 환경이 여러 개인 경우 (개발, 스테이징, 운영) PKCS#11 설정을 중앙에서 관리하고,
HSM PIN 로테이션을 재시작 없이 적용할 수 있습니다.

## Config Server 설정

```yaml theme={null}
# config-server/application.yml
spring:
  cloud:
    config:
      server:
        git:
          uri: https://git.internal.bank.co.kr/config-repo
          search-paths: nodewallet/{profile}
```

## 환경별 PKCS#11 설정

```yaml theme={null}
# config-repo/nodewallet/dev.yml
nodewallet:
  signing:
    pkcs11:
      library: /usr/local/lib/softhsm/libsofthsm2.so
      slot: 0
      key-label: nodewallet-signing-key

# config-repo/nodewallet/prod.yml
nodewallet:
  signing:
    pkcs11:
      library: /usr/safenet/lunaclient/lib/libCryptoki2_64.so
      token-label: nodewallet-prod
      key-label: nodewallet-signing-key
```

## HashiCorp Vault 연동

HSM PIN을 Vault에서 동적으로 주입합니다:

```yaml application.yml theme={null}
spring:
  cloud:
    vault:
      uri: https://vault.internal.bank.co.kr
      authentication: approle
      app-role:
        role-id: ${VAULT_ROLE_ID}
        secret-id: ${VAULT_SECRET_ID}
      kv:
        backend: secret
        default-context: nodewallet
```

```bash theme={null}
# Vault에 PIN 저장
vault kv put secret/nodewallet hsm_pin=actual-hsm-pin
```

```java theme={null}
// Vault에서 PIN 읽기
@Bean
public Ed25519Signer signer(NodewalletProperties props,
                              @Value("${hsm_pin}") String pin) {
    char[] pinChars = pin.toCharArray();
    try {
        return Pkcs11Ed25519Signer.open(new Pkcs11Config(
            "Luna", props.getSigning().getPkcs11().getLibrary(),
            0, props.getSigning().getPkcs11().getTokenLabel(),
            pinChars, props.getSigning().getPkcs11().getKeyLabel()));
    } finally {
        Arrays.fill(pinChars, '\0');
    }
}
```

## @RefreshScope — 무중단 설정 갱신

PIN 로테이션 시 서버 재시작 없이 Signer를 교체합니다:

```java theme={null}
@Configuration
public class RefreshableSignerConfig {

    @Bean
    @RefreshScope
    public Ed25519Signer ed25519Signer(NodewalletProperties props) {
        // RefreshScope 빈은 /actuator/refresh 호출 시 재생성됩니다
        // Vault에서 새 PIN을 읽어 PKCS#11 세션을 다시 열기
        return createSigner(props);
    }
}
```

```bash theme={null}
# PIN 로테이션 후 갱신 트리거
vault kv put secret/nodewallet hsm_pin=new-pin-value
curl -X POST http://localhost:8080/actuator/refresh
```

## Spring Cloud Bus — 다중 인스턴스 동시 갱신

여러 인스턴스가 동시에 설정을 갱신해야 하는 경우:

```yaml theme={null}
spring:
  cloud:
    bus:
      enabled: true
  rabbitmq:
    host: rabbitmq.internal.bank.co.kr
```

```bash theme={null}
# 모든 인스턴스에 갱신 브로드캐스트
curl -X POST http://any-instance:8080/actuator/busrefresh
```

> [!WARNING]
>
> `@RefreshScope`로 Signer를 교체하면 진행 중인 서명 요청이 실패할 수 있습니다.
> Blue-Green 배포 또는 롤링 업데이트를 통해 안전하게 전환하는 것을 권장합니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.