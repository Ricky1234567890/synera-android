from pathlib import Path

root = Path("synera-0.4.1/android-port")
main = root / "app/src/main/java/id/synera/mobile/MainActivity.kt"
vault = root / "app/src/main/java/id/synera/mobile/SecureVault.kt"
bridge = root / "app/src/main/assets/renderer/android-host.js"
runtime = root / "app/src/main/java/id/synera/mobile/LocalAiRuntime.kt"

s = main.read_text()
if "private lateinit var localAi: LocalAiRuntime" not in s:
    s = s.replace("    private lateinit var gateway: GatewayClient\n",
                  "    private lateinit var gateway: GatewayClient\n    private lateinit var localAi: LocalAiRuntime\n")
    s = s.replace("        gateway = GatewayClient(SecureVault(this))\n",
                  "        val vault = SecureVault(this)\n        gateway = GatewayClient(vault)\n        localAi = LocalAiRuntime(vault)\n")
    s = s.replace('        @JavascriptInterface fun configureGateway() { runOnUiThread { showGatewayConfig() } }\n',
'''        @JavascriptInterface fun configureGateway() { runOnUiThread { showGatewayConfig() } }
        @JavascriptInterface fun configureLocalAI() { runOnUiThread { showLocalAiConfig() } }
''')
    s = s.replace('        menu.add("Putuskan AI Gateway").setOnMenuItemClickListener { gateway.clearConfig(); Toast.makeText(this, "Gateway diputus", Toast.LENGTH_SHORT).show(); true }\n',
'''        menu.add("Putuskan AI Gateway").setOnMenuItemClickListener { gateway.clearConfig(); Toast.makeText(this, "Gateway diputus", Toast.LENGTH_SHORT).show(); true }
        menu.add("Konfigurasi AI Lokal").setOnMenuItemClickListener { showLocalAiConfig(); true }
''')
    marker = "    private fun showGatewayConfig() {\n"
    dialog = r"""
    private fun showLocalAiConfig() {
        val layout = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(48, 12, 48, 0) }
        fun field(h: String, value: String = "", secret: Boolean = false) = EditText(this).apply {
            hint = h; setText(value)
            inputType = if (secret) InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD else InputType.TYPE_CLASS_TEXT
        }
        val provider = field("gemini atau openai-compatible", "gemini")
        val endpoint = field("Endpoint HTTPS", "https://generativelanguage.googleapis.com")
        val model = field("Model", "gemini-2.5-flash")
        val key = field("API key", "", true)
        layout.addView(provider); layout.addView(endpoint); layout.addView(model); layout.addView(key)
        AlertDialog.Builder(this).setTitle("AI Lokal Synera")
            .setMessage("Provider AI dipanggil langsung dari Android melalui HTTPS. API key dienkripsi dengan Android Keystore dan tidak ditanam di APK.")
            .setView(layout).setPositiveButton("Simpan") { _, _ ->
                try {
                    localAi.save(provider.text.toString().trim().lowercase(), endpoint.text.toString(), model.text.toString(), key.text.toString())
                    Toast.makeText(this, "Konfigurasi AI lokal tersimpan.", Toast.LENGTH_LONG).show()
                } catch (e: Exception) { Toast.makeText(this, e.message ?: "Konfigurasi tidak valid", Toast.LENGTH_LONG).show() }
            }.setNeutralButton("Uji AI Lokal", null).setNegativeButton("Batal", null).create().also { dialog ->
                dialog.setOnShowListener {
                    dialog.getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener {
                        try {
                            localAi.save(provider.text.toString().trim().lowercase(), endpoint.text.toString(), model.text.toString(), key.text.toString())
                            val prompt = EditText(this).apply { hint = "Tulis pesan untuk menguji AI" }
                            AlertDialog.Builder(this).setTitle("Uji AI Lokal").setView(prompt)
                                .setPositiveButton("Kirim") { _, _ ->
                                    io.execute {
                                        val answer = try { localAi.ask(prompt.text.toString()) }
                                            catch (e: Exception) { "Gagal: ${e.message ?: "Provider tidak dapat dijangkau."}" }
                                        runOnUiThread { AlertDialog.Builder(this).setTitle("Hasil Uji AI").setMessage(answer).setPositiveButton("Tutup", null).show() }
                                    }
                                }.setNegativeButton("Batal", null).show()
                        } catch (e: Exception) { Toast.makeText(this, e.message ?: "Konfigurasi tidak valid", Toast.LENGTH_LONG).show() }
                    }
                }
                dialog.show()
            }
    }

"""
    if marker not in s:
        raise SystemExit("MainActivity insertion marker not found; refusing to patch")
    s = s.replace(marker, dialog + marker)
    s = s.replace("Masukkan endpoint gateway Synera dan token akses. Gunakan HTTPS serta sertifikat yang dipercaya Android. Kredensial disimpan terenkripsi di Android Keystore.",
                  "Koneksi ke Gateway HTTPS eksternal/PC. Untuk AI langsung di HP, gunakan tombol AI Lokal.")
    main.write_text(s)

v = vault.read_text()
v = v.replace('fun clear() { prefs.edit().clear().apply() }',
              'fun clear() { prefs.edit().remove("gateway_url").remove("gateway_token").remove("event_cursor").apply() }')
vault.write_text(v)

