package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.util.UUID;

/** Versioned state. Row IDs never move between exercises within a session. */
final class Workout {
    static final String OK = "ok", CONFLICT = "conflict", CLOSED = "closed", INVALID = "invalid";
    static final int MAX_MOVES = 24, MAX_SETS = 30;
    static final String[] DEFAULT_KEYS = {"ex_0025", "ex_0294", "ex_0043"};
    static final String[] DEFAULT_NAMES = {"杠铃卧推", "哑铃二头弯举", "杠铃全蹲"};
    final String epoch;
    long rev, startedAt, endedAt, restUntil, restToken, restStarted;
    long templateId;
    int selected, restSet, restSeconds = 90, nextId = 1;
    String session = "", name = "空白训练";
    JSONArray moves = new JSONArray(), kept = new JSONArray();

    Workout() { this(UUID.randomUUID().toString()); }
    private Workout(String epoch) { this.epoch = epoch; }
    boolean active() { return !session.isEmpty() && endedAt == 0; }

    static JSONObject exercise(String key, String name, JSONArray sets) {
        return Wire.object("key", key, "name", name, "sets", sets);
    }
    static JSONArray set(int id, int weight, int reps, int done) {
        return new JSONArray().put(id).put(weight).put(reps).put(done);
    }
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
    void start(JSONObject template, long now) {
        if (active()) return;
        name = template.optString("name", "空白训练");
        templateId = template.optLong("id");
        restSeconds = template.optInt("restSeconds", 90);
        nextId = 1;
        moves = new JSONArray();
        kept = new JSONArray();
        JSONArray groups = template.optJSONArray("moves");
        if (groups != null) for (int i = 0; i < groups.length(); i++) {
            JSONObject group = groups.optJSONObject(i);
            JSONArray sets = group.optJSONArray("sets"), rows = new JSONArray();
            for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.optJSONArray(j);
                rows.put(set(nextId++, row.optInt(1), row.optInt(2), 0));
            }
            moves.put(exercise(group.optString("key"), group.optString("name"), rows));
        }
        session = UUID.randomUUID().toString();
        startedAt = now;
        endedAt = 0;
        selected = nextIncomplete(0);
        clearRest();
        rev++;
    }
    void end(long now, boolean keepDetails) {
        if (!active()) return;
        endedAt = now;
        clearRest();
        if (!keepDetails) {
            moves = new JSONArray();
            kept = new JSONArray();
            selected = 0;
        }
        rev++;
    }

    JSONArray find(int id) {
        if (id <= 0) return null;
        for (int i = 0; i < moves.length(); i++) {
            JSONArray rows = moves.optJSONObject(i).optJSONArray("sets");
            for (int j = 0; j < rows.length(); j++) {
                JSONArray row = rows.optJSONArray(j);
                if (row.optInt(0) == id) return row;
            }
        }
        return null;
    }
    int nextIncomplete(int after) {
        boolean passed = after == 0;
        int first = 0;
        for (int i = 0; i < moves.length(); i++) {
            JSONArray rows = moves.optJSONObject(i).optJSONArray("sets");
            for (int j = 0; j < rows.length(); j++) {
                JSONArray row = rows.optJSONArray(j);
                if (row.optInt(0) == after) { passed = true; continue; }
                if (row.optInt(3) != 0) continue;
                if (first == 0) first = row.optInt(0);
                if (passed) return row.optInt(0);
            }
        }
        return first;
    }
    private void clearRest() { restUntil = 0; restSet = 0; restToken = 0; restStarted = 0; }
    private static void setValue(JSONArray row, int index, int value) {
        try { row.put(index, value); }
        catch (JSONException error) { throw new IllegalArgumentException(error); }
    }

    String apply(JSONObject op, long now) {
        if (!active() || !epoch.equals(op.optString("epoch")) || !session.equals(op.optString("session"))) return CLOSED;
        String type = op.optString("op");
        int value = Wire.integer(op, "value", Integer.MIN_VALUE);
        if (type.equals("finish")) {
            if (value != 0 && value != 1) return INVALID;
            end(Math.min(now, Math.max(startedAt, op.optLong("at", now))), value == 1);
            return OK;
        }
        int expected = Wire.integer(op, "expected", Integer.MIN_VALUE);
        int id = Wire.integer(op, "i", 0);
        if (type.equals("rest")) {
            long at = Math.min(now, op.optLong("at", now));
            if (op.optLong("token") == 0 || op.optLong("token") != restToken || restUntil <= at) return CLOSED;
            if (value != -10 && value != 10 && value != 0) return INVALID;
            long deadline = value == 0 ? 0 : restUntil + value * 1000L;
            if (deadline <= now) clearRest();
            else restUntil = deadline;
        } else {
            int field = switch (type) { case "weight" -> 1; case "reps" -> 2; case "done" -> 3; default -> -1; };
            if (field < 0) return INVALID;
            JSONArray row = find(id);
            if (row == null) return CLOSED;
            int max = field == 1 ? 5000 : field == 2 ? 999 : 1;
            if (value < 0 || value > max) return INVALID;
            int previous = row.optInt(field);
            if (previous == value) return OK;
            if (previous != expected) return CONFLICT;
            setValue(row, field, value);
            if (field == 3 && value == 1) {
                long completed = Math.min(now, Math.max(startedAt, op.optLong("at", now)));
                if (restSet == 0 || completed >= restStarted) {
                    selected = nextIncomplete(id);
                    long deadline = completed + restSeconds * 1000L;
                    if (selected != 0 && restSeconds != 0 && deadline > now) {
                        restSet = id; restUntil = deadline; restStarted = completed;
                        restToken = op.optLong("completionToken", rev + 1);
                    } else clearRest();
                } else if (selected == id) selected = nextIncomplete(id);
            } else if (field == 3 && value == 0 && (id == restSet || selected == 0)) {
                selected = id;
                if (id == restSet) clearRest();
            }
        }
        rev++;
        return OK;
    }

    String structure(JSONObject command) {
        if (!active()) return CLOSED;
        String action = command.optString("action");
        int index = command.optInt("index", -1);
        JSONObject group = moves.optJSONObject(index);
        JSONArray rows = group == null ? null : group.optJSONArray("sets");
        switch (action) {
            case "setRest" -> {
                int seconds = Wire.integer(command, "seconds", -1);
                if (seconds < 0 || seconds > 900) return INVALID;
                restSeconds = seconds;
            }
            case "addMove", "replace" -> {
                if (action.equals("addMove") && moves.length() >= MAX_MOVES) return INVALID;
                if (action.equals("replace") && rows == null) return INVALID;
                JSONArray next = new JSONArray(), completed = new JSONArray();
                if (rows != null) for (int i = 0; i < rows.length(); i++) {
                    JSONArray row = rows.optJSONArray(i);
                    if (row.optInt(3) == 1) completed.put(row);
                }
                int defaultCount = Wire.integer(command, "sets", 4);
                if (defaultCount < 1 || defaultCount > MAX_SETS) defaultCount = 4;
                int count = rows == null ? defaultCount : rows.length() - completed.length();
                if (count == 0) count = rows.length();
                if (completed.length() != 0) kept.put(exercise(group.optString("key"), group.optString("name"), completed));
                for (int i = 0; i < count; i++) next.put(set(nextId++, command.optInt("weight"), command.optInt("reps"), 0));
                JSONObject move = exercise(command.optString("key"), command.optString("name"), next);
                try { if (rows == null) moves.put(move); else moves.put(index, move); }
                catch (JSONException error) { throw new IllegalArgumentException(error); }
            }
            case "removeMove" -> {
                if (rows == null) return INVALID;
                JSONArray completed = new JSONArray();
                for (int i = 0; i < rows.length(); i++) {
                    JSONArray row = rows.optJSONArray(i);
                    if (row.optInt(0) == restSet) clearRest();
                    if (row.optInt(3) == 1) completed.put(row);
                }
                if (completed.length() != 0) kept.put(exercise(group.optString("key"), group.optString("name"), completed));
                moves.remove(index);
            }
            case "select" -> {
                int id = Wire.integer(command, "id", 0);
                JSONArray row = find(id);
                if (row == null || row.optInt(3) != 0) return INVALID;
                selected = id;
            }
            case "addSet" -> {
                if (rows == null || rows.length() >= MAX_SETS) return INVALID;
                JSONArray last = rows.optJSONArray(rows.length()-1);
                rows.put(set(nextId++, last.optInt(1), last.optInt(2), 0));
            }
            case "removeSet" -> {
                if (rows == null || rows.length() <= 1) return INVALID;
                int row = command.optInt("row", -1);
                if (rows.optJSONArray(row) == null) return INVALID;
                if (rows.optJSONArray(row).optInt(0) == restSet) clearRest();
                rows.remove(row);
            }
            default -> { return INVALID; }
        }
        JSONArray current = find(selected);
        if (current == null || current.optInt(3) != 0) selected = nextIncomplete(0);
        if (selected == 0) clearRest();
        rev++;
        return OK;
    }

    JSONObject template() {
        return Wire.object("id", templateId, "name", name, "restSeconds", restSeconds, "moves", moves);
    }
    JSONObject json() {
        JSONObject data = wire();
        Wire.put(data, "templateId", templateId);
        Wire.put(data, "nextId", nextId);
        Wire.put(data, "kept", kept);
        return data;
    }
    JSONObject wire() {
        return Wire.object("epoch", epoch, "rev", rev, "session", session, "startedAt", startedAt,
                "endedAt", endedAt, "selected", selected, "restUntil", restUntil, "restSet", restSet,
                "restToken", restToken, "restStarted", restStarted, "restSeconds", restSeconds,
                "name", name, "moves", moves, "finishSupported", true);
    }
    static Workout read(JSONObject data) throws JSONException {
        Workout state = new Workout(data.getString("epoch"));
        state.rev = data.optLong("rev");
        state.session = data.optString("session");
        state.startedAt = data.optLong("startedAt");
        state.endedAt = data.optLong("endedAt");
        state.restSeconds = data.optInt("restSeconds", 90);
        state.templateId = data.optLong("templateId");
        state.restUntil = data.optLong("restUntil");
        state.restToken = data.optLong("restToken");
        state.restSet = data.optInt("restSet");
        state.restStarted = data.optLong("restStarted");
        state.name = data.optString("name", "全身力量");
        state.selected = data.optInt("selected");
        state.nextId = data.optInt("nextId", 1);
        if (data.has("moves")) {
            state.moves = data.getJSONArray("moves");
            if (data.has("kept")) state.kept = data.getJSONArray("kept");
        } else {
            JSONArray old = data.getJSONArray("sets");
            for (int i = 0; i < DEFAULT_KEYS.length; i++) {
                JSONArray rows = new JSONArray();
                for (int j = 0; j < 3; j++) {
                    JSONArray row = old.getJSONArray(i * 3 + j);
                    rows.put(set(state.nextId++, row.getInt(0), row.getInt(1), row.getInt(2)));
                }
                state.moves.put(exercise(DEFAULT_KEYS[i], DEFAULT_NAMES[i], rows));
            }
            state.selected = state.nextIncomplete(0);
            if (state.restUntil > 0 && state.restSet >= 0) {
                state.restSet++;
                state.restToken = state.rev + 1;
                state.restStarted = state.restUntil - 90_000;
            } else state.clearRest();
        }
        return state;
    }
}
