package com.whatto.bcm.provider.account.dfns

import co.dfns.sdk.auth.Signer
import co.dfns.sdk.auth.UserActionChallenge
import tools.jackson.core.JacksonException
import tools.jackson.databind.json.JsonMapper
import java.io.IOException
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Duration

/**
 * Dfns HTTP 한 번(쓰기는 사용자 액션 서명까지). SDK 전송은 받은 원문·`Retry-After`를 돌려주지 않아(응답 기록 — account.md 5.7절)
 * 전송은 여기서 하고, 서명은 SDK [Signer]로 한다 — 흐름은 SDK `DfnsHttpClient`와 같다.
 */
internal class DfnsHttp(
    baseUrl: String,
    private val authToken: String,
    private val signer: Signer,
    private val callTimeout: Duration,
) {
    private val base = baseUrl.trimEnd('/')
    private val client = HttpClient.newBuilder().connectTimeout(callTimeout).build()
    private val mapper = JsonMapper.builder().build()

    sealed interface Outcome {
        /** 보낸 요청의 응답. */
        class Received(val status: Int, val body: ByteArray, val retryAfter: String?) : Outcome

        /** 서명 단계가 거절해 요청은 보내지 않았다. */
        class AuthRejected(val received: Received) : Outcome

        /** 응답을 받지 못했다 — 서명 단계면 요청은 보내지 않았고, 요청 단계면 보냈는지 모른다. */
        class NoResponse(val reason: String) : Outcome
    }

    /** 한 호출(서명 단계 포함)이 [callTimeout] 안에 끝난다 — lease 만료 1분 전 규칙(account.md 3.1절 설정·한도). */
    fun get(pathAndQuery: String): Outcome = send("GET", pathAndQuery, null, null, deadline())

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
        val init = send("POST", "/auth/action/init", initBody, null, deadline)
        if (init !is Outcome.Received) return init
        if (init.status !in 200..299) return Outcome.AuthRejected(init)
        val challenge =
            parse { mapper.readValue(init.body, UserActionChallenge::class.java) }
                ?.takeIf { !it.challengeIdentifier().isNullOrBlank() }
                ?: return Outcome.NoResponse("서명 요청 응답을 읽지 못함")
        val assertion =
            try {
                signer.sign(challenge)
            } catch (e: Exception) {
                return Outcome.NoResponse("서명 실패: ${e.message}")
            }
        val actionBody =
            mapper.writeValueAsBytes(
                linkedMapOf("challengeIdentifier" to challenge.challengeIdentifier(), "firstFactor" to assertion),
            )
        val action = send("POST", "/auth/action", actionBody, null, deadline)
        if (action !is Outcome.Received) return action
        if (action.status !in 200..299) return Outcome.AuthRejected(action)
        val userAction =
            parse { mapper.readTree(action.body).get("userAction") }
                ?.takeIf { it.isString && it.stringValue().isNotBlank() }
                ?.stringValue()
                ?: return Outcome.NoResponse("사용자 액션 토큰을 읽지 못함")
        return send("POST", path, body, userAction, deadline)
    }

    private fun deadline() = System.nanoTime() + callTimeout.toNanos()

    private fun send(
        method: String,
        pathAndQuery: String,
        body: ByteArray?,
        userAction: String?,
        deadline: Long,
    ): Outcome {
        val left = deadline - System.nanoTime()
        if (left <= 0) return Outcome.NoResponse("시간 초과")
        val request =
            HttpRequest
                .newBuilder(URI.create(base + pathAndQuery))
                .method(
                    method,
                    body?.let { HttpRequest.BodyPublishers.ofByteArray(it) } ?: HttpRequest.BodyPublishers.noBody(),
                )
                .header("Content-Type", "application/json")
                .header("Authorization", "Bearer $authToken")
                .timeout(Duration.ofNanos(left))
                .apply { if (userAction != null) header("X-DFNS-USERACTION", userAction) }
                .build()
        return try {
            val response = client.send(request, HttpResponse.BodyHandlers.ofByteArray())
            Outcome.Received(
                response.statusCode(),
                response.body(),
                response.headers().firstValue("Retry-After").orElse(null),
            )
        } catch (e: IOException) {
            Outcome.NoResponse("${e.javaClass.simpleName}: ${e.message}")
        }
    }

    private fun <T> parse(read: () -> T): T? = try {
        read()
    } catch (_: JacksonException) {
        null
    }
}
