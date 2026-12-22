package com.laiyingde.training;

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
        JSONArray plans = StarterPlans.create();
        for (int i = 0; i < plans.length(); i++) saveTemplate(db, plans.optJSONObject(i));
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

    long saveCompleteTemplate(JSONObject template) { return saveTemplate(getWritableDatabase(), template, true); }

    private static long saveTemplate(SQLiteDatabase db, JSONObject template) {
        return saveTemplate(db, template, false);
    }

    private static long saveTemplate(SQLiteDatabase db, JSONObject template, boolean complete) {
        ContentValues row = new ContentValues();
        long id = template.optLong("id");
        if (!complete && id > 0 && !template.has("position")) {
            // Saving a plan from a finished workout or an older page keeps its place in the list.
            try (Cursor rows = db.rawQuery("SELECT value FROM templates WHERE id = ?", new String[]{String.valueOf(id)})) {
                if (rows.moveToFirst()) {
                    JSONObject old = new JSONObject(rows.getString(0));
                    if (old.has("position") || old.has("cycle")) template = new JSONObject(template.toString());
                    if (old.has("position")) Wire.put(template, "position", old.optInt("position"));
                    // A finished workout knows nothing of the plan's weeks; keep them.
                    if (old.has("cycle") && !template.has("cycle")) Wire.put(template, "cycle", old.optJSONObject("cycle"));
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
            if (receipt != null) putReceipt(db, client, receipt);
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

    private static void putReceipt(SQLiteDatabase db, String client, Receipt receipt) {
        ContentValues ack = new ContentValues();
        ack.put("client", client);
        ack.put("seq", receipt.seq);
        ack.put("result", receipt.result);
        db.replaceOrThrow("receipt", null, ack);
    }

    /** A late watch tap: the saved record, its copy in `current` when no newer workout replaced it, and the receipt. */
    void amend(Workout record, boolean current, String client, Receipt receipt) {
        SQLiteDatabase db = getWritableDatabase();
        db.beginTransaction();
        try {
            putHistory(record);
            if (current) {
                ContentValues row = new ContentValues();
                row.put("id", 1);
                row.put("value", record.json().toString());
                db.replaceOrThrow("current", null, row);
            }
            putReceipt(db, client, receipt);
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

    void journal(JSONArray changes) throws JSONException {
        SQLiteDatabase db = getWritableDatabase();
        db.beginTransaction();
        try {
            for (int i=0;i<changes.length();i++) {
                JSONObject change = changes.getJSONObject(i);
                String id = change.getString("session");
                Workout record = HistoryChanges.apply(historyEntry(id), change, System.currentTimeMillis());
                if (record == null) deleteHistory(id);
                else putHistory(record);
            }
            db.setTransactionSuccessful();
        } finally { db.endTransaction(); }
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
        return restore(new Backup.Restore(history, templates, new JSONObject(), 0));
    }

    /** Plans first, so each restored workout can point at the id its plan got on this phone. */
    int restore(Backup.Restore restore) {
        SQLiteDatabase db = getWritableDatabase();
        int added = 0;
        db.beginTransaction();
        try {
            List<Long> ids = new java.util.ArrayList<>();
            for (JSONObject template : restore.templates()) ids.add(saveTemplate(db, template));
            java.util.Map<String, Long> links = Backup.relink(restore, ids);
            for (Workout record : restore.history()) {
                Long plan = links.get(record.session);
                if (plan != null) record.templateId = plan;
                ContentValues row = new ContentValues();
                row.put("session", record.session);
                row.put("ended", record.endedAt);
                row.put("value", record.json().toString());
                if (db.insertWithOnConflict("history", null, row, SQLiteDatabase.CONFLICT_IGNORE) != -1) added++;
            }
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
