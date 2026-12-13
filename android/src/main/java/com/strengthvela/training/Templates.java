package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** Checks plans and exercises coming from the page or a backup file before they are stored. */
final class Templates {
    private Templates() {}

    static void validateMove(JSONObject entry) throws JSONException {
        if (!entry.getString("key").matches("[a-z][a-z0-9_-]{0,23}") || entry.getString("name").trim().isEmpty()
                || entry.getString("name").length() > 64) throw new IllegalArgumentException("动作无效");
    }

    /** A clean copy of a plan: row ids reset, weights and reps in range, optional set type kept. */
    static JSONObject parse(JSONObject input, boolean canBeEmpty) throws JSONException {
        String name = input.getString("name").trim();
        int seconds = input.getInt("restSeconds");
        JSONArray groups = input.getJSONArray("moves"), result = new JSONArray();
        if (name.isEmpty() || name.length() > 30 || seconds < 0 || seconds > 900
                || groups.length() > Workout.MAX_MOVES || (!canBeEmpty && groups.length() == 0)) throw new IllegalArgumentException("计划无效");
        for (int i = 0; i < groups.length(); i++) {
            JSONObject entry = groups.getJSONObject(i);
            validateMove(entry);
            JSONArray sets = entry.getJSONArray("sets"), rows = new JSONArray();
            if (sets.length() < 1 || sets.length() > Workout.MAX_SETS) throw new IllegalArgumentException("组数超出范围");
            for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.getJSONArray(j);
                int weight = row.getInt(1), reps = row.getInt(2);
                if (weight < 0 || weight > 5000 || reps < 0 || reps > 999) throw new IllegalArgumentException("重量或次数超出范围");
                JSONArray copy = Workout.set(0, weight, reps, 0);
                if (row.length() > 4 && Workout.isSetType(row.optString(4))) copy.put(row.optString(4));
                rows.put(copy);
            }
            result.put(Workout.exercise(entry.getString("key"), entry.getString("name"), rows));
        }
        JSONObject plan = Wire.object("id", input.optLong("id"), "name", name, "restSeconds", seconds, "moves", result);
        if (input.has("position")) Wire.put(plan, "position", Math.max(0, Math.min(MAX_POSITION, input.optInt("position"))));
        return plan;
    }

    static final int MAX_POSITION = 9999;

    /** Plans in the order the user chose; plans never placed come after, oldest first. */
    /** Renames the moves with this key in `plan`. Returns whether any changed. */
    static boolean rename(JSONObject plan, String key, String name) {
        JSONArray moves = plan.optJSONArray("moves");
        boolean changed = false;
        for (int i = 0; moves != null && i < moves.length(); i++) {
            JSONObject move = moves.optJSONObject(i);
            if (move == null || !key.equals(move.optString("key")) || name.equals(move.optString("name"))) continue;
            Wire.put(move, "name", name);
            changed = true;
        }
        return changed;
    }

    static List<JSONObject> sorted(JSONArray plans) {
        List<JSONObject> list = new ArrayList<>();
        for (int i = 0; i < plans.length(); i++) if (plans.optJSONObject(i) != null) list.add(plans.optJSONObject(i));
        list.sort(Comparator.comparingInt((JSONObject plan) -> plan.has("position") ? plan.optInt("position") : MAX_POSITION + 1)
                .thenComparingLong(plan -> plan.optLong("id")));
        return list;
    }

    /** The plans with new positions: the ids given first, in that order, then the rest as they were. */
    static List<JSONObject> reorder(JSONArray plans, List<Long> ids) {
        List<JSONObject> current = sorted(plans), result = new ArrayList<>();
        for (long id : ids) {
            for (JSONObject plan : current) if (plan.optLong("id") == id && !result.contains(plan)) result.add(plan);
        }
        for (JSONObject plan : current) if (!result.contains(plan)) result.add(plan);
        for (int i = 0; i < result.size(); i++) Wire.put(result.get(i), "position", i);
        return result;
    }

    /** Same name, rest and exercises: the id does not matter. */
    static boolean same(JSONObject a, JSONObject b) {
        return a.optString("name").equals(b.optString("name")) && a.optInt("restSeconds") == b.optInt("restSeconds")
                && String.valueOf(a.optJSONArray("moves")).equals(String.valueOf(b.optJSONArray("moves")));
    }
}
