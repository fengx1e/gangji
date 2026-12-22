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
        assertFalse("nothing asked yet", late.cleared(receipt(7, 0, 0)));
        late.heard(hello("phone", 7, 2), "phone");
        assertTrue(late.waiting());
        late.heard(hello("phone", 7, 0), "phone");
        assertFalse(late.waiting());
        // Taps for another phone's data cannot be collected, so they do not hold anything back.
        late.heard(hello("old-phone", 7, 2), "phone");
        assertFalse(late.waiting());
        // Watches from before the count was sent.
        late.heard(Wire.object("type", "hello", "epoch", "phone", "seen", 7), "phone");
        assertFalse(late.waiting());
    }

    @Test public void anEarlierHelloDoesNotProveTheQueueIsStillEmpty() {
        LateSets late = new LateSets();
        // Empty a moment ago, then the way from watch to phone broke and three taps were queued.
        late.heard(hello("phone", 7, 0), "phone");
        assertEquals(50, late.ask(50));
        JSONObject older = receipt(7, 49, 0);
        late.heard(older, "phone");
        assertFalse("answers another question", late.cleared(older));
        JSONObject queued = receipt(7, 50, 3);
        late.heard(queued, "phone");
        assertFalse(late.cleared(queued));
        // Each acknowledged tap asks again; the last answer releases the finished state, once.
        late.ask(51);
        JSONObject empty = receipt(7, 51, 0);
        late.heard(empty, "phone");
        assertTrue(late.cleared(empty));
        assertFalse(late.cleared(empty));
    }

    private static JSONObject receipt(long seen, long request, int pending) {
        JSONObject frame = hello("phone", seen, pending);
        Wire.put(frame, "receipt", true);
        Wire.put(frame, "request", request);
        return frame;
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
