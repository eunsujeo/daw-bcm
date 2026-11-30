# 새 네트워크·토큰을 더하는 순서 — 사실 확인 (사용자 2026-11-30 — 정하지 않음)

[account.md](account.md) 5절 F1 표 설계 옆에 둔다. 정하지 않았고 추천도 적지 않는다.
- 사실은 근거 ID를 단다. 근거가 없거나 추론이면 "확인 필요"로 적는다.
- `kind: direct-test` 근거(sandbox·테스트넷 관찰)는 벤더 보장이 아니고 자동화 근거가 아니다.

사용자 순서: 새 네트워크(예: Polygon)도 새 키가 아니라 기존 키(Fireblocks vault, Dfns 키)에 그 네트워크 지갑을 '고객 수 + 여유'만큼(= 연결된 재고 + READY 재고 전부) 먼저 만든다 → 다 만들어지면 공개 목록에 올린다 → 이후 연결한다. 같은 주소여도 이 만드는 과정은 필요하다.

## 1. 지금 설계(3.5절)와 이 순서

| 순서 | 지금 설계 | 같은가 |
|---|---|---|
| 대상 | 재고 구성에 조합을 더하면 READY·ASSIGNED 재고 모두에 빠진 자원을 만든다(3.5절 보강). PENDING이던 재고는 READY가 된 뒤 같은 규칙 | 같음(연결된 재고 + READY 재고 전부) |
| 키 | 기존 재고의 vault·키에 만든다 — Fireblocks는 vault에 그 네트워크 기본 자산 wallet이 없으면 먼저 만들고 그 뒤 토큰 wallet, Dfns는 그 재고의 키로 지갑(그 네트워크 지갑이 이미 있으면 벤더 호출 없이 자산 행만) | 같음 |
| 공개 | 빠진 READY·ASSIGNED 보강이 없고 그 조합 자원이 있는 재고가 하나 이상일 때 공개 목록에 올린다(5.8절 ①②) | 같음 |
| 연결 | 보강 중에도 발급은 멈추지 않는다. 새 계정은 공개 조합을 다 가진 READY 재고에 연결되고(3.4절), 아직 보강되지 않은 READY 재고도 연결될 수 있다 — 연결되면 ASSIGNED 보강 대상이 된다 | 다른 곳: 이 순서의 '공개 뒤 연결'은 새 조합 기준이고, 지금 설계는 새 조합 공개 전에도 기존 공개 조합으로 연결한다 |
| 실패 | READY 재고의 실패는 그 재고를 버린다(3.2절). ASSIGNED 재고는 다음 선점에서 새 요청(새 멱등 키)으로 다시 만든다(3.3절) | 이 순서에 실패 처리는 적혀 있지 않음 — 3절 |
| 새 키가 필요한 네트워크 | 재고 구성의 키 종류는 EVM(secp256k1)·Solana(ed25519)다. 키 형식이 다른 네트워크에는 그 키를 쓸 수 없다(ed25519 키로 Ethereum 지갑 400 — DFNS-WALLET-21). 지금 키 종류에 없는 형식의 네트워크를 더하는 방법은 지금 설계에 없다 | 이 순서의 '기존 키'가 맞지 않는 경우 — 확인 필요 |

## 2. 기존 키에 새 EVM 네트워크 지갑을 만들면 주소가 같은가

| 벤더 | 사실 | 근거 |
|---|---|---|
| Fireblocks | 한 vault에 ETH_TEST5·BASECHAIN_ETH_TEST5와 두 USDC 토큰 wallet을 만들자 네 주소가 모두 같았다 | FB-VAULT-11(direct-test) |
| Fireblocks | ETH_TEST5·BASECHAIN_ETH_TEST5 기본 자산의 파생 경로는 둘 다 `[44, 1, vault id, 0, 0]`, 알고리즘 MPC_ECDSA_SECP256K1이었다 | FB-VAULT-19(direct-test) |
| Fireblocks | Polygon 등 Ethereum·Base 밖 EVM 네트워크는 관찰 없음 | 확인 필요 |
| Dfns | 기존 키의 `signingKey.id`로 지갑을 만들면 새 키를 만들지 않고, 주소 형식이 같은 네트워크(예: Ethereum과 Polygon)는 같은 주소다 | DFNS-WALLET-04(문서) |
| Dfns | bulk Ethereum 지갑의 키로 만든 Base 지갑 주소가 같았다(3/3, 100/100) | DFNS-WALLET-23·DFNS-WALLET-26(direct-test) |

## 3. 남는 실패 — 연결된 재고의 생성 응답 유실

