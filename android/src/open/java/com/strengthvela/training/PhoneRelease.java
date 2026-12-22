package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import javax.net.ssl.HttpsURLConnection;

/** Only stable phone releases from the project. Download URLs are derived, never supplied by the page. */
final class PhoneRelease {
    // GitHub keeps redirecting web pages after the planned rename to fengx1e/laiyingde, so the old page works for both.
    static final String PAGE = "https://github.com/fengx1e/gangji/releases/latest";
    /** The new repository name first, then the current one. Only these two can supply releases. */
    static final String[] REPOS = {"fengx1e/laiyingde", "fengx1e/gangji"};
    private static final String VERSION = "(?:0|[1-9][0-9]{0,7})";
    final String version, sha256, notes, repo;
    final long size;
    final String baseHash, patchHash;
    final long patchSize;

    boolean hasPatch() { return patchSize > 0; }

    private PhoneRelease(PhoneRelease full, String base, String patch, long bytes) throws JSONException {
        if (!base.matches("[0-9a-f]{64}") || !patch.matches("[0-9a-f]{64}") ||
                bytes <= 0 || bytes >= full.size) throw new JSONException("Invalid patch");
        version = full.version;
        repo = full.repo;
        sha256 = full.sha256;
        notes = full.notes;
        size = full.size;
        baseHash = base;
        patchHash = patch;
        patchSize = bytes;
    }

    private PhoneRelease(String repo, String version, String hash, long size, String notes) throws JSONException {
        if (!known(repo) || !valid(version) || !hash.matches("[0-9a-f]{64}") || size <= 0 || size > 2L * 1024 * 1024 * 1024)
            throw new JSONException("Invalid phone release");
        this.repo = repo;
        this.version = version;
        this.sha256 = hash;
        this.size = size;
        baseHash = patchHash = "";
        patchSize = 0;
        String text = notes.replaceAll("[\\p{Cntrl}&&[^\n]]", "").trim();
        this.notes = text.length() > 800 ? text.substring(0, 800) + "…" : text;
    }

    private static boolean known(String repo) {
        for (String r : REPOS) if (r.equals(repo)) return true;
        return false;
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

    String url(boolean alternate) { return url(alternate,false); }

    String url(boolean alternate, boolean delta) {
        String root = alternate ? "https://cnb.cool/laiyingde/downloads/-/" : "https://github.com/" + repo + "/";
        return root + "releases/download/v" + version + "/LaiYingDe-Android-" + version + (delta ? "-from-" + baseHash + ".gjd" : ".apk");
    }

    JSONObject json() {
        return Wire.object("repo",repo, "version",version, "hash",sha256, "size",size, "notes",notes,
                "base",baseHash, "patch",patchHash, "patchSize",patchSize);
    }

    static PhoneRelease restore(String json) throws JSONException {
        JSONObject r = new JSONObject(json);
        // Releases saved before the rename support have no repo and always came from fengx1e/gangji.
        PhoneRelease full = new PhoneRelease(r.optString("repo", REPOS[1]), r.getString("version"), r.getString("hash"), r.getLong("size"),
                r.getString("notes"));
        return r.optLong("patchSize",0) == 0 ? full : new PhoneRelease(full,
                r.getString("base"), r.getString("patch"), r.getLong("patchSize"));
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
            for (String repo : REPOS) {
                PhoneRelease result = new PhoneRelease(repo, version, digest.substring(7), file.getLong("size"),
                        release.optString("body",""));
                if (result.url(false).equals(file.optString("browser_download_url"))) return result;
            }
            break;
        }
        throw new JSONException("No verified phone asset");
    }

    static PhoneRelease select(JSONObject release, String installed, File base) throws JSONException {
        PhoneRelease full = parse(release);
        if (!newer(full.version,installed)) return full;
        JSONArray assets = release.getJSONArray("assets");
        String prefix = "LaiYingDe-Android-" + full.version + "-from-";
        String hash = null;
        for (int i = 0; i < assets.length(); i++) {
            JSONObject a = assets.optJSONObject(i);
            if (a == null || !a.optString("name").startsWith(prefix)) continue;
            try {
                if (hash == null) hash = ApkDelta.sha(base);
                if (!(prefix + hash + ".gjd").equals(a.optString("name"))) continue;
                String digest = a.optString("digest");
                if (!"uploaded".equals(a.optString("state")) || !digest.startsWith("sha256:")) return full;
                PhoneRelease candidate = new PhoneRelease(full,hash,digest.substring(7),a.getLong("size"));
                if (candidate.url(false,true).equals(a.optString("browser_download_url"))) return candidate;
            } catch (IOException | JSONException | SecurityException ignored) { return full; }
        }
        return full;
    }

    /** Ask the new repository name first. Before the rename it answers 404, and afterwards the old name answers 301. */
    static PhoneRelease latest(String installed, File base) throws IOException, JSONException {
        IOException failure = null;
        for (String repo : REPOS) {
            try { return latest(repo, installed, base); }
            catch (IOException e) { failure = e; }
        }
        throw failure;
    }

    private static PhoneRelease latest(String repo, String installed, File base) throws IOException, JSONException {
        HttpsURLConnection conn = (HttpsURLConnection) new URL("https://api.github.com/repos/" + repo + "/releases/latest").openConnection();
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
                return select(new JSONObject(new String(out.toByteArray(), StandardCharsets.UTF_8)),installed,base);
            }
        } finally {
            conn.disconnect();
        }
    }

    boolean matches(File file) throws Exception {
        return file.isFile() && file.length() == size && sha256.equals(ApkDelta.sha(file));
    }
}
