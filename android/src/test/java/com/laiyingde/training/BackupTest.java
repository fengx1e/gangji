package com.laiyingde.training;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import static org.junit.Assert.*;

public class BackupTest {
    private static final long START = 1_800_000_000_000L;

    @Test public void optionalSetTimeMustBePositiveIntegralMilliseconds() throws Exception {
        Workout w = finished(START);
        w.find(1).put(3, 1);
        JSONObject mark = Wire.object("at", START);
        w.marks.put("1", mark);
        JSONObject file = Backup.build(new JSONObject(), new JSONArray(), List.of(w), new JSONObject(), START);
        assertEquals(2, file.getInt("version"));
        assertEquals(START, Backup.read(file, new HashSet<>(), new JSONArray()).history().get(0)
                .marks.getJSONObject("1").getLong("at"));
        for (Object bad : new Object[]{0,-1,3.5,"123",JSONObject.NULL,8_640_000_000_000_001L}) {
            mark.put("at", bad);
            assertEquals(1, Backup.read(file, new HashSet<>(), new JSONArray()).skipped());
        }
    }

    @Test public void rejectLegacyCustomEvenIfThereAreNoSessions() {
        JSONObject file = Wire.object("format", Backup.FORMAT, "version", 2,
                "personal", Wire.object("customExercises", new JSONArray().put(Wire.object("k", "cx_12345678"))));
        assertThrows(IllegalArgumentException.class, () -> Backup.read(file, new HashSet<>(), new JSONArray()));
    }

    @Test public void rejectUnconvertedTemplateBeforeImport() throws Exception {
        JSONObject plan = LegacyFixture.defaultTemplate();
        plan.getJSONArray("moves").getJSONObject(0).put("key", "barbell-bench-press");
        JSONObject file = Wire.object("format", Backup.FORMAT, "version", 2,
                "templates", new JSONArray().put(plan));
        assertThrows(IllegalArgumentException.class, () -> Backup.read(file, new HashSet<>(), new JSONArray()));
    }

    @Test public void migratedIdsDoNotDuplicatePlansOrLoseSessionLinks() throws Exception {
        JSONObject current = Templates.parse(LegacyFixture.defaultTemplate(), false);
        current.put("id", 42);
        current.getJSONArray("moves").getJSONObject(0).put("key", "lyd_0060");
        for (int version : new int[]{1, 2}) {
            String key = "lyd_0060";
            JSONObject old = new JSONObject(current.toString()).put("ref", 9);
            old.getJSONArray("moves").getJSONObject(0).put("key", key);
            JSONObject file = Wire.object("format", Backup.FORMAT, "version", version,
                    "templates", new JSONArray().put(old));
            Backup.Restore restored = Backup.read(file, new HashSet<>(), new JSONArray().put(current));
            assertEquals(0, restored.templates().size());
            assertEquals(Long.valueOf(42), restored.matched().get(9L));
            assertEquals(key, old.getJSONArray("moves").getJSONObject(0).getString("key"));
        }
    }

    @Test public void roundTripAddsOnlyMissingWorkoutsAndPlans() throws Exception {
        Workout first = new Workout(), second = finished(START + 86_400_000L);
        first.start(LegacyFixture.defaultTemplate(), START);
        assertEquals("ok", first.structure(Wire.object("action", "markSet", "id", 1, "type", "warmup")));
        first.end(START + 3_600_000L, true);
        JSONArray plans = new JSONArray().put(Templates.parse(LegacyFixture.defaultTemplate().put("name", "全身").put("restSeconds", 90), false));
        JSONObject file = Backup.build(Wire.object("version", "0.3.0"), plans, List.of(first, second),
                Wire.object("name", "A"), START);
        JSONObject parsed = new JSONObject(file.toString());
        assertEquals("laiyingde-backup", parsed.getString("format"));
        assertFalse(parsed.getJSONArray("templates").getJSONObject(0).has("id"));

        Set<String> sessions = new HashSet<>(Set.of(first.session));
        Backup.Restore restore = Backup.read(parsed, sessions, plans);
        assertEquals(1, restore.history().size());
        assertEquals(second.session, restore.history().get(0).session);
        assertEquals(0, restore.templates().size());
        assertEquals(0, restore.skipped());
        assertEquals("A", restore.personal().optString("name"));

        Backup.Restore fresh = Backup.read(parsed, new HashSet<>(), new JSONArray());
        assertEquals(2, fresh.history().size());
        assertEquals("warmup", fresh.history().get(0).typeOf(1));
        assertEquals(1, fresh.templates().size());
        assertEquals(0L, fresh.templates().get(0).optLong("id"));
    }

