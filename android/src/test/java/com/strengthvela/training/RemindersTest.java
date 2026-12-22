package com.strengthvela.training;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;
import static org.junit.Assert.*;

public class RemindersTest {
    private static final LocalDate DAY = LocalDate.of(2026, 12, 16);
    private static final JSONArray PLANS = new JSONArray().put(Wire.object("id", 1, "name", "推")).put(Wire.object("id", 2, "name", "拉"));

    private static Workout done(LocalDate day, long plan) {
        Workout w = new Workout();
        w.startedAt = day.atTime(18, 0).toInstant(ZoneOffset.UTC).toEpochMilli();
        w.endedAt = w.startedAt + 3_600_000;
        w.templateId = plan;
        return w;
    }

    @Test public void fixedScheduleRemindsOnPlannedDaysOnly() throws Exception {
        JSONObject on = Wire.object("at", "18:30", "gap", 0);
        // 2026-12-16 is a Wednesday: index 3 of a Sunday-first week.
        JSONObject fixed = Wire.object("method", "fixed", "since", 0, "week", new JSONArray("[0,0,0,2,0,0,0]"));
        var m = Reminders.decide(DAY, ZoneOffset.UTC, on, fixed, PLANS, List.of(), false);
        assertEquals("今天练「拉」", m.text());
        assertEquals(2, m.plan());
        assertNull(Reminders.decide(DAY.plusDays(1), ZoneOffset.UTC, on, fixed, PLANS, List.of(), false));
        assertNull("trained today", Reminders.decide(DAY, ZoneOffset.UTC, on, fixed, PLANS, List.of(done(DAY, 2)), false));
        assertNull("mid-workout", Reminders.decide(DAY, ZoneOffset.UTC, on, fixed, PLANS, List.of(), true));
        assertNull("off", Reminders.decide(DAY, ZoneOffset.UTC, null, fixed, PLANS, List.of(), false));
        assertNull("bad time", Reminders.decide(DAY, ZoneOffset.UTC, Wire.object("at", "25:00"), fixed, PLANS, List.of(), false));
    }

    @Test public void rotationAndNoScheduleRemindAfterTheGap() throws Exception {
        JSONObject on = Wire.object("at", "07:00", "gap", 3);
        JSONObject rotate = Wire.object("method", "rotate", "since", 0, "order", new JSONArray("[1,2]"));
        List<Workout> history = List.of(done(DAY.minusDays(3), 1));
        var m = Reminders.decide(DAY, ZoneOffset.UTC, on, rotate, PLANS, history, false);
        assertEquals("已经 3 天没练了，下一练「拉」", m.text());
        assertEquals(2, m.plan());
        assertNull(Reminders.decide(DAY, ZoneOffset.UTC, on, rotate, PLANS, List.of(done(DAY.minusDays(2), 1)), false));
        var plain = Reminders.decide(DAY, ZoneOffset.UTC, on, null, PLANS, history, false);
        assertEquals("已经 3 天没练了", plain.text());
        assertEquals(0, plain.plan());
        assertNull("gap off", Reminders.decide(DAY, ZoneOffset.UTC, Wire.object("at", "07:00", "gap", 0), rotate, PLANS, history, false));
        assertNull("never trained", Reminders.decide(DAY, ZoneOffset.UTC, on, rotate, PLANS, List.of(), false));
    }

    @Test public void nextAlarmIsTodayOrTomorrow() throws Exception {
        JSONObject on = Wire.object("at", "18:30");
        assertEquals(LocalDateTime.of(2026, 12, 16, 18, 30), Reminders.next(on, LocalDateTime.of(2026, 12, 16, 9, 0)));
        assertEquals(LocalDateTime.of(2026, 12, 17, 18, 30), Reminders.next(on, LocalDateTime.of(2026, 12, 16, 18, 30)));
        assertNull(Reminders.next(null, LocalDateTime.of(2026, 12, 16, 9, 0)));
    }

    @Test public void langTranslatesWithNumbersPiecesAndFallsBack() throws Exception {
        Lang en = new Lang(true, Lang.parse("window.LAIYINGDE_EN = {\"# 个动作 · # 组 · 开练 ›\":\"# exercises · # sets · Start ›\","
                + "\"已经 # 天没练了，下一练「#」\":\"# days without training; next: \\\"#\\\"\",\"继续训练 ›\":\"Continue workout ›\","
                + "\"今天练「#」\":\"Today: \\\"#\\\"\",\"推\":\"Push\",\"来硬的\":\"Laiyingde\",\"查看计划\":\"View plans\"};"));
        assertEquals("5 exercises · 18 sets · Start ›", en.t("5 个动作 · 18 组 · 开练 ›"));
        assertEquals("4 days without training; next: \"Push\"", en.t("已经 4 天没练了，下一练「推」"));
        assertEquals("Today: \"我的计划\"", en.t("今天练「我的计划」"));
        assertEquals("Laiyingde · View plans", en.t("来硬的 · 查看计划"));
        assertEquals("没翻译的", en.t("没翻译的"));
        Lang real = new Lang(true, Lang.parse(new String(java.nio.file.Files.readAllBytes(
                java.nio.file.Path.of("src/main/assets/i18n-en.js")), java.nio.charset.StandardCharsets.UTF_8)));
        assertEquals("5 exercises · 18 sets · Start ›", real.t("5 个动作 · 18 组 · 开练 ›"));
        assertEquals("Laiyingde · training reminder", real.t("来硬的 · 训练日提醒"));
        assertEquals("Rest over", real.t("休息结束"));
        Lang zh = new Lang(false, Map.of("推", "Push"));
        assertEquals("推", zh.t("推"));
    }
}
