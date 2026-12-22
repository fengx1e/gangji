package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;
import java.nio.charset.StandardCharsets;

import static org.junit.Assert.*;

public class WatchPlansTest {
    @Test public void exportPreservesOrderAndMetadataAndLimitsCompletePlans() throws Exception {
        JSONArray plans = StarterPlans.create();
        JSONObject snapshot = WatchPlans.snapshot(plans);
        assertEquals(3, snapshot.getJSONArray("plans").length());
        assertEquals(snapshot.getString("tag"), WatchPlans.snapshot(plans).getString("tag"));
        JSONObject plan = snapshot.getJSONArray("plans").getJSONObject(0);
        assertEquals(plans.getJSONObject(0).getString("name"), plan.getString("name"));
        assertEquals(450, plan.getJSONArray("moves").getJSONObject(0).getJSONArray("sets").getJSONArray(0).getInt(1));
        assertFalse(plan.has("session"));
        assertFalse(plan.has("notes"));
        for (String packet : Wire.packets(snapshot.toString(), 1))
            assertTrue(packet.getBytes(StandardCharsets.UTF_8).length <= Wire.MAX_BYTES);
        plans.getJSONObject(0).put("name","调整");
        assertNotEquals(snapshot.getString("tag"), WatchPlans.snapshot(plans).getString("tag"));
        for (int i=0;i<10;i++) plans.put(plans.getJSONObject(0));
        JSONObject bounded = WatchPlans.snapshot(plans);
        assertEquals(13,bounded.getInt("total"));
        assertTrue(bounded.getJSONArray("plans").length() <= 8);
        assertEquals(0,WatchPlans.snapshot(new JSONArray()).getJSONArray("plans").length());
    }

    @Test public void durationAndDistanceAreNotClippedLikeTheLiveRemoteDisplay() throws Exception {
        JSONObject move = Wire.object("key","lyd_1032","name","健走","log","distance_time",
                "sets",new JSONArray("[[0,0,1900,0,\"\",2000]]"));
        JSONObject source = Wire.object("name","室外","restSeconds",45,"moves",new JSONArray().put(move));
        JSONObject plan = WatchPlans.snapshot(new JSONArray().put(source)).getJSONArray("plans").getJSONObject(0);
        assertEquals(1900,plan.getJSONArray("moves").getJSONObject(0).getJSONArray("sets").getJSONArray(0).getInt(2));
        assertEquals(2000,plan.getJSONObject("marks").getJSONObject("1").getInt("d"));
    }

    @Test public void reorderedAndRepeatedChunksOnlyCommitCompleteArchiveWithCorrectSession() throws Exception {
        String id = "manual_watch_test_01";
        JSONObject move = Wire.object("key","lyd_1032","name","健走","log","distance_time",
                "sets",new JSONArray("[[1,0,1800,1]]"));
        JSONObject item = Wire.object("v",2,"type","archive","name","健走","session",id,
                "startedAt",10000,"endedAt",1820000,"pausedMs",10000,"moves",new JSONArray().put(move),
                "marks",new JSONObject(),"notes", Wire.object("lyd_1032","手填 2610 步"));
        String json = item.toString();
        int middle = json.length()/2;
        JSONObject first = Wire.object("session",id,"total",2,"index",0,"data",json.substring(0,middle));
        JSONObject second = Wire.object("session",id,"total",2,"index",1,"data",json.substring(middle));
        WatchPlans.Parts parts = new WatchPlans.Parts();
        assertNull(parts.take(second));
        assertNull(parts.take(second));
        Workout w = HistoryChanges.apply(null, parts.take(first), 1820000);
        assertEquals(1800000,w.endedAt-w.startedAt-w.pausedMs);
        assertEquals("手填 2610 步",w.notes.getString("lyd_1032"));
        assertNull(parts.take(first.put("session",id+"x")));
        assertNull(parts.take(second.put("session",id+"x")));
        try {
            HistoryChanges.apply(null,item.put("pausedMs",1810000),1820000);
            fail("invalid pause");
        } catch (IllegalArgumentException expected) { assertTrue(expected.getMessage().contains("暂停")); }
    }
}