    @Test public void rejectsForeignFilesAndSkipsBrokenRecords() throws Exception {
        assertThrows(IllegalArgumentException.class, () -> Backup.read(new JSONObject("{}"), new HashSet<>(), new JSONArray()));
        assertThrows(IllegalArgumentException.class, () -> Backup.read(Wire.object("format", "laiyingde-backup", "version", 99),
                new HashSet<>(), new JSONArray()));

        JSONObject active = new Workout().json();
        JSONObject badWeight = finished(START).json();
        badWeight.getJSONArray("moves").getJSONObject(0).getJSONArray("sets").getJSONArray(0).put(1, 99_999);
        JSONObject badKey = finished(START + 1).json();
        badKey.getJSONArray("moves").getJSONObject(0).put("key", "../x");
        JSONObject good = finished(START + 2).json();
        good.put("templateId", 7).put("restUntil", START + 9);
        JSONObject file = Wire.object("format", "laiyingde-backup", "version", 1,
                "history", new JSONArray().put(active).put(badWeight).put(badKey).put("x").put(good).put(good),
                "templates", new JSONArray().put(Wire.object("name", "", "restSeconds", 90, "moves", new JSONArray())));
        Backup.Restore restore = Backup.read(file, new HashSet<>(), new JSONArray());
        assertEquals(1, restore.history().size());
        assertEquals(0, restore.history().get(0).templateId);
        assertEquals(0, restore.history().get(0).restUntil);
        assertEquals(5, restore.skipped());
        assertThrows(IllegalArgumentException.class, () -> Backup.read(file.put("format", "other-backup"), new HashSet<>(), new JSONArray()));
    }

    @Test public void bodyRecordsMergeByDayWithoutOverwriting() throws Exception {
        JSONArray mine = new JSONArray().put(Wire.object("day", "2026-01-01", "height", 175, "weight", 70));
        JSONArray incoming = new JSONArray()
                .put(Wire.object("day", "2026-01-01", "height", 180, "weight", 90))
                .put(Wire.object("day", "2026-02-01", "weight", 71.26, "bodyFat", 15, "waist", 80, "neck", 38))
                .put(Wire.object("day", "2026-03-01", "weight", 9999))
                .put(Wire.object("day", "bad", "weight", 70))
                .put(Wire.object("day", "2026-04-01"));
        assertEquals(1, BodyRecords.merge(mine, incoming));
        assertEquals(2, mine.length());
        assertEquals(70, mine.getJSONObject(0).getDouble("weight"), 0);
        JSONObject added = mine.getJSONObject(1);
        assertEquals(71.3, added.getDouble("weight"), 0.001);
        assertEquals(80, added.getDouble("waist"), 0);
        assertFalse(added.has("neck"));
    }

    @Test public void templatesCompareByContentNotId() throws Exception {
        JSONObject a = Templates.parse(LegacyFixture.defaultTemplate().put("name", "A").put("restSeconds", 90).put("id", 3), false);
        JSONObject b = Templates.parse(LegacyFixture.defaultTemplate().put("name", "A").put("restSeconds", 90).put("id", 9), false);
        assertTrue(Templates.same(a, b));
        assertFalse(Templates.same(a, Templates.parse(LegacyFixture.defaultTemplate().put("name", "A").put("restSeconds", 60), false)));
    }


