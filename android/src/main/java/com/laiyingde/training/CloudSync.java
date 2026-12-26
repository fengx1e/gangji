package com.laiyingde.training;

import android.app.job.JobInfo;
import android.app.job.JobScheduler;
import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URI;
import java.net.URISyntaxException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyStore;
import java.util.Locale;
import java.util.zip.GZIPOutputStream;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/**
 * Optional upload of the backup snapshot to the user's own ChatGPT plugin server.
 * The wire contract lives in docs/cloud-sync.md; keep both in step.
 */
final class CloudSync {
    static final int JOB_ID = 7301;
    /** Every 15 minutes: pick up changes ChatGPT queued while the app was closed. */
    static final int PULL_JOB_ID = 7302;
    static final long PULL_INTERVAL_MS = 15 * 60_000L;
    static final long DEBOUNCE_MS = 15_000;
    static final int MAX_COMPRESSED = 8 << 20;
    static final int MAX_UNCOMPRESSED = 32 << 20;
    static final String BACKUP_PATH = "/laiyingde/v1/backup";
    static final String HEALTH_PATH = "/hub/v1/health/export";
    static final String STATUS_PATH = "/laiyingde/v1/status";
    static final String CHANGES_PATH = "/laiyingde/v1/changes";
    private static final int MAX_HEALTH_RESPONSE = 4 << 20;
    private static final int MAX_CHANGES_RESPONSE = 4 << 20;
    private static final int MAX_URL = 200;
    private static final int MAX_RESPONSE = 16 * 1024;
    private static final String PREFS = "cloud-sync";
    private static final String KEY_ALIAS = "laiyingde-cloud-sync";
    private static final String KEYSTORE = "AndroidKeyStore";

    enum Outcome { OK, RETRY, FAIL }

    /** What one request achieved; message is fixed Chinese text, never server-supplied content. */
    record Result(Outcome outcome, String message, int code, JSONObject body) {}

    /** The Sites gateway token (OAI-Sites-Authorization) and the plugin's upload key (Authorization). */
    record Credentials(String token, String key) {}

    static final String GATEWAY_MESSAGE = "网关令牌无效或已更换，请在 Sites 设置中查看后重新填写";

    private final SharedPreferences prefs;