runtime.write_text(r'''package id.synera.mobile

import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URI
import java.net.URL

/** Direct HTTPS provider client hosted inside the Android app; no PC gateway required. */
class LocalAiRuntime(private val vault: SecureVault) {
    fun save(provider: String, endpoint: String, model: String, apiKey: String) {
        require(provider == "gemini" || provider == "openai-compatible") { "Provider belum didukung." }
        val defaultEndpoint = if (provider == "gemini") "https://generativelanguage.googleapis.com" else "https://api.openai.com"
        val clean = endpoint.trim().ifBlank { defaultEndpoint }
        val uri = URI(clean)
        require(uri.scheme.equals("https", true) && !uri.host.isNullOrBlank() &&
            uri.rawUserInfo == null && uri.rawQuery == null && uri.rawFragment == null) {
            "Endpoint harus HTTPS dan tidak boleh berisi kredensial, query, atau fragment."
        }
        require(uri.port == -1 || uri.port in 1..65535) { "Port endpoint tidak valid." }
        require(model.trim().matches(Regex("[A-Za-z0-9._-]{1,120}"))) { "Nama model tidak valid." }
        require(apiKey.trim().isNotEmpty() && apiKey.trim().length <= 4096) { "API key tidak valid." }
        vault.put("local_ai_provider", provider)
        vault.put("local_ai_endpoint", clean.trimEnd('/'))
        vault.put("local_ai_model", model.trim())
        vault.put("local_ai_key", apiKey.trim())
    }

    fun ask(prompt: String): String {
        require(prompt.isNotBlank() && prompt.length <= 12000) { "Pesan harus 1–12.000 karakter." }
        val provider = vault.get("local_ai_provider") ?: error("Provider AI belum dikonfigurasi.")
        val endpoint = vault.get("local_ai_endpoint") ?: error("Endpoint AI belum dikonfigurasi.")
        val model = vault.get("local_ai_model") ?: error("Model AI belum dikonfigurasi.")
        val key = vault.get("local_ai_key") ?: error("API key belum dikonfigurasi.")
        val url: String
        val body: JSONObject
        if (provider == "gemini") {
            url = "$endpoint/v1beta/models/$model:generateContent?key=${java.net.URLEncoder.encode(key, "UTF-8")}"
            body = JSONObject().put("contents", JSONArray().put(JSONObject().put("parts",
                JSONArray().put(JSONObject().put("text", prompt)))))
        } else {
            url = if (endpoint.endsWith("/v1")) "$endpoint/chat/completions" else "$endpoint/v1/chat/completions"
            body = JSONObject().put("model", model).put("messages",
                JSONArray().put(JSONObject().put("role", "user").put("content", prompt))).put("stream", false)
        }
        val conn = URL(url).openConnection() as HttpURLConnection
        try {
            conn.requestMethod = "POST"
            conn.instanceFollowRedirects = false
            conn.connectTimeout = 15000
            conn.readTimeout = 90000
            conn.doOutput = true
            conn.setRequestProperty("Content-Type", "application/json; charset=utf-8")
            conn.setRequestProperty("Accept", "application/json")
            if (provider == "openai-compatible") conn.setRequestProperty("Authorization", "Bearer $key")
            conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val status = conn.responseCode
            val stream = if (status in 200..299) conn.inputStream else conn.errorStream
            val raw = stream?.bufferedReader()?.use { it.readText() } ?: "{}"
            require(raw.length <= 1_000_000) { "Respons AI terlalu besar." }
            if (status !in 200..299) {
                val detail = try { JSONObject(raw).optJSONObject("error")?.optString("message") } catch (_: Exception) { null }
                error("Provider AI HTTP $status${detail?.takeIf { it.isNotBlank() }?.let { ": ${it.take(240)}" } ?: "."}")
            }
            val json = JSONObject(raw)
            val answer = if (provider == "gemini") {
                json.optJSONArray("candidates")?.optJSONObject(0)?.optJSONObject("content")?.optJSONArray("parts")
                    ?.let { parts -> (0 until parts.length()).mapNotNull { parts.optJSONObject(it)?.optString("text") }.joinToString("\n") }
            } else {
                json.optJSONArray("choices")?.optJSONObject(0)?.optJSONObject("message")?.optString("content")
            }
            require(!answer.isNullOrBlank()) { "Provider merespons, tetapi teks jawaban tidak ditemukan." }
            return answer.take(20000)
        } finally { conn.disconnect() }
    }
}
''')

js = bridge.read_text()
start = js.find("/* SYNERA_LOCAL_AI_BUTTON */")
if start >= 0:
    js = js[:start].rstrip()
js += r"""
/* SYNERA_LOCAL_AI_BUTTON */
(() => {
  // This file is also loaded by Node-based tests; skip DOM injection outside a browser.
  if (typeof window === 'undefined' || typeof document === 'undefined' ||
      typeof document.createElement !== 'function' ||
      typeof document.addEventListener !== 'function') return;
  const installSyneraLocalAiButton = () => {
    if (!document.body || typeof document.body.appendChild !== 'function') return false;
    if (typeof document.getElementById === 'function' &&
        document.getElementById('synera-local-ai-button')) return true;
    const button = document.createElement('button');
    button.id = 'synera-local-ai-button';
    button.type = 'button';
    button.textContent = 'AI Lokal';
    button.setAttribute('aria-label', 'Konfigurasi dan uji AI lokal');
    button.style.cssText = 'position:fixed;right:14px;top:118px;z-index:2147483647;padding:9px 14px;border:1px solid #7186a8;border-radius:10px;background:#234b83;color:#fff;font:600 13px sans-serif;box-shadow:0 2px 12px #0008;cursor:pointer';
    button.addEventListener('click', () => {
      const bridge = window.SyneraAndroid;
      if (bridge && typeof bridge.configureLocalAI === 'function') {
        bridge.configureLocalAI();
      } else {
        window.alert('Jembatan AI Lokal Android belum tersedia. Silakan kirim laporan ini.');
      }
    });
    document.body.appendChild(button);
    return true;
  };
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', installSyneraLocalAiButton, { once: true });
  } else {
    installSyneraLocalAiButton();
  }

})();
"""
bridge.write_text(js)

print("Applied Android local AI provider overlay.")
