package com.laiyingde.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.util.UUID;

/** Versioned state. Row IDs never move between exercises within a session. */
final class Workout {
    static final String OK = "ok", CONFLICT = "conflict", CLOSED = "closed", INVALID = "invalid";
    static final int MAX_MOVES = 24, MAX_SETS = 30;
    static final int MAX_WEIGHT = 5000, MAX_REPS = 999, MAX_SECONDS = 86400, MAX_DISTANCE = 500_000;
    // Only for decoding old nine-row snapshots. Current plans come from StarterPlans.
    static final String[] DEFAULT_KEYS = {"lyd_0060", "lyd_0300", "lyd_0569"};
    static final String[] DEFAULT_NAMES = {"杠铃卧推", "哑铃弯举", "杠铃深蹲"};
    static final java.util.Set<String> LOG_TYPES = java.util.Set.of(
            "weight_reps", "bw_reps", "assisted_reps", "reps",
            "time", "weight_time", "distance_time", "weight_distance");
    static final java.util.Set<String> SIDES_TYPES = java.util.Set.of("both", "single", "alternating");
    static final java.util.Set<String> LOAD_TYPES = java.util.Set.of(
            "total", "per_hand", "one", "added", "assist", "none");
    static final java.util.Set<String> SET_SIDES = java.util.Set.of("L", "R");
    final String epoch;
    long rev, startedAt, endedAt, restUntil, restToken, restStarted;
    long templateId;
    long pausedAt, pausedMs;
    int selected, restSet, restSeconds = 90, nextId = 1;
    String session = "", name = "空白训练";
    JSONArray moves = new JSONArray(), kept = new JSONArray();
    /** Phone-only details: set id -> {t, rpe, d, side}, and notes by exercise key. wire() derives what the watch needs. */
    JSONObject marks = new JSONObject(), notes = new JSONObject();
    static final String[] SET_TYPES = {"warmup", "drop", "failure"};

    static boolean isLogType(String value) { return value != null && LOG_TYPES.contains(value); }
    static boolean isSides(String value) { return value != null && SIDES_TYPES.contains(value); }
    static boolean isLoad(String value) { return value != null && LOAD_TYPES.contains(value); }
    static boolean isSetSide(String value) { return value != null && SET_SIDES.contains(value); }
    static String logOf(JSONObject group) {
        if (group == null) return "weight_reps";
        String value = group.optString("log");
        return isLogType(value) ? value : "weight_reps";
    }
    static String sidesOf(JSONObject group) {
        if (group == null) return "both";
        String value = group.optString("sides");
        return isSides(value) ? value : "both";
    }
    static String loadOf(JSONObject group) {
        if (group == null) return "total";
        String value = group.optString("load");
        return isLoad(value) ? value : "total";
    }
    static boolean isTimed(String log) {
        return "time".equals(log) || "weight_time".equals(log) || "distance_time".equals(log);
    }
    static boolean isPhoneOnlyMetrics(String log) {
        return isTimed(log) || "weight_distance".equals(log);
    }
    static int maxCol2(String log) { return isTimed(log) ? MAX_SECONDS : MAX_REPS; }
    static boolean validOptionalMeta(JSONObject source) {
        if (source == null) return true;
        if (source.has("log") && !source.optString("log").isEmpty() && !isLogType(source.optString("log"))) return false;
        if (source.has("sides") && !source.optString("sides").isEmpty() && !isSides(source.optString("sides"))) return false;
        if (source.has("load") && !source.optString("load").isEmpty() && !isLoad(source.optString("load"))) return false;
        return true;
    }
    /**
     * The user's own progression rule for a plan move: hold (never change), or linear / double with the kg added on
     * success, the failed sessions in a row before a reduction (1–5) and that reduction in percent (5–30).
     */
    static boolean validRule(String rule) {
        if ("hold".equals(rule)) return true;
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("(linear|double):(\\d{1,2}(?:\\.\\d{1,2})?):([1-5]):(\\d{1,2})").matcher(rule);
        if (!m.matches()) return false;
        double step = Double.parseDouble(m.group(2));
        int drop = Integer.parseInt(m.group(4));
        return step >= 0.25 && step <= 50 && drop >= 5 && drop <= 30;
    }
    static void copyMeta(JSONObject from, JSONObject to) {
        if (from == null || to == null) return;
        String log = from.optString("log");
        String sides = from.optString("sides");
        String load = from.optString("load");
        if (isLogType(log)) Wire.put(to, "log", log);
        if (isSides(sides)) Wire.put(to, "sides", sides);
        if (isLoad(load)) Wire.put(to, "load", load);
        if (from.optString("alternate").matches("[a-z][a-z0-9_-]{0,63}"))
            Wire.put(to, "alternate", from.optString("alternate"));
        if(from.optString("circuit").matches("[a-z0-9_-]{1,32}")) Wire.put(to,"circuit",from.optString("circuit"));
        if(validRule(from.optString("rule"))) Wire.put(to,"rule",from.optString("rule"));

        if (from.optInt("rest",-1)>=0 && from.optInt("rest")<=900) Wire.put(to,"rest",from.optInt("rest"));
    }

