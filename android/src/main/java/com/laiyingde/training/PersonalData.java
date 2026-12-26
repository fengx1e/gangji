package com.laiyingde.training;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.time.LocalDate;

/** Private local preferences. An entry on the same calendar day replaces that day's measurements. */
final class PersonalData {
    static final int MAX_EXERCISE_PREFS = 500;
    private final SharedPreferences preferences;

    PersonalData(Context context) {
        preferences = context.getSharedPreferences("personal-data", Context.MODE_PRIVATE);
    }

    JSONObject snapshot() {
        JSONObject latest = new JSONObject();
        for (String key : BodyRecords.keys()) Wire.put(latest, key, preferences.getFloat(key, 0));
        JSONArray history = measurements();
        JSONObject settings = tools();
        try {
            Wire.put(settings, "tutorial", new JSONObject(preferences.getString("tutorial", "{}")));
        } catch (JSONException ignored) { /* Invalid progress should not affect training. */ }
        return Wire.object("name", preferences.getString("name", ""), "latest", latest,
                "fields", fields(history), "defaultRest", preferences.getInt("defaultRest", 90),
                "banter", banter(), "theme", theme(), "measurements", history, "notes", notes(), "bodySex", preferences.getString("bodySex", "male"),
                "customExercises", customExercises(), "exercisePrefs", exercisePrefs(), "gyms", gyms(), "tools", settings);
    }

    String alert() { return preferences.getString("restCue","none"); }

    JSONObject tools() {
        try { return new JSONObject(preferences.getString("trainingTools","{}")); }
        catch (JSONException e) { return new JSONObject(); }
    }

    void preference(JSONObject c) throws JSONException {
        String key = c.getString("key");
        if (!key.matches("[a-zA-Z0-9_-]{1,80}")) throw new IllegalArgumentException("设置编号无效");
        // Completing onboarding must not mark trainingTools as populated before a backup import.
        if ("tutorial".equals(key)) {
            preferences.edit().putString(key, c.getJSONObject("value").toString()).apply();
            return;
        }
        JSONObject next = tools();
        next.put(key,c.get("value"));
        SharedPreferences.Editor editor = preferences.edit().putString("trainingTools",next.toString());
        if ("alert".equals(key)) editor.putString("restCue",c.optString("value","none"));
        editor.apply();
    }

    JSONObject gyms() {
        String raw = preferences.getString("gyms", null);
        if (raw == null) return GymProfiles.empty();
        try { return GymProfiles.checked(new JSONObject(raw)); }
        catch (JSONException | IllegalArgumentException e) { return GymProfiles.empty(); }
    }

    void setTrainingTool(String key, Object value) throws JSONException {
        if (!CloudTraining.shared(key)) throw new IllegalArgumentException("无效设置");
        JSONObject next = tools();
        if (value == null || value == JSONObject.NULL) next.remove(key);
        else next.put(key, value);
        preferences.edit().putString("trainingTools", next.toString()).apply();
    }

    void saveGyms(JSONObject input) throws JSONException {
        preferences.edit().putString("gyms", GymProfiles.checked(input).toString()).apply();
    }

    /** Local exports can carry venue names. Sharing training settings is separate and opt-in. */
    JSONObject deviceBackup() {
        JSONObject data = backup();
        Wire.put(data, "gyms", gyms());
        JSONObject settings=tools();
        // Schedule IDs refer to exported template refs, never restore them as local tool IDs.
        if (settings.optJSONObject("schedule") != null)
            Wire.put(data, "trainingSettings", Wire.object("revision", 1, "schedule", settings.optJSONObject("schedule")));
        for(String transientKey:new String[]{"interval","folders","schedule","alert","watchPlans"})settings.remove(transientKey);
        Wire.put(data,"tools",settings);
        return data;
    }

    /** Shared backup fields. */
    JSONObject backup() {
        JSONArray history = measurements();
        return Wire.object("name", preferences.getString("name", ""), "fields", fields(history),
                "defaultRest", preferences.getInt("defaultRest", 90), "measurements", history,
                "notes", notes(), "bodySex", preferences.getString("bodySex", "male"), "theme", theme(),
                "customExercises", customExercises(), "exercisePrefs", exercisePrefs());
    }

