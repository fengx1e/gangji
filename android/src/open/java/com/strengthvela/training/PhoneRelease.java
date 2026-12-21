package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import javax.net.ssl.HttpsURLConnection;

/** Only stable phone releases from the project. Download URLs are derived, never supplied by the page. */
final class PhoneRelease {
    static final String PAGE = "https://github.com/fengx1e/gangji/releases/latest";
    private static final String API = "https://api.github.com/repos/fengx1e/gangji/releases/";
    private static final String VERSION = "(?:0|[1-9][0-9]{0,7})";
    final String version, sha256, notes;
    final long size;

    private PhoneRelease(String version, String hash, long size, String notes) throws JSONException {
        if (!valid(version) || !hash.matches("[0-9a-f]{64}") || size <= 0 || size > 2L * 1024 * 1024 * 1024)
            throw new JSONException("Invalid phone release");
        this.version = version;
        this.sha256 = hash;
        this.size = size;
        String text = notes.replaceAll("[\\p{Cntrl}&&[^\n]]", "").trim();
        this.notes = text.length() > 800 ? text.substring(0, 800) + "…" : text;
    }

    private static boolean valid(String v) { return v.matches(VERSION + "\\." + VERSION + "\\." + VERSION); }

    static boolean newer(String candidate, String installed) {
        if (!valid(candidate) || !valid(installed)) return false;
        String[] a = candidate.split("\\."), b = installed.split("\\.");
        for (int i = 0; i < 3; i++) {
            int diff = Integer.parseInt(a[i]) - Integer.parseInt(b[i]);
            if (diff != 0) return diff > 0;
        }
        return false;
    }

    String url(boolean alternate) {
        String root = alternate ? "https://cnb.cool/laiyingde/downloads/-/" : "https://github.com/fengx1e/gangji/";
        return root + "releases/download/v" + version + "/LaiYingDe-Android-" + version + ".apk";
    }

    JSONObject json() {
        return Wire.object("version",version, "hash",sha256, "size",size, "notes",notes);
    }

    static PhoneRelease restore(String json) throws JSONException {
        JSONObject r = new JSONObject(json);
        return new PhoneRelease(r.getString("version"), r.getString("hash"), r.getLong("size"),
                r.getString("notes"));
    }

    static PhoneRelease parse(JSONObject release) throws JSONException {
        String tag = release.getString("tag_name");
        if (release.optBoolean("draft", true) || release.optBoolean("prerelease", true) || !tag.startsWith("v")
                || !valid(tag.substring(1))) throw new JSONException("Not a stable release");
        String version = tag.substring(1);
        JSONArray assets = release.getJSONArray("assets");
        for (int i = 0; i < assets.length(); i++) {
            JSONObject file = assets.getJSONObject(i);
            if (!("LaiYingDe-Android-" + version + ".apk").equals(file.optString("name"))) continue;
            String digest = file.optString("digest");
            if (!"uploaded".equals(file.optString("state")) || !digest.startsWith("sha256:")) break;
            PhoneRelease result = new PhoneRelease(version, digest.substring(7), file.getLong("size"),
                    release.optString("body",""));
            if (!result.url(false).equals(file.optString("browser_download_url"))) break;
            return result;
        }
        throw new JSONException("No verified phone asset");
    }

    static PhoneRelease latest() throws IOException, JSONException {
        HttpsURLConnection conn = (HttpsURLConnection) new URL(API + "latest").openConnection();
        conn.setInstanceFollowRedirects(false);
        conn.setConnectTimeout(9000);
        conn.setReadTimeout(12000);
        conn.setRequestProperty("Accept","application/vnd.github+json");
        conn.setRequestProperty("User-Agent","LaiYingDe-Android");
        try {
            if (conn.getResponseCode() != 200) throw new IOException("Release unavailable");
            try (InputStream in = conn.getInputStream(); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
                byte[] block = new byte[8192];
                for (int n; (n = in.read(block)) >= 0;) {
                    if (out.size() + n > 512 * 1024) throw new IOException("Release too large");
                    out.write(block, 0, n);
                }
                return parse(new JSONObject(new String(out.toByteArray(), StandardCharsets.UTF_8)));
            }
        } finally {
            conn.disconnect();
        }
    }

    boolean matches(File file) throws Exception {
        if (!file.isFile() || file.length() != size) return false;
        MessageDigest sha = MessageDigest.getInstance("SHA-256");
        try (InputStream in = new FileInputStream(file)) {
            byte[] block = new byte[131072];
            for (int n; (n = in.read(block)) >= 0;) sha.update(block, 0, n);
        }
        StringBuilder actual = new StringBuilder(64);
        for (byte b : sha.digest()) actual.append(Integer.toHexString(256 | (b & 255)).substring(1));
        return sha256.contentEquals(actual);
    }
}
