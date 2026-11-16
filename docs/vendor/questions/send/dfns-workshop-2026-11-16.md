# Dfns — 워크숍 후속: 이중 래핑 키, 콜드·핫 서명 통제, HSM 안 quorum (Slack, 한글 검토본)

> 내부 메모 — 영문 원문: [dfns-workshop-2026-11-16.en.md](dfns-workshop-2026-11-16.en.md).
> 상태: 사용자 휴가 중 우리 쪽 다른 담당자가 워크숍을 진행했다. 워크숍 다음 날 그 담당자가 Slack에 정리 글을 올렸고, Dfns가 같은 스레드에 답했다. 수령일은 사용자가 공유한 2026-11-16. 사람 이름·핸들은 역할로 바꿨다.
> 근거: DFNS-ANS-38 ~ DFNS-ANS-43(evidence.yaml). 관련 질문: [DQ-51](../onprem.md).

### 우리 쪽 정리 글(워크숍 다음 날) — 그대로 옮긴 번역

> 어제 워크숍과 솔루션 설계의 최신 정보를 공유해 주셔서 감사합니다.
>
> 어제 남은 주제 몇 가지를 간단히 정리합니다.
>
> 이중 래핑 키: 키는 서명 HSM에서 이중으로 래핑된 형태로 export되어 데이터베이스에 저장되며, HSM 저장 한도를 해결하고 접근 통제를 강화합니다. [Dfns solutions] 이것을 왜, 어떻게 설계했는지 여기 공유해 주실 수 있나요?
> 콜드 서명: 두 번째 래핑 계층이 YubiHSM과 함께 Apple M5 기반 환경으로 통제되는지. [Dfns solutions] 왜 Mac을 골랐는지도 여기 공유해 주실 수 있을 것입니다.
> 핫 서명: 같은 수준의 보호·승인 통제가 거기서는 어떻게 구현되는지. [Dfns solutions]
> Quorum 강제: 정책을 proxy가 아니라 HSM 안에서 강제. 지금은 키 관리 계층의 SKA + SLIP-10과 별도의 애플리케이션 수준 정책 계층을 가장 견고한 방식으로 보고 계십니다. securosys와 우리 [Reference customer]와 아주 가깝게 일하는 [Dfns Securosys lead]를 불렀습니다.

### 받은 Dfns 회신(2026-11-16) — 그대로 옮긴 번역