    Workout() { this(UUID.randomUUID().toString()); }
    private Workout(String epoch) { this.epoch = epoch; }
    boolean active() { return !session.isEmpty() && endedAt == 0; }

    static JSONObject exercise(String key, String name, JSONArray sets) {
        return Wire.object("key", key, "name", name, "sets", sets);
    }
    static JSONArray set(int id, int weight, int reps, int done) {
        return new JSONArray().put(id).put(weight).put(reps).put(done);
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
                int id = nextId++;
                JSONObject mark = PlanSet.marks(row, group);
                if (mark.length() > 0) Wire.put(marks, String.valueOf(id), mark);
                rows.put(set(id, row.optInt(1), row.optInt(2), 0));
            }
            JSONObject move = exercise(group.optString("key"), group.optString("name"), rows);
            copyMeta(group, move);
            moves.put(move);
        }
        session = UUID.randomUUID().toString();
        startedAt = now;
        pausedAt = pausedMs = 0;
        endedAt = 0;
        selected = nextIncomplete(0);
        clearRest();
        rev++;
    }
    void end(long now, boolean keepDetails) {
        if (!active()) return;
        if(pausedAt>0)pausedMs+=Math.max(0,now-pausedAt);
        pausedAt=0;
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
    JSONObject findGroup(int id) {
        if (id <= 0) return null;
        for (int i = 0; i < moves.length(); i++) {
            JSONObject group = moves.optJSONObject(i);
            JSONArray rows = group == null ? null : group.optJSONArray("sets");
            if (rows == null) continue;
            for (int j = 0; j < rows.length(); j++) {
                if (rows.optJSONArray(j).optInt(0) == id) return group;
            }
        }
        return null;
    }
    int nextIncomplete(int after) { return new TrainingOrder(this).next(after); }
    /** Matches the offline watch preview. Skip only within a left/right pair or before a drop. */
    private boolean shouldRest(int completed, int next, JSONObject group) {
        if (next == 0 || SessionTools.rest(this, completed, group) == 0 || "drop".equals(typeOf(next))) return false;
        JSONObject rounds=new TrainingOrder(this).rounds;
        if(rounds.optInt(String.valueOf(completed),-1)==rounds.optInt(String.valueOf(next),0))return false;
        return !("L".equals(sideOf(completed)) && "R".equals(sideOf(next)) && findGroup(next) == group);
    }

    void clearRest() { restUntil = 0; restSet = 0; restToken = 0; restStarted = 0; }
    private static void setValue(JSONArray row, int index, int value) {
        try { row.put(index, value); }
        catch (JSONException error) { throw new IllegalArgumentException(error); }
    }

    String apply(JSONObject op, long now) {
        if (!active() || !epoch.equals(op.optString("epoch")) || !session.equals(op.optString("session"))) return CLOSED;
        String type = op.optString("op");
        // A watch that knows about the pause queues nothing but "finish". Any other watch event was recorded
        // out of reach, so keep the set. The phone's own edits, and rest changes, still wait for resume.
        boolean late = !op.optString("client").isEmpty() && !type.equals("rest");
        if (pausedAt > 0 && !type.equals("finish") && !late) return CONFLICT;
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
            JSONObject group = findGroup(id);
            JSONArray row = find(id);
            if (row == null || group == null) return CLOSED;
            String log = logOf(group);
            boolean fromWatch = !op.optString("client").isEmpty();
            if (fromWatch && (field == 1 || field == 2) && isPhoneOnlyMetrics(log)) return CONFLICT;
            int max = field == 1 ? MAX_WEIGHT : field == 2 ? maxCol2(log) : 1;
            if (value < 0 || value > max) return INVALID;
            int previous = row.optInt(field);
            if (previous == value) return OK;
            if (previous != expected) return CONFLICT;
            if(field==1 && marks.optJSONObject(String.valueOf(id))!=null)marks.optJSONObject(String.valueOf(id)).remove("lb");
            setValue(row, field, value);
            if (field == 3 && value == 1) {
                long completed = Math.min(now, Math.max(startedAt, op.optLong("at", now)));
                setMarkField(id, "at", completed);
                if (restSet == 0 || completed >= restStarted) {
                    selected = nextIncomplete(id);
                    long deadline = completed + SessionTools.rest(this, id, group) * 1000L;
                    if (pausedAt == 0 && deadline > now && shouldRest(id, selected, group)) {
                        restSet = id; restUntil = deadline; restStarted = completed;
                        restToken = op.optLong("completionToken", rev + 1);
                    } else clearRest();
                } else if (selected == id) selected = nextIncomplete(id);
            } else if (field == 3) {
                setMarkField(id, "at", null);
                if (id == restSet || selected == 0) selected = id;
                if (id == restSet) clearRest();
            }
        }
        rev++;
        return OK;
    }

    /**
     * A tap the watch made out of reach, arriving after the workout was saved. Same checks as during the workout,
     * and it stays finished: the end time does not move and no rest starts.
     */
    String applyLate(JSONObject op, long now) {
        if (endedAt == 0 || !epoch.equals(op.optString("epoch")) || !session.equals(op.optString("session"))) return CLOSED;
        switch (op.optString("op")) {
            case "select", "rest" -> { return OK; } // Nothing left to select or time.
            case "finish" -> { return Wire.integer(op, "value", -1) == 1 ? OK : CLOSED; } // Never discard a saved record.
            default -> { }
        }
        long ended = endedAt;
        endedAt = 0;
        try { return apply(op, now); }
        finally { endedAt = ended; clearRest(); }
    }

    // Only the host owns this one-step checkpoint. Reject stale revisions and never recycle row IDs.
    Workout undo(Workout previous, JSONObject command, long now) throws JSONException {
        if (previous == null || !active() || !previous.active() || pausedAt != 0 || previous.pausedAt != 0
                || !epoch.equals(previous.epoch) || !session.equals(previous.session)
                || !session.equals(command.optString("session")) || rev != command.optLong("rev",-1)
                || previous.rev + 1 != rev) throw new IllegalArgumentException("没有可撤销的操作，或训练已变化");
        Workout restored = read(new JSONObject(previous.json().toString()));
        restored.rev = rev + 1;
        restored.nextId = Math.max(nextId, restored.nextId);
        if (restored.restUntil <= now) restored.clearRest();
        else restored.restToken = restored.rev;
        return restored;
    }

    String structure(JSONObject command) { return structure(command,System.currentTimeMillis()); }
    String structure(JSONObject command, long now) {
        if (!active()) return CLOSED;
        String action = command.optString("action");
        if ("pause".equals(action)) {
            if(command.optLong("rev")!=rev)return CONFLICT;
            if(pausedAt==0){pausedAt=now;clearRest();}
            else {pausedMs+=Math.max(0,now-pausedAt);pausedAt=0;}
            rev++;return OK;
        }
        if(pausedAt!=0)return CONFLICT;
        int index = command.optInt("index", -1);
        JSONObject group = moves.optJSONObject(index);
        JSONArray rows = group == null ? null : group.optJSONArray("sets");
        switch (action) {
            case "sessionTool" -> {
                String result = SessionTools.apply(this,command,group);
                if (!OK.equals(result)) return result;
            }
            case "setRest" -> {
                int seconds = Wire.integer(command, "seconds", -1);
                if (seconds < 0 || seconds > 900) return INVALID;
                restSeconds = seconds;
            }
            case "addMove", "replace" -> {
                if (action.equals("addMove") && moves.length() >= MAX_MOVES) return INVALID;
                if (action.equals("replace") && rows == null) return INVALID;
                if (!validOptionalMeta(command)) return INVALID;
                String newLog = logOf(command);
                int weight = command.optInt("weight", 0), reps = command.optInt("reps", 0), dist = command.optInt("distance", 0);
                if (weight < 0 || weight > MAX_WEIGHT || reps < 0 || reps > maxCol2(newLog) || dist < 0 || dist > MAX_DISTANCE) return INVALID;
                JSONArray next = new JSONArray(), completed = new JSONArray();
                if (rows != null) for (int i = 0; i < rows.length(); i++) {
                    JSONArray row = rows.optJSONArray(i);
                    if (row.optInt(3) == 1) completed.put(row);
                }
                int defaultCount = Wire.integer(command, "sets", 4);
                if (defaultCount < 1 || defaultCount > MAX_SETS) defaultCount = 4;
                int count = rows == null ? defaultCount : rows.length() - completed.length();
                if (count == 0) count = rows.length();
                if (completed.length() != 0) {
                    JSONObject saved = exercise(group.optString("key"), group.optString("name"), completed);
                    copyMeta(group, saved);
                    kept.put(saved);
                }
                boolean split = command.optBoolean("splitSides", false) && "single".equals(sidesOf(command));
                int maxCount = split ? MAX_SETS / 2 : MAX_SETS;
                if (count > maxCount) count = maxCount;
                for (int i = 0; i < count; i++) {
                    if (split) {
                        for (String side : new String[]{"L", "R"}) {
                            int setId = nextId++;
                            next.put(set(setId, weight, reps, 0));
                            JSONObject m = Wire.object("side", side);
                            if (dist > 0) Wire.put(m, "d", dist);
                            Wire.put(marks, String.valueOf(setId), m);
                        }
                    } else {
                        int setId = nextId++;
                        next.put(set(setId, weight, reps, 0));
                        if (dist > 0) Wire.put(marks, String.valueOf(setId), Wire.object("d", dist));
                    }
                }
                JSONObject move = exercise(command.optString("key"), command.optString("name"), next);
                copyMeta(command, move);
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
                if (completed.length() != 0) {
                    JSONObject saved = exercise(group.optString("key"), group.optString("name"), completed);
                    copyMeta(group, saved);
                    kept.put(saved);
                }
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
                int lastDist = distanceOf(last.optInt(0));
                if (hasSplitSides(rows)) {
                    if (rows.length() + 2 > MAX_SETS) return INVALID;
                    for (String side : new String[]{"L", "R"}) {
                        JSONArray ref = last;
                        for (int i = rows.length() - 1; i >= 0; i--) {
                            JSONArray candidate = rows.optJSONArray(i);
                            if (side.equals(sideOf(candidate.optInt(0)))) { ref = candidate; break; }
                        }
                        int setId = nextId++;
                        rows.put(set(setId, ref.optInt(1), ref.optInt(2), 0));
                        JSONObject m = Wire.object("side", side);
                        int d = distanceOf(ref.optInt(0));
                        if (d > 0) Wire.put(m, "d", d);
                        Wire.put(marks, String.valueOf(setId), m);
                    }
                } else {
                    int setId = nextId++;
                    rows.put(set(setId, last.optInt(1), last.optInt(2), 0));
                    if (lastDist > 0) Wire.put(marks, String.valueOf(setId), Wire.object("d", lastDist));
                }
            }
            case "splitSides" -> {
                if (group == null || rows == null || !"single".equals(sidesOf(group))) return INVALID;
                boolean enabled = command.optBoolean("enabled", false);
                JSONArray next = new JSONArray();
                if (enabled) {
                    // Refuse the entire split if it would discard trailing rows (including completed sets).
                    int required = rows.length();
                    for (int i = 0; i < rows.length(); i++) {
                        JSONArray row = rows.optJSONArray(i);
                        int id = row.optInt(0);
                        if (row.optInt(3) == 0 && !"warmup".equals(typeOf(id)) && sideOf(id).isEmpty()) required++;
                    }
                    if (required > MAX_SETS) return INVALID;
                    for (int i = 0; i < rows.length(); i++) {
                        JSONArray r = rows.optJSONArray(i);
                        int id = r.optInt(0);
                        String type = typeOf(id);
                        String side = sideOf(id);
                        if (r.optInt(3) == 0 && !"warmup".equals(type) && side.isEmpty() && next.length() + 2 <= MAX_SETS) {
                            setMarkField(id, "side", "L");
                            next.put(r);
                            int rId = nextId++;
                            next.put(set(rId, r.optInt(1), r.optInt(2), 0));
                            JSONObject rm = Wire.object("side", "R");
                            int d = distanceOf(id);
                            if (d > 0) Wire.put(rm, "d", d);
                            if (!type.isEmpty()) Wire.put(rm, "t", type);
                            Wire.put(marks, String.valueOf(rId), rm);
                        } else if (next.length() < MAX_SETS) {
                            next.put(r);
                        }
                    }
                } else {
                    if (!canMergeSides(rows)) return INVALID;
                    boolean prevIncompleteLeft = false;
                    for (int i = 0; i < rows.length(); i++) {
                        JSONArray r = rows.optJSONArray(i);
                        int id = r.optInt(0);
                        String side = sideOf(id);
                        if (r.optInt(3) == 0 && "R".equals(side) && prevIncompleteLeft) {
                            if (id == restSet) clearRest();
                            marks.remove(String.valueOf(id));
                            prevIncompleteLeft = false;
                            continue;
                        }
                        if (r.optInt(3) == 0 && !side.isEmpty()) {
                            prevIncompleteLeft = "L".equals(side);
                            setMarkField(id, "side", null);
                        } else {
                            prevIncompleteLeft = false;
                        }
                        next.put(r);
                    }
                }
                if (next.length() > 0) Wire.put(group, "sets", next);
            }
            case "setMoveMeta" -> {
                if (group == null || !validOptionalMeta(command)) return INVALID;
                copyMeta(command, group);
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
                marks.remove(String.valueOf(rows.optJSONArray(row).optInt(0)));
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

    /** Phone-only: set type, RPE (6..10 in half steps), distance in meters, and optional L/R side tag. */
    private String mark(JSONObject command) {
        int id = Wire.integer(command, "id", 0);
        if (find(id) == null) return INVALID;
        JSONObject existing = marks.optJSONObject(String.valueOf(id));
        String type = command.has("type") ? command.optString("type") : (existing == null ? "" : existing.optString("t"));
        double rpe = command.has("rpe") ? command.optDouble("rpe", 0) : (existing == null ? 0 : existing.optDouble("rpe", 0));
        int dist = command.has("d") ? Wire.integer(command, "d", -1) : (existing == null ? 0 : existing.optInt("d", 0));
        String side = command.has("side") ? command.optString("side") : (existing == null ? "" : existing.optString("side"));
        if (!type.isEmpty() && !isSetType(type)) return INVALID;
        if (rpe != 0 && (rpe < 6 || rpe > 10 || rpe * 2 != Math.rint(rpe * 2))) return INVALID;
        if (dist < 0 || dist > MAX_DISTANCE) return INVALID;
        if (!side.isEmpty() && !isSetSide(side)) return INVALID;
        JSONObject entry = new JSONObject();
        if (!type.isEmpty()) Wire.put(entry, "t", type);
        if (rpe != 0) Wire.put(entry, "rpe", rpe);
        if (dist > 0) Wire.put(entry, "d", dist);
        if (!side.isEmpty()) Wire.put(entry, "side", side);
        if (existing != null && existing.has("at")) Wire.put(entry, "at", existing.optLong("at"));
        if(existing!=null && existing.has("lb"))Wire.put(entry,"lb",existing.optInt("lb"));
        if(existing!=null && existing.has("target"))Wire.put(entry,"target",existing.optJSONObject("target"));
        if (existing != null && existing.has("rest")) Wire.put(entry,"rest",existing.optInt("rest"));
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

    int distanceOf(int id) {
        JSONObject entry = marks.optJSONObject(String.valueOf(id));
        return entry == null ? 0 : entry.optInt("d", 0);
    }

    String sideOf(int id) {
        JSONObject entry = marks.optJSONObject(String.valueOf(id));
        return entry == null ? "" : entry.optString("side");
    }

    private boolean canMergeSides(JSONArray rows) {
        for (int i = 0; i < rows.length(); i++) {
            JSONArray left = rows.optJSONArray(i);
            int id = left.optInt(0);
            if (left.optInt(3) == 1 || sideOf(id).isEmpty()) continue;
            JSONArray right = rows.optJSONArray(++i);
            if (right == null || right.optInt(3) != 0 || !"L".equals(sideOf(id))) return false;
            int other = right.optInt(0);
            if (!"R".equals(sideOf(other)) || left.optInt(1) != right.optInt(1)
                    || left.optInt(2) != right.optInt(2) || distanceOf(id) != distanceOf(other)
                    || !typeOf(id).equals(typeOf(other))
                    || marks.optJSONObject(String.valueOf(id)).optDouble("rpe", 0)
                    != marks.optJSONObject(String.valueOf(other)).optDouble("rpe", 0)) return false;
        }
        return true;
    }

    private boolean hasSplitSides(JSONArray rows) {
        for (int i = 0; i < rows.length(); i++) {
            JSONArray r = rows.optJSONArray(i);
            if (r != null && !sideOf(r.optInt(0)).isEmpty()) return true;
        }
        return false;
    }

    static boolean validCompletion(Object value) {
        return value instanceof Number n && n.longValue() > 0 && n.longValue() <= 8_640_000_000_000_000L
                && n.doubleValue() == n.longValue();
    }

    private void setMarkField(int id, String field, Object value) {
        String key = String.valueOf(id);
        JSONObject entry = marks.optJSONObject(key);
        if (value == null) {
            if (entry == null) return;
            entry.remove(field);
            if (entry.length() == 0) marks.remove(key);
        } else {
            if (entry == null) {
                entry = new JSONObject();
                Wire.put(marks, key, entry);
            }
            Wire.put(entry, field, value);
        }
    }

    /**
     * Replaces the exercises of a finished workout (history editing). Row ids are kept so set marks
     * still apply; new rows get fresh ids. Marks and notes of rows or exercises that disappear are dropped.
     */
    void editFinished(JSONArray input, JSONObject newMarks, JSONObject newNotes) throws JSONException {
        if (active() || endedAt == 0) throw new IllegalArgumentException("只能修改已结束的训练");
        if (input.length() == 0 || input.length() > MAX_MOVES) throw new IllegalArgumentException("动作数量超出范围");
        java.util.Set<Integer> seen = new java.util.HashSet<>();
        java.util.Map<String, Boolean> doneById = new java.util.HashMap<>();
        int next = Math.max(nextId, 1);
        for (int i = 0; i < kept.length(); i++) collectIds(kept.optJSONObject(i), seen);
        for (int i = 0; i < moves.length(); i++) next = Math.max(next, maxId(moves.optJSONObject(i)) + 1);
        for (int i = 0; i < kept.length(); i++) next = Math.max(next, maxId(kept.optJSONObject(i)) + 1);
        JSONArray groups = new JSONArray();
        java.util.Set<String> keys = new java.util.HashSet<>();
        for (int i = 0; i < input.length(); i++) {
            JSONObject group = input.getJSONObject(i);
            String key = group.getString("key"), label = group.getString("name").trim();
            if (key.isEmpty() || label.isEmpty() || label.length() > 64 || !validOptionalMeta(group)) throw new IllegalArgumentException("动作名称无效");
            String log = logOf(group);
            int maxSecond = maxCol2(log);
            JSONArray sets = group.getJSONArray("sets"), rows = new JSONArray();
            if (sets.length() < 1 || sets.length() > MAX_SETS) throw new IllegalArgumentException("组数超出范围");
            for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.getJSONArray(j);
                int id = row.optInt(0), weight = row.getInt(1), reps = row.getInt(2), done = row.optInt(3, 1);
                if (weight < 0 || weight > MAX_WEIGHT || reps < 0 || reps > maxSecond || (done != 0 && done != 1)) throw new IllegalArgumentException("重量或次数超出范围");
                if (id <= 0 || !seen.add(id)) id = next++;
                doneById.put(String.valueOf(id), done == 1);
                rows.put(set(id, weight, reps, done));
            }
            keys.add(key);
            JSONObject cleaned = exercise(key, label, rows);
            copyMeta(group, cleaned);
            groups.put(cleaned);
        }
        JSONObject cleanMarks = new JSONObject(), cleanNotes = new JSONObject();
        for (int i=0;i<kept.length();i++) {
            JSONObject preserved = kept.optJSONObject(i);
            JSONArray rows = preserved.getJSONArray("sets");
            for (int r = 0; r < rows.length(); r++) {
                JSONArray row = rows.getJSONArray(r);
                doneById.put(String.valueOf(row.getInt(0)), row.optInt(3) == 1);
            }
            keys.add(preserved.optString("key"));
        }
        for (String id : doneById.keySet()) {
            JSONObject entry = newMarks.optJSONObject(id);
            if (entry == null) entry = new JSONObject();
            JSONObject clean = new JSONObject();
            // Older editors omit timestamps. The saved time takes precedence over editable fields.
            JSONObject old = marks.optJSONObject(id);
            Object at = old != null && old.has("at") ? old.opt("at") : entry.opt("at");
            if (doneById.get(id) && validCompletion(at)) Wire.put(clean, "at", at);
            if (isSetType(entry.optString("t"))) Wire.put(clean, "t", entry.optString("t"));
            double rpe = entry.optDouble("rpe", 0);
            if (rpe >= 6 && rpe <= 10 && rpe * 2 == Math.rint(rpe * 2)) Wire.put(clean, "rpe", rpe);
            int dist = entry.optInt("d", 0);
            if (dist > 0 && dist <= MAX_DISTANCE) Wire.put(clean, "d", dist);
            if (isSetSide(entry.optString("side"))) Wire.put(clean, "side", entry.optString("side"));
            if(entry.has("lb"))Wire.put(clean,"lb",entry.optInt("lb"));
            if(entry.optJSONObject("target")!=null)Wire.put(clean,"target",PlanSet.checked(entry.optJSONObject("target")));
            if (entry.optInt("rest",-1)>=0 && entry.optInt("rest")<=900) Wire.put(clean,"rest",entry.optInt("rest"));
            if (clean.length() != 0) Wire.put(cleanMarks, id, clean);
        }
        java.util.Iterator<String> noteKeys = newNotes.keys();
        while (noteKeys.hasNext()) {
            String key = noteKeys.next(), text = newNotes.optString(key).trim();
            if ((keys.contains(key) || key.equals("_session")) && !text.isEmpty() && text.length() <= 200) Wire.put(cleanNotes, key, text);
        }
        moves = groups;
        marks = cleanMarks;
        notes = cleanNotes;
        nextId = next;
        rev++;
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

    /** Templates remember set types in column 5 and optional distance (meters) and side in columns 6 and 7. */
    JSONObject template() {
        JSONArray groups = new JSONArray();
        for (int i = 0; i < moves.length(); i++) {
            JSONObject group = moves.optJSONObject(i);
            JSONArray rows = new JSONArray(), sets = group.optJSONArray("sets");
            for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.optJSONArray(j);
                int id = row.optInt(0);
                JSONObject mark=marks.optJSONObject(String.valueOf(id));
                rows.put(PlanSet.targets(PlanSet.encode(id, row.optInt(1), row.optInt(2), row.optInt(3),
                        typeOf(id), distanceOf(id), sideOf(id)),PlanSet.fromMark(mark)));
            }
            JSONObject item = exercise(group.optString("key"), group.optString("name"), rows);
            copyMeta(group, item);
            groups.put(item);
        }
        return Wire.object("id", templateId, "name", name, "restSeconds", restSeconds, "moves", groups);
    }
    JSONObject json() {
        return Wire.object("epoch", epoch, "rev", rev, "session", session, "startedAt", startedAt,
                "endedAt", endedAt, "selected", selected, "restUntil", restUntil, "restSet", restSet,
                "restToken", restToken, "restStarted", restStarted, "restSeconds", restSeconds,
                "name", name, "moves", moves, "finishSupported", true,
                "pausedMs", pausedMs, "pausedAt", pausedAt, "templateId", templateId, "nextId", nextId, "kept", kept, "marks", marks, "notes", notes);
    }
    /**
     * Watch v2 wire frame: strictly 4-int set rows and clamped col2; annotates phone-only/assisted names.
     * Timed and distance moves also carry an optional `metric` (log type) and `amounts` {row id: [seconds, metres]}
     * for display; watches that do not know them keep showing the annotated name.
     */
    JSONObject wire() {
        JSONArray safeMoves = new JSONArray();
        JSONObject rests = new JSONObject();
        JSONObject hints = new JSONObject();
        JSONObject amounts = new JSONObject();
        for (int i = 0; i < moves.length(); i++) {
            JSONObject group = moves.optJSONObject(i);
            if (group == null) continue;
            String log = logOf(group);
            String label = group.optString("name");
            if (isPhoneOnlyMetrics(log)) label = watchName(label, "（手机记）");
            else if ("assisted_reps".equals(log)) label = watchName(label, "（辅助kg）");
            JSONArray sets = group.optJSONArray("sets"), rows = new JSONArray();
            if (sets != null) for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.optJSONArray(j);
                int id = row.optInt(0);
                int seconds = SessionTools.rest(this,id,group);
                if (seconds != restSeconds) Wire.put(rests,String.valueOf(id),seconds);
                String hint = sideOf(id) + ("drop".equals(typeOf(id)) ? "D" : "");
                if (!hint.isEmpty()) Wire.put(hints, String.valueOf(id), hint);
                if (isPhoneOnlyMetrics(log)) Wire.put(amounts, String.valueOf(id),
                        new JSONArray().put(isTimed(log) ? row.optInt(2) : 0).put(distanceOf(id)));
                int col2 = isPhoneOnlyMetrics(log) ? Math.min(Math.max(0, row.optInt(2)), MAX_REPS) : row.optInt(2);
                rows.put(set(row.optInt(0), row.optInt(1), col2, row.optInt(3)));
            }
            JSONObject wireGroup = exercise(group.optString("key"), label, rows);
            if (isPhoneOnlyMetrics(log)) Wire.put(wireGroup, "metric", log);
            safeMoves.put(wireGroup);
        }
        JSONObject frame = Wire.object("epoch", epoch, "rev", rev, "session", session, "startedAt", startedAt,
                "endedAt", endedAt, "selected", selected, "restUntil", restUntil, "restSet", restSet,
                "restToken", restToken, "restStarted", restStarted, "restSeconds", restSeconds,
                "name", name, "moves", safeMoves, "finishSupported", true);
        TrainingOrder order=new TrainingOrder(this);
        if(order.sequence.length()>0){
            Wire.put(frame,"sequence",order.sequence);
            Wire.put(frame,"rounds",order.rounds);
        }
        if(pausedAt>0) Wire.put(frame,"pausedAt",pausedAt);
        if (rests.length() > 0) Wire.put(frame,"rests",rests);
        if (hints.length() > 0) Wire.put(frame, "restHints", hints);
        if (amounts.length() > 0) Wire.put(frame, "amounts", amounts);
        return frame;
    }
    private static String watchName(String name, String suffix) {
        if (name.endsWith(suffix)) return name;
        int limit = Math.max(0, 64 - suffix.length());
        return (name.length() > limit ? name.substring(0, limit) : name) + suffix;
    }
    static Workout read(JSONObject data) throws JSONException {
        Workout state = new Workout(data.getString("epoch"));
        state.rev = data.optLong("rev");
        state.session = data.optString("session");
        state.startedAt = data.optLong("startedAt");
        state.pausedAt=data.optLong("pausedAt");
        state.pausedMs=data.optLong("pausedMs");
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
