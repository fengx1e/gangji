package com.strengthvela.training;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertThrows;
import static org.junit.Assert.assertTrue;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import org.junit.Test;

import java.util.LinkedHashMap;
import java.util.Map;

/** Applying and undoing ChatGPT changes against an in-memory phone, with synthetic data only. */
public class GptChangesTest {
    private static final long NOW = 1_767_240_000_000L; // 2026-01-01 12:00 +08:00

    /** Stores in memory, mirroring WorkoutStore and PersonalData. */
    static class Phone implements GptChanges.Target {
        final Map<String, String> workouts = new LinkedHashMap<>();
        final Map<String, JSONObject> body = new LinkedHashMap<>();
        final Map<Long, JSONObject> plans = new LinkedHashMap<>();
        final Map<String, String> notes = new LinkedHashMap<>();
        long nextPlan = 1;

        @Override public Workout workout(String session) {
            try { return workouts.containsKey(session) ? Workout.read(new JSONObject(workouts.get(session))) : null; }
            catch (JSONException e) { throw new IllegalStateException(e); }
        }
        @Override public void putWorkout(Workout record) { workouts.put(record.session, record.json().toString()); }
        @Override public boolean deleteWorkout(String session) { return workouts.remove(session) != null; }
        @Override public JSONObject body(String day) throws JSONException {
            return body.containsKey(day) ? new JSONObject(body.get(day).toString()) : null;
        }
        @Override public void saveBody(String day, JSONObject values) throws JSONException {
            JSONObject entry = body.containsKey(day) ? body.get(day) : Wire.object("day", day);
            BodyRecords.apply(entry, values);
            if (BodyRecords.empty(entry)) body.remove(day); else body.put(day, entry);
        }
        @Override public void restoreBody(String day, JSONObject entry) { if (entry == null) body.remove(day); else body.put(day, entry); }
        @Override public JSONArray templates() {
            JSONArray list = new JSONArray();
            for (Map.Entry<Long, JSONObject> plan : plans.entrySet()) {
                JSONObject copy;
                try { copy = new JSONObject(plan.getValue().toString()); } catch (JSONException e) { throw new IllegalStateException(e); }
                Wire.put(copy, "id", plan.getKey());
                list.put(copy);
            }
            return new JSONArray(Templates.sorted(list));
        }
        @Override public long saveTemplate(JSONObject template) {
            long id = template.optLong("id") > 0 ? template.optLong("id") : nextPlan++;
            plans.put(id, template);
            return id;
        }
        @Override public void deleteTemplate(long id) { plans.remove(id); }
        @Override public void orderTemplates(java.util.List<Long> ids) {
            for (JSONObject plan : Templates.reorder(templates(), ids)) saveTemplate(plan);
        }
        java.util.List<String> order() {
            java.util.List<String> names = new java.util.ArrayList<>();
            JSONArray list = templates();
            for (int i = 0; i < list.length(); i++) names.add(list.optJSONObject(i).optString("name"));
            return names;
        }
        @Override public String note(String key) { return notes.getOrDefault(key, ""); }
        @Override public void pinNote(String key, String text) { if (text.isEmpty()) notes.remove(key); else notes.put(key, text); }
    }

    private static JSONObject op(String json) throws JSONException { return new JSONObject(json); }

    private static JSONObject added() throws JSONException {
        return op("{\"id\":\"c1\",\"type\":\"addWorkout\",\"workout\":{\"epoch\":\"e\",\"rev\":1,\"session\":\"gpt-1\",\"name\":\"推日\","
                + "\"startedAt\":1766226600000,\"endedAt\":1766229600000,\"restSeconds\":90,\"moves\":["
                + "{\"key\":\"ex_0025\",\"name\":\"杠铃卧推\",\"sets\":[[1,400,10,1],[2,625,5,1]]}],\"kept\":[],"
                + "\"marks\":{\"1\":{\"t\":\"warmup\"},\"2\":{\"rpe\":8.5},\"9\":{\"t\":\"drop\"}},\"notes\":{},\"nextId\":3}}");
    }

    @Test public void addsAWorkoutOnceAndUndoesIt() throws JSONException {
        Phone phone = new Phone();
        GptChanges.Applied first = GptChanges.apply(phone, added(), NOW);
        Workout record = phone.workout("gpt-1");
        assertNotNull(record);
        assertEquals("推日", record.name);
        assertEquals(2, record.moves.getJSONObject(0).getJSONArray("sets").length());
        assertEquals("warmup", record.typeOf(1));
        assertFalse("marks for missing rows are dropped", record.marks.has("9"));
        assertTrue(first.summary().startsWith("补录训练 · "));

        GptChanges.Applied again = GptChanges.apply(phone, added(), NOW);
        assertNull("a repeated change does nothing", again.undo());

        GptChanges.apply(phone, first.undo(), NOW);
        assertNull(phone.workout("gpt-1"));
    }

