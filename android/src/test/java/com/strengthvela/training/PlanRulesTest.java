package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import static org.junit.Assert.*;

/** Move rules, weekly RPE and the plans the watch receives for this week. */
public class PlanRulesTest {
    private static JSONObject plan(String rule) throws Exception {
        JSONObject move = Wire.object("key", "barbell-squat", "name", "杠铃深蹲", "sets", new JSONArray("[[0,1000,5,0]]"));
        if (rule != null) move.put("rule", rule);
        return Wire.object("id", 4, "name", "力量", "restSeconds", 180, "moves", new JSONArray().put(move));
    }

    @Test public void validRulesAreKeptAndOthersDropped() throws Exception {
        for (String rule : new String[]{"hold", "linear:2.5:3:10", "double:5:1:30", "linear:0.25:5:5"})
            assertEquals(rule, Templates.parse(plan(rule), false).getJSONArray("moves").getJSONObject(0).getString("rule"));
        for (String rule : new String[]{"", "auto", "linear:0:3:10", "linear:2.5:6:10", "double:2.5:3:40", "linear:2.5:3:10;x"})
            assertFalse(rule, Templates.parse(plan(rule), false).getJSONArray("moves").getJSONObject(0).has("rule"));
        // A workout started from the plan carries the rule, so saving it back to the plan keeps it.
        Workout w = new Workout();
        w.start(Templates.parse(plan("linear:2.5:3:10"), false), 1);
        assertEquals("linear:2.5:3:10", w.moves.getJSONObject(0).getString("rule"));
    }

    @Test public void cycleWeeksMayCarryATargetRpe() throws Exception {
        JSONObject p = plan(null).put("cycle", new JSONObject("{\"since\":1,\"weeks\":[{\"name\":\"积累\",\"load\":100,\"sets\":0,\"rpe\":7.5},{\"name\":\"减载\",\"load\":60,\"sets\":-1}]}"));
        JSONArray weeks = Templates.parse(p, false).getJSONObject("cycle").getJSONArray("weeks");
        assertEquals(7.5, weeks.getJSONObject(0).getDouble("rpe"), 0);
        assertFalse(weeks.getJSONObject(1).has("rpe"));
        for (double bad : new double[]{5.5, 10.5, 7.3}) {
            p.getJSONObject("cycle").getJSONArray("weeks").getJSONObject(0).put("rpe", bad);
            try { Templates.parse(p, false); fail("rpe " + bad); } catch (IllegalArgumentException expected) { /* refused */ }
        }
    }

    @Test public void theWatchGetsThisWeeksPreparedPlanWhileItsDatesHold() throws Exception {
        JSONArray templates = new JSONArray().put(plan(null));
        JSONObject prepared = new JSONObject("{\"plans\":[" +
                "{\"id\":4,\"from\":1000,\"until\":2000,\"moves\":[{\"key\":\"barbell-squat\",\"name\":\"杠铃深蹲\",\"sets\":[[0,1050,5,0],[0,1050,5,0]]}]}," +
                "{\"id\":4,\"from\":2000,\"until\":3000,\"moves\":[{\"key\":\"barbell-squat\",\"name\":\"杠铃深蹲\",\"sets\":[[0,600,5,0]]}]}," +
                "{\"id\":9,\"from\":0,\"until\":9999,\"moves\":[]}]}");
        JSONObject week1 = WatchPlans.snapshot(templates, prepared, 1500);
        JSONArray sets = week1.getJSONArray("plans").getJSONObject(0).getJSONArray("moves").getJSONObject(0).getJSONArray("sets");
        assertEquals(2, sets.length());
        assertEquals(1050, sets.getJSONArray(0).getInt(1));
        JSONObject week2 = WatchPlans.snapshot(templates, prepared, 2500);
        assertEquals(600, week2.getJSONArray("plans").getJSONObject(0).getJSONArray("moves").getJSONObject(0).getJSONArray("sets").getJSONArray(0).getInt(1));
        assertNotEquals(week1.getString("tag"), week2.getString("tag"));
        // Outside every entry, or with a damaged entry, the plan goes out as written.
        JSONObject later = WatchPlans.snapshot(templates, prepared, 5000);
        assertEquals(1000, later.getJSONArray("plans").getJSONObject(0).getJSONArray("moves").getJSONObject(0).getJSONArray("sets").getJSONArray(0).getInt(1));
        assertEquals(later.getString("tag"), WatchPlans.snapshot(templates).getString("tag"));
        prepared.getJSONArray("plans").getJSONObject(0).getJSONArray("moves").getJSONObject(0).put("sets", new JSONArray("[[0,-5,5,0]]"));
        assertEquals(1000, WatchPlans.snapshot(templates, prepared, 1500).getJSONArray("plans").getJSONObject(0)
                .getJSONArray("moves").getJSONObject(0).getJSONArray("sets").getJSONArray(0).getInt(1));
    }
}
