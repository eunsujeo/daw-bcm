> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 스케줄링

> @Scheduled를 활용한 잔액 모니터링, 입금 스윕, 키 로테이션 점검

## 잔액 모니터링

가상자산이용자보호법은 핫월렛 대비 콜드월렛 비율을 규정합니다.
주기적으로 잔액을 확인하여 임계값 위반 시 알림을 발생시킵니다.

```java theme={null}
@Service
@EnableScheduling
public class BalanceMonitor {

    private final NodewalletClient client;
    private final AlertService alertService;

    @Value("${monitoring.balance.threshold-sol:10000000000}")  // 10 SOL
    private long thresholdLamports;

    @Scheduled(fixedRate = 300_000)  // 5분 간격
    public void checkBalances() {
        var wallets = client.wallets().list(
            ListParams.builder().status(WalletStatus.ACTIVE).limit(100).build());

        for (var wallet : wallets.items()) {
            var balance = client.wallets().getBalance(wallet.walletId());
            Long solBalance = balance.balances().getOrDefault("SOL", 0L);

            if (solBalance < thresholdLamports) {
                alertService.warn("잔액 부족: wallet=%s, balance=%d lamports",
                    wallet.walletId(), solBalance);
            }
        }
    }
}
```

## 미처리 입금 스윕

스윕은 **지갑 단위 의식**입니다. `CREDITED` 입금을 스캔해 미스윕 지갑 집합을 추리고, 한 번의 batch 호출로 모두 스윕합니다 — 한 지갑에 누적된 N개의 입금은 한 batch·한 온체인 트랜잭션으로 묶입니다. 자세한 내용은 [스윕 가이드](https://docs.nodeinfra.com/dev/sdk/sweeps.md)를 참고하세요.

```java theme={null}
@Scheduled(fixedRate = 600_000)  // 10분 간격
public void sweepCreditedWallets() {
    var params = ListParams.builder().status(DepositStatus.CREDITED).limit(500).build();
    var distinctWallets = client.deposits().listAll(params).stream()
        .map(DepositDetail::walletId)
        .distinct()
        .toList();

    if (distinctWallets.isEmpty()) return;

    String reqId = "scheduled-sweep-" + LocalDate.now();
    SweepBatchResponse response = client.sweeps().sweepWallets(distinctWallets, reqId);

    for (int i = 0; i < distinctWallets.size(); i++) {
        SweepResult r = response.results().get(i);
        if (r.status() == SweepResultStatus.ACCEPTED) {
            log.info("스윕 인가: walletId={} batchId={} deposits={} amount={}",
                distinctWallets.get(i), r.batchId(), r.depositCount(), r.amount());
        } else {
            log.warn("스윕 거부: walletId={} code={}", distinctWallets.get(i),
                r.error() == null ? "UNKNOWN" : r.error().code());
        }
    }
}
```

## 키 로테이션 건강 점검

HSM 연결 상태와 서명 기능을 주기적으로 확인합니다.

```java theme={null}
@Scheduled(fixedRate = 60_000)  // 1분 간격
public void healthCheck() {
    try {
        // 테스트 서명 수행 — HSM이 응답하는지 확인
        byte[] testSig = signer.sign("healthcheck".getBytes());
        if (testSig.length != 64) {
            alertService.critical("HSM 서명 길이 이상: %d bytes", testSig.length);
        }
    } catch (Exception e) {
        alertService.critical("HSM 서명 실패: %s", e.getMessage());
    }
}
```

> [!NOTE]
>
> `@Scheduled` 작업은 기본적으로 단일 스레드에서 실행됩니다.
> 여러 스케줄 작업이 있는 경우 `ThreadPoolTaskScheduler`를 설정하세요.
>
> ```java theme={null}
> @Bean
> public TaskScheduler taskScheduler() {
>     ThreadPoolTaskScheduler scheduler = new ThreadPoolTaskScheduler();
>     scheduler.setPoolSize(3);
>     return scheduler;
> }
> ```


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.