    @Test public void rejectsInvalidWorkouts() throws JSONException {
        Phone phone = new Phone();
        JSONObject future = added();
        future.getJSONObject("workout").put("startedAt", NOW + 3_600_000L).put("endedAt", NOW + 7_200_000L);
        assertThrows(IllegalArgumentException.class, () -> GptChanges.apply(phone, future, NOW));
        JSONObject heavy = added();
        heavy.getJSONObject("workout").getJSONArray("moves").getJSONObject(0).getJSONArray("sets").put(new JSONArray("[3,9000,1,1]"));
        assertThrows(IllegalArgumentException.class, () -> GptChanges.apply(phone, heavy, NOW));
        JSONObject foreign = added();
        foreign.getJSONObject("workout").put("session", "phone-session");
        assertThrows(IllegalArgumentException.class, () -> GptChanges.apply(phone, foreign, NOW));
        assertThrows(IllegalArgumentException.class, () -> GptChanges.apply(phone, op("{\"type\":\"wipeEverything\"}"), NOW));
        assertTrue(phone.workouts.isEmpty());
    }

    @Test public void editsAndDeletesWithUndo() throws JSONException {
        Phone phone = new Phone();
        GptChanges.apply(phone, added(), NOW);
        String before = phone.workouts.get("gpt-1");
        GptChanges.Applied edit = GptChanges.apply(phone, op("{\"type\":\"editWorkout\",\"session\":\"gpt-1\",\"name\":\"推日 A\","
                + "\"startedAt\":1766200000000,\"endedAt\":1766203600000,"
                + "\"moves\":[{\"key\":\"ex_0314\",\"name\":\"哑铃上斜卧推\",\"sets\":[[1,200,12,1]]}],\"marks\":{}}"), NOW);
        Workout edited = phone.workout("gpt-1");
        assertEquals("推日 A", edited.name);
        assertEquals(1_766_200_000_000L, edited.startedAt);
        assertEquals("ex_0314", edited.moves.getJSONObject(0).getString("key"));
        assertEquals("", edited.typeOf(1));

        GptChanges.apply(phone, edit.undo(), NOW);
        assertEquals(new JSONObject(before).toString(), new JSONObject(phone.workouts.get("gpt-1")).toString());

        GptChanges.Applied delete = GptChanges.apply(phone, op("{\"type\":\"deleteWorkout\",\"session\":\"gpt-1\"}"), NOW);
        assertNull(phone.workout("gpt-1"));
        GptChanges.apply(phone, delete.undo(), NOW);
        assertNotNull(phone.workout("gpt-1"));

        assertThrows(IllegalArgumentException.class,
                () -> GptChanges.apply(phone, op("{\"type\":\"editWorkout\",\"session\":\"missing\",\"name\":\"x\"}"), NOW));
        assertNull(GptChanges.apply(phone, op("{\"type\":\"deleteWorkout\",\"session\":\"missing\"}"), NOW).undo());
    }

    @Test public void bodyRecordsMergeAndRestoreExactly() throws JSONException {
        Phone phone = new Phone();
        phone.body.put("2025-12-20", op("{\"day\":\"2025-12-20\",\"height\":178,\"bodyFat\":18}"));
        GptChanges.Applied save = GptChanges.apply(phone,
                op("{\"type\":\"saveBody\",\"day\":\"2025-12-20\",\"values\":{\"weight\":72.46,\"bodyFat\":0}}"), NOW);
        JSONObject entry = phone.body.get("2025-12-20");
        assertEquals(72.5, entry.getDouble("weight"), 1e-6);
        assertEquals(178, entry.getDouble("height"), 1e-6);
        assertFalse(entry.has("bodyFat"));
        GptChanges.apply(phone, save.undo(), NOW);
        assertEquals(18, phone.body.get("2025-12-20").getDouble("bodyFat"), 1e-6);
        assertFalse(phone.body.get("2025-12-20").has("weight"));

        GptChanges.Applied fresh = GptChanges.apply(phone, op("{\"type\":\"saveBody\",\"day\":\"2025-12-21\",\"values\":{\"weight\":72}}"), NOW);
        GptChanges.apply(phone, fresh.undo(), NOW);
        assertFalse(phone.body.containsKey("2025-12-21"));

        GptChanges.Applied delete = GptChanges.apply(phone, op("{\"type\":\"deleteBody\",\"day\":\"2025-12-20\"}"), NOW);
        assertFalse(phone.body.containsKey("2025-12-20"));
        GptChanges.apply(phone, delete.undo(), NOW);
        assertTrue(phone.body.containsKey("2025-12-20"));

        assertThrows(IllegalArgumentException.class, () -> GptChanges.apply(phone,
                op("{\"type\":\"saveBody\",\"day\":\"2025-12-22\",\"values\":{\"weight\":3}}"), NOW));
        assertThrows(IllegalArgumentException.class, () -> GptChanges.apply(phone,
                op("{\"type\":\"saveBody\",\"day\":\"昨天\",\"values\":{\"weight\":70}}"), NOW));
    }