> [our team]과 팀 여러분, 안녕하세요.
>
> 1/ 이중 래핑 키에 관해:
>
> YubiHSM은 상주 객체를 제한된 수만 담을 수 있고, 이 모델에 필요한 네이티브 HD 지갑 seed와 자식 파생을 제공하지 않습니다. 그래서 Offline Signer는 HSM에 묶인 자산 키의 동적 catalog를 HSM 밖에 둡니다. 그 catalog의 자산 키는 키 래핑으로 암호화된 채 남습니다.
>
> 1. YubiHSM이 각 자산 키를 fleet 래핑 키로 래핑합니다. 그 결과 blob은 암호화된 채 남고 fleet 안의 인가된 HSM만 가져올(import) 수 있습니다..
> 2. 키 생성 때, 인가된 Mac이 이미 래핑된 그 blob을 Mac Secure Enclave가 보호하는 fleet 자료에서 파생한 catalog 키로 한 번 더 암호화합니다..
> 3. 보통 서명 세션에서는 인가된 Mac이 바깥 계층을 벗기고 YubiHSM이 안쪽의 래핑된 자산 키를 가져와 씁니다. 임시 HSM 객체는 사용 뒤 지워집니다..
> 이것은 catalog 기반 키 사용에 두 접근 영역을 만듭니다. 인가된 Mac은 바깥 catalog 계층을 풀고, fleet YubiHSM은 안쪽 키를 풀어 씁니다. 이 경로에 대한 논리적 2-of-2 통제로, 통제의 단단한 경계를 만듭니다. HSM은 인가된 Mac 없이 자산에 서명할 수 없고, Mac도 마찬가지로 HSM 없이 키 자료를 쓸 수 없습니다.
>
> 참고: 정책에 의한 거래 승인은 별개의 통제로 남고 DFNS policy engine으로 관리됩니다. 정책은 제대로 승인된 거래를 만들 수 있게 합니다. 제안한 Validation Tool은 에어갭 워크플로에서 clear signing의 위험을 줄이도록 설계됐습니다. 검증은 심층 방어(defense in depth) 무결성 확인입니다.
>
> 2/ 콜드 서명과 MacOS + YubiHSM 선택에 관해
>
> YubiHSM 2 또는 YubiHSM 2 FIPS 2.4 모듈은 직접 키 접근과 무결성 등급의 암호 기능을 제공합니다. 이 장치는 암호 무결성과 물리적 변조에 대해 FIPS 140-3의 가장 높은 기준을 받았습니다. 운영용 YubiKey는 독립된 접근 자격 증명입니다. 모든 키는 HSM에 묶여 있고 서명 작업은 YubiHSM 안에서만 일어납니다.
>
> 에어갭을 운영한다는 것은 자산 키와 HSM을 활성화하는 자격 증명 둘 다를 통제한다는 뜻입니다. 통제되지 않는 애플리케이션 자격 증명은 그렇지 않으면 인가되지 않은 메시지에 직접 서명하게 할 수 있습니다. Offline Signer는 보통 DFNS 워크플로가 준비한, DFNS가 증명한(attested) 요청 batch만 처리하며, 이것이 스테이션에 신뢰할 수 없거나 바뀐 입력에 대한 로컬 거부권을 줍니다.
>
> 반대도 성립합니다. fleet YubiHSM은 인가되지 않은 통제 장치로는 서명에 활성화될 수 없습니다. Secure Enclave는 export할 수 없는 fleet·인증 자료를 등록된 Mac에 묶어, 거래 서명 흐름 동안의 등록과 복호화에 쓰게 합니다.
>
> 코드 배포와 무결성은 키 오용 다음의 주요 위험입니다. HSM에 인증하는 소프트웨어는 변조에 저항해야 하고 충돌이나 다른 위반이 있으면 닫힌 쪽으로 실패(fail closed)해야 합니다. macOS에서는 Apple 코드 서명과 Gatekeeper가 이 기준을 제공합니다. 보호가 꺼지거나 바이너리가 변조되면 macOS는 애플리케이션 실행을 거부합니다. 여기서 Apple 무결성 기능이 없다면, 인가된 지시와 자격 증명 오용을 둘러싼 위의 모든 통제는 바이너리 변조로 쉽게 우회될 수 있습니다.
>
> 그래서 HSM을 서명에 활성화하려면 Macbook 로그인, Touch ID, 운영용 YubiKey가 모두 엄격히 요구됩니다. 서명·공증된 코드, hardened runtime, Keychain 접근 통제가 애플리케이션과 관련 통제·자격 증명을 보호합니다.
>
> Apple Silicon M5와 MIE는 YubiKey, PIN, passphrase를 포함한 HSM 자격 증명과 임시 세션 비밀에 심층 방어를 제공합니다. 메모리 손상 사건에서 M5 보호 장치는 Offline Signer 애플리케이션의 비밀이 조작되거나 유출되는 것을 막습니다.
>
> 3/ 핫 서명에 관해: 간단히, 온라인 MPC나 온라인 HSM 처리의 통제는 비슷하지만 배포 모델에 따라 다릅니다. 둘 다 거래를 만들 때의 DFNS 정책 강제, 전송 중 무결성을 위한 증명된(attested) payload, 정책과 사용자의 maker/checker 무결성 검토를 위한 Governance Engine 사용 선택, 그리고 최종 바이트 수준 거래 검토를 위한 validation gate를 공유합니다
>
> 4/ HSM 안 quorum 강제에 관해:
>
> 넓게 보면 에어갭 배포에는 여러 유형이 있지만, 예산과 성격이 다른 두 범주로 나뉩니다: 랙형과 데스크톱형. Securosys Primus 장비는 primary·secondary 장비를 갖춘 통제 장치와 함께 보안 랙에 들어가야 합니다. 반면 MacOS + YubiHSM 데스크톱 구성은 여러 개의 내구성 있는 복제본과 함께 금고에 보관할 수 있습니다. 우리 목표는 비슷한 통제와 기능을 운영하는 것이지만 각각 장단점이 있는 것은 분명합니다. 그래서 우리는 랙 중심과 데스크톱 중심 솔루션을 둘 다 지원합니다.
>
> Securosys SKA 같은 시스템을 통한 quorum 강제 정책은 강력합니다. 바로 그 이유로 우리는 여러 고객과 SKA 사용을 적극적으로 진행하고 있습니다. SKA 승인자 자격 증명이 HSM 자격 증명과 따로 보관될 때 SKA 서명은 HSM 자격 증명 오용 위험을 줄입니다. 애플리케이션 인증에 passphrase나 인증서만 제공하는 다른 온라인 HSM과 비교하면 SKA는 분명한 장점이 있습니다.
>
> 그러나 SKA 방식만 쓸 때의 단점 하나는, HSM이 여전히 암호 거래 수준이 아니라 메시지 서명자 수준에서 동작한다는 것입니다. 메시지를 승인할 때 SKA 자격 증명은 엄밀히 디지털 자산 거래(A에서 B로 1 ETH 보내기)를 승인하는 것이 아니라 지시의 저수준 해시를 승인합니다. 기본 상태에서 승인자는 요청을 blind signing합니다. 이 검토를 낫게 하려고 우리는 SKA 승인자에게 거래 바이트 자체와 그것이 뜻하는 작업(예: A에서 B로 1 ETH 보내기)을 보여 주는 Offline Signer·Validation Tool 버전을 만들고 있습니다. 우리는 이것을 의미 있는 개선으로 봅니다. 서명 위험은 SKA 승인자가 서명하는 시점에 거래가 무엇을 하는지 확인할 수 있을 때에만 사라집니다.
>
> 자격 증명을 넘어선 두 번째 서명 권한으로서의 SKA는 Offline Signer의 이중 래핑 키와 비슷한 서명 보류(withholding) 메커니즘입니다. HSM은 혼자서는 서명 요청을 처리할 수 없습니다. 첫째로 운영자가 Mac 없이는 Yubikey를 풀 수단이 없고, 둘째로 키가 YubiHSM 안에 없기 때문입니다. 대신 Offline Signer가 payload를 인증하고, 그런 다음에야 Secure Element에게 HSM에 가져올 키의 바깥 계층을 복호화하라고 요청합니다. 그래서 Offline Signer의 통제는 단순한 proxy로 분류하면 안 되며, 서명을 얻는 데 반드시 거쳐야 하는 엄격한 gate입니다.

