package com.laiyingde.training;

import static org.junit.Assert.assertEquals;

import org.junit.Test;
import com.laiyingde.training.SilentRepair.Step;

public class SilentRepairTest {
    @Test public void aListenerThatStaysDeafGetsANewConnectionWithinAMinute() {
        SilentRepair repair = new SilentRepair();
        assertEquals(Step.NONE, repair.next(19_999, 0, false));
        assertEquals(Step.LISTENER, repair.next(20_000, 0, false));
        // Registered again right away and still silent: the interval holds, then the connection is replaced.
        assertEquals(Step.NONE, repair.next(45_000, 20_100, false));
        assertEquals(Step.SERVICE, repair.next(50_000, 20_100, false));
        assertEquals(Step.LISTENER, repair.next(80_000, 50_100, false));
    }

    @Test public void aClosedWatchPageDoesNotKeepReplacingTheConnection() {
        SilentRepair repair = new SilentRepair();
        int services = 0;
        for (long now = 30_000; now <= 30 * 60_000; now += 30_000)
            if (repair.next(now, now - 29_000, false) == Step.SERVICE) services++;
        assertEquals(3, services); // after a minute, then every ten minutes
    }

    @Test public void tappingReconnectReplacesTheConnectionWithoutWaitingForTheInterval() {
        SilentRepair repair = new SilentRepair();
        assertEquals(Step.LISTENER, repair.next(20_000, 0, false));
        assertEquals(Step.NONE, repair.next(24_000, 20_100, true));
        assertEquals(Step.SERVICE, repair.next(28_000, 20_100, true));
    }

    @Test public void hearingTheWatchStartsOver() {
        SilentRepair repair = new SilentRepair();
        repair.next(20_000, 0, false);
        repair.heard();
        assertEquals(0, repair.attempts());
        assertEquals(Step.LISTENER, repair.next(90_000, 20_100, false));
        repair.soon();
        assertEquals(Step.SERVICE, repair.next(115_000, 90_100, false));
    }
}
