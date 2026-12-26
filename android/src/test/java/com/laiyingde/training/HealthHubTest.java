package com.laiyingde.training;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import java.time.Instant;
import java.time.LocalDate;

import static org.junit.Assert.*;

public class HealthHubTest {
    @Test public void healthReadIgnoresOldSiteWithoutReclassifyingNormalSync() {
        CloudSync.Result missing = CloudSync.classify(404, "");
        assertNull(CloudSync.healthBody(missing));
        assertEquals(CloudSync.Outcome.FAIL, missing.outcome());
        assertNull(CloudSync.healthBody(CloudSync.classify(200, "<html></html>")));
        assertNotNull(CloudSync.healthBody(CloudSync.classify(200, "{\"ok\":true,\"days\":[]}")));
    }

    @Test public void recoveryUsesOnlySevenShanghaiDaysAndNeverReturnsSamples() throws Exception {
        HealthHub.Query query = HealthHub.recovery(LocalDate.parse("2025-12-07"));
        assertEquals("/hub/v1/health/export?from=2025-12-01&to=2025-12-07&include_hr=false", query.path());
        JSONObject data = query.extract(Wire.object("days", new JSONArray()
                .put(Wire.object("date","2025-11-30","restingHeartRateBpm",90))
                .put(Wire.object("date","2025-12-01","restingHeartRateBpm",56))
                .put(Wire.object("date","2025-12-07","restingHeartRateBpm",54,"weightKg",74.4,
                        "sleep",Wire.object("totalMinutes",468),"heartRate",Wire.object("samples",new JSONArray())))));
        assertEquals(54, data.getInt("rhr"));
        assertEquals(-1, data.getInt("delta"));
        assertEquals(468, data.getInt("minutes"));
        assertEquals(74.4, data.getDouble("kg"), 0.001);
        assertFalse(data.has("samples"));
        assertEquals(0, query.extract(null).length());
    }

    @Test public void midnightPaddingIncludesBoundariesAndDropsBadSamples() throws Exception {
        long midnight = Instant.parse("2025-12-07T16:00:00Z").getEpochSecond();
        HealthHub.Query query = HealthHub.workout((midnight - 30) * 1000, (midnight + 30) * 1000);
        assertEquals("/hub/v1/health/export?from=2025-12-07&to=2025-12-08&include_hr=true", query.path());
        JSONArray rows = new JSONArray();
        for (int offset : new int[]{151,150,0,-90,-91,0})
            rows.put(new JSONArray().put(midnight + offset).put(offset == 0 ? 0 : 134));
        JSONObject data = query.extract(Wire.object("days",new JSONArray().put(Wire.object(
                "date","2025-12-07","heartRate",Wire.object("samples",rows)))));
        JSONArray samples = data.getJSONArray("samples");
        assertEquals(2, samples.length());
        assertEquals(midnight - 90, samples.getJSONArray(0).getLong(0));
        assertEquals(midnight + 150, samples.getJSONArray(1).getLong(0));
    }
}