### 우리 쪽 정리

- 1/ 이중 래핑: 자산 키는 YubiHSM 밖 catalog에 둔다. 안쪽은 fleet 래핑 키(YubiHSM), 바깥쪽은 Mac Secure Enclave가 보호하는 fleet 자료에서 파생한 catalog 키로 감싼다. 서명 때 Mac이 바깥을 벗기고 YubiHSM이 안쪽 키를 가져와 쓴 뒤 지운다. Mac과 YubiHSM의 논리적 2-of-2다(DFNS-ANS-38).
- 1/ 참고: 거래 승인은 DFNS policy engine이 따로 맡는다. Validation Tool은 에어갭 흐름의 clear signing 위험을 줄이는 심층 방어 무결성 확인이다(DFNS-ANS-40).
- 2/ Mac·YubiHSM 선택: YubiHSM 2(FIPS 140-3)에서만 서명한다. HSM 활성화에는 Macbook 로그인·Touch ID·운영용 YubiKey가 모두 필요하다. DFNS가 증명한 batch만 처리한다. 코드 서명·Gatekeeper·hardened runtime·Keychain으로 앱을 지키고, M5·MIE로 자격 증명·세션 비밀을 지킨다(DFNS-ANS-39).
- 3/ 핫 서명 공통 통제: DFNS 정책 강제, attested payload, Governance Engine(선택, 정책·사용자 maker/checker 무결성 검토), validation gate(최종 바이트 수준 거래 검토)(DFNS-ANS-41).
- 4/ 에어갭 형태: 랙형(Securosys Primus, primary·secondary)과 데스크톱형(MacOS + YubiHSM, 금고·복제본)을 둘 다 지원한다(DFNS-ANS-42).
- 4/ SKA: HSM 자격 증명 오용 위험을 줄인다. 다만 승인자는 해시만 보는 blind signing이다. 그래서 SKA 승인자에게 거래 바이트와 뜻을 보여 주는 Offline Signer·Validation Tool 버전을 개발 중이다(시기 없음)(DFNS-ANS-43).
- 답하지 않은 것: SKA 승인자용 버전의 시기, HSM 소개서 모델 D true air gap과 같은 것인지, Governance Engine의 정책 maker/checker 검토가 지금 기능인지(DFNS-ANS-12의 정책 2026년 말 목표와의 관계).
