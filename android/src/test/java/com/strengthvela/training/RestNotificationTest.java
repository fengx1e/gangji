package com.strengthvela.training;

import org.junit.Test;

import static org.junit.Assert.*;

public class RestNotificationTest {
    private static final long NOW = 1_800_000_000_000L;

    @Test public void followsTheCurrentGroupAndRejectsActionsFromDifferentRests() {
        Workout workout = new Workout();
        workout.start(LegacyFixture.defaultTemplate(), NOW);
        assertNull(RestSnapshot.from(workout, NOW));
        assertEquals(Workout.OK, workout.apply(Wire.object("epoch", workout.epoch, "session", workout.session,
                "op", "done", "i", workout.selected, "expected", 0, "value", 1, "at", NOW), NOW));

        RestSnapshot rest = RestSnapshot.from(workout, NOW);
        assertNotNull(rest);
        assertEquals("杠铃卧推", rest.nextTitle());
        assertEquals("第 2 组 · 40 kg × 10 次", rest.nextDetail());
        assertEquals(NOW, rest.started());
        assertTrue(rest.matchesAction(workout.session, rest.token(), -10));
        assertFalse(rest.matchesAction(workout.session, rest.token() + 1, 0));
        assertFalse(rest.matchesAction("previous-workout", rest.token(), 0));
        assertFalse(rest.matchesAction(workout.session, rest.token(), 999));
        assertNull(RestSnapshot.from(workout, rest.deadline()));
        workout.end(NOW + 1_000, true);
        assertNull(RestSnapshot.from(workout, NOW + 1_000));
    }

    @Test public void expandedCardNamesTheNextSet() {
        RestSnapshot rest = new RestSnapshot("workout", 4, NOW + 60_000, "哑铃卧推", 3, 225, 8, NOW);
        assertEquals("下一组 · 哑铃卧推", rest.liveTitle());
        assertEquals("第 3 组 · 22.5 kg × 8 次", rest.nextDetail());

        RestSnapshot longName = new RestSnapshot("workout", 4, NOW + 60_000, "杠铃罗马尼亚硬拉", 2, 400, 8, NOW);
        assertEquals("下一组 · 杠铃罗马尼亚硬拉", longName.liveTitle());

        RestSnapshot finished = new RestSnapshot("workout", 4, NOW + 60_000, "", 0, 0, 0, NOW);
        assertEquals("组间休息 · 全部组已完成", finished.liveTitle());
    }

    @Test public void islandTextCountsDownBySecondAndTicksOnTheBoundary() {
        RestSnapshot rest = new RestSnapshot("workout", 4, NOW + 85_000, "深蹲", 1, 600, 5, NOW);
        assertEquals("1:25", rest.remainingText(NOW));
        assertEquals("1:25", rest.remainingText(NOW + 1));
        assertEquals("1:24", rest.remainingText(NOW + 1_000));
        assertEquals("0:05", rest.remainingText(NOW + 80_000));
        assertEquals("0:01", rest.remainingText(NOW + 84_999));
        assertEquals("0:00", rest.remainingText(NOW + 90_000));
        assertEquals("12:30", new RestSnapshot("w", 1, NOW + 750_000, "", 0, 0, 0, NOW).remainingText(NOW));

        assertEquals(1_020, rest.nextSecondIn(NOW));
        assertEquals(320, rest.nextSecondIn(NOW + 700));
        assertEquals(0, rest.nextSecondIn(NOW + 85_000));
    }

    @Test public void restBarFollowsTheAdjustedDeadline() {
        RestSnapshot rest = new RestSnapshot("workout", 4, NOW + 90_000, "深蹲", 1, 600, 5, NOW);
        assertEquals(0, rest.progressPermille(NOW));
        assertEquals(500, rest.progressPermille(NOW + 45_000));
        assertEquals(1000, rest.progressPermille(NOW + 120_000));

        // +10 s keeps the start and pushes the deadline, so the bar slows instead of jumping back.
        RestSnapshot extended = new RestSnapshot("workout", 4, NOW + 100_000, "深蹲", 1, 600, 5, NOW);
        assertEquals(450, extended.progressPermille(NOW + 45_000));

        RestSnapshot legacy = new RestSnapshot("workout", 4, NOW + 90_000, "深蹲", 1, 600, 5, 0);
        assertEquals(0, legacy.progressPermille(NOW + 45_000));
    }

    @Test public void oneCardShowsTheSetToDoWhenNoRestRuns() {
        Workout workout = new Workout();
        workout.start(LegacyFixture.defaultTemplate(), NOW);
        assertEquals("当前 · 杠铃卧推", WorkoutNotification.summary(workout));
        assertEquals("第 1 组 · 40 kg × 10 次", WorkoutNotification.detail(workout));
        String setKey = WorkoutNotification.key(workout, RestSnapshot.from(workout, NOW));
        assertTrue(setKey.startsWith("set:"));

        assertEquals(Workout.OK, workout.apply(Wire.object("epoch", workout.epoch, "session", workout.session,
                "op", "done", "i", workout.selected, "expected", 0, "value", 1, "at", NOW, "completionToken", 77L), NOW));
        assertEquals("rest:77", WorkoutNotification.key(workout, RestSnapshot.from(workout, NOW)));
        assertTrue(WorkoutNotification.progress(workout).startsWith("已完成 1/"));
        // After the rest the same card names the next set again.
        long after = workout.restUntil;
        assertNull(RestSnapshot.from(workout, after));
        assertEquals("第 2 组 · 40 kg × 10 次", WorkoutNotification.detail(workout));
        assertNotEquals(setKey, WorkoutNotification.key(workout, null));

        workout.end(after, true);
        assertEquals("训练已结束", WorkoutNotification.summary(workout));
        assertTrue(WorkoutNotification.key(workout, null).startsWith("ended:"));
    }
}
