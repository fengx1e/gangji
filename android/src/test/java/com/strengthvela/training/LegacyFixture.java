package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;
import static com.strengthvela.training.Workout.*;

/** Three-move legacy data for compatibility tests. Never used to create user plans. */
final class LegacyFixture {
    static JSONObject defaultTemplate() {
        JSONArray groups = new JSONArray();
        int[] weights = {400, 100, 500};
        for (int i = 0; i < DEFAULT_KEYS.length; i++) {
            JSONArray rows = new JSONArray();
            for (int j = 0; j < 3; j++) rows.put(set(0, weights[i], 10, 0));
            groups.put(exercise(DEFAULT_KEYS[i], DEFAULT_NAMES[i], rows));
        }
        return Wire.object("id", 0, "name", "全身力量", "restSeconds", 90, "moves", groups);
    }
}
