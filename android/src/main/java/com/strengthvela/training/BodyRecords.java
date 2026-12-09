package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Body measurements as plain JSON, one entry per calendar day ({@code {day, height, weight, ...}}).
 * Height and weight are always recorded; the rest are optional fields the user switches on.
 * A missing key or 0 means "not recorded".
 */
final class BodyRecords {
    static final String[] BASE = {"height", "weight"};
    private static final Map<String, double[]> RANGES = new LinkedHashMap<>();

    static {
        RANGES.put("height", new double[] {50, 260});
        RANGES.put("weight", new double[] {15, 500});
        RANGES.put("bodyFat", new double[] {0.1, 100});
        RANGES.put("skeletalMuscle", new double[] {0.1, 300});
        RANGES.put("chest", new double[] {20, 300});
        RANGES.put("waist", new double[] {20, 300});
        RANGES.put("hip", new double[] {20, 300});
        RANGES.put("arm", new double[] {5, 150});
        RANGES.put("thigh", new double[] {10, 200});
    }

    private BodyRecords() {}

    static Iterable<String> keys() { return RANGES.keySet(); }

    static boolean optional(String key) { return RANGES.containsKey(key) && !isBase(key); }

    private static boolean isBase(String key) { return BASE[0].equals(key) || BASE[1].equals(key); }

    /** Rounds to one decimal, 0 for "cleared". Throws if the value is outside its range. */
    static float value(String key, double raw) {
        double[] range = RANGES.get(key);
        if (range == null) throw new IllegalArgumentException("未知的身体数据 " + key);
        if (raw == 0) return 0;
        if (!Double.isFinite(raw) || raw < range[0] || raw > range[1]) throw new IllegalArgumentException("身体数据超出范围");
        return Math.round(raw * 10) / 10f;
    }

    /** Applies every known metric present in {@code values} to {@code entry}; 0 removes it. */
    static void apply(JSONObject entry, JSONObject values) throws JSONException {
        for (String key : RANGES.keySet()) {
            if (!values.has(key)) continue;
            float value = value(key, values.getDouble(key));
            if (value > 0) entry.put(key, (Object) value); // boxed Float keeps "70.2" rather than 70.19999…
            else entry.remove(key);
        }
    }

    static boolean empty(JSONObject entry) {
        for (String key : RANGES.keySet()) if (entry.optDouble(key, 0) > 0) return false;
        return true;
    }

    static int find(JSONArray history, String day) throws JSONException {
        for (int i = 0; i < history.length(); i++) {
            if (day.equals(history.getJSONObject(i).optString("day"))) return i;
        }
        return -1;
    }

    /** Merges values into the entry for {@code day}, creating it when something was recorded. */
    static JSONArray upsert(JSONArray history, String day, JSONObject values) throws JSONException {
        int index = find(history, day);
        JSONObject entry = index >= 0 ? history.getJSONObject(index) : Wire.object("day", day);
        apply(entry, values);
        return store(history, index, entry);
    }

    /** Edits an existing day. Clearing every value removes the entry. */
    static JSONArray edit(JSONArray history, String day, JSONObject values) throws JSONException {
        int index = find(history, day);
        if (index < 0) throw new IllegalArgumentException("找不到这条身体记录");
        JSONObject entry = new JSONObject(history.getJSONObject(index).toString());
        apply(entry, values);
        return store(history, index, entry);
    }

    static JSONArray remove(JSONArray history, String day) throws JSONException {
        int index = find(history, day);
        if (index < 0) throw new IllegalArgumentException("找不到这条身体记录");
        return without(history, index);
    }

    private static JSONArray store(JSONArray history, int index, JSONObject entry) throws JSONException {
        if (empty(entry)) return index >= 0 ? without(history, index) : history;
        if (index >= 0) history.put(index, entry);
        else history.put(entry);
        return history;
    }

    private static JSONArray without(JSONArray history, int index) throws JSONException {
        JSONArray kept = new JSONArray();
        for (int i = 0; i < history.length(); i++) if (i != index) kept.put(history.get(i));
        return kept;
    }

    /** Adds the days from {@code incoming} that {@code history} lacks; invalid entries are skipped. Returns how many were added. */
    static int merge(JSONArray history, JSONArray incoming) throws JSONException {
        int added = 0;
        for (int i = 0; i < incoming.length(); i++) {
            JSONObject source = incoming.optJSONObject(i);
            String day = source == null ? "" : source.optString("day");
            if (!day.matches("[0-9]{4}-[0-9]{2}-[0-9]{2}") || find(history, day) >= 0) continue;
            JSONObject entry = Wire.object("day", day);
            try { apply(entry, source); }
            catch (IllegalArgumentException invalid) { continue; }
            if (empty(entry)) continue;
            history.put(entry);
            added++;
        }
        return added;
    }

    /** The entry with the latest day, or null. */
    static JSONObject latest(JSONArray history) throws JSONException {
        JSONObject latest = null;
        for (int i = 0; i < history.length(); i++) {
            JSONObject entry = history.getJSONObject(i);
            if (latest == null || entry.optString("day").compareTo(latest.optString("day")) > 0) latest = entry;
        }
        return latest;
    }

    /** Optional fields in catalog order; unknown or base keys are dropped. */
    static JSONArray fields(JSONArray requested) {
        JSONArray fields = new JSONArray();
        for (String key : RANGES.keySet()) {
            if (!optional(key)) continue;
            for (int i = 0; i < requested.length(); i++) {
                if (key.equals(requested.optString(i))) { fields.put(key); break; }
            }
        }
        return fields;
    }

    /** Before the user picks fields, show the optional fields they already have data for. */
    static JSONArray recordedFields(JSONArray history) throws JSONException {
        JSONArray fields = new JSONArray();
        for (String key : RANGES.keySet()) {
            if (!optional(key)) continue;
            for (int i = 0; i < history.length(); i++) {
                if (history.getJSONObject(i).optDouble(key, 0) > 0) { fields.put(key); break; }
            }
        }
        return fields;
    }
}
