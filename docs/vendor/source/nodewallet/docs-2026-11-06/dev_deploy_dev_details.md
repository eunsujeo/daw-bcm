> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 개발 환경 상세

> 요구사항, 첫 API 호출, 문제 해결

## 요구사항

* Docker 24+
* Docker Compose v2
* 8GB RAM 이상

## 스택 기동

개발 이미지는 저장소에서 직접 빌드합니다 (`services/compose.dev.yml`, 사전 빌드 이미지 없음):

```bash theme={null}
just devmode-up
```

## 첫 API 호출

```bash theme={null}
# justfile의 curl 레시피 사용 (자동 Ed25519 서명)
just curl GET /supported_tokens
just curl POST /wallets '{"label":"test","chain":"solana"}'
just curl GET /wallets
```

또는 SDK를 사용합니다:

```java theme={null}
var client = NodewalletClient.builder()
    .baseUrl("http://localhost:8090")
    .tenantId(UUID.fromString("feb25b82-d7d5-d222-d88d-fa80b2de7c1c"))
    .signer(Pkcs11Ed25519Signer.open(devConfig))
    .allowInsecureHttp(true)
    .build();

var wallet = client.wallets().create(new CreateWalletRequest("test", Chain.SOLANA));
```

## 문제 해결

**포트 충돌:** 8090, 8085, 8088, 8899 포트가 이미 사용 중인지 확인

```bash theme={null}
lsof -i :8090 :8085 :8088 :8899
```

**헬스 체크 실패:** 서비스 시작에 30초 이상 소요될 수 있습니다

```bash theme={null}
docker compose -f services/compose.dev.yml logs -f
```

**DB 초기화 실패:** 볼륨 삭제 후 재시작

```bash theme={null}
docker compose -f services/compose.dev.yml down -v
just devmode-up
```


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.