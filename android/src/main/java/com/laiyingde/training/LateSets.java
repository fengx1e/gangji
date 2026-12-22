package com.laiyingde.training;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Sets the watch recorded out of reach of a phone that then finished the workout. A watch drops its whole queue as
 * soon as it reads a finished state, so the phone keeps that state back until the queue has arrived and adds the
 * sets to the saved record. Only saved workouts wait; a discarded one has nothing to add them to.
 *
 * The last hello cannot tell whether the queue is empty: the watch may have lost its way to the phone since. So the
 * phone asks with a holding frame, which the watch answers at once with a receipt that carries its count.
 */
final class LateSets {
    private long pending, seen, asked;

    /** From each hello: how many taps the watch still holds, and the revision it shows. */
    void heard(JSONObject hello, String epoch) {
        boolean known = epoch.equals(hello.optString("epoch"));
        pending = known ? hello.optLong("pending") : 0;
        seen = known ? Math.max(0, hello.optLong("seen")) : 0;
    }

    /** After a hello: taps are waiting, so answer with {@link #frame} instead of the finished state. */
    boolean waiting() { return pending > 0; }

    /** The request id sent with a holding frame. */
    long ask(long request) { return asked = request; }

    /** This receipt answers the question with an empty queue. True once, so a lost reply cannot start a loop. */
    boolean cleared(JSONObject receipt) {
        if (asked == 0 || waiting() || receipt.optLong("request") != asked) return false;
        asked = 0;
        return true;
    }

    /** More taps may follow any event but "finish", which the watch always sends last. */
    static boolean moreAfter(JSONObject event) { return !"finish".equals(event.optString("op")); }

    /** Carries a question or an ack at a revision the watch already has, so it changes nothing there. */
    JSONObject frame(Workout w) {
        return Wire.object("epoch", w.epoch, "rev", Math.min(seen, Math.max(0, w.rev - 1)), "session", w.session,
                "startedAt", w.startedAt, "endedAt", w.endedAt, "selected", 0, "restUntil", 0, "restSet", 0,
                "restToken", 0, "restStarted", 0, "restSeconds", w.restSeconds, "name", w.name,
                "moves", new JSONArray(), "finishSupported", true);
    }
}
