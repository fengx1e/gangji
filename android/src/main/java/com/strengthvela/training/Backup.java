package com.strengthvela.training;

import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/**
 * One JSON file with every finished workout, the plans and the personal records. Restoring only adds what
 * this phone does not have yet: workouts by session, plans that differ, body records by day.
 */
final class Backup {
    static final String FORMAT = "gangji-backup";
    static final int VERSION = 2;
    static final int MAX_BYTES = 64 << 20;

    private Backup() {}

    /** The app block of a backup: which build wrote it, on which Android. */
    @SuppressWarnings("deprecation")
    static JSONObject appInfo(Context context) {
        String version = "";
        long code = 0;
        try {
            var info = context.getPackageManager().getPackageInfo(context.getPackageName(), 0);
            version = info.versionName;
            code = Build.VERSION.SDK_INT >= Build.VERSION_CODES.P ? info.getLongVersionCode() : info.versionCode;
        } catch (PackageManager.NameNotFoundException ignored) {
            // our own package is always installed
        }
        return Wire.object("version", version, "code", code, "package", context.getPackageName(),
                "android", Build.VERSION.RELEASE, "sdk", Build.VERSION.SDK_INT);
    }

    record Restore(List<Workout> history, List<JSONObject> templates, JSONObject personal, int skipped) {}

    static JSONObject build(JSONObject app, JSONArray templates, List<Workout> history, JSONObject personal, long now) {
        JSONArray plans = new JSONArray(), records = new JSONArray();
        for (int i = 0; i < templates.length(); i++) {
            JSONObject plan = templates.optJSONObject(i);
            if (plan != null) plans.put(Wire.object("name", plan.optString("name"), "restSeconds", plan.optInt("restSeconds"),
                    "moves", plan.optJSONArray("moves")));
        }
        for (Workout record : history) records.put(record.json());
        return Wire.object("format", FORMAT, "version", VERSION, "exportedAt", now, "app", app,
                "templates", plans, "history", records, "personal", personal);
    }

    static Restore read(JSONObject file, Set<String> sessions, JSONArray localTemplates) {
        if (!FORMAT.equals(file.optString("format"))) throw new IllegalArgumentException("这不是来硬的的备份文件");
        int version = file.optInt("version", 0);
        if (version < 1) throw new IllegalArgumentException("备份文件无法识别");
        if (version > VERSION) throw new IllegalArgumentException("备份来自更新的来硬的，请先更新应用");
        int skipped = 0;
        List<Workout> history = new ArrayList<>();
        JSONArray records = file.optJSONArray("history");
        if (records != null) for (int i = 0; i < records.length(); i++) {
            Workout record = finished(records.optJSONObject(i));
            if (record == null) skipped++;
            else if (sessions.add(record.session)) history.add(record);
        }
        List<JSONObject> templates = new ArrayList<>();
        JSONArray plans = file.optJSONArray("templates");
        if (plans != null) for (int i = 0; i < plans.length(); i++) {
            JSONObject plan;
            try { plan = Templates.parse(plans.getJSONObject(i), false); }
            catch (JSONException | IllegalArgumentException invalid) { skipped++; continue; }
            Wire.put(plan, "id", 0L);
            if (!contains(localTemplates, templates, plan)) templates.add(plan);
        }
        JSONObject personal = file.optJSONObject("personal");
        return new Restore(history, templates, personal == null ? new JSONObject() : personal, skipped);
    }

    /** A finished workout with valid exercises and sets, or null. */
    static Workout finished(JSONObject data) {
        if (data == null) return null;
        try {
            Workout record = Workout.read(data);
            if (record.session.isEmpty() || record.session.length() > 64 || record.startedAt <= 0
                    || record.endedAt < record.startedAt || record.name.length() > 64) return null;
            if (!groups(record.moves) || !groups(record.kept) || !validMarks(record.marks)) return null;
            record.templateId = 0; // plan ids belong to the phone that made the backup
            record.selected = 0;
            record.clearRest();
            return record;
        } catch (JSONException | RuntimeException invalid) {
            return null;
        }
    }

    private static boolean validMarks(JSONObject marks) {
        if (marks == null) return true;
        java.util.Iterator<String> keys = marks.keys();
        while (keys.hasNext()) {
            String key = keys.next();
            JSONObject entry = marks.optJSONObject(key);
            if (entry == null) continue;
            if (entry.has("d")) {
                int dist = entry.optInt("d", -1);
                if (dist < 0 || dist > Workout.MAX_DISTANCE) return false;
            }
            if (entry.has("side") && !entry.optString("side").isEmpty() && !Workout.isSetSide(entry.optString("side"))) {
                return false;
            }
        }
        return true;
    }

    private static boolean groups(JSONArray groups) throws JSONException {
        if (groups.length() > Workout.MAX_MOVES * 4) return false;
        for (int i = 0; i < groups.length(); i++) {
            JSONObject group = groups.getJSONObject(i);
            Templates.validateMove(group);
            String log = Workout.logOf(group);
            int maxSecond = Workout.maxCol2(log);
            JSONArray sets = group.getJSONArray("sets");
            if (sets.length() > Workout.MAX_SETS) return false;
            for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.getJSONArray(j);
                int id = row.getInt(0), weight = row.getInt(1), reps = row.getInt(2), done = row.getInt(3);
                if (id <= 0 || weight < 0 || weight > Workout.MAX_WEIGHT || reps < 0 || reps > maxSecond || (done != 0 && done != 1)) return false;
            }
        }
        return true;
    }

    private static boolean contains(JSONArray local, List<JSONObject> added, JSONObject plan) {
        for (int i = 0; i < local.length(); i++) if (Templates.same(local.optJSONObject(i), plan)) return true;
        for (JSONObject other : added) if (Templates.same(other, plan)) return true;
        return false;
    }
}
