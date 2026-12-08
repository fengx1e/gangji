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
        JSONObject latest = new JSONObject();
        for (String key : BodyRecords.keys()) Wire.put(latest, key, preferences.getFloat(key, 0));
        JSONArray history = measurements();
        return Wire.object("name", preferences.getString("name", ""), "latest", latest,
                "fields", fields(history), "defaultRest", preferences.getInt("defaultRest", 90),
                "theme", theme(), "measurements", history);
    }

    void saveProfile(JSONObject input) throws JSONException {
        String name = input.optString("name").trim();
        if (name.length() > 24) throw new IllegalArgumentException("昵称最多 24 个字");
        JSONObject values = new JSONObject();
        for (String key : BodyRecords.keys()) if (input.has(key)) values.put(key, input.getDouble(key));
        JSONArray history = BodyRecords.upsert(measurements(), LocalDate.now().toString(), values);
        SharedPreferences.Editor editor = preferences.edit().putString("name", name)
                .putString("measurements", history.toString());
        for (String key : BodyRecords.keys()) {
            if (values.has(key)) editor.putFloat(key, BodyRecords.value(key, values.getDouble(key)));
        }
        editor.apply();
    }

    void editMeasurement(String day, JSONObject values) throws JSONException {
        keepLatest(BodyRecords.edit(measurements(), day, values));
    }

    void deleteMeasurement(String day) throws JSONException {
        keepLatest(BodyRecords.remove(measurements(), day));
    }

    void saveFields(JSONArray requested) {
        preferences.edit().putString("bodyFields", BodyRecords.fields(requested).toString()).apply();
    }

    void saveRest(int seconds) {
        if (seconds < 0 || seconds > 900) throw new IllegalArgumentException("休息秒数超出范围");
        preferences.edit().putInt("defaultRest", seconds).apply();
    }

    String theme() {
        return AppTheme.of(preferences.getString("theme", AppTheme.DEFAULT_ID)).id;
    }

    void saveTheme(String id) {
        if (!AppTheme.isValid(id)) throw new IllegalArgumentException("不支持的主题");
        preferences.edit().putString("theme", id).apply();
    }

    /** The profile form is prefilled from the latest record, so editing history keeps them in step. */
    private void keepLatest(JSONArray history) throws JSONException {
        SharedPreferences.Editor editor = preferences.edit().putString("measurements", history.toString());
        JSONObject latest = BodyRecords.latest(history);
        if (latest != null) {
            for (String key : BodyRecords.keys()) editor.putFloat(key, (float) latest.optDouble(key, 0));
        }
        editor.apply();
    }

    private JSONArray fields(JSONArray history) {
        String stored = preferences.getString("bodyFields", null);
        try {
            return stored == null ? BodyRecords.recordedFields(history) : BodyRecords.fields(new JSONArray(stored));
        } catch (JSONException error) {
            return new JSONArray();
        }
    }

    private JSONArray measurements() {
        try { return new JSONArray(preferences.getString("measurements", "[]")); }
        catch (JSONException error) { return new JSONArray(); }
    }
}