    CloudSync(Context context) {
        prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    // ---- Pure helpers (unit tested) ----

    /** An https base URL without query, fragment, credentials or trailing slash, or null when unusable. */
    static String normalizeBase(String raw) {
        if (raw == null) return null;
        String text = raw.trim();
        while (text.endsWith("/")) text = text.substring(0, text.length() - 1);
        if (text.isEmpty() || text.length() > MAX_URL) return null;
        try {
            URI uri = new URI(text);
            if (!"https".equalsIgnoreCase(uri.getScheme()) || uri.getHost() == null || uri.getHost().isEmpty()) return null;
            if (uri.getRawUserInfo() != null || uri.getRawQuery() != null || uri.getRawFragment() != null) return null;
            return "https://" + uri.getRawAuthority().toLowerCase(Locale.ROOT) + (uri.getRawPath() == null ? "" : uri.getRawPath());
        } catch (URISyntaxException invalid) {
            return null;
        }
    }

    static boolean validKey(String key) {
        return key != null && key.matches("[A-Za-z0-9_-]{32,256}");
    }

    /** The Sites bypass token is opaque: printable ASCII without spaces. */
    static boolean validToken(String token) {
        return token != null && token.matches("[\\x21-\\x7E]{16,4096}");
    }

    /** The upload body: the backup as exported, minus the nickname. */
    static JSONObject payload(JSONObject backup) throws JSONException {
        JSONObject copy = new JSONObject(backup.toString());
        JSONObject personal = copy.optJSONObject("personal");
        if (personal != null) personal.remove("name");
        return copy;
    }

    static byte[] gzip(byte[] raw) throws IOException {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream(Math.max(1024, raw.length / 4));
        try (GZIPOutputStream zip = new GZIPOutputStream(bytes)) { zip.write(raw); }
        return bytes.toByteArray();
    }

    static Result classify(int code, String text) {
        JSONObject body;
        try { body = text == null || text.isEmpty() ? new JSONObject() : new JSONObject(text); }
        catch (JSONException notJson) { body = new JSONObject(); }
        if (code >= 200 && code < 300) return new Result(Outcome.OK, "", code, body);
        // The plugin always answers in JSON with an error code; anything else came from the Sites gateway.
        boolean fromPlugin = body.has("error");
        if (code >= 300 && code < 400) return new Result(Outcome.FAIL, GATEWAY_MESSAGE, code, body);
        return switch (code) {
            case 409 -> new Result(Outcome.OK, "服务器已有更新的数据", code, body);
            case 401, 403 -> new Result(Outcome.FAIL, fromPlugin ? "上传密钥无效或已作废" : GATEWAY_MESSAGE, code, body);
            case 400 -> new Result(Outcome.FAIL, "服务器无法识别上传的数据", code, body);
            case 404 -> new Result(Outcome.FAIL, "服务器地址不对，或插件尚未支持同步", code, body);
            case 413 -> new Result(Outcome.FAIL, "数据超过服务器的大小上限", code, body);
            case 415 -> new Result(Outcome.FAIL, "服务器要求的格式不同，请更新来硬的", code, body);
            case 422 -> new Result(Outcome.FAIL, "服务器不支持这个备份版本，请更新插件", code, body);
            default -> code == 408 || code == 429 || code >= 500
                    ? new Result(Outcome.RETRY, "服务器暂时不可用，稍后自动重试", code, body)
                    : new Result(Outcome.FAIL, "服务器返回错误 " + code, code, body);
        };
    }

    // ---- Settings and status ----

    boolean enabled() { return prefs.getBoolean("enabled", false); }
    String base() { return prefs.getString("url", ""); }
    boolean hasKey() { return prefs.contains("keyData"); }
    boolean hasToken() { return prefs.contains("tokenData"); }
    boolean shareTraining() { return prefs.getBoolean("shareTraining", false); }
    boolean pending() { return prefs.getBoolean("pending", false); }
    long dirtyAt() { return prefs.getLong("dirtyAt", 0); }

    /** What the page may see. Never includes the key. */
    JSONObject snapshot() {
        return Wire.object("enabled", enabled(), "shareTraining", shareTraining(), "url", base(), "hasKey", hasKey(), "hasToken", hasToken(), "pending", pending(),
                "lastSuccessAt", prefs.getLong("lastSuccessAt", 0), "lastExportedAt", prefs.getLong("lastExportedAt", 0),
                "lastWorkouts", prefs.getInt("lastWorkouts", 0), "lastError", prefs.getString("lastError", ""),
                "lastErrorAt", prefs.getLong("lastErrorAt", 0));
    }

    /** Saves the server and, when given, a new key or token. A blank key or token keeps the stored one. */
    void configure(String url, String key, String token, boolean enable, boolean shareTraining) throws GeneralSecurityException {
        String base = normalizeBase(url);
        if (base == null) throw new IllegalArgumentException("请填写以 https:// 开头的服务器地址");
        // Move a key and token saved before the rename to the new Keystore key first, so a blank field keeps working.
        if (hasKey() && hasToken()) try { credentials(); } catch (GeneralSecurityException unreadable) { /* replaced below */ }
        String trimmed = key == null ? "" : key.trim();
        String gate = token == null ? "" : token.trim();
        if (gate.regionMatches(true, 0, "Bearer ", 0, 7)) gate = gate.substring(7).trim();
        if (!trimmed.isEmpty() && !validKey(trimmed)) throw new IllegalArgumentException("上传密钥格式不对，请从插件设置里重新复制");
        if (trimmed.isEmpty() && !hasKey()) throw new IllegalArgumentException("请填写上传密钥");
        if (!gate.isEmpty() && !validToken(gate)) throw new IllegalArgumentException("网关令牌格式不对，请从 Sites 设置里重新复制");
        if (gate.isEmpty() && !hasToken()) throw new IllegalArgumentException("请填写网关令牌");
        SharedPreferences.Editor edit = prefs.edit().putString("url", base).putBoolean("enabled", enable).putBoolean("shareTraining", shareTraining)
                .remove("lastError").remove("lastErrorAt");
        if (!base.equals(base())) edit.remove("lastSuccessAt").remove("lastExportedAt").remove("lastWorkouts");
        if (!trimmed.isEmpty()) {
            String[] sealed = seal(trimmed);
            edit.putString("keyIv", sealed[0]).putString("keyData", sealed[1]);
        }
        if (!gate.isEmpty()) {
            String[] sealed = seal(gate);
            edit.putString("tokenIv", sealed[0]).putString("tokenData", sealed[1]);
        }
        edit.apply();
    }

    /** Turns sync off and forgets the server and key on this phone. Server-side data is left alone. */
    void clear(Context context) {
        prefs.edit().clear().apply();
        try {
            KeyStore store = KeyStore.getInstance(KEYSTORE);
            store.load(null);
            if (store.containsAlias(KEY_ALIAS)) store.deleteEntry(KEY_ALIAS);
        } catch (GeneralSecurityException | IOException ignored) {
            // the preferences holding the ciphertext are already gone
        }
        jobs(context).cancel(JOB_ID);
        jobs(context).cancel(PULL_JOB_ID);
        new GptChanges(context).clear();
    }

    Credentials credentials() throws GeneralSecurityException {
        return new Credentials(open("token"), open("key"));
    }

    private String open(String name) throws GeneralSecurityException {
        String iv = prefs.getString(name + "Iv", null), data = prefs.getString(name + "Data", null);
        if (iv == null || data == null) throw new GeneralSecurityException("missing " + name);
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, DeviceKeys.secret(KEY_ALIAS), new GCMParameterSpec(128, Base64.decode(iv, Base64.NO_WRAP)));
        return new String(cipher.doFinal(Base64.decode(data, Base64.NO_WRAP)), StandardCharsets.UTF_8);
    }

