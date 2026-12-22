package com.laiyingde.training;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import static org.junit.Assert.*;

public class LateSetsTest {
    private static JSONObject hello(String epoch, long seen, int pending) {
        return Wire.object("type", "hello", "epoch", epoch, "seen", seen, "pending", pending);
    }

    @Test public void finishedStateWaitsUntilTheWatchHasNothingLeftToSend() {
        LateSets late = new LateSets();
        assertFalse("nothing heard yet", late.clear(true));
        late.heard(hello("phone", 7, 2), "phone");
        assertTrue(late.waiting());
        assertFalse(late.clear(true));
        late.heard(hello("phone", 7, 0), "phone");
        assertFalse(late.waiting());
        assertTrue(late.clear(true));
        assertFalse("a silent watch may have recorded more", late.clear(false));
        late.forget();
        assertFalse(late.clear(true));
        // Taps for another phone's data cannot be collected, so they do not hold anything back.
        late.heard(hello("old-phone", 7, 2), "phone");
        assertFalse(late.waiting());
        // Watches from before the count was sent.
        late.heard(Wire.object("type", "hello", "epoch", "phone", "seen", 7), "phone");
        assertFalse(late.waiting());
    }

    @Test public void onlyFinishIsKnownToBeLast() {
        assertTrue(LateSets.moreAfter(Wire.object("op", "done")));
        assertFalse(LateSets.moreAfter(Wire.object("op", "finish")));
    }

    @Test public void holdingFrameNeverLooksNewerThanWhatTheWatchHas() {
        Workout w = new Workout();
        w.start(Wire.object("name", "训练", "moves", new JSONArray().put(Workout.exercise("row", "划船",
                new JSONArray().put(Workout.set(0, 400, 10, 0))))), 1_000);
        long shown = w.rev;
        w.end(2_000, true);
        LateSets late = new LateSets();
        assertTrue(late.frame(w).optLong("rev") < w.rev);
        late.heard(hello(w.epoch, shown, 1), w.epoch);
        assertEquals(shown, late.frame(w).optLong("rev"));
        late.heard(hello(w.epoch, -1, 1), w.epoch);
        assertEquals(0, late.frame(w).optLong("rev"));
        late.heard(hello(w.epoch, w.rev + 5, 1), w.epoch);
        assertTrue(late.frame(w).optLong("rev") < w.rev);
        assertEquals(w.session, late.frame(w).optString("session"));
    }
}
