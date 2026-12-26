package com.laiyingde.training;

import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * One JSON file with every finished workout, the plans and the personal records. Restoring only adds what
 * this phone does not have yet: workouts by session, plans that differ, body records by day.
 */
final class Backup {
    static final String FORMAT = "laiyingde-backup";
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
                "exerciseIds", 2, "planRevision", 2, "android", Build.VERSION.RELEASE, "sdk", Build.VERSION.SDK_INT);
    }

    /**
     * `plans` keeps each restored workout's plan id on the old phone, `refs` the old id of each new template and
     * `matched` old ids whose plan this phone already has, so the store can link history to the restored plans.
     */
    record Restore(List<Workout> history, List<JSONObject> templates, JSONObject personal, int skipped,
                   Map<String, Long> plans, List<Long> refs, Map<Long, Long> matched) {
        Restore(List<Workout> history, List<JSONObject> templates, JSONObject personal, int skipped) {
            this(history, templates, personal, skipped, Map.of(), List.of(), Map.of());
        }
    }

    static JSONObject build(JSONObject app, JSONArray templates, List<Workout> history, JSONObject personal, long now) {
        JSONArray plans = new JSONArray(), records = new JSONArray();
        for (int i = 0; i < templates.length(); i++) {
            JSONObject plan = templates.optJSONObject(i);
            if (plan == null) continue;
            JSONObject entry = Wire.object("name", plan.optString("name"), "restSeconds", plan.optInt("restSeconds"),
                    "moves", plan.optJSONArray("moves"));
            // The old phone's id, only to link restored history back to this plan; never stored as an id.
            if (plan.optLong("id") > 0) Wire.put(entry, "ref", plan.optLong("id"));
            if (plan.has("cycle")) Wire.put(entry, "cycle", plan.opt("cycle"));
            plans.put(entry);
        }
        for (Workout record : history) records.put(record.json());
        return Wire.object("format", FORMAT, "version", VERSION, "exportedAt", now, "app", app,
                "templates", plans, "history", records, "personal", personal);
    }

    // Check before adding session IDs. A failed import must be retryable after offline conversion.
    private static final java.util.regex.Pattern OWN_ID = java.util.regex.Pattern.compile(
            "lyd_[0-9]{4,}|lyd_c_[0-9a-f]{32}");

    private static void checkExerciseIds(JSONArray entries) {
        if (entries == null) return;
        for (int i = 0; i < entries.length(); i++) {
            JSONObject entry = entries.optJSONObject(i);
            if (entry == null) continue;
            for (String list : new String[]{"moves", "kept"}) {
                JSONArray moves = entry.optJSONArray(list);
                if (moves == null) continue;
                for (int n = 0; n < moves.length(); n++) {
                    JSONObject move = moves.optJSONObject(n);
                    if (move == null) continue;
                    for (String field : new String[]{"key", "alternate"}) {
                        String key = move.optString(field);
                        if (!key.isEmpty() && key.matches("[a-z][a-z0-9_-]{0,63}") && !OWN_ID.matcher(key).matches())
                            throw new IllegalArgumentException("备份含旧动作编号，请先转换备份副本后再导入");
                    }
                }
            }
        }
    }

    static Restore read(JSONObject file, Set<String> sessions, JSONArray localTemplates) {
        String format = file.optString("format");
        if (!FORMAT.equals(format) && !"gangji-backup".equals(format)) throw new IllegalArgumentException("这不是来硬的的备份文件");
        int version = file.optInt("version", 0);
        if (version < 1) throw new IllegalArgumentException("备份文件无法识别");
        if (version > VERSION) throw new IllegalArgumentException("备份来自更新的来硬的，请先更新应用");
        JSONObject personal = file.optJSONObject("personal");
        JSONArray custom = personal == null ? null : personal.optJSONArray("customExercises");
        if (custom != null) for (int i = 0; i < custom.length(); i++) {
            JSONObject entry = custom.optJSONObject(i);
            String key = entry == null ? "" : entry.optString("k");
            if (!key.isEmpty() && !key.matches("lyd_c_[0-9a-f]{32}"))
                throw new IllegalArgumentException("请先转换备份中的自定义动作编号，再导入");
        }
        checkExerciseIds(file.optJSONArray("history"));
        checkExerciseIds(file.optJSONArray("templates"));
        int skipped = 0;
        List<Workout> history = new ArrayList<>();
        Map<String, Long> links = new HashMap<>();
        JSONArray records = file.optJSONArray("history");
        if (records != null) for (int i = 0; i < records.length(); i++) {
            JSONObject data = records.optJSONObject(i);
            Workout record = finished(data);
            if (record == null) skipped++;
            else if (sessions.add(record.session)) {
                history.add(record);
                long old = data.optLong("templateId");
                if (old > 0) links.put(record.session, old);
            }
        }
        List<JSONObject> templates = new ArrayList<>();
        List<Long> refs = new ArrayList<>();
        Map<Long, Long> matched = new HashMap<>();
        JSONArray plans = file.optJSONArray("templates");
        if (plans != null) for (int i = 0; i < plans.length(); i++) {
            JSONObject plan, source = plans.optJSONObject(i);
            try { plan = Templates.parse(plans.getJSONObject(i), false); }
            catch (JSONException | IllegalArgumentException invalid) { skipped++; continue; }
            Wire.put(plan, "id", 0L);
            long ref = source == null ? 0 : source.optLong("ref");
            JSONObject local = find(localTemplates, plan);
            if (local != null) { if (ref > 0) matched.put(ref, local.optLong("id")); continue; }
            int earlier = indexOf(templates, plan);
            if (earlier >= 0) { if (ref > 0 && refs.get(earlier) == 0) refs.set(earlier, ref); continue; }
            templates.add(plan);
            refs.add(ref);
        }
        return new Restore(history, templates, personal == null ? new JSONObject() : personal, skipped, links, refs, matched);
    }

    /**
     * The plan id each restored workout should point to on this phone, given the ids the new templates got.
     * Workouts whose old plan is not in the backup keep no plan, as before.
     */
    static Map<String, Long> relink(Restore restore, List<Long> savedIds) {
        Map<Long, Long> ids = new HashMap<>(restore.matched());
        for (int i = 0; i < restore.refs().size() && i < savedIds.size(); i++) {
            long ref = restore.refs().get(i);
            if (ref > 0 && savedIds.get(i) > 0) ids.putIfAbsent(ref, savedIds.get(i));
        }
        Map<String, Long> result = new HashMap<>();
        for (Map.Entry<String, Long> link : restore.plans().entrySet()) {
            Long id = ids.get(link.getValue());
            if (id != null) result.put(link.getKey(), id);
        }
        return result;
    }

    /** A finished workout with valid exercises and sets, or null. */
    static Workout finished(JSONObject data) {
        if (data == null) return null;
        try {
            Workout record = Workout.read(data);
            if (record.session.isEmpty() || record.session.length() > 64 || record.startedAt <= 0
                    || record.endedAt < record.startedAt || record.name.length() > 64) return null;
            if (!groups(record.moves, record.marks) || !groups(record.kept, record.marks) || !validMarks(record.marks)) return null;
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
            if (entry.has("at") && !Workout.validCompletion(entry.opt("at"))) return false;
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

    private static boolean groups(JSONArray groups, JSONObject marks) throws JSONException {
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
                JSONObject mark = marks.optJSONObject(String.valueOf(id));
                if (done == 0 && mark != null && mark.has("at")) return false;
                if (id <= 0 || weight < 0 || weight > Workout.MAX_WEIGHT || reps < 0 || reps > maxSecond || (done != 0 && done != 1)) return false;
            }
        }
        return true;
    }

    private static JSONObject find(JSONArray local, JSONObject plan) {
        for (int i = 0; i < local.length(); i++) {
            JSONObject other = local.optJSONObject(i);
            if (other != null && Templates.same(other, plan)) return other;
        }
        return null;
    }

    private static int indexOf(List<JSONObject> added, JSONObject plan) {
        for (int i = 0; i < added.size(); i++) if (Templates.same(added.get(i), plan)) return i;
        return -1;
    }
}
