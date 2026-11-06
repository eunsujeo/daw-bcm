> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# Spring Batch 대사

> 대규모 이체 내역 대사 (Reconciliation) 배치 처리

## 개요

대사(Reconciliation)는 **노드월렛 API의 이체/출금 기록**과 **금융기관 내부 원장**을 비교하여
불일치를 발견하는 프로세스입니다. Spring Batch는 대규모 데이터를 청크 단위로 처리하며,
실패 시 재시작 기능을 제공합니다.

## 아키텍처

```mermaid actions=false theme={null}
graph LR
    IR["ItemReader<br/>(노드월렛 API 페이지네이션)"]
    IP["ItemProcessor<br/>(은행 원장 비교)<br/>MATCH / MISMATCH / MISSING"]
    IW["ItemWriter<br/>(결과 DB 저장)"]

    IR --> IP --> IW
```

## 의존성 추가

```kotlin build.gradle.kts theme={null}
dependencies {
    implementation("org.springframework.boot:spring-boot-starter-batch")
}
```

## ItemReader — 노드월렛 API 읽기

```java theme={null}
public class NodewalletTransferReader implements ItemReader<TransferResponse> {

    private final NodewalletClient client;
    private Iterator<TransferResponse> currentPage;
    private String cursor;
    private boolean finished;

    @Override
    public TransferResponse read() {
        if (finished) return null;

        if (currentPage == null || !currentPage.hasNext()) {
            var page = client.transfers().list(
                ListParams.builder().limit(100).cursor(cursor).build());
            currentPage = page.items().iterator();

            if (page.hasMore()) {
                cursor = page.cursor();
            } else {
                finished = !currentPage.hasNext();
            }
        }

        return currentPage.hasNext() ? currentPage.next() : null;
    }
}
```

## ItemProcessor — 원장 비교

```java theme={null}
public class ReconciliationProcessor
        implements ItemProcessor<TransferResponse, ReconciliationResult> {

    private final BankLedgerRepository ledger;

    @Override
    public ReconciliationResult process(TransferResponse transfer) {
        var ledgerEntry = ledger.findByReferenceId(transfer.referenceId());

        if (ledgerEntry == null) {
            return new ReconciliationResult(transfer.transferId(),
                "MISSING_IN_LEDGER", transfer.amount(), 0L);
        }

        if (ledgerEntry.amount() != transfer.amount()) {
            return new ReconciliationResult(transfer.transferId(),
                "MISMATCH", transfer.amount(), ledgerEntry.amount());
        }

        return new ReconciliationResult(transfer.transferId(),
            "MATCH", transfer.amount(), ledgerEntry.amount());
    }
}
```

## Job 설정

```java theme={null}
@Configuration
public class ReconciliationJobConfig {

    @Bean
    public Job reconciliationJob(JobRepository jobRepository,
                                  Step reconciliationStep) {
        return new JobBuilder("reconciliationJob", jobRepository)
            .start(reconciliationStep)
            .build();
    }

    @Bean
    public Step reconciliationStep(JobRepository jobRepository,
                                    PlatformTransactionManager txManager,
                                    NodewalletTransferReader reader,
                                    ReconciliationProcessor processor,
                                    ReconciliationWriter writer) {
        return new StepBuilder("reconciliationStep", jobRepository)
            .<TransferResponse, ReconciliationResult>chunk(100, txManager)
            .reader(reader)
            .processor(processor)
            .writer(writer)
            .build();
    }
}
```

## T+1 야간 스케줄링

```java theme={null}
@Component
public class ReconciliationScheduler {

    private final JobLauncher jobLauncher;
    private final Job reconciliationJob;

    // 매일 02:00 KST 실행
    @Scheduled(cron = "0 0 2 * * *", zone = "Asia/Seoul")
    public void runDailyReconciliation() {
        var params = new JobParametersBuilder()
            .addString("date", LocalDate.now().minusDays(1).toString())  // T+1
            .addLong("timestamp", System.currentTimeMillis())
            .toJobParameters();

        jobLauncher.run(reconciliationJob, params);
    }
}
```

## 파티셔닝 (대규모 처리)

지갑 ID별로 분할하여 멀티스레드로 처리합니다:

```java theme={null}
@Bean
public Step partitionedStep(Step reconciliationStep) {
    return new StepBuilder("partitionedStep", jobRepository)
        .partitioner("reconciliationStep", walletPartitioner())
        .step(reconciliationStep)
        .taskExecutor(new SimpleAsyncTaskExecutor())
        .gridSize(8)  // 8개 스레드
        .build();
}
```

## 불일치 알림

```java theme={null}
@Component
public class ReconciliationAlertListener implements JobExecutionListener {

    @Override
    public void afterJob(JobExecution execution) {
        long mismatches = countMismatches(execution);
        if (mismatches > 0) {
            alertService.warn("대사 불일치 %d건 발견 (date=%s)",
                mismatches, execution.getJobParameters().getString("date"));
        }
    }
}
```

> [!WARNING]
>
> 대사 결과는 최소 5년간 보관해야 합니다 (전자금융감독규정).
> `ReconciliationResult` 테이블에 보관 정책을 설정하세요.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.