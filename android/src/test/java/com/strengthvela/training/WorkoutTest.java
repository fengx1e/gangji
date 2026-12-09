package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import java.nio.charset.StandardCharsets;
import java.util.List;

import static org.junit.Assert.*;

public class WorkoutTest {
    private static final long START = 1_800_000_000_000L;

    @Test public void acceptsIndependentEditsAndPreservesPhoneChangesOnConflict() {
        Workout state = started();
        int firstId = state.selected;
        assertEquals("ok", state.apply(edit(state, "weight", firstId, 400, 450, START), START));
        assertEquals("ok", state.apply(edit(state, "reps", firstId, 10, 8, START), START));
        assertEquals("conflict", state.apply(edit(state, "weight", firstId, 400, 425, START), START));
        JSONArray row = state.find(firstId);
        assertEquals(450, row.optInt(1));
        assertEquals(8, row.optInt(2));
        assertEquals(0, row.optInt(3));
        assertEquals(3, state.rev);
    }

    @Test public void completionRestAdjustmentAndSkipRespectToken() {
        Workout state = started();
        int firstId = state.selected;
        JSONObject done = edit(state, "done", firstId, 0, 1, START + 2_000);
        Wire.put(done, "completionToken", 101L);
        assertEquals("ok", state.apply(done, START + 2_000));
        assertEquals(START + 92_000, state.restUntil);
        assertEquals(101L, state.restToken);
        assertNotEquals(firstId, state.selected);

        // Wrong token rejected
        JSONObject badRest = Wire.object("epoch", state.epoch, "session", state.session, "op", "rest",
                "value", 10, "token", 999L, "at", START + 5_000);
        assertEquals("closed", state.apply(badRest, START + 5_000));

        // +10s and -10s accepted
        JSONObject plus10 = Wire.object("epoch", state.epoch, "session", state.session, "op", "rest",
                "value", 10, "token", 101L, "at", START + 5_000);
        assertEquals("ok", state.apply(plus10, START + 5_000));
        assertEquals(START + 102_000, state.restUntil);

        // Skip clears rest
        JSONObject skip = Wire.object("epoch", state.epoch, "session", state.session, "op", "rest",
                "value", 0, "token", 101L, "at", START + 6_000);
        assertEquals("ok", state.apply(skip, START + 6_000));
        assertEquals(0, state.restUntil);
    }

    @Test public void offlineCompletionDoesNotRestartExpiredRest() {
        Workout state = started();
        int firstId = state.selected;
        assertEquals("ok", state.apply(edit(state, "done", firstId, 0, 1, START + 2_000), START + 95_000));
        assertEquals(1, state.find(firstId).optInt(3));
        assertEquals(0, state.restUntil);
    }

    @Test public void lateWatchCompletionKeepsTheRestAlreadyElapsed() {
        Workout state = started();
        int firstId = state.selected;
        // Ticked on the watch at +2 s, delivered at +40 s after a reconnect: 52 s of rest remain, not 90.
        assertEquals("ok", state.apply(edit(state, "done", firstId, 0, 1, START + 2_000), START + 40_000));
        assertEquals(START + 92_000, state.restUntil);
        assertEquals(START + 2_000, state.restStarted);
    }

    @Test public void watchCanJumpToAnotherExerciseWithoutStoppingRest() {
        Workout state = started();
        int firstId = state.selected;
        assertEquals("ok", state.apply(edit(state, "done", firstId, 0, 1, START + 1_000), START + 1_000));
        long rest = state.restUntil;
        int other = state.moves.optJSONObject(1).optJSONArray("sets").optJSONArray(0).optInt(0);
        long rev = state.rev;
        assertEquals("ok", state.apply(edit(state, "select", other, state.selected, 1, START + 2_000), START + 2_000));
        assertEquals(other, state.selected);
        assertEquals(rest, state.restUntil);
        assertEquals(rev + 1, state.rev);
        assertEquals("ok", state.apply(edit(state, "select", other, other, 1, START + 3_000), START + 3_000));
        assertEquals(rev + 1, state.rev);
        assertEquals("conflict", state.apply(edit(state, "select", firstId, other, 1, START + 3_000), START + 3_000));
        assertEquals("closed", state.apply(edit(state, "select", 9999, other, 1, START + 3_000), START + 3_000));
    }

