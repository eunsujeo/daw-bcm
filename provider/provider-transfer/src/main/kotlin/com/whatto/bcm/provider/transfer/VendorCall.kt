package com.whatto.bcm.provider.transfer

import com.whatto.bcm.transfer.port.VendorResponse
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Duration
import java.util.concurrent.ExecutionException
import java.util.concurrent.TimeUnit
import java.util.concurrent.TimeoutException

/** 벤더 HTTP 호출 하나의 결과. */
internal sealed interface Outcome {
    class Received(val status: Int, val body: ByteArray, val retryAfter: String?) : Outcome {
        fun response() = VendorResponse(status, body.takeIf { it.isNotEmpty() })

        /** Retry-After를 초로 읽은 그대로(0 포함), 읽지 못하면 null. */
        fun retryAfterSeconds(): Long? = retryAfter?.trim()?.toLongOrNull()?.takeIf { it >= 0 }
    }

    /** 보냈는지 모르고 응답도 없다. */
    class NoResponse(val reason: String) : Outcome
}

/** 응답 본문까지 [callTimeout] 안에 — 넘으면 응답 없음. */
internal class VendorCall(baseUrl: String, private val callTimeout: Duration) {
    private val base = requireHttpUrl(baseUrl).trimEnd('/')
    private val client = HttpClient.newBuilder().connectTimeout(callTimeout).build()

    fun send(method: String, path: String, body: ByteArray?, headers: Map<String, String> = emptyMap()): Outcome {
        val builder = HttpRequest
            .newBuilder(URI.create(base + path))
            .method(
                method,
                body?.let { HttpRequest.BodyPublishers.ofByteArray(it) } ?: HttpRequest.BodyPublishers.noBody(),
            )
            .header("Content-Type", "application/json")
        headers.forEach { (k, v) -> builder.header(k, v) }
        val future = client.sendAsync(builder.build(), HttpResponse.BodyHandlers.ofByteArray())
        return try {
            val response = future.get(callTimeout.toNanos(), TimeUnit.NANOSECONDS)
            Outcome.Received(
                response.statusCode(),
                response.body(),
                response.headers().firstValue("Retry-After").orElse(null),
            )
        } catch (_: TimeoutException) {
            Outcome.NoResponse("시간 초과")
        } catch (e: ExecutionException) {
            Outcome.NoResponse("${e.cause?.javaClass?.simpleName}: ${e.cause?.message}")
        } catch (e: InterruptedException) {
            Thread.currentThread().interrupt()
            throw e
        } finally {
            if (!future.isDone) future.cancel(true)
        }
    }
}

/** 벤더 API 주소 — 송금을 적어 커밋한 뒤에 URL 오류로 멈추지 않게 어댑터를 만들 때 본다. */
internal fun requireHttpUrl(url: String): String {
    val uri = runCatching { URI(url) }.getOrNull()
    require(uri != null && uri.scheme in setOf("http", "https") && !uri.host.isNullOrEmpty()) {
        "벤더 API 주소는 http·https URL: $url"
    }
    return url
}

/** 경로에 넣는 벤더 id — 경로를 바꿀 글자는 받지 않는다. */
internal fun requirePathId(kind: String, id: String): String {
    require(PATH_ID.matches(id)) { "$kind 모양: $id" }
    return id
}

private val PATH_ID = Regex("^[A-Za-z0-9_-]{1,128}$")
