package com.gstchecker

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.os.Bundle
import android.text.InputType
import android.view.ViewGroup
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout

class MainActivity : Activity() {
    private lateinit var web: WebView
    private val prefs by lazy { getSharedPreferences("cfg", Context.MODE_PRIVATE) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = ViewGroup.LayoutParams(-1, -1)
        }
        val bar = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        fun btn(label: String, action: () -> Unit) = Button(this).apply {
            text = label
            isAllCaps = false
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            setOnClickListener { action() }
        }
        bar.addView(btn("रिफ्रेश") { loadReport() })
        bar.addView(btn("PC का पता") { askAddress() })
        root.addView(bar)
        web = WebView(this).apply {
            layoutParams = LinearLayout.LayoutParams(-1, 0, 1f)
            settings.javaScriptEnabled = true
            settings.builtInZoomControls = true
            settings.displayZoomControls = false
            webViewClient = object : WebViewClient() {
                override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                    if (request.isForMainFrame) view.loadData(
                        "<html><meta charset='utf-8'><body style='font-family:sans-serif;padding:16px'><h3>PC से जुड़ नहीं पाया</h3><p>PC पर GST चेकर सर्वर चालू करें और दोनों डिवाइस एक ही Wi-Fi पर रखें। फिर PC का सही पता डालें।</p></body></html>",
                        "text/html; charset=utf-8", null
                    )
                }
            }
        }
        root.addView(web)
        setContentView(root)
        if (prefs.getString("addr", "").isNullOrBlank()) askAddress() else loadReport()
    }

    private fun loadReport() {
        val addr = prefs.getString("addr", "")?.trim().orEmpty()
        if (addr.isEmpty()) { askAddress(); return }
        web.loadUrl("http://$addr/report.html")
    }

    private fun askAddress() {
        val input = EditText(this).apply {
            hint = "जैसे 192.168.1.5:8080"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
            setText(prefs.getString("addr", ""))
        }
        AlertDialog.Builder(this).setTitle("PC का पता")
            .setView(input)
            .setPositiveButton("सेव") { _, _ ->
                val address = input.text.toString().trim().removePrefix("http://")
                    .removePrefix("https://").trimEnd('/').removeSuffix("/report.html")
                prefs.edit().putString("addr", address).apply()
                loadReport()
            }.setNegativeButton("रद्द", null).show()
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (web.canGoBack()) web.goBack() else super.onBackPressed()
    }
}
