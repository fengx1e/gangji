package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.Set;

/**
 * Exercises the user adds when the catalog has no match: {@code {k, n, p, e}} with a {@code cx_} key, a name,
 * a body part and an equipment group from the library's lists. Keep the key across renames.
 * Old IDs have eight hexadecimal digits. New IDs carry 128 bits independent of the name.
 */
final class CustomExercises {
    static final int MAX = 300;
    static final Set<String> PARTS = Set.of("胸部", "背部", "下肢", "肩部", "手臂", "核心", "有氧");
    static final Set<String> EQUIPS = Set.of("杠铃", "哑铃", "绳索", "固定器械", "自重", "其他");

    private CustomExercises() {}

    /** A clean entry, or an IllegalArgumentException that the page shows as is. */
    static JSONObject entry(JSONObject input) throws JSONException {
        String key = input.optString("k"), name = input.optString("n").trim();
        String part = input.optString("p"), equip = input.optString("e");
        if (!key.matches("cx_(?:[0-9a-f]{8}|[0-9a-f]{32})")) throw new IllegalArgumentException("自定义动作编号无效");
        if (name.isEmpty() || name.length() > 30) throw new IllegalArgumentException("动作名称需要 1 到 30 个字");
        if (!PARTS.contains(part)) throw new IllegalArgumentException("请选择部位");
        if (!EQUIPS.contains(equip)) throw new IllegalArgumentException("请选择器械");
        if (!Workout.validOptionalMeta(input)) throw new IllegalArgumentException("记录方式无效");
        JSONObject clean = Wire.object("k", key, "n", name, "p", part, "e", equip);
        String log = input.optString("log"), sides = input.optString("sides"), load = input.optString("load");
        if (!log.isEmpty() && !"weight_reps".equals(log)) Wire.put(clean, "log", log);
        if (!sides.isEmpty() && !"both".equals(sides)) Wire.put(clean, "sides", sides);
        if (!load.isEmpty() && !"total".equals(load)) Wire.put(clean, "load", load);
        return clean;
    }

    /** {@code list} with {@code item} added, or replacing the entry with the same key. */
    static JSONArray put(JSONArray list, JSONObject item) throws JSONException {
        JSONArray result = new JSONArray();
        boolean replaced = false;
        for (int i = 0; i < list.length(); i++) {
            JSONObject current = list.optJSONObject(i);
            if (current == null) continue;
            if (current.optString("k").equals(item.getString("k"))) { result.put(item); replaced = true; }
            else result.put(current);
        }
        if (!replaced) {
            if (result.length() >= MAX) throw new IllegalArgumentException("自定义动作最多 " + MAX + " 个");
            result.put(item);
        }
        return result;
    }

    static JSONArray remove(JSONArray list, String key) {
        JSONArray result = new JSONArray();
        for (int i = 0; i < list.length(); i++) {
            JSONObject current = list.optJSONObject(i);
            if (current != null && !current.optString("k").equals(key)) result.put(current);
        }
        return result;
    }

    /** Adds the valid incoming entries whose key this phone lacks. Returns how many were added. */
    static int merge(JSONArray mine, JSONArray incoming) throws JSONException {
        int added = 0;
        for (int i = 0; i < incoming.length() && mine.length() < MAX; i++) {
            JSONObject raw = incoming.optJSONObject(i);
            if (raw == null) continue;
            JSONObject item;
            try { item = entry(raw); } catch (IllegalArgumentException invalid) { continue; }
            if (find(mine, item.getString("k")) >= 0) continue;
            mine.put(item);
            added++;
        }
        return added;
    }

    static int find(JSONArray list, String key) {
        for (int i = 0; i < list.length(); i++) {
            JSONObject current = list.optJSONObject(i);
            if (current != null && current.optString("k").equals(key)) return i;
        }
        return -1;
    }
}
