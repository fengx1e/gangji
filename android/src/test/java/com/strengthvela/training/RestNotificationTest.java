package com.strengthvela.training;

import org.json.JSONObject;
import org.junit.Test;

import static org.junit.Assert.*;

public class RestNotificationTest {
    private static final long NOW = 1_800_000_000_000L;

    @Test public void followsTheCurrentGroupAndRejectsActionsFromDifferentRests() {
        Workout workout = new Workout();
        workout.start(Workout.defaultTemplate(), NOW);
        assertNull(RestSnapshot.from(workout, NOW));
        assertEquals(Workout.OK, workout.apply(Wire.object("epoch", workout.epoch, "session", workout.session,
                "op", "done", "i", workout.selected, "expected", 0, "value", 1, "at", NOW), NOW));

        RestSnapshot rest = RestSnapshot.from(workout, NOW);
        assertNotNull(rest);
        assertEquals("杠铃卧推", rest.nextTitle());
        assertEquals("第 2 组 · 40 kg × 10 次", rest.nextDetail());
        assertTrue(rest.matchesAction(workout.session, rest.token(), -10));
        assertFalse(rest.matchesAction(workout.session, rest.token() + 1, 0));
        assertFalse(rest.matchesAction("previous-workout", rest.token(), 0));
        assertFalse(rest.matchesAction(workout.session, rest.token(), 999));
        assertNull(RestSnapshot.from(workout, rest.deadline()));
        workout.end(NOW + 1_000, true);
        assertNull(RestSnapshot.from(workout, NOW + 1_000));
    }

    @Test public void islandAndExpandedCardBothUseTheUpdatedAbsoluteDeadline() throws Exception {
        RestSnapshot rest = new RestSnapshot("workout", 4, NOW + 73_001, "哑铃卧推", 3, 225, 8);
        JSONObject focus = XiaomiRestIsland.payload(rest, NOW).getJSONObject("param_v2");
        JSONObject island = focus.getJSONObject("param_island");
        JSONObject big = island.getJSONObject("bigIslandArea");
        assertEquals("哑铃卧推", big.getJSONObject("imageTextInfoLeft").getJSONObject("textInfo").getString("title"));
        assertTrue(island.getJSONObject("smallIslandArea").has("picInfo"));
        JSONObject timer = island.getJSONObject("bigIslandArea").getJSONObject("sameWidthDigitInfo")
                .getJSONObject("timerInfo");
        assertEquals(-1, timer.getInt("timerType"));
        assertEquals(rest.deadline(), timer.getLong("timerWhen"));
        assertEquals(NOW, timer.getLong("timerSystemCurrent"));
        assertEquals(74, island.getInt("islandTimeout"));
        assertEquals(rest.deadline(), focus.getJSONObject("hintInfo").getJSONObject("timerInfo").getLong("timerWhen"));
        assertEquals("第 3 组 · 22.5 kg × 8 次", focus.getJSONObject("baseInfo").getString("subContent"));
        assertFalse(focus.getBoolean("filterWhenNoPermission"));
    }

    @Test public void longExerciseNamesStayFullInTheExpandedCard() throws Exception {
        RestSnapshot rest = new RestSnapshot("workout", 4, NOW + 60_000, "杠铃罗马尼亚硬拉", 2, 400, 8);
        JSONObject focus = XiaomiRestIsland.payload(rest, NOW).getJSONObject("param_v2");
        JSONObject left = focus.getJSONObject("param_island").getJSONObject("bigIslandArea")
                .getJSONObject("imageTextInfoLeft");
        assertEquals("杠铃罗…", left.getJSONObject("textInfo").getString("title"));
        assertFalse(left.has("picInfo"));
        assertEquals("杠铃罗马尼亚硬拉", focus.getJSONObject("baseInfo").getString("title"));
    }
}
