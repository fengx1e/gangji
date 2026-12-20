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

    static JSONObject snapshot(JSONArray templates) { return snapshot(templates, null, 0); }

    /**
     * `prepared`: {plans: [{id, from, until, moves}]} the page wrote (personal tools key watchPlans): plans with
     * weeks or % of 1RM as this week asks, worked out with the gym's loads and the user's 1RM. Used while `now` is
     * inside [from, until); otherwise the stored plan goes out as written.
     */
    static JSONObject snapshot(JSONArray templates, JSONObject prepared, long now) {
        JSONArray plans = new JSONArray();
        int remaining = 12 * 1024;
        for (int i = 0; i < templates.length() && plans.length() < 8; i++) {
            JSONObject template = ready(templates.optJSONObject(i), prepared, now);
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

    private static JSONObject ready(JSONObject template, JSONObject prepared, long now) {
        JSONArray list = prepared == null ? null : prepared.optJSONArray("plans");
        if (template == null || list == null) return template;
        for (int i = 0; i < list.length(); i++) {
            JSONObject p = list.optJSONObject(i);
            if (p == null || p.optLong("id") != template.optLong("id") || template.optLong("id") <= 0) continue;
            if (now < p.optLong("from") || now >= p.optLong("until") || p.optJSONArray("moves") == null) continue;
            try {
                JSONObject copy = new JSONObject(template.toString());
                Wire.put(copy, "moves", p.optJSONArray("moves"));
                Templates.parse(copy, false);
                return copy;
            } catch (JSONException | IllegalArgumentException stale) { return template; }
        }
        return template;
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
