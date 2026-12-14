package com.strengthvela.training;

import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;
import static org.junit.Assert.*;

public class WidgetSummaryTest {
    @Test public void skipDeletedPlansAndRespectExceptions() throws Exception {
        var day = LocalDate.of(2026,12,14);
        var plans = new JSONArray().put(Wire.object("id",1,"name","推")).put(Wire.object("id",2,"name","拉"));
        Workout w = new Workout();
        w.startedAt = day.atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli();
        w.endedAt = w.startedAt + 60000;
        w.templateId = 1;
        var rotation = Wire.object("method","rotate","order",new JSONArray("[1,4,2]"));
        var result = WidgetSummary.read(day,ZoneOffset.UTC,rotation,plans,List.of(w));
        assertEquals(1,result.count());
        assertEquals("拉",result.next());
        rotation.put("defer","2026-12-15");
        assertNull(WidgetSummary.read(day,ZoneOffset.UTC,rotation,plans,List.of(w)).next());
        JSONObject fixed = Wire.object("method","fixed","week",new JSONArray("[0,1,2,0,0,0,0]"));
        assertNull(WidgetSummary.read(day,ZoneOffset.UTC,fixed,plans,List.of(w)).next());
        fixed.put("exceptions",Wire.object(day.toString(),2));
        assertEquals("拉",WidgetSummary.read(day,ZoneOffset.UTC,fixed,plans,List.of(w)).next());
    }
}