    /** Fills in from a backup without replacing anything set on this phone. Returns the body records added. */
    int restore(JSONObject incoming) throws JSONException {
        JSONArray history = measurements();
        JSONArray days = incoming.optJSONArray("measurements");
        int added = days == null ? 0 : BodyRecords.merge(history, days);
        SharedPreferences.Editor editor = preferences.edit();
        String name = incoming.optString("name").trim();
        if (preferences.getString("name", "").isEmpty() && !name.isEmpty() && name.length() <= 24) editor.putString("name", name);
        int rest = incoming.optInt("defaultRest", -1);
        if (!preferences.contains("defaultRest") && rest >= 0 && rest <= 900) editor.putInt("defaultRest", rest);
        String sex = incoming.optString("bodySex");
        if (!preferences.contains("bodySex") && isSex(sex)) editor.putString("bodySex", sex);
        String theme = incoming.optString("theme");
        if (!preferences.contains("theme") && (AppTheme.isValid(theme) || AppTheme.AUTO.equals(theme))) editor.putString("theme", theme);
        JSONArray fields = incoming.optJSONArray("fields");
        if (fields != null && fields.length() > 0) {
            JSONArray union = new JSONArray();
            JSONArray mine = fields(history);
            for (int i = 0; i < mine.length(); i++) union.put(mine.get(i));
            for (int i = 0; i < fields.length(); i++) union.put(fields.opt(i));
            editor.putString("bodyFields", BodyRecords.fields(union).toString());
        }
        JSONObject notes = notes(), more = incoming.optJSONObject("notes");
        if (more != null) {
            java.util.Iterator<String> keys = more.keys();
            while (keys.hasNext()) {
                String key = keys.next(), text = more.optString(key).trim();
                if (!notes.has(key) && validNoteKey(key) && !text.isEmpty() && text.length() <= 200) notes.put(key, text);
            }
            editor.putString("exerciseNotes", notes.toString());
        }
        JSONArray custom = incoming.optJSONArray("customExercises");
        if (custom != null) {
            JSONArray mine = customExercises();
            if (CustomExercises.merge(mine, custom) > 0) editor.putString("customExercises", mine.toString());
        }
        JSONObject incomingPrefs = incoming.optJSONObject("exercisePrefs");
        if (incomingPrefs != null) {
            JSONObject mine = exercisePrefs();
            if (mergeExercisePrefs(mine, incomingPrefs) > 0) editor.putString("exercisePrefs", mine.toString());
        }
        JSONObject prefs = incoming.optJSONObject("tools");
        if (prefs != null && !preferences.contains("trainingTools"))
            editor.putString("trainingTools", prefs.toString());
        JSONObject venues = incoming.optJSONObject("gyms");
        if (venues != null) {
            try { editor.putString("gyms", GymProfiles.merge(gyms(), venues).toString()); }
            catch (JSONException | IllegalArgumentException ignored) { /* Keep other records from an older export. */ }
        }
        editor.apply();
        if (added > 0) keepLatest(history);
        return added;
    }

    /** A note pinned to an exercise shows every time it is trained; empty text removes it. */
    void pinNote(String key, String text) throws JSONException {
        if (!validNoteKey(key)) throw new IllegalArgumentException("动作无效");
        String clean = text.trim();
        if (clean.length() > 200) throw new IllegalArgumentException("备注最多 200 个字");
        JSONObject notes = notes();
        if (clean.isEmpty()) notes.remove(key);
        else notes.put(key, clean);
        preferences.edit().putString("exerciseNotes", notes.toString()).apply();
    }

    /** Adds or renames one of the user's own exercises. */
    void saveCustomExercise(JSONObject input) throws JSONException {
        JSONArray list = CustomExercises.put(customExercises(), CustomExercises.entry(input));
        preferences.edit().putString("customExercises", list.toString()).apply();
    }

    /** Past workouts and plans keep the exercise under its saved name. */
    void deleteCustomExercise(String key) {
        preferences.edit().putString("customExercises", CustomExercises.remove(customExercises(), key).toString()).apply();
    }

    /** Adds several at once (a shared plan's exercises); existing keys stay as they are. */
    int addCustomExercises(JSONArray incoming) throws JSONException {
        JSONArray mine = customExercises();
        int added = CustomExercises.merge(mine, incoming);
        if (added > 0) preferences.edit().putString("customExercises", mine.toString()).apply();
        return added;
    }

    JSONArray customExercises() {
        try { return new JSONArray(preferences.getString("customExercises", "[]")); }
        catch (JSONException error) { return new JSONArray(); }
    }