    void markDirty(long now) { prefs.edit().putBoolean("pending", true).putLong("dirtyAt", now).apply(); }

    /** Clears the pending flag only if nothing changed after this snapshot was taken. */
    void recordSuccess(long snapshotAt, int workouts, long now) {
        SharedPreferences.Editor edit = prefs.edit().putLong("lastSuccessAt", now).putLong("lastExportedAt", snapshotAt)
                .putInt("lastWorkouts", workouts).remove("lastError").remove("lastErrorAt");
        if (dirtyAt() <= snapshotAt) edit.putBoolean("pending", false);
        edit.apply();
    }

    void recordFailure(String message, long now) {
        prefs.edit().putString("lastError", message).putLong("lastErrorAt", now).apply();
    }

    private static String[] seal(String key) throws GeneralSecurityException {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, DeviceKeys.secret(KEY_ALIAS));
        byte[] data = cipher.doFinal(key.getBytes(StandardCharsets.UTF_8));
        return new String[]{Base64.encodeToString(cipher.getIV(), Base64.NO_WRAP), Base64.encodeToString(data, Base64.NO_WRAP)};
    }

    // ---- Scheduling ----

    /** Called after any change to data that a backup carries. */
    static void changed(Context context) {
        CloudSync sync = new CloudSync(context);
        if (!sync.enabled()) return;
        sync.markDirty(System.currentTimeMillis());
        schedule(context, DEBOUNCE_MS);
    }

    /** Re-queues an upload that did not finish before the process ended, and keeps the periodic pull. */
    static void resume(Context context) {
        CloudSync sync = new CloudSync(context);
        if (!sync.enabled()) return;
        if (sync.pending() && jobs(context).getPendingJob(JOB_ID) == null) schedule(context, 0);
        if (jobs(context).getPendingJob(PULL_JOB_ID) == null) {
            jobs(context).schedule(new JobInfo.Builder(PULL_JOB_ID, new ComponentName(context, SyncJobService.class))
                    .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPeriodic(PULL_INTERVAL_MS).build());
        }
    }

    /** Checks for ChatGPT changes now (app opened), unless a sync is already queued. */
    static void pullSoon(Context context) {
        if (new CloudSync(context).enabled() && jobs(context).getPendingJob(JOB_ID) == null) schedule(context, 0);
    }

    /** Replaces any queued upload, so bursts of changes collapse into one. */
    static void schedule(Context context, long delay) {
        JobInfo job = new JobInfo.Builder(JOB_ID, new ComponentName(context, SyncJobService.class))
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                .setMinimumLatency(delay)
                .setBackoffCriteria(60_000, JobInfo.BACKOFF_POLICY_EXPONENTIAL)
                .build();
        jobs(context).schedule(job);
    }

    static void cancel(Context context) {
        jobs(context).cancel(JOB_ID);
        jobs(context).cancel(PULL_JOB_ID);
    }

    private static JobScheduler jobs(Context context) {
        return context.getSystemService(JobScheduler.class);
    }

    // ---- Network (call off the main thread) ----

    Result upload(byte[] gzipped, long exportedAt, Credentials auth) {
        return request("PUT", BACKUP_PATH, auth, gzipped, exportedAt);
    }

    Result status(Credentials auth) {
        return request("GET", STATUS_PATH, auth, null, 0);
    }

    // Optional read only. Never record an error or schedule a retry on the backup channel.
    JSONObject health(HealthHub.Query query, String expectedBase) throws GeneralSecurityException {
        if (!enabled()) return null;
        Credentials auth = credentials();
        if (!enabled() || !expectedBase.equals(base())) return null;
        return healthBody(request("GET", query.path(), auth, null, 0, expectedBase));
    }

    static JSONObject healthBody(Result response) {
        return response.code() == 200 && response.body().optBoolean("ok") ? response.body() : null;
    }

    /** The changes ChatGPT queued. A 404 means the plugin predates ChatGPT writes. */
    Result changes(Credentials auth) {
        return request("GET", CHANGES_PATH, auth, null, 0);
    }

    /** Tells the server what happened to changes: [{id, status: applied|failed|undone, message?}]. */
    Result report(org.json.JSONArray results, Credentials auth) {
        byte[] body = Wire.object("results", results).toString().getBytes(StandardCharsets.UTF_8);
        return request("POST", CHANGES_PATH, auth, body, -1);
    }

    /** exportedAt < 0 sends {@code body} as plain JSON; otherwise as a gzipped snapshot. */
    private Result request(String method, String path, Credentials auth, byte[] body, long exportedAt) {
        String server = base();
        Result result = request(method, path, auth, body, exportedAt, server);
        if (result.code() != 404 || !path.startsWith("/laiyingde/v1/")) return result;
        // Old Sites validate both the path and the backup envelope. Never retry auth or ambiguous failures.
        if (BACKUP_PATH.equals(path)) {
            try {
                body = legacyUpload(body);
            } catch (IOException | JSONException invalid) {
                return result;
            }
        }
        return request(method, path.replace("/laiyingde/v1/", "/gangji/v1/"), auth, body, exportedAt, server);
    }

    static byte[] legacyUpload(byte[] snapshot) throws IOException, JSONException {
        try (InputStream input = new java.util.zip.GZIPInputStream(new java.io.ByteArrayInputStream(snapshot))) {
            JSONObject data = new JSONObject(read(input, MAX_UNCOMPRESSED));
            data.put("format", "gangji-backup");
            return gzip(data.toString().getBytes(StandardCharsets.UTF_8));
        }
    }

    private Result request(String method, String path, Credentials auth, byte[] body, long exportedAt, String server) {
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(server + path).openConnection();
            connection.setRequestMethod(method);
            connection.setConnectTimeout(15_000);
            connection.setReadTimeout(30_000);
            connection.setInstanceFollowRedirects(false);
            connection.setUseCaches(false);
            connection.setRequestProperty("OAI-Sites-Authorization", "Bearer " + auth.token());
            connection.setRequestProperty("Authorization", "Bearer " + auth.key());
            connection.setRequestProperty("Accept", "application/json");
            if (body != null) {
                connection.setDoOutput(true);
                connection.setFixedLengthStreamingMode(body.length);
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                if (exportedAt >= 0) {
                    connection.setRequestProperty("Content-Encoding", "gzip");
                    connection.setRequestProperty(path.startsWith("/gangji/") ? "X-Gangji-Exported-At" : "X-LaiYingDe-Exported-At", Long.toString(exportedAt));
                }
                try (OutputStream out = connection.getOutputStream()) { out.write(body); }
            }
            int code = connection.getResponseCode();
            int limit = path.startsWith(HEALTH_PATH + "?") ? MAX_HEALTH_RESPONSE
                    : path.endsWith("/changes") && "GET".equals(method) ? MAX_CHANGES_RESPONSE : MAX_RESPONSE;
            return classify(code, read(code >= 400 ? connection.getErrorStream() : connection.getInputStream(), limit));
        } catch (IOException | RuntimeException offline) {
            return new Result(Outcome.RETRY, "网络不可用或服务器无响应，稍后自动重试", 0, new JSONObject());
        } finally {
            if (connection != null) connection.disconnect();
        }
    }

    private static String read(InputStream stream, int limit) throws IOException {
        if (stream == null) return "";
        try (InputStream in = stream) {
            ByteArrayOutputStream bytes = new ByteArrayOutputStream();
            byte[] buffer = new byte[4096];
            for (int n; (n = in.read(buffer)) != -1 && bytes.size() < limit; ) bytes.write(buffer, 0, n);
            return bytes.toString(StandardCharsets.UTF_8.name());
        }
    }
}
