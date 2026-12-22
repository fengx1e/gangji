package com.laiyingde.training;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Sets the watch recorded out of reach of a phone that then finished the workout. A watch drops its whole queue as
 * soon as it reads a finished state, so the phone keeps that state back until the queue has arrived and adds the
 * sets to the saved record. Only saved workouts wait; a discarded one has nothing to add them to.
 */
final class LateSets {
    private long pending = -1, seen;

    /** From each hello: how many taps the watch still holds, and the revision it shows. */
    void heard(JSONObject hello, String epoch) {
        boolean known = epoch.equals(hello.optString("epoch"));
        pending = known ? hello.optLong("pending") : 0;
        seen = known ? Math.max(0, hello.optLong("seen")) : 0;
    }

    void forget() { pending = -1; }

    /** After a hello: taps are waiting, so answer with {@link #frame} instead of the finished state. */
    boolean waiting() { return pending > 0; }

    /** Unasked, the finished state may only go to a watch that is answering and has nothing left to send. */
    boolean clear(boolean responding) { return responding && pending == 0; }

    /** More taps may follow any event but "finish", which the watch always sends last. */
    static boolean moreAfter(JSONObject event) { return !"finish".equals(event.optString("op")); }

    /** Carries an ack, or just a sign of life, at a revision the watch already has, so it changes nothing there. */
    JSONObject frame(Workout w) {
        return Wire.object("epoch", w.epoch, "rev", Math.min(seen, Math.max(0, w.rev - 1)), "session", w.session,
                "startedAt", w.startedAt, "endedAt", w.endedAt, "selected", 0, "restUntil", 0, "restSet", 0,
                "restToken", 0, "restStarted", 0, "restSeconds", w.restSeconds, "name", w.name,
                "moves", new JSONArray(), "finishSupported", true);
    }
}
