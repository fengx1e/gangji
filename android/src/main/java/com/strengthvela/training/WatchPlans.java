package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;

/** Optional v2 watch cache. Only export complete plans, in phone order, with no history or notes. */
final class WatchPlans {
    private WatchPlans() {}

    static JSONObject snapshot(JSONArray templates) {
        JSONArray plans = new JSONArray();
        int remaining = 12 * 1024;
        for (int i = 0; i < templates.length() && plans.length() < 8; i++) {
            JSONObject template = templates.optJSONObject(i);
            try {
                Workout w = new Workout();
                w.start(Templates.parse(template, false), 1);
                JSONObject wire = w.wire();
                JSONObject plan = Wire.object("name", w.name, "restSeconds", w.restSeconds,
                        "moves", w.moves, "marks", w.marks, "selected", w.selected);
                for (String key : new String[]{"sequence", "rounds", "rests", "restHints"})
                    if (wire.has(key)) Wire.put(plan, key, wire.opt(key));
                int bytes = plan.toString().getBytes(StandardCharsets.UTF_8).length;
                if (bytes > 6144 || bytes > remaining) continue;
                remaining -= bytes;
                plans.put(plan);
            } catch (JSONException | IllegalArgumentException badPlan) {
                // Empty or obsolete templates cannot be started independently.
            }
        }
        String data = templates.length() + "/" + plans;
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(data.getBytes(StandardCharsets.UTF_8));
            return Wire.object("tag", Arrays.toString(Arrays.copyOf(digest, 12)),
                    "plans", plans, "total", templates.length());
        } catch (NoSuchAlgorithmException impossible) { throw new AssertionError(impossible); }
    }

    /** The watch retries its queue head until the assembled archive is committed and acknowledged. */
    static final class Parts {
        private String session;
        private String[] chunks;
        private int received;

        JSONObject take(JSONObject part) throws JSONException {
            String id = part.optString("session");
            int total = Wire.integer(part, "total", -1), index = Wire.integer(part, "index", -1);
            String data = part.optString("data");
            if (!id.matches("manual_watch_[a-z0-9_]{5,36}") || total < 2 || total > 64 ||
                    index < 0 || index >= total || data.isEmpty() || data.length() > 220) return null;
            if (!id.equals(session) || chunks == null || chunks.length != total) {
                session = id;
                chunks = new String[total];
                received = 0;
            }
            if (chunks[index] == null) received++;
            chunks[index] = data;
            if (received != total) return null;
            StringBuilder joined = new StringBuilder();
            for (String chunk : chunks) joined.append(chunk);
            chunks = null;
            JSONObject item = new JSONObject(joined.toString());
            return id.equals(item.optString("session")) && "archive".equals(item.optString("type"))
                    && Wire.integer(item, "v", -1) == Wire.VERSION ? item : null;
        }
    }
}
