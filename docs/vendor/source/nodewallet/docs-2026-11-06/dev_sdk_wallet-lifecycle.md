> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 지갑 관리

> 사용자 지갑 생성·조회·잔액 확인

`client.wallets()`가 다루는 것은 **사용자 지갑(USER)** 한 종류뿐입니다.
집중 지갑(omnibus)과 가스대납 지갑(gas-payer)은 테넌트 부트스트랩 시 자동으로 만들어지는 싱글톤이며, 별도 API(`client.tenant().getOmnibusWallet()`, `client.tenant().getGasPayerWallet()`)로 조회합니다.
지갑 종류 전체 개념은 [아키텍처 — 지갑 종류](https://docs.nodeinfra.com/dev/architecture.md#지갑-종류)를 참조하세요.

| 메서드 | HTTP | 설명 |
| - | - | - |
| `client.wallets().create(request)` | `POST /v1/wallets` | 사용자 지갑 생성 |
| `client.wallets().list(params)` | `GET /v1/wallets` | 사용자 지갑 커서 페이지네이션 |
| `client.wallets().listAll(params)` | `GET /v1/wallets` | 전체 페이지 자동 순회 |
| `client.wallets().get(walletId)` | `GET /v1/wallets/{id}` | 지갑 상세 (잔액 포함) |
| `client.wallets().getBalance(walletId)` | `GET /v1/wallets/{id}/balance` | 잔액만 조회 |

## 상태 흐름

`WalletStatus` enum은 `ACTIVE`, `FROZEN`, `CLOSED`, 그리고 forward-compat용 `UNKNOWN` 변형을 가집니다. 상태 전이는 모두 운영자 측 작업이며 SDK에서 직접 트리거하지 않습니다.

```mermaid actions=false theme={null}
stateDiagram-v2
    direction LR
    [*] --> ACTIVE: create()
    ACTIVE --> FROZEN: 운영자 동결
    FROZEN --> ACTIVE: 운영자 해제
    ACTIVE --> CLOSED: 운영자 폐쇄
    CLOSED --> [*]
```

## 지갑 생성

```java theme={null}
WalletResponse wallet = client.wallets().create(
    new CreateWalletRequest("hot-wallet-1", Chain.SOLANA));

System.out.println("지갑 ID: "    + wallet.walletId());
System.out.println("입금 주소: "  + wallet.depositAddress().value());
System.out.println("초기 상태: "  + wallet.status()); // → WalletStatus.ACTIVE
```

`label`은 테넌트 안에서만 유효한 표시용 문자열입니다. `chain`은 현재 `Chain.SOLANA`만 지원합니다.

## 지갑 상세 조회

```java theme={null}
WalletResponse wallet = client.wallets().get(walletId);
// wallet.balances() → Map<String, Long>: {"NATIVE_SOL": 5_000_000_000L, "<USDC mint>": 100_000_000L}
// 단위는 token-native: SOL은 lamports(1 SOL = 1_000_000_000), SPL은 mint 소수점
```

`WalletResponse.balances()` 키는 `TokenId.value()` 결과와 같은 형식 — 네이티브 SOL은 `"NATIVE_SOL"`, SPL은 mint base58 주소입니다.

## 잔액만 조회

상세 객체를 다시 받지 않고 잔액만 갱신하려면 가벼운 엔드포인트를 사용합니다:

```java theme={null}
BalanceResponse balance = client.wallets().getBalance(walletId);
long sol = balance.balances().getOrDefault("NATIVE_SOL", 0L);
```

## 지갑 목록 조회

`status` 필터는 enum이 아닌 enum 값 자체를 받습니다. `cursor` 기반 페이지네이션이며, `page.hasMore()`가 `false`이면 마지막 페이지입니다.

```java theme={null}
ListResponse<WalletResponse> page = client.wallets().list(
    ListParams.builder()
        .limit(50)
        .status(WalletStatus.ACTIVE)
        .build());

for (WalletResponse w : page.items()) {
    System.out.println(w.walletId() + " " + w.label() + " — " + w.status());
}
```

전체 순회가 필요하면 `listAll()`이 페이지를 자동으로 따라갑니다:

```java theme={null}
for (WalletResponse w : client.wallets().listAll(
        ListParams.builder().status(WalletStatus.ACTIVE).build())) {
    process(w);
}
```

## 집중·가스대납 지갑 조회

테넌트당 정확히 1개씩 존재하며, `client.tenant()`로만 접근합니다.

```java theme={null}
OmnibusWalletResponse omni = client.tenant().getOmnibusWallet();
GasPayerWalletResponse gas = client.tenant().getGasPayerWallet();

long gasSol = gas.balances().getOrDefault("NATIVE_SOL", 0L);
if (gasSol < 100_000_000L) {                                   // < 0.1 SOL
    log.warn("가스대납 지갑 SOL 부족 (현재 {} lamports)", gasSol);
}
```

> [!NOTE]
>
> 집중·가스대납 지갑은 SDK로 생성·삭제할 수 없습니다. DB partial unique index로 테넌트당 1개가 강제됩니다. 운영 대시보드에서 SOL 잔액 임계치 알람을 걸 때 위 두 호출을 직접 폴링하세요 — SDK 내부 캐시는 출금·스윕 의식의 `authority_pubkey` 바인딩 용도로만 사용되며 외부에 노출되지 않습니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.