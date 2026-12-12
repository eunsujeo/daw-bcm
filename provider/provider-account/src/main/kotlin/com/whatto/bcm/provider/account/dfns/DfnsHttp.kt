package com.whatto.bcm.provider.account.dfns

import co.dfns.sdk.auth.KeySigner
import co.dfns.sdk.auth.Signer
import co.dfns.sdk.auth.UserActionChallenge
import com.whatto.bcm.provider.account.requireHttpUrl
import tools.jackson.core.JacksonException
import tools.jackson.databind.json.JsonMapper
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Duration
import java.util.Base64
import java.util.concurrent.ExecutionException
import java.util.concurrent.TimeUnit
import java.util.concurrent.TimeoutException

/**
 * Dfns HTTP 한 번(쓰기는 사용자 액션 서명까지). SDK 전송은 받은 원문·`Retry-After`를 돌려주지 않아(응답 기록 — account.md 5.7절)
 * 전송은 여기서 하고, 서명은 SDK [Signer]로 한다 — 흐름은 SDK `DfnsHttpClient`와 같다. provider-transfer도 쓴다.
 */
class DfnsHttp internal constructor(
    baseUrl: String,
    private val authToken: String,
    private val signer: Signer,
    private val callTimeout: Duration,
) {
    private val base = requireHttpUrl(baseUrl).trimEnd('/')
    private val client = HttpClient.newBuilder().connectTimeout(callTimeout).build()
    private val mapper = JsonMapper.builder().build()

    sealed interface Outcome {
        /** 보낸 요청의 응답. */
        class Received(val status: Int, val body: ByteArray, val retryAfter: String?) : Outcome

        /** 요청을 보내지 않았다(서명 단계에서 멈춤·보내기 전 시간 초과). [rateLimit]은 서명 단계의 429 응답. */
        class NotSent(val reason: String, val rateLimit: Received? = null) : Outcome

        /** 요청을 보냈는지 모르고 응답도 없다. */
        class NoResponse(val reason: String) : Outcome
    }

    private sealed interface Exchange {
        class Got(val received: Outcome.Received) : Exchange

        class Lost(val reason: String) : Exchange

        object Expired : Exchange
    }

    /** 한 호출(서명 단계 포함)이 [callTimeout] 안에 끝난다 — lease 만료 1분 전 규칙(account.md 3.1절 설정·한도). */
    fun get(pathAndQuery: String): Outcome = target(exchange("GET", pathAndQuery, null, null, deadline()))

    fun postSigned(path: String, body: ByteArray): Outcome {
        val deadline = deadline()
        val initBody =
            mapper.writeValueAsBytes(
                linkedMapOf(
                    "userActionHttpMethod" to "POST",
                    "userActionHttpPath" to path,
                    "userActionPayload" to String(body, Charsets.UTF_8),
                    "userActionServerKind" to "Api",
                ),
            )
        val init = authStep("서명 요청", exchange("POST", "/auth/action/init", initBody, null, deadline))
        if (init is Outcome.NotSent) return init
        val challenge =
            parse { mapper.readValue((init as Outcome.Received).body, UserActionChallenge::class.java) }
                ?.takeIf { !it.challengeIdentifier().isNullOrBlank() }
                ?: return Outcome.NotSent("서명 요청 응답을 읽지 못함")
        val assertion =
            try {
                signer.sign(challenge)
            } catch (e: Exception) {
                return Outcome.NotSent("서명 실패: ${e.message}")
            }
        val actionBody =
            mapper.writeValueAsBytes(
                linkedMapOf("challengeIdentifier" to challenge.challengeIdentifier(), "firstFactor" to assertion),
            )
        val action = authStep("서명 완료", exchange("POST", "/auth/action", actionBody, null, deadline))
        if (action is Outcome.NotSent) return action
        val userAction =
            parse { mapper.readTree((action as Outcome.Received).body).get("userAction") }
                ?.takeIf { it.isString && it.stringValue().isNotBlank() }
                ?.stringValue()
                ?: return Outcome.NotSent("사용자 액션 토큰을 읽지 못함")
        return target(exchange("POST", path, body, userAction, deadline))
    }

    // 서명 단계에서 멈추면 요청은 보내지 않은 것이다
    private fun authStep(step: String, exchange: Exchange): Outcome = when (exchange) {
        is Exchange.Expired -> Outcome.NotSent("$step 전 시간 초과")

        is Exchange.Lost -> Outcome.NotSent("$step 응답 없음: ${exchange.reason}")

        is Exchange.Got ->
            when (exchange.received.status) {
                in 200..299 -> exchange.received
                429 -> Outcome.NotSent("$step 한도 초과", exchange.received)
                else -> Outcome.NotSent("$step 거절 HTTP ${exchange.received.status}")
            }
    }

    private fun target(exchange: Exchange): Outcome = when (exchange) {
        is Exchange.Expired -> Outcome.NotSent("보내기 전 시간 초과")
        is Exchange.Lost -> Outcome.NoResponse(exchange.reason)
        is Exchange.Got -> exchange.received
    }

    private fun deadline() = System.nanoTime() + callTimeout.toNanos()

    // HttpRequest.timeout은 본문 수신까지 재지 않아 응답 전체를 남은 시간으로 기다린다
    private fun exchange(
        method: String,
        pathAndQuery: String,
        body: ByteArray?,
        userAction: String?,
        deadline: Long,
    ): Exchange {
        val left = deadline - System.nanoTime()
        if (left <= 0) return Exchange.Expired
        val request =
            HttpRequest
                .newBuilder(URI.create(base + pathAndQuery))
                .method(
                    method,
                    body?.let { HttpRequest.BodyPublishers.ofByteArray(it) } ?: HttpRequest.BodyPublishers.noBody(),
                ).header("Content-Type", "application/json")
                .header("Authorization", "Bearer $authToken")
                .apply { if (userAction != null) header("X-DFNS-USERACTION", userAction) }
                .build()
        val future = client.sendAsync(request, HttpResponse.BodyHandlers.ofByteArray())
        return try {
            val response = future.get(left, TimeUnit.NANOSECONDS)
            Exchange.Got(
                Outcome.Received(
                    response.statusCode(),
                    response.body(),
                    response.headers().firstValue("Retry-After").orElse(null),
                ),
            )
        } catch (_: TimeoutException) {
            Exchange.Lost("시간 초과")
        } catch (e: ExecutionException) {
            Exchange.Lost("${e.cause?.javaClass?.simpleName}: ${e.cause?.message}")
        } catch (e: InterruptedException) {
            Thread.currentThread().interrupt()
            throw e
        } finally {
            // 시간 초과·interrupt로 기다림을 그만두면 진행 중 요청도 멈춘다
            if (!future.isDone) future.cancel(true)
        }
    }

    private fun <T> parse(read: () -> T): T? = try {
        read()
    } catch (_: JacksonException) {
        null
    }

    companion object {
        /**
         * 배포 비밀 값으로 만든다 — 서비스 계정 토큰, 자격 증명 id, Ed25519 개인 키(base64 32바이트).
         * 온프렘 키 종류를 확인할 때까지 Ed25519만(사용자 2026-12-11), sandbox RSA 자격 증명은 시험 전용.
         */
        fun fromSecrets(
            baseUrl: String,
            authToken: String,
            credentialId: String,
            privateKeyBase64: String,
            callTimeout: Duration,
        ): DfnsHttp {
            require(authToken.isNotBlank() && credentialId.isNotBlank()) { "Dfns 토큰·자격 증명 id 설정이 비었다" }
            val key = runCatching { Base64.getDecoder().decode(privateKeyBase64.trim()) }.getOrNull()
            require(key != null && key.size == ED25519_KEY_BYTES) { "Dfns 개인 키는 base64 32바이트" }
            return DfnsHttp(baseUrl, authToken, KeySigner.fromEd25519PrivateKey(credentialId, key), callTimeout)
        }

        private const val ED25519_KEY_BYTES = 32
    }
}
