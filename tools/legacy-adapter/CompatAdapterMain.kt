package io.legado.rules

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.net.URI
import java.net.URLEncoder
import java.net.http.HttpClient
import java.net.http.HttpHeaders
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.net.http.HttpTimeoutException
import java.nio.charset.Charset
import java.util.Optional
import java.util.zip.GZIPOutputStream
import javax.net.ssl.SSLSession
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.doubleOrNull
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put

/**
 * LegadoQ-Compatibility 旧版差分 Adapter。
 *
 * 协议：stdin 读单个测试用例 JSON，stdout 输出一行结果 JSON：
 *   {"status":"ok|unsupported|error","output":...,"error_type":...,"elapsed_ms":...}
 *
 * 防作弊：本程序绝不读取用例的 expected / expected_error / compatibility
 * 字段做任何判定；只读 case_id、category 与 input。输出形状与归一化规则
 * 是固定的 Adapter 约定（见 tools/legacy-adapter/README.md），不随用例变化。
 *
 * 本文件必须放在 legadoQ product/app 的 io.legado.rules 包内编译：
 * NodeValue / fetchResponse / httpSendOverride 都是 internal，跨模块不可见。
 * 本文件依赖 legadoQ（GPL-3.0）代码，随旧仓许可证分发。
 */
fun main() {
    val started = System.nanoTime()
    val raw = System.`in`.readBytes().toString(Charsets.UTF_8)
    val result = try {
        val case = Json.parseToJsonElement(raw).jsonObject
        val category = case["category"]?.jsonPrimitive?.contentOrNull ?: ""
        val input = case["input"]?.jsonObject ?: JsonObject(emptyMap())
        dispatch(category, input)
    } catch (e: Throwable) {
        errorResult(e)
    }
    val elapsed = (System.nanoTime() - started) / 1_000_000.0
    val out = buildJsonObject {
        put("status", result.status)
        put("output", result.output ?: JsonNull)
        put("error_type", result.errorType?.let { JsonPrimitive(it) } ?: JsonNull)
        put("elapsed_ms", elapsed)
    }
    // 强制 UTF-8 输出，不依赖运行环境 locale / file.encoding
    System.out.write((out.toString() + "\n").toByteArray(Charsets.UTF_8))
    System.out.flush()
}

private data class AdapterResult(
    val status: String,
    val output: JsonElement?,
    val errorType: String? = null,
)

private fun ok(output: JsonElement) = AdapterResult("ok", output)
private fun unsupported(reason: String) =
    AdapterResult("unsupported", buildJsonObject { put("reason", reason) }, "legacy-unsupported-category")
private fun errorResult(e: Throwable) = AdapterResult(
    "error",
    buildJsonObject { put("message", (e.message ?: "").take(500)) },
    e.javaClass.simpleName,
)

private fun dispatch(category: String, input: JsonObject): AdapterResult = when (category) {
    "legacy-js" -> legacyJs(input)
    "css", "xpath" -> selector(input["html"]?.jsonPrimitive?.contentOrNull ?: "", input)
    "jsonpath" -> selector(input["json"]?.toString() ?: "null", input)
    "regex" -> selector(input["text"]?.jsonPrimitive?.contentOrNull ?: "", input)
    "legacy-json" -> legacyJson(input)
    "http" -> http(input)
    // 旧版无对应语义：modern-js 是新版规范，阅读器/迁移是新版数据面，
    // security 的 must-block 是新版安全要求，都不拿旧版判定。
    "modern-js", "txt", "epub", "pdf", "cbz", "migration", "security" ->
        unsupported("legacy has no $category semantics")
    else -> unsupported("unknown category: $category")
}

// ---------------------------------------------------------------- legacy-js

private fun legacyJs(input: JsonObject): AdapterResult {
    val script = input["script"]?.jsonPrimitive?.contentOrNull ?: return unsupported("missing script")
    val bindings = (input["context"] as? JsonObject)?.entries
        ?.associate { (k, v) -> k to jsonToAny(v) } ?: emptyMap()
    val runner = RuleRunner { throw IllegalStateException("offline: legacy adapter has no network") }
    val value = runner.jsSandbox.eval(script, bindings)
    return ok(buildJsonObject { put("value", normalizeJsResult(value)) })
}

/**
 * legacy-js 归一化（固定规则）：eval 返回 String?。
 * null→null；字符串若整体能解析为 JSON 数字/布尔/对象/数组则转成对应
 * JSON 值；否则原样字符串（包括 "null"/"undefined" 这类裸词不做特殊处理，
 * 只有能解析为 JSON 的才转）。
 */