    @Test public void plansAreMatchedByNameAndKeepTheirId() throws JSONException {
        Phone phone = new Phone();
        String moves = "[{\"key\":\"ex_0025\",\"name\":\"杠铃卧推\",\"sets\":[[0,600,5,0,\"warmup\"],[0,800,5,0]]}]";
        GptChanges.Applied created = GptChanges.apply(phone, op("{\"type\":\"saveTemplate\",\"name\":\"推日\",\"restSeconds\":null,\"moves\":" + moves + "}"), NOW);
        assertEquals(1, phone.plans.size());
        assertEquals(90, phone.plans.get(1L).getInt("restSeconds"));
        assertEquals("warmup", phone.plans.get(1L).getJSONArray("moves").getJSONObject(0).getJSONArray("sets").getJSONArray(0).getString(4));

        GptChanges.Applied replaced = GptChanges.apply(phone, op("{\"type\":\"saveTemplate\",\"name\":\"推日\",\"restSeconds\":120,"
                + "\"moves\":[{\"key\":\"ex_0314\",\"name\":\"哑铃上斜卧推\",\"sets\":[[0,200,12,0]]}]}"), NOW);
        assertEquals(1, phone.plans.size());
        assertEquals(120, phone.plans.get(1L).getInt("restSeconds"));
        GptChanges.apply(phone, replaced.undo(), NOW);
        assertEquals(90, phone.plans.get(1L).getInt("restSeconds"));

        GptChanges.Applied deleted = GptChanges.apply(phone, op("{\"type\":\"deleteTemplate\",\"name\":\"推日\"}"), NOW);
        assertTrue(phone.plans.isEmpty());
        GptChanges.apply(phone, deleted.undo(), NOW);
        assertTrue(phone.plans.containsKey(1L));
        GptChanges.apply(phone, created.undo(), NOW);
        assertTrue(phone.plans.isEmpty());
    }

    @Test public void exercisesOutsideTheCatalogKeepTheirKeyAndName() throws JSONException {
        Phone phone = new Phone();
        JSONObject custom = added();
        custom.getJSONObject("workout").getJSONArray("moves").put(new JSONObject(
                "{\"key\":\"lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d\",\"name\":\"绳索单边侧拉_手扶\",\"sets\":[[3,50,15,1]]}"));
        GptChanges.apply(phone, custom, NOW);
        JSONObject move = phone.workout("gpt-1").moves.getJSONObject(1);
        assertEquals("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d", move.getString("key"));
        assertEquals("绳索单边侧拉_手扶", move.getString("name"));

        GptChanges.apply(phone, op("{\"type\":\"saveTemplate\",\"name\":\"肩日\",\"restSeconds\":null,"
                + "\"moves\":[{\"key\":\"lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d\",\"name\":\"绳索单边侧拉_手扶\",\"sets\":[[0,50,15,0]]}]}"), NOW);
        assertEquals("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d", phone.plans.get(1L).getJSONArray("moves").getJSONObject(0).getString("key"));
    }

    private static String plan(String name, String key, String label) {
        return "{\"type\":\"saveTemplate\",\"name\":\"" + name + "\",\"restSeconds\":null,\"moves\":[{\"key\":\"" + key
                + "\",\"name\":\"" + label + "\",\"sets\":[[0,600,8,0]]}]}";
    }

