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
        if (!entry.getString("key").matches("[a-z][a-z0-9_-]{0,63}") || entry.getString("name").trim().isEmpty()
                || entry.getString("name").length() > 64 || !Workout.validOptionalMeta(entry)) throw new IllegalArgumentException("动作无效");
    }

    /** A clean copy of a plan: row ids reset, values in range, optional set type (col 5), distance (col 6), side (col 7) and move meta kept. */
    static JSONObject parse(JSONObject input, boolean canBeEmpty) throws JSONException {
        String name = input.getString("name").trim();
        int seconds = input.getInt("restSeconds");
        JSONArray groups = input.getJSONArray("moves"), result = new JSONArray();
        if (name.isEmpty() || name.length() > 30 || seconds < 0 || seconds > 900
                || groups.length() > Workout.MAX_MOVES || (!canBeEmpty && groups.length() == 0)) throw new IllegalArgumentException("计划无效");
        for (int i = 0; i < groups.length(); i++) {
            JSONObject entry = groups.getJSONObject(i);
            validateMove(entry);
            String log = Workout.logOf(entry);
            int maxSecond = Workout.maxCol2(log);
            JSONArray sets = entry.getJSONArray("sets"), rows = new JSONArray();
            if (sets.length() < 1 || sets.length() > Workout.MAX_SETS) throw new IllegalArgumentException("组数超出范围");
            for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.getJSONArray(j);
                int weight = row.getInt(1), reps = row.getInt(2);
                if (weight < 0 || weight > Workout.MAX_WEIGHT || reps < 0 || reps > maxSecond) throw new IllegalArgumentException("重量或次数超出范围");
                String type = row.length() > 4 && Workout.isSetType(row.optString(4)) ? row.optString(4) : "";
                int dist = row.length() > 5 ? row.optInt(5, 0) : 0;
                if (dist < 0 || dist > Workout.MAX_DISTANCE) throw new IllegalArgumentException("距离超出范围");
                rows.put(PlanSet.targets(PlanSet.encode(0, weight, reps, 0, type, dist, PlanSet.side(row, entry)),row.optJSONObject(7)));
            }
            JSONObject move = Workout.exercise(entry.getString("key"), entry.getString("name"), rows);
            Workout.copyMeta(entry, move);
            result.put(move);
        }
        JSONObject plan = Wire.object("id", input.optLong("id"), "name", name, "restSeconds", seconds, "moves", result);
        if (input.has("position")) Wire.put(plan, "position", Math.max(0, Math.min(MAX_POSITION, input.optInt("position"))));
        JSONObject cycle = cycle(input.optJSONObject("cycle"));
        if (cycle != null) Wire.put(plan, "cycle", cycle);
        return plan;
    }

    static final int MAX_WEEKS = 16;

    /**
     * A multi-week plan: from `since` (ms), week n uses weeks[n % length]: `load` percent of the planned working
     * weights (40–120), `sets` working sets added or removed (−5…5) and an optional target `rpe` (6–10 in halves).
     * Null when absent; invalid cycles are refused.
     */
    static JSONObject cycle(JSONObject raw) throws JSONException {
        if (raw == null) return null;
        long since = raw.optLong("since");
        JSONArray weeks = raw.optJSONArray("weeks"), clean = new JSONArray();
        if (since <= 0 || weeks == null || weeks.length() < 1 || weeks.length() > MAX_WEEKS) throw new IllegalArgumentException("周期无效");
        for (int i = 0; i < weeks.length(); i++) {
            JSONObject week = weeks.getJSONObject(i);
            String name = week.optString("name").trim();
            int load = week.optInt("load", -1), sets = week.optInt("sets", 0);
            double rpe = week.optDouble("rpe", 0);
            if (name.isEmpty() || name.length() > 12 || load < 40 || load > 120 || sets < -5 || sets > 5
                    || rpe != 0 && (rpe < 6 || rpe > 10 || rpe * 2 != Math.rint(rpe * 2)))
                throw new IllegalArgumentException("周期第 " + (i + 1) + " 周无效");
            JSONObject entry = Wire.object("name", name, "load", load, "sets", sets);
            // Optional target effort for the week's working sets, so a block can ramp RPE 7 → 9 and back off.
            if (rpe != 0) Wire.put(entry, "rpe", rpe);
            clean.put(entry);
        }
        return Wire.object("since", since, "weeks", clean);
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
                && String.valueOf(a.optJSONArray("moves")).equals(String.valueOf(b.optJSONArray("moves")))
                && String.valueOf(a.optJSONObject("cycle")).equals(String.valueOf(b.optJSONObject("cycle")));
    }
}
