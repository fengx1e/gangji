package com.strengthvela.training;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.time.Instant;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Changes ChatGPT queued on the plugin server (docs/cloud-sync.md, "ChatGPT 写入"). Each one is applied here as it
 * arrives, kept with what it replaced so it can be undone, and reported back to the server.
 */
final class GptChanges {
    static final int MAX_LOG = 80;
    private static final String PREFS = "gpt-changes";
    private static final DateTimeFormatter DAY = DateTimeFormatter.ofPattern("M/d");

    /** What the applier needs from the phone's stores; tests use an in-memory one. */
    interface Target {
        default boolean sharing() { return false; }
        default Object setting(String field, String key) throws JSONException { throw new IllegalArgumentException(); }
        default void setting(String field, String key, Object value) throws JSONException { throw new IllegalArgumentException(); }
        Workout workout(String session);
        void putWorkout(Workout record);
        boolean deleteWorkout(String session);
        JSONObject body(String day) throws JSONException;
        void saveBody(String day, JSONObject values) throws JSONException;
        void restoreBody(String day, JSONObject entry) throws JSONException;
        JSONArray templates();
        long saveTemplate(JSONObject template);
        void deleteTemplate(long id);
        void orderTemplates(List<Long> ids);
        String note(String key);
        void pinNote(String key, String text) throws JSONException;
    }

    /** A change that went through: its summary and the operation that undoes it (null when nothing changed). */
    record Applied(String summary, JSONObject undo) {}

    private final SharedPreferences prefs;

