package com.whatto.bcm.provider.account.dfns

import com.sun.net.httpserver.HttpServer
import java.net.InetSocketAddress
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.ConcurrentLinkedQueue
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.Executors

/** 시험용 Dfns 흉내 서버 — 받은 요청을 적고, 길마다 정해 둔 응답을 차례로 준다(마지막 응답은 되풀이). */
class FakeDfns : AutoCloseable {
    class Seen(
        val method: String,
        val path: String,
        val query: String?,
        val headers: Map<String, String>,
        val body: ByteArray,
    ) {
        val text get() = String(body, Charsets.UTF_8)
    }

    class Reply(
        val status: Int,
        val body: String,
        val headers: Map<String, String> = emptyMap(),
        val delayMillis: Long = 0,
        // 헤더는 바로 보내고 본문을 늦게
        val bodyDelayMillis: Long = 0,
    )

    val seen = CopyOnWriteArrayList<Seen>()
    private val routes = ConcurrentHashMap<String, ConcurrentLinkedQueue<Reply>>()
    private val executor = Executors.newCachedThreadPool()
    private val server = HttpServer.create(InetSocketAddress("127.0.0.1", 0), 0)

    init {
        on(
            "POST",
            "/auth/action/init",
            Reply(200, """{"challenge":"Y2hhbGxlbmdl","challengeIdentifier":"ch-1","allowCredentials":{}}"""),
        )
        on("POST", "/auth/action", Reply(200, """{"userAction":"ua-token"}"""))
        server.createContext("/") { exchange ->
            exchange.use {
                val headers = it.requestHeaders.entries.associate { (k, v) -> k.lowercase() to v.joinToString(",") }
                seen +=
                    Seen(
                        it.requestMethod,
                        it.requestURI.rawPath,
                        it.requestURI.rawQuery,
                        headers,
                        it.requestBody.readAllBytes(),
                    )
                val queue = routes["${it.requestMethod} ${it.requestURI.rawPath}"]
                val reply =
                    queue?.let { q -> if (q.size > 1) q.poll() else q.peek() } ?: Reply(404, """{"error":"NotFound"}""")
                Thread.sleep(reply.delayMillis)
                reply.headers.forEach { (k, v) -> it.responseHeaders.add(k, v) }
                val bytes = reply.body.toByteArray(Charsets.UTF_8)
                it.sendResponseHeaders(reply.status, if (bytes.isEmpty()) -1 else bytes.size.toLong())
                if (reply.bodyDelayMillis > 0) {
                    it.responseBody.flush()
                    Thread.sleep(reply.bodyDelayMillis)
                }
                if (bytes.isNotEmpty()) it.responseBody.write(bytes)
            }
        }
        server.executor = executor
        server.start()
    }

    val baseUrl get() = "http://127.0.0.1:${server.address.port}"

    fun on(method: String, path: String, vararg replies: Reply) {
        routes["$method $path"] = ConcurrentLinkedQueue(replies.toList())
    }

    fun calls(method: String, path: String) = seen.filter { it.method == method && it.path == path }

    override fun close() {
        server.stop(0)
        executor.shutdownNow()
    }
}