    @Test public void eventsForPreviousSessionCannotModifyNextWorkout() {
        Workout state = started();
        int firstId = state.selected;
        JSONObject late = edit(state, "reps", firstId, 10, 12, START + 2_000);
        state.end(START + 3_000, true);
        assertEquals("closed", state.apply(late, START + 4_000));
        state.start(Workout.defaultTemplate(), START + 5_000);
        assertEquals("closed", state.apply(late, START + 6_000));
        assertEquals(10, state.find(state.selected).optInt(2));
    }

    @Test public void watchFinishesOnlyTheMatchingSessionAndKeepsDataForArchiving() {
        Workout state = started();
        int id = state.selected;
        assertEquals("ok", state.apply(edit(state, "done", id, 0, 1, START + 1_000), START + 1_000));
        JSONObject finish = edit(state, "finish", 0, 0, 1, START + 3_000);
        assertEquals("ok", state.apply(finish, START + 5_000));
        assertEquals(START + 3_000, state.endedAt);
        assertEquals(0, state.restUntil);
        assertEquals(1, state.find(id).optInt(3));
        long endedRevision = state.rev;
        assertEquals("closed", state.apply(finish, START + 6_000));
        assertEquals(endedRevision, state.rev);

        state.start(Workout.defaultTemplate(), START + 7_000);
        assertEquals("closed", state.apply(finish, START + 8_000));
        assertTrue(state.active());
    }

    @Test public void watchDiscardRemovesDetailsAndRequiresAnExplicitChoice() {
        Workout state = started();
        assertEquals("invalid", state.apply(edit(state, "finish", 0, 0, 2, START), START));
        assertTrue(state.active());
        assertEquals("ok", state.apply(edit(state, "finish", 0, 0, 0, START + 1000), START + 1000));
        assertFalse(state.active());
        assertEquals(0, state.moves.length());
        assertEquals(0, state.kept.length());
    }

    @Test public void structureSupportsDynamicMovesSetsAndSelection() {
        Workout state = started();
        assertEquals("ok", state.structure(Wire.object("action", "addMove", "key", "ex_0227", "name", "绳索站立飞鸟", "weight", 125, "reps", 12, "sets", 4)));
        assertEquals(4, state.moves.length());
        assertEquals(4, state.moves.optJSONObject(3).optJSONArray("sets").length());

        assertEquals("ok", state.structure(Wire.object("action", "addSet", "index", 0)));
        assertEquals(4, state.moves.optJSONObject(0).optJSONArray("sets").length());

        int thirdSetId = state.moves.optJSONObject(0).optJSONArray("sets").optJSONArray(2).optInt(0);
        assertEquals("ok", state.structure(Wire.object("action", "select", "id", thirdSetId)));
        assertEquals(thirdSetId, state.selected);

        assertEquals("ok", state.structure(Wire.object("action", "removeSet", "index", 0, "row", 3)));
        assertEquals(3, state.moves.optJSONObject(0).optJSONArray("sets").length());

        assertEquals("ok", state.structure(Wire.object("action", "removeMove", "index", 3)));
        assertEquals(3, state.moves.length());
    }

    @Test public void wirePacketsChunkLargeStatesWithinMaxBytes() throws Exception {
        Workout state = started();
        for (int i = 0; i < 6; i++) {
            state.structure(Wire.object("action", "addMove", "key", "ex_0025", "name", "杠铃卧推测试动作" + i, "weight", 450, "reps", 10, "sets", 4));
        }
        String frame = Wire.object("v", Wire.VERSION, "type", "state", "at", START, "state", state.wire(), "ack", JSONObject.NULL).toString();
        List<String> packets = Wire.packets(frame, 42L);
        assertTrue(packets.size() > 1);
        StringBuilder joined = new StringBuilder();
        for (String packet : packets) {
            assertTrue(packet.getBytes(StandardCharsets.UTF_8).length <= Wire.MAX_BYTES);
            joined.append(new JSONObject(packet).getString("data"));
        }
        assertEquals(frame, joined.toString());
    }

