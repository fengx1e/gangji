package com.strengthvela.training;

import org.json.JSONException;
import org.json.JSONObject;

final class Wire {
    static final int VERSION = 2;
    static final int MAX_BYTES = 1024;

    private Wire() {}

    static java.util.List<String> packets(String data, long id) {
        if (data.getBytes(java.nio.charset.StandardCharsets.UTF_8).length <= MAX_BYTES) return java.util.Collections.singletonList(data);
        java.util.List<String> chunks = new java.util.ArrayList<>();
        for (int start = 0; start < data.length();) {
            int end = Math.min(start + 220, data.length());
            if (end < data.length() && Character.isHighSurrogate(data.charAt(end - 1))) end--;
            chunks.add(data.substring(start, end));
            start = end;
        }
        java.util.List<String> result = new java.util.ArrayList<>();
        for (int index = 0; index < chunks.size(); index++) {
            result.add(object("v", VERSION, "type", "part", "id", id, "index", index,
                    "total", chunks.size(), "data", chunks.get(index)).toString());
        }
        return result;
    }

    static JSONObject object(Object... pairs) {
        JSONObject json = new JSONObject();
        for (int index = 0; index < pairs.length; index += 2) {
            put(json, (String) pairs[index], pairs[index + 1]);
        }
        return json;
    }

    static void put(JSONObject json, String key, Object value) {
        try {
            json.put(key, value);
        } catch (JSONException error) {
            throw new IllegalArgumentException("Illegal JSON value for " + key, error);
        }
    }

    static int integer(JSONObject frame, String key, int fallback) {
        Object value = frame.opt(key);
        if (value instanceof Number number) {
            double decimal = number.doubleValue();
            if (decimal >= Integer.MIN_VALUE && decimal <= Integer.MAX_VALUE && decimal == (int) decimal) {
                return (int) decimal;
            }
        }
        return fallback;
    }

    static long sequence(JSONObject frame) {
        Object value = frame.opt("seq");
        if (!(value instanceof Number number)) return -1;
        double numeric = number.doubleValue();
        long sequence = number.longValue();
        return numeric == sequence && sequence > 0 && sequence <= 9_007_199_254_740_991L ? sequence : -1;
    }
}
