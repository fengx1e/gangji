package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.time.LocalDate;
import java.time.LocalTime;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Explicit opt-in. Never export the full trainingTools object or accept a generic preference key. */
final class CloudTraining {
    private static final List<String> LIST = List.of("favorites", "excluded", "folders", "reminder", "schedule");
    private static final List<String> RACK = List.of("bar", "step", "db", "pin", "stock");

    private CloudTraining() {}

    static boolean shared(String field) {
        return LIST.contains(field) || field.matches("rack_[a-z0-9_-]{1,32}");
    }

    static JSONObject backup(PersonalData personal, boolean enabled) {
        JSONObject data = personal.backup();
        if (enabled) Wire.put(data, "trainingSettings", export(personal.gyms(), personal.tools()));
        return data;
    }

    static JSONObject export(JSONObject gyms, JSONObject tools) {
        JSONObject out = Wire.object("revision", 1, "gyms", gyms);
        for (String name : LIST) if (!tools.isNull(name)) exportField(out, name, tools.opt(name));
        JSONArray items = gyms.optJSONArray("items");
        for (int i = -1; i < items.length(); i++) {
            String field = "rack_" + (i < 0 ? "default" : items.optJSONObject(i).optString("id"));
            JSONObject value = rack(tools.optJSONObject(field));
            if (value.length() > 0) exportField(out, field, value);
        }
        return out;
    }

    // Local imports can contain arbitrary nested preferences. Never forward unknown fields,
    // and do not discard a whole workout snapshot because a single setting is malformed.
    private static void exportField(JSONObject out, String field, Object value) {
        try {
            validate(field, value, null);
            Wire.put(out, field, value);
        } catch (JSONException | RuntimeException invalid) {
            // Omitted values still conflict with the actual local value on a later write.
        }
    }

    private static void only(JSONObject value, String... allowed) {
        Set<String> keys = Set.of(allowed);
        for (var it = value.keys(); it.hasNext();) require(keys.contains(it.next()));
    }

    private static boolean validId(Object raw, Set<Long> ids, boolean rest) {
        if (!(raw instanceof Number n) || n.doubleValue() != n.longValue()) return false;
        return rest && n.longValue() == 0 || n.longValue() > 0 && (ids == null || ids.contains(n.longValue()));
    }

    private static JSONObject rack(JSONObject raw) {
        JSONObject out = new JSONObject();
        if (raw != null) for (String key : RACK) if (!raw.isNull(key)) Wire.put(out, key, raw.opt(key));
        return out;
    }

    static Object read(PersonalData data, String field, String key) throws JSONException {
        if ("gyms".equals(field)) return data.gyms();
        if ("custom".equals(field)) {
            JSONArray list = data.customExercises();
            return list.optJSONObject(CustomExercises.find(list, key));
        }
        if ("exercisePref".equals(field)) return data.exercisePrefs().optJSONObject(key);
        require(shared(field));
        JSONObject tools = data.tools();
        if (!field.startsWith("rack_")) return tools.opt(field);
        JSONObject value = rack(tools.optJSONObject(field));
        return value.length() == 0 ? null : value;
    }

    static void write(PersonalData data, String field, String key, Object value) throws JSONException {
        switch (field) {
            case "gyms" -> data.saveGyms((JSONObject) value);
            case "custom" -> {
                if (value == null || value == JSONObject.NULL) data.deleteCustomExercise(key);
                else data.saveCustomExercise((JSONObject) value);
            }
            case "exercisePref" -> data.saveExercisePref(key, value instanceof JSONObject obj ? obj : null);
            default -> {
                require(shared(field));
                if (field.startsWith("rack_")) {
                    // Do not touch local per-machine overrides or other unshared fields.
                    JSONObject current = data.tools().optJSONObject(field);
                    if (current == null) current = new JSONObject();
                    for (String k : RACK) {
                        current.remove(k);
                        if (value instanceof JSONObject next && next.has(k)) current.put(k, next.get(k));
                    }
                    value = current.length() == 0 ? JSONObject.NULL : current;
                }
                data.setTrainingTool(field, value);
            }
        }
    }

    private static void require(boolean ok) {
        if (!ok) throw new IllegalArgumentException("训练设置无效，请在手机核对");
    }

    // JSON object member order and numeric encoding can differ across JavaScript and Android.
    static boolean same(Object a, Object b) throws JSONException {
        if (a == null || a == JSONObject.NULL) return b == null || b == JSONObject.NULL;
        if (a instanceof Number x && b instanceof Number y) return x.doubleValue() == y.doubleValue();
        if (a instanceof JSONObject x && b instanceof JSONObject y) {
            if (x.length() != y.length()) return false;
            for (var it = x.keys(); it.hasNext();) {
                String k = it.next();
                if (!y.has(k) || !same(x.get(k), y.get(k))) return false;
            }
            return true;
        }
        if (a instanceof JSONArray x && b instanceof JSONArray y) {
            if (x.length() != y.length()) return false;
            for (int i = 0; i < x.length(); i++) if (!same(x.get(i), y.get(i))) return false;
            return true;
        }
        return a.equals(b);
    }