private fun normalizeJsResult(value: String?): JsonElement {
    if (value == null) return JsonNull
    val trimmed = value.trim()
    if (trimmed.isEmpty()) return JsonPrimitive(value)
    val parsed = runCatching { Json.parseToJsonElement(trimmed) }.getOrNull()
    return when {
        parsed == null -> JsonPrimitive(value)
        parsed is JsonObject || parsed is JsonArray -> parsed
        // kotlinx 会把裸词（如中文文本）解析成 unquoted literal，其 toString
        // 不是合法 JSON；只有数字/布尔/null 字面量才接受转换。
        parsed is JsonPrimitive && !parsed.isString &&
            (parsed.content == "true" || parsed.content == "false" ||
                parsed.content == "null" || parsed.doubleOrNull != null) -> parsed
        else -> JsonPrimitive(value)
    }
}

private fun jsonToAny(element: JsonElement): Any? = when (element) {
    is JsonNull -> null
    is JsonPrimitive -> when {
        element.isString -> element.content
        element.content == "true" -> true
        element.content == "false" -> false
        else -> element.doubleOrNull?.let { if (it == it.toLong().toDouble()) it.toLong() else it }
            ?: element.content
    }
    is JsonArray -> element.map { jsonToAny(it) }
    is JsonObject -> element.entries.associate { (k, v) -> k to jsonToAny(v) }
}

// ---------------------------------------------------------------- selectors

private fun selector(body: String, input: JsonObject): AdapterResult {
    val rule = input["rule"]?.jsonPrimitive?.contentOrNull ?: return unsupported("missing rule")
    val runner = RuleRunner { throw IllegalStateException("offline: legacy adapter has no network") }
    val value = NodeValue.document(body).value(
        rule,
        runner.jsSandbox,
        body,
        "https://books.example/",
    )
    return ok(buildJsonObject { put("value", normalizeSelectorResult(value)) })
}

/**
 * 选择器归一化（固定规则）：value() 返回 String?，多值以换行拼接。
 * null→null；含换行→按行拆为字符串数组（去掉末尾空行，行内不裁剪）；
 * 否则标量字符串；空字符串→""。
 */
private fun normalizeSelectorResult(value: String?): JsonElement {
    if (value == null) return JsonNull
    if (!value.contains('\n')) return JsonPrimitive(value)
    val lines = value.split('\n').dropLastWhile { it.isEmpty() }
    return JsonArray(lines.map { JsonPrimitive(it) })
}

// --------------------------------------------------------------- legacy-json

private fun legacyJson(input: JsonObject): AdapterResult {
    val operation = input["operation"]?.jsonPrimitive?.contentOrNull ?: return unsupported("missing operation")
    val source = input["source"]?.toString() ?: return unsupported("missing source")
    val body = (input["response"] as? JsonObject)?.get("body")?.jsonPrimitive?.contentOrNull ?: ""
    val runner = RuleRunner { body }
    val value: JsonElement = when (operation) {
        "search" -> JsonArray(
            runner.search(source, input["keyword"]?.jsonPrimitive?.contentOrNull ?: "")
                .map { searchResultJson(it) },
        )
        "explore" -> {
            val sourceObj = Json.parseToJsonElement(source).jsonObject
            val template = sourceObj["exploreUrl"]?.jsonPrimitive?.contentOrNull ?: ""
            val category = input["category"]?.jsonPrimitive?.contentOrNull ?: ""
            val page = input["page"]?.jsonPrimitive?.contentOrNull?.toIntOrNull() ?: 1
            JsonArray(
                runner.explore(source, template.replace("{{category}}", category), page)
                    .map { searchResultJson(it) },
            )
        }
        "book-info", "details" -> {
            val d = runner.details(source, input["bookUrl"]?.jsonPrimitive?.contentOrNull ?: "")
            buildJsonObject {
                put("name", d.name)
                d.author?.let { put("author", it) }
                d.intro?.let { put("intro", it) }
                d.coverUrl?.let { put("coverUrl", it) }
                put("tocUrl", d.tocUrl)
                d.kind?.let { put("kind", it) }
                d.wordCount?.let { put("wordCount", it) }
                d.lastChapter?.let { put("lastChapter", it) }
            }
        }
        "toc", "chapters" -> JsonArray(
            runner.chapters(source, input["tocUrl"]?.jsonPrimitive?.contentOrNull ?: "")
                .map { ch ->
                    buildJsonObject {
                        put("name", ch.title)
                        put("url", ch.url)
                        if (ch.isVolume) put("isVolume", true)
                        if (ch.isVip) put("isVip", true)
                        if (ch.isPay) put("isPay", true)
                        ch.updateTime?.let { put("updateTime", it) }
                    }
                },
        )
        "content" -> {
            val c = runner.content(source, input["chapterUrl"]?.jsonPrimitive?.contentOrNull ?: "")
            buildJsonObject {
                c.title?.let { put("title", it) }
                put("content", c.content)
                c.mediaUrl?.let { put("mediaUrl", it) }
            }
        }
        "build-search-url" -> {
            // 用真实 search 链路构建 URL：离线 fetcher 捕获第一个请求地址后中断。
            var captured: String? = null
            val captureRunner = RuleRunner { url ->
                captured = url
                throw IllegalStateException("captured")
            }
            runCatching {
                captureRunner.search(source, input["keyword"]?.jsonPrimitive?.contentOrNull ?: "")
            }
            JsonPrimitive(captured ?: return unsupported("search url was not built"))
        }
        else -> return unsupported("unknown legacy-json operation: $operation")
    }
    return ok(buildJsonObject { put("value", value) })
}