    @Test public void failedReportRetriesStayBoundedAndKeepConcurrentUndo() throws JSONException {
        JSONArray stored = new JSONArray();
        for (int retry = 0; retry < 5; retry++) {
            for (int i = 0; i < 75; i++) stored.put(Wire.object("id", "op-" + i, "status", "applied"));
        }
        JSONArray sent = GptChanges.compactReports(stored, 60);
        assertEquals(60, sent.length());
        stored.put(Wire.object("id", "op-0", "status", "undone"));
        JSONArray kept = GptChanges.unreported(stored, sent);
        assertEquals(16, kept.length());
        assertEquals("undone", kept.getJSONObject(0).getString("status"));
        assertEquals("op-60", kept.getJSONObject(1).getString("id"));
        assertEquals(0, GptChanges.unreported(stored, GptChanges.compactReports(stored, 100)).length());
    }

    @Test public void remoteUndoChecksPostImageAndReportsOnce() throws JSONException {
        Phone phone = new Phone();
        JSONObject save = op(plan("A", "ex_0025", "卧推"));
        save.put("cycle", Wire.object("since", NOW, "weeks", new JSONArray().put(Wire.object("name","恢复","load",65,"rpe",7.5))));
        JSONObject undo = GptChanges.apply(phone,save,NOW).undo();
        JSONArray log = new JSONArray().put(Wire.object("id","x","status","applied","undo",undo,
                "after",GptChanges.fingerprint(phone,undo)));
        JSONArray reports = new JSONArray();
        assertEquals(7.5,phone.plans.get(1L).getJSONObject("cycle").getJSONArray("weeks").getJSONObject(0).getDouble("rpe"),0);
        JSONObject clear = Wire.object("type","saveTemplate","name","A","cycle",JSONObject.NULL);
        JSONObject restore = GptChanges.apply(phone,clear,NOW).undo();
        assertFalse(phone.plans.get(1L).has("cycle"));
        assertThrows(IllegalArgumentException.class, () -> GptChanges.remoteUndo(phone,"x",log,reports,NOW));
        GptChanges.apply(phone,restore,NOW);
        GptChanges.remoteUndo(phone,"x",log,reports,NOW);
        assertTrue(phone.plans.isEmpty());
        assertEquals("undone", reports.getJSONObject(0).getString("status"));
        assertThrows(IllegalArgumentException.class, () -> GptChanges.remoteUndo(phone,"x",log,reports,NOW));
    }

    @Test public void oldPlanEditsKeepCycleAndGoals() throws JSONException {
        Phone phone = new Phone();
        JSONObject save = op(plan("A", "ex_0025", "卧推"));
        GptChanges.apply(phone, save, NOW);
        JSONObject plan = phone.plans.get(1L);
        plan.put("cycle", Wire.object("since", NOW, "weeks", new JSONArray().put(Wire.object("name","低量","load",70))));
        JSONObject move = plan.getJSONArray("moves").getJSONObject(0);
        move.put("rule", "hold");
        PlanSet.targets(move.getJSONArray("sets").getJSONArray(0), Wire.object("pct", 80));
        GptChanges.apply(phone, op(plan("A", "ex_0025", "卧推")), NOW);
        JSONObject result = phone.plans.get(1L);
        assertEquals(NOW, result.getJSONObject("cycle").getLong("since"));
        JSONObject updated = result.getJSONArray("moves").getJSONObject(0);
        assertEquals("hold", updated.getString("rule"));
        assertEquals(80, updated.getJSONArray("sets").getJSONArray(0).getJSONObject(7).getInt("pct"));
    }