    @Test public void migratesLegacyV1SnapshotCleanly() throws Exception {
        JSONArray legacySets = new JSONArray();
        for (int i = 0; i < 9; i++) legacySets.put(new JSONArray().put(400).put(10).put(i == 0 ? 1 : 0));
        JSONObject legacy = Wire.object("epoch", "old-epoch", "rev", 4, "session", "s1",
                "startedAt", START, "endedAt", 0, "selected", 1, "restUntil", 0, "restSet", -1, "sets", legacySets);
        Workout migrated = Workout.read(legacy);
        assertEquals(3, migrated.moves.length());
        assertEquals(1, migrated.moves.optJSONObject(0).optJSONArray("sets").optJSONArray(0).optInt(3));
        assertTrue(migrated.selected > 0);
    }

    @Test public void setMarksAndNotesStayOnThePhone() throws Exception {
        Workout state = started();
        int id = state.selected;
        long rev = state.rev;
        assertEquals("ok", state.structure(Wire.object("action", "markSet", "id", id, "type", "warmup", "rpe", 7.5)));
        assertEquals(rev + 1, state.rev);
        assertEquals("warmup", state.typeOf(id));
        assertEquals(7.5, state.marks.optJSONObject(String.valueOf(id)).optDouble("rpe"), 0);
        assertEquals("invalid", state.structure(Wire.object("action", "markSet", "id", id, "type", "giant")));
        assertEquals("invalid", state.structure(Wire.object("action", "markSet", "id", id, "rpe", 7.3)));
        assertEquals("invalid", state.structure(Wire.object("action", "markSet", "id", 9999, "type", "drop")));
        assertEquals("ok", state.structure(Wire.object("action", "markSet", "id", id, "type", "", "rpe", 0)));
        assertFalse(state.marks.has(String.valueOf(id)));

        assertEquals("ok", state.structure(Wire.object("action", "moveNote", "key", "ex_0025", "text", " 握距一拳半 ")));
        assertEquals("握距一拳半", state.notes.optString("ex_0025"));
        assertEquals("ok", state.structure(Wire.object("action", "moveNote", "key", "ex_0025", "text", "")));
        assertFalse(state.notes.has("ex_0025"));

        state.structure(Wire.object("action", "markSet", "id", id, "type", "failure"));
        assertFalse(state.wire().has("marks"));
        assertFalse(state.wire().has("notes"));
        Workout restored = Workout.read(state.json());
        assertEquals("failure", restored.typeOf(id));
    }

    @Test public void dropSetStartsWithoutRestAndTemplatesKeepTypes() {
        Workout state = started();
        int first = state.selected;
        int second = state.moves.optJSONObject(0).optJSONArray("sets").optJSONArray(1).optInt(0);
        assertEquals("ok", state.structure(Wire.object("action", "markSet", "id", first, "type", "warmup")));
        assertEquals("ok", state.structure(Wire.object("action", "markSet", "id", second, "type", "drop")));
        assertEquals("ok", state.apply(edit(state, "done", first, 0, 1, START + 2_000), START + 2_000));
        assertEquals(second, state.selected);
        assertEquals(0, state.restUntil);

        JSONObject template = state.template();
        JSONArray rows = template.optJSONArray("moves").optJSONObject(0).optJSONArray("sets");
        assertEquals("warmup", rows.optJSONArray(0).optString(4));
        assertEquals("drop", rows.optJSONArray(1).optString(4));
        assertEquals(4, rows.optJSONArray(2).length());

        Workout next = new Workout();
        next.start(template, START + 10_000);
        JSONArray nextRows = next.moves.optJSONObject(0).optJSONArray("sets");
        assertEquals(4, nextRows.optJSONArray(0).length());
        assertEquals("warmup", next.typeOf(nextRows.optJSONArray(0).optInt(0)));
        assertEquals("drop", next.typeOf(nextRows.optJSONArray(1).optInt(0)));
        assertEquals("", next.typeOf(nextRows.optJSONArray(2).optInt(0)));
    }

