# daw-bcm

수탁 지갑의 온체인 자산 이동 단일 창구(BCM). 작업 안내는 [CLAUDE.md](CLAUDE.md).

    git submodule update --init   # 처음 받으면 먼저(Dfns SDK 소스)
    ./gradlew build          # 시험·형식 검사(Docker 필요 — 시험 DB를 Testcontainers로 띄움)
    docker compose up -d     # 로컬 PostgreSQL·Kafka
