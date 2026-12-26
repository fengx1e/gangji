package com.laiyingde.training;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import java.nio.charset.StandardCharsets;
import java.util.List;

import static org.junit.Assert.*;

public class WorkoutTest {
    @Test public void splitTemplateAndWatchPreserveSideTiming() throws Exception {
        JSONObject move = Wire.object("key","row","name","单臂划船","sides","single",
                "sets",new JSONArray("[[0,100,10,0,\"\",0,\"L\"],[0,120,8,0,\"\",0,\"R\"]]"));
        Workout w = new Workout();
        w.start(Wire.object("name","训练","restSeconds",90,"moves",new JSONArray().put(move)),START);
        JSONObject hints = w.wire().getJSONObject("restHints");
        assertEquals("L", hints.getString("1"));
        assertEquals("R", hints.getString("2"));
        assertEquals(Workout.OK, w.apply(Wire.object("op","done","i",1,"value",1,"expected",0,
                "epoch",w.epoch,"session",w.session), START + 10));
        assertEquals(0, w.restUntil);
        Workout next = new Workout();
        next.start(Templates.parse(w.template(),false), START + 100);
        assertEquals("L", next.sideOf(1));
        assertEquals("R", next.sideOf(2));
        assertEquals(120, next.find(2).getInt(1));
        assertEquals(Workout.INVALID, next.structure(Wire.object("action","splitSides","index",0,"enabled",false)));
        assertEquals(Workout.OK, next.structure(Wire.object("action","addSet","index",0)));
        assertEquals(100, next.find(3).getInt(1));
        assertEquals(120, next.find(4).getInt(1));
    }

    @Test public void nextTimedSetHasDurationNotReps() {
        Workout w = new Workout();
        JSONObject move = Wire.object("key","plank","name","平板支撑","log","time",
                "sets",new JSONArray().put(Workout.set(0,0,60,0)));
        w.start(Wire.object("moves",new JSONArray().put(move)),START);
        assertEquals("第 1 组 · 1:00",RestSnapshot.next(w).nextDetail());
    }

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

    @Test public void setsRecordedOutOfReachSurviveAPhonePause() {
        Workout state = started();
        int first = state.selected;
        assertEquals("ok", state.structure(Wire.object("action", "pause", "rev", state.rev), START + 60_000));

        // Recorded before the pause, delivered during it: weight, reps and completion all count.
        assertEquals("ok", state.apply(late(edit(state, "weight", first, 400, 450, START + 30_000)), START + 90_000));
        assertEquals("ok", state.apply(late(edit(state, "reps", first, 10, 8, START + 31_000)), START + 90_000));
        assertEquals("ok", state.apply(late(edit(state, "done", first, 0, 1, START + 32_000)), START + 90_000));
        assertEquals(450, state.find(first).optInt(1));
        assertEquals(8, state.find(first).optInt(2));
        assertEquals(1, state.find(first).optInt(3));
        int second = state.selected;
        assertNotEquals(first, second);

        // The watch had not heard of the pause yet. The set counts, the pause goes on and no rest starts.
        assertEquals("ok", state.apply(late(edit(state, "done", second, 0, 1, START + 80_000)), START + 90_000));
        assertEquals(START + 60_000, state.pausedAt);
        assertEquals(0, state.restUntil);

        assertEquals("ok", state.structure(Wire.object("action", "pause", "rev", state.rev), START + 120_000));
        assertEquals(60_000, state.pausedMs);
        assertEquals(0, state.restUntil);
    }

    @Test public void pauseStillBlocksPhoneEditsRestAndStaleWatchValues() {
        Workout state = started();
        int first = state.selected;
        assertEquals("ok", state.apply(edit(state, "weight", first, 400, 420, START), START));
        assertEquals("ok", state.structure(Wire.object("action", "pause", "rev", state.rev), START + 60_000));
        long rev = state.rev;
        assertEquals("conflict", state.apply(edit(state, "done", first, 0, 1, START + 61_000), START + 61_000));
        assertEquals("conflict", state.apply(late(edit(state, "weight", first, 400, 450, START + 30_000)), START + 61_000));
        assertEquals("conflict", state.apply(late(Wire.object("epoch", state.epoch, "session", state.session,
                "op", "rest", "value", 10, "token", 101L, "at", START + 30_000)), START + 61_000));
        assertEquals(rev, state.rev);
        assertEquals(420, state.find(first).optInt(1));
        assertEquals("ok", state.apply(late(Wire.object("epoch", state.epoch, "session", state.session,
                "op", "finish", "value", 1, "at", START + 62_000)), START + 62_000));
        assertFalse(state.active());
    }

