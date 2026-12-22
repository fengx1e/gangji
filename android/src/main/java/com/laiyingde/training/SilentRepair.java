package com.laiyingde.training;

/**
 * Decides how to revive a watch listener that hears nothing. The watch says hello every 5 s while its page is
 * open, but silence is also normal when the page is closed, so the unattended steps stay rare. Registering again
 * on the same connection comes first. If that changes nothing, the whole connection to 小米运动健康 is replaced:
 * on 0.6.3 a phone kept sending for minutes while every new registration stayed deaf, until both apps were
 * force-stopped. A tap on reconnect goes straight to the new connection.
 */
final class SilentRepair {
    enum Step { NONE, LISTENER, SERVICE }

    private static final long INTERVAL = 30_000, QUIET = 20_000, QUIET_MANUAL = 5_000;
    /** The second step, then once every ten minutes of silence. */
    private static final int SERVICE_EVERY = 20;

    private long nextAt;
    private int attempts;

    Step next(long now, long registeredAt, boolean manual) {
        if (now - registeredAt < (manual ? QUIET_MANUAL : QUIET) || !manual && now < nextAt) return Step.NONE;
        nextAt = now + INTERVAL;
        attempts++;
        return manual || attempts % SERVICE_EVERY == 2 ? Step.SERVICE : Step.LISTENER;
    }

    int attempts() { return attempts; }

    /** Allow the next step without waiting out the interval, e.g. when the app returns to the screen. */
    void soon() { nextAt = 0; }

    void heard() { attempts = 0; }
}
