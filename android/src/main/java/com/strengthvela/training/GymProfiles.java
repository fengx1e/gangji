package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.util.HashSet;
import java.util.Set;

/** One local equipment inventory per gym. Empty active ID means no filtering. */
final class GymProfiles {
    private GymProfiles() {}

    static JSONObject empty() { return Wire.object("active", "", "items", new JSONArray()); }

    private static String key(String id) {
        if (!id.matches("[a-z0-9_-]{1,32}")) throw new IllegalArgumentException("器械或场地编号无效");
        return id;
    }

    static JSONObject checked(JSONObject input) throws JSONException {
        String active = input.optString("active", "");
        JSONArray items = input.getJSONArray("items"), clean = new JSONArray();
        if (items.length() > 20) throw new IllegalArgumentException("最多保存 20 个场地");
        Set<String> ids = new HashSet<>();
        for (int i = 0; i < items.length(); i++) {
            JSONObject entry = items.getJSONObject(i);
            String id = key(entry.getString("id")), name = entry.getString("name").trim();
            if (!ids.add(id) || name.isEmpty() || name.length() > 24)
                throw new IllegalArgumentException("场地名称或编号无效");
            JSONArray raw = entry.getJSONArray("equipment"), equipment = new JSONArray();
            if (raw.length() > 128) throw new IllegalArgumentException("器械数量超限");
            Set<String> unique = new HashSet<>();
            for (int k = 0; k < raw.length(); k++) {
                String code = key(raw.getString(k));
                if (unique.add(code)) equipment.put(code);
            }
            JSONObject gym = Wire.object("id", id, "name", name, "equipment", equipment);
            JSONObject loading = entry.optJSONObject("loading");
            if (loading != null) {
                JSONObject types = new JSONObject();
                for (String code : unique) {
                    String type = loading.optString(code);
                    if ("plate".equals(type) || "pin".equals(type) || "both".equals(type)) types.put(code, type);
                }
                if (types.length() > 0) gym.put("loading", types);
            }
            clean.put(gym);
        }
        if (!active.isEmpty() && !ids.contains(active)) throw new IllegalArgumentException("找不到当前场地");
        JSONObject result = Wire.object("active", active, "items", clean);
        if (result.toString().length() > 60000) throw new IllegalArgumentException("场地数据过长");
        return result;
    }

    // Restore missing profiles only. Keep the existing phone's selection and edits.
    static JSONObject merge(JSONObject local, JSONObject incoming) throws JSONException {
        JSONObject restored = checked(incoming);
        JSONArray existing = local.getJSONArray("items"), add = restored.getJSONArray("items");
        if (existing.length() == 0) return restored;
        JSONArray merged = new JSONArray();
        Set<String> ids = new HashSet<>();
        for (JSONArray list : new JSONArray[] {existing, add}) {
            for (int i = 0; i < list.length() && merged.length() < 20; i++) {
                JSONObject entry = list.getJSONObject(i);
                if (ids.add(entry.getString("id"))) merged.put(entry);
            }
        }
        return checked(Wire.object("active", local.optString("active"), "items", merged));
    }
}
