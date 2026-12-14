package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;

/** Converts optional template fields at the boundary. Active and watch rows stay four integers. */
final class PlanSet {
    private PlanSet() {}

    static JSONArray encode(int id, int weight, int count, int done, String type, int distance, String side) {
        JSONArray row = Workout.set(id, weight, count, done);
        if (!type.isEmpty() || distance > 0 || !side.isEmpty()) row.put(type);
        if (distance > 0 || !side.isEmpty()) row.put(distance);
        if (!side.isEmpty()) row.put(side);
        return row;
    }

    static String side(JSONArray row, JSONObject move) {
        if (row.length() <= 6) return "";
        String side = row.optString(6);
        if (!Workout.isSetSide(side) || !"single".equals(Workout.sidesOf(move)))
            throw new IllegalArgumentException("左右分记设置无效");
        return side;
    }

    static JSONObject marks(JSONArray row, JSONObject move) {
        JSONObject mark = new JSONObject();
        if (Workout.isSetType(row.optString(4))) Wire.put(mark, "t", row.optString(4));
        int distance = row.optInt(5, 0);
        if (distance > 0 && distance <= Workout.MAX_DISTANCE) Wire.put(mark, "d", distance);
        String side = side(row, move);
        if (!side.isEmpty()) Wire.put(mark, "side", side);
        return mark;
    }
}
