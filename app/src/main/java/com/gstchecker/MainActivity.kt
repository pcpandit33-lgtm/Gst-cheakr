package com.gstchecker

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.core.content.FileProvider
import java.io.File
import android.os.Bundle
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread

class MainActivity : Activity() {
    private val prefs by lazy { getSharedPreferences("cfg", Context.MODE_PRIVATE) }
    private lateinit var content: LinearLayout
    private var rootId = "0"
    private var currentPath = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val page = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(18,18,18,18) }
        val bar = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        bar.addView(Button(this).apply { text = "PC कनेक्शन"; setOnClickListener { askConnection() } },
            LinearLayout.LayoutParams(0, -2, 1f))
        bar.addView(Button(this).apply { text = "रिफ्रेश"; setOnClickListener { loadRoots() } },
            LinearLayout.LayoutParams(0, -2, 1f))
        page.addView(bar)
        page.addView(TextView(this).apply {
            text = "पंडित जी — PC फाइल ब्राउज़र\nसुरक्षित मोड: केवल देखना"
            textSize = 18f
            setPadding(0,16,0,16)
        })
        val scroll = ScrollView(this)
        content = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        scroll.addView(content)
        page.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(page)
        if (prefs.getString("base", "").isNullOrBlank()) askConnection() else loadRoots()
    }

    private fun askConnection() {
        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(24,8,24,0) }
        val address = EditText(this).apply {
            hint = "https://आपका-PC.tailnet.ts.net"
            setSingleLine()
            setText(prefs.getString("base", ""))
        }
        val token = EditText(this).apply {
            hint = "PC Agent का access token"
            setSingleLine()
            setText(prefs.getString("token", ""))
        }
        box.addView(address); box.addView(token)
        AlertDialog.Builder(this).setTitle("PC से सुरक्षित कनेक्शन")
            .setMessage("Tailscale HTTPS पता और PC Agent token डालें।")
            .setView(box)
            .setPositiveButton("सेव") { _, _ ->
                val base = address.text.toString().trim().trimEnd('/')
                val secret = token.text.toString().trim()
                if (!base.startsWith("https://") || secret.length < 24) {
                    message("HTTPS पता और कम-से-कम 24 अक्षर का token जरूरी है।")
                } else {
                    prefs.edit().putString("base", base).putString("token", secret).apply()
                    loadRoots()
                }
            }.setNegativeButton("रद्द", null).show()
    }

    private fun request(path: String, done: (String?, String?) -> Unit) {
        val base = prefs.getString("base", "").orEmpty()
        val token = prefs.getString("token", "").orEmpty()
        thread {
            var conn: HttpURLConnection? = null
            try {
                conn = (URL(base + path).openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    connectTimeout = 10000
                    readTimeout = 15000
                    setRequestProperty("Authorization", "Bearer $token")
                    setRequestProperty("Accept", "application/json")
                }
                val stream = if (conn.responseCode in 200..299) conn.inputStream else conn.errorStream
                val body = stream.bufferedReader(Charsets.UTF_8).use { it.readText() }
                if (conn.responseCode !in 200..299) throw Exception("HTTP " + conn.responseCode + ": " + body)
                runOnUiThread { done(body, null) }
            } catch (e: Exception) {
                runOnUiThread { done(null, e.message ?: "कनेक्शन विफल") }
            } finally { conn?.disconnect() }
        }
    }

    private fun loadRoots() {
        content.removeAllViews()
        content.addView(TextView(this).apply { text = "PC से जुड़ रहे हैं…" })
        request("/api/roots") { body, error ->
            content.removeAllViews()
            if (error != null) { message("PC से कनेक्शन नहीं हुआ: $error"); return@request }
            try {
                val roots = JSONObject(body!!).getJSONArray("roots")
                for (i in 0 until roots.length()) {
                    val item = roots.getJSONObject(i)
                    val id = item.getString("id")
                    content.addView(Button(this).apply {
                        text = "📁 " + item.getString("name")
                        isAllCaps = false
                        setOnClickListener { rootId = id; currentPath = ""; loadFolder() }
                    }, ViewGroup.LayoutParams(-1, -2))
                }
            } catch (e: Exception) { message("PC का जवाब समझ नहीं आया: " + e.message) }
        }
    }

    private fun loadFolder() {
        val encoded = java.net.URLEncoder.encode(currentPath, "UTF-8")
        request("/api/list?root=$rootId&path=$encoded") { body, error ->
            content.removeAllViews()
            if (error != null) { message("फ़ोल्डर नहीं खुला: $error"); return@request }
            try {
                if (currentPath.isNotEmpty()) content.addView(Button(this).apply {
                    text = "⬅ पीछे"; setOnClickListener {
                        currentPath = currentPath.substringBeforeLast('/', "")
                        loadFolder()
                    }
                })
                content.addView(TextView(this).apply { text = "स्थान: $currentPath"; textSize = 16f })
                val items = JSONObject(body!!).getJSONArray("items")
                for (i in 0 until items.length()) {
                    val item = items.getJSONObject(i)
                    val name = item.getString("name")
                    val relative = item.getString("path")
                    content.addView(Button(this).apply {
                        text = (if (item.getBoolean("directory")) "📁 " else "📄 ") + name
                        isAllCaps = false
                        setOnClickListener {
                            if (item.getBoolean("directory")) { currentPath = relative; loadFolder() }
                            else {
                                val choices = if (name.lowercase().endsWith(".json") || name.lowercase().endsWith(".xml") || name.lowercase().endsWith(".txt"))
                                    arrayOf("फाइल खोलें", "GST ऑडिट चलाएँ") else arrayOf("फाइल खोलें")
                                AlertDialog.Builder(this@MainActivity).setTitle(name).setItems(choices) { _, which ->
                                    if (which == 0) downloadFile(relative, name) else auditFile(relative, name)
                                }.setNegativeButton("रद्द", null).show()
                            }
                        }
                    }, ViewGroup.LayoutParams(-1, -2))
                }
                if (items.length() == 0) content.addView(TextView(this).apply { text = "यह फ़ोल्डर खाली है।" })
            } catch (e: Exception) { message("फ़ोल्डर सूची पढ़ने में त्रुटि: " + e.message) }
        }
    }


    private fun auditFile(relative: String, name: String) {
        val format = if (name.lowercase().endsWith(".json")) "json" else "tally-xml"
        val encoded = java.net.URLEncoder.encode(relative, "UTF-8")
        content.removeAllViews()
        content.addView(TextView(this).apply { text = "GST ऑडिट चल रहा है…\n$name" })
        request("/api/audit?root=$rootId&path=$encoded&format=$format") { body, error ->
            content.removeAllViews()
            if (error != null) {
                message("ऑडिट नहीं हो सका: $error")
                return@request
            }
            try {
                val report = JSONObject(body!!)
                val summary = report.optJSONObject("summary") ?: JSONObject()
                val count = report.optInt("finding_count", 0)
                val intro = "GST ऑडिट रिपोर्ट\nकंपनी: \${report.optString("company", "उपलब्ध नहीं")}\n" +
                    "जाँचे गए Voucher: \${report.optInt("voucher_count", 0)}\n" +
                    "कुल Findings: $count\nHigh: \${summary.optInt("high")} | Medium: \${summary.optInt("medium")}\n\n" +
                    "यह रिपोर्ट केवल जाँच है। कोई Voucher या Ledger बदला नहीं गया।"
                content.addView(TextView(this).apply { text = intro; textSize = 16f; setPadding(0,12,0,12) })
                val findings = report.optJSONArray("findings")
                if (findings == null || findings.length() == 0) {
                    content.addView(TextView(this).apply {
                        text = "दिए गए डेटा में कोई समर्थित गड़बड़ी नहीं मिली। इसका अर्थ यह नहीं कि सभी GST अनुपालन सही हैं।"
                    })
                } else {
                    for (i in 0 until findings.length()) {
                        val item = findings.getJSONObject(i)
                        val label = "\${item.optString("severity").uppercase()} · \${item.optString("title")}\n" +
                            "\${item.optString("voucher_type")} / \${item.optString("voucher_number")} · \${item.optString("date")}"
                        content.addView(Button(this).apply {
                            text = label
                            isAllCaps = false
                            setOnClickListener { showFinding(item) }
                        }, ViewGroup.LayoutParams(-1, -2))
                    }
                }
                val limits = report.optJSONArray("limitations")
                if (limits != null && limits.length() > 0) {
                    val notes = (0 until limits.length()).joinToString("\n") { "• " + limits.optString(it) }
                    content.addView(TextView(this).apply { text = "\nसीमाएँ:\n$notes"; textSize = 13f })
                }
            } catch (e: Exception) {
                message("ऑडिट रिपोर्ट पढ़ने में त्रुटि: \${e.message}")
            }
        }
    }

    private fun showFinding(item: JSONObject) {
        val evidence = item.optJSONObject("evidence")?.toString(2) ?: "उपलब्ध नहीं"
        val detail = "क्या गड़बड़ है:\n\${item.optString("what_is_wrong")}\n\n" +
            "कहाँ:\nकंपनी: \${item.optString("company")}\nVoucher: \${item.optString("voucher_type")} / \${item.optString("voucher_number")}\n" +
            "तारीख: \${item.optString("date")}\nParty/Ledger: \${item.optString("party_ledger")}\n\n" +
            "संभावित असर:\n\${item.optString("possible_impact")}\n\n" +
            "सुधार का सुझाव:\n\${item.optString("suggested_correction")}\n\n" +
            "सबूत:\n$evidence\n\nकोई बदलाव अपने-आप नहीं किया गया।"
        val view = TextView(this).apply { text = detail; setPadding(36, 20, 36, 20); textSize = 14f }
        val scroll = ScrollView(this).apply { addView(view) }
        AlertDialog.Builder(this).setTitle(item.optString("title")).setView(scroll)
            .setPositiveButton("ठीक", null).show()
    }

    private fun downloadFile(relative: String, name: String) {
        val encoded = java.net.URLEncoder.encode(relative, "UTF-8")
        val base = prefs.getString("base", "").orEmpty()
        val token = prefs.getString("token", "").orEmpty()
        message("फाइल डाउनलोड हो रही है: $name")
        thread {
            var conn: HttpURLConnection? = null
            try {
                conn = (URL("$base/api/download?root=$rootId&path=$encoded").openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    connectTimeout = 10000
                    readTimeout = 30000
                    setRequestProperty("Authorization", "Bearer $token")
                }
                if (conn.responseCode !in 200..299) throw Exception("HTTP " + conn.responseCode)
                val dir = File(cacheDir, "share").apply { mkdirs() }
                val safeName = name.replace(Regex("[^A-Za-z0-9._-]"), "_").ifBlank { "download" }
                val out = File(dir, safeName)
                conn.inputStream.use { input -> out.outputStream().use { output -> input.copyTo(output) } }
                val uri: Uri = FileProvider.getUriForFile(this, "$packageName.files", out)
                runOnUiThread {
                    val mime = contentResolver.getType(uri) ?: "*/*"
                    val view = Intent(Intent.ACTION_VIEW).apply {
                        setDataAndType(uri, mime)
                        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    }
                    try { startActivity(view) }
                    catch (_: Exception) { message("फाइल डाउनलोड हो गई: $name\\nइसे खोलने के लिए उपयुक्त ऐप नहीं मिला।") }
                }
            } catch (e: Exception) {
                runOnUiThread { message("डाउनलोड विफल: " + (e.message ?: "त्रुटि")) }
            } finally { conn?.disconnect() }
        }
    }

    private fun message(text: String) {
        AlertDialog.Builder(this).setMessage(text).setPositiveButton("ठीक", null).show()
    }

    override fun onBackPressed() {
        if (currentPath.isNotEmpty()) {
            currentPath = currentPath.substringBeforeLast('/', "")
            loadFolder()
        } else super.onBackPressed()
    }
}