/** DTO→JSON 固定形状：只保留非 null 字段（空字符串保留，它是真实取值）。 */
private fun searchResultJson(r: io.legado.model.SearchResult): JsonElement = buildJsonObject {
    put("name", r.name)
    r.author?.let { put("author", it) }
    put("bookUrl", r.bookUrl)
    r.coverUrl?.let { put("coverUrl", it) }
    r.intro?.let { put("intro", it) }
    r.kind?.let { put("kind", it) }
    r.wordCount?.let { put("wordCount", it) }
    r.lastChapter?.let { put("lastChapter", it) }
}

// --------------------------------------------------------------------- http

/**
 * http 类走旧版真实 fetch 路径（buildRequest / 逐跳重定向 / 状态码判定 /
 * gzip 与字符集解码 / 内网拦截），只在发送层用旧版自带的测试替身口
 * httpSendOverride 注入合成响应——不联网、不模拟旧版逻辑。
 *
 * 前提：合成域名（*.example）需能通过旧版的 DNS+内网校验。运行环境需把
 * 这些域名解析到公网地址（如 /etc/hosts 指向 93.184.215.14）；发送层被
 * 替身拦截，永远不会真的连接该地址。127.0.0.1 等内网目标照旧被真实拦截。
 *
 * 响应描述→线上字节的固定映射：body 原样 UTF-8；body_text 按声明字符集
 * 编码（Content-Type charset 或 descriptor.charset），Content-Encoding:
 * gzip 时 gzip 压缩；body_length 生成等长 'x'；location→Location 头；
 * error:"timeout"→抛 HttpTimeoutException。responses 列表逐跳消费，
 * 耗尽后固定返回 200 空正文（重定向落地页的约定）；例外：错误描述符
 * 与自重定向描述符不耗尽（重试/重定向环仍命中同一描述符）。request
 * 的 cookies→Cookie 头，query→拼到 URL，
 * form→application/x-www-form-urlencoded 正文。
 *
 * 输出固定形状：{status, body, final_url, set_cookies}。
 */
private fun http(input: JsonObject): AdapterResult {
    val request = input["request"]?.jsonObject ?: return unsupported("missing request")
    var url = request["url"]?.jsonPrimitive?.contentOrNull ?: return unsupported("missing url")
    (request["query"] as? JsonObject)?.let { query ->
        val qs = query.entries.joinToString("&") { (k, v) ->
            "${URLEncoder.encode(k, "UTF-8")}=${URLEncoder.encode(v.jsonPrimitive.contentOrNull ?: "", "UTF-8")}"
        }
        url += (if (url.contains('?')) "&" else "?") + qs
    }
    val headers = mutableMapOf<String, String>()
    (request["headers"] as? JsonObject)?.entries?.forEach { (k, v) ->
        v.jsonPrimitive.contentOrNull?.let { headers[k] = it }
    }
    (request["cookies"] as? JsonObject)?.let { cookies ->
        headers["Cookie"] = cookies.entries.joinToString("; ") {
            "${it.key}=${it.value.jsonPrimitive.contentOrNull ?: ""}"
        }
    }
    var body = request["body"]?.jsonPrimitive?.contentOrNull
    (request["form"] as? JsonObject)?.let { form ->
        body = form.entries.joinToString("&") { (k, v) ->
            "${URLEncoder.encode(k, "UTF-8")}=${URLEncoder.encode(v.jsonPrimitive.contentOrNull ?: "", "UTF-8")}"
        }
        headers.putIfAbsent("Content-Type", "application/x-www-form-urlencoded")
    }
    val method = request["method"]?.jsonPrimitive?.contentOrNull ?: "GET"

    val descriptors = mutableListOf<JsonObject>()
    (input["responses"] as? JsonArray)?.forEach { (it as? JsonObject)?.let(descriptors::add) }
    (input["response"] as? JsonObject)?.let(descriptors::add)
    var hop = 0

    val runner = RuleRunner()
    var lastConsumedUri: URI? = null
    runner.httpSendOverride = { req ->
        var descriptor = descriptors.getOrNull(hop)
        if (descriptor == null && descriptors.isNotEmpty()) {
            // 描述符耗尽后的固定约定：错误描述符（如 timeout）不耗尽——
            // 旧版对 IO 失败重试一次，服务端仍然超时；自重定向（Location
            // 指回产生它的那个地址）同样重复，直到旧版跳数上限报错。
            val last = descriptors.last()
            val location = last["location"]?.jsonPrimitive?.contentOrNull
                ?: (last["headers"] as? JsonObject)?.entries
                    ?.firstOrNull { it.key.equals("location", ignoreCase = true) }
                    ?.value?.jsonPrimitive?.contentOrNull
            val selfRedirect = location != null && lastConsumedUri != null &&
                runCatching { lastConsumedUri!!.resolve(location) == lastConsumedUri }
                    .getOrDefault(false)
            if (last["error"] != null || selfRedirect) descriptor = last
        }
        if (descriptor != null && hop < descriptors.size) {
            hop++
            lastConsumedUri = req.uri()
        }
        stubResponse(req, descriptor)
    }
    val fetched = runner.fetchResponse(url, method, headers, body)
    return ok(
        buildJsonObject {
            put("status", fetched.status)
            put("body", fetched.body)
            put("final_url", fetched.url)
            put("set_cookies", JsonArray(fetched.setCookies.map { JsonPrimitive(it) }))
        },
    )
}

