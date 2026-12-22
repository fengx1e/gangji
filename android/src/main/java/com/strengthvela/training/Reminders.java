package com.strengthvela.training;

import android.Manifest;
import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import org.json.JSONArray;
import org.json.JSONObject;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.ZoneId;
import java.time.temporal.ChronoUnit;
import java.util.List;

/**
 * Training-day reminders. Settings live in the page's tools as reminder = {at: "HH:mm", gap: days (0 = off)}:
 * at that time on a planned day (fixed weekly schedule) the user is reminded of today's plan; with a rotation or no
 * schedule, when `gap` days passed without training. Nothing is sent on a day already trained or mid-workout.
 */
final class Reminders {
    private Reminders() {}
    static final String FIRE = "com.strengthvela.training.REMINDER";
    private static final String CHANNEL = "training_reminder";

    /** What to say, or null for no reminder. `plan` is the plan to start from the notification, 0 for none. */
    record Message(String text, long plan) {}

    static Message decide(LocalDate today, ZoneId zone, JSONObject settings, JSONObject schedule, JSONArray plans,
                          List<Workout> history, boolean active) {
        if (settings == null || active || time(settings) == null) return null;
        long start = today.atStartOfDay(zone).toInstant().toEpochMilli();
        long last = 0;
        for (Workout w : history) last = Math.max(last, w.startedAt);
        if (last >= start) return null;
        WidgetSummary summary = WidgetSummary.read(today, zone, schedule, plans, history);
        boolean fixed = schedule != null && !"rotate".equals(schedule.optString("method"));
        if (fixed) return summary.next() == null ? null : new Message("今天练「" + summary.next() + "」", summary.nextId());
        int gap = settings.optInt("gap", 0);
        if (gap < 1 || last == 0) return null;
        long days = ChronoUnit.DAYS.between(java.time.Instant.ofEpochMilli(last).atZone(zone).toLocalDate(), today);
        if (days < gap) return null;
        return summary.next() == null ? new Message("已经 " + days + " 天没练了", 0)
                : new Message("已经 " + days + " 天没练了，下一练「" + summary.next() + "」", summary.nextId());
    }

    static LocalTime time(JSONObject settings) {
        String at = settings == null ? "" : settings.optString("at");
        if (!at.matches("([01]\\d|2[0-3]):[0-5]\\d")) return null;
        return LocalTime.parse(at);
    }

    /** The next moment the reminder is due after `now`, or null when it is off. */
    static LocalDateTime next(JSONObject settings, LocalDateTime now) {
        LocalTime at = time(settings);
        if (at == null) return null;
        LocalDateTime today = now.toLocalDate().atTime(at);
        return today.isAfter(now) ? today : today.plusDays(1);
    }

    private static PendingIntent alarm(Context context) {
        Intent fire = new Intent(context, ReminderReceiver.class).setAction(FIRE);
        return PendingIntent.getBroadcast(context, 71, fire, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    /** Sets or clears the next alarm from the saved settings. Inexact: a window of 10 minutes keeps the battery cost low. */
    static void schedule(Context context) {
        AlarmManager alarms = context.getSystemService(AlarmManager.class);
        if (alarms == null) return;
        JSONObject settings = new PersonalData(context).tools().optJSONObject("reminder");
        LocalDateTime next = next(settings, LocalDateTime.now());
        PendingIntent intent = alarm(context);
        if (next == null) { alarms.cancel(intent); return; }
        long at = next.atZone(ZoneId.systemDefault()).toInstant().toEpochMilli();
        alarms.setWindow(AlarmManager.RTC_WAKEUP, at, 10 * 60_000L, intent);
    }

    static void fire(Context context) {
        try (WorkoutStore store = new WorkoutStore(context)) {
            PersonalData personal = new PersonalData(context);
            JSONObject tools = personal.tools();
            Message message = decide(LocalDate.now(), ZoneId.systemDefault(), tools.optJSONObject("reminder"),
                    tools.optJSONObject("schedule"), store.templates(), store.history(), store.load().active());
            if (message != null) notify(context, message);
        } catch (RuntimeException error) {
            android.util.Log.w("LaiYingDe", "训练提醒失败 · " + error.getClass().getSimpleName());
        }
        schedule(context);
    }

    private static void notify(Context context, Message message) {
        if (Build.VERSION.SDK_INT >= 33 && context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) return;
        NotificationManager manager = context.getSystemService(NotificationManager.class);
        if (manager == null) return;
        Lang lang = Lang.of(context);
        manager.createNotificationChannel(new NotificationChannel(CHANNEL, lang.t("训练日提醒"), NotificationManager.IMPORTANCE_DEFAULT));
        Intent open = new Intent(context, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        Notification.Builder card = new Notification.Builder(context, CHANNEL)
                .setSmallIcon(R.drawable.ic_training).setContentTitle(lang.t("来硬的 · 训练日提醒"))
                .setContentText(lang.t(message.text())).setAutoCancel(true)
                .setContentIntent(PendingIntent.getActivity(context, 73, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        if (message.plan() > 0) {
            Intent start = new Intent(context, MainActivity.class).putExtra(PlanWidget.START_PLAN, message.plan())
                    .setData(android.net.Uri.parse("laiyingde://reminder/" + message.plan()))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            card.addAction(new Notification.Action.Builder(null, lang.t("开练"),
                    PendingIntent.getActivity(context, 74, start, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE)).build());
        }
        manager.notify(7301, card.build());
    }
}