    @Test public void restoreOnAnotherPhoneRelinksHistoryToItsPlans() throws Exception {
        JSONObject push = Templates.parse(LegacyFixture.defaultTemplate().put("name", "推").put("restSeconds", 90).put("id", 7), false);
        JSONObject pull = Templates.parse(LegacyFixture.defaultTemplate().put("name", "拉").put("restSeconds", 90).put("id", 8), false);
        Workout a = new Workout(), b = new Workout(), loose = finished(START + 9_000_000L);
        a.start(push, START); a.end(START + 3_600_000L, true);
        b.start(pull, START + 86_400_000L); b.end(START + 90_000_000L, true);
        loose.templateId = 42; // its plan was deleted before the backup
        JSONObject file = new JSONObject(Backup.build(Wire.object("version", "0.5.5"), new JSONArray().put(push).put(pull),
                List.of(a, b, loose), new JSONObject(), START).toString());
        assertEquals(7, file.getJSONArray("templates").getJSONObject(0).getLong("ref"));

        // New phone that already has 「拉」 under another id.
        JSONObject mine = Templates.parse(LegacyFixture.defaultTemplate().put("name", "拉").put("restSeconds", 90).put("id", 3), false);
        Backup.Restore restore = Backup.read(file, new HashSet<>(), new JSONArray().put(mine));
        assertEquals(1, restore.templates().size());
        assertEquals(0L, restore.templates().get(0).optLong("id"));
        assertFalse(restore.templates().get(0).has("ref"));
        for (Workout w : restore.history()) assertEquals(0, w.templateId);

        Map<String, Long> links = Backup.relink(restore, List.of(11L));
        assertEquals(Long.valueOf(11), links.get(a.session));
        assertEquals(Long.valueOf(3), links.get(b.session));
        assertFalse(links.containsKey(loose.session));

        // Older backups without refs restore as before: no links.
        JSONObject old = new JSONObject(file.toString());
        for (int i = 0; i < old.getJSONArray("templates").length(); i++) old.getJSONArray("templates").getJSONObject(i).remove("ref");
        Backup.Restore legacy = Backup.read(old, new HashSet<>(), new JSONArray());
        assertTrue(Backup.relink(legacy, List.of(1L, 2L)).isEmpty());
    }

    private static Workout finished(long start) {
        Workout state = new Workout();
        state.start(LegacyFixture.defaultTemplate(), start);
        state.end(start + 3_600_000L, true);
        return state;
    }

    @Test public void v2RoundTripPreservesMetaDistanceAndPrefsAndReadsV1() throws Exception {
        Workout w = new Workout();
        w.start(LegacyFixture.defaultTemplate(), START);
        String longKey = "lyd_c_aabbccddaabbccddaabbccddaabbccdd";
        assertEquals("ok", w.structure(Wire.object("action", "addMove", "key", longKey, "name", "跑步",
                "log", "distance_time", "sides", "both", "load", "none", "weight", 0, "reps", 1800, "distance", 5000, "sets", 1)));
        w.end(START + 3_600_000L, true);

        JSONArray plans = new JSONArray().put(Templates.parse(w.template().put("name", "综合"), false));
        JSONObject personal = Wire.object("name", "A", "exercisePrefs", Wire.object("lyd_0300", Wire.object("load", "total")));
        JSONObject file = Backup.build(Wire.object("version", "0.5.0"), plans, List.of(w), personal, START);
        assertEquals(2, file.getInt("version"));

        Backup.Restore fresh = Backup.read(new JSONObject(file.toString()), new HashSet<>(), new JSONArray());
        assertEquals(1, fresh.history().size());
        assertEquals(0, fresh.skipped());
        Workout restored = fresh.history().get(0);
        JSONObject run = restored.moves.getJSONObject(3);
        assertEquals(longKey, run.getString("key"));
        assertEquals("distance_time", run.getString("log"));
        assertEquals(1800, run.getJSONArray("sets").getJSONArray(0).getInt(2));
        assertEquals(5000, restored.distanceOf(run.getJSONArray("sets").getJSONArray(0).getInt(0)));
        assertEquals("total", fresh.personal().getJSONObject("exercisePrefs").getJSONObject("lyd_0300").getString("load"));

        // Rejects version > 2
        assertThrows(IllegalArgumentException.class, () -> Backup.read(Wire.object("format", "laiyingde-backup", "version", 3),
                new HashSet<>(), new JSONArray()));

        // PersonalData.mergeExercisePrefs merges missing valid prefs without overwriting existing
        JSONObject mine = Wire.object("lyd_0300", Wire.object("load", "per_hand"));
        JSONObject incoming = Wire.object(
                "lyd_0300", Wire.object("load", "total"),
                longKey, Wire.object("load", "one", "splitSides", true),
                "../bad", Wire.object("load", "total"),
                "ex_9999", Wire.object("load", "bogus"));
        assertEquals(1, PersonalData.mergeExercisePrefs(mine, incoming));
        assertEquals("per_hand", mine.getJSONObject("lyd_0300").getString("load"));
        assertEquals("one", mine.getJSONObject(longKey).getString("load"));
        assertTrue(mine.getJSONObject(longKey).getBoolean("splitSides"));
    }
}
