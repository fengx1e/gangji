package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;
import java.time.DayOfWeek;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.temporal.TemporalAdjusters;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;

/** Pure projection of the same saved plans and newest-first history used by planning.js. */
record WidgetSummary(int count, String next, long nextId) {
    WidgetSummary(int count, String next) { this(count, next, 0); }
    static WidgetSummary read(LocalDate today, ZoneId zone, JSONObject schedule, JSONArray plans,
                              List<Workout> history) {
        long start = today.atStartOfDay(zone).toInstant().toEpochMilli();
        long monday = today.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY))
                .atStartOfDay(zone).toInstant().toEpochMilli();
        var names = new HashMap<Long, String>();
        for (int i = 0; i < plans.length(); i++) {
            JSONObject p = plans.optJSONObject(i);
            names.put(p.optLong("id"), p.optString("name"));
        }
        int count = 0;
        for (Workout w : history) if (w.startedAt >= monday) count++;
        if (schedule == null) return new WidgetSummary(count, null);
        long since = schedule.optLong("since");
        if ("rotate".equals(schedule.optString("method"))) {
            var order = new ArrayList<Long>();
            JSONArray ids = schedule.optJSONArray("order");
            if (ids != null) for (int i = 0; i < ids.length(); i++) {
                long id = ids.optLong(i);
                if (names.containsKey(id)) order.add(id);
            }
            if (order.isEmpty() || schedule.optString("defer").compareTo(today.toString()) > 0)
                return new WidgetSummary(count, null);
            int pos = 0;
            for (int i = history.size() - 1; i >= 0; i--) {
                Workout w = history.get(i);
                if (w.endedAt >= since && w.templateId == order.get(pos)) pos = (pos + 1) % order.size();
            }
            return new WidgetSummary(count, names.get(order.get(pos)), order.get(pos));
        }
        JSONArray week = schedule.optJSONArray("week");
        long id = week == null ? 0 : week.optLong(today.getDayOfWeek().getValue() % 7);
        JSONObject ex = schedule.optJSONObject("exceptions");
        if (ex != null) id = ex.optLong(today.toString(), id);
        for (Workout w : history)
            if (w.endedAt >= since && w.templateId == id && w.startedAt >= start)
                return new WidgetSummary(count, null);
        return new WidgetSummary(count, names.get(id), names.containsKey(id) ? id : 0);
    }
}