    @Test public void plansAreRenamedAndReorderedWithUndo() throws JSONException {
        Phone phone = new Phone();
        GptChanges.apply(phone, op(plan("推日", "ex_0025", "杠铃卧推")), NOW);
        GptChanges.apply(phone, op(plan("拉日", "ex_0026", "杠铃划船")), NOW);
        GptChanges.apply(phone, op(plan("腿日", "ex_0027", "杠铃深蹲")), NOW);
        assertEquals(java.util.List.of("推日", "拉日", "腿日"), phone.order());

        GptChanges.Applied ordered = GptChanges.apply(phone, op("{\"type\":\"orderTemplates\",\"names\":[\"腿日\",\"不存在\",\"推日\"]}"), NOW);
        assertEquals("named plans first, the rest after", java.util.List.of("腿日", "推日", "拉日"), phone.order());

        // Renaming or changing rest without moves keeps the exercises and the plan's place.
        GptChanges.Applied renamed = GptChanges.apply(phone, op("{\"type\":\"saveTemplate\",\"name\":\"推日\",\"newName\":\"胸日\",\"restSeconds\":120,\"moves\":null}"), NOW);
        assertEquals("修改计划 · 推日 → 胸日", renamed.summary());
        assertEquals(java.util.List.of("腿日", "胸日", "拉日"), phone.order());
        JSONObject chest = phone.plans.get(1L);
        assertEquals(120, chest.getInt("restSeconds"));
        assertEquals("ex_0025", chest.getJSONArray("moves").getJSONObject(0).getString("key"));
        // Replacing the exercises (for example in a new order) also keeps the place.
        GptChanges.apply(phone, op(plan("胸日", "ex_0314", "哑铃上斜卧推")), NOW);
        assertEquals(java.util.List.of("腿日", "胸日", "拉日"), phone.order());

        assertThrows(IllegalArgumentException.class, () -> GptChanges.apply(phone,
                op("{\"type\":\"saveTemplate\",\"name\":\"胸日\",\"newName\":\"拉日\",\"restSeconds\":null,\"moves\":null}"), NOW));
        assertThrows(IllegalArgumentException.class, () -> GptChanges.apply(phone,
                op("{\"type\":\"saveTemplate\",\"name\":\"肩日\",\"restSeconds\":null,\"moves\":null}"), NOW));

        GptChanges.apply(phone, renamed.undo(), NOW);
        assertEquals(java.util.List.of("腿日", "推日", "拉日"), phone.order());
        assertEquals(90, phone.plans.get(1L).getInt("restSeconds"));
        GptChanges.apply(phone, ordered.undo(), NOW);
        assertEquals(java.util.List.of("推日", "拉日", "腿日"), phone.order());
    }

    @Test public void pinnedNotesUndoToThePreviousText() throws JSONException {
        Phone phone = new Phone();
        phone.notes.put("ex_0025", "旧备注");
        GptChanges.Applied pin = GptChanges.apply(phone, op("{\"type\":\"pinNote\",\"key\":\"ex_0025\",\"name\":\"杠铃卧推\",\"text\":\"收紧肩胛\"}"), NOW);
        assertEquals("收紧肩胛", phone.notes.get("ex_0025"));
        assertEquals("置顶备注 · 杠铃卧推", pin.summary());
        GptChanges.apply(phone, pin.undo(), NOW);
        assertEquals("旧备注", phone.notes.get("ex_0025"));
    }

    @Test public void supportsV2LoggingFieldsDistanceAndLongKeys() throws JSONException {
        Phone phone = new Phone();
        String longKey = "single-leg-dumbbell-romanian-deadlift-elevated";
        JSONObject add = op("{\"id\":\"c2\",\"type\":\"addWorkout\",\"workout\":{\"epoch\":\"e\",\"rev\":1,\"session\":\"gpt-v2\",\"name\":\"有氧\","
                + "\"startedAt\":1766226600000,\"endedAt\":1766229600000,\"restSeconds\":60,\"moves\":["
                + "{\"key\":\"" + longKey + "\",\"name\":\"跑步机跑步\",\"log\":\"distance_time\",\"sides\":\"both\",\"load\":\"none\","
                + "\"sets\":[[1,0,1800,1]]}],\"kept\":[],\"marks\":{\"1\":{\"d\":5000}},\"notes\":{},\"nextId\":2}}");
        GptChanges.Applied applied = GptChanges.apply(phone, add, NOW);
        Workout saved = phone.workout("gpt-v2");
        assertNotNull(saved);
        assertEquals("distance_time", saved.moves.getJSONObject(0).getString("log"));
        assertEquals(1800, saved.moves.getJSONObject(0).getJSONArray("sets").getJSONArray(0).getInt(2));
        assertEquals(5000, saved.distanceOf(1));

        GptChanges.Applied tpl = GptChanges.apply(phone, op("{\"type\":\"saveTemplate\",\"name\":\"跑步计划\",\"restSeconds\":60,\"moves\":["
                + "{\"key\":\"" + longKey + "\",\"name\":\"跑步机跑步\",\"log\":\"distance_time\",\"sides\":\"both\",\"load\":\"none\","
                + "\"sets\":[[0,0,1800,0,\"\",5000]]}]}"), NOW);
        JSONObject savedTpl = phone.templates().getJSONObject(0);
        assertEquals("distance_time", savedTpl.getJSONArray("moves").getJSONObject(0).getString("log"));
        assertEquals(5000, savedTpl.getJSONArray("moves").getJSONObject(0).getJSONArray("sets").getJSONArray(0).getInt(5));

        GptChanges.apply(phone, applied.undo(), NOW);
        assertNull(phone.workout("gpt-v2"));
        GptChanges.apply(phone, tpl.undo(), NOW);
        assertEquals(0, phone.templates().length());
    }
}
