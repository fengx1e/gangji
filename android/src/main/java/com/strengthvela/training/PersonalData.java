package com.strengthvela.training;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.time.LocalDate;

/** Private local preferences. An entry on the same calendar day replaces that day's measurements. */
final class PersonalData {
    private final SharedPreferences preferences;

    PersonalData(Context context) {
        preferences = context.getSharedPreferences("personal-data", Context.MODE_PRIVATE);
    }

    JSONObject snapshot() {
        return Wire.object("name", preferences.getString("name", ""),
                "height", preferences.getFloat("height", 0), "weight", preferences.getFloat("weight", 0),
                "bodyFat", preferences.getFloat("bodyFat", 0), "skeletalMuscle", preferences.getFloat("skeletalMuscle", 0),
                "defaultRest", preferences.getInt("defaultRest", 90), "measurements", measurements());
    }

    void saveProfile(JSONObject input) throws JSONException {
        String name = input.optString("name").trim();
        double cm = input.getDouble("height"), kg = input.getDouble("weight");
        double fat = input.getDouble("bodyFat"), muscleKg = input.getDouble("skeletalMuscle");
        if (name.length() > 24 || !valid(cm, 50, 260) || !valid(kg, 15, 500)
                || !valid(fat, 0.1, 100) || !valid(muscleKg, 0.1, 300)) {
            throw new IllegalArgumentException("个人信息超出范围");
        }
        float height = Math.round(cm * 10) / 10f, weight = Math.round(kg * 10) / 10f;
        float bodyFat = Math.round(fat * 10) / 10f, skeletalMuscle = Math.round(muscleKg * 10) / 10f;
        SharedPreferences.Editor editor = preferences.edit().putString("name", name)
                .putFloat("height", height).putFloat("weight", weight)
                .putFloat("bodyFat", bodyFat).putFloat("skeletalMuscle", skeletalMuscle);
        if (height > 0 || weight > 0 || bodyFat > 0 || skeletalMuscle > 0) {
            JSONArray history = measurements();
            String today = LocalDate.now().toString();
            JSONObject entry = Wire.object("day", today, "height", height, "weight", weight,
                    "bodyFat", bodyFat, "skeletalMuscle", skeletalMuscle);
            int replace = -1;
            for (int i = 0; i < history.length(); i++) {
                if (today.equals(history.getJSONObject(i).optString("day"))) { replace = i; break; }
            }
            if (replace >= 0) history.put(replace, entry);
            else history.put(entry);
            editor.putString("measurements", history.toString());
        }
        editor.apply();
    }

    void saveRest(int seconds) {
        if (seconds < 0 || seconds > 900) throw new IllegalArgumentException("休息秒数超出范围");
        preferences.edit().putInt("defaultRest", seconds).apply();
    }

    private static boolean valid(double value, double min, double max) {
        return value == 0 || Double.isFinite(value) && value >= min && value <= max;
    }

    private JSONArray measurements() {
        try { return new JSONArray(preferences.getString("measurements", "[]")); }
        catch (JSONException error) { return new JSONArray(); }
    }
}