    GptChanges(Context context) {
        prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    // ---- Applying (pure apart from the target) ----

    static Applied apply(Target target, JSONObject op, long now) throws JSONException {
        String type = op.optString("type");
        switch (type) {
            case "trainingSetting": return CloudTraining.apply(target, op);
            case "addWorkout": {
                Workout record = Backup.finished(op.optJSONObject("workout"));
                if (record == null || !record.session.startsWith("gpt-")) throw new IllegalArgumentException("训练数据无效");
                record.endedAt = Math.max(record.endedAt, record.startedAt);
                if (record.startedAt > now + 10 * 60_000L) throw new IllegalArgumentException("不能补录未来的训练");
                record.name = cleanName(record.name, 64);
                String summary = "补录训练 · " + label(record);
                if (target.workout(record.session) != null) return new Applied(summary, null);
                record.editFinished(new JSONArray(record.moves.toString()), record.marks, record.notes);
                target.putWorkout(record);
                return new Applied(summary, Wire.object("type", "deleteWorkout", "session", record.session));
            }
            case "editWorkout": {
                Workout record = existing(target, op.optString("session"));
                JSONObject undo = Wire.object("type", "restoreWorkout", "workout", record.json());
                String summary = "修改训练 · " + label(record);
                if (op.has("name")) record.name = cleanName(op.optString("name"), 64);
                if (op.has("startedAt") || op.has("endedAt")) {
                    long start = op.optLong("startedAt", record.startedAt), end = op.optLong("endedAt", record.endedAt);
                    if (start <= 0 || end < start || start > now + 10 * 60_000L) throw new IllegalArgumentException("训练时间无效");
                    record.startedAt = start;
                    record.endedAt = end;
                }
                if (op.has("moves")) {
                    JSONArray moves = op.getJSONArray("moves");
                    for (int i = 0; i < moves.length(); i++) Templates.validateMove(moves.getJSONObject(i));
                    JSONObject marks = op.optJSONObject("marks");
                    record.editFinished(moves, marks == null ? new JSONObject() : marks, record.notes);
                }
                target.putWorkout(record);
                return new Applied(summary, undo);
            }
            case "deleteWorkout": {
                Workout record = target.workout(op.optString("session"));
                if (record == null) {
                    if (op.optBoolean("undo")) return new Applied("撤销补录训练", null);
                    return new Applied("删除训练（手机上已没有这次训练）", null);
                }
                target.deleteWorkout(record.session);
                return new Applied("删除训练 · " + label(record), Wire.object("type", "restoreWorkout", "workout", record.json()));
            }
            case "restoreWorkout": {
                Workout record = Workout.read(op.getJSONObject("workout"));
                target.putWorkout(record);
                return new Applied("恢复训练 · " + label(record), null);
            }
            case "saveBody": {
                String day = day(op);
                JSONObject values = op.getJSONObject("values");
                JSONObject before = target.body(day);
                target.saveBody(day, values);
                return new Applied("身体记录 · " + day, restoreBody(day, before));
            }
            case "deleteBody": {
                String day = day(op);
                JSONObject before = target.body(day);
                if (before == null) return new Applied("删除身体记录 · " + day + "（手机上已没有）", null);
                target.restoreBody(day, null);
                return new Applied("删除身体记录 · " + day, restoreBody(day, before));
            }
            case "restoreBody": {
                String day = day(op);
                target.restoreBody(day, op.optJSONObject("entry"));
                return new Applied("恢复身体记录 · " + day, null);
            }
            case "saveTemplate": {
                String name = cleanName(op.optString("name"), 30);
                JSONObject before = template(target, name);
                // Without moves or with a new name the plan must exist: only its name, rest or order changes.
                String rename = op.isNull("newName") ? "" : cleanName(op.optString("newName"), 30);
                if (before == null && (op.isNull("moves") || !rename.isEmpty())) throw new IllegalArgumentException("找不到计划「" + name + "」");
                String title = rename.isEmpty() ? name : rename;
                if (!title.equals(name) && template(target, title) != null) throw new IllegalArgumentException("已有名为「" + title + "」的计划");
                int rest = op.isNull("restSeconds") ? (before == null ? 90 : before.optInt("restSeconds", 90)) : op.getInt("restSeconds");
                JSONArray moves = op.isNull("moves") ? before.getJSONArray("moves") : op.getJSONArray("moves");
                JSONObject draft = Wire.object("id", before == null ? 0L : before.optLong("id"), "name", title, "restSeconds", rest, "moves", moves);
                if (before != null && before.has("position")) Wire.put(draft, "position", before.optInt("position"));
                if (before != null) {
                    if (before.has("cycle")) Wire.put(draft, "cycle", before.getJSONObject("cycle"));
                    if (!op.isNull("moves")) inheritTargets(before.getJSONArray("moves"), moves);
                }
                if (op.has("cycle")) {
                    if (op.isNull("cycle")) draft.remove("cycle");
                    else Wire.put(draft, "cycle", op.getJSONObject("cycle"));
                }
                long id = target.saveTemplate(Templates.parse(draft, false));
                String summary = before == null ? "新建计划 · " + name
                        : title.equals(name) ? "修改计划 · " + name : "修改计划 · " + name + " → " + title;
                return new Applied(summary, before == null
                        ? Wire.object("type", "deleteTemplateId", "id", id) : Wire.object("type", "restoreTemplate", "template", before));
            }
            case "orderTemplates": {
                JSONArray names = op.getJSONArray("names");
                JSONArray plans = target.templates();
                List<Long> ids = new ArrayList<>();
                for (int i = 0; i < names.length(); i++) {
                    JSONObject plan = template(target, names.optString(i));
                    if (plan != null && !ids.contains(plan.optLong("id"))) ids.add(plan.optLong("id"));
                }
                if (ids.isEmpty()) throw new IllegalArgumentException("这些计划都已不在手机上");
                JSONArray previous = new JSONArray();
                for (JSONObject plan : Templates.sorted(plans)) previous.put(plan.optString("name"));
                target.orderTemplates(ids);
                return new Applied("调整计划顺序", Wire.object("type", "orderTemplates", "names", previous));
            }
            case "deleteTemplate": {
                String name = cleanName(op.optString("name"), 30);
                JSONObject before = template(target, name);
                if (before == null) return new Applied("删除计划 · " + name + "（手机上已没有）", null);
                target.deleteTemplate(before.optLong("id"));
                return new Applied("删除计划 · " + name, Wire.object("type", "restoreTemplate", "template", before));
            }
            case "restoreTemplate": {
                JSONObject plan = Templates.parse(op.getJSONObject("template"), false);
                target.saveTemplate(plan);
                return new Applied("恢复计划 · " + plan.optString("name"), null);
            }
            case "deleteTemplateId": {
                target.deleteTemplate(op.optLong("id"));
                return new Applied("撤销新建计划", null);
            }
            case "pinNote": {
                String key = op.optString("key"), name = op.optString("name", key), text = op.optString("text").trim();
                String before = target.note(key);
                target.pinNote(key, text);
                return new Applied((text.isEmpty() ? "清除置顶备注 · " : "置顶备注 · ") + name,
                        Wire.object("type", "pinNote", "key", key, "name", name, "text", before));
            }
            default:
                throw new IllegalArgumentException("来硬的版本过旧，不认识这种改动，请更新");
        }
    }

    private static Workout existing(Target target, String session) {
        Workout record = target.workout(session);
        if (record == null) throw new IllegalArgumentException("找不到这次训练，可能已在手机上删除");
        return record;
    }

    private static JSONObject template(Target target, String name) {
        JSONArray plans = target.templates();
        for (int i = 0; i < plans.length(); i++) {
            JSONObject plan = plans.optJSONObject(i);
            if (plan != null && name.equals(plan.optString("name"))) return plan;
        }
        return null;
    }

    private static JSONObject restoreBody(String day, JSONObject before) {
        return Wire.object("type", "restoreBody", "day", day, "entry", before == null ? JSONObject.NULL : before);
    }

    private static String day(JSONObject op) {
        String day = op.optString("day");
        if (!day.matches("[0-9]{4}-[0-9]{2}-[0-9]{2}")) throw new IllegalArgumentException("日期无效");
        return day;
    }

    private static String cleanName(String name, int max) {
        String clean = name == null ? "" : name.trim();
        if (clean.isEmpty() || clean.length() > max) throw new IllegalArgumentException("名称无效");
        return clean;
    }

    private static String label(Workout record) {
        return DAY.format(Instant.ofEpochMilli(record.startedAt).atZone(ZoneId.systemDefault())) + "「" + record.name + "」";
    }

    // Match repeated moves by occurrence, even if other exercises were reordered.
    private static void inheritTargets(JSONArray previous, JSONArray moves) throws JSONException {
        boolean[] used = new boolean[previous.length()];
        for (int i = 0; i < moves.length(); i++) {
            JSONObject move = moves.getJSONObject(i);
            for (int k = 0; k < previous.length(); k++) {
                JSONObject old = previous.getJSONObject(k);
                if (used[k] || !old.getString("key").equals(move.getString("key"))) continue;
                used[k] = true;
                for (String field : List.of("rule", "rest", "alternate", "circuit", "log", "sides", "load"))
                    if (!move.has(field) && old.has(field)) Wire.put(move, field, old.get(field));
                JSONArray rows = move.getJSONArray("sets"), prior = old.getJSONArray("sets");
                for (int r = 0; r < Math.min(rows.length(), prior.length()); r++) {
                    JSONArray row = rows.getJSONArray(r);
                    if (row.length() <= 7) PlanSet.targets(row, prior.getJSONArray(r).optJSONObject(7));
                }
                break;
            }
        }
    }

    // ---- Log, undo and reports ----

    private JSONArray read(String name) {
        try { return new JSONArray(prefs.getString(name, "[]")); }
        catch (JSONException broken) { return new JSONArray(); }
    }

    /** Applies the pulled changes in order and returns how many changed something. Call on the main thread. */
    int applyAll(Target target, JSONArray changes, long now) {
        JSONArray log = read("log"), reports = read("reports");
        int changed = 0;
        for (int i = 0; changes != null && i < changes.length(); i++) {
            JSONObject op = changes.optJSONObject(i);
            String id = op == null ? "" : op.optString("id");
            if (id.isEmpty() || id.length() > 64) continue;
            JSONObject known = find(log, id);
            if (known == null && find(reports, id) != null) continue; // Already handled and evicted from the local log.
            if (known != null) { // applied before, but the report did not reach the server
                reports.put(report(id, known.optString("status"), known.optString("message", null)));
                continue;
            }
            JSONObject entry = Wire.object("id", id, "at", now, "createdAt", op.optLong("createdAt", now));
            try {
                boolean undoing = "undoChange".equals(op.optString("type"));
                Applied applied = undoing ? remoteUndo(target, op.getString("targetId"), log, reports, now)
                        : apply(target, op, now);
                if (undoing) changed++;
                Wire.put(entry, "summary", applied.summary());
                Wire.put(entry, "status", "applied");
                if (applied.undo() != null) {
                    Wire.put(entry, "undo", applied.undo());
                    Wire.put(entry, "after", fingerprint(target, applied.undo()));
                    changed++;
                }
                reports.put(report(id, "applied", null));
            } catch (JSONException | RuntimeException failed) {
                String message = failed instanceof IllegalArgumentException && failed.getMessage() != null
                        && failed.getMessage().length() <= 100 ? failed.getMessage() : "数据无效";
                Wire.put(entry, "summary", describe(op));
                Wire.put(entry, "status", "failed");
                Wire.put(entry, "message", message);
                reports.put(report(id, "failed", message));
            }
            log = prepend(log, entry);
        }
        prefs.edit().putString("log", log.toString()).putString("reports", compactReports(reports, Integer.MAX_VALUE).toString()).apply();
        return changed;
    }

    // A remote undo must not overwrite edits made on the phone after the original change.
    static String fingerprint(Target target, JSONObject undo) {
        try {
            Object value = switch (undo.getString("type")) {
                case "restoreWorkout", "deleteWorkout" -> {
                    String session = undo.has("session") ? undo.getString("session")
                            : undo.getJSONObject("workout").getString("session");
                    Workout record = target.workout(session);
                    yield record == null ? null : record.json();
                }
                case "trainingSetting" -> target.setting(undo.getString("field"), undo.optString("key"));
                case "restoreBody" -> target.body(undo.getString("day"));
                case "pinNote" -> target.note(undo.getString("key"));
                case "restoreTemplate", "deleteTemplateId", "orderTemplates" -> target.templates();
                default -> throw new IllegalArgumentException();
            };
            byte[] bytes = String.valueOf(value).getBytes(java.nio.charset.StandardCharsets.UTF_8);
            return java.util.Arrays.toString(java.security.MessageDigest.getInstance("SHA-256").digest(bytes));
        } catch (Exception unavailable) {
            return ""; // A failed comparison only disables remote undo. Local undo remains available.
        }
    }

    static Applied remoteUndo(Target target, String id, JSONArray log, JSONArray reports, long now) throws JSONException {
        JSONObject entry = find(log, id);
        JSONObject undo = entry == null ? null : entry.optJSONObject("undo");
        if (undo == null || !"applied".equals(entry.optString("status")) || entry.optString("after").isEmpty()
                || !entry.optString("after").equals(fingerprint(target, undo)))
            throw new IllegalArgumentException("本地数据已变化或撤销记录已过期，请在手机核对");
        apply(target, undo, now);
        entry.remove("undo");
        entry.remove("after");
        Wire.put(entry, "status", "undone");
        Wire.put(entry, "undoneAt", now);
        reports.put(report(id, "undone", null));
        return new Applied("撤销 · " + entry.optString("summary"), null);
    }

    /** Undoes one applied change. Returns its summary, or throws when it cannot be undone. */
    String undo(Target target, String id, long now) throws JSONException {
        JSONArray log = read("log"), reports = read("reports");
        JSONObject entry = find(log, id);
        if (entry == null || !"applied".equals(entry.optString("status")) || entry.optJSONObject("undo") == null) {
            throw new IllegalArgumentException("这条改动不能撤销");
        }
        apply(target, entry.getJSONObject("undo"), now);
        entry.remove("undo");
        Wire.put(entry, "status", "undone");
        Wire.put(entry, "undoneAt", now);
        reports.put(report(id, "undone", null));
        prefs.edit().putString("log", log.toString()).putString("reports", compactReports(reports, Integer.MAX_VALUE).toString()).apply();
        return entry.optString("summary");
    }

    // A failed POST causes the phone to pull the same changes again. Compact both old
    // backlogs and new retries, without dropping an undo that supersedes an earlier status.
    static JSONArray compactReports(JSONArray reports, int limit) {
        Map<String, JSONObject> latest = new LinkedHashMap<>();
        for (int i = 0; i < reports.length(); i++) {
            JSONObject item = reports.optJSONObject(i);
            if (item != null && !item.optString("id").isEmpty()) latest.put(item.optString("id"), item);
        }
        JSONArray result = new JSONArray();
        for (JSONObject item : latest.values()) {
            if (result.length() >= limit) break;
            result.put(item);
        }
        return result;
    }

    JSONArray reports() { return compactReports(read("reports"), 60); }

    /** Drops the reports the server accepted; any added meanwhile stay. */
    void reported(JSONArray sent) {
        JSONArray kept = unreported(read("reports"), sent);
        prefs.edit().putString("reports", kept.toString()).apply();
    }

    static JSONArray unreported(JSONArray stored, JSONArray sent) {
        JSONArray reports = compactReports(stored, Integer.MAX_VALUE), kept = new JSONArray();
        java.util.Set<String> done = new java.util.HashSet<>();
        for (int i = 0; i < sent.length(); i++) done.add(sent.optJSONObject(i).optString("id") + "/" + sent.optJSONObject(i).optString("status"));
        for (int i = 0; i < reports.length(); i++) {
            JSONObject item = reports.optJSONObject(i);
            if (item != null && !done.contains(item.optString("id") + "/" + item.optString("status"))) kept.put(item);
        }
        return kept;
    }

    /** What the page shows: newest first, without the stored undo data. */
    JSONArray snapshot() {
        JSONArray log = read("log"), out = new JSONArray();
        for (int i = 0; i < log.length(); i++) {
            JSONObject entry = log.optJSONObject(i);
            if (entry == null) continue;
            out.put(Wire.object("id", entry.optString("id"), "at", entry.optLong("at"), "summary", entry.optString("summary"),
                    "status", entry.optString("status"), "message", entry.optString("message"),
                    "canUndo", "applied".equals(entry.optString("status")) && entry.optJSONObject("undo") != null));
        }
        return out;
    }

    void clear() { prefs.edit().clear().apply(); }

    private static JSONObject report(String id, String status, String message) {
        JSONObject item = Wire.object("id", id, "status", status);
        if (message != null && !message.isEmpty()) Wire.put(item, "message", message);
        return item;
    }

    private static JSONObject find(JSONArray log, String id) {
        for (int i = 0; i < log.length(); i++) {
            JSONObject entry = log.optJSONObject(i);
            if (entry != null && id.equals(entry.optString("id"))) return entry;
        }
        return null;
    }

    private static JSONArray prepend(JSONArray log, JSONObject entry) {
        JSONArray next = new JSONArray().put(entry);
        for (int i = 0; i < log.length() && next.length() < MAX_LOG; i++) next.put(log.opt(i));
        return next;
    }

    /** A summary for a change that could not be applied. */
    static String describe(JSONObject op) {
        return switch (op.optString("type")) {
            case "trainingSetting" -> "训练设置";
            case "undoChange" -> "撤销改动";
            case "addWorkout" -> "补录训练";
            case "editWorkout" -> "修改训练";
            case "deleteWorkout" -> "删除训练";
            case "saveBody" -> "身体记录 · " + op.optString("day");
            case "deleteBody" -> "删除身体记录 · " + op.optString("day");
            case "saveTemplate" -> "保存计划 · " + op.optString("name");
            case "deleteTemplate" -> "删除计划 · " + op.optString("name");
            case "orderTemplates" -> "调整计划顺序";
            case "pinNote" -> "置顶备注 · " + op.optString("name");
            default -> "未知改动";
        };
    }

    // ---- The phone's stores ----

    static Target local(WorkoutStore store, PersonalData personal, Context context) {
        return new Target() {
            @Override public boolean sharing() { return new CloudSync(context).shareTraining(); }
            @Override public Object setting(String field, String key) throws JSONException {
                return CloudTraining.read(personal, field, key);
            }
            @Override public void setting(String field, String key, Object value) throws JSONException {
                CloudTraining.write(personal, field, key, value);
                if ("reminder".equals(field)) Reminders.schedule(context);
                if ("schedule".equals(field)) TrainingWidget.update(context, store, store.load());
            }
            @Override public Workout workout(String session) { return session.isEmpty() ? null : store.historyEntry(session); }
            @Override public void putWorkout(Workout record) { store.putHistory(record); }
            @Override public boolean deleteWorkout(String session) { return store.deleteHistory(session); }
            @Override public JSONObject body(String day) throws JSONException { return personal.measurement(day); }
            @Override public void saveBody(String day, JSONObject values) throws JSONException { personal.upsertMeasurement(day, values); }
            @Override public void restoreBody(String day, JSONObject entry) throws JSONException { personal.restoreMeasurement(day, entry); }
            @Override public JSONArray templates() { return store.templates(); }
            @Override public long saveTemplate(JSONObject template) { return store.saveCompleteTemplate(template); }
            @Override public void deleteTemplate(long id) { store.deleteTemplate(id); }
            @Override public void orderTemplates(List<Long> ids) { store.orderTemplates(ids); }
            @Override public String note(String key) { return personal.note(key); }
            @Override public void pinNote(String key, String text) throws JSONException { personal.pinNote(key, text); }
        };
    }
}
