# 새 네트워크·토큰을 더하는 순서 — 사실 확인 (사용자 2026-11-30 — 정하지 않음)

[account.md](account.md) 5절 F1 표 설계 옆에 둔다. 정하지 않았고 추천도 적지 않는다.
- 사실은 근거 ID를 단다. 근거가 없거나 추론이면 "확인 필요"로 적는다.
- `kind: direct-test` 근거(sandbox·테스트넷 관찰)는 벤더 보장이 아니고 자동화 근거가 아니다.
- Dfns 문서 근거는 SaaS 공개 문서, 관찰은 SaaS sandbox다. 온프렘 릴리스에도 같은지는 확인 필요.

사용자 순서: 새 네트워크(예: Polygon)도 새 vault·키가 아니라 기존 것(Fireblocks는 재고의 vault, Dfns는 대상 네트워크와 형식이 맞는 재고의 키)에 그 네트워크 지갑을 '고객 수 + 여유'만큼(= 연결된 재고 + READY 재고 전부) 먼저 만든다 → 다 만들어지면 공개 목록에 올린다 → 이후 연결한다. 같은 주소여도 이 만드는 과정은 필요하다.

## 1. 지금 설계(3.5절)와 이 순서

| 순서 | 지금 설계 | 같은가 |
|---|---|---|
| 대상 | 재고 구성에 조합을 더하면 READY·ASSIGNED 재고 모두에 빠진 자원을 만든다(3.5절 보강). PENDING이던 재고는 READY가 된 뒤 같은 규칙 | 같음(연결된 재고 + READY 재고 전부) |
| 어디에 만드나 | Fireblocks는 재고의 vault에 — 그 네트워크 기본 자산 wallet이 없으면 먼저 만들고 그 뒤 토큰 wallet. Dfns는 재고에 저장한 키(EVM은 secp256k1 키)로 그 네트워크 지갑 — 이미 있으면 벤더 호출 없이 자산 행만(3.5절) | 같음 |
| 공개 | (네트워크, 자산) 조합마다 ① 그 조합 자산 행이 없는 READY·ASSIGNED 재고가 없고 ② 그 조합 자산 행이 있는 READY·ASSIGNED 재고가 하나 이상일 때 올린다(5.8절). 조합마다 따로 올리며, 같은 네트워크 여러 토큰을 함께 올리는 조건은 없다 | 같음 |
| 연결 | 연결 단위는 계정과 재고 하나다(3.4절). 보강 중에도 기존 공개 조합이 있으면 첫 주소 발급 때 공개 조합을 다 가진 READY 재고를 연결할 수 있다 — 아직 보강되지 않은 READY 재고도 연결될 수 있고, 연결되면 ASSIGNED 보강 대상이 된다. 이미 연결된 계정은 다시 연결하지 않고, 공개 뒤 같은 재고에서 새 조합 주소를 읽는다 | 사용자 순서와 다른 것은 첫 연결까지 새 조합 공개 뒤로 미루는 경우뿐이다 |
| 실패 | READY 재고의 실패는 그 재고를 버린다(3.2절). ASSIGNED 재고는 다음 선점에서 새 요청(새 멱등 키)으로 다시 만들고, 계속 실패하면 경보만 한다(3.3절) | 사용자 순서에는 실패 처리가 적혀 있지 않음 — 3절 |
| 형식이 다른 키가 필요한 네트워크 | 재고 키 종류는 EVM(secp256k1)·Solana(ed25519)다. Dfns에서 형식이 맞지 않는 키로는 지갑을 만들 수 없다(ed25519 키로 Ethereum 지갑 400 — DFNS-WALLET-21). 한 Fireblocks vault 안에서도 ETH_TEST5와 SOL_TEST의 키 알고리즘은 달랐다(FB-VAULT-19). 재고 키 종류에 없는 형식의 네트워크를 더하는 방법은 지금 설계에 없다 | 확인 필요 |

## 2. 기존 vault·키에 새 EVM 네트워크 지갑을 만들면 주소가 같은가