맞다. 연결된 재고(ASSIGNED)는 버릴 수 없고(그 주소가 이미 계정에 있음), 생성이 실제로 됐는데 응답을 잃은 뒤 새 요청을 보내면 '이미 있음'으로 거절된다.
- Fireblocks: 이미 있는 자산 wallet을 다시 만들면 1026(HTTP 400), 기존 wallet을 돌려주지 않는다(FB-VAULT-03). 자산 wallet 생성은 기본 자산·토큰 모두 같은 `POST /vault/accounts/{vaultAccountId}/{assetId}`다(FB-VAULT-01).
- Dfns: 같은 키·같은 네트워크로 다시 만들면 HTTP 400, SDK 오류 코드 없음(DFNS-WALLET-11, SaaS sandbox direct-test — 온프렘은 확인 필요).
- 응답 유실이 아니라 거절·주소 이상으로 끝난 경우도 지금 설계(3.3절)는 같은 대상을 새 요청으로 다시 보낸다.

같은 상황에서 쓸 수 있는 사실:
- Fireblocks: 자산 wallet 생성 호출은 Idempotency-Key(24시간)를 받는다(FB-VAULT-01). 같은 키의 요청에는 첫 요청의 응답(오류 포함)을 24시간 돌려준다(FB-IDEMP-01, FB-IDEMP-03). 지금 설계 3.3절은 다시 보낼 때 새 멱등 키를 쓴다.
- Dfns: 지갑 생성에는 멱등이 없다(DFNS-WALLET-03). 5xx·시간 초과 뒤에는 List Wallets로 대조하는 것이 벤더 권장 복구다(DFNS-ANS-14).

보충 2 멈춤의 처리 후보 — 사실 차이만:

| | 가: '이미 있음'일 때만 한 번 조회 | 나: 그대로(경보만) | 다: Fireblocks 1026을 완료로 봄 |
|---|---|---|---|
| Fireblocks 호출 | vault id·asset id로 그 자산 wallet의 주소 목록 조회(`getVaultAccountAssetAddressesPaginated` — FB-VAULT-04) | 없음 | 없음 |
| Dfns 호출 | List Wallets(필터는 limit·paginationToken·owner뿐, tags·externalId로 못 거름 — DFNS-WALLET-03, 응답 지갑에 network·signingKey 있음 — DFNS-WALLET-10)를 끝까지 읽고 그 키·네트워크 지갑을 찾음 | 없음 | 적용 안 됨 — 지갑 id(5.5절 `vndr_ref`)가 있어야 하는데 400 응답에 없다 |
| 판단 근거의 종류 | 조회 결과(벤더 권장 복구 DFNS-ANS-14) | 없음 | 1026의 뜻은 문서(FB-VAULT-03). 주소 = 같은 vault 기본 주소는 테스트넷 관찰뿐(FB-VAULT-11·FB-VAULT-20·FB-VAULT-21, direct-test — 자동화 근거 아님) |
| 그 조합 공개 | 조회로 찾으면 붙여 공개 가능 | 그 재고가 채워지지 않아 공개되지 않는다(5.8절 ①) | Fireblocks는 공개 가능, Dfns는 가·나 중 하나가 따로 필요 |
| 사람 처리 | 없음(못 찾으면 다시 같은 처리 — 확인 필요) | 공개하려면 따로 필요 | Dfns 쪽은 가·나에 따름 |

## 4. 기존 네트워크에 새 토큰

| 벤더 | 구조 | 근거 |
|---|---|---|
| Fireblocks | 같은 구조다. vault마다 토큰 wallet을 만들고(bulk에 넣을 수 없음), 연결된 재고 포함 전부 만든 뒤 공개한다. 응답 유실 뒤 새 요청은 1026 | FB-VAULT-01, FB-VAULT-14, FB-VAULT-03 |
| Fireblocks | 토큰 wallet을 만들지 않은 vault로 들어온 USDC도 그 vault 잔액에 잡혔다. 토큰 wallet 없이 송금·sweep할 수 있는지는 확인 필요 | FB-VAULT-12(direct-test) |
| Dfns | 지금 설계는 토큰마다 벤더 호출이 없다(그 네트워크 지갑이 있으면 자산 행만, 5.6절). 그래서 '이미 있음' 실패가 없다 | ERC-20 송금 요청은 지갑 id 경로에 kind·contract·to·amount를 준다(DFNS-TX-03) — 토큰마다 지갑 설정을 요구하는 칸은 없다. "토큰 켜기가 필요 없다"는 문서 근거는 없다 — 확인 필요 |

## 5. 확인 필요 목록

1. Fireblocks: Ethereum·Base 밖 EVM 네트워크(예: Polygon)도 같은 vault에서 같은 주소인지.
2. 지금 재고 키 종류(secp256k1·ed25519)에 없는 형식의 네트워크를 더하는 방법.
3. Dfns 같은 키·같은 네트워크 재생성 400이 온프렘에서도 같은지.
4. 가에서 조회로도 못 찾을 때의 처리.
5. Dfns: ERC-20 토큰마다 지갑 쪽 설정이 필요 없다는 문서 근거.
6. Fireblocks: 토큰 wallet 없이 들어온 토큰(FB-VAULT-12)의 송금·sweep 가능 여부.