private fun stubResponse(
    request: HttpRequest,
    descriptor: JsonObject?,
): HttpResponse<InputStream> {
    if (descriptor == null) {
        return StubResponse(request, 200, emptyMap(), ByteArray(0))
    }
    if (descriptor["error"]?.jsonPrimitive?.contentOrNull == "timeout") {
        throw HttpTimeoutException("synthetic timeout")
    }
    val status = descriptor["status"]?.jsonPrimitive?.contentOrNull?.toIntOrNull() ?: 200
    val headers = mutableMapOf<String, MutableList<String>>()
    (descriptor["headers"] as? JsonObject)?.entries?.forEach { (k, v) ->
        v.jsonPrimitive.contentOrNull?.let { headers.getOrPut(k.lowercase()) { mutableListOf() }.add(it) }
    }
    descriptor["location"]?.jsonPrimitive?.contentOrNull?.let {
        headers.getOrPut("location") { mutableListOf() }.add(it)
    }
    val charsetName = descriptor["charset"]?.jsonPrimitive?.contentOrNull
        ?: headers["content-type"]?.firstOrNull()
            ?.substringAfter("charset=", "")?.substringBefore(';')?.trim()?.takeIf { it.isNotEmpty() }
    val charset = charsetName?.let { runCatching { Charset.forName(it) }.getOrNull() } ?: Charsets.UTF_8
    var bytes = when {
        descriptor["body"] != null ->
            (descriptor["body"]?.jsonPrimitive?.contentOrNull ?: "").toByteArray(Charsets.UTF_8)
        descriptor["body_text"] != null ->
            (descriptor["body_text"]?.jsonPrimitive?.contentOrNull ?: "").toByteArray(charset)
        descriptor["body_length"] != null ->
            ByteArray(descriptor["body_length"]?.jsonPrimitive?.contentOrNull?.toIntOrNull() ?: 0) { 'x'.code.toByte() }
        else -> ByteArray(0)
    }
    if (headers["content-encoding"]?.firstOrNull()?.contains("gzip", ignoreCase = true) == true) {
        val buffer = ByteArrayOutputStream()
        GZIPOutputStream(buffer).use { it.write(bytes) }
        bytes = buffer.toByteArray()
    }
    return StubResponse(request, status, headers, bytes)
}

private class StubResponse(
    private val req: HttpRequest,
    private val status: Int,
    headers: Map<String, List<String>>,
    private val bytes: ByteArray,
) : HttpResponse<InputStream> {
    private val httpHeaders: HttpHeaders = HttpHeaders.of(headers) { _, _ -> true }
    override fun statusCode(): Int = status
    override fun request(): HttpRequest = req
    override fun previousResponse(): Optional<HttpResponse<InputStream>> = Optional.empty()
    override fun headers(): HttpHeaders = httpHeaders
    override fun body(): InputStream = ByteArrayInputStream(bytes)
    override fun sslSession(): Optional<SSLSession> = Optional.empty()
    override fun uri(): URI = req.uri()
    override fun version(): HttpClient.Version = HttpClient.Version.HTTP_1_1
}