    @Test public void finishedWorkoutCanBeEditedWithoutReusingIds() throws Exception {
        Workout state = started();
        assertThrows(IllegalArgumentException.class, () -> state.editFinished(new JSONArray(), new JSONObject(), new JSONObject()));
        JSONObject first = state.moves.optJSONObject(0);
        int keepId = first.optJSONArray("sets").optJSONArray(0).optInt(0);
        int dropId = first.optJSONArray("sets").optJSONArray(1).optInt(0);
        state.structure(Wire.object("action", "markSet", "id", dropId, "type", "drop"));
        state.end(START + 60_000, true);

        JSONArray sets = new JSONArray()
                .put(new JSONArray().put(keepId).put(600).put(5).put(1))
                .put(new JSONArray().put(keepId).put(500).put(8).put(1))
                .put(new JSONArray().put(0).put(400).put(10).put(0));
        JSONArray input = new JSONArray().put(Wire.object("key", first.optString("key"), "name", "卧推", "sets", sets));
        JSONObject marks = Wire.object(String.valueOf(keepId), Wire.object("t", "warmup", "rpe", 8),
                String.valueOf(dropId), Wire.object("t", "drop"), "x", Wire.object("t", "warmup"));
        JSONObject notes = Wire.object(first.optString("key"), "  慢放 ", "ex_9999", "孤立备注");
        state.editFinished(input, marks, notes);

        JSONArray rows = state.moves.optJSONObject(0).optJSONArray("sets");
        assertEquals(1, state.moves.length());
        assertEquals(keepId, rows.optJSONArray(0).optInt(0));
        java.util.Set<Integer> ids = new java.util.HashSet<>();
        for (int i = 0; i < rows.length(); i++) assertTrue(ids.add(rows.optJSONArray(i).optInt(0)));
        assertEquals(600, rows.optJSONArray(0).optInt(1));
        assertEquals("warmup", state.typeOf(keepId));
        assertFalse(state.marks.has(String.valueOf(dropId)));
        assertEquals(1, state.marks.length());
        assertEquals("慢放", state.notes.optString(first.optString("key")));
        assertEquals(1, state.notes.length());
        assertTrue(state.nextId > rows.optJSONArray(2).optInt(0));

        JSONArray bad = new JSONArray().put(Wire.object("key", "ex_0025", "name", "卧推",
                "sets", new JSONArray().put(new JSONArray().put(0).put(-5).put(5).put(1))));
        assertThrows(IllegalArgumentException.class, () -> state.editFinished(bad, new JSONObject(), new JSONObject()));
        assertEquals(600, state.moves.optJSONObject(0).optJSONArray("sets").optJSONArray(0).optInt(1));
    }

    private static Workout started() {
        Workout state = new Workout();
        state.start(Workout.defaultTemplate(), START);
        return state;
    }

    @Test public void warmupsGoFirstAtHalfTheWorkingWeight() {
        Workout state = started();
        JSONArray sets = state.moves.optJSONObject(0).optJSONArray("sets");
        int working = sets.optJSONArray(0).optInt(1), count = sets.length();
        assertEquals("ok", state.structure(Wire.object("action", "addWarmup", "index", 0)));
        assertEquals("ok", state.structure(Wire.object("action", "addWarmup", "index", 0)));
        sets = state.moves.optJSONObject(0).optJSONArray("sets");
        assertEquals(count + 2, sets.length());
        int first = sets.optJSONArray(0).optInt(0), second = sets.optJSONArray(1).optInt(0);
        assertEquals("warmup", state.typeOf(first));
        assertEquals("warmup", state.typeOf(second));
        assertTrue("the second warm-up follows the first", second > first);
        assertEquals(Workout.warmupWeight(working), sets.optJSONArray(0).optInt(1));
        assertEquals(10, sets.optJSONArray(0).optInt(2));
        assertEquals("", state.typeOf(sets.optJSONArray(2).optInt(0)));
        assertEquals(225, Workout.warmupWeight(450));
        assertEquals(0, Workout.warmupWeight(0));
    }

    private static JSONObject edit(Workout state, String op, int id, int expected, int value, long at) {
        return Wire.object("epoch", state.epoch, "session", state.session, "op", op, "i", id,
                "expected", expected, "value", value, "at", at);
    }
}
