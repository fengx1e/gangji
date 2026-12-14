package com.strengthvela.training;

import org.junit.Test;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.Supplier;
import org.json.JSONObject;
import static org.junit.Assert.*;

public class PhoneFramesTest {
    @Test public void historyIsLazyAndOnlySentOnBootstrapOrExplicitRefresh() {
        PhoneFrames frames = new PhoneFrames();
        AtomicInteger reads = new AtomicInteger();
        Supplier<JSONObject> data = () -> Wire.object("history", "large-history-" + reads.incrementAndGet());
        Workout a = new Workout(), b = new Workout();
        assertTrue(frames.update(false,a,"on",true,true,0,List.of(),data).contains("large-history-1"));
        String connection = frames.update(false,a,"off",false,true,0,List.of(),data);
        assertTrue(connection.contains("strengthPatch"));
        assertFalse(connection.contains("workout"));
        assertNull(frames.update(false,a,"off",false,true,0,List.of(),data));
        String patch = frames.update(false,b,"off",false,true,0,List.of(),data);
        assertTrue(patch.contains("workout"));
        assertFalse(patch.contains("history"));
        assertFalse(patch.contains("logs"));
        assertEquals(1, reads.get());
        assertTrue(frames.update(true,b,"off",false,true,0,List.of(),data).contains("large-history-2"));
    }
}
