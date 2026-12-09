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
    /** Phone-only details, never sent to the watch: set id -> {t: warmup|drop|failure, rpe}, and notes by exercise key. */
    JSONObject marks = new JSONObject(), notes = new JSONObject();
    static final String[] SET_TYPES = {"warmup", "drop", "failure"};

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
        marks = new JSONObject();
        notes = new JSONObject();
        JSONArray groups = template.optJSONArray("moves");
        if (groups != null) for (int i = 0; i < groups.length(); i++) {
            JSONObject group = groups.optJSONObject(i);
            JSONArray sets = group.optJSONArray("sets"), rows = new JSONArray();
            for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.optJSONArray(j);
                if (row.length() > 4 && isSetType(row.optString(4))) Wire.put(marks, String.valueOf(nextId), Wire.object("t", row.optString(4)));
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
            marks = new JSONObject();
            notes = new JSONObject();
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
    void clearRest() { restUntil = 0; restSet = 0; restToken = 0; restStarted = 0; }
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
        if (type.equals("select")) {
            // Watch 0.3.2+: jump to another exercise when its machine is free. Last tap wins.
            JSONArray row = find(id);
            if (row == null) return CLOSED;
            if (row.optInt(3) != 0) return CONFLICT;
            if (selected == id) return OK;
            selected = id;
        } else if (type.equals("rest")) {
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
                    // A drop set follows without rest, so the timer does not start before it.
                    if (selected != 0 && restSeconds != 0 && deadline > now && !"drop".equals(typeOf(selected))) {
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
            case "addWarmup" -> {
                // A warm-up goes after the warm-ups already there, ahead of every other set.
                if (rows == null || rows.length() >= MAX_SETS) return INVALID;
                int at = 0;
                while (at < rows.length() && "warmup".equals(typeOf(rows.optJSONArray(at).optInt(0)))) at++;
                // Half the first working set; with only warm-ups so far, repeat the last one.
                int weight = at < rows.length() ? warmupWeight(rows.optJSONArray(at).optInt(1)) : rows.optJSONArray(at - 1).optInt(1);
                int id = nextId++;
                JSONArray next = new JSONArray();
                for (int i = 0; i < rows.length(); i++) {
                    if (i == at) next.put(set(id, weight, 10, 0));
                    next.put(rows.optJSONArray(i));
                }
                if (at == rows.length()) next.put(set(id, weight, 10, 0));
                Wire.put(group, "sets", next);
                Wire.put(marks, String.valueOf(id), Wire.object("t", "warmup"));
            }
            case "removeSet" -> {
                if (rows == null || rows.length() <= 1) return INVALID;
                int row = command.optInt("row", -1);
                if (rows.optJSONArray(row) == null) return INVALID;
                if (rows.optJSONArray(row).optInt(0) == restSet) clearRest();
                rows.remove(row);
            }
            case "markSet", "moveNote" -> {
                String result = action.equals("markSet") ? mark(command) : note(command);
                if (!result.equals(OK)) return result;
            }
            default -> { return INVALID; }
        }
        JSONArray current = find(selected);
        if (current == null || current.optInt(3) != 0) selected = nextIncomplete(0);
        if (selected == 0) clearRest();
        rev++;
        return OK;
    }

    /** Phone-only: set type (or "" for a normal set) and RPE 0 (none) or 6..10 in half steps. */
    private String mark(JSONObject command) {
        int id = Wire.integer(command, "id", 0);
        if (find(id) == null) return INVALID;
        String type = command.optString("type");
        double rpe = command.optDouble("rpe", 0);
        if (!type.isEmpty() && !isSetType(type)) return INVALID;
        if (rpe != 0 && (rpe < 6 || rpe > 10 || rpe * 2 != Math.rint(rpe * 2))) return INVALID;
        JSONObject entry = new JSONObject();
        if (!type.isEmpty()) Wire.put(entry, "t", type);
        if (rpe != 0) Wire.put(entry, "rpe", rpe);
        if (entry.length() == 0) marks.remove(String.valueOf(id));
        else Wire.put(marks, String.valueOf(id), entry);
        return OK;
    }

    private String note(JSONObject command) {
        String key = command.optString("key"), text = command.optString("text").trim();
        if (key.isEmpty() || text.length() > 200) return INVALID;
        if (text.isEmpty()) notes.remove(key);
        else Wire.put(notes, key, text);
        return OK;
    }

    String typeOf(int id) {
        JSONObject entry = marks.optJSONObject(String.valueOf(id));
        return entry == null ? "" : entry.optString("t");
    }

    /**
     * Replaces the exercises of a finished workout (history editing). Row ids are kept so set marks
     * still apply; new rows get fresh ids. Marks and notes of rows or exercises that disappear are dropped.
     */
    void editFinished(JSONArray input, JSONObject newMarks, JSONObject newNotes) throws JSONException {
        if (active() || endedAt == 0) throw new IllegalArgumentException("只能修改已结束的训练");
        if (input.length() == 0 || input.length() > MAX_MOVES) throw new IllegalArgumentException("动作数量超出范围");
        java.util.Set<Integer> seen = new java.util.HashSet<>(), used = new java.util.HashSet<>();
        int next = Math.max(nextId, 1);
        for (int i = 0; i < kept.length(); i++) collectIds(kept.optJSONObject(i), seen);
        for (int i = 0; i < moves.length(); i++) next = Math.max(next, maxId(moves.optJSONObject(i)) + 1);
        for (int i = 0; i < kept.length(); i++) next = Math.max(next, maxId(kept.optJSONObject(i)) + 1);
        JSONArray groups = new JSONArray();
        java.util.Set<String> keys = new java.util.HashSet<>();
        for (int i = 0; i < input.length(); i++) {
            JSONObject group = input.getJSONObject(i);
            String key = group.getString("key"), label = group.getString("name").trim();
            if (key.isEmpty() || label.isEmpty() || label.length() > 64) throw new IllegalArgumentException("动作名称无效");
            JSONArray sets = group.getJSONArray("sets"), rows = new JSONArray();
            if (sets.length() < 1 || sets.length() > MAX_SETS) throw new IllegalArgumentException("组数超出范围");
            for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.getJSONArray(j);
                int id = row.optInt(0), weight = row.getInt(1), reps = row.getInt(2), done = row.optInt(3, 1);
                if (weight < 0 || weight > 5000 || reps < 0 || reps > 999 || (done != 0 && done != 1)) throw new IllegalArgumentException("重量或次数超出范围");
                if (id <= 0 || !seen.add(id)) id = next++;
                used.add(id);
                rows.put(set(id, weight, reps, done));
            }
            keys.add(key);
            groups.put(exercise(key, label, rows));
        }
        JSONObject cleanMarks = new JSONObject(), cleanNotes = new JSONObject();
        java.util.Iterator<String> ids = newMarks.keys();
        while (ids.hasNext()) {
            String id = ids.next();
            JSONObject entry = newMarks.optJSONObject(id);
            if (entry == null || !id.matches("[0-9]{1,9}") || !used.contains(Integer.parseInt(id))) continue;
            JSONObject clean = new JSONObject();
            if (isSetType(entry.optString("t"))) Wire.put(clean, "t", entry.optString("t"));
            double rpe = entry.optDouble("rpe", 0);
            if (rpe >= 6 && rpe <= 10 && rpe * 2 == Math.rint(rpe * 2)) Wire.put(clean, "rpe", rpe);
            if (clean.length() != 0) Wire.put(cleanMarks, id, clean);
        }
        java.util.Iterator<String> noteKeys = newNotes.keys();
        while (noteKeys.hasNext()) {
            String key = noteKeys.next(), text = newNotes.optString(key).trim();
            if (keys.contains(key) && !text.isEmpty() && text.length() <= 200) Wire.put(cleanNotes, key, text);
        }
        moves = groups;
        marks = cleanMarks;
        notes = cleanNotes;
        nextId = next;
    }

    private static void collectIds(JSONObject group, java.util.Set<Integer> ids) {
        JSONArray rows = group == null ? null : group.optJSONArray("sets");
        if (rows != null) for (int j = 0; j < rows.length(); j++) ids.add(rows.optJSONArray(j).optInt(0));
    }

    private static int maxId(JSONObject group) {
        java.util.Set<Integer> ids = new java.util.HashSet<>();
        collectIds(group, ids);
        int max = 0;
        for (int id : ids) max = Math.max(max, id);
        return max;
    }

    /** About half the working weight, rounded to 2.5 kg (weights are in tenths of a kilogram). */
    static int warmupWeight(int working) {
        return Math.round(working / 2f / 25f) * 25;
    }

    static boolean isSetType(String type) {
        for (String known : SET_TYPES) if (known.equals(type)) return true;
        return false;
    }

    /** Templates remember set types in a fifth column so the next session starts with the same warm-ups. */
    JSONObject template() {
        JSONArray groups = new JSONArray();
        for (int i = 0; i < moves.length(); i++) {
            JSONObject group = moves.optJSONObject(i);
            JSONArray rows = new JSONArray(), sets = group.optJSONArray("sets");
            for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.optJSONArray(j);
                JSONObject entry = marks.optJSONObject(String.valueOf(row.optInt(0)));
                JSONArray copy = set(row.optInt(0), row.optInt(1), row.optInt(2), row.optInt(3));
                if (entry != null && entry.has("t")) copy.put(entry.optString("t"));
                rows.put(copy);
            }
            groups.put(exercise(group.optString("key"), group.optString("name"), rows));
        }
        return Wire.object("id", templateId, "name", name, "restSeconds", restSeconds, "moves", groups);
    }
    JSONObject json() {
        JSONObject data = wire();
        Wire.put(data, "templateId", templateId);
        Wire.put(data, "nextId", nextId);
        Wire.put(data, "kept", kept);
        Wire.put(data, "marks", marks);
        Wire.put(data, "notes", notes);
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
        JSONObject marks = data.optJSONObject("marks"), notes = data.optJSONObject("notes");
        if (marks != null) state.marks = marks;
        if (notes != null) state.notes = notes;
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