    /** Which body the muscle map draws. */
    void saveBodySex(String sex) {
        if (!isSex(sex)) throw new IllegalArgumentException("人体图类型无效");
        preferences.edit().putString("bodySex", sex).apply();
    }

    /** The record for one day, or null. */
    JSONObject measurement(String day) throws JSONException {
        JSONArray history = measurements();
        int index = BodyRecords.find(history, day);
        return index < 0 ? null : new JSONObject(history.getJSONObject(index).toString());
    }

    /** Sets the given values on a day, creating the record if needed; 0 clears a value. */
    void upsertMeasurement(String day, JSONObject values) throws JSONException {
        keepLatest(BodyRecords.upsert(measurements(), day, values));
    }

    /** Puts a day's record back exactly as it was, or removes the day when {@code entry} is null. */
    void restoreMeasurement(String day, JSONObject entry) throws JSONException {
        JSONArray history = measurements();
        int index = BodyRecords.find(history, day);
        if (index >= 0) history = BodyRecords.remove(history, day);
        if (entry != null) {
            JSONObject clean = Wire.object("day", day);
            BodyRecords.apply(clean, entry);
            if (!BodyRecords.empty(clean)) history.put(clean);
        }
        keepLatest(history);
    }

    /** The note pinned to an exercise, or "". */
    String note(String key) { return notes().optString(key); }

    private static boolean isSex(String sex) { return "male".equals(sex) || "female".equals(sex); }

    static boolean validNoteKey(String key) { return key != null && key.matches("[a-z][a-z0-9_-]{0,63}"); }

    static JSONObject cleanExercisePref(JSONObject raw) {
        if (raw == null) return new JSONObject();
        JSONObject clean = new JSONObject();
        String load = raw.optString("load");
        if (Workout.isLoad(load)) Wire.put(clean, "load", load);
        if (raw.optBoolean("splitSides", false)) Wire.put(clean, "splitSides", true);
        return clean;
    }

    static int mergeExercisePrefs(JSONObject mine, JSONObject incoming) {
        if (mine == null || incoming == null) return 0;
        int added = 0;
        java.util.Iterator<String> keys = incoming.keys();
        while (keys.hasNext() && mine.length() < MAX_EXERCISE_PREFS) {
            String key = keys.next();
            if (mine.has(key) || !validNoteKey(key)) continue;
            JSONObject clean = cleanExercisePref(incoming.optJSONObject(key));
            if (clean.length() == 0) continue;
            Wire.put(mine, key, clean);
            added++;
        }
        return added;
    }

    void saveExercisePref(String key, JSONObject raw) {
        if (!validNoteKey(key)) throw new IllegalArgumentException("动作无效");
        JSONObject prefs = exercisePrefs();
        JSONObject clean = cleanExercisePref(raw);
        if (clean.length() == 0) {
            prefs.remove(key);
        } else {
            if (!prefs.has(key) && prefs.length() >= MAX_EXERCISE_PREFS)
                throw new IllegalArgumentException("动作设置数量已达上限");
            Wire.put(prefs, key, clean);
        }
        preferences.edit().putString("exercisePrefs", prefs.toString()).apply();
    }

    JSONObject exercisePrefs() {
        try { return new JSONObject(preferences.getString("exercisePrefs", "{}")); }
        catch (JSONException error) { return new JSONObject(); }
    }

    private JSONObject notes() {
        try { return new JSONObject(preferences.getString("exerciseNotes", "{}")); }
        catch (JSONException error) { return new JSONObject(); }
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

    boolean importWeight(String day,double kg) throws JSONException {
        JSONArray entries=measurements();
        int i=BodyRecords.find(entries,day);
        if(i>=0 && entries.getJSONObject(i).optDouble("weight",0)>0)return false;
        keepLatest(BodyRecords.upsert(entries,day,Wire.object("weight",kg)));
        return true;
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

    // Local UI preference only. Never add it to exports, cloud sync or notification content.
    boolean banter() { return preferences.getBoolean("banter", false); }

    void saveBanter(boolean enabled) {
        preferences.edit().putBoolean("banter", enabled).apply();
    }

    /** The saved choice: "auto" follows the system's light or dark mode. Retired theme ids read as "auto". */
    String theme() {
        return AppTheme.preference(preferences.getString("theme", AppTheme.AUTO));
    }

    void saveTheme(String id) {
        if (!AppTheme.isValid(id) && !AppTheme.AUTO.equals(id)) throw new IllegalArgumentException("不支持的主题");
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
