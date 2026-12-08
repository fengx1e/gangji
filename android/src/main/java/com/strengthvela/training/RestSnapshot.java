package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;

record RestSnapshot(String session, long token, long deadline, String exercise,
                    int groupNumber, int weightTenths, int reps, long started) {
    static RestSnapshot from(Workout workout, long now) {
        if (!workout.active() || workout.restToken == 0 || workout.restUntil <= now) return null;
        return next(workout);
    }

    /** The set to do next, whether or not a rest is running; null when no workout is active. */
    static RestSnapshot next(Workout workout) {
        if (!workout.active()) return null;
        JSONArray selected = workout.find(workout.selected);
        int nextId = selected != null && selected.optInt(3) == 0
                ? workout.selected : workout.nextIncomplete(0);
        for (int i = 0; nextId > 0 && i < workout.moves.length(); i++) {
            JSONObject exercise = workout.moves.optJSONObject(i);
            JSONArray sets = exercise.optJSONArray("sets");
            for (int j = 0; j < sets.length(); j++) {
                JSONArray set = sets.optJSONArray(j);
                if (set.optInt(0) == nextId) {
                    return new RestSnapshot(workout.session, workout.restToken, workout.restUntil,
                            exercise.optString("name"), j + 1, set.optInt(1), set.optInt(2), workout.restStarted);
                }
            }
        }
        return new RestSnapshot(workout.session, workout.restToken, workout.restUntil, "", 0, 0, 0,
                workout.restStarted);
    }

    String nextTitle() { return groupNumber == 0 ? "全部组已完成" : exercise; }

    String nextDetail() {
        if (groupNumber == 0) return "本次训练";
        String weight = weightTenths % 10 == 0 ? String.valueOf(weightTenths / 10)
                : (weightTenths / 10) + "." + (weightTenths % 10);
        return "第 " + groupNumber + " 组 · " + weight + " kg × " + reps + " 次";
    }

    /** Title of the expanded Live Update card. */
    String liveTitle() {
        return groupNumber == 0 || exercise.trim().isEmpty() ? "组间休息 · 全部组已完成" : "下一组 · " + exercise.trim();
    }

    /** Remaining time as the island shows it, rounded up like a countdown: "1:25", "0:05". */
    String remainingText(long now) {
        long seconds = Math.max(0, (deadline - now + 999) / 1000);
        long rest = seconds % 60;
        return seconds / 60 + (rest < 10 ? ":0" : ":") + rest;
    }

    /** Milliseconds until {@link #remainingText} changes, plus a small margin so the tick lands after it. */
    long nextSecondIn(long now) {
        long left = deadline - now;
        if (left <= 0) return 0;
        long boundary = left % 1000 == 0 ? 1000 : left % 1000;
        return boundary + 20;
    }

    /** Elapsed share of this rest in permille; ±10 s moves the deadline, so the total follows it. */
    int progressPermille(long now) {
        long total = deadline - started;
        if (started <= 0 || total <= 0) return 0;
        return (int) Math.max(0, Math.min(1000, (now - started) * 1000 / total));
    }

    boolean matchesAction(String session, long token, int value) {
        return this.session.equals(session) && this.token == token && (value == -10 || value == 10 || value == 0);
    }
}
