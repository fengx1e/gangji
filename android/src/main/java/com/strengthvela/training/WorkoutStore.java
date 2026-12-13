package com.strengthvela.training;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;

import org.json.JSONException;
import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

final class WorkoutStore extends SQLiteOpenHelper {
    WorkoutStore(Context context) { super(context, "workouts.db", null, 2); }

    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE current (id INTEGER PRIMARY KEY, value TEXT NOT NULL)");
        db.execSQL("CREATE TABLE receipt (client TEXT PRIMARY KEY, seq INTEGER NOT NULL, result TEXT NOT NULL)");
        db.execSQL("CREATE TABLE history (session TEXT PRIMARY KEY, ended INTEGER NOT NULL, value TEXT NOT NULL)");
        createTemplates(db);
    }

    @Override public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        if (oldVersion == 1) createTemplates(db);
    }

    private static void createTemplates(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE templates (id INTEGER PRIMARY KEY, value TEXT NOT NULL)");
        saveTemplate(db, preset("推日分化 · 胸肩三头", 90,
                new String[]{"ex_0025", "ex_0314", "ex_0227", "ex_0405", "ex_0201"},
                new String[]{"杠铃卧推", "哑铃上斜卧推", "绳索站立飞鸟", "哑铃坐姿肩推", "绳索下压"},
                new int[]{450, 160, 125, 140, 200},
                new int[]{10, 10, 12, 10, 12}, 4));
        saveTemplate(db, preset("拉日分化 · 背部二头", 90,
                new String[]{"ex_2330", "ex_0027", "ex_0861", "ex_0292", "ex_0294"},
                new String[]{"绳索背阔肌全幅度下拉", "杠铃俯身划船", "绳索坐姿划船", "哑铃单臂俯身划船", "哑铃二头弯举"},
                new int[]{400, 450, 350, 180, 100},
                new int[]{10, 10, 12, 10, 12}, 4));
        saveTemplate(db, preset("腿部强化 · 下肢核心", 120,
                new String[]{"ex_0043", "ex_0085", "ex_0739", "ex_0585", "ex_0175"},
                new String[]{"杠铃全蹲", "杠铃罗马尼亚硬拉", "雪橇45度腿举", "固定器械腿伸展", "绳索跪姿卷腹"},
                new int[]{600, 550, 1000, 350, 225},
                new int[]{8, 10, 12, 15, 15}, 4));
    }

    private static JSONObject preset(String name, int rest, String[] keys, String[] names,
                                     int[] weights, int[] reps, int setsCount) {
        JSONArray moves = new JSONArray();
        for (int i = 0; i < keys.length; i++) {
            JSONArray sets = new JSONArray();
            for (int j = 0; j < setsCount; j++) sets.put(Workout.set(0, weights[i], reps[i], 0));
            moves.put(Workout.exercise(keys[i], names[i], sets));
        }
        return Wire.object("name", name, "restSeconds", rest, "moves", moves);
    }

    /** Plans in the user's order (see Templates.sorted). */
    JSONArray templates() { return templates(getReadableDatabase()); }

    private static JSONArray templates(SQLiteDatabase db) {
        JSONArray result = new JSONArray();
        try (Cursor rows = db.rawQuery("SELECT id,value FROM templates ORDER BY id", null)) {
            while (rows.moveToNext()) {
                JSONObject entry = new JSONObject(rows.getString(1));
                Wire.put(entry, "id", rows.getLong(0));
                result.put(entry);
            }
        } catch (JSONException e) { throw new IllegalStateException(e); }
        return new JSONArray(Templates.sorted(result));
    }

    /** Puts the given plans first, in that order; the others follow as they were. */
    void orderTemplates(List<Long> ids) {
        SQLiteDatabase db = getWritableDatabase();
        db.beginTransaction();
        try {
            for (JSONObject plan : Templates.reorder(templates(db), ids)) saveTemplate(db, plan);
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
    }

    /** Gives every plan move with this exercise key the new name. Returns how many plans changed. */
    int renameInTemplates(String key, String name) {
        SQLiteDatabase db = getWritableDatabase();
        int changed = 0;
        db.beginTransaction();
        try {
            JSONArray plans = templates(db);
            for (int i = 0; i < plans.length(); i++) {
                JSONObject plan = plans.optJSONObject(i);
                if (plan != null && Templates.rename(plan, key, name)) {
                    saveTemplate(db, plan);
                    changed++;
                }
            }
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
        return changed;
    }

    /** Saves a plan (replacing the one with the same id) and returns its id. */
    long saveTemplate(JSONObject template) { return saveTemplate(getWritableDatabase(), template); }

    void deleteTemplate(long id) {
        if (id > 0) getWritableDatabase().delete("templates", "id = ?", new String[]{String.valueOf(id)});
    }

    private static long saveTemplate(SQLiteDatabase db, JSONObject template) {
        ContentValues row = new ContentValues();
        long id = template.optLong("id");
        if (id > 0 && !template.has("position")) {
            // Saving a plan from a finished workout or an older page keeps its place in the list.
            try (Cursor rows = db.rawQuery("SELECT value FROM templates WHERE id = ?", new String[]{String.valueOf(id)})) {
                if (rows.moveToFirst()) {
                    JSONObject old = new JSONObject(rows.getString(0));
                    if (old.has("position")) {
                        template = new JSONObject(template.toString());
                        Wire.put(template, "position", old.optInt("position"));
                    }
                }
            } catch (JSONException e) { throw new IllegalStateException(e); }
        }
        if (id > 0) row.put("id", id);
        row.put("value", template.toString());
        return db.replaceOrThrow("templates", null, row);
    }

    Workout load() {
        try (Cursor rows = getReadableDatabase().rawQuery("SELECT value FROM current WHERE id = 1", null)) {
            if (rows.moveToFirst()) return decode(rows.getString(0));
        }
        Workout initial = new Workout();
        save(initial, null, null, false);
        return initial;
    }

    record Receipt(long seq, String result) {}

    Receipt receipt(String client) {
        try (Cursor rows = getReadableDatabase().rawQuery(
                "SELECT seq, result FROM receipt WHERE client = ?", new String[]{client})) {
            return rows.moveToFirst() ? new Receipt(rows.getLong(0), rows.getString(1)) : new Receipt(0, "");
        }
    }

    void save(Workout state, String client, Receipt receipt, boolean archive) {
        save(state, client, receipt, archive, null);
    }

    void save(Workout state, String client, Receipt receipt, boolean archive, JSONObject template) {
        SQLiteDatabase db = getWritableDatabase();
        db.beginTransaction();
        try {
            String json = state.json().toString();
            ContentValues current = new ContentValues();
            current.put("id", 1);
            current.put("value", json);
            db.replaceOrThrow("current", null, current);
            if (receipt != null) {
                ContentValues ack = new ContentValues();
                ack.put("client", client);
                ack.put("seq", receipt.seq);
                ack.put("result", receipt.result);
                db.replaceOrThrow("receipt", null, ack);
            }
            if (archive) {
                ContentValues history = new ContentValues();
                history.put("session", state.session);
                history.put("ended", state.endedAt);
                history.put("value", json);
                db.replaceOrThrow("history", null, history);
            }
            if (template != null) saveTemplate(db, template);
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
    }

    List<Workout> history() {
        List<Workout> history = new ArrayList<>();
        try (Cursor rows = getReadableDatabase().rawQuery("SELECT value FROM history ORDER BY ended DESC", null)) {
            while (rows.moveToNext()) history.add(decode(rows.getString(0)));
        }
        return history;
    }

    boolean deleteHistory(String session) {
        return !session.isEmpty() &&
                getWritableDatabase().delete("history", "session = ?", new String[]{session}) > 0;
    }

    /** A finished workout by session, or null. */
    Workout historyEntry(String session) {
        try (Cursor rows = getReadableDatabase().rawQuery("SELECT value FROM history WHERE session = ?", new String[]{session})) {
            return rows.moveToFirst() ? decode(rows.getString(0)) : null;
        }
    }

    boolean replaceHistory(Workout record) {
        ContentValues row = new ContentValues();
        row.put("ended", record.endedAt);
        row.put("value", record.json().toString());
        return getWritableDatabase().update("history", row, "session = ?", new String[]{record.session}) > 0;
    }

    /** Adds a finished workout, or replaces the one with the same session. */
    void putHistory(Workout record) {
        ContentValues row = new ContentValues();
        row.put("session", record.session);
        row.put("ended", record.endedAt);
        row.put("value", record.json().toString());
        getWritableDatabase().replaceOrThrow("history", null, row);
    }

    java.util.Set<String> sessions() {
        java.util.Set<String> sessions = new java.util.HashSet<>();
        try (Cursor rows = getReadableDatabase().rawQuery("SELECT session FROM history", null)) {
            while (rows.moveToNext()) sessions.add(rows.getString(0));
        }
        return sessions;
    }

    /** Adds restored workouts and plans in one transaction; existing sessions are left alone. */
    int restore(List<Workout> history, List<JSONObject> templates) {
        SQLiteDatabase db = getWritableDatabase();
        int added = 0;
        db.beginTransaction();
        try {
            for (Workout record : history) {
                ContentValues row = new ContentValues();
                row.put("session", record.session);
                row.put("ended", record.endedAt);
                row.put("value", record.json().toString());
                if (db.insertWithOnConflict("history", null, row, SQLiteDatabase.CONFLICT_IGNORE) != -1) added++;
            }
            for (JSONObject template : templates) saveTemplate(db, template);
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
        return added;
    }

    static Workout copy(Workout source) { return decode(source.json().toString()); }

    private static Workout decode(String json) {
        try {
            return Workout.read(new JSONObject(json));
        } catch (JSONException error) {
            throw new IllegalStateException("Workout JSON cannot be read", error);
        }
    }
}