    @Test public void tapsArrivingAfterThePhoneSavedJoinTheFinishedWorkout() throws Exception {
        Workout state = started();
        int first = state.selected;
        state.end(START + 60_000, true);
        long rev = state.rev;

        assertEquals("ok", state.applyLate(late(edit(state, "weight", first, 400, 450, START + 30_000)), START + 90_000));
        assertEquals("ok", state.applyLate(late(edit(state, "done", first, 0, 1, START + 80_000)), START + 90_000));
        assertEquals(450, state.find(first).optInt(1));
        assertEquals(1, state.find(first).optInt(3));
        assertEquals(rev + 2, state.rev);
        // It stays finished at the same time, without a rest.
        assertEquals(START + 60_000, state.endedAt);
        assertFalse(state.active());
        assertEquals(0, state.restUntil);

        // A value changed on the phone wins, as it does during the workout.
        assertEquals("conflict", state.applyLate(late(edit(state, "weight", first, 400, 500, START + 30_000)), START + 90_000));
        JSONObject finish = late(Wire.object("epoch", state.epoch, "session", state.session, "op", "finish",
                "value", 0, "at", START + 85_000));
        assertEquals("a late discard never removes a saved record", "closed", state.applyLate(finish, START + 90_000));
        Wire.put(finish, "value", 1);
        assertEquals("ok", state.applyLate(finish, START + 90_000));
        assertEquals("closed", state.applyLate(late(edit(state, "reps", first, 10, 8, START)).put("session", "other"), START + 90_000));
        assertEquals(rev + 2, state.rev);
        assertEquals(START + 60_000, state.endedAt);
        assertEquals("closed", started().applyLate(late(edit(started(), "done", 1, 0, 1, START)), START));
    }

