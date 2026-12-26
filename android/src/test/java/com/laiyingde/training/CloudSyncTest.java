package com.laiyingde.training;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.zip.GZIPInputStream;

import static org.junit.Assert.*;

public class CloudSyncTest {
    @Test public void legacyFallbackChangesOnlyTheEnvelope() throws Exception {
        JSONObject data = Wire.object("format", Backup.FORMAT, "version", 2, "exportedAt", 456,
                "history", new JSONArray().put(Wire.object("marks", Wire.object("1", Wire.object("at", 123)))));
        byte[] bytes = CloudSync.legacyUpload(CloudSync.gzip(data.toString().getBytes(StandardCharsets.UTF_8)));
        try (GZIPInputStream input = new GZIPInputStream(new ByteArrayInputStream(bytes))) {
            JSONObject old = new JSONObject(new String(input.readAllBytes(), StandardCharsets.UTF_8));
            assertEquals("gangji-backup", old.getString("format"));
            assertEquals(data.put("format", "gangji-backup").toString(), old.toString());
        }
    }

    @Test public void acceptsOnlyPlainHttpsBaseUrls() {
        assertEquals("https://laiyingde.example.com", CloudSync.normalizeBase("  https://LaiYingDe.Example.com/ "));
        assertEquals("https://example.com:8443/plugin", CloudSync.normalizeBase("https://example.com:8443/plugin//"));
        assertNull(CloudSync.normalizeBase("http://example.com"));
        assertNull(CloudSync.normalizeBase("example.com"));
        assertNull(CloudSync.normalizeBase("https://user:pass@example.com"));
        assertNull(CloudSync.normalizeBase("https://example.com/?token=1"));
        assertNull(CloudSync.normalizeBase("https://example.com/#frag"));
        assertNull(CloudSync.normalizeBase(""));
        assertNull(CloudSync.normalizeBase(null));
        assertNull(CloudSync.normalizeBase("https://" + "a".repeat(200) + ".com"));
    }

    @Test public void keysAreLongUrlSafeTokens() {
        assertTrue(CloudSync.validKey("abcdefghijklmnopqrstuvwxyz012345"));
        assertTrue(CloudSync.validKey("A-b_".repeat(16)));
        assertFalse(CloudSync.validKey("short"));
        assertFalse(CloudSync.validKey("abcdefghijklmnopqrstuvwxyz01234 "));
        assertFalse(CloudSync.validKey("abcdefghijklmnopqrstuvwxyz0123+/"));
        assertFalse(CloudSync.validKey(null));
    }

    @Test public void gatewayTokensArePrintableWithoutSpaces() {
        assertTrue(CloudSync.validToken("eyJhbGciOiJIUzI1NiJ9.eyJzaXRlIjoiZ2FuZ2ppIn0.c2lnbmF0dXJl"));
        assertTrue(CloudSync.validToken("sites_bypass_" + "x".repeat(40)));
        assertFalse(CloudSync.validToken("short-token"));
        assertFalse(CloudSync.validToken("has space " + "x".repeat(20)));
        assertFalse(CloudSync.validToken("中文令牌" + "x".repeat(20)));
        assertFalse(CloudSync.validToken("x".repeat(4097)));
        assertFalse(CloudSync.validToken(null));
    }

    @Test public void payloadIsTheBackupWithoutTheNickname() throws Exception {
        Workout done = new Workout();
        done.start(LegacyFixture.defaultTemplate(), 1_800_000_000_000L);
        done.end(1_800_003_600_000L, true);
        JSONObject backup = Backup.build(Wire.object("version", "0.3.0"), new JSONArray(), List.of(done),
                Wire.object("name", "小王", "notes", Wire.object("ex_0025", "握距一拳半")), 1_800_004_000_000L);
        JSONObject body = CloudSync.payload(backup);
        assertEquals("laiyingde-backup", body.getString("format"));
        assertEquals(Backup.VERSION, body.getInt("version"));
        assertEquals(1_800_004_000_000L, body.getLong("exportedAt"));
        assertEquals(1, body.getJSONArray("history").length());
        assertFalse(body.getJSONObject("personal").has("name"));
        assertEquals("握距一拳半", body.getJSONObject("personal").getJSONObject("notes").getString("ex_0025"));
        assertEquals("小王", backup.getJSONObject("personal").getString("name"));
    }

    @Test public void gzipRoundTrips() throws Exception {
        byte[] raw = "{\"format\":\"laiyingde-backup\",\"history\":[]}".repeat(200).getBytes(StandardCharsets.UTF_8);
        byte[] packed = CloudSync.gzip(raw);
        assertTrue(packed.length < raw.length);
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        try (GZIPInputStream in = new GZIPInputStream(new ByteArrayInputStream(packed))) { in.transferTo(out); }
        assertArrayEquals(raw, out.toByteArray());
    }

    @Test public void responsesMapToRetryOrStopAsTheContractSays() {
        CloudSync.Result ok = CloudSync.classify(200, "{\"ok\":true,\"workouts\":3}");
        assertEquals(CloudSync.Outcome.OK, ok.outcome());
        assertEquals(3, ok.body().optInt("workouts"));
        assertEquals(CloudSync.Outcome.OK, CloudSync.classify(409, "{\"ok\":false,\"error\":\"stale\"}").outcome());
        for (int code : new int[]{400, 401, 403, 404, 413, 415, 422, 418}) {
            assertEquals("HTTP " + code, CloudSync.Outcome.FAIL, CloudSync.classify(code, "").outcome());
        }
        for (int code : new int[]{408, 429, 500, 502, 503}) {
            assertEquals("HTTP " + code, CloudSync.Outcome.RETRY, CloudSync.classify(code, "<html>").outcome());
        }
        String message = CloudSync.classify(401, "{\"ok\":false,\"error\":\"unauthorized\",\"message\":\"卧推 100kg\"}").message();
        assertFalse("server text is never shown", message.contains("卧推"));
        assertTrue("plugin 401 blames the upload key", message.contains("上传密钥"));
    }

    @Test public void gatewayRejectionsAreToldApartFromABadUploadKey() {
        CloudSync.Result html = CloudSync.classify(401, "<!doctype html><title>Sign in</title>");
        assertEquals(CloudSync.Outcome.FAIL, html.outcome());
        assertEquals(CloudSync.GATEWAY_MESSAGE, html.message());
        assertEquals(CloudSync.GATEWAY_MESSAGE, CloudSync.classify(403, "").message());
        assertEquals(CloudSync.GATEWAY_MESSAGE, CloudSync.classify(302, "").message());
        assertEquals(CloudSync.Outcome.FAIL, CloudSync.classify(302, "").outcome());
        assertNotEquals(CloudSync.GATEWAY_MESSAGE, CloudSync.classify(401, "{\"ok\":false,\"error\":\"unauthorized\"}").message());
    }
}
