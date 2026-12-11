package com.whatto.bcm.app.api

import tools.jackson.databind.JsonNode
import tools.jackson.databind.json.JsonMapper
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Duration

/** 띄운 bcm-api를 실제 HTTP로 부른다(서버 경로 `/blockchain/manage-api`). */
// 배열 노드의 항목들
fun JsonNode.items(): List<JsonNode> = (0 until size()).map { get(it) }

class TestHttp(private val port: Int) {
    /** [headers]는 이름의 대소문자를 가리지 않는다(첫 값). */
    data class Reply(
        val status: Int,
        val body: JsonNode,
        val requestId: String?,
        val headers: Map<String, String> = emptyMap(),
    )

    private val client = HttpClient.newHttpClient()
    val json: JsonMapper = JsonMapper.builder().build()

    fun get(path: String, requestId: String? = null) = send(path, requestId) { GET() }

    fun post(path: String, body: String, contentType: String? = "application/json", requestId: String? = null) =
        send(path, requestId) {
            contentType?.let { header("Content-Type", it) }
            POST(HttpRequest.BodyPublishers.ofString(body))
        }

    /** 기대 JSON — 칸 순서·공백과 상관없이 같은 모양이면 같다. */
    fun tree(text: String): JsonNode = json.readTree(text)

    private fun send(path: String, requestId: String?, verb: HttpRequest.Builder.() -> HttpRequest.Builder): Reply {
        val builder = HttpRequest.newBuilder(URI.create("http://localhost:$port/blockchain/manage-api$path"))
        requestId?.let { builder.header("X-Request-Id", it) }
        // 잠금을 기다리다 멈추지 않게 — 넘으면 HttpTimeoutException으로 시험 실패
        val request = builder.timeout(Duration.ofSeconds(30)).verb().build()
        val response = client.send(request, HttpResponse.BodyHandlers.ofString())
        val body = if (response.body().isBlank()) json.nullNode() else json.readTree(response.body())
        val headers = response.headers().map().mapValues { it.value.first() }.toSortedMap(String.CASE_INSENSITIVE_ORDER)
        return Reply(response.statusCode(), body, headers["X-Request-Id"], headers)
    }
}