    private static JSONObject late(JSONObject event) {
        Wire.put(event, "client", "watch-test-1");
        return event;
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
        state.start(LegacyFixture.defaultTemplate(), START + 5_000);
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

        state.start(LegacyFixture.defaultTemplate(), START + 7_000);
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

    @Test public void completionTimesSurviveEditsButNeverReachWatchOrPlans() throws Exception {
        Workout w = started();
        for (int id = 1; id <= 3; id++)
            assertEquals("ok", w.apply(edit(w,"done",id,0,1,START + id * 1000), START + 4000));
        assertEquals("ok", w.apply(edit(w,"done",2,1,0,START + 5000), START + 5000));
        assertFalse(w.marks.has("2")); // not the set currently resting
        assertEquals("ok", w.apply(edit(w,"done",2,0,1,START + 6000), START + 6500));
        assertEquals("ok", w.apply(edit(w,"done",2,0,1,START + 7000), START + 7000));
        assertEquals("ok", w.structure(Wire.object("action","markSet","id",2,"rpe",8.5)));
        assertEquals(START + 1000, w.marks.getJSONObject("1").getLong("at"));
        assertEquals(START + 6000, w.marks.getJSONObject("2").getLong("at"));
        assertEquals(START + 3000, w.marks.getJSONObject("3").getLong("at"));
        assertEquals("ok", w.apply(edit(w,"done",3,1,0,START + 8000), START + 8000));
        assertFalse(w.marks.has("3"));
        assertFalse(w.wire().has("marks"));
        assertEquals(4, w.find(2).length());
        assertFalse(w.template().toString().contains("\"at\""));
        w.end(START + 9000, true);
        w = Workout.read(new JSONObject(w.json().toString()));
        w.editFinished(w.moves, Wire.object("2", Wire.object("rpe",9)), w.notes);
        assertEquals(START + 6000, w.marks.getJSONObject("2").getLong("at"));
        assertEquals(START + 1000, w.marks.getJSONObject("1").getLong("at"));
        w.find(2).put(3, 0);
        w.editFinished(w.moves, w.marks, w.notes);
        assertFalse(w.marks.getJSONObject("2").has("at"));
        assertEquals(9, w.marks.getJSONObject("2").getInt("rpe"));
    }

    private static Workout started() {
        Workout state = new Workout();
        state.start(LegacyFixture.defaultTemplate(), START);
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

    @Test public void timedAndDistanceSetsValidateExtendedBoundsAndTemplateRoundTrip() throws Exception {
        Workout state = started();
        String longKey = "single-leg-dumbbell-romanian-deadlift-elevated";
        assertEquals("ok", state.structure(Wire.object("action", "addMove", "key", longKey, "name", "跑步机跑步",
                "log", "distance_time", "sides", "both", "load", "none", "weight", 0, "reps", 1800, "distance", 5000, "sets", 2)));
        JSONObject run = state.moves.getJSONObject(3);
        assertEquals("distance_time", run.getString("log"));
        int runSet1 = run.getJSONArray("sets").getJSONArray(0).getInt(0);
        assertEquals(5000, state.distanceOf(runSet1));

        // Timed move accepts up to 86400s, while standard weight_reps still rejects 1000 reps
        assertEquals("ok", state.apply(edit(state, "reps", runSet1, 1800, 3600, START + 1000), START + 1000));
        assertEquals("invalid", state.apply(edit(state, "reps", runSet1, 3600, 90000, START + 1000), START + 1000));
        int benchSet1 = state.moves.getJSONObject(0).getJSONArray("sets").getJSONArray(0).getInt(0);
        assertEquals("invalid", state.apply(edit(state, "reps", benchSet1, 10, 1000, START + 1000), START + 1000));

        // markSet updates distance without dropping existing type/rpe
        assertEquals("ok", state.structure(Wire.object("action", "markSet", "id", runSet1, "type", "drop")));
        assertEquals("ok", state.structure(Wire.object("action", "markSet", "id", runSet1, "d", 6200)));
        assertEquals("drop", state.typeOf(runSet1));
        assertEquals(6200, state.distanceOf(runSet1));

        // addSet copies last distance
        assertEquals("ok", state.structure(Wire.object("action", "addSet", "index", 3)));
        int runSet3 = state.moves.getJSONObject(3).getJSONArray("sets").getJSONArray(2).getInt(0);
        assertEquals(5000, state.distanceOf(runSet3));

        // template() preserves log/sides/load and col 6 distance, and start() unpacks them back into marks
        JSONObject tpl = Templates.parse(state.template(), false);
        JSONObject tplRun = tpl.getJSONArray("moves").getJSONObject(3);
        assertEquals("distance_time", tplRun.getString("log"));
        assertEquals(6200, tplRun.getJSONArray("sets").getJSONArray(0).getInt(5));

        Workout next = new Workout();
        next.start(tpl, START + 5000);
        JSONObject nextRun = next.moves.getJSONObject(3);
        assertEquals("distance_time", nextRun.getString("log"));
        int nextRunSet1 = nextRun.getJSONArray("sets").getJSONArray(0).getInt(0);
        assertEquals(6200, next.distanceOf(nextRunSet1));
        assertEquals("drop", next.typeOf(nextRunSet1));
        assertEquals(4, nextRun.getJSONArray("sets").getJSONArray(0).length());
    }

    @Test public void wireProjectsWatchSafeFourIntRowsAndGuardsPhoneOnlyMetrics() throws Exception {
        Workout state = started();
        assertEquals("ok", state.structure(Wire.object("action", "addMove", "key", "ex_0001", "name", "跑步机跑步",
                "log", "distance_time", "sides", "both", "load", "none", "weight", 0, "reps", 1800, "distance", 5000, "sets", 1)));
        assertEquals("ok", state.structure(Wire.object("action", "addMove", "key", "ex_0002", "name", "辅助引体向上",
                "log", "assisted_reps", "sides", "both", "load", "assist", "weight", 200, "reps", 10, "sets", 1)));

        JSONObject wire = state.wire();
        assertFalse(wire.has("marks"));
        JSONArray wireMoves = wire.getJSONArray("moves");
        JSONObject wireRun = wireMoves.getJSONObject(3);
        assertTrue(wireRun.getString("name").endsWith("（手机记）"));
        assertEquals(4, wireRun.getJSONArray("sets").getJSONArray(0).length());
        assertEquals(999, wireRun.getJSONArray("sets").getJSONArray(0).getInt(2));
        assertTrue(wireMoves.getJSONObject(4).getString("name").endsWith("（辅助kg）"));
        // Optional display metadata: the unclamped seconds and metres, only for phone-recorded moves
        assertEquals("distance_time", wireRun.getString("metric"));
        JSONObject amounts = wire.getJSONObject("amounts");
        assertEquals(1, amounts.length());
        JSONArray amount = amounts.getJSONArray(wireRun.getJSONArray("sets").getJSONArray(0).getString(0));
        assertEquals(1800, amount.getInt(0));
        assertEquals(5000, amount.getInt(1));
        assertFalse(wireMoves.getJSONObject(0).has("metric"));
        assertFalse(wireMoves.getJSONObject(4).has("metric"));
        assertFalse(started().wire().has("amounts"));

        // Phone json() remains unmodified with full seconds and clean name
        JSONObject fullRun = state.json().getJSONArray("moves").getJSONObject(3);
        assertEquals("跑步机跑步", fullRun.getString("name"));
        assertEquals(1800, fullRun.getJSONArray("sets").getJSONArray(0).getInt(2));

        // Watch edit to weight/reps on distance_time is rejected, while done is allowed
        int runId = fullRun.getJSONArray("sets").getJSONArray(0).getInt(0);
        JSONObject watchReps = edit(state, "reps", runId, 1800, 900, START + 2000).put("client", "watch-123456");
        assertEquals("conflict", state.apply(watchReps, START + 2000));
        JSONObject watchDone = edit(state, "done", runId, 0, 1, START + 2500).put("client", "watch-123456");
        assertEquals("ok", state.apply(watchDone, START + 2500));
    }

    @Test public void splitSidesSkipsRestBetweenLeftAndRight() throws Exception {
        Workout state = started();
        int s1 = state.moves.getJSONObject(0).getJSONArray("sets").getJSONArray(0).getInt(0);
        int s2 = state.moves.getJSONObject(0).getJSONArray("sets").getJSONArray(1).getInt(0);
        assertEquals("ok", state.structure(Wire.object("action", "markSet", "id", s1, "side", "L")));
        assertEquals("ok", state.structure(Wire.object("action", "markSet", "id", s2, "side", "R")));

        assertEquals("ok", state.apply(edit(state, "done", s1, 0, 1, START + 1000), START + 1000));
        assertEquals(s2, state.selected);
        assertEquals(0, state.restUntil);

        assertEquals("ok", state.apply(edit(state, "done", s2, 0, 1, START + 2000), START + 2000));
        assertTrue(state.restUntil > START + 2000);
    }

    @Test public void splitSidesActionTogglesAndPairsSets() throws Exception {
        Workout state = started();
        // Add a single-side move already split
        assertEquals("ok", state.structure(Wire.object("action", "addMove", "key", "dumbbell-single-arm-row",
                "name", "单臂哑铃划船", "sides", "single", "load", "one", "weight", 200, "reps", 10, "sets", 2, "splitSides", true)));
        JSONArray rows = state.moves.getJSONObject(3).getJSONArray("sets");
        assertEquals(4, rows.length());
        assertEquals("L", state.sideOf(rows.getJSONArray(0).getInt(0)));
        assertEquals("R", state.sideOf(rows.getJSONArray(1).getInt(0)));
        assertEquals("L", state.sideOf(rows.getJSONArray(2).getInt(0)));
        assertEquals("R", state.sideOf(rows.getJSONArray(3).getInt(0)));

        // addSet on a split move adds a matched L/R pair
        assertEquals("ok", state.structure(Wire.object("action", "addSet", "index", 3)));
        rows = state.moves.getJSONObject(3).getJSONArray("sets");
        assertEquals(6, rows.length());
        assertEquals("L", state.sideOf(rows.getJSONArray(4).getInt(0)));
        assertEquals("R", state.sideOf(rows.getJSONArray(5).getInt(0)));

        // Complete first pair, then turn splitSides OFF: completed pair stays, incomplete pairs collapse
        assertEquals("ok", state.apply(edit(state, "done", rows.getJSONArray(0).getInt(0), 0, 1, START + 1000), START + 1000));
        assertEquals("ok", state.apply(edit(state, "done", rows.getJSONArray(1).getInt(0), 0, 1, START + 2000), START + 2000));
        assertEquals("ok", state.structure(Wire.object("action", "splitSides", "index", 3, "enabled", false)));
        rows = state.moves.getJSONObject(3).getJSONArray("sets");
        assertEquals(4, rows.length()); // 2 completed L/R + 2 collapsed unsplit
        assertEquals("L", state.sideOf(rows.getJSONArray(0).getInt(0)));
        assertEquals("R", state.sideOf(rows.getJSONArray(1).getInt(0)));
        assertEquals("", state.sideOf(rows.getJSONArray(2).getInt(0)));
        assertEquals("", state.sideOf(rows.getJSONArray(3).getInt(0)));

        // Turn splitSides ON again: incomplete sets expand back into L/R pairs
        assertEquals("ok", state.structure(Wire.object("action", "splitSides", "index", 3, "enabled", true)));
        rows = state.moves.getJSONObject(3).getJSONArray("sets");
        assertEquals(6, rows.length());
        assertEquals("L", state.sideOf(rows.getJSONArray(2).getInt(0)));
        assertEquals("R", state.sideOf(rows.getJSONArray(3).getInt(0)));
    }
}