| 벤더 | 사실 | 근거 |
|---|---|---|
| Fireblocks | 한 vault에 ETH_TEST5·BASECHAIN_ETH_TEST5와 두 USDC 토큰 wallet을 만들자 네 주소가 모두 같았다 | FB-VAULT-11(direct-test) |
| Fireblocks | bulk로 만든 vault에서 ETH_TEST5·BASECHAIN_ETH_TEST5 주소가 같았다(3/3) | FB-VAULT-14(direct-test) |
| Fireblocks | ETH_TEST5·BASECHAIN_ETH_TEST5 기본 자산의 파생 경로는 둘 다 `[44, 1, vault id, 0, 0]`, 알고리즘 MPC_ECDSA_SECP256K1이었다 | FB-VAULT-19(direct-test) |
| Fireblocks | Ethereum·Base 밖 EVM 네트워크(예: Polygon)는 관찰 없음 | 확인 필요 |
| Dfns | 기존 키 id를 `signingKey.id`로 주면 새 키를 만들지 않고 재사용한다(Keys:Reuse 권한). 주소 형식이 같은 네트워크(예: Ethereum과 Polygon)는 같은 주소다 | DFNS-WALLET-04(문서) |
| Dfns | 한 키로는 네트워크마다 지갑을 하나만 만들 수 있다. 새 지갑은 같은 주소지만 두 체인의 자산은 Dfns에서 따로 추적된다 | DFNS-WALLET-07(문서) |
| Dfns | bulk Ethereum 지갑의 키로 만든 BaseSepolia 지갑 주소가 같았다(3/3, 100/100) | DFNS-WALLET-23·DFNS-WALLET-26(direct-test) |

## 3. 남는 실패 — 연결된 재고의 생성 응답 유실

연결된 재고(ASSIGNED)는 버리지 않는다(그 주소가 이미 계정에 있음 — 3.2·3.3절). 생성이 실제로 됐는데 응답을 잃은 뒤 새 요청을 보내면:
- Fireblocks: 이미 있는 자산 wallet을 다시 만들면 1026(HTTP 400), 기존 wallet을 돌려주지 않는다(FB-VAULT-03). 기본 자산·토큰 모두 같은 `POST /vault/accounts/{vaultAccountId}/{assetId}`다(FB-VAULT-01).
- Dfns: 같은 키·같은 네트워크로 다시 만들면 HTTP 400이었고 SDK 오류 코드가 없었다. 원 오류 본문은 확인하지 않았다(DFNS-WALLET-11, direct-test). 그래서 이 400을 다른 400과 가를 수 있는지, 본문에 기존 지갑 id가 있는지는 확인 필요다.
- 1026은 지갑이 있다는 것만 알려 준다. 토큰 wallet을 만들지 않은 vault로 토큰이 들어와도 그 vault 자산이 새로 생겼다(FB-VAULT-15, direct-test). 그래서 1026만으로 앞 생성 요청이 그 wallet을 만들었다고 특정할 수 없다.

같은 상황에서 쓸 수 있는 사실:
- Fireblocks: 자산 wallet 생성 호출은 Idempotency-Key(24시간)를 받는다(FB-VAULT-01). 같은 키의 요청에는 첫 요청의 응답(오류 포함)을 24시간 돌려준다(FB-IDEMP-01, FB-IDEMP-03). 지금 설계 3.3절은 다시 보낼 때 새 멱등 키를 쓴다.
- Dfns: 지갑 생성에는 멱등이 없다(DFNS-WALLET-03). 벤더 회신은 5xx·시간 초과 응답 뒤 다시 보내기 전에 List Wallets를 조회해 externalId를 클라이언트에서 대조하라는 것이다(DFNS-ANS-14). '이미 있음' 거절 뒤 키·네트워크로 찾는 방법은 회신에 없다.
- Dfns List Wallets는 limit·paginationToken·owner로만 조회하고 tags·externalId로 거를 수 없다(DFNS-WALLET-03). 응답 지갑의 address는 필수 필드가 아니다(DFNS-WALLET-10). 만든 직후 목록 반영·페이지 사이 누락은 확인 필요.
- Fireblocks 자산 wallet 주소 목록(`getVaultAccountAssetAddressesPaginated`)은 페이지형이고 limit 기본·최대값이 명시돼 있지 않다(FB-VAULT-04).

보충 2 멈춤의 처리 후보 — 사실 차이만:

| | 가: 거절 뒤 한 번 조회 | 나: 지금 설계 그대로 | 다: Fireblocks 1026을 완료로 봄 |
|---|---|---|---|
| 생성 호출 | 거절 뒤 조회로 찾으면 멈춤 | 다음 선점마다 새 생성 요청을 되풀이(3.3절) | 1026이면 멈춤 |
| 복구 조회 | Fireblocks: vault id·asset id로 주소 목록(FB-VAULT-04). Dfns: List Wallets를 끝까지 읽고 그 키(`signingKey`)·네트워크 지갑을 찾음(DFNS-WALLET-03·DFNS-WALLET-10) | 없음 | 없음 |
| 조회를 시작할 조건 | Fireblocks는 1026으로 가를 수 있다(FB-VAULT-03). Dfns는 '이미 있음' 400을 다른 400과 가를 수 있는지 확인 필요(DFNS-WALLET-11) | 해당 없음 | Fireblocks만 |
| 저장할 값 | 찾은 지갑·주소가 그 대상 하나로 정해지고 주소 검사(5.5절 형식·중복, Fireblocks 토큰은 기본 주소와 같음)와 지금 자산 대응(3.5절)을 통과해야 저장할 수 있다. Dfns 목록의 address는 선택 필드다(DFNS-WALLET-10) | 해당 없음 | 기본 자산 wallet의 1026: 그 네트워크 기본 주소가 아직 없어 5.5절 주소를 채울 값이 없다. 토큰 wallet의 1026: 기본 주소는 있지만 토큰 주소와 같은지 확인할 값이 없다 — 같다는 것은 테스트넷 관찰뿐(FB-VAULT-11·FB-VAULT-21, direct-test). Dfns는 지갑 id(5.5절 `vndr_ref`)가 필요하고 400 응답에 있는지는 확인 필요 |
| 그 조합 공개 | 조회로 저장한 뒤에도 모든 대상 재고가 5.8절을 채워야 한다 | 계속 실패하면 그 재고가 채워지지 않아 공개되지 않는다(5.8절 ①) | 위 저장할 값의 조건을 받아들일 때만 |
| 사람 처리 | 조회로 저장한 경우는 없음. 찾지 못하거나 주소를 정하지 못할 때의 재조회·사람 처리는 정해지지 않음 | 지금 설계에 절차가 없다 — 계속 실패하면 그 조합이 공개되지 않은 채 남는다 | Dfns 쪽은 가·나에 따름 |

## 4. 기존 네트워크에 새 토큰

| 벤더 | 사실 | 근거 |
|---|---|---|
| Fireblocks | 지금 설계는 기존 vault마다 토큰 wallet을 하나씩 만들고(3.5절), 연결된 재고 포함 전부 만든 뒤 공개한다 — 1절과 같은 구조다. 응답 유실 뒤 새 요청은 1026 | FB-VAULT-01, FB-VAULT-03 |
| Fireblocks | 새 vault를 만드는 bulk API에 토큰을 넣으면 400 "Mass vault accounts creation is only supported for base assets"였다 — 테스트넷 관찰이고, 명세에는 토큰 허용 여부가 없다 | FB-VAULT-14(direct-test), FB-VAULT-08 |
| Fireblocks | 토큰 wallet이 없던 vault(자산 조회 404)로 USDC를 보내자 받는 거래가 COMPLETED였고 그 vault 자산에 USDC가 새로 생겼다. 같은 vault로 들어온 USDC 0.01이 잔액에 잡힌 관찰도 있다. 명시적 생성 요청 없이 송금·sweep할 수 있는지는 확인 필요 | FB-VAULT-15·FB-VAULT-12(direct-test) |
| Dfns | 지금 설계는 토큰마다 벤더 호출이 없다(그 네트워크 지갑이 있으면 자산 행만, 5.6절). 그래서 '이미 있음' 실패가 없다 | ERC-20 송금 요청은 지갑 id 경로에 kind·contract·to·amount를 준다(DFNS-TX-03). "토큰 켜기가 필요 없다"는 문서 근거는 없다 — 확인 필요 |

## 5. 확인 필요 목록

1. Fireblocks: Ethereum·Base 밖 EVM 네트워크(예: Polygon)도 같은 vault에서 같은 주소인지.
2. 재고 키 종류(secp256k1·ed25519)에 없는 형식의 네트워크를 더하는 방법.
3. Dfns: 같은 키·같은 네트워크 재생성 400의 원 오류 본문 — 다른 400과 가를 수 있는지, 기존 지갑 id가 있는지, 온프렘에서도 같은지.
4. Dfns: 만든 직후 List Wallets 반영 지연·페이지 사이 누락.
5. 가에서 조회로도 찾지 못하거나 주소를 정하지 못할 때의 처리.
6. Dfns: ERC-20 토큰마다 지갑 쪽 설정이 필요 없다는 문서 근거.
7. Fireblocks: 명시적 토큰 wallet 생성 없이 생긴 자산(FB-VAULT-15)의 송금·sweep 가능 여부.
8. Dfns 문서 근거(DFNS-WALLET-04·DFNS-WALLET-07)와 sandbox 관찰이 온프렘 릴리스에도 맞는지.