    static GptChanges.Applied apply(GptChanges.Target target, JSONObject op) throws JSONException {
        if (!target.sharing()) throw new IllegalArgumentException("未授权同步训练设置");
        String field = op.getString("field"), key = op.optString("key");
        require(shared(field) || "gyms".equals(field) || "custom".equals(field) || "exercisePref".equals(field));
        Object before = target.setting(field, key);
        if (!same(before, op.get("expected"))) throw new IllegalArgumentException("手机设置已变化，请同步后重新确认");
        Object next = op.get("value");
        if ("custom".equals(field)) {
            require(key.matches("cx_(?:[0-9a-f]{8}|[0-9a-f]{32})"));
            if (!op.isNull("value")) {
                next = CustomExercises.entry(op.getJSONObject("value"));
                require(key.equals(((JSONObject) next).getString("k")));
            }
        } else if ("exercisePref".equals(field)) {
            require(PersonalData.validNoteKey(key));
            if (!op.isNull("value")) require(same(next, PersonalData.cleanExercisePref(op.getJSONObject("value"))));
        } else if ("gyms".equals(field)) {
            next = GymProfiles.checked(op.getJSONObject("value"));
        } else if (!op.isNull("value")) {
            validate(field, next, target.templates());
        }
        target.setting(field, key, next);
        JSONObject undo = Wire.object("type", "trainingSetting", "field", field, "key", key,
                "expected", next, "value", before == null ? JSONObject.NULL : before);
        return new GptChanges.Applied("训练设置 · " + label(field), undo);
    }

    private static String label(String field) {
        return switch (field) {
            case "custom" -> "自定义动作";
            case "exercisePref" -> "动作偏好";
            case "gyms" -> "场地";
            case "favorites" -> "收藏";
            case "excluded" -> "排除项";
            case "schedule" -> "排程";
            case "reminder" -> "训练提醒";
            case "folders" -> "计划文件夹";
            default -> "器械配重";
        };
    }

    static void validate(String field, Object value, JSONArray plans) throws JSONException {
        // Check live references only on writes. A local export can still refer to a deleted plan.
        Set<Long> ids = plans == null ? null : new HashSet<>();
        if (plans != null) for (int i = 0; i < plans.length(); i++) ids.add(plans.getJSONObject(i).getLong("id"));
        switch (field) {
            case "favorites", "excluded" -> {
                JSONArray keys = (JSONArray) value;
                for (int i = 0; i < keys.length(); i++) require(PersonalData.validNoteKey(keys.getString(i)));
            }
            case "reminder" -> {
                JSONObject r = (JSONObject) value;
                only(r, "at", "gap");
                require(r.get("gap") instanceof Number);
                require(r.getString("at").matches("[0-9]{2}:[0-9]{2}") && Set.of(0,2,3,4,7).contains(r.getInt("gap")));
                LocalTime.parse(r.getString("at"));
            }
            case "schedule" -> {
                JSONObject s = (JSONObject) value;
                only(s, "method", "since", "week", "order", "exceptions", "defer", "skip");
                require(s.get("since") instanceof Number && s.getLong("since") > 0);
                if (s.has("skip")) require(s.get("skip") instanceof Number && s.getInt("skip") >= 0);
                boolean fixed = "fixed".equals(s.getString("method"));
                require(fixed || "rotate".equals(s.getString("method")));
                JSONArray list = s.getJSONArray(fixed ? "week" : "order");
                require(fixed ? list.length() == 7 : list.length() > 0);
                checkIds(list, ids, fixed);
                if (s.has(fixed ? "order" : "week"))
                    checkIds(s.getJSONArray(fixed ? "order" : "week"), null, !fixed);
                if (!s.optString("defer").isEmpty()) LocalDate.parse(s.getString("defer"));
                JSONObject exceptions = s.has("exceptions") ? s.getJSONObject("exceptions") : null;
                if (exceptions != null) for (var it = exceptions.keys(); it.hasNext();) {
                    String day = it.next();
                    LocalDate.parse(day);
                    require(validId(exceptions.get(day), ids, true));
                }
            }
            case "folders" -> {
                JSONArray folders = (JSONArray) value;
                for (int i = 0; i < folders.length(); i++) {
                    JSONObject folder = folders.getJSONObject(i);
                    only(folder, "name", "ids");
                    require(folder.get("name") instanceof String);
                    String name = folder.getString("name").trim();
                    require(!name.isEmpty() && name.length() <= 24);
                    checkIds(folder.getJSONArray("ids"), ids, false);
                }
            }
            default -> {
                require(field.matches("rack_[a-z0-9_-]{1,32}"));
                JSONObject raw = (JSONObject) value;
                require(same(raw, rack(raw)));
                for (String k : List.of("bar", "db", "step")) if (raw.has(k))
                    require(raw.get(k) instanceof Number && raw.getDouble(k) >= ("bar".equals(k) ? 0 : 0.1) && raw.getDouble(k) <= ("bar".equals(k) ? 500 : 100));
                if (raw.has("pin")) {
                    JSONArray pin = raw.getJSONArray("pin");
                    require(pin.length() <= 100);
                    for (int i = 0; i < pin.length(); i++) require(pin.get(i) instanceof Number && pin.getDouble(i) > 0 && pin.getDouble(i) <= 500);
                }
                if (raw.has("stock")) {
                    JSONArray stock = raw.getJSONArray("stock");
                    require(stock.length() <= 16);
                    for (int i = 0; i < stock.length(); i++) {
                        JSONArray pair = stock.getJSONArray(i);
                        require(pair.length() == 2 && pair.get(0) instanceof Number && pair.get(1) instanceof Number
                                && pair.getDouble(1) == pair.getInt(1));
                        require(pair.getDouble(0) >= 0.05 && pair.getDouble(0) <= 100 && pair.getInt(1) >= 0 && pair.getInt(1) <= 12);
                    }
                }
            }
        }
    }

    private static void checkIds(JSONArray list, Set<Long> ids, boolean rest) throws JSONException {
        for (int i = 0; i < list.length(); i++) require(validId(list.get(i), ids, rest));
    }
}
