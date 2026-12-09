package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

import static org.junit.Assert.*;

public class BackupTest {
    private static final long START = 1_800_000_000_000L;

    @Test public void roundTripAddsOnlyMissingWorkoutsAndPlans() throws Exception {
        Workout first = new Workout(), second = finished(START + 86_400_000L);
        first.start(Workout.defaultTemplate(), START);
        assertEquals("ok", first.structure(Wire.object("action", "markSet", "id", 1, "type", "warmup")));
        first.end(START + 3_600_000L, true);
        JSONArray plans = new JSONArray().put(Templates.parse(Workout.defaultTemplate().put("name", "全身").put("restSeconds", 90), false));
        JSONObject file = Backup.build(Wire.object("version", "0.3.0"), plans, List.of(first, second),
                Wire.object("name", "A"), START);
        JSONObject parsed = new JSONObject(file.toString());
        assertEquals("gangji-backup", parsed.getString("format"));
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
        assertThrows(IllegalArgumentException.class, () -> Backup.read(Wire.object("format", "gangji-backup", "version", 99),
                new HashSet<>(), new JSONArray()));

        JSONObject active = new Workout().json();
        JSONObject badWeight = finished(START).json();
        badWeight.getJSONArray("moves").getJSONObject(0).getJSONArray("sets").getJSONArray(0).put(1, 99_999);
        JSONObject badKey = finished(START + 1).json();
        badKey.getJSONArray("moves").getJSONObject(0).put("key", "../x");
        JSONObject good = finished(START + 2).json();
        good.put("templateId", 7).put("restUntil", START + 9);
        JSONObject file = Wire.object("format", "gangji-backup", "version", 1,
                "history", new JSONArray().put(active).put(badWeight).put(badKey).put("x").put(good).put(good),
                "templates", new JSONArray().put(Wire.object("name", "", "restSeconds", 90, "moves", new JSONArray())));
        Backup.Restore restore = Backup.read(file, new HashSet<>(), new JSONArray());
        assertEquals(1, restore.history().size());
        assertEquals(0, restore.history().get(0).templateId);
        assertEquals(0, restore.history().get(0).restUntil);
        assertEquals(5, restore.skipped());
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
        JSONObject a = Templates.parse(Workout.defaultTemplate().put("name", "A").put("restSeconds", 90).put("id", 3), false);
        JSONObject b = Templates.parse(Workout.defaultTemplate().put("name", "A").put("restSeconds", 90).put("id", 9), false);
        assertTrue(Templates.same(a, b));
        assertFalse(Templates.same(a, Templates.parse(Workout.defaultTemplate().put("name", "A").put("restSeconds", 60), false)));
    }

    private static Workout finished(long start) {
        Workout state = new Workout();
        state.start(Workout.defaultTemplate(), start);
        state.end(start + 3_600_000L, true);
        return state;
    }
}
