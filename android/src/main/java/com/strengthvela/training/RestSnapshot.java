package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;

record RestSnapshot(String session, long token, long deadline, String exercise,
                    int groupNumber, int weightTenths, int reps) {
    static RestSnapshot from(Workout workout, long now) {
        if (!workout.active() || workout.restToken == 0 || workout.restUntil <= now) return null;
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
                            exercise.optString("name"), j + 1, set.optInt(1), set.optInt(2));
                }
            }
        }
        return new RestSnapshot(workout.session, workout.restToken, workout.restUntil, "", 0, 0, 0);
    }

    String nextTitle() { return groupNumber == 0 ? "全部组已完成" : exercise; }

    String nextDetail() {
        if (groupNumber == 0) return "本次训练";
        String weight = weightTenths % 10 == 0 ? String.valueOf(weightTenths / 10)
                : (weightTenths / 10) + "." + (weightTenths % 10);
        return "第 " + groupNumber + " 组 · " + weight + " kg × " + reps + " 次";
    }

    boolean matchesAction(String session, long token, int value) {
        return this.session.equals(session) && this.token == token && (value == -10 || value == 10 || value == 0);
    }
}
